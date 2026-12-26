"""Verify lighting, inventories and cooking on a generated dev.9 wall copy."""
import argparse
import json
from pathlib import Path
import shutil
from types import SimpleNamespace
import zipfile

from check_native_build import digest, verify
from check_ui_delta import TICKETS, LIGHT
from test_furnace_light import measure
from smoke import TIERS, WORLD, Session, require
from test_foundry_save_migration import NEW_PIN, world_snapshot
from test_generator_migration import BackupSession


class UpgradeCopy(BackupSession):
    saved_version = "0.3.5-dev.9"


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

    old = session("old", args.old_client, args.old_package, "0.3.5-dev.9", TICKETS, Session)
    new = session("new", args.new_client, args.new_package, "0.3.5-dev.10", LIGHT, UpgradeCopy)
    wall = {tier: (x, 200, 3) for x, (tier, _, _) in enumerate(TIERS, 1)}
    pos = wall["crystal"]

    def check(s, upgraded, output):
        for i, (tier, p) in enumerate(wall.items(), 1):
            block = s.call("block", *p)
            require(block["block"] == f"ironfurnaces:{tier}_furnace", tier)
            require(("light_mode=" in block["state"]) == upgraded,
                    block["state"])
            # Before the first machine tick the saved list ends at its
            # last occupied slot. Compare the entire logical inventory.
            actual = s.slots(p)
            expected = [None] * 19
            if tier == "crystal" and output:
                expected[2] = {"item": "minecraft:iron_ingot", "count": 1}
            else:
                expected[0] = {"item": "minecraft:raw_iron", "count": 1 if tier == "crystal" else i}
            require(actual + [None] * (19 - len(actual)) == expected, (tier, actual))
        state = s.call("block", *pos)["state"]
        require("waterlogged=true" in state and
                "jovial=2" in state, state)
        return state

    try:
        old.start()
        for i, (tier, p) in enumerate(wall.items(), 1):
            if tier == "crystal":
                old.command("setblock " + " ".join(map(str, p)) +
                            " ironfurnaces:crystal_furnace[waterlogged=true,facing=north]")
                old.sprint(1)
            else:
                old.setblock(p, f"ironfurnaces:{tier}_furnace")
            old.call("container", *p, "minecraft:raw_iron", 1 if tier == "crystal" else i)
        old.interact(pos, "ironfurnaces:item_xmas")
        # Skin application reloads a sparse inventory. Let the machine
        # restore empty slots while unfueled, before starting the timer.
        old.sprint(1)
        require(len(old.slots(pos)) == 19 and old.integer(pos, "CookTime") == 0,
                "Unfueled inventory was not ready")
        old.call("container", *pos, "minecraft:coal", 1)
        old.sprint(17)
        before = check(old, False, 0)
        burn = old.integer(pos, "BurnTime")
        require(old.integer(pos, "CookTime") == 17 and burn > 0, before)
        original_light = int(old.call("light", *pos, *pos)["block"], 16)
        require(original_light == 13, original_light)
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
        opened = check(new, True, 0)
        require("light_mode=legacy" in opened, opened)
        require(new.integer(pos, "CookTime") == 17 and new.integer(pos, "BurnTime") == burn,
                "Progress or burn time changed")
        # A frozen world initially retains the old chunk light. Let the
        # first block entity tick request a relight, then verify in place.
        new.sprint(1)
        require(new.integer(pos, "CookTime") == 18, "First tick lost progress")
        migrated = measure(new, pos, active=True, level=14)
        new.sprint(21)
        new.expect_slot(pos, 2, "minecraft:iron_ingot", 0)
        new.sprint(1)
        check(new, True, 1)
        new.stop()
        new.start()
        new.sprint(320)
        final = check(new, True, 1)
        cooled = measure(new, pos, active=False, level=0)
    finally:
        new.stop()
    require(world_snapshot(original) == snapshot, "Original changed")
    backup, = (new.game_dir / "backups").glob("*.zip")
    with zipfile.ZipFile(backup) as z:
        require(z.testzip() is None and any(n.endswith("/level.dat") for n in z.namelist()), "Invalid backup")
    result = dict(status="passed", builds=builds, prompt=new.prompt, backup_verified=True,
                  screenshot_sha256=digest(root / "version-prompt.png"), original_unchanged=True,
                  files=len(snapshot), tiers=list(wall), before=before, opened=opened, final=final,
                  old_light=original_light, migrated=migrated, cooled=cooled,
                  restored_burn=burn, reload_tick=17, output_tick=40, restart_guard_ticks=320)
    (root / "results.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("old-client", "old-package", "new-client", "new-package", "ctl", "resources", "run-dir"):
        parser.add_argument("--" + key, type=lambda x: Path(x).resolve(), required=True)
    run(parser.parse_args())
