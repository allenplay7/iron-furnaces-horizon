"""Pair the unchanged AE2 implementation with Foundry dev.12."""
import argparse
from pathlib import Path
from zipfile import ZipFile, ZipInfo

from check_native_build import digest, package_source_digest
import package_ae2_hints as previous
from package_stock_terminal import replace

VERSION = "0.8.6-preview.8+foundry.12"
ARCHIVE = "e21404967f2c16823472409f930fad61581aee00279c51d7a0da20f5ddc4d0a8"
SOURCE = "dbbb61b3987b49b5ddbd477eb62ee37f5f526c1594160012e90b6c68f7212284"


def build(source, dest):
    if digest(source) != previous.ARCHIVE:
        raise ValueError("Expected the original +foundry.11 AE2 package")
    with ZipFile(source) as base:
        files = {name: base.read(name) for name in base.namelist()}
    for key in ("Cargo.toml", "Cargo.lock", "horizon-mod.toml"):
        files[key] = replace(files[key], previous.VERSION.encode(), VERSION.encode())
    key = "horizon-mod.toml"
    files[key] = replace(files[key], b"0.3.5-dev.11", b"0.3.5-dev.12", 2)
    files["NOTICE"] += b"Local preview 12. Pin Foundry dev.12 for Creative augment swaps. No AE2 code changes.\n"
    with ZipFile(dest, "x") as z:
        for name, content in sorted(files.items()):
            entry = ZipInfo(name)
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            z.writestr(entry, content)
    actual = digest(dest), package_source_digest(dest)[1]
    print(dest.name, *actual)
    if actual != (ARCHIVE, SOURCE):
        raise ValueError("AE2 package identity changed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    build(args.source, args.output / f"ae2_horizon-{VERSION}.hmod")
