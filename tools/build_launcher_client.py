"""Build the exact Foundry archive with Horizon's official Linux native mixin compiler."""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tarfile
from tempfile import TemporaryDirectory
import zipfile

from check_native_build import digest, verify, verify_mod_files
from check_server_runtime import CLIENT_RUNTIME, check, release_sums
from smoke import require

PIN = "0342a42bd8279d6d5ba4b06ef6f3271b797f5667"
TAG = "nightly-2026-12-25-0342a42"
VERSION = "0.3.5-dev.17"
PACKAGE = "a8d485fece603b6dd84ad7178635334fc93a521b1b4dd1b55ac002f2ff57ba62"
SDK_JSON = "71eecbca0599a1aa042d04e66567a86277bc8ac87f4be35560a899c335634a47"
LAUNCHER = "launcher@0.2.117"
LAUNCHER_SHA = "3f7082d01706bb1c05159f05c41ad088db09de3659d52215855463007294b9b4"
SDK = "sdk-" + PIN
ORIGIN = "https://github.com/horizon-rust/horizon/releases/download/"


def release(root, cache, tag, files, *, nightly=False):
    """Try the rolling channel and then the dated archive with the same signed identity."""
    dest = root / tag
    if dest.exists():
        raise FileExistsError(dest)
    signature = "SHA256SUMS.v2.sig" if nightly else "SHA256SUMS.sig"
    locations = [tag.replace("@", "%40")]
    if nightly and cache is None:
        require(re.fullmatch(r"nightly-\d{4}-\d\d-\d\d-[0-9a-f]{7,40}", tag),
                "A Nightly needs a full dated build tag")
        locations = ["nightly", tag.rsplit("-", 1)[0]]
    for index, location in enumerate(locations):
        with TemporaryDirectory(dir=root) as scratch:
            stage = Path(scratch) / "release"
            stage.mkdir()

            def get(name):
                if cache is None:
                    url = ORIGIN + location + "/" + name
                    subprocess.run(["curl", "-fsSL", "--proto", "=https", "--proto-redir", "=https",
                                    "--retry", "3", "--retry-max-time", "180", url, "-o", stage / name],
                                   check=True)
                else:
                    shutil.copyfile(cache / tag / name, stage / name)

            try:
                get("SHA256SUMS")
                get(signature)
                _, expected = release_sums(stage, tag, signature)
                for name, pinned in files.items():
                    require(name in expected and (not pinned or expected[name] == pinned),
                            ("Missing or unexpected release asset", tag, name))
                    get(name)
                    require(digest(stage / name) == expected[name], ("Corrupt release asset", tag, name))
            except (subprocess.CalledProcessError, ValueError, AssertionError):
                if index + 1 == len(locations):
                    raise
                print(f"Unable to verify {tag} on {location}. Checking the dated archive.")
                continue
            stage.rename(dest)
            return dest


def prepare(root, cache, home):
    mirror = root / "mirror"
    mirror.mkdir()
    launcher_file = "horizon-launcher-linux-x86_64.tar.gz"
    launcher = release(mirror, cache, LAUNCHER, {launcher_file: LAUNCHER_SHA})
    with tarfile.open(launcher / launcher_file) as archive:
        archive.extractall(root / "launcher", filter="data")
    game_file = "horizon-linux-x86_64.tar.gz"
    game = release(mirror, cache, TAG, {"sdk.json": SDK_JSON, game_file: None}, nightly=True)
    assets = {"sdk.json": SDK_JSON, "surface.json": None, "calls.json": None,
              "build-data.tar.xz": None, "api-source.tar.xz": None,
              "api-x86_64-unknown-linux-gnu.tar.xz": None,
              "engine-x86_64-unknown-linux-gnu.tar.xz": None, CLIENT_RUNTIME: None}
    sdk = release(mirror, cache, SDK, assets)
    require((sdk / "sdk.json").read_bytes() == (game / "sdk.json").read_bytes()
            and json.loads((sdk / "sdk.json").read_bytes())["build"]["commit"] == PIN,
            "Mismatched SDK and Nightly")
    with tarfile.open(game / game_file) as archive:
        archive.extractall(root / "nightly", filter="data")
    base, = (root / "nightly").iterdir()
    require((base / "horizon-prepare").is_file(), "Incomplete signed Nightly")
    base.rename(home / "versions" / TAG)
    (home / "versions" / TAG / ".installed").touch()
    return mirror, sdk, digest(game / game_file)


def check_artifacts(client, package, sdk):
    require(digest(package) == PACKAGE, "Changed Foundry archive")
    verify_mod_files(client, package)
    build = verify(client, package, PIN, "client", VERSION)
    record = json.loads((client / "native-mods.json").read_bytes())
    require(record["base"] == TAG and record["profile"] == "optimized"
            and sorted(lib["kind"] for lib in record["libraries"]) == ["mod", "patch"],
            "Expected an optimized standalone build with exactly one mod and one patch")
    runtime = check(sdk, PIN, [client], target="client")
    return dict(build=build, signed_runtime=runtime, manifest_sha256=digest(client / "native-mods.json"))


def run(package, root, cache, tools_home, prepared_home, minecraft):
    require(package.name == f"ironfurnaces_foundry-{VERSION}.hmod" and digest(package) == PACKAGE,
            "Expected the exact dev.17 archive")
    root.mkdir(parents=True, exist_ok=False)
    home = root / "launcher-home"
    (home / "versions").mkdir(parents=True)
    mirror, sdk, game_sha = prepare(root, cache, home)
    source = root / "mod"
    with zipfile.ZipFile(package) as archive:
        archive.extractall(source)
    launcher = root / "launcher/horizon-launcher"
    env = {k: v for k, v in os.environ.items() if not k.startswith("HORIZON_")}
    env.update(HORIZON_HOME=str(root / "home"), HORIZON_LAUNCHER_HOME=str(home),
               HORIZON_LAUNCHER_LOCATION_FILE=str(root / "location.json"),
               HORIZON_SDK_BASE=str(mirror), HORIZON_LAUNCHER_NO_SELF_UPDATE="1",
               HORIZON_NO_AUDIO="1", HORIZON_NO_DISCORD="1")
    base = home / "versions" / TAG
    if tools_home:
        # Use a private copy of the operator's previously prepared inputs and build tools.
        # Never copy an installed native version, its libraries or a prebuilt mod.
        for folder in ("rust", "cargo", "native/tools"):
            shutil.copytree(tools_home / folder, home / folder, symlinks=True)
        cached_source = Path("native/source") / PIN
        if (tools_home / cached_source).is_dir():
            shutil.copytree(tools_home / cached_source, home / cached_source, symlinks=True)
        env["CARGO_NET_OFFLINE"] = "true"
    if prepared_home:
        shutil.copytree(prepared_home / "versions" / TAG / ".local", base / ".local")
    else:
        subprocess.run([base / "horizon-prepare", "--root", base, "--prepare",
                        "--minecraft-dir", minecraft, "--server-jar", minecraft / "server.jar",
                        "--java-home", os.environ["JAVA_HOME"]], env=env, cwd=root, check=True)
    resources = base / ".local/horizon-client/26.4.1"
    for name in ("horizon-resources.json", "facts.json", "block-tags.json", "registries.json", "commands.json"):
        require((resources / name).stat().st_size > 0, ("Missing prepared resource", name))
    metadata = json.loads((resources / "horizon-resources.json").read_bytes())
    require(metadata.get("minecraft") == "26.4.1", "Wrong prepared Minecraft version")
    subprocess.run([launcher, "native-build", source, "--version", TAG, "--trust-native-code"],
                   env=env, cwd=root, check=True)
    manifest, = (home / "versions").glob("native-*/native-mods.json")
    receipt = check_artifacts(manifest.parent, package, sdk)
    receipt.update(launcher=LAUNCHER, launcher_archive_sha256=LAUNCHER_SHA, nightly=TAG,
                   nightly_archive_sha256=game_sha, sdk_json_sha256=SDK_JSON,
                   route="launcher native-build", gameplay_tested=False)
    (root / "verified-client.json").write_text(json.dumps(receipt, indent=2) + "\n")
    print("Verified the signed runtime and the exact native client mod and mixin patch.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("package", type=Path)
    parser.add_argument("output", type=Path, help="Fresh build directory outside the checkout")
    parser.add_argument("--cache", type=Path, help="Local signed release folders, one per tag")
    parser.add_argument("--trust-native-code", action="store_true", required=True)
    parser.add_argument("--tools-home", type=lambda p: Path(p).resolve(strict=True),
                        help="Trusted offline Linux test profile with cached build tools")
    inputs = parser.add_mutually_exclusive_group(required=True)
    inputs.add_argument("--minecraft", type=lambda p: Path(p).resolve(strict=True),
                        help="Pinned inputs from fetch_ci_minecraft.py and JDK 25 in JAVA_HOME")
    inputs.add_argument("--prepared-home", type=lambda p: Path(p).resolve(strict=True),
                        help="Trusted offline Linux test profile with matching prepared inputs")
    args = parser.parse_args()
    run(args.package.resolve(strict=True), args.output.resolve(), args.cache,
        args.tools_home or args.prepared_home, args.prepared_home, args.minecraft)
