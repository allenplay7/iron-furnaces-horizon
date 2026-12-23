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
LIGHT = "4afaa6a617f84daca393276f3db3bc508994d3dffdd5a0d39d247c78cb29e4b0"
HINTS = "d016331583e21164d651d05cc8cc3c64d0ddb24187caee4061445bfe429b8fa3"
SWAPS = "6d475136c4650d751bddf1ca7ea27a886133a7372a939ad7dd6710927cf31d98"
NAMES = "03136c069438c063e07a2d6edcfcf27c292e139f9d3083931e20ecc42bf3c482"
VERSION_FILES = {"Cargo.toml", "horizon-mod.toml", "Cargo.lock"}
NOTICE = "NOTICE-MODIFICATIONS.md"


def files(path, expected):
    if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
        raise ValueError(f"Unexpected package digest for {path.name}")
    with zipfile.ZipFile(path) as archive:
        if len(archive.namelist()) != 584 or len(set(archive.namelist())) != 584:
            raise ValueError("Expected 584 unique entries")
        return {name: archive.read(name) for name in archive.namelist()}


def compare(prior, current, *, generation=False, water=False, tickets=False, light=False, hints=False, swaps=False, names=False):
    if prior.keys() != current.keys():
        raise ValueError("Package file list changed")
    updates = {key for key in prior if prior[key] != current[key]}
    implementation = "src/runtime.rs" if generation else "src/ui.rs"
    if swaps:
        implementation = "src/tools.rs"
    if tickets:
        implementation = "src/network.rs"
    if water:
        implementation = "data/ironfurnaces/horizon/block/crystal_furnace.json"
        expected = json.loads(prior[implementation])
        expected["state_properties"]["waterlogged"] = {"type": "boolean"}
        expected["default_state"]["waterlogged"] = "false"
        if json.loads(current[implementation]) != expected:
            raise ValueError("Unexpected Crystal Furnace property changes")
    blocks = {"src/mixins/machine_open.rs"} if names else set()
    if light:
        implementation = "src/runtime.rs"
        blocks = {n for n in prior if n.startswith("data/ironfurnaces/horizon/block/") and
                  n.endswith("_furnace.json")}
        if len(blocks) != 13:
            raise ValueError("Expected 13 furnaces")
        for key in blocks:
            expected = json.loads(prior[key])
            expected["state_properties"]["light_mode"] = {"type": "enum", "values": ["legacy", "normal", "off"]}
            expected["default_state"]["light_mode"] = "legacy"
            expected["state_light"] = {"properties": ["lit", "light_mode"],
                                       "values": {"true,legacy": 13, "true,normal": 14}, "default": 0}
            if json.loads(current[key]) != expected:
                raise ValueError(f"Unexpected light definition in {key}")
    if hints:
        language = "assets/ironfurnaces/lang/en_us.json"
        before, after = (json.loads(files[language]) for files in (prior, current))
        added = set(after) - set(before)
        if len(added) != 29 or not all(k.startswith("gui.ironfurnaces.hint_") and after[k] for k in added):
            raise ValueError("Expected 29 localized inventory hints")
        if not before.items() <= after.items():
            raise ValueError("Existing translations changed")
        blocks.update({language, "src/lib.rs"})
    if updates != VERSION_FILES | {NOTICE, implementation} | blocks:
        raise ValueError(f"Unexpected changes: {sorted(updates)}")
    old, new = (b"0.3.5-dev.6", b"0.3.5-dev.7") if generation else (b"0.3.5-dev.5", b"0.3.5-dev.6")
    if water:
        old, new = b"0.3.5-dev.7", b"0.3.5-dev.8"
    if tickets:
        old, new = b"0.3.5-dev.8", b"0.3.5-dev.9"
    if light:
        old, new = b"0.3.5-dev.9", b"0.3.5-dev.10"
    if hints:
        old, new = b"0.3.5-dev.10", b"0.3.5-dev.11"
    if swaps:
        old, new = b"0.3.5-dev.11", b"0.3.5-dev.12"
    if names:
        old, new = b"0.3.5-dev.12", b"0.3.5-dev.13"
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
    mode.add_argument("--names", action="store_true", help="check dev.12 to dev.13 named furnaces")
    mode.add_argument("--swaps", action="store_true", help="check dev.11 to dev.12 Creative augment swaps")
    mode.add_argument("--hints", action="store_true", help="check the dev.10 to dev.11 inventory hints")
    mode.add_argument("--light", action="store_true", help="check the dev.9 to dev.10 light fix")
    mode.add_argument("--tickets", action="store_true", help="check the dev.8 to dev.9 ownership fix")
    mode.add_argument("--water", action="store_true", help="check the dev.7 to dev.8 waterlogging change")
    mode.add_argument("--generation", action="store_true", help="check the dev.6 to dev.7 runtime fix")
    args = parser.parse_args()
    old, new = (CURRENT, GENERATION) if args.generation else (PRIOR, CURRENT)
    if args.water:
        old, new = GENERATION, WATER
    if args.tickets:
        old, new = WATER, TICKETS
    if args.light:
        old, new = TICKETS, LIGHT
    if args.hints:
        old, new = LIGHT, HINTS
    if args.swaps:
        old, new = HINTS, SWAPS
    if args.names:
        old, new = SWAPS, NAMES
    print("Changed files:", ", ".join(compare(files(args.prior, old), files(args.current, new),
                                               generation=args.generation, water=args.water,
                                               tickets=args.tickets, light=args.light, hints=args.hints, swaps=args.swaps, names=args.names)))
