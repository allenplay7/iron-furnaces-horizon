"""Prepare a private project-ID migration rehearsal. Never distribute this build."""
import argparse
import hashlib
from pathlib import Path
import zipfile

ORIGINAL = "e364bb5a7ab071dfad3356c03f3ece1ee7e86cf806df2fe4b977b75852858c21"
OLD = "0b14f8acfd97fa2c750e42795249dcc981178ca4"
TEST = "f1bb66f353cf67f2aa4665293fc75c8d91186fc7"


def stage(original, folder):
    if hashlib.sha256(original.read_bytes()).hexdigest() != ORIGINAL:
        raise ValueError("Expected the original ironfurnaces 0.3.2 package")
    folder.mkdir(parents=True, exist_ok=False)
    package = folder / "rehearsal-only.zip"
    with zipfile.ZipFile(original) as source, zipfile.ZipFile(package, "x") as target:
        for name in sorted(source.namelist()):
            data = source.read(name)
            if name == "horizon-mod.toml":
                if data.count(OLD.encode()) != 1:
                    raise ValueError("Unexpected old Horizon manifest")
                data = data.replace(OLD.encode(), TEST.encode())
            info = zipfile.ZipInfo(name)
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            target.writestr(info, data)
    with zipfile.ZipFile(package) as archive:
        archive.extractall(folder / "source")
    print(hashlib.sha256(package.read_bytes()).hexdigest())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("original", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    stage(args.original, args.destination)
