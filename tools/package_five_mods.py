"""Assemble the five tested archives without changing any embedded license or content."""
import argparse
import hashlib
from pathlib import Path
import tomllib
from zipfile import ZipFile, ZipInfo

from package_ae2_timing import ARCHIVE_SHA
from test_ae2_processing_return import FOUNDRY_SHA
from test_combined_partners import TIMING, partners

JEI_SHA = "18fc8ef122e4ea077e44ab7852a6f0d78a23d1a935403e9388940fcce2a54e28"
NATIVE = dict(ironfurnaces_foundry=FOUNDRY_SHA, ae2_horizon=ARCHIVE_SHA, jei_hzn=JEI_SHA)


def build(archives, partners_dir, output):
    files = {}
    for name, (version, _) in TIMING.items():
        path = archives / f"{name}-{version}.hmod"
        files["horizon-native-mods/" + path.name] = (path, name, version, NATIVE[name])
    for name, version, sha in partners(TIMING):
        path = partners_dir / (name + ".hmod")
        files["horizon-mods/" + path.name] = (path, name, version, sha)
    payload = {}
    for dest, (path, name, version, sha) in sorted(files.items()):
        data = path.read_bytes()
        if hashlib.sha256(data).hexdigest() != sha:
            raise ValueError("Wrong archive for " + name)
        with ZipFile(path) as package:
            info = tomllib.loads(package.read("horizon-mod.toml").decode())
            if (info["id"], info["version"]) != (name, version) or package.testzip():
                raise ValueError("Invalid package " + name)
            if not package.read("LICENSE"):
                raise ValueError("Missing license for " + name)
        payload[dest] = data
    guide = Path(__file__).resolve().parents[1] / "docs/FOUNDRY-FIVE-MODS.md"
    payload["README.md"] = guide.read_text(encoding="utf-8").encode()
    payload["SHA256SUMS.txt"] = "".join(
        f"{hashlib.sha256(data).hexdigest()}  {dest}\n" for dest, data in payload.items()
    ).encode()
    with ZipFile(output, "x") as bundle:
        for name, data in payload.items():
            entry = ZipInfo(name)
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            bundle.writestr(entry, data)
    print(output.name, hashlib.sha256(output.read_bytes()).hexdigest())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archives", type=Path, help="directory with three versioned native preview archives")
    parser.add_argument("partners", type=Path, help="directory with jade_horizon.hmod and vastores.hmod")
    parser.add_argument("output", type=Path, help="new zip file")
    args = parser.parse_args()
    build(args.archives, args.partners, args.output)
