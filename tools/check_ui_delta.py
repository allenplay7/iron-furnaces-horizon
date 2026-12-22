"""Verify exactly which files changed between the two Foundry preview packages."""
import argparse
import hashlib
from pathlib import Path
import zipfile

PRIOR = "32ce06a0108184e4ea88db43c037f71ca66fe23e33a19aa3da93847caf4581ce"
CURRENT = "9385cdb3405404e0a470375417122993633ab158c888f48224d2dec94487e25c"
VERSION_FILES = {"Cargo.toml", "horizon-mod.toml", "Cargo.lock"}
NOTICE = "NOTICE-MODIFICATIONS.md"


def files(path, expected):
    if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
        raise ValueError(f"Unexpected package digest for {path.name}")
    with zipfile.ZipFile(path) as archive:
        if len(archive.namelist()) != 584 or len(set(archive.namelist())) != 584:
            raise ValueError("Expected 584 unique entries")
        return {name: archive.read(name) for name in archive.namelist()}


def compare(prior, current):
    if prior.keys() != current.keys():
        raise ValueError("Package file list changed")
    updates = {key for key in prior if prior[key] != current[key]}
    if updates != VERSION_FILES | {NOTICE, "src/ui.rs"}:
        raise ValueError(f"Unexpected changes: {sorted(updates)}")
    for key in VERSION_FILES:
        if prior[key].replace(b"0.3.5-dev.5", b"0.3.5-dev.6", 1) != current[key]:
            raise ValueError(f"Unexpected manifest change in {key}")
    if not current[NOTICE].startswith(prior[NOTICE]):
        raise ValueError("Missing earlier modification credits")
    return sorted(updates)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("prior", type=Path)
    parser.add_argument("current", type=Path)
    args = parser.parse_args()
    print("Changed files:", ", ".join(compare(files(args.prior, PRIOR), files(args.current, CURRENT))))
