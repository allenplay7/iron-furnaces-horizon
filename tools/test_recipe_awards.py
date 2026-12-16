"""Verify that a result-slot extraction teaches the actual recipe to the player."""
import json

from smoke import CASES, main, require


def award(s):
    pos = (4, 200, 2)
    recipe = "minecraft:iron_ingot_from_smelting_raw_iron"
    s.seed(pos, "iron", 8)
    s.sprint(1280)
    s.expect_slot(pos, 2, "minecraft:iron_ingot", 8)
    s.command("gamemode survival")
    s.command("recipe give @s " + recipe)
    learned = ["Took 1 recipe(s) from FurnaceTest"]
    absent = ["No recipes could be forgotten"]
    require(s.command("recipe take @s " + recipe)["chat"] == learned, "Recipe control failed")
    require(s.command("recipe take @s " + recipe)["chat"] == absent, "Recipe already known")
    s.interact(pos, close=False)
    before = s.call("state")["player"]["xp"]["total"]
    s.call("click-slot", 302, "shift")
    s.call("wait", 4)
    s.expect_slot(pos, 2, "minecraft:iron_ingot", 0)
    require(s.call("inventory")["counts"].get("minecraft:iron_ingot") == 8, "Missing output")
    s.call("close")
    s.sprint(200)
    s.call("wait", 4)
    after = s.call("state")["player"]["xp"]["total"]
    require(after > before, (before, after))
    result = s.command("recipe take @s " + recipe)
    require(result["chat"] == learned, result)
    s.sprint(40)
    require(s.command("recipe take @s " + recipe)["chat"] == absent, "Repeated award")
    return dict(recipe=recipe, xp_before=before, xp_after=after)


def factory_awards(s):
    pos = (4, 200, 2)
    result = {}
    for mode, ingredient, output, recipe in (
        ("blasting", "raw_iron", "iron_ingot", "iron_ingot_from_blasting_raw_iron"),
        ("smoking", "beef", "cooked_beef", "cooked_beef_from_smoking"),
    ):
        data = json.loads((s.args.resources / "data/minecraft/recipe" / (recipe + ".json")).read_text())
        ticks = max(1, 160 * data["cookingtime"] // 200)
        cost = 20 * data["cookingtime"]
        s.command("gamemode survival")
        s.setblock(pos, "minecraft:air")
        s.setblock(pos, "ironfurnaces:iron_furnace")
        for slot, augment in ((5, "factory"), (3, mode)):
            s.interact(pos, "ironfurnaces:augment_" + augment)
            s.expect_slot(pos, slot, "ironfurnaces:augment_" + augment, 1)
        s.sprint(1)
        s.command("data merge block 4 200 2 " + json.dumps(dict(energy=cost, AutoSplit=0)))
        s.command("item replace block 4 200 2 container.9 with minecraft:" + ingredient + " 1")
        s.sprint(ticks)
        s.expect_slot(pos, 15, "minecraft:" + output, 1)
        require(s.integer(pos, "energy") == 0, "Wrong factory energy cost")
        key = "minecraft:" + recipe
        s.command("recipe give @s " + key)
        learned = ["Took 1 recipe(s) from FurnaceTest"]
        absent = ["No recipes could be forgotten"]
        require(s.command("recipe take @s " + key)["chat"] == learned, "Control failed")
        s.interact(pos, close=False)
        # The other active lane is empty. Clicking it must leave the
        # occupied lane and the player's recipe book unchanged.
        s.call("click-slot", 316, "shift")
        s.call("wait", 4)
        s.sprint(2)
        s.expect_slot(pos, 15, "minecraft:" + output, 1)
        require(s.command("recipe take @s " + key)["chat"] == absent, "Empty lane awarded a recipe")
        s.call("click-slot", 315, "shift")
        s.call("wait", 4)
        s.call("close")
        s.sprint(20)
        s.expect_slot(pos, 15, "minecraft:" + output, 0)
        require(s.call("inventory")["counts"].get("minecraft:" + output) == 1, "Missing result")
        require(s.command("recipe take @s " + key)["chat"] == learned, key)
        s.sprint(40)
        require(s.command("recipe take @s " + key)["chat"] == absent, "Repeated award")
        result[mode] = dict(recipe=key, energy=cost, ticks=ticks, awards=1, empty_lane_awards=0)
    return result


if __name__ == "__main__":
    CASES.clear()
    CASES["recipe_award"] = award
    CASES["factory_awards"] = factory_awards
    main()
