"""Verify both the launcher build and every installed native source file for a known pack.

Pass a version folder, not a launcher home. Reads only the build and supplied ZIP.
Does not launch the game, modify caches or inspect accounts, settings or worlds.
"""
import argparse
from io import BytesIO
import json
from pathlib import Path
from zipfile import ZipFile

from check_native_build import digest, package_source_digest
from package_ae2_timing import verify_libraries
from rebuild_pack_14 import PACKAGE
from smoke import require
from test_jei_handbook import PAGES, REOPEN, paired_sources
from trio15_pins import SOURCES as TRIO15, ZIP_DIGESTS, GUIDE_PACK, GUIDE_TRIO
from test_page_package import PACKAGE as PREVIOUS


DEPTHS_PACK = "2d52ca332474a2a517113dc5708872462febae60b67859efc2327fc81aa0465e"
PACKS = {GUIDE_PACK: GUIDE_TRIO, PREVIOUS: PAGES, PACKAGE: REOPEN, DEPTHS_PACK: REOPEN,
         **{sha: TRIO15 for sha in ZIP_DIGESTS.values()}}


def regular_dir(folder):
    require(folder.is_dir() and not folder.is_symlink() and
            not getattr(folder, "is_junction", lambda: False)() and folder.resolve() == folder,
            "Expected a local directory without redirects")


def compare_tree(folder, expected):
    regular_dir(folder)
    seen = set()
    for path in folder.rglob("*"):
        if path.is_dir():
            regular_dir(path)
            continue
        key = path.relative_to(folder).as_posix()
        require(not path.is_symlink() and path.is_file() and path.resolve() == path,
                ("Unexpected file type", key))
        require(key in expected, ("Extra installed source", key))
        require(path.read_bytes() == expected[key], ("Changed installed source", key))
        seen.add(key)
    require(seen == expected.keys(), ("Missing installed sources", sorted(expected.keys() - seen)))
    return len(seen)


def check(version, package):
    root = version.resolve(strict=True)
    pack = digest(package)
    require(pack in PACKS, "Expected an unmodified 11.2, 14 or 15 pack")
    exe = root / "horizon-client.exe"
    manifest = root / "native-mods.json"
    require((root / ".installed").is_file() and exe.is_file(), "Incomplete installation")
    record = json.loads(manifest.read_bytes())
    require(record["rust_target"] == "x86_64-pc-windows-gnu" and record["profile"] == "optimized"
            and record["route"] == "prebuilt", "Expected optimized Windows prebuilt route")
    sources = paired_sources(record, allow_timing=True)
    require(sources == PACKS[pack], "Pack does not match installed mods")
    verify_libraries(record, exe, sources)
    installed = root / "horizon-native-mods"
    regular_dir(installed)
    require({d.name for d in installed.iterdir()} == set(sources), "Different native mod list")
    counts = {}
    with ZipFile(package) as z:
        for name in z.namelist():
            if not name.startswith("horizon-native-mods/") or not name.endswith(".hmod"):
                continue
            blob = BytesIO(z.read(name))
            metadata, source = package_source_digest(blob)
            mod = metadata["id"]
            require(mod not in counts and sources[mod] == (metadata["version"], source),
                    ("Archive source does not match installed build", mod))
            with ZipFile(blob) as inner:
                files = {item.filename: inner.read(item) for item in inner.infolist() if not item.is_dir()}
            counts[mod] = compare_tree(installed / mod, files)
    require(counts.keys() == sources.keys(), "Missing native archive")
    return dict(build=root.name, pack_sha256=pack, native_sources=sources, verified_files=counts,
                exe_sha256=digest(exe), manifest_sha256=digest(manifest),
                libraries={lib["file"]: lib["sha256"] for lib in record["libraries"]})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("version", type=Path)
    parser.add_argument("pack", type=Path)
    args = parser.parse_args()
    print(json.dumps(check(args.version, args.pack), indent=2))
