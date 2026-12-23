"""Check server-side acquisition and filtering of preview.8 machine ports."""
from smoke import require


def generator_recovery(s, mark):
    """Recheck PR #13 with the native pack 14 network. One coal supplies 32,000 FE."""
    generator = "4 200 2"
    acceptor = "5 200 2"
    drive = "6 200 2"
    terminal = "7 200 2"
    samples = {}

    def checkpoint(label, stored, remaining, accepted, consumed):
        s.condition(f"if data block {generator} {{energy:{stored},GeneratorRemaining:{remaining}}}")
        s.slot(6, "coal", 0)
        if accepted is None:
            s.condition(f"unless data block {acceptor} energy")
        else:
            s.condition(f"if data block {acceptor} {{energy:{accepted}}}")
        s.condition(f"if block {acceptor} ae2:energy_acceptor")
        s.condition(f'if data block {drive} Items[{{Slot:0b,id:"ae2:item_storage_cell_1k",count:1}}]')
        s.condition(f"if block {terminal} ae2:terminal")
        require(stored + remaining + (accepted or 0) + consumed == 32000, "Unbalanced fuel budget")
        flags = {state: s.probe_condition(f"if block {terminal} ae2:terminal[powered={state}]")[0]
                 for state in ("true", "false")}
        samples[label] = dict(generator_fe=stored, fuel_remaining_fe=remaining,
                              acceptor_fe=accepted, consumed_fe=consumed, terminal_powered_probe=flags)
        mark(label)

    for pos, block in ((generator, "ironfurnaces:iron_furnace"), (acceptor, "ae2:energy_acceptor"),
                       (drive, "ae2:drive"), (terminal, "ae2:terminal")):
        s.command(f"setblock {pos} {block}")
        s.condition(f"if block {pos} {block}")
    s.sprint(2)
    s.command(f"item replace block {generator} container.5 with ironfurnaces:augment_generator 1")
    s.command(f"item replace block {drive} container.0 with ae2:item_storage_cell_1k 1")
    s.sprint(2)
    s.command(f"data merge block {generator} {{Side0:0,Side1:0,Side2:0,Side3:0,Side4:0,Side5:0}}")
    s.command(f"item replace block {generator} container.6 with minecraft:coal 1")
    s.sprint(20)
    checkpoint("disabled", 800, 31200, None, 0)
    # The native network draws 13 FE each four ticks, including channel costs.
    s.command(f"data merge block {generator} {{Side5:2}}")
    s.sprint(40)
    checkpoint("connected", 0, 29600, 2270, 130)
    s.stop()
    s.start()
    checkpoint("reload_connected", 0, 29600, 2270, 130)
    s.sprint(20)
    checkpoint("running", 0, 28800, 3005, 195)
    s.command(f"data merge block {generator} {{Side5:0}}")
    s.sprint(920)
    checkpoint("isolated", 28800, 0, 15, 3185)
    s.sprint(8)
    checkpoint("drained", 28800, 0, 0, 3200)
    s.stop()
    s.start()
    s.sprint(320)
    checkpoint("still_disconnected", 28800, 0, 0, 3200)
    s.command(f"data merge block {generator} {{Side5:2}}")
    s.sprint(40)
    checkpoint("restored", 0, 0, 28670, 3330)
    s.stop()
    s.start()
    s.sprint(320)
    checkpoint("no_duplicate_after_reload", 0, 0, 27630, 4370)
    return samples


def terminal_power(s, mark):
    """Compare the two fuel budgets without login delays, player clicks or transfers."""
    def energy(z):
        return s.number(f"data get block 6 200 {z}", r"\benergy: (\d+)")

    for z in (2, 10):
        for x, block in enumerate(("ironfurnaces:iron_furnace", "ae2:energy_acceptor",
                                   "ae2:drive", "ae2:terminal"), 5):
            s.command(f"setblock {x} 200 {z} {block}")
            s.condition(f"if block {x} 200 {z} {block}")
    s.sprint(2)
    for z in (2, 10):
        s.command(f"item replace block 5 200 {z} container.5 with ironfurnaces:augment_generator 1")
        s.command(f"item replace block 7 200 {z} container.0 with ae2:item_storage_cell_1k 1")
    s.sprint(2)
    for z in (2, 10):
        s.command(f"data merge block 5 200 {z} {{Side5:2}}")
        s.command(f"item replace block 5 200 {z} container.6 with minecraft:coal 1")
    s.sprint(160)
    require(energy(2) == energy(10) == 5880, "Initial network power differs")
    mark("both_networks_start_with_5880_fe")
    s.command("item replace block 5 200 10 container.6 with minecraft:coal 4")
    samples = {}
    elapsed = 160
    for ticks in (8000, 10944):
        while elapsed < ticks:
            step = min(ticks - elapsed, 1000)
            s.sprint(step)
            elapsed += step
        samples[str(ticks)] = dict(one_coal=energy(2), five_coal=energy(10))
    require(samples["8000"]["one_coal"] == 6000, samples)
    mark("one_coal_has_6000_fe_after_8000_ticks")
    last = samples["10944"]
    require(last["one_coal"] < 13 and last["five_coal"] == 160000 - 13 * (10944 // 4), samples)
    mark("only_five_coal_covers_next_idle_charge_after_10944_ticks")
    return samples


def exercise(s, mark):
    def place(pos, block):
        s.command(f"setblock {pos} {block}")
        s.condition(f"if block {pos} {block}")

    def seed(pos, slot, item, count=1):
        s.command(f"item replace block {pos} container.{slot} with {item} {count}")

    def item(pos, slot, name, count=1):
        s.condition(f'if data block {pos} Items[{{Slot:{slot}b,id:"{name}",count:{count}}}]')

    def empty(pos, slot):
        s.condition(f"unless data block {pos} Items[{{Slot:{slot}b}}]")

    def generator(z):
        pos = f"4 200 {z}"
        place(pos, "ironfurnaces:iron_furnace")
        seed(pos, 5, "ironfurnaces:augment_generator")
        s.sprint(2)
        s.command(f"data merge block {pos} {{Side5:2}}")
        seed(pos, 6, "minecraft:coal")
        return pos

    top, charger, bottom = "5 201 2", "5 200 2", "5 199 2"
    place(charger, "ae2:charger[facing=east]")
    place(top, "minecraft:hopper[facing=down]")
    place(bottom, "minecraft:hopper[facing=down]")
    seed(top, 0, "minecraft:stone")
    s.sprint(24)
    item(top, 0, "minecraft:stone")
    empty(charger, 0)
    seed(top, 0, "minecraft:compass", 2)
    s.sprint(32)
    item(top, 0, "minecraft:compass")
    item(charger, 0, "minecraft:compass")
    empty(bottom, 0)
    mark("charger_rejects_stone_holds_one_input_and_denies_early_extraction")
    source = generator(2)
    s.sprint(100)
    item(bottom, 0, "ae2:meteorite_compass")
    item(charger, 0, "minecraft:compass")
    empty(top, 0)
    s.condition(f"if data block {source} {{energy:0}}")
    mark("generator_powers_charger_through_back_and_hopper_takes_finished_compass")

    place("5 200 5", "ae2:charger[facing=west]")
    blocked = generator(5)
    s.sprint(32)
    s.condition(f"if data block {blocked} {{energy:1280}}")
    mark("charger_front_rejects_energy")
    place("5 200 8", "ae2:growth_accelerator[facing=north]")
    cross = generator(8)
    s.sprint(32)
    s.condition(f"if data block {cross} {{energy:1280}}")
    place("5 200 11", "ae2:growth_accelerator[facing=east]")
    along = generator(11)
    s.sprint(32)
    s.condition(f"if data block {along} {{energy:0}}")
    mark("accelerator_rejects_cross_axis_and_accepts_along_axis")

    press, above, side = "10 200 3", "10 201 3", "9 200 3"
    place(press, "ae2:inscriber")
    s.command(f"data merge block {press} {{separate_sides:1}}")
    place(above, "minecraft:hopper[facing=down]")
    place(side, "minecraft:hopper[facing=east]")
    seed(above, 0, "minecraft:diamond")
    seed(side, 0, "ae2:engineering_processor_press")
    s.sprint(24)
    item(above, 0, "minecraft:diamond")
    item(side, 0, "ae2:engineering_processor_press")
    empty(press, 0)
    empty(press, 2)
    mark("inscriber_rejects_plate_and_ingredient_on_swapped_faces")
    seed(above, 0, "ae2:engineering_processor_press")
    s.sprint(12)
    seed(side, 0, "minecraft:diamond")
    s.sprint(24)
    empty(above, 0)
    empty(side, 0)
    item(press, 0, "ae2:engineering_processor_press")
    item(press, 2, "minecraft:diamond")
    mark("inscriber_accepts_plate_from_above_and_ingredient_from_side")
