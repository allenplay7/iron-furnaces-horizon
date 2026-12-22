"""Assemble the five tested archives without changing any embedded license or content."""
import argparse
import hashlib
from pathlib import Path
import tomllib
from zipfile import ZipFile, ZipInfo

from package_ae2_timing import ARCHIVE_SHA
from test_ae2_processing_return import FOUNDRY_SHA
from package_stock_terminal import JEI_SHA, STOCK_ARCHIVE, VIEWER_ARCHIVE
from test_combined_partners import STOCK, TIMING, partners

NATIVE = dict(ironfurnaces_foundry=FOUNDRY_SHA, ae2_horizon=ARCHIVE_SHA, jei_hzn=JEI_SHA)


def build(archives, partners_dir, output, *, stock=False):
    sources = STOCK if stock else TIMING
    native = dict(NATIVE, ae2_horizon=STOCK_ARCHIVE, jei_hzn=VIEWER_ARCHIVE) if stock else NATIVE
    files = {}
    for name, (version, _) in sources.items():
        path = archives / f"{name}-{version}.hmod"
        files["horizon-native-mods/" + path.name] = (path, name, version, native[name])
    for name, version, sha in partners(sources):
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
    readme = guide.read_text(encoding="utf-8")
    if stock:
        for name in ("ae2_horizon", "jei_hzn"):
            readme = readme.replace(TIMING[name][0], STOCK[name][0])
        readme += "\n" + guide.with_name("FOUNDRY-STOCK-MENU.md").read_text(encoding="utf-8")
    payload["README.md"] = readme.encode()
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
    parser.add_argument("--stock", action="store_true", help="use the paired stock terminal previews")
    args = parser.parse_args()
    build(args.archives, args.partners, args.output, stock=args.stock)
