"""Build AE2 and JEI companions for Foundry dev.15 from the pinned pack 14 sources."""
import argparse
from pathlib import Path
import shutil
from zipfile import ZipFile, ZipInfo

from trio15_pins import EXPECTED, NAMES, SOURCES, PIN, PACKAGE, VERSION
from check_native_build import digest, package_source_digest
from rebuild_pack_14 import EXPECTED as BASE, REOPEN
from smoke import require


def verify_archives(folder):
    require({f.name for f in folder.glob("*.hmod")} ==
            {f"{key}-{version}.hmod" for key, version in NAMES.items()}, "Wrong native archive set")
    for key, version in NAMES.items():
        path = folder / f"{key}-{version}.hmod"
        require(digest(path) == EXPECTED[key], ("Unexpected dev.15 package", key))
        manifest, source = package_source_digest(path)
        require((manifest["version"], source) == SOURCES[key] and manifest["id"] == key
                and manifest["native"]["game"] == "26.4.1" and manifest["native"]["horizon"] == PIN,
                ("Unexpected dev.15 source", key))
        if key == "ae2_horizon":
            require(manifest["dependencies"]["ironfurnaces_foundry"] == "=" + VERSION,
                    "Wrong AE2 dependency")


def check_build(folder, engine, foundry, target):
    import json
    from package_ae2_timing import verify_libraries
    verify_archives(folder)
    require(digest(foundry) == PACKAGE, "Expected Foundry dev.15")
    require(target in ("client", "server") and engine.is_file(), "Missing native executable")
    record = json.loads(engine.with_name("native-mods.json").read_bytes())
    require(record["horizon"] == PIN and record["target"] == target
            and not record["left_out"] and len(record["mods"]) == len(SOURCES)
            and {m["id"]: (m["version"], m["sha256"]) for m in record["mods"]} == SOURCES,
            "Wrong native build for dev.15")
    verify_libraries(record, engine, SOURCES)
    return EXPECTED, SOURCES


def adapt(key, name, data):
    if name == "horizon-mod.toml":
        data = data.replace(b'game = "26.3"', b'game = "26.4.1"')
        data = data.replace(b"c666da0ce8ba97d5542e9d321d40f9df10455e29", PIN.encode())
        data = data.replace(b"Foundry dev.11.", b"Foundry dev.15.")
        data = data.replace(b"0.3.5-dev.14", VERSION.encode())
    if name in ("horizon-mod.toml", "Cargo.toml", "Cargo.lock"):
        data = data.replace(REOPEN[key][0].encode(), NAMES[key].encode())
    if name == "NOTICE":
        data += b"\nLocal preview 15 for Minecraft 26.4.1 and Horizon fe2aeab.\n"
        if key == "ae2_horizon":
            data += b"Adapted screen coordinates, containers and capability offers for Foundry dev.15.\n"
    if key == "ae2_horizon" and name.endswith(".rs"):
        data = data.replace(b"ModContainer { facing: None,", b"ModContainer {")
        data = data.replace(b"ModEnergyBuffer { facing: None,", b"ModEnergyBuffer {")
        data = data.replace(b".block_capability_before_game(", b".block_capability_offer_before_game(")
        data = data.replace(b".map(crate::screen_slot)", b"")
        data = data.replace(b"crate::screen_slot(Some([0.0, 2048.0]))", b"Some([0.0, 2048.0])")
        data = data.replace(b"crate::screen_slot(Some([x, y]))", b"Some([x, y])")
        if name == "src/lib.rs":
            prefix, marker, tail = data.partition(b"fn screen_slot(")
            require(marker and tail.strip().endswith(b"no_item_icon: None })\n}"), "Changed slot helper")
            data = prefix.rstrip() + b"\n"
    return data


def companion(key, path, dest):
    require(digest(path) == BASE[key], ("Unexpected pack 14 input", key))
    with ZipFile(path) as z, ZipFile(dest, "x") as out:
        for name in sorted(z.namelist()):
            entry = ZipInfo(name)
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            out.writestr(entry, adapt(key, name, z.read(name)))


def build(inputs, furnace, output):
    require(digest(furnace) == PACKAGE, "Use standalone dev.15")
    output.mkdir(exist_ok=False)
    for key, version in NAMES.items():
        dest = output / f"{key}-{version}.hmod"
        if key == "ironfurnaces_foundry":
            shutil.copyfile(furnace, dest)
        else:
            companion(key, inputs / f"{key}-{REOPEN[key][0]}.hmod", dest)
        manifest, source = package_source_digest(dest)
        print(key, version, digest(dest), source)
        require((manifest["id"], manifest["version"], manifest["native"]["game"],
                 manifest["native"]["horizon"]) == (key, version, "26.4.1", PIN), key)
    verify_archives(output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("inputs", "furnace", "output"):
        parser.add_argument(arg, type=Path)
    args = parser.parse_args()
    build(args.inputs, args.furnace, args.output)
