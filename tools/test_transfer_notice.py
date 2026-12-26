"""Verify the delta between the complete 11 and 11.1 distributions."""
import argparse
import hashlib
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from check_native_build import digest, package_source_digest
from package_ae2_hints import JEI_ARCHIVE, JEI_VERSION
from package_transfer_notice import ARCHIVE, SOURCE, VERSION, build
from smoke import require

ORIGINAL = "cb65b1e659b26d1aba96c349198c28e4d46ed6797405818538e9e7434fd7202e"


def contents(path):
    with ZipFile(path) as archive:
        require(not archive.testzip(), "Unreadable archive member")
        files = {k: archive.read(k) for k in archive.namelist()}
        require(len(files) == len(archive.namelist()), "Duplicate archive member")
    return files


def unpack(bundle, version):
    items = contents(bundle)
    sums = items.pop("SHA256SUMS.txt").decode("ascii").splitlines()
    require(sorted(sums) == sorted(f"{hashlib.sha256(v).hexdigest()}  {k}"
                                    for k, v in items.items()), "Incorrect checksum list")
    require(version in items.pop("README.md").decode("utf-8"), "Wrong install guide")
    require(len(items) == 5, "Expected five packages")
    viewer = items.pop(f"horizon-native-mods/jei_hzn-{version}.hmod")
    return items, viewer


def check(previous, current):
    require(digest(previous) == ORIGINAL, "Expected the original local pack 11 digest")
    first, old = unpack(previous, JEI_VERSION)
    second, new = unpack(current, VERSION)
    require(first == second, "Unrelated mod changed")
    require(hashlib.sha256(old).hexdigest() == JEI_ARCHIVE
            and hashlib.sha256(new).hexdigest() == ARCHIVE, "Unexpected viewer archive")
    old_files, new_files = (contents(BytesIO(blob)) for blob in (old, new))
    require(old_files.keys() == new_files.keys(), "Changed viewer file set")
    changed = {key for key in old_files if old_files[key] != new_files[key]}
    require(changed == {"horizon-mod.toml", "NOTICE", "src/ui.rs", "src/render.rs"}, changed)
    require(new_files["NOTICE"].startswith(old_files["NOTICE"]), "Lost viewer attribution")
    require(new_files["src/ui.rs"] == old_files["src/ui.rs"].replace(
        b'Ok(Some(format!("Transfer requested: {id}")))', b'Ok(Some("Transfer requested".to_owned()))'),
        "Transfer dispatch or input handling changed")
    with TemporaryDirectory() as folder:
        source, rebuilt = Path(folder) / "old.hmod", Path(folder) / "new.hmod"
        source.write_bytes(old)
        build(source, rebuilt)
        require(rebuilt.read_bytes() == new and package_source_digest(rebuilt)[1] == SOURCE,
                "Viewer did not reproduce")
        source.write_bytes(new)
        try:
            build(source, Path(folder) / "wrong.hmod")
        except ValueError as error:
            require("Expected the exact" in str(error), error)
        else:
            raise AssertionError("Already patched input was accepted")
    print("Reproduced the viewer and verified all five packages, licenses and checksums.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("previous", type=Path)
    parser.add_argument("current", type=Path)
    args = parser.parse_args()
    check(args.previous, args.current)
