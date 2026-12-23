"""Check both saved mod records and the legacy bridge's refusal cases."""
import argparse
import gzip
import json
from pathlib import Path
import shutil
import subprocess
from types import SimpleNamespace

from check_native_build import verify_libraries
from smoke import require
from test_dedicated import Dedicated
from stage_legacy_bridge import BRIDGE_VERSION
from stage_legacy_rehearsal import TEST
from test_foundry_save_migration import (
    BASELINES, BRIDGE_PACKAGE, NEW_PIN, REHEARSAL_PACKAGE, TARGETS,
    RESOURCES, digest, snapshot_digest, world_snapshot,
)

LIST = b"\x09\x00\x0eLoadingModList\x0a\x00\x00\x00"
LEGACY = b"\x08\x00\x05ModId\x00\x0cironfurnaces\x08\x00\x0aModVersion\x00\x050.3.2\x00"
NAMESPACE = b"\x09\x00\x0fBlockNamespaces\x08\x00\x00\x00\x01\x00\x0cironfurnaces"


def current_record(build):
    version = build.get("version")
    require(version in TARGETS and build.get("package_sha256") == TARGETS[version],
            "Unknown or mismatched target package")
    encoded = version.encode("ascii")
    return (b"\x08\x00\x05ModId\x00\x14ironfurnaces_foundry\x08\x00\x0aModVersion"
            + len(encoded).to_bytes(2, "big") + encoded + b"\x00")


def check_saved_record(level, expected):
    # Fixed NBT encoding of these two single-mod test worlds, not a general save reader.
    data = gzip.decompress(level.read_bytes())
    require(data.count(LIST) == 1 and LIST + b"\x01" + expected in data,
            "Expected exactly one saved code mod at the tested version")
    require(data.count(NAMESPACE) == 1, "Saved block namespace changed")


def check_fixture(receipt, snapshot):
    project, sdk, package = BASELINES["0.3.2"]
    exact = receipt.get("exact_old_release")
    require(isinstance(exact, bool) and receipt.get("status") == "passed"
            and receipt.get("old_save_unchanged") is True and receipt.get("bridge_starts") == 1,
            "Provide a completed 0.3.2 bridge test on a generated fixture")
    old = receipt["old"]
    require(old["project"] == project and old["version"] == "0.3.2"
            and old["sdk"] == (sdk if exact else TEST)
            and old["package_sha256"] == (package if exact else REHEARSAL_PACKAGE),
            "Legacy archive or SDK mismatch")
    require(receipt.get("original_snapshot_sha256") == snapshot_digest(snapshot),
            "Fixture changed or missing snapshot digest, rerun migration first")


def check_export(build, engine, version, package, resources):
    record = engine.parent / "native-mods.json"
    require(build["sdk"] == NEW_PIN and build["package_sha256"] == package
            and build["project"] == "ironfurnaces_foundry"
            and build["engine_sha256"] == digest(engine)
            and build["native_export_manifest_sha256"] == digest(record),
            "Refusal test needs the same export used in migration")
    manifest = json.loads(record.read_bytes())
    mods = manifest["mods"]
    require(build["version"] == version and manifest["horizon"] == NEW_PIN
            and manifest["target"] == "server" and not manifest.get("left_out")
            and len(mods) == 1 and mods[0]["id"] == build["project"]
            and mods[0]["version"] == version
            and mods[0]["sha256"] == build["recorded_mod_source_sha256"],
            "Unexpected native mod or server version")
    libraries = verify_libraries(engine.parent, manifest, build["project"])
    require(libraries == build["libraries"], "Refusal test libraries changed")
    require(all(digest(resources / name) == build["prepared_resource_sha256"][name]
                for name in RESOURCES), "Refusal test resources changed")


def run(args):
    root = args.fixture.resolve()
    receipt = json.loads((root / "results.json").read_text())
    original = root / "old/server/world"
    before = world_snapshot(original)
    check_fixture(receipt, before)
    expected = current_record(receipt["new"])
    version = receipt["new"]["version"]
    check_export(receipt["new"], args.ordinary.resolve(), version, TARGETS[version], args.resources)
    check_export(receipt["bridge"], args.bridge.resolve(), BRIDGE_VERSION, BRIDGE_PACKAGE, args.resources)
    final_level = root / "new/server/world/level.dat"
    check_saved_record(original / "level.dat", LEGACY)
    check_saved_record(final_level, expected)
    converted = world_snapshot(final_level.parent)
    backup = root / "stopped-world.zip"
    config = root / "old/server/config/ironfurnaces.json"

    def check_handoff():
        require(snapshot_digest(converted) == receipt.get("converted_snapshot_sha256")
                and world_snapshot(final_level.parent) == converted, "Converted world changed")
        require(digest(config) == receipt["legacy_config_sha256"], "Legacy settings changed")
        require(digest(backup) == receipt["backup_sha256"], "Stopped backup changed")

    check_handoff()
    require(not args.run_dir.resolve().is_relative_to(root), "Keep refusal copies separate")
    args.run_dir.mkdir(parents=True, exist_ok=False)
    single = LIST + b"\x01" + LEGACY
    other = LEGACY.replace(b"ironfurnaces", b"othermodtest")
    cases = (
        ("ordinary_build_declines_legacy_id", args.ordinary, single, "ironfurnaces"),
        ("bridge_declines_other_version", args.bridge, single.replace(b"0.3.2", b"0.3.1"), "ironfurnaces"),
        ("bridge_declines_other_id", args.bridge, LIST + b"\x01" + other, "othermodtest"),
        ("bridge_declines_extra_missing_mod", args.bridge, LIST + b"\x02" + LEGACY + other, "othermodtest"),
    )
    checked = []
    for name, engine, replacement, missing in cases:
        s = Dedicated(SimpleNamespace(engine=engine.resolve(), resources=args.resources.resolve(),
                                      run_dir=args.run_dir / name), fixture_client=True)
        copied = s.world / "world"
        shutil.copytree(original, copied)
        path = copied / "level.dat"
        raw = gzip.decompress(path.read_bytes())
        require(raw.count(single) == 1, "Unexpected fixture mod record")
        if replacement != single:
            path.write_bytes(gzip.compress(raw.replace(single, replacement), mtime=0))
        saved = world_snapshot(copied)
        cmd = s.server_command()
        p = subprocess.run(cmd, cwd=s.world, env=s.env, input="stop\n",
                           capture_output=True, text=True, timeout=150)
        log = p.stdout + p.stderr
        (s.root / "refusal.log").write_text(log, encoding="utf-8")
        require(p.returncode == 2 and "Mods are missing" in log and missing in log
                and "The world was not opened" in log and "Done (" not in log, log[-700:])
        require(world_snapshot(copied) == saved, "Refused world files changed")
        checked.append(name)
    require(world_snapshot(original) == before, "Original fixture changed")
    check_handoff()
    result = dict(status="passed", checks=checked, original_unchanged=True,
                  original_level_sha256=before["level.dat"], converted_level_sha256=converted["level.dat"],
                  converted_files=len(converted), converted_unchanged=True,
                  legacy_config_unchanged=True, backup_unchanged=True,
                  original_code_mod="ironfurnaces 0.3.2", block_namespace="ironfurnaces",
                  converted_code_mod=f"ironfurnaces_foundry {version}",
                  fixture_sha256=snapshot_digest(before), refused_copies_unchanged=True,
                  ordinary_libraries=receipt["new"]["libraries"],
                  bridge_libraries=receipt["bridge"]["libraries"])
    (args.run_dir / "results.json").write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("fixture", "ordinary", "bridge", "resources", "run-dir"):
        parser.add_argument("--" + key, required=True, type=Path)
    parser.add_argument("--accept-eula", action="store_true", required=True)
    run(parser.parse_args())
