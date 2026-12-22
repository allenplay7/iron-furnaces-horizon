"""Verify exactly which files changed between the two Foundry preview packages."""
import argparse
import hashlib
import json
from pathlib import Path
import zipfile

PRIOR = "32ce06a0108184e4ea88db43c037f71ca66fe23e33a19aa3da93847caf4581ce"
CURRENT = "9385cdb3405404e0a470375417122993633ab158c888f48224d2dec94487e25c"
GENERATION = "0370d0e343f6fe909ea7b9f8a65fb52d4a76ecc756bdf3f54c30c87b23334ee4"
WATER = "52ef849ffe596683be35d5eacc0262ef111badf6d237c7c4c5962ef6c0e7badf"
TICKETS = "45465226d7f2c9fb441991e396aaf4cf575431c0f73028167dfdab2daa75804a"
VERSION_FILES = {"Cargo.toml", "horizon-mod.toml", "Cargo.lock"}
NOTICE = "NOTICE-MODIFICATIONS.md"


def files(path, expected):
    if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
        raise ValueError(f"Unexpected package digest for {path.name}")
    with zipfile.ZipFile(path) as archive:
        if len(archive.namelist()) != 584 or len(set(archive.namelist())) != 584:
            raise ValueError("Expected 584 unique entries")
        return {name: archive.read(name) for name in archive.namelist()}


def compare(prior, current, *, generation=False, water=False, tickets=False):
    if prior.keys() != current.keys():
        raise ValueError("Package file list changed")
    updates = {key for key in prior if prior[key] != current[key]}
    implementation = "src/runtime.rs" if generation else "src/ui.rs"
    if tickets:
        implementation = "src/network.rs"
    if water:
        implementation = "data/ironfurnaces/horizon/block/crystal_furnace.json"
        expected = json.loads(prior[implementation])
        expected["state_properties"]["waterlogged"] = {"type": "boolean"}
        expected["default_state"]["waterlogged"] = "false"
        if json.loads(current[implementation]) != expected:
            raise ValueError("Unexpected Crystal Furnace property changes")
    if updates != VERSION_FILES | {NOTICE, implementation}:
        raise ValueError(f"Unexpected changes: {sorted(updates)}")
    old, new = (b"0.3.5-dev.6", b"0.3.5-dev.7") if generation else (b"0.3.5-dev.5", b"0.3.5-dev.6")
    if water:
        old, new = b"0.3.5-dev.7", b"0.3.5-dev.8"
    if tickets:
        old, new = b"0.3.5-dev.8", b"0.3.5-dev.9"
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
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--tickets", action="store_true", help="check the dev.8 to dev.9 ownership fix")
    mode.add_argument("--water", action="store_true", help="check the dev.7 to dev.8 waterlogging change")
    mode.add_argument("--generation", action="store_true", help="check the dev.6 to dev.7 runtime fix")
    args = parser.parse_args()
    old, new = (CURRENT, GENERATION) if args.generation else (PRIOR, CURRENT)
    if args.water:
        old, new = GENERATION, WATER
    if args.tickets:
        old, new = WATER, TICKETS
    print("Changed files:", ", ".join(compare(files(args.prior, old), files(args.current, new),
                                               generation=args.generation, water=args.water, tickets=args.tickets)))
