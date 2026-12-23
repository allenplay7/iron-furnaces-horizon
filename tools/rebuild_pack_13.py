"""Build the three native packages for pack 13 and optionally assemble the five-mod ZIP."""
import argparse
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory

import package_ae2_hints as hints
import package_ae2_swaps as swaps
import package_ae2_names as names
import package_ae2_timing as timing
import package_five_mods as pack
import package_page_controls as pages
import package_stock_terminal as stock
import package_transfer_notice as notice
import package_v3
import stage_jei_display as display
import stage_jei_generator as guide
from check_native_build import digest, package_source_digest
from test_combined_partners import NAMES, partners

PACKAGE = "cf4bd5593c9506fcfe9706987bab86717f78e045cb5404bcd4e3bd277f547450"

ZIP = "Iron-Furnaces-five-mods-13.zip"
EXPECTED = {"ironfurnaces_foundry": pack.FOUNDRY_NAMES, "ae2_horizon": names.ARCHIVE,
            "jei_hzn": pages.ARCHIVE}


def check_inputs(folder):
    for name, _, expected in partners(NAMES):
        path = folder / (name + ".hmod")
        if not path.is_file() or digest(path) != expected:
            raise ValueError(f"Missing or incorrect pack 13 input: {path.name}")


def build_native(root, ae2, jei):
    furnace = package_v3.package(workspace=root)
    dist = furnace.parent
    if digest(furnace) != EXPECTED["ironfurnaces_foundry"]:
        raise ValueError("Expected unchanged Foundry dev.13 sources and notices")

    # Each upgrade reads a previously verified archive and creates a new file.
    original = timing.package(ae2, dist)
    terminal = dist / f"ae2_horizon-{stock.AE2}.hmod"
    stock.build(original, timing.ARCHIVE_SHA, terminal, stock.stock)
    earlier = dist / f"ae2_horizon-{hints.VERSION}.hmod"
    hints.build(terminal, earlier)
    old_storage = dist / f"ae2_horizon-{swaps.VERSION}.hmod"
    swaps.build(earlier, old_storage)
    storage = dist / f"ae2_horizon-{names.VERSION}.hmod"
    names.build(old_storage, storage)

    def viewer(version):
        return dist / f"jei_hzn-{version}.hmod"

    guide.stage(jei, dist / "guide", guide=True, sync=True)
    display.build(viewer("0.10.12+foundry.5.2"), dist)
    stock.build(viewer(display.VERSION), stock.JEI_SHA, viewer(stock.JEI), stock.viewer)
    hints.build(viewer(stock.JEI), viewer(hints.JEI_VERSION), jei=True)
    notice.build(viewer(hints.JEI_VERSION), viewer(notice.VERSION))
    pages.build(viewer(notice.VERSION), viewer(pages.VERSION))
    built = {"ironfurnaces_foundry": furnace, "ae2_horizon": storage,
             "jei_hzn": viewer(pages.VERSION)}
    for name, path in built.items():
        version, fingerprint = NAMES[name]
        manifest, source = package_source_digest(path)
        if (digest(path) != EXPECTED[name] or source != fingerprint
                or (manifest["id"], manifest["version"]) != (name, version)
                or path.name != f"{name}-{version}.hmod"):
            raise ValueError(f"Unexpected archive or launcher identity for {name}")
    return list(built.values())


def rebuild(output, ae2, jei, partner_dir):
    if output.exists() or output.is_symlink():
        raise FileExistsError(f"Choose a new output directory: {output}")
    if partner_dir is not None:
        check_inputs(partner_dir)
    with TemporaryDirectory(prefix="foundry-13-") as scratch:
        root = Path(scratch)
        files = build_native(root, ae2.resolve(), jei.resolve())
        if partner_dir is not None:
            archive = root / ZIP
            pack.build(root / "dist", partner_dir, archive, names=True)
            if digest(archive) != PACKAGE:
                raise ValueError("Five-mod pack differs from the tested 13 ZIP")
            files.append(archive)
        output.mkdir(parents=True)
        sums = []
        for f in sorted(files, key=lambda p: p.name):
            target = output / f.name
            with f.open("rb") as src, target.open("xb") as dst:
                shutil.copyfileobj(src, dst)
            actual = digest(target)
            if actual != digest(f):
                raise ValueError(f"Copy failed verification: {target.name}")
            sums.append(f"{actual}  {target.name}\n")
        with (output / "SHA256SUMS.txt").open("x", encoding="utf-8", newline="\n") as manifest:
            manifest.writelines(sums)
        print(f"Verified {len(files)} archives in {output}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ae2", type=Path, required=True, help="gtlux34/ae2-horizon Git checkout")
    parser.add_argument("--jei", type=Path, required=True, help="HippedPainter68/hippeds-jei Git checkout")
    parser.add_argument("--output", type=Path, required=True, help="New directory for verified archives")
    kind = parser.add_mutually_exclusive_group(required=True)
    kind.add_argument("--partners", type=Path, help="Directory with jade_horizon.hmod and vastores.hmod")
    kind.add_argument("--native-only", action="store_true", help="Build just the three native packages")
    args = parser.parse_args()
    rebuild(args.output, args.ae2, args.jei, args.partners)
