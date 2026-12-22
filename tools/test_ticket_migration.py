"""Migrate real stale dev.8 Rainbow chunk tickets on a stopped world copy."""
import argparse
import json
from pathlib import Path
import shutil
from types import SimpleNamespace
import zipfile

from check_native_build import digest, verify
from check_ui_delta import WATER, TICKETS
from smoke import WORLD, require
from test_foundry_save_migration import NEW_PIN, world_snapshot
from test_generator_migration import BackupSession
from test_power import PowerSession
from test_rainbow_tickets import ALL, setup, observe, finish


class UpgradeCopy(BackupSession):
    saved_version = "0.3.5-dev.8"


def run(args):
    root = args.run_dir
    require(not root.exists() and not root.is_relative_to(args.resources), "Use a fresh fixture folder")
    root.mkdir(parents=True)
    builds = {}

    def session(label, game, archive, version, expected, cls):
        require(digest(archive) == expected, "Unexpected Foundry archive")
        builds[label] = verify(game.parent, archive, NEW_PIN, "client", version)
        content = root / (label + "-content")
        with zipfile.ZipFile(archive) as package:
            package.extractall(content)
        return cls(SimpleNamespace(game=game, ctl=args.ctl, resources=args.resources,
                                   content=content, run_dir=root / label, windowed=label == 'new', offscreen=True))

    old = session("old", args.old_client, args.old_package, "0.3.5-dev.8", WATER, PowerSession)
    new = session("new", args.new_client, args.new_package, "0.3.5-dev.9", TICKETS, UpgradeCopy)
    try:
        old.start()
        before = setup(old)
        old.sprint(200)
        stale = observe(old, ALL)
        old.stop()
        old.start()
        persisted = observe(old, ALL)
    finally:
        old.stop()
    original = old.game_dir / "saves" / WORLD
    snapshot = world_snapshot(original)
    copied = new.game_dir / "saves" / WORLD
    shutil.copytree(original, copied)
    require(world_snapshot(copied) == snapshot, "Stopped copy mismatch")
    try:
        new.start()
        repaired = finish(new)
    finally:
        new.stop()
    require(world_snapshot(original) == snapshot, "Original changed")
    backup, = (new.game_dir / "backups").glob("*.zip")
    with zipfile.ZipFile(backup) as z:
        require(z.testzip() is None and any(n.endswith("/level.dat") for n in z.namelist()), "Invalid backup")
    result = dict(status="passed", builds=builds, prompt=new.prompt, backup_verified=True,
                  screenshot_sha256=digest(root / "version-prompt.png"), original_unchanged=True,
                  files=len(snapshot), before=before, stale=stale, persisted=persisted, repaired=repaired)
    (root / "results.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("old-client", "old-package", "new-client", "new-package", "ctl", "resources", "run-dir"):
        parser.add_argument("--" + key, type=lambda x: Path(x).resolve(), required=True)
    run(parser.parse_args())
