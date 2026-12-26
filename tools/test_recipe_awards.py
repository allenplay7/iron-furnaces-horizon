"""Verify that a result-slot extraction teaches the actual recipe to the player."""
import json
import re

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
    # Eight vanilla iron recipes at 0.7 XP each yield either five or
    # six points, depending on the engine's fractional rounding.
    require(after - before in (5, 6), ("Wrong iron XP payout", before, after))
    result = s.command("recipe take @s " + recipe)
    require(result["chat"] == learned, result)
    s.sprint(320)
    s.call("wait", 4)
    require(s.command("recipe take @s " + recipe)["chat"] == absent, "Repeated award")
    require(s.call("state")["player"]["xp"]["total"] == after, "Repeated iron XP payout")

    # Gold has an integral one-XP cooking reward, so a real eight-item
    # batch provides an exact, non-random payout oracle in this same world.
    gold_recipe = "minecraft:gold_ingot_from_smelting_raw_gold"
    gold_data = json.loads((s.args.resources / "data/minecraft/recipe" /
                            "gold_ingot_from_smelting_raw_gold.json").read_text())
    require(gold_data["experience"] == 1.0, "Expected pinned vanilla gold recipe XP")
    s.seed(pos, "iron", 8)
    s.command("item replace block 4 200 2 container.0 with minecraft:raw_gold 8")
    s.sprint(1280)
    s.expect_slot(pos, 2, "minecraft:gold_ingot", 8)
    require(s.integer(pos, 'RecipesUsed."' + gold_recipe + '"') == 8,
            "Eight gold recipes were not banked")
    s.command("recipe give @s " + gold_recipe)
    require(s.command("recipe take @s " + gold_recipe)["chat"] == learned, "Gold recipe control failed")
    require(s.command("recipe take @s " + gold_recipe)["chat"] == absent, "Gold recipe already known")
    s.interact(pos, close=False)
    gold_before = s.call("state")["player"]["xp"]["total"]
    require(gold_before == after, "Unexpected XP before gold extraction")
    s.call("click-slot", 302, "shift")
    s.call("wait", 4)
    s.expect_slot(pos, 2, "minecraft:gold_ingot", 0)
    require(s.call("inventory")["counts"].get("minecraft:gold_ingot") == 8, "Missing gold output")
    s.call("close")
    s.sprint(200)
    s.call("wait", 4)
    gold_after = s.call("state")["player"]["xp"]["total"]
    require(gold_after - gold_before == 8, ("Wrong gold XP payout", gold_before, gold_after))
    require(s.command("recipe take @s " + gold_recipe)["chat"] == learned, "Gold recipe not awarded")
    s.sprint(320)
    s.call("wait", 4)
    require(s.call("state")["player"]["xp"]["total"] == gold_after, "Repeated gold XP payout")
    require(s.command("recipe take @s " + gold_recipe)["chat"] == absent, "Repeated gold recipe award")
    mixed_bank = stale_bank_awards(s)
    return dict(recipe=recipe, xp_before=before, xp_after=after,
                iron_xp=after - before, gold_recipe=gold_recipe,
                gold_xp=gold_after - gold_before, duplicate_xp=0,
                subsequent_ticks=320, mixed_bank=mixed_bank)


def mixed_bank_observation(s, pos, inventory):
    """Read-only, fixture-only diagnostics; never emit raw player or menu data."""
    def count_condition(command):
        try:
            chat = s.command(command).get("chat", [])
        except RuntimeError:
            return None
        for line in reversed(chat):
            match = re.fullmatch(r"Test passed, count: ([0-9]+)", line)
            if match:
                return int(match.group(1))
            if line == "Test failed":
                return 0
        return None

    def gold_count(slot):
        return slot["count"] if slot and slot["item"] == "minecraft:gold_ingot" else 0

    # Compare the control inventory with the host command's item count.
    # The entity predicate also detects nearby dropped gold from earlier steps.
    # The pinned control endpoint counts the cursor (carried) together with
    # actual inventory slots. Keep that distinction and the exact location
    # of each reported gold stack without logging other items or components.
    locations = []
    for section in ("hotbar", "main", "armor"):
        for slot in inventory[section]:
            if gold_count(slot):
                locations.append(dict(section=section, slot=slot["slot"],
                                      count=gold_count(slot)))
    for section in ("offhand", "carried"):
        stack = inventory[section]
        if gold_count(stack):
            locations.append(dict(section=section, count=gold_count(stack)))
    result = dict(
        client_gold=inventory["counts"].get("minecraft:gold_ingot", 0),
        client_gold_locations=locations,
        command_gold=count_condition(
            "execute if items entity @s container.* minecraft:gold_ingot"),
        nearby_gold_entities=count_condition(
            'execute if entity @e[type=minecraft:item,distance=..8,'
            'nbt={Item:{id:"minecraft:gold_ingot"}}]'),
        furnace_gold=gold_count(s.slot(pos, 2)),
    )
    try:
        ui = s.call("ui")
        result["screen"] = ui.get("screen")
        result["output_widget_visible"] = any(
            widget.get("id") == "slot-302" for widget in ui.get("widgets", []))
    except RuntimeError:
        result["screen"] = "unavailable"
    return result


def reload_mixed_bank(s, pos):
    s.call("save")
    s.stop()
    s.start()
    for _ in range(20):
        s.call("wait", 10)
        s.sprint(1)
        block = s.call("block", *pos)
        if block.get("loaded") and block.get("block") == "ironfurnaces:iron_furnace":
            break
    else:
        raise AssertionError("Diagnostic reload chunk not ready")
    s.command("gamemode survival")
    s.call("wait", 4)


def check_gold_transfer(s, pos, phase):
    from test_inventory_sync import authoritative_count
    observed = mixed_bank_observation(s, pos, s.call("inventory"))
    observed["clear_query_gold"] = authoritative_count(s, "minecraft:gold_ingot")
    require(observed["client_gold"] == observed["clear_query_gold"] == 1
            and observed["client_gold_locations"] == [dict(section="hotbar", slot=8, count=1)]
            and observed["nearby_gold_entities"] == 0 and observed["furnace_gold"] == 0,
            ("Mixed-bank inventory mismatch", phase, observed))
    s.expect_slot(pos, 2, "minecraft:gold_ingot", 0)
    return observed


def mixed_bank_persistence(s, pos):
    """Failure-only checks: distinguish a menu ghost from saved duplicate gold."""
    observations = {}
    def capture(label):
        inventory = s.call("inventory")
        snapshot = mixed_bank_observation(s, pos, inventory)
        # Java's /clear maxCount=0 queries a count without removing items.
        # Only run this after closing the menu and after the original failure.
        snapshot["clear_query_gold"] = None
        try:
            chat = s.command("clear @s minecraft:gold_ingot 0").get("chat", [])
            for line in reversed(chat):
                match = re.fullmatch(r"Found ([0-9]+) matching item(?:s|\(s\))? on player FurnaceTest\.?", line)
                if match:
                    snapshot["clear_query_gold"] = int(match.group(1))
                    break
        except RuntimeError:
            pass
        observations[label] = snapshot

    # Do not click or clear inventory again. Close the menu, advance the
    # frozen world, and reload the very same disposable save.
    try:
        s.call("close")
        s.call("wait", 4)
        capture("closed")
        s.sprint(40)
        s.call("wait", 4)
        capture("settled_40_ticks")
        reload_mixed_bank(s, pos)
        capture("reloaded")
    except (RuntimeError, AssertionError, TimeoutError, OSError, KeyError, ValueError) as error:
        # Keep the original failing assertion and never print raw control
        # replies, local paths, session data or player NBT from this probe.
        observations["probe_error"] = type(error).__name__
    return observations


def stale_bank_awards(s):
    """Integrated-client counterpart to the dedicated mixed-bank fixture."""
    pos = (4, 200, 2)
    gold = "minecraft:gold_ingot_from_smelting_raw_gold"
    crafting = "minecraft:crafting_table"
    missing = "foundry_qa:missing_recipe"
    learned = ["Took 1 recipe(s) from FurnaceTest"]
    absent = ["No recipes could be forgotten"]
    s.seed(pos, "iron", 1)
    s.command("item replace block 4 200 2 container.0 with minecraft:raw_gold 1")
    s.sprint(160)
    s.expect_slot(pos, 2, "minecraft:gold_ingot", 1)
    require(s.integer(pos, 'RecipesUsed."' + gold + '"') == 1,
            "Real gold output must have a banked recipe before injection")
    # Simulate IDs left over after a datapack changes. Keep the actual cooked
    # result and its legitimate recipe; inject only the two stale entries.
    s.command('data merge block 4 200 2 {RecipesUsed:{"minecraft:crafting_table":1,'
              '"foundry_qa:missing_recipe":1}}')
    # On this SDK, reloading sparse NBT keeps only through the last occupied
    # slot (result 2). Do not advance a machine tick to repair the inventory.
    loaded_width = len(s.slots(pos))
    require(loaded_width == 3, ("Expected sparse furnace fixture", loaded_width))
    for key in (gold, crafting, missing):
        require(s.integer(pos, 'RecipesUsed."' + key + '"') == 1,
                ("Mixed bank was not established", key))
    s.command("gamemode survival")
    for key in (gold, crafting):
        s.command("recipe give @s " + key)
        require(s.command("recipe take @s " + key)["chat"] == learned,
                ("Recipe positive control failed", key))
        require(s.command("recipe take @s " + key)["chat"] == absent,
                ("Recipe already known", key))
    s.interact(pos, close=False)
    # interact() clears the preceding batch from the player inventory.
    # Establish an observed empty baseline before the single extraction;
    # rendered integrated clients may apply inventory updates asynchronously.
    for _ in range(10):
        inventory_before = s.call("inventory")
        gold_before = inventory_before["counts"].get("minecraft:gold_ingot", 0)
        if gold_before == 0:
            break
        s.call("wait", 4)
    require(gold_before == 0, ("Mixed-bank inventory not empty before click", gold_before))
    s.expect_slot(pos, 2, "minecraft:gold_ingot", 1)
    before = s.call("state")["player"]["xp"]["total"]
    before_click = mixed_bank_observation(s, pos, inventory_before)
    opened_width = len(s.slots(pos))
    require(opened_width == 19, ("Player inventory offset at open", opened_width))
    s.call("click-slot", 302, "shift")
    # Wait for both client inventory and furnace state; never repeat the click.
    for _ in range(10):
        s.call("wait", 4)
        inventory_after = s.call("inventory")
        gold_after_click = inventory_after["counts"].get("minecraft:gold_ingot", 0)
        if gold_after_click > 1:
            after_click = mixed_bank_observation(s, pos, inventory_after)
            print("Mixed-bank duplicate diagnostic:", json.dumps(dict(
                before=before_click, after=after_click)), flush=True)
            persistence = mixed_bank_persistence(s, pos)
            print("Mixed-bank persistence diagnostic:",
                  json.dumps(persistence), flush=True)
        require(gold_after_click <= 1, ("Mixed-bank duplicate output", gold_after_click))
        if gold_after_click == 1 and s.slot(pos, 2) is None:
            break
    s.expect_slot(pos, 2, "minecraft:gold_ingot", 0)
    require(gold_after_click == 1,
            ("Mixed-bank output did not transfer exactly once", gold_before, gold_after_click))
    s.call("close")
    s.call("wait", 4)
    closed = check_gold_transfer(s, pos, "closed")
    s.sprint(40)
    s.call("wait", 4)
    settled = check_gold_transfer(s, pos, "settled_40_ticks")
    s.sprint(160)
    s.call("wait", 4)
    after = s.call("state")["player"]["xp"]["total"]
    require(after - before == 1, ("Mixed bank changed gold XP", before, after))
    require(s.command("recipe take @s " + gold)["chat"] == learned,
            "Mixed bank suppressed the legitimate recipe")
    require(s.command("recipe take @s " + crafting)["chat"] == absent,
            "Stale crafting recipe was incorrectly awarded")
    s.sprint(320)
    s.call("wait", 4)
    require(s.call("state")["player"]["xp"]["total"] == after,
            "Mixed bank repaid XP")
    for key in (gold, crafting):
        require(s.command("recipe take @s " + key)["chat"] == absent,
                ("Mixed bank repeated a recipe award", key))
    s.expect_slot(pos, 2, "minecraft:gold_ingot", 0)
    final_gold = s.call("inventory")["counts"].get("minecraft:gold_ingot", 0)
    require(final_gold == 1, ("Mixed-bank final gold count", final_gold))
    reload_mixed_bank(s, pos)
    reloaded = check_gold_transfer(s, pos, "reloaded")
    require(s.call("state")["player"]["xp"]["total"] == after, "XP changed on reload")
    for key in (gold, crafting):
        require(s.command("recipe take @s " + key)["chat"] == absent,
                ("Mixed bank repeated a recipe award on reload", key))
    return dict(real_recipe=gold, stale_crafting=crafting, missing_id=missing,
                closed=closed, settled_40_ticks=settled, reloaded=reloaded,
                loaded_width=loaded_width, opened_width=opened_width,
                output=1, inventory_before=gold_before, inventory_after=gold_after_click,
                inventory_final=final_gold, collected_xp=after - before, duplicate_xp=0,
                stale_crafting_awarded=False, subsequent_ticks=320)


def factory_menu_snapshot(s):
    """Observe the actual rendered slot IDs, not just the backing inventory."""
    ui = s.call("ui")
    menu = s.call("menu")
    return dict(
        screen=ui.get("screen"),
        visible_machine_slots=sorted(
            int(w["id"][5:]) for w in ui["widgets"]
            if w.get("id", "").startswith("slot-")
            and w["id"][5:].isdigit() and 300 <= int(w["id"][5:]) <= 318
        ),
        gold_output_visible=any(
            entry.get("slot") == 315 for entry in menu["slots"]
        ),
    )


def factory_awards(s):
    pos = (4, 200, 2)
    result = {}
    for mode, ingredient, output, recipe, expected_xp in (
        ("blasting", "raw_iron", "iron_ingot", "iron_ingot_from_blasting_raw_iron", (0, 1)),
        ("smoking", "beef", "cooked_beef", "cooked_beef_from_smoking", (0, 1)),
        # Gold is integral: unlike one iron or beef recipe, zero is never valid.
        ("blasting", "raw_gold", "gold_ingot", "gold_ingot_from_blasting_raw_gold", (1,)),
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
        xp_per_recipe = data["experience"]
        require(xp_per_recipe == {"raw_iron": 0.7, "beef": 0.35, "raw_gold": 1.0}[ingredient],
                ("Unexpected pinned factory recipe XP", recipe, xp_per_recipe))
        # Gold is the integral XP oracle. Save the completed factory lane
        # before any player takes it, then reload the same disposable world.
        bank = 'RecipesUsed."' + key + '"'
        require(s.integer(pos, bank) == 1, "Factory recipe was not banked")
        restarts = 0
        if ingredient == "raw_gold":
            saved_xp = s.call("state")["player"]["xp"]["total"]
            s.call("save")
            s.stop()
            s.start()
            restarts += 1
            # The previous run reported screen=playing on the first click,
            # not a container with a missing factory slot. As in the power
            # suite's wait_loaded helper, advance the frozen freshly loaded
            # world and verify chunk readiness before the first interaction.
            # No output clicks or menu reopens are used to establish readiness.
            for _ in range(20):
                s.call("wait", 10)
                s.sprint(1)
                block = s.call("block", *pos)
                if block.get("loaded") and block.get("block") == "ironfurnaces:iron_furnace":
                    break
            else:
                raise AssertionError("Restart factory chunk did not become ready")
            s.command("gamemode survival")
            s.expect_slot(pos, 15, "minecraft:" + output, 1)
            require(s.integer(pos, "energy") == 0, "Reload changed paid factory energy")
            require(s.integer(pos, bank) == 1, "Reload lost or duplicated factory recipe bank")
            s.expect_slot(pos, 5, "ironfurnaces:augment_factory", 1)
            s.expect_slot(pos, 3, "ironfurnaces:augment_blasting", 1)
            require(s.call("state")["player"]["xp"]["total"] == saved_xp,
                    "Reload changed XP before extraction")
        s.command("recipe give @s " + key)
        learned = ["Took 1 recipe(s) from FurnaceTest"]
        absent = ["No recipes could be forgotten"]
        require(s.command("recipe take @s " + key)["chat"] == learned, "Control failed")
        s.interact(pos, close=False)
        xp_before = s.call("state")["player"]["xp"]["total"]
        # Coordinate-click acknowledgement is not evidence that the
        # container is open. Wait for the original interaction's rendered
        # menu, without sending another interaction or advancing game ticks.
        for _ in range(20):
            first_menu = factory_menu_snapshot(s)
            if (first_menu["screen"] == "container"
                    and {315, 316}.issubset(first_menu["visible_machine_slots"])
                    and first_menu["gold_output_visible"]):
                break
            s.call("wait", 5)
        else:
            raise AssertionError(("First factory interaction did not open expected menu",
                                  restarts, first_menu))
        # The other active lane is empty. Clicking it must leave the
        # occupied lane and the player's recipe book unchanged.
        s.call("click-slot", 316, "shift")
        s.call("wait", 4)
        s.sprint(2)
        s.expect_slot(pos, 15, "minecraft:" + output, 1)
        require(s.command("recipe take @s " + key)["chat"] == absent, "Empty lane awarded a recipe")
        # Allow any wrongly spawned XP to be collected before the real take.
        s.sprint(200)
        s.call("wait", 4)
        require(s.call("state")["player"]["xp"]["total"] == xp_before, "Empty lane awarded XP")
        s.expect_slot(pos, 15, "minecraft:" + output, 1)
        s.call("click-slot", 315, "shift")
        s.call("wait", 4)
        # Distinguish an unsuccessful click from settlement or orb pickup.
        # A click-slot reply only acknowledges a coordinate click on this SDK.
        # On a failed post-restart click, compare the open screen against a
        # fresh open after the existing 202-tick advance. Do not retry the
        # extraction or accept a reopened menu as a pass for the original.
        if restarts and s.slot(pos, 15) is not None:
            failed_menu = factory_menu_snapshot(s)
            s.interact(pos, close=False)
            reopened_menu = factory_menu_snapshot(s)
            print("Factory restart menu diagnostic:", json.dumps(dict(
                initial=first_menu, failed=failed_menu, reopened=reopened_menu,
                factory_augment_retained=s.slot(pos, 5) ==
                    {"item": "ironfurnaces:augment_factory", "count": 1},
                blasting_augment_retained=s.slot(pos, 3) ==
                    {"item": "ironfurnaces:augment_blasting", "count": 1},
            )), flush=True)
        # Query only the fixture's public recipe count and pending count; never
        # print whole block/player data or UUIDs from the personal runner.
        s.expect_slot(pos, 15, "minecraft:" + output, 0)
        require(s.call("inventory")["counts"].get("minecraft:" + output) == 1,
                "Factory result not transferred by click")
        bank_after_click = s.command("data get block 4 200 2 " + bank)["chat"]
        pending_after_click = s.command("data get block 4 200 2 PendingExtraction")["chat"]
        s.call("close")
        s.sprint(200)
        s.call("wait", 4)
        xp_after = s.call("state")["player"]["xp"]["total"]
        bank_after_ticks = s.command("data get block 4 200 2 " + bank)["chat"]
        pending_after_ticks = s.command("data get block 4 200 2 PendingExtraction")["chat"]
        recipe_awarded = s.command("recipe take @s " + key)["chat"] == learned
        if xp_after - xp_before not in expected_xp:
            # Non-mutating probe: report only whether an orb query found a
            # nearby entity, not raw entity data. The strict 200-tick XP
            # assertion remains unchanged, even if an orb is still present.
            orb_reply = s.command("execute if entity @e[type=minecraft:experience_orb,distance=..8]")
            orb_chat = orb_reply.get("chat", [])
            print("Factory XP diagnostic:", json.dumps(dict(
                recipe=recipe, restarts=restarts, bank_after_click=bank_after_click,
                pending_after_click=pending_after_click, bank_after_ticks=bank_after_ticks,
                pending_after_ticks=pending_after_ticks, recipe_awarded=recipe_awarded,
                nearby_orb_query=orb_chat)), flush=True)
        require(xp_after - xp_before in expected_xp,
                ("Wrong factory XP payout", recipe, xp_before, xp_after))
        s.expect_slot(pos, 15, "minecraft:" + output, 0)
        require(s.call("inventory")["counts"].get("minecraft:" + output) == 1, "Missing result")
        require(recipe_awarded, key)
        s.sprint(320)
        s.call("wait", 4)
        require(s.command("recipe take @s " + key)["chat"] == absent, "Repeated award")
        require(s.call("state")["player"]["xp"]["total"] == xp_after, "Repeated factory XP")
        s.expect_slot(pos, 15, "minecraft:" + output, 0)
        case_key = mode if ingredient != "raw_gold" else "blasting_gold"
        result[case_key] = dict(recipe=key, energy=cost, ticks=ticks, awards=1,
                                empty_lane_awards=0, empty_lane_xp=0,
                                collected_xp=xp_after - xp_before, duplicate_xp=0,
                                bank_before_extraction=1, restarts_before_extraction=restarts)
    result["shared_bank"] = factory_shared_bank(s)
    return result



def factory_shared_bank(s):
    """Two naturally completed factory lanes share one XP/recipe bank."""
    pos = (4, 200, 2)
    recipe = "gold_ingot_from_blasting_raw_gold"
    key = "minecraft:" + recipe
    output = "minecraft:gold_ingot"
    bank = 'RecipesUsed."' + key + '"'
    data = json.loads((s.args.resources / "data/minecraft/recipe" / (recipe + ".json")).read_text())
    require(data["experience"] == 1.0, "Expected integral gold XP")
    ticks = max(1, 160 * data["cookingtime"] // 200)
    cost = 20 * data["cookingtime"]
    learned = ["Took 1 recipe(s) from FurnaceTest"]
    absent = ["No recipes could be forgotten"]
    s.command("gamemode survival")
    s.setblock(pos, "minecraft:air")
    s.setblock(pos, "ironfurnaces:iron_furnace")
    for slot, augment in ((5, "factory"), (3, "blasting")):
        s.interact(pos, "ironfurnaces:augment_" + augment)
        s.expect_slot(pos, slot, "ironfurnaces:augment_" + augment, 1)
    s.sprint(1)
    s.command("data merge block 4 200 2 " + json.dumps(dict(energy=2 * cost, AutoSplit=0)))
    for slot in (9, 10):
        s.command(f"item replace block 4 200 2 container.{slot} with minecraft:raw_gold 1")
    s.sprint(ticks)
    for slot in (15, 16):
        s.expect_slot(pos, slot, output, 1)
    require(s.integer(pos, "energy") == 0, "Wrong two-lane energy cost")
    require(s.integer(pos, bank) == 2, "Both lane recipes must enter the shared bank")
    s.command("recipe give @s " + key)
    require(s.command("recipe take @s " + key)["chat"] == learned, "Recipe control failed")
    require(s.command("recipe take @s " + key)["chat"] == absent, "Recipe already known")
    s.interact(pos, close=False)
    for _ in range(20):
        menu = factory_menu_snapshot(s)
        if menu["screen"] == "container" and {315, 316}.issubset(menu["visible_machine_slots"]):
            break
        s.call("wait", 5)
    else:
        raise AssertionError(("Shared-bank menu not ready", menu))
    before = s.call("state")["player"]["xp"]["total"]
    s.call("click-slot", 315, "shift")
    s.call("wait", 4)
    s.expect_slot(pos, 15, output, 0)
    s.expect_slot(pos, 16, output, 1)
    require(s.call("inventory")["counts"].get(output) == 1, "First lane did not transfer one ingot")
    s.call("close")
    s.sprint(200)
    s.call("wait", 4)
    first_xp = s.call("state")["player"]["xp"]["total"]
    require(first_xp - before == 2, ("First lane must pay the whole bank", before, first_xp))
    require(s.command("recipe take @s " + key)["chat"] == learned, "Missing first recipe award")
    s.interact(pos, close=False)
    for _ in range(20):
        menu = factory_menu_snapshot(s)
        if menu["screen"] == "container" and {315, 316}.issubset(menu["visible_machine_slots"]):
            break
        s.call("wait", 5)
    else:
        raise AssertionError(("Second lane menu not ready", menu))
    second_before = s.call("state")["player"]["xp"]["total"]
    require(second_before == first_xp, "Unexpected XP before second extraction")
    s.call("click-slot", 316, "shift")
    s.call("wait", 4)
    for slot in (15, 16):
        s.expect_slot(pos, slot, output, 0)
    require(s.call("inventory")["counts"].get(output) == 1, "Second lane did not transfer one ingot")
    s.call("close")
    s.sprint(320)
    s.call("wait", 4)
    require(s.call("state")["player"]["xp"]["total"] == first_xp, "Second lane repaid shared bank")
    require(s.command("recipe take @s " + key)["chat"] == absent, "Second lane repeated recipe award")
    return dict(recipe=key, lanes=2, total_energy=2 * cost, first_output=1,
                second_output=1, first_xp=2, second_xp=0, duplicate_awards=0,
                subsequent_ticks=320)



def _automation_awards(s, x, *, first_tick):
    """Keep the failed player click distinct from a hopper extraction."""
    pos = (x, 200, 2)
    hopper = (x, 199, 2)
    chest = (x, 198, 2)
    coordinates = " ".join(map(str, pos))
    # The sequential control retains iron. Gold makes the same-tick
    # race's accumulated two-recipe payout exact.
    material = "gold" if first_tick else "iron"
    ingredient = "minecraft:raw_" + material
    output = "minecraft:" + material + "_ingot"
    recipe = "minecraft:" + material + "_ingot_from_smelting_raw_" + material
    data = json.loads((s.args.resources / "data/minecraft/recipe" /
                       (recipe.split(":", 1)[1] + ".json")).read_text())
    require(data["experience"] == (1.0 if first_tick else 0.7),
            "Unexpected pinned recipe XP")
    bank = 'RecipesUsed."' + recipe + '"'
    learned = ["Took 1 recipe(s) from FurnaceTest"]
    absent = ["No recipes could be forgotten"]
    s.setblock(hopper, "minecraft:bedrock")
    s.setblock(chest, "minecraft:chest")
    s.seed(pos, "iron", 1)
    s.command("item replace block " + coordinates + " container.0 with " + ingredient + " 1")
    s.command("data merge block " + coordinates + " {Side0:2,AutoOutput:0}")
    s.sprint(160)
    s.expect_slot(pos, 2, output, 1)
    require(s.integer(pos, bank) == 1, "First recipe was not banked")
    s.command("gamemode survival")
    s.command("recipe give @s " + recipe)
    require(s.command("recipe take @s " + recipe)["chat"] == learned, "Control failed")
    require(s.command("recipe take @s " + recipe)["chat"] == absent, "Recipe already known")
    s.interact(pos, close=False)
    # Fill every destination with an incompatible full stack after opening
    # the menu (interact clears the player's inventory).
    for group, size in (("hotbar", 9), ("inventory", 27)):
        for index in range(size):
            s.command(f"item replace entity @s {group}.{index} with minecraft:cobblestone 64")
    s.call("wait", 4)
    counts = s.call("inventory")["counts"]
    require(counts.get("minecraft:cobblestone") == 2304, "Player inventory is not full")
    xp_before = s.call("state")["player"]["xp"]["total"]
    frozen_tick = s.numeric("time query gametime")
    s.call("click-slot", 302, "shift")
    s.call("wait", 4)
    s.expect_slot(pos, 2, output, 1)
    require(s.call("inventory")["counts"] == counts, "Rejected click changed inventory")
    s.call("close")
    if not first_tick:
        # Sequential control: settle the rejected click before adding a hopper.
        s.sprint(2)
    require(s.command("recipe take @s " + recipe)["chat"] == absent, "Failed click taught recipe")
    require(s.integer(pos, bank) == 1, "Failed click spent the recipe bank")

    s.setblock(hopper, "minecraft:hopper[facing=down]")
    if first_tick:
        # Prove there was no intervening game tick between the failed click
        # and the hopper becoming available. Frame waits are not game ticks.
        require(s.numeric("time query gametime") == frozen_tick,
                "World advanced before first-tick hopper test")
        s.sprint(1)
        s.expect_slot(pos, 2, output, 0)
        first_slots = s.slots(chest) + s.slots(hopper)
        require(sum(slot["count"] for slot in first_slots if slot and
                    slot["item"] == output) == 1, first_slots)
        require(s.integer(pos, bank) == 1, "First-tick hopper spent recipe bank")
        require(s.command("recipe take @s " + recipe)["chat"] == absent,
                "First-tick hopper taught recipe")
        s.sprint(39)
    else:
        s.sprint(40)
    s.expect_slot(pos, 2, output, 0)
    stored = s.slots(chest) + s.slots(hopper)
    require(sum(slot["count"] for slot in stored if slot and
                slot["item"] == output) == 1, stored)
    require(s.command("recipe take @s " + recipe)["chat"] == absent, "Hopper taught recipe")
    require(s.integer(pos, bank) == 1, "Hopper spent the recipe bank")
    require(s.call("state")["player"]["xp"]["total"] == xp_before,
            "Failed click or hopper granted player XP")
    require(s.call("inventory")["counts"] == counts, "Automation changed player inventory")

    # Cook one more item in the same furnace, then verify a successful
    # player extraction unlocks the banked recipe exactly once.
    s.setblock(hopper, "minecraft:bedrock")
    s.command("item replace block " + coordinates + " container.0 with " + ingredient + " 1")
    s.sprint(160)
    s.expect_slot(pos, 2, output, 1)
    require(s.integer(pos, bank) == 2, "Second recipe did not accumulate")
    s.interact(pos, close=False)
    manual_before = s.call("state")["player"]["xp"]["total"]
    require(manual_before == xp_before, "Automation leaked XP before manual extraction")
    s.call("click-slot", 302, "shift")
    s.call("wait", 4)
    s.call("close")
    s.sprint(200)
    s.call("wait", 4)
    manual_after = s.call("state")["player"]["xp"]["total"]
    expected_xp = (2,) if first_tick else (1, 2)
    require(manual_after - manual_before in expected_xp,
            ("Wrong accumulated automation XP payout", material, manual_before, manual_after))
    s.expect_slot(pos, 2, output, 0)
    require(s.call("inventory")["counts"].get(output) == 1, "Missing manual output")
    require(s.command("recipe take @s " + recipe)["chat"] == learned, "Manual award missing")
    s.sprint(320)
    s.call("wait", 4)
    require(s.call("state")["player"]["xp"]["total"] == manual_after, "Repeated automation XP payout")
    require(s.command("recipe take @s " + recipe)["chat"] == absent, "Repeated award")
    s.expect_slot(pos, 2, output, 0)
    return dict(recipe=recipe, rejected_click=True, hopper_output=1,
                bank_after_hopper=1, bank_before_manual=2, manual_output=1,
                repeated_awards=0, hopper_on_first_tick=first_tick,
                xp_before_automation=xp_before, xp_after_automation=xp_before,
                manual_xp=manual_after - manual_before, duplicate_xp=0,
                same_tick_race=False)


def automation_awards(s):
    # Independent machines in the disposable world. The first case also
    # controls for the original, deliberately separated extraction order.
    sequential = _automation_awards(s, 4, first_tick=False)
    first_tick = _automation_awards(s, 12, first_tick=True)
    return dict(sequential=sequential, first_tick=first_tick)


if __name__ == "__main__":
    CASES.clear()
    CASES["recipe_award"] = award
    CASES["factory_awards"] = factory_awards
    CASES["automation_awards"] = automation_awards
    main()
