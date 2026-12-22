"""Follow two custom-data stacks and one unmarked control through a real ME network."""
import json
import re

from smoke import require
from test_ae2_processing_return import DRIVE, KEY, POWER, PROVIDER
from test_dedicated import POS


def raw_key(lot=None):
    # AE2 appends the hex network NBT of the component patch to its storage key.
    raw = "minecraft:raw_iron|0|0|"
    if lot is None:
        return raw
    patch = (b"\x0a\x0a\x00\x15minecraft:custom_data\x03\x00\x03lot" +
             lot.to_bytes(4, "big") + b"\x00\x00")
    return raw + patch.hex()


def lots(s, mark):
    chest = "7 200 4"
    s.factory_fixture()
    s.command(f"data merge block {POS} {{Side5:1,AutoSplit:1,energy:0}}")
    s.command("fill 5 199 1 7 199 4 minecraft:stone")
    for pos, block in ((DRIVE, "ae2:drive"), (POWER, "ae2:creative_energy_cell"),
                       ("7 200 2", "ae2:drive"), (chest, "minecraft:chest"),
                       ("7 200 3", "ae2:import_bus[facing=south]"),
                       (PROVIDER, "ae2:export_bus[facing=west]")):
        s.command(f"setblock {pos} {block}")
        s.condition(f"if block {pos} {block}")
    s.sprint(20)
    s.command(f"item replace block {DRIVE} container.0 with ae2:item_storage_cell_1k 1")
    for i, (lot, count) in enumerate([(11, 3), (22, 2), (None, 1)]):
        tag = f"[minecraft:custom_data={{lot:{lot}}}]" if lot else ""
        s.command(f"item replace block {chest} container.{i} with minecraft:raw_iron{tag} {count}")
        s.slot(i, "raw_iron", count, chest)

    def storage(expected):
        s.condition(f"unless data block {chest} Items[0]")
        s.condition(f'if data block {DRIVE} Items[{{Slot:0b,id:"ae2:item_storage_cell_1k",count:1}}]')
        s.condition(f"unless data block {DRIVE} Items[1]")
        line = next(line for line in s.command(f"data get block {DRIVE} Items")
                    if "has the following block data:" in line)
        amounts = re.search(r"\ba: \[L; ([\dL, ]+)\]", line)
        keys = re.search(r"\bk: (\[[^\]]*\])", line)
        require(amounts and keys, line)
        names = json.loads(keys[1])
        values = [int(v.strip().removesuffix("L")) for v in amounts[1].split(",")]
        require(len(names) == len(set(names)) == len(values) and dict(zip(names, values)) == expected,
                (names, values, expected))

    def select(lot):
        # Change only the filter. Neither input lane is ever command-filled.
        s.command('data merge block ' + PROVIDER + ' {ae2_filter:{id:"minecraft:raw_iron",count:1,'
                  'components:{"minecraft:custom_data":{lot:' + str(lot) + '}}}}')

    def machine(inputs, output, energy=0):
        for index, (lot, n) in enumerate(inputs, 9):
            s.slot(index, "raw_iron", n)
            if n:
                s.condition(f'if data block {POS} Items[{{Slot:{index}b}}].components.'
                            f'"minecraft:custom_data"{{lot:{lot}}}')
        for index, count in enumerate(output, 15):
            s.slot(index, "iron_ingot", count)
            if count:
                s.condition(f'unless data block {POS} Items[{{Slot:{index}b}}].components."minecraft:custom_data"')
        for index in (0, 1, 2, 7, 8, 11, 12, 13, 14, 17, 18):
            s.slot(index, "raw_iron", 0)
        s.condition(f"if data block {POS} {{energy:{energy},AutoSplit:1}}")

    def restart(ticks):
        s.stop()
        s.start()
        if ticks:
            s.sprint(ticks)

    empty = ((None, 0), (None, 0))
    first = ((11, 2), (11, 1))
    mixed = ((11, 1), (22, 2))
    control = {raw_key(): 1}
    retained = {**control, raw_key(22): 2}
    s.sprint(240)
    storage({**retained, raw_key(11): 3})
    machine(empty, (0, 0))
    mark("chest_import_created_three_distinct_storage_keys")
    select(11)
    s.sprint(240)
    storage(retained)
    machine(first, (0, 0))
    mark("precise_export_split_lot_11_into_two_and_one")
    select(22)
    s.sprint(240)
    storage(retained)
    machine(first, (0, 0))
    restart(120)
    storage(retained)
    machine(first, (0, 0))
    mark("lot_22_cannot_merge_into_occupied_lanes_even_across_restart")
    s.command(f"data merge block {POS} {{energy:8000}}")
    s.sprint(240)
    storage(control)
    machine(mixed, (1, 1))
    mark("new_lot_filled_only_the_vacated_lane")
    s.command(f"data merge block {POS} {{energy:12000}}")
    s.sprint(57)
    machine(mixed, (1, 1), 9150)
    restart(0)
    storage(control)
    machine(mixed, (1, 1), 9150)
    s.condition(f"if data block {POS} {{LaneProgress2:57,LaneProgress3:57,"
                "LaneReserved2:2575,LaneReserved3:2575}")
    mark("different_lots_and_both_energy_reservations_survived_restart")
    s.sprint(263)
    machine(empty, (2, 3))
    storage(control)
    mark("five_tagged_items_cooked_for_20000_fe_without_tagged_outputs")
    s.command(f"data merge block {POS} {{Side5:2}}")
    s.command(f"setblock {PROVIDER} minecraft:air")
    s.command(f"setblock {PROVIDER} ae2:import_bus[facing=west]")
    s.command(f'data merge block {PROVIDER} {{ae2_filter:{{id:"minecraft:iron_ingot",count:1}}}}')
    s.sprint(240)
    for after in (False, True):
        if after:
            restart(320)
        machine(empty, (0, 0))
        storage({**control, KEY: 5})
    mark("five_ordinary_ingots_and_one_untouched_raw_control_after_final_restart")
    return dict(lots={"11": 3, "22": 2}, unmarked_raw=1, ingots=5, spent_fe=20000, restarts=3)
