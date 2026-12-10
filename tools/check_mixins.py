"""Check manifest mixin targets against an official SDK function index."""
import argparse
import hashlib
import json
from pathlib import Path
import tarfile
import tomllib


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sdk", type=Path, required=True, help="sdk.json verified by cargo horizon-mod build")
    parser.add_argument("--build-data", type=Path, required=True, help="SDK build-data.tar.xz")
    args = parser.parse_args()
    manifest_path = Path(__file__).resolve().parents[1] / "native-v3/horizon-mod.toml"
    native = tomllib.loads(manifest_path.read_text())["native"]
    sdk = json.loads(args.sdk.read_text())
    asset = sdk["assets"]["build-data.tar.xz"]
    if args.build_data.stat().st_size != asset["size"]:
        raise SystemExit("SDK build-data archive size mismatch")
    if hashlib.sha256(args.build_data.read_bytes()).hexdigest() != asset["sha256"]:
        raise SystemExit("SDK build-data archive digest mismatch")
    with tarfile.open(args.build_data, "r:xz") as archive:
        entry = next(m for m in archive.getmembers() if m.name.removeprefix("./") == "functions.json")
        index = json.load(archive.extractfile(entry))
    if not native["horizon"] == sdk["build"]["commit"] == index["build"]["commit"]:
        raise SystemExit("SDK function index does not match the manifest's Horizon revision")
    missing = False
    for mixin in native["mixin"]:
        target = mixin["target"].replace("<'_>", "")
        found = index["functions"].get(target)
        print(f'{mixin["id"]}: {found["file"] if found else "missing " + target}')
        missing |= found is None
    if missing:
        raise SystemExit("At least one mixin target does not exist in the SDK function index")


if __name__ == "__main__":
    main()
