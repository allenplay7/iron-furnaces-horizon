"""Verify the narrow page controls against the original 11.1 stack."""
from argparse import ArgumentParser
import hashlib
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory

from check_native_build import digest
from package_page_controls import ARCHIVE, EARLIER, ORIGINAL, VERSION, build
from smoke import require
from test_transfer_notice import contents, unpack

PREVIOUS = "7df8eb987e387b74a7fad1deab57dbc9e2363790300473a0dbd251c19d71ecdf"
PACKAGE = "f15525aae24c8123dd464ddcbea7292c317167be64b309391d160bb2204c4693"


def check_pages(previous, current):
    require(digest(previous) == PREVIOUS and digest(current) == PACKAGE, "Wrong five-mod archive")
    before, original = unpack(previous, EARLIER)
    after, revised = unpack(current, VERSION)
    require(before == after, "A non-viewer mod changed")
    require(hashlib.sha256(original).hexdigest() == ORIGINAL and
            hashlib.sha256(revised).hexdigest() == ARCHIVE, "Wrong viewer")
    old, new = (contents(BytesIO(blob)) for blob in (original, revised))
    require(old.keys() == new.keys(), "Viewer file set changed")
    changed = {key for key in old if old[key] != new[key]}
    require(changed == {"NOTICE", "horizon-mod.toml", "src/render.rs"}, changed)
    require(new["NOTICE"].startswith(old["NOTICE"]), "Lost attribution")
    head, tail = b"fn page_row(", b"fn draw_item("
    require(old["src/render.rs"].split(head)[0] == new["src/render.rs"].split(head)[0] and
            old["src/render.rs"].split(tail)[1] == new["src/render.rs"].split(tail)[1],
            "Rendering changed outside the page controls")
    with TemporaryDirectory() as directory:
        source = Path(directory) / "viewer.hmod"
        target = Path(directory) / "updated.hmod"
        source.write_bytes(original)
        build(source, target)
        require(target.read_bytes() == revised, "Rebuilt viewer differs")
    print("Reproduced the viewer. The only Rust change is in the page row.")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("previous", type=Path)
    parser.add_argument("current", type=Path)
    args = parser.parse_args()
    check_pages(args.previous, args.current)
