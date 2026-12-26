"""Rendered AE2 preview.8 terminal to Foundry, with a real crafting CPU."""
import time

from test_ae2_processing_return import CPU, DRIVE, PROVIDER, KEY
from test_dedicated import POS


def encode_and_process(s, c, connect, open_at, mark, capture=None):
    terminal = "6 200 1"

    def expect(condition):
        for _ in range(25):
            if s.probe_condition(condition)[0]:
                return
            time.sleep(.2)
        print(s.command(f"data get block {terminal}"))
        s.condition(condition)

    def find(item, player=True):
        for _ in range(25):
            slots = c.ctl("menu")["slots"]
            matching = [x["slot"] for x in slots if (x["slot"] < 36) == player
                        and (x.get("stack") or {}).get("item") == item]
            if len(matching) == 1:
                return str(matching[0])
            time.sleep(.2)
        raise AssertionError((item, [x for x in slots if x.get("stack")]))

    s.command("fill 1 199 -3 10 199 5 minecraft:stone")
    s.command(f"setblock {POS} ironfurnaces:iron_furnace")
    for pos, block in ((PROVIDER, "pattern_provider"), (DRIVE, "drive"),
                       (CPU, "1k_crafting_storage"), ("6 201 2", "creative_energy_cell"),
                       (terminal, "pattern_encoding_terminal")):
        s.command(f"setblock {pos} ae2:{block}")
        s.condition(f"if block {pos} ae2:{block}")
    s.sprint(20)
    s.command(f"data merge block {POS} {{Side0:0,Side1:0,Side2:0,Side3:0,Side4:0,Side5:1,AutoInput:0,AutoOutput:1}}")
    connect(c)
    for slot, item in enumerate(("ae2:blank_pattern", "minecraft:raw_iron", "minecraft:iron_ingot")):
        s.command(f"item replace entity {c.name} hotbar.{slot} with {item} 1")
    s.command(f"tp {c.name} 6.5 200 -1.5")
    time.sleep(1)
    c.ctl("interact", "6", "200", "1", "north")
    c.until(lambda state: state.get("screen") not in (None, "", "playing"))
    time.sleep(1)
    c.ctl("click-slot", find("ae2:blank_pattern"), "shift")
    expect(f'if data block {terminal} Items[{{Slot:0b,id:"ae2:blank_pattern",count:1}}]')
    mark("player_loaded_blank_pattern")
    nodes = {w["id"]: w for w in c.ctl("ui")["widgets"]}
    x, y = nodes["slot-346"]["bounds"][:2]

    def click(dx, dy):
        c.ctl("click-at", str(round(x + dx)), str(round(y + dy)))
        time.sleep(.4)

    # Coordinates relative to preview.8's physical blank slot.
    click(37, 23)
    for item, dx in (("minecraft:raw_iron", -115), ("minecraft:iron_ingot", -30)):
        slot = find(item)
        c.ctl("click-slot", slot)
        time.sleep(.3)
        click(dx, 15)
        c.ctl("click-slot", slot)
        time.sleep(.3)
    click(9, 29)
    expect(f'if data block {terminal} Items[{{Slot:1b,id:"ae2:processing_pattern",count:1}}]')
    expect(f"unless data block {terminal} Items[{{Slot:0b}}]")
    mark("processing_ghost_inputs_and_output_encoded")
    if capture:
        capture(c, "encoded-pattern")
    c.ctl("click-slot", find("ae2:processing_pattern", False), "shift")
    find("ae2:processing_pattern")
    expect(f'if data entity {c.name} Inventory[{{id:"ae2:processing_pattern",count:1}}]')
    # Wait for the server inventory update to reach the client before closing.
    expect(f"unless data block {terminal} Items[{{Slot:1b}}]")
    time.sleep(1)
    c.ctl("close")
    time.sleep(1)
    open_at(c, 5)
    c.ctl("click-slot", find("ae2:processing_pattern"))
    time.sleep(.3)
    c.ctl("click-slot", "300")
    expect(f'if data block {PROVIDER} Items[{{Slot:0b,id:"ae2:processing_pattern",count:1}}]')
    c.ctl("close")
    path = f'Items[{{Slot:0b}}].components."minecraft:custom_data".ae2_pattern'
    for field, item in (("grid", "raw_iron"), ("outputs", "iron_ingot")):
        expect(f'if data block {PROVIDER} {path}.{field}[{{id:"minecraft:{item}",count:1}}]')
    for item in ("minecraft:raw_iron", "minecraft:iron_ingot"):
        expect(f'if data entity {c.name} Inventory[{{id:"{item}",count:1}}]')
    for item in ("ae2:processing_pattern", "ae2:blank_pattern"):
        expect(f'unless data entity {c.name} Inventory[{{id:"{item}"}}]')
    expect(f"unless data block {terminal} Items[{{Slot:1b}}]")
    mark("player_installed_pattern_once_and_retained_both_samples")
    c.stop()
    s.command("tick freeze")
    s.command(f"item replace block {POS} container.1 with minecraft:coal 1")
    cell = 'ae2:item_storage_cell_1k[minecraft:custom_data={"ae2:cell":{k:["minecraft:raw_iron|0|0|"],a:[L;1L]}}]'
    s.command(f"item replace block {DRIVE} container.0 with {cell} 1")
    s.command("setblock 6 200 4 minecraft:chest")
    s.command("setblock 6 200 3 ae2:export_bus[facing=south]")
    s.command('data merge block 6 200 3 {ae2_filter:{id:"minecraft:iron_ingot",count:1},ae2_bus_settings:{cards:["ae2:crafting_card"],craft_only:1b}}')
    s.sprint(320)

    def pending():
        s.slot(0, "raw_iron", 0)
        s.slot(2, "iron_ingot", 1)
        s.condition(f'if data block {CPU} ae2_crafting_job.pending[{{key:"{KEY}",count:1L}}]')
        s.condition("unless data block 6 200 4 Items[0]")

    pending()
    mark("export_requested_player_pattern_and_cooked_one_item")
    s.stop()
    s.start()
    pending()
    mark("pending_job_and_product_survived_restart")
    s.command(f"data merge block {POS} {{Side5:2}}")

    def delivered():
        s.sprint(320)
        s.slot(0, "raw_iron", 0)
        s.slot(2, "iron_ingot", 0)
        s.condition(f"unless data block {CPU} ae2_crafting_job")
        s.condition(f'unless data block {DRIVE} Items[{{Slot:0b}}].components."minecraft:custom_data"."ae2:cell"')
        s.slot(0, "iron_ingot", 1, "6 200 4")
        s.condition("unless data block 6 200 4 Items[1]")
        s.condition(f'unless data block {PROVIDER} Items[{{id:"minecraft:iron_ingot"}}]')

    delivered()
    mark("delivered_one_ingot")
    s.stop()
    s.start()
    delivered()
    mark("second_restart_no_duplicate")
