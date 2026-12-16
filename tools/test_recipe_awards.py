"""Verify that a result-slot extraction teaches the actual recipe to the player."""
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


if __name__ == "__main__":
    CASES.clear()
    CASES["recipe_award"] = award
    main()
