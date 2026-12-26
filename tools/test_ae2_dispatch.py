"""Differential dispatch check for the optional AE2 preview.8 timing consumer."""

from test_ae2_processing_return import CPU, DRIVE, KEY, POWER, PROVIDER
from test_dedicated import POS


def compare_machines(s, mark, timing):
    # Direction::ALL visits Up before West in c666da0. Leave the machines
    # unfuelled until we have proved exactly which one accepted the item.
    up = "5 201 2"
    s.command("fill 3 199 0 8 199 4 minecraft:stone")
    for pos, block in ((PROVIDER, "pattern_provider"), (DRIVE, "drive"),
                       (CPU, "1k_crafting_storage"), (POWER, "creative_energy_cell")):
        s.command(f"setblock {pos} ae2:{block}")
        s.condition(f"if block {pos} ae2:{block}")
    s.sprint(20)
    grid = ",".join(['{id:"minecraft:raw_iron",count:1}'] + ["{}"] * 8)
    outputs = ",".join(['{id:"minecraft:iron_ingot",count:1}'] + ["{}"] * 2)
    pattern = f"ae2:processing_pattern[minecraft:custom_data={{ae2_pattern:{{grid:[{grid}],outputs:[{outputs}]}}}}]"
    s.command(f"item replace block {PROVIDER} container.0 with {pattern} 1")
    s.command("setblock 6 200 4 minecraft:chest")
    s.command("setblock 6 200 3 ae2:export_bus[facing=south]")
    s.command('data merge block 6 200 3 {ae2_filter:{id:"minecraft:iron_ingot",count:1},ae2_bus_settings:{cards:["ae2:crafting_card"],craft_only:1b}}')
    cell = 'ae2:item_storage_cell_1k[minecraft:custom_data={"ae2:cell":{k:["minecraft:raw_iron|0|0|"],a:[L;1L]}}]'

    cases = [
        ("gold", "diamond", False, False, "shorter_second" if timing else "first_even_when_slower"),
        ("gold", "diamond", True, False, "speed_augment_first"),
        ("iron", "diamond", True, False, "equal_ticks_first"),
        ("diamond", "iron", False, True, "closed_first_falls_back"),
    ]
    for n, (first, second, speed, closed, name) in enumerate(cases, 1):
        expected = POS if closed or (timing and n == 1) else up
        for pos, tier in ((up, first), (POS, second)):
            s.command(f"setblock {pos} minecraft:air")
            s.command(f"setblock {pos} ironfurnaces:{tier}_furnace")
            s.condition(f"if block {pos} ironfurnaces:{tier}_furnace")
        s.sprint(8)
        for pos in (up, POS):
            s.command(f"data merge block {pos} {{Side0:0,Side1:0,Side2:0,Side3:0,Side4:0,Side5:0,AutoInput:0,AutoOutput:1}}")
        if speed:
            s.command(f"item replace block {up} container.4 with ironfurnaces:augment_speed 1")
            s.condition(f'if data block {up} Items[{{Slot:4b,id:"ironfurnaces:augment_speed"}}]')
        if not closed:
            s.command(f"data merge block {up} {{Side0:1}}")
        s.command(f"data merge block {POS} {{Side5:1}}")
        s.command(f"item replace block {DRIVE} container.0 with {cell} 1")
        s.sprint(160)
        s.condition(f'if data block {CPU} ae2_crafting_job.pending[{{key:"{KEY}",count:1L}}]')
        for pos in (up, POS):
            s.slot(0, "raw_iron", int(pos == expected), pos)
            s.slot(2, "iron_ingot", 0, pos)
        mark(name)
        s.command(f"item replace block {expected} container.1 with minecraft:coal 1")
        s.sprint(240)
        s.slot(2, "iron_ingot", 1, expected)
        face = 0 if expected == up else 5
        s.command(f"data merge block {expected} {{Side{face}:2}}")
        s.sprint(160)
        s.condition(f"unless data block {CPU} ae2_crafting_job")
        s.condition(f'unless data block {DRIVE} Items[{{Slot:0b}}].components."minecraft:custom_data"."ae2:cell"')
        s.slot(0, "iron_ingot", n, "6 200 4")
        s.condition("unless data block 6 200 4 Items[1]")
        for pos in (up, POS):
            s.slot(0, "raw_iron", 0, pos)
            s.slot(2, "iron_ingot", 0, pos)
        mark(name + "_returned_once")
    s.stop()
    s.start()
    s.sprint(320)
    s.condition(f"unless data block {CPU} ae2_crafting_job")
    s.slot(0, "iron_ingot", len(cases), "6 200 4")
    s.condition("unless data block 6 200 4 Items[1]")
    mark("all_four_outputs_survive_restart_without_replay")
