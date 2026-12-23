"""Assemble the optional seven-mod pack from two verified archives."""
import argparse
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZipInfo

import package_depths as recipes
from check_native_build import digest
from rebuild_pack_14 import PACKAGE
from smoke import ROOT, require

LINK = "9e9ef16c68f8664ff987037fbf9f1142a1eeb6afe21e0413e65bb342b58e9d97"
PROVIDER = "vastdepths-0.4.2.hmod"
ZIP = "Iron-Furnaces-Vast-Depths-14.zip"


def build(base, provider, output):
    require(digest(base) == PACKAGE, "Expected five-mod pack 14")
    with ZipFile(base) as z:
        files = {name: z.read(name) for name in z.namelist() if name.endswith(".hmod")}
        guide = z.read("README.md").decode()
    with TemporaryDirectory() as temp:
        addon = Path(temp) / recipes.ARCHIVE
        recipes.build(provider, addon)
        require(digest(addon) == LINK, "Unexpected add-on hash")
        files["horizon-mods/" + addon.name] = addon.read_bytes()
    files["horizon-mods/" + PROVIDER] = provider.read_bytes()
    require(len(files) == 7 and sha256(files["horizon-mods/" + PROVIDER]).hexdigest() == recipes.DEPTHS,
            "Invalid provider or file count")
    guide = (guide.replace("Jade and Vast Ores", "Jade, Vast Ores and Vast Depths", 1)
             .replace("five .hmod", "seven .hmod").replace("five mods", "seven mods")
             .replace("same two ordinary", "same four ordinary")
             .replace("## Try the silver recipe", """| horizon-mods | Vast Depths | 0.4.2 |
| horizon-mods | Foundry recipes for Vast Depths | 0.1.0 |

See [the three additional crafting tiers](VAST-DEPTHS.md) for recipes and credits.

## Try the silver recipe""").replace("0.4.1 |\n\n|", "0.4.1 |\n|"))
    guide = guide[:guide.index("Allthemodium, Vibranium and Unobtainium crafting")]
    files["README.md"] = (guide.rstrip() + "\n").encode()
    files["VAST-DEPTHS.md"] = (ROOT / "docs/FOUNDRY-DEPTHS.md").read_text(encoding="utf-8").encode()
    files["SHA256SUMS.txt"] = "".join(f"{sha256(data).hexdigest()}  {name}\n"
                                      for name, data in sorted(files.items())).encode()
    with ZipFile(output, "x") as z:
        for name, data in sorted(files.items()):
            info = ZipInfo(name)
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            z.writestr(info, data)
    print(output.name, digest(output))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for param in ("base", "provider", "output"):
        parser.add_argument(param, type=Path)
    args = parser.parse_args()
    build(args.base, args.provider, args.output)
