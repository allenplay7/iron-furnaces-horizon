"""Verify Linux or Windows client and dedicated server files against a signed Horizon SDK release.

Requires Python 3.11+, OpenSSL 3 and a local SDK release directory. This checks
the launcher record and the files shipped in the runtime archive. Verify local
mod and patch libraries separately with check_native_build.py.
"""
import argparse
import base64
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import subprocess
import tarfile
from tempfile import TemporaryDirectory

from check_native_build import digest, game_for_pin
from smoke import require

# Horizon crates/horizon-release-sign/release-keys.txt at both tested commits.
PUBLIC_KEY = "MU4oiIQcCxkZvbwSjjXs7SySCuM6ywRQ3nGaJYZG0gw="
RUNTIME = "runtime-x86_64-unknown-linux-gnu-server.tar.xz"
CLIENT_RUNTIME = "runtime-x86_64-unknown-linux-gnu.tar.xz"
WINDOWS_RUNTIME = "runtime-x86_64-pc-windows-gnu.tar.xz"
WINDOWS_SERVER_RUNTIME = "runtime-x86_64-pc-windows-gnu-server.tar.xz"


def release_sums(sdk, tag, signature_name="SHA256SUMS.sig"):
    require(re.fullmatch(r"[A-Za-z0-9.@-]+", tag), "Invalid release tag")
    sums = (sdk / "SHA256SUMS").read_bytes()
    with TemporaryDirectory() as tmp:
        message, signature, key = (Path(tmp) / n for n in ("message", "signature", "public.der"))
        message.write_bytes(f"horizon release {tag}\n".encode("ascii") + sums)
        # Ed25519 SubjectPublicKeyInfo followed by the raw public key.
        key.write_bytes(bytes.fromhex("302a300506032b6570032100") + base64.b64decode(PUBLIC_KEY))
        for line in (sdk / signature_name).read_bytes().splitlines():
            signature.write_bytes(base64.b64decode(line, validate=True))
            result = subprocess.run(
                ["openssl", "pkeyutl", "-verify", "-rawin", "-pubin", "-keyform", "DER",
                 "-inkey", key, "-in", message, "-sigfile", signature], capture_output=True)
            if result.returncode == 0:
                break
        else:
            raise ValueError(f"Release signature did not verify for {tag}")
    expected = {}
    for row in sums.decode("ascii").splitlines():
        checksum, name = row.split()
        require(name not in expected, "Ambiguous release file list")
        expected[name] = checksum
    return hashlib.sha256(sums).hexdigest(), expected


def signed_assets(sdk, pin, runtime=RUNTIME):
    require(re.fullmatch("[0-9a-f]{40}", pin), "Expected a full lowercase commit ID")
    sums, expected = release_sums(sdk, "sdk-" + pin)
    for name in ("sdk.json", runtime):
        require(digest(sdk / name) == expected[name], ("SDK asset mismatch", name))
    return sums, expected[runtime]


def check(sdk, pin, exports, *, target="server", windows=False):
    require(target in ("client", "server"), "Invalid build target")
    runtime = CLIENT_RUNTIME if target == "client" else RUNTIME
    executable = "horizon-client" if target == "client" else "horizon-engine"
    if windows:
        # The SDK ships bin/horizon-client.exe for both targets. The
        # launcher exports the server binary under its dedicated name.
        runtime = WINDOWS_RUNTIME if target == "client" else WINDOWS_SERVER_RUNTIME
        executable += ".exe"
    sums, archive_hash = signed_assets(sdk, pin, runtime)
    metadata = json.loads((sdk / "sdk.json").read_bytes())
    require(metadata["build"]["commit"] == pin and metadata["build"]["game"] == game_for_pin(pin),
            "Wrong SDK build or game")
    require(exports, "Select at least one native build")
    for root in exports:
        record = json.loads((root / "native-mods.json").read_bytes())
        require(record["horizon"] == pin and record["target"] == target
                and record["horizon_mixins"] == metadata["mixins"]["rev"]
                and record["rust"] == metadata["toolchain"]["rust"]
                and record["route"] == "prebuilt", "Wrong prebuilt native target")
        if windows:
            require(record["rust_target"] == "x86_64-pc-windows-gnu", "Wrong Windows ABI")
    files = {}
    with tarfile.open(sdk / runtime, "r|xz") as archive:
        for entry in archive:
            if entry.isdir():
                continue
            path = PurePosixPath(entry.name)
            require(entry.isfile(), ("Unexpected runtime entry", entry.name))
            if path == PurePosixPath("horizon-prebuilt.json"):
                continue
            if windows and path.parent == PurePosixPath("deps") and path.name.endswith(".dll.a"):
                # The signed SDK includes import libraries only needed at link time.
                continue
            if path == PurePosixPath("bin/horizon-client.exe" if windows else "bin/horizon-client"):
                name = executable
            else:
                require(path.parent == PurePosixPath("deps"), ("Unexpected path", entry.name))
                name = path.name
            require(name not in files, ("Duplicate runtime file", name))
            with archive.extractfile(entry) as stream:
                files[name] = hashlib.file_digest(stream, "sha256").hexdigest()
            for root in exports:
                local = root / name
                require(not local.is_symlink() and digest(local) == files[name],
                        ("Native runtime mismatch", name))
    host = "horizon_mod_host.dll" if windows else "libhorizon_mod_host.so"
    require({executable, host} <= files.keys(),
            "Incomplete native runtime")
    return dict(sdk_tag="sdk-" + pin, release_signature_verified=True,
                signed_sums_sha256=sums, runtime_archive_sha256=archive_hash,
                runtime_files_sha256=files)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sdk", type=Path)
    parser.add_argument("pin")
    parser.add_argument("--target", choices=("client", "server"), default="server")
    parser.add_argument("--windows", action="store_true", help="Check a Windows x64 prebuilt runtime")
    parser.add_argument("exports", nargs="+", type=Path)
    args = parser.parse_args()
    print(json.dumps(check(args.sdk, args.pin, args.exports, target=args.target, windows=args.windows), indent=2))
