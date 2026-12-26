"""Exercise one pinned partner per fresh, rendered integrated save."""
import hashlib
import json
import time
import tomllib
import zipfile

from smoke import CASES, main, require
from test_crafting_table import exercise

PARTNERS = {
    "ae2": ("ae2_horizon", "0.8.6-preview.8+foundry.6", "50dfb3d36969c7f63434b5cd040f20cfa98027ea6e8cb021536dd3fb566d2401"),
    "silver": ("vastores", "0.4.1", "d50a6839ce8f52d0961ba5887431e194a6f7e9756c7958562e2e6d615af36af4"),
    "jade": ("jade_horizon", "0.1.3", "5f845a73d672479d703c5b042b153403b8f97bff01c5afa103ad25c4db508fe0"),
    "jade-preview": ("jade_horizon", "0.1.3", "36b48f3ac7733cc9c5646b2033d57e3ed9dd6a95be1fbef3f48da889d3e383b9"),
    "jade-factory": ("jade_horizon", "0.1.3+foundry.6", "38b9db2fd6b120b09cd1dc7b0c583e4bcbb203369a05c689ec1f6c49f1fd6593"),
}
PREVIEW_WASM = {
    "ae2": "b1b86a276f8cfa36b011bcefae043b63a34ef8dd51d53a1195cadcd128892670",
    "jade-preview": "55dd89f4541e3e87ed2edb2b959c69653f179d52a0e6b42e88e540b085f7c5be",
    "jade-factory": "84b4344df90915abbd7b7e7ccecce8114df3d64b2193f3b03c5471b5cf6951b6",
}


def prepare(s):
    require(s.args.only in PARTNERS and s.args.windowed, "Use --windowed and choose one --only case")
    partner, version, digest = PARTNERS[s.args.only]
    data = s.args.partner.read_bytes()
    require(hashlib.sha256(data).hexdigest() == digest, "Wrong registry partner")
    with zipfile.ZipFile(s.args.partner) as z:
        info = tomllib.loads(z.read("horizon-mod.toml").decode())
        require(info["id"] == partner and info["version"] == version, "Partner identity changed")
        if partner == "vastores":
            tag = json.loads(z.read("data/c/tags/item/ingots/silver.json"))
            require(tag["values"] == ["vastores:silver_ingot"], tag)
        else:
            require(hashlib.sha512(z.read("mod.wasm")).hexdigest() == info["wasm"]["sha512"], "WASM checksum")
            if s.args.only in PREVIEW_WASM:
                sdk = tomllib.loads(z.read("Cargo.toml").decode())["package"]["metadata"]["horizon"]["sdk"]
                require(sdk == "c666da0ce8ba97d5542e9d321d40f9df10455e29", "Wrong preview SDK")
                require(hashlib.sha256(z.read("mod.wasm")).hexdigest() ==
                        PREVIEW_WASM[s.args.only], "Wrong preview WASM")
    mods = json.loads((s.args.game.parent / "native-mods.json").read_text())["mods"]
    require([(m["id"], m["version"], m["sha256"]) for m in mods] == [
        ("ironfurnaces_foundry", "0.3.5-dev.10", "d3ae13497d63c364698c06cb61abfc310512857bbaadeb6dbeb4942881687819")],
        "Expected the tested standalone Foundry client")
    directory = s.game_dir / "horizon-mods"
    directory.mkdir()
    (directory / (partner + ".hmod")).write_bytes(data)
    (s.game_dir / "horizon-mods.txt").write_text(f"mod.{partner}:true\n", encoding="ascii")
    if partner == "jade_horizon":
        (s.game_dir / "options.txt").write_text("tutorialStep:none\nchatScale:0.5\n", encoding="ascii")


def check_load(s):
    log = (s.run / f"client-{s.generation}.log").read_text(encoding="utf-8", errors="replace")
    for line in log.splitlines():
        if any(reason in line for reason in ("refused:", "stopped its group", "Decode(Eof)")):
            raise AssertionError(line[-400:])
    if PARTNERS[s.args.only][0] in ("jade_horizon", "ae2_horizon"):
        require("wasm mods loaded (1)" in log, "No positive evidence of the partner loading")


def ae2(s):
    check_load(s)
    pos = (4, 200, 2)
    s.seed(pos, count=1)
    s.setblock((5, 200, 2), "ae2:energy_acceptor")
    s.sprint(160)
    check_load(s)
    s.expect_slot(pos, 2, "minecraft:iron_ingot", 1)
    block = s.call("block", 5, 200, 2)
    require(block["loaded"] and block["block"] == "ae2:energy_acceptor", block)
    return block


def silver(s):
    check_load(s)
    pos = (4, 200, 2)
    s.setblock(pos, "ironfurnaces:iron_furnace")
    s.call("container", *pos, "vastores:raw_silver", 1)
    s.call("container", *pos, "minecraft:coal", 1)
    s.expect_slot(pos, 0, "vastores:raw_silver", 1)
    s.sprint(57)
    require(s.integer(pos, "CookTime") == 57, "No silver progress")
    s.stop()
    s.start()
    check_load(s)
    require(s.integer(pos, "CookTime") == 57, "Silver progress changed across restart")
    s.sprint(102)
    s.expect_slot(pos, 2, "vastores:silver_ingot", 0)
    s.sprint(1)
    s.expect_slot(pos, 2, "vastores:silver_ingot", 1)
    s.expect_slot(pos, 0, "vastores:raw_silver", 0)
    s.sprint(320)
    s.expect_slot(pos, 2, "vastores:silver_ingot", 1)
    s.setblock(pos, "minecraft:air")
    s.setblock(pos, "ironfurnaces:iron_furnace")
    s.interact(pos, "ironfurnaces:augment_factory")
    s.expect_slot(pos, 5, "ironfurnaces:augment_factory", 1)
    s.sprint(1)
    s.command("data merge block 4 200 2 {energy:8000,AutoSplit:1}")
    s.command("item replace block 4 200 2 container.9 with vastores:raw_silver 2")
    s.sprint(1)
    for slot in (9, 10):
        s.expect_slot(pos, slot, "vastores:raw_silver", 1)
    s.sprint(159)
    require(s.integer(pos, "energy") == 0, "Incorrect factory energy debit")
    for delay in (0, 320):
        if delay:
            s.sprint(delay)
        for slot in (9, 10):
            s.expect_slot(pos, slot, "vastores:raw_silver", 0)
            s.expect_slot(pos, slot + 6, "vastores:silver_ingot", 1)
    s.setblock(pos, "minecraft:air")
    return dict(partner=PARTNERS["silver"], saved_ticks=57, first_output_tick=160, outputs_after_480=1,
                factory=dict(split=[1, 1], energy_used=8000, outputs_at_160_and_480=[1, 1]),
                crafting=exercise(s, optional=True, silver=True))


def jade(s):
    check_load(s)
    pos = (4, 200, 2)
    s.seed(pos, count=2)
    s.command("gamemode survival")
    s.call("tp", 4.5, 200, -1.5)
    s.call("look-at-block", *pos, "north")
    s.command("tick unfreeze")
    time.sleep(4)
    s.command("tick freeze")
    s.call("wait", 6)
    require(0 < s.integer(pos, "CookTime") < 160, "Expected an active cook")
    s.call("look-at-block", *pos, "north")
    s.call("wait", 10)
    target = s.call("looking-at")
    require("ironfurnaces:iron_furnace" in json.dumps(target), target)
    s.call("screenshot", str(s.run / "jade-cooking.png"))
    paid = s.integer(pos, "CookTime")
    s.sprint(320 - paid)
    s.expect_slot(pos, 2, "minecraft:iron_ingot", 2)
    s.command("tick unfreeze")
    time.sleep(3)
    require("ironfurnaces:iron_furnace" in json.dumps(s.call("looking-at")), "Lost the target")
    s.call("screenshot", str(s.run / "jade-output.png"))
    s.command("tick freeze")
    s.expect_slot(pos, 2, "minecraft:iron_ingot", 2)
    # The iron factory uses the middle two lanes. Give each a different input
    # so a single-slot overlay cannot be mistaken for a complete inventory.
    s.command("gamemode creative")
    s.setblock(pos, "minecraft:air")
    s.setblock(pos, "ironfurnaces:iron_furnace")
    s.interact(pos, "ironfurnaces:augment_factory")
    s.expect_slot(pos, 5, "ironfurnaces:augment_factory", 1)
    s.held(None)
    s.sprint(1)
    s.command("data merge block 4 200 2 {energy:8000}")
    stagger = 40 if s.args.only == "jade-factory" else 0
    for slot, material in ((9, "iron"), (10, "gold")):
        s.command(f"item replace block 4 200 2 container.{slot} with minecraft:raw_{material} 1")
        if stagger and slot == 9:
            s.sprint(stagger)
    s.command("gamemode survival")
    s.call("look-at-block", *pos, "north")
    s.sprint(40)
    s.command("tick unfreeze")
    time.sleep(2)
    s.command("tick freeze")
    s.call("wait", 10)
    progress = [s.integer(pos, f"LaneProgress{i}") for i in (2, 3)]
    require(0 < progress[1] and progress[1] + stagger == progress[0] < 160, progress)
    require("ironfurnaces:iron_furnace" in json.dumps(s.call("looking-at")), "Lost the factory")
    s.call("screenshot", str(s.run / "jade-factory.png"))
    s.sprint(160 - progress[0])
    s.expect_slot(pos, 15, "minecraft:iron_ingot", 1)
    if stagger:
        s.expect_slot(pos, 16, "minecraft:gold_ingot", 0)
        require(s.integer(pos, "LaneProgress3") == 160 - stagger, "Gold progress changed")
        s.sprint(stagger)
    require(s.integer(pos, "energy") == 0, "Incorrect factory debit")
    s.command("tick unfreeze")
    time.sleep(2)
    s.command("tick freeze")
    s.expect_slot(pos, 15, "minecraft:iron_ingot", 1)
    s.expect_slot(pos, 16, "minecraft:gold_ingot", 1)
    require("ironfurnaces:iron_furnace" in json.dumps(s.call("looking-at")), "Lost the factory")
    s.call("screenshot", str(s.run / "jade-factory-output.png"))
    check_load(s)
    frames = {name: hashlib.sha256((s.run / name).read_bytes()).hexdigest()
              for name in ("jade-cooking.png", "jade-output.png",
                           "jade-factory.png", "jade-factory-output.png")}
    require(len(set(frames.values())) == len(frames), "Duplicate screenshots")
    return dict(partner=PARTNERS[s.args.only], cook_ticks=paid, output=2, screenshots=frames,
                factory_progress=progress, factory_energy=8000, factory_outputs=["iron", "gold"],
                screenshot_review_required=True)


if __name__ == "__main__":
    CASES.clear()
    CASES["ae2"] = ae2
    CASES["silver"] = silver
    CASES["jade"] = jade
    CASES["jade-preview"] = jade
    CASES["jade-factory"] = jade
    main(prepare=prepare, partner=True)
