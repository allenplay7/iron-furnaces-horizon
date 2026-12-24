"""Build or check an offline Iron Furnaces dev.15 Windows dedicated server."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from build_launcher_client import PACKAGE, PIN, TAG, VERSION
from check_native_build import digest, verify
from check_server_runtime import check
from smoke import require

GAME = "26.4.1"
LAUNCHER = "4064a8d372caa4f2ba630703d855116fe28d344ac5a20b261a995ae1a5450636"
FURNACE = "ironfurnaces_foundry"
PACKAGE_NAME = f"{FURNACE}-{VERSION}.hmod"
# Hash the unmodified runtime files in the verified Windows server SDK.
# The launcher renames bin/horizon-client.exe when exporting a server.
RUNTIME_INDEX = "46c3eb649e3f94116906fca66009305a030b4464ebe44128c507d334ba72a859"
RUNTIME_FILES = ("horizon-engine.exe", "horizon_core.dll", "horizon_mod_host.dll",
                 "horizon_mod_runtime.dll", "horizon_mod_wasm.dll", "horizon_simd.dll",
                 "mod_api.dll", "mod_points.dll", "mod_vocab.dll")


def verify_runtime(files):
    raw = json.dumps(files, sort_keys=True, separators=(",", ":")).encode()
    require(set(files) == set(RUNTIME_FILES) and sha256(raw).hexdigest() == RUNTIME_INDEX,
            "Runtime files differ from the signed Windows server SDK")


def require_real_file(path):
    require(path.is_file() and not path.is_symlink() and path.resolve() == path,
            f"Missing or redirected file {path.name}")


def check_content(folder, package):
    require(digest(package) == PACKAGE, "Use the exact dev.15 .hmod")
    mods = folder / "horizon-native-mods"
    require([p.name for p in mods.iterdir()] == [FURNACE], "Expected one native mod")
    base = mods / FURNACE
    with ZipFile(package) as z:
        names = {n for n in z.namelist() if not n.endswith("/")}
        require(len(names) == 585 and names == {p.relative_to(base).as_posix()
                                                for p in base.rglob("*") if p.is_file()},
                "Unexpected exported mod files")
        for name in sorted(names):
            path = base / name
            require_real_file(path)
            require(path.read_bytes() == z.read(name), "Changed mod file " + name)
    return len(names)


def verify_server(folder, package, sdk=None):
    folder = folder.resolve(strict=True)
    count = check_content(folder, package)
    metadata = folder / "native-mods.json"
    require_real_file(metadata)
    manifest = json.loads(metadata.read_bytes())
    require(manifest["base"] == TAG and manifest["rust_target"] == "x86_64-pc-windows-gnu"
            and manifest["route"] == "prebuilt" and manifest["profile"] == "optimized"
            and manifest["rust"] == "1.99.1" and manifest["horizon_mixins"] ==
            "4b21053b491513f3991272cca1898e39889de06c", "Wrong compiler, target or base game")
    native = verify(folder, package, PIN, "server", VERSION)
    require(set(native["libraries"]) == {"iron_furnaces_horizon.dll", "horizon_patch.dll"}
            and {(lib["kind"], lib["file"]) for lib in manifest["libraries"]} ==
            {("mod", "iron_furnaces_horizon.dll"), ("patch", "horizon_patch.dll")},
            "Unexpected server libraries")
    for name in RUNTIME_FILES:
        require_real_file(folder / name)
    files = {name: digest(folder / name) for name in RUNTIME_FILES}
    verify_runtime(files)
    if sdk is not None:
        receipt = check(sdk, PIN, [folder], target="server", windows=True)
        require(receipt["runtime_files_sha256"] == files, "Wrong signed SDK files")
    resources = folder / ".local" / "horizon-client" / GAME
    for name in ("horizon-resources.json", "facts.json", "commands.json", "block-tags.json", "registries.json"):
        require_real_file(resources / name)
        require((resources / name).stat().st_size > 0, "Empty resource " + name)
    require(json.loads((resources / "horizon-resources.json").read_bytes())["minecraft"] == GAME,
            "Mismatched Minecraft resources")
    return dict(version=VERSION, target="server", game=GAME, sdk=PIN, mod_files=count,
                package_sha256=PACKAGE, manifest_sha256=digest(metadata), libraries=native["libraries"],
                runtime_files_sha256=files, checked_sdk_signature=sdk is not None)


def build(package, output, launcher):
    require(not output.exists() and not output.is_symlink(), "Use a new export directory")
    require(digest(package) == PACKAGE, "Use the exact dev.15 .hmod")
    require(digest(launcher) == LAUNCHER, "Use the tested Windows x64 launcher 0.2.117")
    env = dict(os.environ, HORIZON_LAUNCHER_NO_SELF_UPDATE="1")
    with TemporaryDirectory(prefix="if15-") as work:
        source = Path(work) / FURNACE
        with ZipFile(package) as z:
            z.extractall(source)
        subprocess.run([launcher, "native-build", source, "--version", TAG, "--server-output",
                        output, "--trust-native-code"], env=env, check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--verify", type=Path, help="Existing export to check without launching it")
    mode.add_argument("--build", type=Path, help="New server export directory")
    parser.add_argument("--package", type=Path, default=Path(sys.argv[0]).resolve().with_name(PACKAGE_NAME),
                        help="Unmodified dev.15 archive, by default beside this tool")
    parser.add_argument("--launcher", type=Path, help="Windows x64 horizon-launcher.exe 0.2.117 for --build")
    parser.add_argument("--trust-native-code", action="store_true", help="Permit native compilation for --build")
    parser.add_argument("--sdk", type=Path, help="Also check the SDK signature and runtime archive with OpenSSL 3")
    args = parser.parse_args()
    package = args.package.resolve(strict=True)
    if args.build is not None:
        if not args.trust_native_code or not args.launcher:
            parser.error("--build requires --launcher and --trust-native-code")
        require(os.name == "nt", "Build the Windows export on Windows")
        build(package, args.build.absolute(), args.launcher.resolve(strict=True))
    elif args.launcher or args.trust_native_code:
        parser.error("Launcher options are only used with --build")
    print(json.dumps(verify_server(args.build or args.verify, package, args.sdk), indent=2))


if __name__ == "__main__":
    try:
        main()
    except (OSError, AssertionError, KeyError, ValueError, subprocess.CalledProcessError) as error:
        raise SystemExit(f"Server check failed — {error}") from error
