"""Actual integrated-client quick-move control, with no stale recipe-bank injection.

Compare a stock furnace with the Foundry iron furnace in separate fresh
worlds. The mixed-bank regression remains independently mandatory.
"""
import re

from smoke import CASES, main, require


def authoritative_count(s, item):
    for line in s.command("clear @s " + item + " 0")["chat"]:
        match = re.fullmatch(
            r"Found ([0-9]+) matching item(?:s|\(s\))? on player FurnaceTest\.?", line
        )
        if match:
            return int(match.group(1))
    raise AssertionError("Read-only authoritative count unavailable")


def repeated_extraction(s, stock):
    pos = (4, 200, 2)
    outcomes = []
    for material, count in (("iron", 8), ("gold", 8), ("gold", 1)):
        ingredient = "minecraft:raw_" + material
        output = "minecraft:" + material + "_ingot"
        recipe = output + "_from_smelting_raw_" + material
        s.setblock(pos, "minecraft:air")
        s.setblock(pos, "minecraft:furnace" if stock else "ironfurnaces:iron_furnace")
        s.command(f"item replace block 4 200 2 container.0 with {ingredient} {count}")
        s.command("item replace block 4 200 2 container.1 with minecraft:coal 1")
        s.sprint((200 if stock else 160) * count)
        s.expect_slot(pos, 2, output, count)
        s.command("gamemode survival")
        s.command("recipe give @s " + recipe)
        require(s.command("recipe take @s " + recipe)["chat"] ==
                ["Took 1 recipe(s) from FurnaceTest"], "Recipe positive control failed")
        require(s.command("recipe take @s " + recipe)["chat"] ==
                ["No recipes could be forgotten"], "Recipe already known")
        # Match the existing mixed-bank test's clear and reopen sequence.
        s.interact(pos, close=False)
        for _ in range(20):
            before = s.call("inventory")["counts"].get(output, 0)
            ui = s.call("ui")
            if before == 0 and any(w.get("id") == "slot-302"
                                   for w in ui.get("widgets", [])):
                break
            s.call("wait", 4)
        else:
            raise AssertionError("Clean client baseline or result widget not observed")
        s.expect_slot(pos, 2, output, count)
        s.call("click-slot", 302, "shift")
        observed = []
        for _ in range(10):
            s.call("wait", 4)
            client_count = s.call("inventory")["counts"].get(output, 0)
            observed.append(client_count)
            if client_count > count or (client_count == count and s.slot(pos, 2) is None):
                break
        s.expect_slot(pos, 2, output, 0)
        s.call("close")
        s.call("wait", 4)
        server_count = authoritative_count(s, output)
        closed_count = s.call("inventory")["counts"].get(output, 0)
        receipt = dict(material=material, expected=count, click_counts=observed,
                       authoritative=server_count, closed_client=closed_count)
        print("Integrated quick-move control:", receipt, flush=True)
        require(server_count == count, ("Authoritative output mismatch", receipt))
        require(max(observed) <= count and observed[-1] == count and closed_count == count,
                ("Client inventory synchronization mismatch", receipt))
        s.sprint(200)
        s.call("wait", 4)
        require(authoritative_count(s, output) == count, "Output changed after settlement")
        require(s.command("recipe take @s " + recipe)["chat"] ==
                ["Took 1 recipe(s) from FurnaceTest"], "Recipe not awarded")
        s.sprint(320)
        s.call("wait", 4)
        require(s.command("recipe take @s " + recipe)["chat"] ==
                ["No recipes could be forgotten"], "Repeated recipe award")
        outcomes.append(receipt)
    return {"classification": "actual rendered integrated gameplay",
            "stock_furnace": stock, "extractions": outcomes}


if __name__ == "__main__":
    CASES.clear()
    CASES.update(stock=lambda s: repeated_extraction(s, True),
                 foundry=lambda s: repeated_extraction(s, False))
    main()
