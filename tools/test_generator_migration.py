"""Reproduce the stale active Rainbow on dev.6 and repair a stopped copy on dev.7."""
import argparse
import json
from pathlib import Path
import shutil
from types import SimpleNamespace
import zipfile

from check_native_build import digest, verify
from smoke import WORLD, require
from test_foundry_save_migration import NEW_PIN, world_snapshot
from test_power import PowerSession, rainbow_sample, running_rainbow

PREV = "9385cdb3405404e0a470375417122993633ab158c888f48224d2dec94487e25c"
CURRENT = "0370d0e343f6fe909ea7b9f8a65fb52d4a76ecc756bdf3f54c30c87b23334ee4"


class BackupSession(PowerSession):
    saved_version = "0.3.5-dev.6"

    def call(self, *words, timeout=20):
        if words[0] == "wait-ready" and self.generation == 1 and not hasattr(self, "prompt"):
            prompt = super().call("screen")["menu"]
            print("Version prompt", prompt, flush=True)
            require(prompt["mode"] == "missing-mods" and prompt["folder"] == WORLD, prompt)
            issue, = prompt["missing"]
            require(issue["mod"] == "ironfurnaces_foundry" and issue["saved_version"] == self.saved_version
                    and not issue["blocks"], issue)
            controls = super().call("ui")["widgets"]
            print("Title controls", [(w["id"], w.get("label")) for w in controls], flush=True)
            backup, = [w["id"] for w in controls if w.get("label") == "Back Up and Open"]
            super().call("screenshot", str(self.run.parent / "version-prompt.png"))
            super().call("click", backup)
            self.prompt = prompt
        return super().call(*words, timeout=timeout)


def run(args):
    root = args.run_dir
    require(not root.exists() and not root.is_relative_to(args.resources), "Use a fresh fixture folder")
    root.mkdir(parents=True)
    build = {}

    def session(label, game, archive, version, expected):
        require(digest(archive) == expected, "Unexpected Foundry archive")
        build[label] = verify(game.parent, archive, NEW_PIN, "client", version)
        content = root / (label + "-content")
        with zipfile.ZipFile(archive) as package:
            package.extractall(content)
        session_type = BackupSession if label == 'new' else PowerSession
        return session_type(SimpleNamespace(game=game, ctl=args.ctl, resources=args.resources,
                                            content=content, run_dir=root / label, windowed=label == 'new', offscreen=True))

    old = session("old", args.old_client, args.old_package, "0.3.5-dev.6", PREV)
    new = session("new", args.new_client, args.new_package, "0.3.5-dev.7", CURRENT)
    try:
        old.start()
        rainbow, heater = running_rainbow(old)
        old.sprint(5)
        active = rainbow_sample(old, rainbow, heater)
        require(active["rate"] == 50000 and active["received"] > 0, active)
        old.interact(rainbow, "ironfurnaces:augment_factory")
        old.expect_slot(rainbow, 5, "ironfurnaces:augment_factory", 1)
        old.sprint(5)
        stale = rainbow_sample(old, rainbow, heater)
        require(stale["received"] == active["received"] and stale["rate"] == 50000
                and stale["bonus"] == 1 and "rainbow=true" in stale["state"]
                and "lit=false" in stale["state"], stale)
        old.call("save")
    finally:
        old.stop()
    original = old.game_dir / "saves" / WORLD
    snapshot = world_snapshot(original)
    copied = new.game_dir / "saves" / WORLD
    shutil.copytree(original, copied)
    require(world_snapshot(copied) == snapshot, "Stopped copy mismatch")
    try:
        new.start()
        loaded = rainbow_sample(new, rainbow, heater)
        require(loaded == stale, ("Pre-tick state changed", loaded, stale))
        new.sprint(1)
        repaired = rainbow_sample(new, rainbow, heater)
        require(repaired == dict(stale, state=stale["state"].replace("rainbow=true", "rainbow=false"),
                                 rate=0, bonus=0), repaired)
        new.stop()
        new.start()
        require(rainbow_sample(new, rainbow, heater) == repaired, "Correction did not persist")
        new.sprint(320)
        new.expect_slot(rainbow, 5, "ironfurnaces:augment_factory", 1)
        require(rainbow_sample(new, rainbow, heater) == repaired, "Stale generation returned")
    finally:
        new.stop()
    require(world_snapshot(original) == snapshot, "Original changed")
    backup, = (new.game_dir / "backups").glob("*.zip")
    with zipfile.ZipFile(backup) as z:
        require(z.testzip() is None and any(n.endswith("/level.dat") for n in z.namelist()), "Invalid backup")
    result = dict(status="passed", builds=build, prompt=new.prompt, backup_verified=True,
                  screenshot_sha256=digest(root / "version-prompt.png"), original_unchanged=True, files=len(snapshot),
                  active=active, stale=stale, loaded=loaded, repaired=repaired, restart_guard_ticks=320)
    (root / "results.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("old-client", "old-package", "new-client", "new-package", "ctl", "resources", "run-dir"):
        parser.add_argument("--" + key, type=lambda x: Path(x).resolve(), required=True)
    run(parser.parse_args())
