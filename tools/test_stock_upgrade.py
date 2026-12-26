"""Check a stopped five- or seven-mod save copy after a native pack upgrade."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
from types import SimpleNamespace
import zipfile

from check_native_build import digest
from check_ui_delta import HINTS as HINTS_SHA, SWAPS as SWAPS_SHA, NAMES as NAMES_SHA, REOPEN as REOPEN_SHA
from smoke import Session, TIERS, WORLD, create_scratch, require
from test_ae2_processing_return import FOUNDRY_SHA, check_wasm_log
from test_combined_partners import PRODUCT, RAW, HINTS, NOTICE_PAIR, PAGES, SWAPS, NAMES, REOPEN, STOCK, TIMING, prepare, validate
from test_foundry_save_migration import world_snapshot


class Upgraded(Session):
    prompt = None

    def call(self, *words, timeout=20):
        if words[0] == "wait-ready" and self.prompt is None:
            self.prompt = super().call("screen")["menu"]
            print("Upgrade prompt", self.prompt, flush=True)
            require(self.prompt["mode"] == "missing-mods" and self.prompt["folder"] == WORLD, self.prompt)
            missing = self.prompt["missing"]
            require(len(missing) == len(self.changed) and {m["mod"] for m in missing} == set(self.changed),
                    missing)
            for issue in missing:
                require(issue["saved_version"] == self.changed[issue["mod"]] and not issue["blocks"]
                        and not issue.get("content"), issue)
            buttons = super().call("ui")["widgets"]
            backup, = [w["id"] for w in buttons if w.get("label") == "Back Up and Open"]
            super().call("screenshot", str(self.run.parent / "pack-upgrade.png"))
            super().call("click", backup)
        return super().call(*words, timeout=timeout)


def run(args):
    root = args.run_dir
    require(not root.exists() and not root.is_relative_to(args.resources), "Use a fresh run directory")
    old, new = TIMING, STOCK
    pack15 = getattr(args, "pack15", None)
    from_pack15 = getattr(args, "from_pack15", None)
    check_tabs = bool(pack15 or args.reopen)
    records = {}
    if pack15:
        from check_windows_pack import check as installed_check, DEPTHS_PACK
        from hosted_depths import install
        from trio15_pins import SOURCES, ZIP_DIGESTS, GUIDE_PACK, GUIDE_TRIO, PACKAGE as PACKAGE15
        old = SOURCES if from_pack15 else REOPEN
        new = GUIDE_TRIO if digest(pack15) == GUIDE_PACK else SOURCES
        original_pack = from_pack15 or args.pack14
        original_game = "26.4.1" if from_pack15 else "26.3"
        original_key = "pack15" if from_pack15 else "26.3"
        require(args.old_resources and original_pack, "Original resources and pack are required")
        require(not root.is_relative_to(args.old_resources), "Keep old resources separate")
        require(digest(original_pack) == (ZIP_DIGESTS[7] if from_pack15 else DEPTHS_PACK)
                and digest(pack15) in (ZIP_DIGESTS[7], GUIDE_PACK) and old != new,
                "Expected different supported seven-mod packs")
        for game, source, package, res, version, key in (
                (args.old_client, old, original_pack, args.old_resources, original_game, original_key),
                (args.new_client, new, pack15, args.resources, "26.4.1", "26.4.1")):
            require(game.name == "horizon-client.exe", "Select the installed client")
            require(json.loads((res / "horizon-resources.json").read_bytes())["minecraft"] == version,
                    "Unexpected Minecraft resources")
            receipt = installed_check(game.parent, package)
            require(receipt["native_sources"] == source, "Incorrect native migration pair")
            records[key] = receipt
        require(args.ctl.samefile(args.new_client.with_name("horizon-ctl.exe")), "Wrong new controller")
    elif args.reopen:
        require(digest(args.reopen) == REOPEN_SHA, "Expected dev.14")
        old, new = (PAGES if args.from_pages else NAMES), REOPEN
    elif args.names:
        require(digest(args.names) == NAMES_SHA, "Expected dev.13")
        old, new = SWAPS, NAMES
    elif args.swaps:
        require(digest(args.swaps) == SWAPS_SHA, "Expected dev.12")
        old, new = PAGES, SWAPS
    elif args.from_eleven:
        old, new = HINTS, PAGES
    elif args.pages:
        old, new = NOTICE_PAIR, PAGES
    elif args.notice:
        old, new = HINTS, NOTICE_PAIR
    elif args.new_foundry:
        require(digest(args.new_foundry) == HINTS_SHA, "Expected dev.11")
        old, new = STOCK, HINTS
    expected = HINTS_SHA if old in (HINTS, NOTICE_PAIR, PAGES) else FOUNDRY_SHA
    if from_pack15:
        expected = PACKAGE15
    if old == REOPEN:
        expected = REOPEN_SHA
    if old == NAMES:
        expected = NAMES_SHA
    if old == SWAPS:
        expected = SWAPS_SHA
    require(digest(args.foundry) == expected, "Wrong Foundry package for this upgrade")
    create_scratch(args.content_cache, root, args.resources)
    root.mkdir(parents=True)

    def make(game, cls, label, expected, package):
        if pack15:
            content = game.parent / "horizon-native-mods/ironfurnaces_foundry"
            resources = args.old_resources if label == "previous" else args.resources
            ctl = game.with_name("horizon-ctl.exe")
            installed = original_pack if label == "previous" else pack15
        else:
            content = root / ("content-" + label)
            with zipfile.ZipFile(package) as z:
                z.extractall(content)
            resources, ctl, installed = args.resources, args.ctl, None
        s = cls(SimpleNamespace(game=game, resources=resources, ctl=ctl, partner=args.partner,
                                run_dir=root / label, windowed=True, offscreen=True, content=content,
                                installed_pack=installed))
        prepare(s)
        if pack15:
            extras = install(args.partner, s.game_dir)
            records[original_key if label == "previous" else "26.4.1"]["extra_packages"] = extras
        require(validate(s) == expected, label)
        if args.content_cache:
            # Only generated resource overlays use alternate scratch space.
            # Keep both saves, backups, control endpoints and their locks local.
            tables = args.content_cache / label
            tables.mkdir()
            local = s.game_dir / ".horizon-cache" / "mod-content"
            local.parent.mkdir(exist_ok=True)
            local.symlink_to(tables, target_is_directory=True)
            require(local.samefile(tables), "Could not isolate the generated resource overlays")
        return s

    previous = make(args.old_client, Session, "previous", old, args.foundry)
    updated = make(args.new_client, Upgraded, "updated", new, args.reopen or args.names or args.swaps or args.new_foundry or args.foundry)
    updated.changed = {key: version for key, (version, _) in old.items() if new[key] != old[key]}
    wall = {tier: (x, 200, 6) for x, (tier, _, _) in enumerate(TIERS, 1)}

    layouts = {}

    def show_names(s, stage):
        # No inventory writes. A player may be carrying the withdrawn silver.
        before = s.call("inventory")["counts"]
        for index, (tier, pos) in enumerate(wall.items(), 1):
            s.call("close")
            # Wait for the authoritative position before clicking. A local
            # camera teleport can leave the server looking at the previous tier.
            s.command(f"tp @s {pos[0] + .5} 200 4.5")
            s.call("wait", 8)
            s.call("interact", *pos, "north")
            for _ in range(12):
                s.call("wait", 3)
                if s.call("screen")["screen"] == "container":
                    break
            s.call("wait", 5)
            require(s.call("screen")["screen"] == "container", ("No furnace menu", stage, tier))
            if check_tabs:
                title = "".join(part["text"] for part in s.call("screen")["title"])
                if stage == "before" and args.from_pages:
                    # dev.11 stores the item component without displaying the custom title.
                    label = {"gold": "Golden", "million": "Rainbow"}.get(tier, tier.title())
                    require(title == label + " Furnace", ("Unexpected old title", tier, title))
                else:
                    require(title == f"Kiln {index:02}", ("Wrong furnace", stage, tier, title))
                print(stage, title, flush=True)
                from check_power_visual import click
                if stage == "before":
                    click(s, 166, 9)
                    s.sprint(1)
                    s.call("wait", 6)
                slots = sorted(int(w["id"][5:]) for w in s.call("ui")["widgets"]
                               if w["id"].startswith("slot-") and w["id"][5:].isdigit()
                               and 300 <= int(w["id"][5:]) < 319)
                tab = s.integer(pos, "AugmentTab")
                expected = [303, 304, 305] if stage == "before" else [300, 301, 302]
                require(slots == expected and tab == int(stage == "before"), (stage, tier, slots, tab))
                layouts[f"{stage}-{index:02}"] = dict(slots=slots, tab=tab)
                s.call("scroll-at", 5, 5, 0)
                s.call("wait", 4)
            s.call("screenshot", str(root / f"{stage}-{index:02}.png"))
            s.call("close")
        require(s.call("inventory")["counts"] == before, "Reading titles changed inventory")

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
            if args.names or check_tabs:
                block = f"ironfurnaces:{tier}_furnace"
                previous.call("tp", index + .5, 200, 4.5)
                previous.held(f'{block}[minecraft:custom_name="Kiln {index:02}"]')
                previous.call("wait", 6)
                require(previous.call("state")["held"]["item"] == block, ("Missing furnace", tier))
                previous.call("place", *pos)
                previous.sprint(1)
                previous.held(None)
                reply = previous.command(f'data get block {index} 200 6 components."minecraft:custom_name"')
                require(any(line.endswith(f'"Kiln {index:02}"') for line in reply["chat"]), (tier, reply))
            else:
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
        if args.names or check_tabs:
            show_names(previous, "before")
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
        if args.names or check_tabs:
            if check_tabs:
                for pos in wall.values():
                    require(updated.integer(pos, "AugmentTab") == 1, ("Missing saved tab", pos))
            show_names(updated, "after")
            if check_tabs:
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
        if args.names or check_tabs:
            show_names(updated, "restart")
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
        require(z.testzip() is None, "Backup corrupt")
        level, = [key for key in z.namelist() if key.endswith("/level.dat")]
        prefix = level[:-len("level.dat")]
        archived = {}
        for entry in z.infolist():
            if entry.is_dir():
                continue
            require(entry.filename.startswith(prefix), "Unexpected backup path")
            key = entry.filename[len(prefix):]
            require(key not in archived, "Repeated backup entry")
            with z.open(entry) as source:
                archived[key] = hashlib.file_digest(source, "sha256").hexdigest()
        expected = {k: v for k, v in snapshot.items() if k != "session.lock"}
        restored = {k: v for k, v in archived.items() if k != "session.lock"}
        require(restored == expected, ("Backup changed world files", set(expected) ^ set(restored),
                                        [k for k in expected if k in restored and expected[k] != restored[k]]))
    result = dict(status="passed", original_files=len(snapshot), original_unchanged=True, backup_verified=True,
                  verified_backup_files=len(restored), old_sources=old, new_sources=new, tiers=list(wall), prompt=updated.prompt,
                  verified_after_restart_ticks=320, final_cell=0, final_player=1,
                  layouts=layouts, frames={f.name: digest(f) for f in root.glob("*.png")})
    if pack15:
        result.update(installed=records, old_resources=original_game, new_resources="26.4.1",
                      original_snapshot=snapshot, verified_backup=restored,
                      input_counts={tier: i for i, tier in enumerate(wall, 1)})
    (root / "results.json").write_text(json.dumps(result, indent=2), encoding="utf8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--content-cache", type=lambda p: Path(p).resolve(),
                        help="separate fresh folder for generated tables (requires directory symlinks)")
    for key in ("old-client", "new-client", "foundry", "ctl", "resources", "partner", "run-dir"):
        parser.add_argument("--" + key, type=lambda p: Path(p).resolve(), required=True)
    upgrade = parser.add_mutually_exclusive_group()
    parser.add_argument("--old-resources", type=lambda p: Path(p).resolve(),
                        help="use the prepared resources matching the original installation")
    origin = parser.add_mutually_exclusive_group()
    origin.add_argument("--from-pack15", type=lambda p: Path(p).resolve(),
                        help="original seven-mod 15 ZIP when upgrading to the corrected 15.1 ZIP")
    origin.add_argument("--pack14", type=lambda p: Path(p).resolve(),
                        help="original seven-mod ZIP for --pack15")
    upgrade.add_argument("--pack15", type=lambda p: Path(p).resolve(),
                         help="use both installed Windows clients and the seven-mod pack 15 ZIP")
    upgrade.add_argument("--reopen", type=lambda p: Path(p).resolve(),
                         help="supply dev.14 to reopen all 13 named pack 13 furnaces")
    upgrade.add_argument("--names", type=lambda p: Path(p).resolve(),
                         help="supply dev.13 to exercise the named 12 to 13 wall")
    upgrade.add_argument("--swaps", type=lambda p: Path(p).resolve(),
                         help="supply dev.12 to test the 11.2 to 12 upgrade")
    upgrade.add_argument("--new-foundry", type=lambda p: Path(p).resolve(),
                         help="supply dev.11 to test pack 10.1 to 11 instead of 10 to 10.1")
    upgrade.add_argument("--notice", action="store_true",
                         help="test pack 11 to 11.1 with dev.11 on both sides")
    upgrade.add_argument("--pages", action="store_true",
                         help="test pack 11.1 to 11.2 with dev.11 on both sides")
    upgrade.add_argument("--from-eleven", action="store_true",
                         help="test the direct pack 11 to 11.2 upgrade with dev.11 on both sides")
    parser.add_argument("--from-pages", action="store_true",
                        help="with --reopen, use pack 11.2 as the direct migration source")
    args = parser.parse_args()
    if args.from_pages and not args.reopen:
        parser.error("--from-pages requires --reopen")
    if bool(args.pack15) != bool(args.pack14 or args.from_pack15) or bool(args.pack15) != bool(args.old_resources):
        parser.error("Use --pack15, --old-resources and one of --pack14 or --from-pack15")
    run(args)
