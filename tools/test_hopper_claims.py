"""Keep the menu open while a hopper takes one of two cooked gold ingots."""
import json

from smoke import CASES, main, require

OUTPUT = "minecraft:gold_ingot"
RECIPE = "minecraft:gold_ingot_from_smelting_raw_gold"
BANK = f'RecipesUsed."{RECIPE}"'
LEARNED = ["Took 1 recipe(s) from FurnaceTest"]
ABSENT = ["No recipes could be forgotten"]


def distribution(s, x, partial):
    pos, hopper, chest = (x, 200, 2), (x, 199, 2), (x, 198, 2)
    s.command("tick freeze")
    s.setblock(hopper, "minecraft:bedrock")
    s.setblock(chest, "minecraft:chest")
    s.seed(pos, "iron", 2)
    s.command(f"item replace block {x} 200 2 container.0 with minecraft:raw_gold 2")
    s.command(f"data merge block {x} 200 2 {{Side0:2,AutoOutput:0}}")
    s.sprint(320)
    s.expect_slot(pos, 2, OUTPUT, 2)
    require(s.integer(pos, BANK) == 2, "Expected a real two-recipe bank")
    s.command("gamemode survival")
    s.command("recipe give @s " + RECIPE)

    def check_book(expected):
        reply = s.command("recipe take @s " + RECIPE)["chat"]
        require(reply == expected, (expected, reply))

    def xp():
        return s.call("state")["player"]["xp"]["total"]

    def inventory(gold):
        counts = s.call("inventory")["counts"]
        require(counts.get(OUTPUT, 0) == gold and
                counts.get("minecraft:cobblestone") == (35 if gold else 36) * 64,
                ("wrong player inventory", gold, counts))

    def stored(n):
        items = [slot for slot in s.slots(chest) + s.slots(hopper) if slot]
        require(all(slot["item"] == OUTPUT for slot in items)
                and sum(slot["count"] for slot in items) == n, (n, items))

    def make_room():
        s.command("item replace entity @s hotbar.8 with minecraft:gold_ingot 63")
        s.call("wait", 4)
        inventory(63)

    def shift():
        require(s.call("screen")["screen"] == "container", "Expected original menu")
        s.call("click-slot", 302, "shift")
        s.call("wait", 4)
        require(s.call("menu")["carried"] is None, "Unexpected carried stack")

    check_book(LEARNED)
    check_book(ABSENT)
    frozen = s.numeric("time query gametime")
    s.setblock(hopper, "minecraft:hopper[facing=down]")
    s.interact(pos, close=False)
    for group, size in (("hotbar", 9), ("inventory", 27)):
        for i in range(size):
            s.command(f"item replace entity @s {group}.{i} with minecraft:cobblestone 64")
    s.call("wait", 4)
    inventory(0)
    if partial:
        make_room()
    before = xp()
    stored(0)
    shift()
    s.expect_slot(pos, 2, OUTPUT, 1 if partial else 2)
    inventory(64 if partial else 0)
    require(s.numeric("time query gametime") == frozen, "A tick intervened before the pull")
    s.sprint(1)
    s.call("wait", 4)
    stored(1)
    s.expect_slot(pos, 2, OUTPUT, 0 if partial else 1)
    inventory(64 if partial else 0)
    require(s.call("screen")["screen"] == "container", "Menu closed during hopper pull")
    if not partial:
        check_book(ABSENT)
        require(xp() == before and s.integer(pos, BANK) == 2, "Failed click spent bank")
        make_room()
        shift()
        s.expect_slot(pos, 2, OUTPUT, 0)
        inventory(64)
    s.call("close")
    s.sprint(200)
    s.call("wait", 5)
    check_book(LEARNED)
    require(xp() == before + 2, ("Wrong gold XP payout", before, xp()))
    s.sprint(320)
    s.call("wait", 4)
    check_book(ABSENT)
    require(xp() == before + 2, "Repeated payout")
    stored(1)
    inventory(64)
    s.expect_slot(pos, 2, OUTPUT, 0)
    return dict(cooked=2, first_click_taken=int(partial), first_tick_hopper=1,
                retry_taken=int(not partial), player_gain=1, xp=2, unlocks=1,
                subsequent_ticks=320, duplicate_awards=0)


def claims(s):
    record = json.loads(s.args.game.with_name("native-mods.json").read_text(encoding="utf-8"))
    require([(m["id"], m["sha256"]) for m in record["mods"]] ==
            [("ironfurnaces_foundry", "cbf8c6e9b01f0ba079b3c24534652fa2b0af3f241d7037ee926b0e4d825bc491")],
            "Use the tested Foundry client")
    return dict(sdk=record["horizon"], source=record["mods"][0]["sha256"],
                rejected=distribution(s, 4, False), partial=distribution(s, 12, True))


if __name__ == "__main__":
    CASES.clear()
    CASES["hopper_claims"] = claims
    main()
