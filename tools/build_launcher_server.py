"""Build and verify a standalone Linux server from the same package as the client."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import zipfile

from build_launcher_client import (LAUNCHER, LAUNCHER_SHA, PACKAGE, PIN, SDK, SDK_JSON, TAG,
                                   VERSION, check_artifacts, release)
from check_native_build import digest, verify, verify_mod_files
from check_server_runtime import RUNTIME, check, release_sums
from smoke import require

BINARY = "82d22e930e61c3926059f7c16a6b7388c0924c0fe71cface094929e6de637162"


def client_input(root, package):
    require(package.name == f"ironfurnaces_foundry-{VERSION}.hmod" and digest(package) == PACKAGE,
            "Expected the pinned Foundry package")
    manifest, = (root / "launcher-home/versions").glob("native-*/native-mods.json")
    receipt = check_artifacts(manifest.parent, package, root / "mirror" / SDK)
    recorded = json.loads((root / "verified-client.json").read_bytes())
    require(all(recorded[k] == value for k, value in receipt.items())
            and recorded["nightly"] == TAG and recorded["sdk_json_sha256"] == SDK_JSON,
            "Client changed since verification")
    return receipt


def server_info(folder, package, sdk, client):
    require(digest(package) == PACKAGE, "Changed Foundry archive")
    verify_mod_files(folder, package)
    native = verify(folder, package, PIN, "server", VERSION)
    manifest = folder / "native-mods.json"
    record = json.loads(manifest.read_bytes())
    require(record["base"] == TAG and record["profile"] == "optimized"
            and record["route"] == "prebuilt"
            and sorted(lib["kind"] for lib in record["libraries"]) == ["mod", "patch"]
            and client["build"]["source_sha256"] == native["source_sha256"],
            "Expected optimized server with the same standalone mod and mixin patch")
    return dict(build=native, signed_runtime=check(sdk, PIN, [folder], target="server"),
                manifest_sha256=digest(manifest), client_manifest_sha256=client["manifest_sha256"],
                launcher=LAUNCHER, launcher_archive_sha256=LAUNCHER_SHA, nightly=TAG,
                sdk_json_sha256=SDK_JSON, route="launcher native-build --server-output")


def run(package, client_root, root, cache):
    client = client_input(client_root, package)
    launcher = client_root / "launcher/horizon-launcher"
    signed = client_root / "mirror" / LAUNCHER
    archive = "horizon-launcher-linux-x86_64.tar.gz"
    _, sums = release_sums(signed, LAUNCHER)
    require(sums[archive] == LAUNCHER_SHA == digest(signed / archive) and digest(launcher) == BINARY,
            "Unexpected launcher")
    root.mkdir(parents=True, exist_ok=False)
    mirror = root / "mirror"
    mirror.mkdir()
    sdk = release(mirror, cache, SDK, {
        "sdk.json": SDK_JSON, "surface.json": None, "calls.json": None,
        "api-source.tar.xz": None, "build-data.tar.xz": None,
        "api-x86_64-unknown-linux-gnu-server.tar.xz": None,
        "engine-x86_64-unknown-linux-gnu-server.tar.xz": None, RUNTIME: None})
    source = root / "mod"
    with zipfile.ZipFile(package) as archive_file:
        archive_file.extractall(source)
    env = {k: v for k, v in os.environ.items() if not k.startswith("HORIZON_")}
    env.update(HORIZON_HOME=str(client_root / "home"),
               HORIZON_LAUNCHER_HOME=str(client_root / "launcher-home"),
               HORIZON_LAUNCHER_LOCATION_FILE=str(client_root / "location.json"),
               HORIZON_SDK_BASE=str(mirror), HORIZON_LAUNCHER_NO_SELF_UPDATE="1",
               HORIZON_NO_AUDIO="1", HORIZON_NO_DISCORD="1")
    server = root / "server"
    subprocess.run([launcher, "native-build", source, "--version", TAG,
                    "--server-output", server, "--trust-native-code"], cwd=root, env=env, check=True)
    receipt = server_info(server, package, sdk, client)
    (root / "verified-server.json").write_text(json.dumps(receipt, indent=2) + "\n")
    print("Verified the dedicated server, signed runtime and matching client source.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("package", type=Path)
    parser.add_argument("client_root", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--cache", type=Path)
    parser.add_argument("--trust-native-code", action="store_true", required=True)
    args = parser.parse_args()
    run(args.package.resolve(strict=True), args.client_root.resolve(strict=True),
        args.output.resolve(), args.cache)
