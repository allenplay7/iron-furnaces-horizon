"""Build the Vast Depths guide correction from a verified pack 15 archive."""
import argparse
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile, ZipInfo

from check_native_build import package_source_digest
from package_pack15 import PACKS, check as check_base, inputs
from smoke import require
from trio15_pins import NAMES, GUIDE_TRIO, GUIDE_PACK, GUIDE_JEI, GUIDE_VERSION

VERSION = GUIDE_VERSION
OLD = "horizon-native-mods/jei_hzn-" + NAMES["jei_hzn"] + ".hmod"
NEW = "horizon-native-mods/jei_hzn-" + VERSION + ".hmod"
NAME = "Iron-Furnaces-Vast-Depths-15.1.zip"
GUIDE = b'''            // Use the same catalog names as the item list and page heading.
            let furnace = match *text {
                "Allthemodium Furnace" => Some("ironfurnaces:allthemodium_furnace"),
                "Vibranium Furnace" => Some("ironfurnaces:vibranium_furnace"),
                "Unobtainium Furnace" => Some("ironfurnaces:unobtainium_furnace"),
                _ => None,
            };
            let text = furnace.and_then(|id| catalog.by_key(id))
                .and_then(|index| catalog.entries.get(index as usize))
                .map(|entry| entry.name.as_str())
                .filter(|name| !name.trim().is_empty())
                .unwrap_or(*text);
'''


def encode(files):
    result = BytesIO()
    with ZipFile(result, "w") as archive:
        for name, content in sorted(files.items()):
            entry = ZipInfo(name)
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            archive.writestr(entry, content)
    return result.getvalue()


def corrected_inputs():
    files = inputs(7)
    files.pop(OLD)
    files[NEW] = GUIDE_JEI
    return files


def corrected(data):
    with ZipFile(BytesIO(data)) as z:
        files = {n: z.read(n) for n in z.namelist()}
    name = "horizon-mod.toml"
    before = NAMES["jei_hzn"].encode()
    require(files[name].count(before) == 1, name)
    files[name] = files[name].replace(before, VERSION.encode())
    name = "src/foundry_guide.rs"
    anchor = b"            let mut row = String::new();"
    require(files[name].count(anchor) == 1, "Guide changed")
    files[name] = files[name].replace(anchor, GUIDE + anchor)
    files["NOTICE"] += b"Preview 15.1 uses catalog furnace names in the three optional upgrade pages.\n"
    return encode(files)


def build(folder, destination):
    base = folder / PACKS[7]
    check_base(base, 7)
    with ZipFile(base) as z:
        files = {n: z.read(n) for n in z.namelist() if n != "SHA256SUMS.txt"}
    files[NEW] = corrected(files.pop(OLD))
    manifest, source = package_source_digest(BytesIO(files[NEW]))
    require(manifest["version"] == VERSION, "Incorrect JEI version")
    files["README.md"] = files["README.md"].replace(NAMES["jei_hzn"].encode(), VERSION.encode())
    files["README.md"] += (
        "\n## Guide correction 15.1\n\nThe last three upgrade pages use the furnace names shown in JEI. "
        "With the included English Vast Depths names, the sequence is Netherite, Stellarite, Infernium "
        "and Voidium. Only JEI changed from pack 15. Use one JEI archive and rebuild the native trio.\n"
    ).encode()
    files["SHA256SUMS.txt"] = "".join(f"{sha256(data).hexdigest()}  {name}\n"
                                      for name, data in sorted(files.items())).encode()
    data = encode(files)
    require((manifest["version"], source) == GUIDE_TRIO["jei_hzn"], "Changed guide source")
    require({k: sha256(v).hexdigest() for k, v in files.items() if k.endswith(".hmod")}
            == corrected_inputs(), "Changed archive set")
    require(sha256(data).hexdigest() == GUIDE_PACK, "Changed pack")
    print("Verified", NAME, GUIDE_PACK)
    output = destination / NAME
    if output.exists():
        require(output.read_bytes() == data, "Changed correction ZIP")
    else:
        with output.open("xb") as f:
            f.write(data)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    build(args.folder, args.destination)
