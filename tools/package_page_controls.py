"""Patch the narrow JEI page row in the exact five-mod 11.1 release."""
import argparse
from pathlib import Path
from zipfile import ZipFile, ZipInfo

from check_native_build import digest, package_source_digest
from package_stock_terminal import replace
from package_transfer_notice import ARCHIVE as ORIGINAL, VERSION as EARLIER

VERSION = "0.10.12+foundry.11.2"
ARCHIVE = "d0bfa782fc3c7353b6b909edb1db12056b87582e8f8435eeba40c48f8b29529f"
SOURCE = "b0a6d0c54c8a1cf0197f9da78c05257222d6c83e4606286cbeffb1926a64ceeb"


def patch(files):
    files["horizon-mod.toml"] = replace(files["horizon-mod.toml"], EARLIER.encode(), VERSION.encode())
    files["NOTICE"] += (b"Local preview 11.2. Keep JEI page buttons and the counter separate "
                        b"on narrow sidebars. Match hit areas to the rendered buttons.\n")
    key = "src/render.rs"
    files[key] = replace(files[key], b"""    draw.fill(
        [x + h - 2.0, y + 1.0, (w - 2.0 * h + 4.0).max(0.0), h - 2.0],
        0x3000_0000,
    );
    center(draw, &format!("{}/{}", page + 1, pages), rect, WHITE);""",
                         b"""    // Keep the buttons in fixed positions while the page number changes.
    // A three-column list has 54 pixels. Leave 34 for the label and shadow.
    let button_width = if w < 72.0 { (w * 0.5).min(10.0) } else { h - 2.0 };
    let space = w - 2.0 * button_width;
    if space > 0.0 {
        draw.fill([x + button_width, y + 1.0, space, h - 2.0], 0x3000_0000);
        let counter = format!("{}/{}", page + 1, pages);
        if draw.text_width(&counter) + 2.0 <= space {
            center(draw, &counter, rect, WHITE);
        } else {
            let current = (page + 1).to_string();
            if draw.text_width(&current) + 2.0 <= space {
                center(draw, &current, rect, WHITE);
            }
        }
    }""")
    files[key] = replace(files[key], b'(w - h + 2.0, "icons/arrow_next_v2", 1)',
                         b'(w - button_width, "icons/arrow_next_v2", 1)')
    files[key] = replace(files[key], b'let button_rect = [x + dx, y + 1.0, h - 2.0, h - 2.0];',
                         b'let button_rect = [x + dx, y + 1.0, button_width, h - 2.0];')


def build(source, dest):
    if digest(source) != ORIGINAL:
        raise ValueError("Expected the exact JEI +foundry.11.1 archive")
    with ZipFile(source) as z:
        files = {key: z.read(key) for key in z.namelist()}
    patch(files)
    with ZipFile(dest, "x") as z:
        for key, data in sorted(files.items()):
            entry = ZipInfo(key)
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            z.writestr(entry, data)
    identity = digest(dest), package_source_digest(dest)[1]
    print(*identity)
    if identity != (ARCHIVE, SOURCE):
        raise ValueError("Unexpected patched viewer identity")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    args.destination.mkdir(parents=True, exist_ok=True)
    build(args.source, args.destination / f"jei_hzn-{VERSION}.hmod")
