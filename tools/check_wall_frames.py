"""Compare six real, straight-on 1280x720 captures to the packaged front textures.

Optional screenshot check. Requires Pillow and NumPy. The game camera must use
70 degrees vertical FOV. Verify each selected texture against every alternative,
including animation frames. This does not check animation timing.
"""
import argparse
from io import BytesIO
import json
import math
from pathlib import Path
from zipfile import ZipFile

import numpy as np
from PIL import Image

from check_native_build import digest
from check_windows_pack import DEPTHS_PACK
from package_depths import DEPTHS
from package_depths_pack import LINK
from smoke import TIERS, require

PACKAGE = "b1f8f6956705684e17d00e135cf6ed930e2dbbf599b04070e159825db39a9850"
MODES = {"smelting": "", "smoking": "_smoke", "blasting": "_blast"}
TIER_NAMES = [tier for tier, _, _ in TIERS]
SKINS = ["ordinary", "spooky", "xmas"]
ASSETS = "assets/ironfurnaces/"


def textures(package, upstream=None, *, expected=PACKAGE):
    require(digest(package) == expected, "Unexpected Foundry archive")
    names, frames = [], []
    with ZipFile(package) as archive:
        for key in sorted(archive.namelist()):
            if not (key.startswith(ASSETS + "textures/block/") and "_front" in key and key.endswith(".png")):
                continue
            raw = archive.read(key)
            if upstream is not None:
                require((upstream / key).read_bytes() == raw, ("Changed upstream texture", key))
            with Image.open(BytesIO(raw)) as image:
                require(image.width == 16 and image.height % 16 == 0, ("Unexpected dimensions", key))
                tiles = np.asarray(image.convert("RGBA"), dtype=float).reshape(-1, 16, 16, 4)
            for tile in tiles:
                names.append(Path(key).stem)
                frames.append(tile)
    require(len(set(names)) == 90 and len(frames) == 189, "Incomplete texture set")
    return np.asarray(names), np.stack(frames)


def samples(path):
    with Image.open(path) as capture:
        require(capture.size == (1280, 720), "Expected the 1280x720 English test layout")
        pixels = np.asarray(capture.convert("RGB"), dtype=float)
    # Camera (6.5, 201.62, 1.35), looking due south at the north face at z=8.
    scale = 360 / (math.tan(math.radians(35)) * (8 - 1.35))
    centers = (np.arange(16) + 0.5) / 16
    x = np.floor(640 + scale * (np.arange(13)[:, None] - 6.5 + centers)).astype(int)
    y = np.floor(360 + scale * (np.arange(3)[:, None] - 1.38 + centers)).astype(int)
    return pixels[y[:, None, :, None], x[None, :, None, :]].reshape(39, 16, 16, 3)


def normalize(rows):
    rows = rows.reshape(len(rows), -1)
    centered = rows - rows.mean(axis=1, keepdims=True)
    return centered / np.maximum(1e-8, np.linalg.norm(centered, axis=1, keepdims=True))


def identify(cells, bank, mode, hot):
    names, tiles = bank
    suffix = "_furnace_front" + ("_on" if hot else "") + MODES[mode]
    observed = []
    # Correlation compares the same RGB samples despite the change in brightness
    # across the wall. Transparent Crystal pixels show the interior and backing.
    for index, cell in enumerate(cells):
        row, column = divmod(index, 13)
        wanted = (TIER_NAMES[column] if row == 0 else SKINS[row]) + suffix
        frames = tiles[names == wanted]
        require(len(frames) > 0, ("Missing front", wanted))
        mask = frames[0, :, :, 3] > 0
        require(np.all((frames[:, :, :, 3] > 0) == mask), "Changing alpha masks")
        if not mask.all():
            behind = cell[~mask]
            require(wanted.startswith("crystal_") and behind.mean() < 100 and behind.std() > 5,
                    ("Expected visible shaded interior through the Crystal face", wanted))
        scores = normalize(tiles[:, mask, :3]) @ normalize(cell[None, mask, :]).T
        scores = scores[:, 0]
        best = int(scores.argmax())
        other = float(scores[names != wanted].max())
        require(names[best] == wanted and scores[best] >= 0.90 and scores[best] - other >= 0.01,
                ("Unexpected furnace face", index, wanted, names[best], scores[best], other))
        observed.append(dict(tier=TIER_NAMES[column], skin=SKINS[row], texture=wanted,
                             opaque_samples=int(mask.sum()), correlation=round(float(scores[best]), 5),
                             closest_other=round(other, 5)))
    return observed


def check(root, package, upstream=None, *, standalone=False, pack15=False):
    require(not (standalone and pack15), "Choose one wall profile")
    if pack15:
        from trio15_pins import PACKAGE as expected
    elif standalone:
        from trio15_pins import PACKAGE as previous
        from build_launcher_client import PACKAGE as current
        expected = previous if digest(package) == previous else current
    else:
        expected = PACKAGE
    bank = textures(package, upstream, expected=expected)
    frames = {}
    first_build = None
    installed_mode = None
    for mode in MODES:
        folder = root / mode
        results = json.loads((folder / "results.json").read_bytes())
        if installed_mode is None:
            installed_mode = "installed" in results
        require(installed_mode == ("installed" in results), "Mixed wall profiles")
        case = results["wall_" + mode]
        require(case["status"] == "passed", ("Failed wall", mode))
        if pack15 and "installed" not in results:
            from test_combined_partners import partners
            from trio15_pins import SOURCES
            data = case["detail"]
            require(set(results) == {"wall_" + mode}
                    and data["sources"] == {k: list(v) for k, v in SOURCES.items()}
                    and data["partners"] == [list(p) for p in partners(SOURCES)]
                    and data["packages"] == dict(vastdepths=DEPTHS, foundry_depths=LINK),
                    "Incomplete pack 15 run")
        elif standalone:
            require("sources" not in case["detail"], "Use --pack15 for seven mods")
            require(set(results) == {"wall_" + mode}, "Use one standalone world per mode")
        else:
            installed = results["installed"]
            build = installed["detail"]
            pack_hash = DEPTHS_PACK
            if pack15:
                from trio15_pins import SOURCES, ZIP_DIGESTS, GUIDE_PACK, GUIDE_TRIO
                corrected = build["pack_sha256"] == GUIDE_PACK
                pack_hash = GUIDE_PACK if corrected else ZIP_DIGESTS[7]
                sources = GUIDE_TRIO if corrected else SOURCES
                require(set(results) == {"installed", "wall_" + mode}
                        and build["native_sources"] == {k: list(v) for k, v in sources.items()}
                        and build["verified_files"] == {"ae2_horizon": 1494, "ironfurnaces_foundry": 585,
                                                        "jei_hzn": 121},
                        "Incomplete installed Windows pack 15")
            require(installed["status"] == case["status"] == "passed"
                    and build["pack_sha256"] == pack_hash, "Incomplete installed run")
            require(build["extra_packages"] == dict(vastdepths=DEPTHS, foundry_depths=LINK)
                    and build["verified_files"]["ironfurnaces_foundry"] == 585
                    and len(build["libraries"]) == 4, "Missing installed pack evidence")
            if first_build is None:
                first_build = build
            require(build == first_build, "Build changed between wall captures")
        detail = case["detail"]
        require(detail["columns"] == TIER_NAMES and detail["rows"] == SKINS
                and detail["hot_light"] == [14] * 39 and detail["recipe"] == mode
                and detail["output"] == ("minecraft:cooked_beef" if mode == "smoking" else "minecraft:iron_ingot")
                and detail["saved_tick"] == 57 and detail["outputs_at_180"] == detail["outputs_at_500"] == 39,
                ("Incomplete wall check", mode))
        for heat in ("cold", "hot"):
            path = folder / f"wall-{heat}.png"
            sha = digest(path)
            require(sha == detail["screenshots"][path.name], ("Changed capture", mode, heat))
            cells = samples(path)
            faces = identify(cells, bank, mode, heat == "hot")
            frames[f"{mode}/{path.name}"] = dict(sha256=sha, faces=faces)
    return dict(package_sha256=expected, upstream_art_compared=upstream is not None, frames=frames)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("package", type=Path)
    parser.add_argument("--upstream", type=Path, help="Fabric 26.3/src/main/resources")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--standalone", action="store_true",
                        help="Compare standalone dev.15 or dev.16 captures. Does not validate an installed pack.")
    parser.add_argument("--pack15", action="store_true", help="Check all seven pack 15 mods")
    args = parser.parse_args()
    report = check(args.root, args.package, args.upstream, standalone=args.standalone, pack15=args.pack15)
    with args.output.open("x", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
        f.write("\n")
    print("Verified 234 rendered furnace faces on six game captures.")
