"""Hosted-only real AE2 return and export-request processing regressions.

First scenario seeds a pending job; second configures a pattern, stock and
crafting export bus, then requires actual planning and dispatch.
AE2 preview.8 is used unchanged; no external code or assets are redistributed.
"""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import tomllib
import zipfile

from smoke import require
from test_dedicated import Dedicated, PIN, POS
from test_hosted_client import provenance, sha256

AE2_SHA = "c15a49f69ae91dd1e8e3af8da003b840c185ece246612734aef58855a56ca037"
FOUNDRY_SHA = "b2eb0c757e44956dcc9c19c86f072226756c7895e0fb5cdd9e5f0673d2d5481d"
MODULE_SHA = "0385a66dcea37be57808690cfaad8b47d33433ccdd7e066a18d1d4256dc3b8ca1aaa78b526bfe305ff3a26b860d8852345218a4273b81622697a3b724daf8a93"
PROVIDER, DRIVE, CPU, POWER = "5 200 2", "6 200 2", "7 200 2", "6 200 1"
KEY = "minecraft:iron_ingot|0|0|"


def run(args):
    require(sha256(args.ae2) == AE2_SHA, "Unexpected AE2 package digest")
    with zipfile.ZipFile(args.ae2) as archive:
        manifest = tomllib.loads(archive.read("horizon-mod.toml").decode())
        require(manifest["id"] == "ae2_horizon" and manifest["version"] == "0.8.6-preview.8"
                and manifest["api"] == "0.2", "Unexpected AE2 manifest")
        require(manifest["wasm"]["sha512"] == MODULE_SHA
                and hashlib.sha512(archive.read("mod.wasm")).hexdigest() == MODULE_SHA,
                "Unexpected AE2 WASM digest")
    require(sha256(args.foundry) == FOUNDRY_SHA, "Unexpected Foundry archive digest")
    provenance(args.engine, "server")
    mods = json.loads(args.engine.with_name("native-mods.json").read_text())["mods"]
    require([(m["id"], m["version"]) for m in mods]
            == [("ironfurnaces_foundry", "0.3.5-dev.1")], "Unexpected native package")
    s = Dedicated(args)
    folder = s.world / "horizon-mods"
    folder.mkdir()
    shutil.copyfile(args.ae2, folder / "ae2_horizon.hmod")
    (s.world / "horizon-mods.txt").write_text("mod.ae2_horizon:true\n")
    result = dict(status="incomplete", sdk=PIN, foundry_sha256=FOUNDRY_SHA,
                  ae2_sha256=AE2_SHA, server_sha256=sha256(args.engine),
                  native_mods=mods,
                  fixture="command-seeded pending CPU job and raw input; actual machine/provider/CPU ticks",
                  checks=[])
    mark = result["checks"].append

    def waiting():
        s.condition(f'if data block {CPU} ae2_crafting_job.pending[{{key:"{KEY}",count:1L}}]')
        s.condition(f'unless data block {CPU} ae2_crafting_job.inventory[{{key:"{KEY}"}}]')

    def storage(empty):
        s.condition(f'if data block {DRIVE} Items[{{Slot:0b,id:"ae2:item_storage_cell_1k",count:1}}]')
        if empty:
            s.condition(f'unless data block {DRIVE} Items[{{Slot:0b}}].components."minecraft:custom_data"."ae2:cell"')
        else:
            data = next(line for line in s.command(f"data get block {DRIVE} Items")
                        if "has the following block data:" in line)
            require('a: [L; 1L]' in data and f'k: ["{KEY}"]' in data, data)

    def settled():
        s.condition(f"unless data block {CPU} ae2_crafting_job")
        s.condition(f'unless data block {PROVIDER} Items[{{id:"minecraft:iron_ingot"}}]')
        s.slot(0, "raw_iron", 0)
        s.slot(2, "iron_ingot", 0)
        storage(False)

    try:
        s.start()
        s.seed("iron", 1)
        s.command("fill 3 199 0 8 199 3 minecraft:stone")
        for pos, block in ((PROVIDER, "pattern_provider"), (DRIVE, "drive"),
                           (CPU, "1k_crafting_storage"), (POWER, "creative_energy_cell")):
            s.command(f"setblock {pos} ae2:{block}")
            s.condition(f"if block {pos} ae2:{block}")
        s.sprint(20)
        s.command(f"item replace block {DRIVE} container.0 with ae2:item_storage_cell_1k 1")
        s.command(f"data merge block {POS} {{Side0:0,Side1:0,Side2:0,Side3:0,Side4:0,Side5:0,AutoInput:0,AutoOutput:1}}")
        s.command(f'data merge block {CPU} {{ae2_crafting_job:{{output:"{KEY}",remaining:1,inventory:[],tasks:[],work:[],pending:[{{key:"{KEY}",count:1L}}]}}}}')
        waiting()
        storage(True)
        # Finish one actual recipe while the provider-facing output is disabled.
        s.sprint(320)
        s.slot(0, "raw_iron", 0)
        s.slot(2, "iron_ingot", 1)
        waiting()
        storage(True)
        mark("disabled_side_retains_real_cooked_output_and_pending_cpu")
        s.stop()
        s.start()
        s.slot(2, "iron_ingot", 1)
        waiting()
        storage(True)
        s.sprint(40)
        s.slot(2, "iron_ingot", 1)
        waiting()
        mark("pending_return_and_disabled_side_survive_restart")
        s.command(f"data merge block {POS} {{Side5:2}}")
        for _ in range(40):
            s.sprint(8)
            if s.probe_condition(f"unless data block {CPU} ae2_crafting_job")[0]:
                break
        settled()
        mark("real_provider_return_settles_seeded_pending_job_once")
        s.stop()
        s.start()
        s.sprint(320)
        settled()
        mark("restart_and_320_ticks_no_duplicate")
        # New request: only configure pattern, stock and export bus, not a CPU job.
        export_bus, destination = "6 200 3", "6 200 4"
        raw_key = "minecraft:raw_iron|0|0|"
        result["dispatch_fixture"] = "command-configured pattern and storage, real export request and dispatch"
        s.command(f"setblock {POS} minecraft:air")
        s.command(f"setblock {POS} ironfurnaces:iron_furnace")
        s.condition(f"if block {POS} ironfurnaces:iron_furnace")
        s.command(f"item replace block {POS} container.1 with minecraft:coal 1")
        s.command(f"data merge block {POS} {{Side0:0,Side1:0,Side2:0,Side3:0,Side4:0,Side5:0,AutoInput:0,AutoOutput:1}}")
        s.slot(0, "raw_iron", 0)
        s.slot(2, "iron_ingot", 0)
        s.condition(f"unless data block {CPU} ae2_crafting_job")
        grid = ",".join(['{id:"minecraft:raw_iron",count:1}'] + ["{}"] * 8)
        outputs = ",".join(['{id:"minecraft:iron_ingot",count:1}'] + ["{}"] * 2)
        pattern = f"ae2:processing_pattern[minecraft:custom_data={{ae2_pattern:{{grid:[{grid}],outputs:[{outputs}]}}}}]"
        s.command(f"item replace block {PROVIDER} container.0 with {pattern} 1")
        s.condition(f'if data block {PROVIDER} Items[{{Slot:0b,id:"ae2:processing_pattern",count:1}}]')
        cell = f'ae2:item_storage_cell_1k[minecraft:custom_data={{"ae2:cell":{{k:["{raw_key}"],a:[L;1L]}}}}]'
        s.command(f"item replace block {DRIVE} container.0 with {cell} 1")
        s.condition(f'if data block {DRIVE} Items[{{Slot:0b}}].components."minecraft:custom_data"."ae2:cell"')
        s.command(f"setblock {destination} minecraft:chest")
        s.command(f"setblock {export_bus} ae2:export_bus[facing=south]")
        s.condition(f"if block {export_bus} ae2:export_bus[facing=south]")
        s.command(f'data merge block {export_bus} {{ae2_filter:{{id:"minecraft:iron_ingot",count:1}},ae2_bus_settings:{{cards:["ae2:crafting_card"],craft_only:1b}}}}')
        for _ in range(40):
            s.sprint(8)
            if s.probe_condition(f"if data block {CPU} ae2_crafting_job")[0]:
                break

        def blocked_dispatch():
            s.condition(f'if data block {CPU} ae2_crafting_job.inventory[{{key:"{raw_key}",count:1L}}]')
            s.condition(f"if data block {CPU} ae2_crafting_job.tasks[0]")
            s.condition(f"unless data block {CPU} ae2_crafting_job.pending")
            storage(True)
            s.slot(0, "raw_iron", 0)
            s.slot(2, "iron_ingot", 0)
            s.condition(f'unless data block {destination} Items[{{id:"minecraft:iron_ingot"}}]')

        blocked_dispatch()
        s.sprint(80)
        blocked_dispatch()
        mark("real_export_request_reserves_one_input_but_disabled_side_rejects_dispatch")
        s.stop()
        s.start()
        s.sprint(40)
        blocked_dispatch()
        mark("blocked_dispatch_survives_restart_without_consuming_reserved_input")
        # Input-only east face permits dispatch but prevents product return.
        s.command(f"data merge block {POS} {{Side5:1}}")
        s.sprint(320)
        s.slot(0, "raw_iron", 0)
        s.slot(2, "iron_ingot", 1)
        waiting()
        s.condition(f'unless data block {CPU} ae2_crafting_job.inventory[{{key:"{raw_key}"}}]')
        s.condition(f"unless data block {CPU} ae2_crafting_job.tasks[0]")
        storage(True)
        mark("real_pattern_dispatch_cooks_one_item_and_waits_for_return")
        # Fill the requesting inventory only after the real job is in flight.
        # This isolates destination backpressure from the earlier sided-I/O rejection.
        fillers = ",".join(
            f'{{Slot:{slot}b,id:"minecraft:cobblestone",count:64}}'
            for slot in range(27)
        )
        s.command(f"data merge block {destination} {{Items:[{fillers}]}}")

        def full_destination():
            for slot in range(27):
                s.condition(f'if data block {destination} Items[{{Slot:{slot}b,id:"minecraft:cobblestone",count:64}}]')
            s.condition(f'unless data block {destination} Items[{{id:"minecraft:iron_ingot"}}]')

        full_destination()
        s.command(f"data merge block {POS} {{Side5:2}}")
        for _ in range(40):
            s.sprint(8)
            if s.probe_condition(f'if data block {CPU} ae2_crafting_job.inventory[{{key:"{KEY}",count:1L}}]')[0]:
                break

        def blocked_delivery():
            full_destination()
            s.condition(f'if data block {CPU} ae2_crafting_job.inventory[{{key:"{KEY}",count:1L}}]')
            s.condition(f"if data block {CPU} {{ae2_crafting_job:{{remaining:1}}}}")
            s.condition(f"unless data block {CPU} ae2_crafting_job.pending")
            s.condition(f"unless data block {CPU} ae2_crafting_job.tasks[0]")
            s.condition(f'unless data block {PROVIDER} Items[{{id:"minecraft:iron_ingot"}}]')
            s.slot(0, "raw_iron", 0)
            s.slot(2, "iron_ingot", 0)
            storage(True)

        blocked_delivery()
        s.sprint(80)
        blocked_delivery()
        mark("full_export_destination_retains_one_completed_product_in_cpu")
        s.stop()
        s.start()
        s.sprint(80)
        blocked_delivery()
        mark("full_destination_and_reserved_product_survive_restart")
        # Remove the fixture filler items while ticks are frozen; the original
        # request must resume automatically, not be replaced with a new job.
        s.command(f"data merge block {destination} {{Items:[]}}")
        s.condition(f"unless data block {destination} Items[0]")
        for _ in range(40):
            s.sprint(8)
            if s.probe_condition(f"unless data block {CPU} ae2_crafting_job")[0]:
                break

        def delivered(expected=1):
            s.condition(f"unless data block {CPU} ae2_crafting_job")
            s.condition(f'unless data block {PROVIDER} Items[{{id:"minecraft:iron_ingot"}}]')
            s.slot(0, "raw_iron", 0)
            s.slot(2, "iron_ingot", 0)
            storage(True)
            # Match the numeric NBT count exactly (not a substring such as 10).
            s.condition(f'if data block {destination} Items[{{id:"minecraft:iron_ingot",count:{expected}}}]')
            data = next(line for line in s.command(f"data get block {destination} Items")
                        if "has the following block data:" in line)
            require(data.count("minecraft:iron_ingot") == 1
                    and data.count("Slot:") == 1, data)

        delivered()
        mark("real_provider_return_delivers_to_requesting_export_bus")
        s.stop()
        s.start()
        s.sprint(320)
        delivered()
        mark("real_requested_processing_has_no_duplicate_after_restart")
        # The crafting-only bus still has room and demand, but the network has
        # no raw ingredients. Replenish only one raw item and the fixture fuel;
        # leave the first delivered product and the same pattern/bus intact.
        s.sprint(160)
        delivered()
        mark("empty_stock_retries_do_not_create_a_phantom_job_or_output")
        s.command(f"data merge block {POS} {{Side5:1}}")
        s.command(f"item replace block {POS} container.1 with minecraft:coal 1")
        s.slot(1, "coal", 1)
        s.command(f"item replace block {DRIVE} container.0 with {cell} 1")
        s.condition(f'if data block {DRIVE} Items[{{Slot:0b}}].components."minecraft:custom_data"."ae2:cell"')
        s.sprint(320)
        waiting()
        s.slot(0, "raw_iron", 0)
        s.slot(2, "iron_ingot", 1)
        storage(True)
        s.condition(f'if data block {destination} Items[{{id:"minecraft:iron_ingot",count:1}}]')
        s.condition(f'unless data block {CPU} ae2_crafting_job.inventory[{{key:"{raw_key}"}}]')
        mark("restocked_single_ingredient_triggers_a_second_real_processing_job")
        s.command(f"data merge block {POS} {{Side5:2}}")
        for _ in range(40):
            s.sprint(8)
            if s.probe_condition(f"unless data block {CPU} ae2_crafting_job")[0]:
                break
        delivered(2)
        s.stop()
        s.start()
        s.sprint(320)
        delivered(2)
        mark("two_sequential_requests_deliver_exactly_two_products_after_restart")
        result["status"] = "passed"
    finally:
        try:
            s.stop()
        finally:
            (s.root / "results.json").write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    for key in ("engine", "resources", "run-dir", "ae2", "foundry"):
        ap.add_argument("--" + key, type=lambda p: Path(p).resolve(), required=True)
    ap.add_argument("--accept-eula", action="store_true", required=True)
    run(ap.parse_args())
