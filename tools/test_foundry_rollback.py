"""Restore a generated migration backup to a fresh server on the original release."""
import argparse
import json
from pathlib import Path
import shutil
from types import SimpleNamespace

from smoke import require
from test_dedicated import Dedicated
from test_foundry_save_migration import (
    BASELINES, TARGET_PINS, TARGETS, check_component_blocked, check_idle_tiers,
    check_pending, check_rainbow, check_remote_pending, check_wet_pending,
    completed, digest, provenance, remote_loaded, restore_fixture,
    snapshot_digest, world_snapshot,
)


def run(args):
    root = args.fixture.resolve(strict=True)
    output = args.run_dir.resolve()
    engine = args.old_engine.resolve(strict=True)
    resources = args.old_resources.resolve(strict=True)
    require(not output.exists() and not any(output.is_relative_to(p) for p in
            (root, engine.parent, resources)), "Use a fresh independent rollback directory")
    record = json.loads((root / "results.json").read_bytes())
    require(record["status"] == "passed" and record["old_save_unchanged"] is True
            and record["backup_unchanged"] is True, "Expected a completed migration")
    version = record["old"]["version"]
    project, pin, package = BASELINES[version]
    require(provenance(engine, resources, args.old_package, pin, package, version, project)
            == record["old"], "Use the original export and prepared resources")
    target = record["new"]
    require(target["project"] == "ironfurnaces_foundry" and target["sdk"] == TARGET_PINS[target["version"]]
            and target["package_sha256"] == TARGETS[target["version"]], "Unknown migration target")
    old = root / "old/server"
    archive = root / "stopped-world.zip"
    settings = old / "config" / (project + ".json")
    config_hash = record.get("original_config_sha256")
    converted_settings = root / "new/server/config/ironfurnaces_foundry.json"
    converted_hash = record.get("converted_config_sha256")
    require(config_hash and converted_hash, "Missing migration-time configuration checksums")
    if version == "0.3.2":
        require(record.get("exact_old_release") is True and record.get("bridge_starts") == 1
                and config_hash == record["legacy_config_sha256"], "Expected exact 0.3.2 settings")

    def check_files():
        before = world_snapshot(old / "world")
        require(snapshot_digest(before) == record["original_snapshot_sha256"], "Original changed")
        require(snapshot_digest(world_snapshot(root / "new/server/world"))
                == record["converted_snapshot_sha256"], "Converted save changed")
        require(digest(archive) == record["backup_sha256"], "Backup changed")
        require(not settings.is_symlink() and digest(settings) == config_hash, "Original config changed")
        require(not converted_settings.is_symlink() and digest(converted_settings) == converted_hash,
                "Converted config changed")
        return before

    before = check_files()
    output.mkdir(parents=True, exist_ok=False)
    server = Dedicated(SimpleNamespace(engine=engine, resources=resources,
                                       run_dir=output), fixture_client=True)
    restore_fixture(archive, before, server.world / "world")
    restored = server.world / "config" / settings.name
    restored.parent.mkdir()
    shutil.copyfile(settings, restored)
    require(digest(restored) == config_hash, "Settings did not restore")
    try:
        server.start()
        check_pending(server, 57, 2575, 1224)
        check_wet_pending(server, 57, record["wet_sponge_saved_burn_ticks"])
        check_idle_tiers(server)
        check_component_blocked(server)
        check_rainbow(server, progress=57, burn=104, inputs=3, outputs=0, damage=5119)
        remote_loaded(server, True)
        check_remote_pending(server, 57, 1224)
        server.sprint(102)
        check_pending(server, 159, 25, 1122)
        server.sprint(1)
        completed(server)
        server.stop()
        server.start()
        completed(server)
        check_idle_tiers(server)
        server.sprint(320)
        completed(server)
        check_idle_tiers(server)
        check_component_blocked(server)
    finally:
        server.stop()
    check_files()
    result = dict(status="passed", version=version, restored_files=len(before),
                  archive_sha256=record["backup_sha256"], config_sha256=config_hash,
                  ticks_at_restore=57, remaining_ticks=103, restarts=1, retry_ticks=320,
                  original_unchanged=True, converted_unchanged=True, backup_unchanged=True)
    (output / "results.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("fixture", "old-engine", "old-resources", "old-package", "run-dir"):
        parser.add_argument("--" + key, type=Path, required=True)
    parser.add_argument("--accept-eula", action="store_true", required=True)
    run(parser.parse_args())
