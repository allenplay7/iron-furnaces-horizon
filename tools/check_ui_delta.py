"""Verify exactly which files changed between the two Foundry preview packages."""
import argparse
import hashlib
from pathlib import Path
import zipfile

PRIOR = "32ce06a0108184e4ea88db43c037f71ca66fe23e33a19aa3da93847caf4581ce"
CURRENT = "9385cdb3405404e0a470375417122993633ab158c888f48224d2dec94487e25c"
GENERATION = "0370d0e343f6fe909ea7b9f8a65fb52d4a76ecc756bdf3f54c30c87b23334ee4"
VERSION_FILES = {"Cargo.toml", "horizon-mod.toml", "Cargo.lock"}
NOTICE = "NOTICE-MODIFICATIONS.md"


def files(path, expected):
    if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
        raise ValueError(f"Unexpected package digest for {path.name}")
    with zipfile.ZipFile(path) as archive:
        if len(archive.namelist()) != 584 or len(set(archive.namelist())) != 584:
            raise ValueError("Expected 584 unique entries")
        return {name: archive.read(name) for name in archive.namelist()}


def compare(prior, current, *, generation=False):
    if prior.keys() != current.keys():
        raise ValueError("Package file list changed")
    updates = {key for key in prior if prior[key] != current[key]}
    implementation = "src/runtime.rs" if generation else "src/ui.rs"
    if updates != VERSION_FILES | {NOTICE, implementation}:
        raise ValueError(f"Unexpected changes: {sorted(updates)}")
    old, new = (b"0.3.5-dev.6", b"0.3.5-dev.7") if generation else (b"0.3.5-dev.5", b"0.3.5-dev.6")
    for key in VERSION_FILES:
        if prior[key].replace(old, new, 1) != current[key]:
            raise ValueError(f"Unexpected manifest change in {key}")
    if not current[NOTICE].startswith(prior[NOTICE]):
        raise ValueError("Missing earlier modification credits")
    return sorted(updates)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("prior", type=Path)
    parser.add_argument("current", type=Path)
    parser.add_argument("--generation", action="store_true", help="check the dev.6 to dev.7 runtime fix")
    args = parser.parse_args()
    old, new = (CURRENT, GENERATION) if args.generation else (PRIOR, CURRENT)
    print("Changed files:", ", ".join(compare(files(args.prior, old), files(args.current, new),
                                               generation=args.generation)))
