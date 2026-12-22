"""Check a stopped five-mod save copy when both optional native menus change."""
import argparse
import json
from pathlib import Path
import shutil
from types import SimpleNamespace
import zipfile

from check_native_build import digest
from smoke import Session, TIERS, WORLD, require
from test_ae2_processing_return import FOUNDRY_SHA, check_wasm_log
from test_combined_partners import PRODUCT, RAW, STOCK, TIMING, prepare, validate
from test_foundry_save_migration import world_snapshot


class Upgraded(Session):
    prompt = None

    def call(self, *words, timeout=20):
        if words[0] == "wait-ready" and self.prompt is None:
            self.prompt = super().call("screen")["menu"]
            print("Upgrade prompt", self.prompt, flush=True)
            require(self.prompt["mode"] == "missing-mods" and self.prompt["folder"] == WORLD, self.prompt)
            missing = self.prompt["missing"]
            require(len(missing) == 2 and {m["mod"] for m in missing} == {"ae2_horizon", "jei_hzn"}, missing)
            for issue in missing:
                require(issue["saved_version"] == TIMING[issue["mod"]][0] and not issue["blocks"], issue)
            buttons = super().call("ui")["widgets"]
            backup, = [w["id"] for w in buttons if w.get("label") == "Back Up and Open"]
            super().call("screenshot", str(self.run.parent / "pack-upgrade.png"))
            super().call("click", backup)
        return super().call(*words, timeout=timeout)


def run(args):
    root = args.run_dir
    require(not root.exists() and not root.is_relative_to(args.resources), "Use a fresh run directory")
    require(digest(args.foundry) == FOUNDRY_SHA, "Expected dev.10")
    root.mkdir(parents=True)
    content = root / "content"
    with zipfile.ZipFile(args.foundry) as z:
        z.extractall(content)

    def make(game, cls, label, expected):
        s = cls(SimpleNamespace(game=game, resources=args.resources, ctl=args.ctl, partner=args.partner,
                                run_dir=root / label, windowed=True, offscreen=True, content=content))
        prepare(s)
        require(validate(s) == expected, label)
        return s

    previous = make(args.old_client, Session, "previous", TIMING)
    updated = make(args.new_client, Upgraded, "updated", STOCK)
    wall = {tier: (x, 200, 6) for x, (tier, _, _) in enumerate(TIERS, 1)}

    def check(s, stored):
        for index, (tier, pos) in enumerate(wall.items(), 1):
            require(s.call("block", *pos)["block"] == f"ironfurnaces:{tier}_furnace", tier)
            s.expect_slot(pos, 0, "minecraft:raw_iron", index)
        s.expect_slot((4, 200, 2), 0, RAW, 0)
        s.expect_slot((4, 200, 2), 2, PRODUCT, 0)
        cell = s.command("data get block 6 200 2 Items")["chat"]
        if stored:
            require(any('k: ["vastores:silver_ingot|0|0|"]' in line and 'a: [L; 1L]' in line
                        for line in cell), cell)
        else:
            require(any("ae2:item_storage_cell_1k" in line and PRODUCT not in line for line in cell), cell)
        require(s.call("inventory")["counts"].get(PRODUCT, 0) == int(not stored), "Unexpected player stock")

    try:
        previous.start()
        previous.command("clear @s")
        for index, (tier, pos) in enumerate(wall.items(), 1):
            previous.setblock(pos, f"ironfurnaces:{tier}_furnace")
            previous.command(f"item replace block {index} 200 6 container.0 with minecraft:raw_iron {index}")
        previous.setblock((4, 200, 2), "ironfurnaces:iron_furnace")
        previous.command("data merge block 4 200 2 {Side5:2,AutoOutput:0}")
        for pos, block in (("6 200 2", "drive"), ("6 200 1", "creative_energy_cell"),
                           ("5 200 2", "import_bus[facing=west]"), ("7 200 2", "terminal")):
            previous.command(f"setblock {pos} ae2:{block}")
        previous.sprint(20)
        previous.command("item replace block 6 200 2 container.0 with ae2:item_storage_cell_1k")
        previous.command(f"item replace block 4 200 2 container.0 with {RAW}")
        previous.command("item replace block 4 200 2 container.1 with minecraft:coal")
        previous.sprint(240)
        check(previous, True)
        previous.call("save")
    finally:
        previous.stop()
    original = previous.game_dir / "saves" / WORLD
    snapshot = world_snapshot(original)
    working = updated.game_dir / "saves" / WORLD
    shutil.copytree(original, working)
    require(world_snapshot(working) == snapshot, "Copied save changed")
    try:
        updated.start()
        updated.sprint(20)
        check(updated, True)
        updated.command("gamemode survival")
        updated.command("tick unfreeze")
        updated.call("close")
        updated.call("tp", 7.5, 200, .5)
        updated.call("wait", 40)
        updated.call("interact", 7, 200, 2, "north")
        for _ in range(20):
            updated.call("wait", 8)
            menu = updated.call("menu")
            if any(v["slot"] == 300 and v["stack"]["item"] == PRODUCT for v in menu["slots"]):
                break
        else:
            raise AssertionError(("No silver in terminal", menu))
        updated.call("wait", 10)
        updated.call("screenshot", str(root / "migrated-cell.png"))
        updated.call("click-slot", 300, "shift")
        updated.call("wait", 25)
        updated.call("close")
        check(updated, False)
        updated.call("save")
        updated.stop()
        updated.start()
        updated.sprint(320)
        check(updated, False)
    finally:
        updated.stop()
    for s in (previous, updated):
        for generation in range(1, s.generation + 1):
            log = (s.run / f"client-{generation}.log").read_text(encoding="utf8", errors="replace")
            check_wasm_log(log.splitlines())
    require(world_snapshot(original) == snapshot, "The original save changed")
    backup, = (updated.game_dir / "backups").glob("*.zip")
    with zipfile.ZipFile(backup) as z:
        require(z.testzip() is None and any(key.endswith("/level.dat") for key in z.namelist()), "Backup corrupt")
    result = dict(status="passed", original_files=len(snapshot), original_unchanged=True, backup_verified=True,
                  old_sources=TIMING, new_sources=STOCK, tiers=list(wall), prompt=updated.prompt,
                  verified_after_restart_ticks=320, final_cell=0, final_player=1,
                  frames={f.name: digest(f) for f in root.glob("*.png")})
    (root / "results.json").write_text(json.dumps(result, indent=2), encoding="utf8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("old-client", "new-client", "foundry", "ctl", "resources", "partner", "run-dir"):
        parser.add_argument("--" + key, type=lambda p: Path(p).resolve(), required=True)
    run(parser.parse_args())
