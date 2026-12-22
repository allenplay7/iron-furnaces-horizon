"""Exercise actual JEI transfer, Jade inspection and AE2 storage with VastOres."""
import json
import shutil
import time

from check_native_build import digest
from smoke import CASES, main, require
from test_ae2_processing_return import PIN, check_wasm_log
from test_jei_handbook import EXPECTED, prepare as options
from test_jei_packaged_transfer import transfer
from test_registry_partners import PARTNERS

PACKS = [PARTNERS[key] for key in ("jade-factory", "ae2", "silver")]
POS = (4, 200, 2)
RAW, PRODUCT = "vastores:raw_silver", "vastores:silver_ingot"


def validate(s):
    record = json.loads(s.args.game.with_name("native-mods.json").read_bytes())
    require(s.args.windowed and record["horizon"] == PIN and record["target"] == "client",
            "Use the pinned rendered client")
    require(not record["left_out"] and len(record["mods"]) == len(EXPECTED)
            and {m["id"]: (m["version"], m["sha256"]) for m in record["mods"]} == EXPECTED,
            "Use the tested Foundry and JEI native pair")
    require({lib["mod"] for lib in record["libraries"] if lib["kind"] == "mod"} == set(EXPECTED),
            "Missing native library")
    for lib in record["libraries"]:
        require(digest(s.args.game.parent / lib["file"]) == lib["sha256"], "Native library mismatch")
    for mod, _, sha in PACKS:
        require(digest(s.args.partner / (mod + ".hmod")) == sha, "Wrong partner package " + mod)


def prepare(s):
    validate(s)
    s.args.startup_timeout = 360
    options(s)
    mods = s.game_dir / "horizon-mods"
    mods.mkdir()
    for mod, _, _ in PACKS:
        name = mod + ".hmod"
        shutil.copyfile(s.args.partner / name, mods / name)
    (s.game_dir / "horizon-mods.txt").write_text(
        "".join(f"mod.{mod}:true\n" for mod, _, _ in PACKS), encoding="ascii")


def combined(s):
    validate(s)
    frames = {}
    checks = []
    mark = checks.append

    def check_modules():
        for mod, _, sha in PACKS:
            require(digest(s.game_dir / "horizon-mods" / (mod + ".hmod")) == sha, mod)
        log = (s.run / f"client-{s.generation}.log").read_text(encoding="utf-8", errors="replace")
        check_wasm_log(log.splitlines(), expected=2)

    def snap(name):
        s.call("wait", 8)
        path = s.run / (name + ".png")
        s.call("screenshot", str(path))
        frames[name] = digest(path)

    check_modules()
    mark("two_native_libraries_and_three_partner_archives")
    baseline = transfer(s, "smelting")
    require(len(baseline["checks"]) == 11, baseline)
    mark("jei_iron_transfers_and_component_limits")
    s.command("gamemode creative")
    s.setblock(POS, "minecraft:air")
    s.setblock(POS, "ironfurnaces:iron_furnace")
    s.held(RAW)
    s.command("gamemode survival")
    require(s.call("inventory")["counts"].get(RAW, 0) == 1, "Expected one raw silver")
    s.call("tp", 4.5, 200, 0.5)
    s.call("interact", *POS, "north")
    s.call("wait", 30)
    s.call("click-at", 384, 224)
    s.call("type", "raw silver")
    s.call("key", "enter", "tap")
    snap("silver-search")
    # In the VastOres results Raw Silver precedes Block of Raw Silver.
    s.call("click-at", 376, 35, "right")
    snap("silver-uses")
    s.call("click-at", 222, 16)
    s.call("scroll-at", 50, 40, 0)
    snap("silver-recipe")
    s.call("click-at", 266, 95)
    s.call("wait", 5)
    s.sprint(40)
    s.expect_slot(POS, 0, RAW, 1)
    require(s.call("inventory")["counts"].get(RAW, 0) == 0, "JEI did not debit the player")
    mark("jei_transfers_one_raw_silver")
    s.call("key", "escape", "tap")
    s.call("wait", 5)
    s.call("close")
    s.call("tp", 4.5, 200, -1.5)
    s.call("look-at-block", *POS, "north")
    s.command("item replace block 4 200 2 container.1 with minecraft:coal 1")
    s.command("tick unfreeze")
    time.sleep(4)
    s.command("tick freeze")
    s.call("look-at-block", *POS, "north")
    paid = s.integer(POS, "CookTime")
    require(0 < paid < 160, paid)
    require("ironfurnaces:iron_furnace" in json.dumps(s.call("looking-at")), "Wrong target")
    snap("silver-cooking")
    if paid < 159:
        s.sprint(159 - paid)
    s.expect_slot(POS, 0, RAW, 1)
    s.expect_slot(POS, 2, PRODUCT, 0)
    s.sprint(1)
    s.expect_slot(POS, 0, RAW, 0)
    s.expect_slot(POS, 2, PRODUCT, 1)
    mark("one_silver_ingot_at_160_ticks")
    s.command("tick unfreeze")
    time.sleep(2)
    s.command("tick freeze")
    require("ironfurnaces:iron_furnace" in json.dumps(s.call("looking-at")), "Lost output target")
    snap("silver-cooked")
    s.command("data merge block 4 200 2 {Side5:2}")
    for pos, block in (((6, 200, 2), "drive"), ((6, 200, 1), "creative_energy_cell"),
                       ((5, 200, 2), "import_bus[facing=west]")):
        s.command(f"setblock {pos[0]} {pos[1]} {pos[2]} ae2:{block}")
        require(s.call("block", *pos)["block"] == "ae2:" + block.split("[")[0], block)
    s.sprint(20)
    s.command('data merge block 5 200 2 {ae2_filter:{id:"minecraft:iron_ingot",count:1}}')
    s.command("item replace block 6 200 2 container.0 with ae2:item_storage_cell_1k 1")
    s.sprint(160)
    s.expect_slot(POS, 2, PRODUCT, 1)
    contents = s.command("data get block 6 200 2 Items")["chat"]
    require(any("ae2:item_storage_cell_1k" in line and PRODUCT not in line for line in contents),
            "Expected an empty cell behind the iron filter")
    mark("ae2_iron_filter_rejects_silver")
    s.command('data merge block 5 200 2 {ae2_filter:{id:"vastores:silver_ingot",count:1}}')
    for ticks in (160, 320):
        s.sprint(ticks)
        s.expect_slot(POS, 2, PRODUCT, 0)
        data = s.command("data get block 6 200 2 Items")["chat"]
        require(any('k: ["vastores:silver_ingot|0|0|"]' in line and 'a: [L; 1L]' in line
                    for line in data), data)
    mark("ae2_collects_exactly_one_silver_ingot_after_retry")
    s.setblock((7, 200, 2), "ae2:terminal")
    s.sprint(40)
    s.call("tp", 7.5, 200, 0.5)
    s.call("interact", 7, 200, 2, "north")
    s.call("wait", 30)
    snap("silver-terminal")
    require(s.call("inventory")["counts"].get(PRODUCT, 0) == 0, "Unexpected silver in inventory")
    for _ in range(2):
        s.call("click-slot", 300, "shift")
        s.sprint(10)
        require(s.call("inventory")["counts"].get(PRODUCT, 0) == 1, "Expected one withdrawal")
        cell = s.command("data get block 6 200 2 Items")["chat"]
        require(any("ae2:item_storage_cell_1k" in line and PRODUCT not in line for line in cell), cell)
    snap("silver-withdrawn")
    mark("terminal_withdrawal_debits_cell_and_empty_retry_has_no_effect")
    s.call("close")
    s.sprint(320)
    s.expect_slot(POS, 2, PRODUCT, 0)
    require(s.call("inventory")["counts"].get(PRODUCT, 0) == 1, "Unexpected product after idle ticks")
    contents = s.command("data get block 6 200 2 Items")["chat"]
    require(any("ae2:item_storage_cell_1k" in line and PRODUCT not in line for line in contents),
            "Unexpected stock after withdrawal")
    mark("one_ingot_in_player_only_after_320_more_ticks")
    s.stop()
    check_modules()
    require(len(set(frames.values())) == len(frames), frames)
    return dict(sdk=PIN, sources=EXPECTED, partners=PACKS, checks=checks,
                iron=baseline, frames=frames, paid_ticks=paid, screenshot_review_required=True)


if __name__ == "__main__":
    CASES.clear()
    CASES["combined"] = combined
    main(prepare=prepare, partner=True)
