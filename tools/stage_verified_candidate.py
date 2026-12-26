"""Stage only the reproducible package compiled by the Linux launcher."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import tomllib
import zipfile

from build_launcher_client import (LAUNCHER, LAUNCHER_SHA, PACKAGE, PIN, SDK,
                                   SDK_JSON, TAG, VERSION, check_artifacts)
from check_native_build import digest
from smoke import require

REFUSAL = ("error: ironfurnaces_foundry: uses game-modifying native features "
           "([[native.mixin]]) which are not yet supported by direct `cargo horizon-mod build`")


def direct_result(status, output):
    lines = output.splitlines()
    if status == 0:
        require(lines and not any(line.startswith("error") for line in lines),
                "Unexpected SDK output on success")
        return "passed"
    # Only the documented refusal from this SDK can take the launcher-only route.
    require(status == 1 and lines == [
        f"SDK {PIN[:7]} (build {PIN}) in ./.horizon/sdk",
        "Built ./target/horizon-mod/ironfurnaces_foundry.hmod",
        f"Nightly compatibility: exact-build-only ([[native.mixin]]). Pinned to Nightly build {PIN}. Rebuild for each Nightly.",
        REFUSAL,
    ], "Unexpected direct native build failure")
    return "unsupported"


def compare_sources(package, diagnostic):
    require(digest(package) == PACKAGE, "Changed deterministic archive")
    with zipfile.ZipFile(package) as shipped, zipfile.ZipFile(diagnostic) as generated:
        require(sorted(shipped.namelist()) == sorted(generated.namelist()),
                "SDK package file list differs")
        for name in shipped.namelist():
            if name != "Cargo.lock":
                require(shipped.read(name) == generated.read(name), ("SDK source differs", name))
        # Cargo adds the SDK path dependencies to the generated lock. The
        # deterministic archive retains the reviewed registry graph instead.
        source = shipped.read("Cargo.lock")
        expanded = generated.read("Cargo.lock")
        packages = tomllib.loads(expanded.decode())["package"]
        for dep in tomllib.loads(source.decode())["package"]:
            if "source" in dep:
                require(packages.count(dep) == 1, ("Changed locked dependency", dep["name"]))
        return dict(matching_non_lock_files=len(shipped.namelist()) - 1,
                    package_lock_sha256=hashlib.sha256(source).hexdigest(),
                    sdk_lock_sha256=hashlib.sha256(expanded).hexdigest(),
                    sdk_archive_sha256=digest(diagnostic))


def stage(package, diagnostic, root, output, status, log):
    result = direct_result(status, log.read_text(encoding="utf-8"))
    comparison = compare_sources(package, diagnostic)
    manifest, = (root / "launcher-home/versions").glob("native-*/native-mods.json")
    verified = check_artifacts(manifest.parent, package, root / "mirror" / SDK)
    receipt = json.loads((root / "verified-client.json").read_bytes())
    expected = dict(verified, launcher=LAUNCHER, launcher_archive_sha256=LAUNCHER_SHA,
                    nightly=TAG, sdk_json_sha256=SDK_JSON, route="launcher native-build",
                    nightly_archive_sha256=digest(root / "mirror" / TAG / "horizon-linux-x86_64.tar.gz"),
                    gameplay_tested=False)
    require(receipt == expected, "Launcher receipt does not match this build")
    output.mkdir()
    candidate = output / f"ironfurnaces_foundry-{VERSION}.hmod"
    shutil.copyfile(package, candidate)
    require(digest(candidate) == PACKAGE, "Staged package differs")
    report = output / "VALIDATION.json"
    report.write_text(json.dumps(dict(direct_native=result, sources=comparison,
                                      launcher=receipt), indent=2) + "\n", encoding="utf-8")
    (output / "SHA256SUMS").write_text(
        "".join(f"{digest(f)}  {f.name}\n" for f in (candidate, report)), encoding="ascii")
    print(f"Direct SDK linking {result}. Verified launcher build. Gameplay requires separate tests.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("package", type=Path)
    parser.add_argument("diagnostic", type=Path)
    parser.add_argument("root", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("status", type=int)
    parser.add_argument("log", type=Path)
    args = parser.parse_args()
    stage(args.package, args.diagnostic, args.root, args.output, args.status, args.log)
