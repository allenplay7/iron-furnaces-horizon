"""Compare both complete packs and verify the furnace title patch boundaries."""
from argparse import ArgumentParser
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory

from check_native_build import digest
from check_ui_delta import compare
from package_ae2_swaps import VERSION as OLD_AE
from package_ae2_names import VERSION as NEW_AE, build
from package_page_controls import VERSION
from smoke import require
from test_swaps_package import PACKAGE as PREVIOUS
from test_transfer_notice import contents, unpack


PACKAGE = "cf4bd5593c9506fcfe9706987bab86717f78e045cb5404bcd4e3bd277f547450"


def check(previous, current):
    require(digest(previous) == PREVIOUS and digest(current) == PACKAGE, "Wrong pack checksum")
    before, old_viewer = unpack(previous, VERSION)
    after, new_viewer = unpack(current, VERSION)
    require(old_viewer == new_viewer, "JEI package changed")
    root = "horizon-native-mods/"
    old = before.pop(root + "ironfurnaces_foundry-0.3.5-dev.12.hmod")
    new = after.pop(root + "ironfurnaces_foundry-0.3.5-dev.13.hmod")
    changed = compare(contents(BytesIO(old)), contents(BytesIO(new)), names=True)
    old_ae = before.pop(root + f"ae2_horizon-{OLD_AE}.hmod")
    new_ae = after.pop(root + f"ae2_horizon-{NEW_AE}.hmod")
    require(before == after and len(after) == 2, "Jade or Vast Ores changed")
    original, revised = (contents(BytesIO(data)) for data in (old_ae, new_ae))
    require(original.keys() == revised.keys(), "AE2 file list changed")
    updates = {key for key in original if original[key] != revised[key]}
    require(updates == {"horizon-mod.toml", "Cargo.lock", "Cargo.toml", "NOTICE"}, updates)
    require(revised["NOTICE"].startswith(original["NOTICE"]), "AE2 attribution changed")
    with TemporaryDirectory() as scratch:
        source, dest = (Path(scratch) / name for name in ("previous.hmod", "rebuilt.hmod"))
        source.write_bytes(old_ae)
        build(source, dest)
        require(dest.read_bytes() == new_ae, "Rebuilt AE2 differs")
    print("Foundry", changed)
    print("AE2", sorted(updates))
    print("Verified both ZIPs and embedded checksums. JEI, Jade and Vast Ores match.")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("previous", type=Path)
    parser.add_argument("current", type=Path)
    args = parser.parse_args()
    check(args.previous, args.current)
