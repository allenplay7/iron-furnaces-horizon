"""Test a gamemode change while two players have the same result open."""
import time

from test_dedicated import POS


def exercise(s, actor, peer, mark, recipe, take_recipe, eventually, inventory_count):
    s.command("tick freeze")
    s.command(f"item replace block {POS} container.0 with minecraft:raw_gold")
    s.command(f"item replace block {POS} container.1 with minecraft:coal")
    s.sprint(160)
    bank = f'{{RecipesUsed:{{"minecraft:{recipe}":1}}}}'
    s.slot(2, "gold_ingot", 1)
    s.condition(f"if data block {POS} {bank}")
    s.command("tick unfreeze")
    for client, z, face in ((actor, "0.5", "north"), (peer, "4.5", "south")):
        s.command(f"tp {client.name} 4.5 200 {z}")
        s.condition(f"if entity @a[name={client.name},gamemode=survival]")
        client.ctl("interact", "4", "200", "2", face)
        client.until(lambda state: state.get("screen") not in (None, "", "playing"))
        take_recipe(client, recipe, False)
    mark("two_survival_players_open_one_cooked_gold_result")
    s.command(f"gamemode spectator {actor.name}")
    s.condition(f"if entity @a[name={actor.name},gamemode=spectator]")
    time.sleep(1)
    screen = actor.ctl("status").get("screen")
    if screen not in (None, "", "playing"):
        actor.ctl("click-slot", "302", "shift")
        mark("spectator_attempted_shift_click_in_open_menu")
    else:
        mark("switching_to_spectator_closed_the_menu")
    time.sleep(1)
    s.command("tick freeze")
    s.sprint(40)
    s.slot(2, "gold_ingot", 1)
    s.condition(f"if data block {POS} {bank}")
    s.condition(f"unless data block {POS} PendingExtraction")
    s.condition(f"unless data block {POS} FoundryRecipePlayer")
    for client in (actor, peer):
        s.condition(f'unless data entity {client.name} Inventory[{{id:"minecraft:gold_ingot"}}]')
        take_recipe(client, recipe, False)
    mark("spectator_preserves_output_bank_and_both_player_inventories")
    s.command("tick unfreeze")
    peer.ctl("click-slot", "302", "shift")
    eventually(f"unless data block {POS} Items[{{Slot:2b}}]")
    inventory_count(peer, "gold_ingot", 1)
    s.command("tick freeze")
    s.sprint(40)
    take_recipe(peer, recipe, True)
    take_recipe(actor, recipe, False)
    mark("only_survival_recipient_learns_gold_smelting")
    s.sprint(320)
    s.slot(2, "gold_ingot", 0)
    s.condition(f'unless data block {POS} RecipesUsed."minecraft:{recipe}"')
    s.condition(f'if data entity {peer.name} Inventory[{{id:"minecraft:gold_ingot",count:1}}]')
    s.condition(f'unless data entity {actor.name} Inventory[{{id:"minecraft:gold_ingot"}}]')
    for client in (actor, peer):
        take_recipe(client, recipe, False)
    s.command("tick unfreeze")
    for client in (actor, peer):
        if client.ctl("status").get("screen") not in (None, "", "playing"):
            client.ctl("close")
        inventory_count(client, "gold_ingot", int(client is peer))
    mark("no_duplicate_after_320_ticks_and_close")
    return dict(screen_after_switch=screen, spectator_ingots=0, survival_ingots=1, recipe_awards=1)
