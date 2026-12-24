"""Assemble or check the exact native, five-mod and Vast Depths previews."""
import argparse
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile, ZipInfo

from build_trio15 import verify_archives
from package_depths import ARCHIVE, DEPTHS
from package_depths_pack import LINK, PROVIDER
from test_combined_partners import partners
from trio15_pins import EXPECTED, NAMES, PIN, SOURCES, ZIP_DIGESTS
from smoke import ROOT, require

PACKS = {3: "Iron-Furnaces-native-15.zip", 5: "Iron-Furnaces-five-mods-15.zip",
         7: "Iron-Furnaces-Vast-Depths-15.zip"}


def inputs(size):
    require(size in PACKS, "Choose 3, 5 or 7")
    files = {f"horizon-native-mods/{key}-{version}.hmod": EXPECTED[key]
             for key, version in NAMES.items()}
    if size >= 5:
        files.update({f"horizon-mods/{key}.hmod": value for key, _, value in partners(SOURCES)})
    if size == 7:
        files.update({"horizon-mods/" + PROVIDER: DEPTHS, "horizon-mods/" + ARCHIVE: LINK})
    require(len(files) == size, "Incomplete mod set")
    return files


def guide(size):
    lines = [f"# Iron Furnaces Foundry dev.15 · {size} mods", "",
             f"Use Minecraft Java 26.4.1 with Horizon Nightly 2026-12-23 (`{PIN}`).",
             "These are unsigned local previews. Review the embedded sources and notices before building.",
             "The native mods run with your local permissions.", "",
             "1. Use a new instance. Keep old worlds closed and back up your entire stopped instance.",
             "2. Copy the mod folders into that instance. Keep every .hmod intact.",
             f"3. Enable all {size} mods. Build the three native mods together using the launcher.",
             "4. Start a fresh world. If using a server, match every mod and build its server target separately.",
             "5. Open an Iron Furnace and search JEI for raw iron. Try smelting one item with coal.",
             "", "## Native mods", ""]
    lines += [f"- {key} {version}" for key, version in NAMES.items()]
    lines += ["", "Use these versions together. Do not mix them with December 20 builds.",
              "Enable the Generator augment to power an adjacent AE2 Energy Acceptor.",
              "Connect a Drive with an item cell and a Terminal. Supply coal before trying storage."]
    if size >= 5:
        lines += ["", "## Additional mods", ""]
        lines += [f"- {key} {version}" for key, version, _ in partners(SOURCES)]
        if size == 7:
            lines += ["- Vast Depths 0.4.2", "- Foundry recipes for Vast Depths 0.1.0",
                      "", "See [Vast Depths](VAST-DEPTHS.md) for the six additional recipes."]
        lines += ["", "Search JEI for raw silver, transfer it to an Iron Furnace and add fuel.",
                  "Look at the furnace to see Jade's inspection overlay."]
    lines += ["", "Each archive retains its license and credits. The native previews adapt Iron Furnaces",
              "by Astryxion, Applied Energistics 2 via Joeypc6 and Hippeds JEI by HippedPainter68.",
              "Each SHA256SUMS.txt entry identifies one file in this ZIP. No game or launcher files are included."]
    return ("\n".join(lines) + "\n").encode()


def files_for(size, read):
    files = {"README.md": guide(size)}
    if size == 7:
        files["VAST-DEPTHS.md"] = (ROOT / "docs/FOUNDRY-DEPTHS15.md").read_text(encoding="utf8").encode()
    for name, expected in inputs(size).items():
        data = read(name)
        require(sha256(data).hexdigest() == expected, "Unexpected bytes for " + name)
        with ZipFile(BytesIO(data)) as mod:
            require(mod.read("LICENSE") and mod.testzip() is None, "Bad archive " + name)
        files[name] = data
    files["SHA256SUMS.txt"] = "".join(f"{sha256(data).hexdigest()}  {name}\n"
                                      for name, data in sorted(files.items())).encode()
    return files


def check(path, size):
    with ZipFile(path) as archive:
        expected = files_for(size, archive.read)
        require(sorted(archive.namelist()) == sorted(expected), "Unexpected ZIP file list")
        for key, data in expected.items():
            require(archive.read(key) == data, "Unexpected content in " + key)
    require(sha256(path.read_bytes()).hexdigest() == ZIP_DIGESTS[size], "ZIP metadata changed")


def build(native, partner, output, size):
    verify_archives(native)
    require(size == 3 or partner, "Additional mods are required")

    def read(name):
        folder, file = name.split("/")
        return ((native if folder == "horizon-native-mods" else partner) / file).read_bytes()

    files = files_for(size, read)
    path = output / PACKS[size]
    with ZipFile(path, "x") as archive:
        for name, data in sorted(files.items()):
            entry = ZipInfo(name)
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            archive.writestr(entry, data)
    check(path, size)
    return path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("size", type=int, choices=PACKS)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--native", type=Path, help="Build from a verified trio instead of checking a ZIP")
    parser.add_argument("--partner", type=Path)
    args = parser.parse_args()
    if args.native:
        build(args.native, args.partner, args.directory, args.size)
    else:
        check(args.directory / PACKS[args.size], args.size)
    print("Verified", PACKS[args.size])
