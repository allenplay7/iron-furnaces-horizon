"""Verify a standalone launcher's native build against the selected flat archive.

The launcher record links the archive contents to its build. Recheck the local
libraries against that record. This does not authenticate the launcher or SDK.
"""
import argparse
import hashlib
import json
from pathlib import Path
import tomllib
import zipfile

from smoke import require


def game_for_pin(pin):
    # The 23 December release is the first tested 26.4.1 SDK.
    return "26.4.1" if pin in (
        "fe2aeab55844548807f4d4569ef6d4eae54906b1",
        "4d72ee15124290ff73153c4e6ae696e730b69484",
        "0342a42bd8279d6d5ba4b06ef6f3271b797f5667",
    ) else "26.3"


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def package_source_digest(package):
    # The launcher records a digest of sorted flat package files, excluding
    # uses.json (compatibility metadata). This is a different digest from the
    # whole archive SHA-256. Format reference: native_mods.rs::source_digest
    # at the source and target revisions. Implement the wire format independently.
    with zipfile.ZipFile(package) as archive:
        names = [entry.filename for entry in archive.infolist() if not entry.is_dir()]
        require(len(names) == len(set(names)), "duplicate archive members")
        manifest = tomllib.loads(archive.read("horizon-mod.toml").decode("utf-8"))
        checksum = hashlib.sha256()
        for name in sorted(names):
            if name == "uses.json":
                continue
            data = archive.read(name)
            checksum.update(name.encode("utf-8"))
            checksum.update(len(data).to_bytes(8, "little"))
            checksum.update(data)
    return manifest, checksum.hexdigest()


def check_source(record, package, pin, target, version, project):
    require(record.get("horizon") == pin and record.get("target") == target,
            ("wrong native export", target, pin))
    metadata, source_digest = package_source_digest(package)
    require(metadata.get("id") == project
            and metadata.get("version") == version
            and metadata.get("native", {}).get("horizon") == pin
            and metadata.get("native", {}).get("game") == game_for_pin(pin),
            ("wrong package manifest", version, pin))
    mods = record.get("mods", [])
    require(isinstance(mods, list) and len(mods) == 1,
            "expected an export containing only the specified furnace mod")
    mod = mods[0]
    require(mod.get("id") == metadata["id"] and mod.get("version") == version
            and mod.get("sha256") == source_digest,
            ("export record does not match package source", version))
    require(not record.get("left_out"), "Launcher omitted a mod")
    return source_digest


def verify_mod_files(root, package):
    """Compare the exported mod tree against every file in a standalone archive."""
    mods = root / "horizon-native-mods"
    base = mods / "ironfurnaces_foundry"
    require(mods.resolve() == mods.absolute() and list(mods.iterdir()) == [base]
            and base.is_dir() and not base.is_symlink(), "Expected one native mod")
    with zipfile.ZipFile(package) as archive:
        names = [name for name in archive.namelist() if not name.endswith("/")]
        files = {}
        for path in base.rglob("*"):
            require(not path.is_symlink() and path.resolve() == path.absolute(),
                    "Redirected mod file " + path.name)
            if not path.is_dir():
                require(path.is_file(), "Invalid mod file")
                files[path.relative_to(base).as_posix()] = path
        require(len(files) == len(names) == 585 and set(files) == set(names),
                "Unexpected exported mod files")
        for name, path in files.items():
            require(path.read_bytes() == archive.read(name), "Changed mod file " + name)
    return len(files)


def verify(root, package, pin, target, version, *, project="ironfurnaces_foundry"):
    record = json.loads((root / "native-mods.json").read_text(encoding="utf-8"))
    source = check_source(record, package, pin, target, version, project)
    files = verify_libraries(root, record, project)
    return dict(version=version, target=target, sdk=pin, package_sha256=digest(package),
                source_sha256=source, libraries=files)


def verify_libraries(root, record, project):
    libraries = record["libraries"]
    mods = [lib["mod"] for lib in libraries if lib["kind"] == "mod"]
    require(mods == [project], "Missing or unexpected native mod library")
    require(any(lib["kind"] == "patch" for lib in libraries), "Missing patch library")
    files = {}
    for lib in libraries:
        name = lib["file"]
        path = root / name
        require(not path.is_symlink() and path.resolve().parent == root.resolve() and path.name == name
                and name not in files, "Invalid or duplicate native library path")
        files[name] = digest(path)
        require(files[name] == lib["sha256"], ("Native library mismatch", name))
    return files


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", choices=["server", "client"])
    parser.add_argument("build", type=Path)
    parser.add_argument("package", type=Path)
    parser.add_argument("pin")
    parser.add_argument("version")
    args = parser.parse_args()
    print(json.dumps(verify(args.build, args.package, args.pin, args.target, args.version), indent=2))
