"""Build the JEI transfer notice fix from the exact pack 11 viewer."""
import argparse
from pathlib import Path
from zipfile import ZipFile, ZipInfo

from check_native_build import digest, package_source_digest
from package_ae2_hints import JEI_ARCHIVE, JEI_VERSION
from package_stock_terminal import replace

VERSION = "0.10.12+foundry.11.1"
ARCHIVE = "d135fe16d9c89a5478fa232a12d14809088bdcea50bc880907046c3f1b306fbf"
SOURCE = "a63e9cf83f763275e8f4fcfd0236fd4d6093c6e7ce3003a027266bc7d13c6299"


def patch(files):
    key = "horizon-mod.toml"
    files[key] = replace(files[key], JEI_VERSION.encode(), VERSION.encode())
    files["NOTICE"] += (b"\nLocal preview 11.1. Show a short neutral transfer request notice and "
                        b"fit long status messages to the screen. Recipe requests are unchanged.\n")
    files["src/ui.rs"] = replace(
        files["src/ui.rs"],
        b'Ok(Some(format!("Transfer requested: {id}")))',
        b'Ok(Some("Transfer requested".to_owned()))')
    files["src/render.rs"] = replace(
        files["src/render.rs"],
        b"                center(draw, status, [0.0, h - 18.0, w, 14.0], 0xffff_5555);",
        b"""                // Dispatch is asynchronous. Only acknowledge the request.
                let color = if status == "Transfer requested" { 0xffee_eeee } else { 0xffff_5555 };
                let width = (w - 12.0).max(0.0);
                if draw.text_width(status) <= width {
                    center(draw, status, [0.0, h - 18.0, w, 14.0], color);
                } else if draw.text_width("...") <= width {
                    let mut line = String::new();
                    for ch in status.chars() {
                        line.push(ch);
                        if draw.text_width(&line) + draw.text_width("...") > width {
                            line.pop();
                            break;
                        }
                    }
                    line.push_str("...");
                    center(draw, &line, [0.0, h - 18.0, w, 14.0], color);
                }""")


def build(source, dest):
    if digest(source) != JEI_ARCHIVE:
        raise ValueError("Expected the exact JEI +foundry.11 archive")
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
