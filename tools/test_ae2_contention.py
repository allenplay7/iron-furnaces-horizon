"""Real simultaneous AE2 processing requests, blocked exports and factory power."""
from smoke import require
from test_ae2_processing_return import DRIVE, KEY, POWER, PROVIDER
from test_dedicated import POS


def factory_contention(s, mark):
    xs = (5, 7, 9)
    s.command("fill 3 199 0 10 199 4 minecraft:stone")
    s.factory_fixture()
    s.command(f"data merge block {POS} {{Side0:0,Side1:0,Side2:0,Side3:0,Side4:0,Side5:1,"
              "AutoInput:0,AutoOutput:1,AutoSplit:1,energy:0}")
    for pos, block in ((PROVIDER, "ae2:pattern_provider"), (POWER, "ae2:creative_energy_cell"),
                       *((f"{x} 200 2", "ae2:drive") for x in range(6, 10)),
                       *((f"{x} 200 1", "ae2:1k_crafting_storage") for x in xs),
                       *((f"{x} 200 4", "minecraft:chest") for x in xs)):
        s.command(f"setblock {pos} {block}")
        s.condition(f"if block {pos} {block}")
    s.sprint(20)
    grid = ",".join(['{id:"minecraft:raw_iron",count:1}'] + ["{}"] * 8)
    outputs = ",".join(['{id:"minecraft:iron_ingot",count:1}'] + ["{}"] * 2)
    pattern = f"ae2:processing_pattern[minecraft:custom_data={{ae2_pattern:{{grid:[{grid}],outputs:[{outputs}]}}}}]"
    s.command(f"item replace block {PROVIDER} container.0 with {pattern} 1")
    cell = 'ae2:item_storage_cell_1k[minecraft:custom_data={"ae2:cell":{k:["minecraft:raw_iron|0|0|"],a:[L;3L]}}]'
    s.command(f"item replace block {DRIVE} container.0 with {cell} 1")
    for x in xs:
        s.command(f"setblock {x} 200 3 ae2:export_bus[facing=south]")
        s.command(f'data merge block {x} 200 3 {{ae2_filter:{{id:"minecraft:iron_ingot",count:1}},'
                  'ae2_bus_settings:{cards:["ae2:crafting_card"],craft_only:1b}}')
    s.sprint(240)

    def machine(raw, output, energy=0, progress=0, reserved=0):
        for slot, n in enumerate(raw, 9):
            s.slot(slot, "raw_iron", n)
        for slot, n in enumerate(output, 15):
            s.slot(slot, "iron_ingot", n)
        for slot in (0, 1, 2, 7, 8, 11, 12, 13, 14, 17, 18):
            s.slot(slot, "raw_iron", 0)
        s.condition(f"if data block {POS} {{energy:{energy},LaneProgress2:{progress},LaneProgress3:{progress},"
                    f"LaneReserved2:{reserved},LaneReserved3:{reserved}}}")
        s.condition(f'if data block {DRIVE} Items[{{Slot:0b,id:"ae2:item_storage_cell_1k",count:1}}]')
        s.condition(f'unless data block {DRIVE} Items[{{Slot:0b}}].components."minecraft:custom_data"."ae2:cell"')
        s.condition(f'unless data block {PROVIDER} Items[{{id:"minecraft:iron_ingot"}}]')

    def jobs():
        pending, held = [], []
        for x in xs:
            cpu = f"{x} 200 1"
            if not s.probe_condition(f"if data block {cpu} ae2_crafting_job")[0]:
                continue
            bus = s.number(f"data get block {cpu} ae2_crafting_job.bus[0]", r"following block data: (\d+)")
            s.condition(f"unless data block {cpu} ae2_crafting_job.tasks[0]")
            for field, other, collection in (("pending", "inventory", pending), ("inventory", "pending", held)):
                if s.probe_condition(f'if data block {cpu} ae2_crafting_job.{field}[{{key:"{KEY}",count:1L}}]')[0]:
                    s.condition(f"unless data block {cpu} ae2_crafting_job.{field}[1]")
                    s.condition(f"unless data block {cpu} ae2_crafting_job.{other}[0]")
                    collection.append(bus)
                    break
            else:
                raise AssertionError(("Unexpected CPU state", cpu))
        return sorted(pending), sorted(held)

    def restart(ticks):
        s.stop()
        s.start()
        if ticks:
            s.sprint(ticks)

    # The ad-hoc AE2 grid is over its channel budget. Enable the controller
    # only after confirming the requests could not consume stock offline.
    s.slot(9, "raw_iron", 0)
    s.slot(10, "raw_iron", 0)
    require(jobs() == ([], []), "Expected ad-hoc channel exhaustion")
    s.condition(f'if data block {DRIVE} Items[{{Slot:0b}}].components."minecraft:custom_data"."ae2:cell"{{a:[L;3L]}}')
    mark("overloaded_ad_hoc_network_preserves_all_three_raw_items")
    s.command("setblock 7 200 2 ae2:controller")
    s.condition("if block 7 200 2 ae2:controller")
    s.sprint(240)
    for pos in (POS, DRIVE, *(f"{x} 200 1" for x in xs)):
        s.command(f"data get block {pos}")
    machine((2, 1), (0, 0))
    require(jobs() == (list(xs), []), "Three separate pending requests expected")
    mark("three_real_crafting_buses_queue_one_job_each_into_two_unpowered_lanes")

    # Fill only after the buses have requested work. All three returns will
    # now have to wait in their CPU's inventory until the right chest opens.
    filler = ",".join(f'{{Slot:{i}b,id:"minecraft:stone",count:64}}' for i in range(27))
    for x in xs:
        s.command(f"data merge block {x} 200 4 {{Items:[{filler}]}}")
        s.slot(0, "stone", 64, f"{x} 200 4")
        s.slot(26, "stone", 64, f"{x} 200 4")
    s.command(f"data merge block {POS} {{energy:8000}}")
    s.sprint(57)
    machine((2, 1), (0, 0), 5150, 57, 2575)
    restart(0)
    machine((2, 1), (0, 0), 5150, 57, 2575)
    require(jobs() == (list(xs), []), "Lost a waiting CPU across restart")
    mark("both_reservations_survive_restart_after_2850_fe_debited")
    s.sprint(103)
    machine((1, 0), (1, 1))
    s.sprint(240)
    machine((1, 0), (1, 1))
    require(jobs() == (list(xs), []), "Closed output released an item")
    mark("first_two_finish_for_8000_fe_and_third_waits_without_power")

    s.command(f"data merge block {POS} {{Side5:2}}")
    s.sprint(160)
    machine((1, 0), (0, 0))
    pending, held = jobs()
    require(len(pending) == 1 and len(held) == 2 and sorted(pending + held) == list(xs), (pending, held))
    mark("two_returns_credited_to_distinct_blocked_cpus_one_request_pending")
    restart(120)
    machine((1, 0), (0, 0))
    require(jobs() == (pending, held), "CPU destinations changed on reload")
    mark("blocked_returns_and_unpaid_input_survive_restart")
    delivered = []

    def destinations():
        for x in xs:
            dest = f"{x} 200 4"
            if x in delivered:
                s.slot(0, "iron_ingot", 1, dest)
            else:
                s.slot(0, "stone", 64, dest)
            for slot in range(1, 27):
                s.slot(slot, "stone", 64, dest)

    def open_one(x):
        s.command(f"item replace block {x} 200 4 container.0 with minecraft:air")
        s.sprint(120)
        delivered.append(x)
        destinations()

    open_one(held[1])
    require(jobs() == (pending, held[:1]), "Wrong job cleared by freeing one slot")
    machine((1, 0), (0, 0))
    mark("only_the_matching_cpu_delivers_after_one_destination_opens")
    s.command(f"data merge block {POS} {{energy:3999}}")
    s.sprint(180)
    machine((1, 0), (0, 0), 3999)
    require(jobs() == (pending, held[:1]), "Underfunded machine advanced")
    mark("3999_fe_cannot_start_the_final_job")
    s.command(f"data merge block {POS} {{energy:4000}}")
    s.sprint(240)
    machine((0, 0), (0, 0))
    require(jobs() == ([], sorted(pending + held[:1])), "Third return did not join blocked inventory")
    mark("one_more_fe_funds_last_ingot_with_12000_fe_total_spent")
    open_one(pending[0])
    require(jobs() == ([], held[:1]), "A different requester got the third ingot")
    open_one(held[0])
    require(jobs() == ([], []), "Unfinished job")
    mark("out_of_order_release_delivers_one_ingot_per_requester")
    restart(400)
    machine((0, 0), (0, 0))
    destinations()
    require(jobs() == ([], []), "Old request reappeared")
    mark("no_extra_ingots_or_stuck_jobs_after_final_restart_and_400_ticks")
    return dict(order=delivered, inputs=3, outputs=3, factory_fe=12000, restarts=3)
