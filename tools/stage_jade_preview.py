"""Stage a private test adaptation of Pierddev's Jade for Horizon 0.1.3.

Original project and adaptation use CC-BY-NC-SA-4.0. Retain all notices.
Changes for Foundry testing: retarget the SDK and recognize CookTotal.
Rebuild with cargo horizon-mod build --wasm before running the fixture.
"""
import argparse
import hashlib
from pathlib import Path
import zipfile


def stage(package, dest):
    if hashlib.sha256(package.read_bytes()).hexdigest() != "5f845a73d672479d703c5b042b153403b8f97bff01c5afa103ad25c4db508fe0":
        raise ValueError("Expected the pinned registry file for Jade for Horizon 0.1.3")
    dest.mkdir(parents=True, exist_ok=False)
    with zipfile.ZipFile(package) as archive:
        for name in archive.namelist():
            archive.extract(name, dest)
    for file, before, after in (
        ("Cargo.toml", b"7ec3f5b46c2cd06bff377e8080bffef3e7edff19", b"c666da0ce8ba97d5542e9d321d40f9df10455e29"),
        ("src/server.rs", b'int(&data, "CookTimeTotal")',
         b'int(&data, "CookTimeTotal").or_else(|| int(&data, "CookTotal"))'),
    ):
        path = dest / file
        data = path.read_bytes()
        if data.count(before) != 1:
            raise ValueError(f"Unexpected contents of {file}")
        path.write_bytes(data.replace(before, after))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("package", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    stage(args.package, args.destination)
