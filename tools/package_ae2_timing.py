"""Build the optional native AE2 timing preview for the exact Foundry dev.10 pair."""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile
import tomllib
import zipfile

from check_native_build import digest, package_source_digest
from stage_ae2_preview import REV, stage

FOUNDRY = "0.3.5-dev.10"
BASE = "0.8.6-preview.8"
VERSION = BASE + "+foundry.10"
ARCHIVE_SHA = "79112d3706dafcd03c8db15d749647a153bf47252da54b8cc5f503b194265597"
SOURCE_SHA = "2bf555f7fd0979f179490400e03ffd6f153691286626bc89ae21b3b6c5aa9a9f"
FOUNDRY_SOURCE = "d3ae13497d63c364698c06cb61abfc310512857bbaadeb6dbeb4942881687819"
NOTICE = """
Local native compatibility preview for Horizon c666da0.
Derived from https://github.com/gtlux34/ae2-horizon at {rev}.
Adapted API calls and processing dispatch for Iron Furnaces Foundry {foundry}.
Single-input processing requests use Foundry's nominal recipe time to order
eligible machines. All original storage and transfer checks still apply.
Use the same native pair on the client and server. Install only one AE2 build.
The source, original notices, license texts, models and textures are included.
"""


def verify_pair(archive, binary):
    if digest(archive) != ARCHIVE_SHA or package_source_digest(archive)[1] != SOURCE_SHA:
        raise ValueError("Unexpected native AE2 timing archive")
    record = json.loads(binary.with_name("native-mods.json").read_bytes())
    expected = [("ae2_horizon", VERSION, SOURCE_SHA), ("ironfurnaces_foundry", FOUNDRY, FOUNDRY_SOURCE)]
    if record["left_out"] or sorted((m["id"], m["version"], m["sha256"]) for m in record["mods"]) != expected:
        raise ValueError("The build must contain exactly the two pinned mods")
    verify_libraries(record, binary, [mod for mod, _, _ in expected])


def verify_libraries(record, binary, mod_ids):
    libraries = record["libraries"]
    wanted = {("mod", mod) for mod in mod_ids} | {("patch", "horizon_patch")}
    if (len(libraries) != len(wanted) or len({lib["file"] for lib in libraries}) != len(wanted)
            or {(lib["kind"], lib["mod"]) for lib in libraries} != wanted):
        raise ValueError("Missing, duplicate or unexpected native libraries")
    for lib in libraries:
        path = binary.parent / lib["file"]
        if (path.name != lib["file"] or path.resolve().parent != binary.parent.resolve()
                or not path.is_file() or digest(path) != lib["sha256"]):
            raise ValueError("Unexpected native library")


def package(source, out):
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory) / "ae2"
        stage(source.resolve(), root, timing=True, version=FOUNDRY)
        (root / "Cargo.lock").write_bytes(subprocess.check_output(
            ["git", "-C", str(source), "show", REV + ":Cargo.lock"]))
        for name in ("Cargo.toml", "Cargo.lock", "horizon-mod.toml"):
            path = root / name
            old = f'version = "{BASE}"'.encode()
            data = path.read_bytes()
            if data.count(old) != 1:
                raise ValueError(f"Unexpected version in {name}")
            path.write_bytes(data.replace(old, f'version = "{VERSION}"'.encode()))
        with (root / "NOTICE").open("a", encoding="utf-8", newline="\n") as file:
            file.write(NOTICE.format(rev=REV, foundry=FOUNDRY))
        manifest = root / "horizon-mod.toml"
        lines = manifest.read_text(encoding="utf-8").splitlines()
        for i, line in enumerate(lines):
            if line.startswith("description ="):
                lines[i] = f'description = "Native AE2 preview with machine timing for Iron Furnaces Foundry {FOUNDRY}."'
        manifest.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
        meta = tomllib.loads(manifest.read_text(encoding="utf-8"))
        if meta["dependencies"] != {"ironfurnaces_foundry": "=" + FOUNDRY}:
            raise ValueError("Missing or mismatched Foundry dependency")
        out.mkdir(exist_ok=True, parents=True)
        result = out / f'ae2_horizon-{VERSION}.hmod'
        with zipfile.ZipFile(result, "x") as archive:
            for path in sorted(root.rglob("*"), key=lambda p: p.relative_to(root).as_posix()):
                if not path.is_file():
                    continue
                entry = zipfile.ZipInfo(path.relative_to(root).as_posix())
                entry.create_system = 3
                entry.external_attr = 0o100644 << 16
                archive.writestr(entry, path.read_bytes(), compress_type=zipfile.ZIP_STORED)
        if digest(result) != ARCHIVE_SHA or package_source_digest(result)[1] != SOURCE_SHA:
            raise ValueError("Native AE2 timing archive drift")
        print(result.name, ARCHIVE_SHA)
        print("Launcher source digest", package_source_digest(result)[1])
        return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    package(args.source, args.output)
