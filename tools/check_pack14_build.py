"""Verify the exact native archives and all launcher libraries used in pack 14."""
import argparse
import json
from pathlib import Path

from check_native_build import digest as sha256, package_source_digest
from package_ae2_timing import verify_libraries
from smoke import require
from test_hosted_client import provenance


def check_build(folder, engine, foundry, target):
    """Bind all three launcher inputs to the native artifacts shipped in pack 14."""
    from rebuild_pack_14 import EXPECTED, REOPEN

    require(sha256(foundry) == EXPECTED["ironfurnaces_foundry"], "Expected standalone dev.14")
    hashes = {}
    for name, (version, source) in REOPEN.items():
        archive = folder / f"{name}-{version}.hmod"
        hashes[name] = sha256(archive)
        require(hashes[name] == EXPECTED[name], ("Unexpected pack 14 archive", name))
        manifest, actual = package_source_digest(archive)
        require((manifest["id"], manifest["version"], actual) == (name, version, source),
                ("Unexpected pack 14 source", name))
    require(target in ("client", "server") and engine.is_file(), "Missing native executable")
    provenance(engine, target)
    record = json.loads(engine.with_name("native-mods.json").read_bytes())
    mods = record["mods"]
    require(not record["left_out"] and len(mods) == len(REOPEN)
            and {m["id"]: (m["version"], m["sha256"]) for m in mods} == REOPEN,
            "Expected the three pack 14 native mods")
    verify_libraries(record, engine, REOPEN)
    return hashes, REOPEN


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", choices=("client", "server"))
    for key in ("directory", "binary", "foundry"):
        parser.add_argument(key, type=Path)
    args = parser.parse_args()
    hashes, sources = check_build(args.directory, args.binary, args.foundry, args.target)
    print(json.dumps(dict(target=args.target, archives=hashes, sources=sources), indent=2))
