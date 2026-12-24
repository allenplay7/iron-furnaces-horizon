"""Build or verify the Windows dedicated export of the seven-mod pack 15.1."""
import argparse
from io import BytesIO
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from trio15_pins import GUIDE_PACK, GUIDE_TRIO
from windows_server15 import (GAME, LAUNCHER, PIN, RUNTIME_FILES, TAG, check,
                              digest, require, require_real_file, verify_runtime)

NAME = "Iron-Furnaces-Vast-Depths-15.1.zip"
PARTNERS = {"jade_horizon.hmod": "jade_horizon", "vastores.hmod": "vastores",
            "vastdepths-0.4.2.hmod": "vastdepths", "foundry_depths-0.1.0.hmod": "foundry_depths"}
LIBRARIES = {"ironfurnaces_foundry": "iron_furnaces_horizon.dll", "jei_hzn": "horizon_jei.dll",
             "ae2_horizon": "ae2_horizon_drive.dll", "horizon_patch": "horizon_patch.dll"}


def contents(pack):
    require(digest(pack) == GUIDE_PACK, "Use the exact seven-mod pack 15.1")
    native, partners = {}, {}
    with ZipFile(pack) as archive:
        for name, (version, _) in GUIDE_TRIO.items():
            key = f"horizon-native-mods/{name}-{version}.hmod"
            with ZipFile(BytesIO(archive.read(key))) as inner:
                native[name] = {i.filename: inner.read(i) for i in inner.infolist() if not i.is_dir()}
        for name in PARTNERS:
            partners[name] = archive.read("horizon-mods/" + name)
    return native, partners


def write_files(folder, files):
    folder.mkdir()
    for name, data in files.items():
        target = folder / name
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("xb") as f:
            f.write(data)


def compare(folder, files):
    require(folder.is_dir() and folder.resolve() == folder, f"Missing or redirected {folder.name}")
    actual = {p.relative_to(folder).as_posix() for p in folder.rglob("*") if p.is_file()}
    require(actual == set(files), "Unexpected contents in " + folder.name)
    for name, data in files.items():
        path = folder / name
        require_real_file(path)
        require(path.read_bytes() == data, "Changed " + name)


def verify_native(folder, native):
    manifest = folder / "native-mods.json"
    require_real_file(manifest)
    m = json.loads(manifest.read_bytes())
    require(m["horizon"] == PIN and m["base"] == TAG and m["target"] == "server"
            and m["rust_target"] == "x86_64-pc-windows-gnu" and m["profile"] == "optimized"
            and m["route"] == "prebuilt" and m["rust"] == "1.99.1"
            and m["horizon_mixins"] == "4b21053b491513f3991272cca1898e39889de06c", "Wrong server build")
    require(not m["left_out"] and len(m["mods"]) == len(GUIDE_TRIO)
            and {v["id"]: (v["version"], v["sha256"]) for v in m["mods"]} == GUIDE_TRIO,
            "Missing or changed native mods")
    libs = m["libraries"]
    require(len(libs) == len(LIBRARIES) and {lib["mod"]: lib["file"] for lib in libs} == LIBRARIES,
            "Unexpected native libraries")
    for item in libs:
        path = folder / item["file"]
        require_real_file(path)
        kind = "patch" if item["mod"] == "horizon_patch" else "mod"
        require(item["kind"] == kind and digest(path) == item["sha256"], "Invalid " + path.name)
    mods = folder / "horizon-native-mods"
    require({d.name for d in mods.iterdir()} == set(native), "Different mod list")
    for name, files in native.items():
        compare(mods / name, files)
    return {v["file"]: v["sha256"] for v in libs}


def configuration():
    return "".join(f"mod.{mod}:true\n" for mod in PARTNERS.values()).encode("ascii")


def prepare_instance(folder, partners):
    folder.mkdir()
    write_files(folder / "horizon-mods", partners)
    with (folder / "horizon-mods.txt").open("xb") as f:
        f.write(configuration())


def verify_engine(folder, native, sdk=None):
    libraries = verify_native(folder, native)
    for name in RUNTIME_FILES:
        require_real_file(folder / name)
    runtime = {name: digest(folder / name) for name in RUNTIME_FILES}
    verify_runtime(runtime)
    if sdk:
        receipt = check(sdk, PIN, [folder], target="server", windows=True)
        require(receipt["runtime_files_sha256"] == runtime, "Wrong signed SDK files")
    resources = folder / ".local" / "horizon-client" / GAME
    for name in ("horizon-resources.json", "facts.json", "commands.json", "block-tags.json", "registries.json"):
        require_real_file(resources / name)
        require((resources / name).stat().st_size > 0, "Empty resource " + name)
    require(json.loads((resources / "horizon-resources.json").read_bytes())["minecraft"] == GAME,
            "Wrong Minecraft version")
    return dict(pack_sha256=GUIDE_PACK, target="server", game=GAME, sdk=PIN,
                verified_files={name: len(files) for name, files in native.items()},
                manifest_sha256=digest(folder / "native-mods.json"), libraries=libraries,
                runtime_files_sha256=runtime, checked_sdk_signature=bool(sdk))


def verify(root, pack, sdk=None):
    native, partners = contents(pack)
    root = root.resolve(strict=True)
    info = verify_engine(root / "engine", native, sdk)
    instance = root / "instance"
    compare(instance / "horizon-mods", partners)
    flags = instance / "horizon-mods.txt"
    require_real_file(flags)
    require(flags.read_bytes().replace(b"\r\n", b"\n") == configuration(), "Changed partner settings")
    info["partners"] = {name: digest(instance / "horizon-mods" / name) for name in PARTNERS}
    return info


def build(root, pack, launcher):
    require(not root.exists() and not root.is_symlink(), "Use a new destination")
    native, partners = contents(pack)
    require(digest(launcher) == LAUNCHER, "Use the Windows x64 launcher 0.2.117")
    root.mkdir()
    with TemporaryDirectory(prefix="if151-") as work:
        for name, files in native.items():
            write_files(Path(work) / name, files)
        subprocess.run([launcher, "native-build", work, "--version", TAG, "--server-output",
                        root / "engine", "--trust-native-code"],
                       env=dict(os.environ, HORIZON_LAUNCHER_NO_SELF_UPDATE="1"), check=True)
    prepare_instance(root / "instance", partners)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--build", type=Path, help="New folder for engine and instance")
    mode.add_argument("--verify", type=Path, help="Existing export to check offline")
    parser.add_argument("--pack", type=Path, default=Path(sys.argv[0]).resolve().with_name(NAME))
    parser.add_argument("--launcher", type=Path)
    parser.add_argument("--trust-native-code", action="store_true")
    parser.add_argument("--sdk", type=Path, help="Check the SDK signature with OpenSSL 3")
    args = parser.parse_args()
    if args.build:
        if not args.launcher or not args.trust_native_code:
            parser.error("--build requires --launcher and --trust-native-code")
        require(os.name == "nt", "Build the Windows export on Windows")
        build(args.build.absolute(), args.pack, args.launcher.resolve(strict=True))
    elif args.launcher or args.trust_native_code:
        parser.error("Launcher arguments apply only to --build")
    print(json.dumps(verify(args.build or args.verify, args.pack, args.sdk), indent=2))


if __name__ == "__main__":
    try:
        main()
    except (OSError, AssertionError, KeyError, ValueError, subprocess.CalledProcessError) as error:
        raise SystemExit(f"Pack server check failed — {error}") from error
