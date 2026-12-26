"""Isolated real AE2 return and export-request processing regressions.

First scenario seeds a pending job; second configures a pattern, stock and
crafting export bus, then requires actual planning and dispatch.
AE2 preview.8 can be tested as a published WASM, a source rebuild, or a
separately pinned native adapter compiled alongside Foundry.
The Foundry archive contains no AE2 code or assets.
"""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import tomllib
import time
import zipfile

from smoke import require
from test_dedicated import Dedicated, PIN, POS
from test_hosted_client import provenance, sha256

AE2_SHA = "c15a49f69ae91dd1e8e3af8da003b840c185ece246612734aef58855a56ca037"
FOUNDRY_SHA = "4afaa6a617f84daca393276f3db3bc508994d3dffdd5a0d39d247c78cb29e4b0"
PRIOR_SHA = "32ce06a0108184e4ea88db43c037f71ca66fe23e33a19aa3da93847caf4581ce"
AE2_DIRECT_SHA = "50dfb3d36969c7f63434b5cd040f20cfa98027ea6e8cb021536dd3fb566d2401"
MODULE_SHA = "0385a66dcea37be57808690cfaad8b47d33433ccdd7e066a18d1d4256dc3b8ca1aaa78b526bfe305ff3a26b860d8852345218a4273b81622697a3b724daf8a93"
PROVIDER, DRIVE, CPU, POWER = "5 200 2", "6 200 2", "7 200 2", "6 200 1"
KEY = "minecraft:iron_ingot|0|0|"


def check_wasm_log(lines, expected=1):
    """An accepted archive can still stop during registration or a later callback."""
    for line in lines:
        if any(reason in line for reason in ("refused:", "stopped its group", "Decode(Eof)")):
            raise AssertionError(f"AE2 WASM failed: {line[-350:]}")
    require(any(f"wasm mods loaded ({expected})" in line for line in lines),
            "Unexpected number of loaded WASM modules")


class ProcessingServer(Dedicated):
    def start(self):
        super().start()
        if not self.args.ae2_native_source_sha256:
            check_wasm_log(self.lines)

    def stop(self):
        running = self.process is not None
        super().stop()
        if running and not self.args.ae2_native_source_sha256:
            check_wasm_log(self.lines)


def factory_buses(s, mark):
    """Real ME stock export, split, powered cooking and filtered import."""
    s.factory_fixture()
    s.command(f"data merge block {POS} {{Side5:1,AutoSplit:1,energy:0}}")
    s.command("fill 5 199 1 7 199 2 minecraft:stone")
    for pos, block in ((DRIVE, "drive"), (POWER, "creative_energy_cell"),
                       (PROVIDER, "export_bus[facing=west]")):
        s.command(f"setblock {pos} ae2:{block}")
        s.condition(f"if block {pos} ae2:{block}")
    s.sprint(20)
    s.command(f'data merge block {PROVIDER} {{ae2_filter:{{id:"minecraft:raw_iron",count:1}}}}')
    cell = 'ae2:item_storage_cell_1k[minecraft:custom_data={"ae2:cell":{k:["minecraft:raw_iron|0|0|"],a:[L;2L]}}]'
    s.command(f"item replace block {DRIVE} container.0 with {cell} 1")
    s.sprint(160)

    def inputs():
        for slot in (9, 10):
            s.slot(slot, "raw_iron", 1)
            s.slot(slot + 6, "iron_ingot", 0)
        s.condition(f'if data block {DRIVE} Items[{{Slot:0b,id:"ae2:item_storage_cell_1k",count:1}}]')
        s.condition(f'unless data block {DRIVE} Items[{{Slot:0b}}].components."minecraft:custom_data"."ae2:cell"')
        s.condition(f"if data block {POS} {{AutoSplit:1,energy:0}}")

    inputs()
    s.stop()
    s.start()
    s.sprint(80)
    inputs()
    mark("stock_export_splits_two_items_across_factory_lanes_and_survives_restart")
    s.command(f"data merge block {POS} {{Side5:2,energy:8000}}")
    s.sprint(160)
    for slot in (9, 10):
        s.slot(slot, "raw_iron", 0)
        s.slot(slot + 6, "iron_ingot", 1)
    s.condition(f"if data block {POS} {{energy:0,LaneReserved2:0,LaneReserved3:0}}")
    mark("both_factory_lanes_cook_for_exactly_8000_fe")
    s.command(f"setblock {PROVIDER} minecraft:air")
    s.command(f"setblock {PROVIDER} ae2:import_bus[facing=west]")
    s.command(f'data merge block {PROVIDER} {{ae2_filter:{{id:"minecraft:iron_ingot",count:1}}}}')

    def returned():
        for slot in (9, 10):
            s.slot(slot, "raw_iron", 0)
            s.slot(slot + 6, "iron_ingot", 0)
        data = next(line for line in s.command(f"data get block {DRIVE} Items")
                    if "has the following block data:" in line)
        require('a: [L; 2L]' in data and f'k: ["{KEY}"]' in data, data)

    s.sprint(160)
    returned()
    s.stop()
    s.start()
    s.sprint(320)
    returned()
    mark("filtered_import_collects_both_lanes_exactly_once_across_restart")
    # Keep a component-bearing input in the first lane. An ordinary exported
    # item must enter the other lane and must not inherit the marker.
    s.command(f"setblock {PROVIDER} minecraft:air")
    s.command(f"setblock {PROVIDER} ae2:export_bus[facing=west]")
    s.command(f'data merge block {PROVIDER} {{ae2_filter:{{id:"minecraft:raw_iron",count:1}}}}')
    s.command(f"data merge block {POS} {{Side5:1}}")
    s.command(f"item replace block {POS} container.9 with minecraft:raw_iron[minecraft:custom_data={{factory_marker:5}}] 1")
    single = cell.replace("2L", "1L")
    s.command(f"item replace block {DRIVE} container.0 with {single} 1")
    s.sprint(160)
    inputs()
    for slot, test in ((9, "if"), (10, "unless")):
        s.condition(f'{test} data block {POS} Items[{{Slot:{slot}b}}].components."minecraft:custom_data"{{factory_marker:5}}')
    mark("me_export_preserves_distinct_component_bearing_factory_input")


def same_product(s, mark):
    """Two crafting exporters request the same product through one provider."""
    cpus = ("5 200 1", "7 200 1")
    destinations = ("5 200 4", "7 200 4")
    s.command("fill 3 199 0 8 199 4 minecraft:stone")
    for pos, block in ((POS, "ironfurnaces:iron_furnace"), (PROVIDER, "ae2:pattern_provider"),
                       (DRIVE, "ae2:drive"), (POWER, "ae2:creative_energy_cell"),
                       ("7 200 2", "ae2:drive"),
                       *((pos, "ae2:1k_crafting_storage") for pos in cpus),
                       *((pos, "minecraft:chest") for pos in destinations)):
        s.command(f"setblock {pos} {block}")
        s.condition(f"if block {pos} {block}")
    s.sprint(20)
    s.command(f"item replace block {POS} container.1 with minecraft:coal 1")
    s.command(f"data merge block {POS} {{Side0:0,Side1:0,Side2:0,Side3:0,Side4:0,Side5:1,AutoInput:0,AutoOutput:1}}")
    grid = ",".join(['{id:"minecraft:raw_iron",count:1}'] + ["{}"] * 8)
    outputs = ",".join(['{id:"minecraft:iron_ingot",count:1}'] + ["{}"] * 2)
    pattern = f"ae2:processing_pattern[minecraft:custom_data={{ae2_pattern:{{grid:[{grid}],outputs:[{outputs}]}}}}]"
    s.command(f"item replace block {PROVIDER} container.0 with {pattern} 1")
    cell = 'ae2:item_storage_cell_1k[minecraft:custom_data={"ae2:cell":{k:["minecraft:raw_iron|0|0|"],a:[L;2L]}}]'
    s.command(f"item replace block {DRIVE} container.0 with {cell} 1")
    for pos in ("5 200 3", "7 200 3"):
        s.command(f"setblock {pos} ae2:export_bus[facing=south]")
        s.command(f'data merge block {pos} {{ae2_filter:{{id:"minecraft:iron_ingot",count:1}},ae2_bus_settings:{{cards:["ae2:crafting_card"],craft_only:1b}}}}')
    s.sprint(480)

    def check(delivered):
        s.slot(0, "raw_iron", 0)
        s.slot(2, "iron_ingot", 0 if delivered else 2)
        s.condition(f'if data block {DRIVE} Items[{{Slot:0b,id:"ae2:item_storage_cell_1k",count:1}}]')
        s.condition(f'unless data block {DRIVE} Items[{{Slot:0b}}].components."minecraft:custom_data"."ae2:cell"')
        s.condition(f'unless data block {PROVIDER} Items[{{id:"minecraft:iron_ingot"}}]')
        for cpu, dest in zip(cpus, destinations):
            if delivered:
                s.condition(f"unless data block {cpu} ae2_crafting_job")
                s.condition(f'if data block {dest} Items[{{id:"minecraft:iron_ingot",count:1}}]')
                s.condition(f"unless data block {dest} Items[1]")
            else:
                s.condition(f'if data block {cpu} ae2_crafting_job.pending[{{key:"{KEY}",count:1L}}]')
                s.condition(f"unless data block {cpu} ae2_crafting_job.tasks[0]")
                s.condition(f"unless data block {dest} Items[0]")

    check(False)
    s.stop()
    s.start()
    s.sprint(80)
    check(False)
    mark("two_cpu_jobs_wait_for_one_each_from_a_shared_output_stack_across_restart")
    s.command(f"data merge block {POS} {{Side5:2}}")
    s.sprint(320)
    check(True)
    s.stop()
    s.start()
    s.sprint(320)
    check(True)
    mark("shared_stack_settles_both_requests_once_with_no_duplicate_after_restart")


def run(args):
    depths = getattr(args, "depths15_pack", None)
    trio15 = depths or getattr(args, "trio15_native", None)
    expected_pin = ("fe2aeab55844548807f4d4569ef6d4eae54906b1" if trio15 else
                    "c666da0ce8ba97d5542e9d321d40f9df10455e29")
    require(PIN == expected_pin, "Unexpected target SDK")
    foundry_sha = sha256(args.foundry)
    timing_package = getattr(args, "ae2_timing_package", None)
    pack_dir = trio15 or getattr(args, "pack14_native", None)
    if pack_dir:
        if depths:
            from ae2_depths15 import check_build, check_sessions, install
        elif trio15:
            from build_trio15 import check_build
        else:
            from check_pack14_build import check_build
        hashes, trio = check_build(pack_dir, args.engine, args.foundry, "server")
        args.ae2_native_source_sha256 = trio["ae2_horizon"][1]
    if timing_package:
        import package_ae2_timing as companion
        companion.verify_pair(timing_package, args.engine)
        require(foundry_sha == FOUNDRY_SHA, "Timing companion requires dev.10")
        args.ae2_native_source_sha256 = companion.SOURCE_SHA
    native = args.ae2_native_source_sha256
    if native:
        require(not args.ae2_rebuilt_sha256, "Choose exactly one AE2 runtime")
        require(len(native) == 64 and all(c in "0123456789abcdef" for c in native),
                "Invalid native source digest")
        ae2_sha = (hashes["ae2_horizon"] if pack_dir else
                   companion.ARCHIVE_SHA if timing_package else None)
        module_sha = None
    else:
        ae2_sha = args.ae2_rebuilt_sha256 or AE2_SHA
        require(len(ae2_sha) == 64 and all(c in "0123456789abcdef" for c in ae2_sha),
                "Invalid expected AE2 digest")
        require(sha256(args.ae2) == ae2_sha, "Unexpected AE2 package digest")
        if args.ae2_rebuilt_sha256:
            require(ae2_sha != AE2_SHA, "Rebuilt mode cannot use the old package")
        with zipfile.ZipFile(args.ae2) as archive:
            manifest = tomllib.loads(archive.read("horizon-mod.toml").decode())
            version = "0.8.6-preview.8+foundry.6" if ae2_sha == AE2_DIRECT_SHA else "0.8.6-preview.8"
            require(manifest["id"] == "ae2_horizon" and manifest["version"] == version
                    and manifest["api"] == "0.2", "Unexpected AE2 manifest")
            module_sha = manifest["wasm"]["sha512"]
            require(hashlib.sha512(archive.read("mod.wasm")).hexdigest() == module_sha,
                    "Unexpected AE2 WASM digest")
            if args.ae2_rebuilt_sha256:
                cargo = tomllib.loads(archive.read("Cargo.toml").decode())
                require(cargo["package"]["metadata"]["horizon"]["sdk"] == PIN,
                        "Rebuilt AE2 package targets the wrong SDK")
            else:
                require(module_sha == MODULE_SHA, "Unexpected published AE2 WASM digest")
    require(pack_dir or foundry_sha == FOUNDRY_SHA or (native and foundry_sha == PRIOR_SHA),
            "Unexpected Foundry archive digest")
    provenance(args.engine, "server")
    mods = json.loads(args.engine.with_name("native-mods.json").read_text())["mods"]
    expected = {"ironfurnaces_foundry": ("0.3.5-dev.10",
                "d3ae13497d63c364698c06cb61abfc310512857bbaadeb6dbeb4942881687819")}
    if pack_dir:
        expected = trio
    elif native:
        if foundry_sha == PRIOR_SHA:
            expected["ironfurnaces_foundry"] = ("0.3.5-dev.5",
                "bd94ee2d665c566886f72b6de68d3340390ad39845ca8319f47af62c924e5fdd")
        expected["ae2_horizon"] = (companion.VERSION if timing_package else "0.8.6-preview.8", native)
    require(len(mods) == len(expected) and
            {m["id"]: (m["version"], m["sha256"]) for m in mods} == expected,
            "Unexpected native source or version")
    s = ProcessingServer(args, fixture_client=bool(pack_dir))
    if not native:
        folder = s.world / "horizon-mods"
        folder.mkdir()
        shutil.copyfile(args.ae2, folder / "ae2_horizon.hmod")
        (s.world / "horizon-mods.txt").write_text("mod.ae2_horizon:true\n")
    result = dict(status="incomplete", sdk=PIN, foundry_sha256=foundry_sha,
                  ae2_sha256=ae2_sha, ae2_module_sha512=module_sha,
                  ae2_native_source_sha256=native,
                  ae2_mode="native-adapter" if native else "direct-providers" if ae2_sha == AE2_DIRECT_SHA
                  else "source-rebuild" if args.ae2_rebuilt_sha256 else "published",
                  server_sha256=sha256(args.engine),
                  native_mods=mods,
                  fixture="command-seeded pending CPU job and raw input; actual machine/provider/CPU ticks",
                  checks=[])
    if pack_dir:
        result.update(ae2_mode="trio15-native" if trio15 else "pack14-native", package_hashes=hashes, offline_loopback=True)
    if depths:
        install(depths, s.world, result, server=True)
        result.update(ae2_mode="depths15.1-native")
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
        if getattr(args, "generator_recovery", False):
            require(pack_dir, "Generator recovery requires the verified native trio")
            from test_ae2_ports import generator_recovery
            result["fixture"] = "One coal, disconnected and restored AE2 drive and terminal"
            result["energy_samples"] = generator_recovery(s, mark)
            if depths:
                from ae2_depths15 import empty_network
                result["empty_network"] = empty_network(s)
            result["status"] = "passed"
            return
        if args.terminal_power:
            from test_ae2_ports import terminal_power
            result["fixture"] = "two idle terminal networks with one or five coal"
            result["energy_samples"] = terminal_power(s, mark)
            result["status"] = "passed"
            return
        if args.provider_ports:
            from test_ae2_ports import exercise
            result["fixture"] = "AE2 charger, accelerator and inscriber with Foundry generators and vanilla hoppers"
            exercise(s, mark)
            result["status"] = "passed"
            return
        if getattr(args, "component_lots", False):
            from test_ae2_lots import lots
            result["fixture"] = "ME import and precise export of custom-data stacks into a two-lane factory"
            result["lots"] = lots(s, mark)
            result["status"] = "passed"
            return
        if args.factory_contention:
            from test_ae2_contention import factory_contention
            result["fixture"] = "three AE2 CPUs, two powered factory lanes and three blocked export destinations"
            result["contention"] = factory_contention(s, mark)
            result["status"] = "passed"
            return
        if args.timing_only:
            from stage_ae2_preview import EXPECTED, TIMING, TIMING10
            from test_ae2_dispatch import compare_machines
            timing = (trio["ae2_horizon"][1] if pack_dir else
                      companion.SOURCE_SHA if timing_package else
                      TIMING10 if foundry_sha == FOUNDRY_SHA else TIMING)
            require(native in (EXPECTED, timing) or ae2_sha == AE2_DIRECT_SHA,
                    "Expected pinned control or timing build")
            result["fixture"] = ("Foundry timing consumer" if native == timing
                                 else "AE2 direction order control")
            compare_machines(s, mark, native == timing)
            result["status"] = "passed"
            return
        if args.same_product_only:
            result["fixture"] = "two export requests for iron ingots on the same network and furnace"
            same_product(s, mark)
            result["status"] = "passed"
            return
        if args.factory_only:
            result["fixture"] = "real AE2 stock export and import buses with a two-lane iron factory"
            factory_buses(s, mark)
            result["status"] = "passed"
            return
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
        # A separate, distant network: neither the origin fixture nor spawn
        # tickets should keep its chunk loaded. Keep all six blocks in one chunk.
        remote_furnace, remote_provider, remote_drive = "4100 200 4100", "4101 200 4100", "4102 200 4100"
        remote_cpu, remote_power = "4103 200 4100", "4102 200 4099"
        remote_bus, remote_chest = "4102 200 4101", "4102 200 4102"
        ticket = "4100 4100"
        def await_remote_loaded(expected):
            expression = ("if" if expected else "unless") + " loaded " + remote_furnace
            deadline = time.monotonic() + 60
            while time.monotonic() < deadline:
                observed, response = s.probe_condition(expression)
                if observed:
                    return
                time.sleep(.20)
            raise AssertionError(("Remote AE2 chunk loaded state", expected, response))

        s.command(f"forceload add {ticket}")
        await_remote_loaded(True)
        s.command("fill 4099 199 4099 4104 199 4103 minecraft:stone")
        for pos, block in ((remote_furnace, "ironfurnaces:iron_furnace"),
                           (remote_provider, "ae2:pattern_provider"),
                           (remote_drive, "ae2:drive"),
                           (remote_cpu, "ae2:1k_crafting_storage"),
                           (remote_power, "ae2:creative_energy_cell"),
                           (remote_chest, "minecraft:chest"),
                           (remote_bus, "ae2:export_bus[facing=south]")):
            s.command(f"setblock {pos} {block}")
            s.condition(f"if block {pos} {block}")
        s.sprint(20)
        s.command(f"item replace block {remote_furnace} container.1 with minecraft:coal 1")
        s.command(f"data merge block {remote_furnace} {{Side0:0,Side1:0,Side2:0,Side3:0,Side4:0,Side5:1,AutoInput:0,AutoOutput:1}}")
        s.command(f"item replace block {remote_provider} container.0 with {pattern} 1")
        s.command(f"item replace block {remote_drive} container.0 with {cell} 1")
        s.command(f'data merge block {remote_bus} {{ae2_filter:{{id:"minecraft:iron_ingot",count:1}},ae2_bus_settings:{{cards:["ae2:crafting_card"],craft_only:1b}}}}')
        s.sprint(320)

        def remote_pending():
            s.condition(f'if data block {remote_cpu} ae2_crafting_job.pending[{{key:"{KEY}",count:1L}}]')
            s.condition(f'unless data block {remote_cpu} ae2_crafting_job.inventory[{{key:"{raw_key}"}}]')
            s.condition(f"unless data block {remote_cpu} ae2_crafting_job.tasks[0]")
            s.slot(0, "raw_iron", 0, remote_furnace)
            s.slot(2, "iron_ingot", 1, remote_furnace)
            s.condition(f'if data block {remote_drive} Items[{{Slot:0b,id:"ae2:item_storage_cell_1k",count:1}}]')
            s.condition(f'unless data block {remote_drive} Items[{{Slot:0b}}].components."minecraft:custom_data"."ae2:cell"')
            s.condition(f"unless data block {remote_chest} Items[0]")

        remote_pending()
        before = s.game_time()
        s.command(f"forceload remove {ticket}")
        await_remote_loaded(False)
        require(s.game_time() == before, "Clock advanced during remote AE2 ticket removal")
        s.sprint(320)
        s.condition(f"unless loaded {remote_furnace}")
        before = s.game_time()
        s.command(f"forceload add {ticket}")
        await_remote_loaded(True)
        require(s.game_time() == before, "Clock advanced during remote AE2 ticket reacquisition")
        remote_pending()
        mark("actual_remote_chunk_eviction_preserves_pending_job_and_cooked_output")
        s.command(f"data merge block {remote_furnace} {{Side5:2}}")
        for _ in range(40):
            s.sprint(8)
            if s.probe_condition(f"unless data block {remote_cpu} ae2_crafting_job")[0]:
                break

        def remote_delivered():
            s.condition(f"unless data block {remote_cpu} ae2_crafting_job")
            s.condition(f'unless data block {remote_provider} Items[{{id:"minecraft:iron_ingot"}}]')
            s.slot(0, "raw_iron", 0, remote_furnace)
            s.slot(2, "iron_ingot", 0, remote_furnace)
            s.condition(f'unless data block {remote_drive} Items[{{Slot:0b}}].components."minecraft:custom_data"."ae2:cell"')
            s.condition(f'if data block {remote_chest} Items[{{id:"minecraft:iron_ingot",count:1}}]')
            data = next(line for line in s.command(f"data get block {remote_chest} Items")
                        if "has the following block data:" in line)
            require(data.count("minecraft:iron_ingot") == 1 and data.count("Slot:") == 1, data)
            delivered(2)

        remote_delivered()
        s.stop()
        s.start()
        await_remote_loaded(True)
        s.sprint(320)
        remote_delivered()
        mark("remote_job_completes_once_after_chunk_reload_and_server_restart")
        result["remote_chunk_fixture"] = {
            "position": remote_furnace, "unloaded_ticks": 320,
            "duplicate_check_ticks": 320,
            "unload_evidence": "execute unless loaded before and after sprint; not heap instrumentation",
        }
        # Reuse the distant network only after its processing job has settled.
        # Remove the crafting requester/provider; this tests a real import-bus
        # pull into ME storage, not furnace push or a second crafting request.
        s.command(f"setblock {remote_bus} minecraft:air")
        s.command(f"setblock {remote_provider} minecraft:air")
        s.command(f"data merge block {remote_furnace} {{Side0:0,Side1:0,Side2:0,Side3:0,Side4:0,Side5:0,AutoInput:0,AutoOutput:0}}")
        s.command(f"setblock {remote_provider} ae2:import_bus[facing=west]")
        s.condition(f"if block {remote_provider} ae2:import_bus[facing=west]")
        s.command(f'data merge block {remote_provider} {{ae2_filter:{{id:"minecraft:iron_ingot",count:1}}}}')
        s.command(f"item replace block {remote_furnace} container.0 with minecraft:raw_iron 1")
        s.command(f"item replace block {remote_furnace} container.1 with minecraft:coal 1")
        s.sprint(320)

        def import_blocked():
            s.slot(0, "raw_iron", 0, remote_furnace)
            s.slot(2, "iron_ingot", 1, remote_furnace)
            s.condition(f'unless data block {remote_drive} Items[{{Slot:0b}}].components."minecraft:custom_data"."ae2:cell"')
            s.condition(f"unless data block {remote_cpu} ae2_crafting_job")

        import_blocked()
        s.stop()
        s.start()
        await_remote_loaded(True)
        s.sprint(80)
        import_blocked()
        mark("real_import_bus_cannot_extract_on_disabled_face_across_restart")
        # The accessible face is output-only; a nonmatching filter must still
        # leave the actual cooked item in the furnace.
        s.command(f'data merge block {remote_provider} {{ae2_filter:{{id:"minecraft:gold_ingot",count:1}}}}')
        s.command(f"data merge block {remote_furnace} {{Side5:2}}")
        s.sprint(80)
        import_blocked()
        mark("real_import_bus_respects_nonmatching_filter_on_output_face")
        s.command(f'data merge block {remote_provider} {{ae2_filter:{{id:"minecraft:iron_ingot",count:1}}}}')
        s.sprint(80)

        def imported_once():
            s.slot(0, "raw_iron", 0, remote_furnace)
            s.slot(2, "iron_ingot", 0, remote_furnace)
            s.condition(f"unless data block {remote_cpu} ae2_crafting_job")
            s.condition(f'if data block {remote_drive} Items[{{Slot:0b,id:"ae2:item_storage_cell_1k",count:1}}]')
            data = next(line for line in s.command(f"data get block {remote_drive} Items")
                        if "has the following block data:" in line)
            require('a: [L; 1L]' in data and f'k: ["{KEY}"]' in data, data)
            s.condition(f'if data block {remote_chest} Items[{{id:"minecraft:iron_ingot",count:1}}]')
            delivered(2)

        imported_once()
        s.stop()
        s.start()
        await_remote_loaded(True)
        s.sprint(320)
        imported_once()
        mark("real_filtered_import_bus_pulls_one_product_and_persists_without_duplication")
        result["import_bus_fixture"] = "actual sided pull with AutoOutput off; command-configured filters; 320-tick restart duplicate check"
        # Ordinary stock export (no crafting card), independent of the earlier
        # pattern-provider scenario. Reset the disposable cell only after
        # verifying the preceding import result; preserve the destination chest.
        # Start with a fresh furnace: the preceding import scenario can leave
        # both a coal stack and previously paid burn time in the reused block.
        s.command(f"setblock {remote_provider} minecraft:air")
        s.command(f"setblock {remote_furnace} minecraft:air")
        s.condition(f"if block {remote_furnace} minecraft:air")
        s.command(f"setblock {remote_furnace} ironfurnaces:iron_furnace")
        s.condition(f"if block {remote_furnace} ironfurnaces:iron_furnace")
        for slot_index in (0, 1, 2):
            s.condition(f"unless data block {remote_furnace} Items[{{Slot:{slot_index}b}}]")
        s.command(f"setblock {remote_provider} ae2:export_bus[facing=west]")
        s.condition(f"if block {remote_provider} ae2:export_bus[facing=west]")
        s.command(f"item replace block {remote_drive} container.0 with {cell} 1")
        s.command(f"data merge block {remote_furnace} {{Side0:0,Side1:0,Side2:0,Side3:0,Side4:0,Side5:0,AutoInput:0,AutoOutput:0}}")
        s.command(f'data merge block {remote_provider} {{ae2_filter:{{id:"minecraft:raw_iron",count:1}}}}')
        s.slot(1, "coal", 0, remote_furnace)

        def stock_export_blocked():
            s.slot(0, "raw_iron", 0, remote_furnace)
            s.slot(1, "coal", 0, remote_furnace)
            s.slot(2, "iron_ingot", 0, remote_furnace)
            s.condition(f"unless data block {remote_cpu} ae2_crafting_job")
            s.condition(f'if data block {remote_drive} Items[{{Slot:0b,id:"ae2:item_storage_cell_1k",count:1}}]')
            data = next(line for line in s.command(f"data get block {remote_drive} Items")
                        if "has the following block data:" in line)
            require('a: [L; 1L]' in data and f'k: ["{raw_key}"]' in data, data)

        s.sprint(80)
        stock_export_blocked()
        s.command(f"data merge block {remote_furnace} {{Side5:2}}")
        s.sprint(80)
        stock_export_blocked()
        s.stop()
        s.start()
        await_remote_loaded(True)
        s.sprint(80)
        stock_export_blocked()
        mark("real_stock_export_rejects_disabled_and_output_only_faces_across_restart")
        # An input face is now available, but the filter does not match stock.
        s.command(f'data merge block {remote_provider} {{ae2_filter:{{id:"minecraft:raw_gold",count:1}}}}')
        s.command(f"data merge block {remote_furnace} {{Side5:1}}")
        s.sprint(80)
        stock_export_blocked()
        mark("real_stock_export_respects_nonmatching_filter_on_input_face")
        s.command(f'data merge block {remote_provider} {{ae2_filter:{{id:"minecraft:raw_iron",count:1}}}}')
        s.sprint(80)

        def stock_exported_once():
            s.slot(0, "raw_iron", 1, remote_furnace)
            s.slot(1, "coal", 0, remote_furnace)
            s.slot(2, "iron_ingot", 0, remote_furnace)
            s.condition(f"unless data block {remote_cpu} ae2_crafting_job")
            s.condition(f'if data block {remote_drive} Items[{{Slot:0b,id:"ae2:item_storage_cell_1k",count:1}}]')
            s.condition(f'unless data block {remote_drive} Items[{{Slot:0b}}].components."minecraft:custom_data"."ae2:cell"')

        stock_exported_once()
        s.stop()
        s.start()
        await_remote_loaded(True)
        s.sprint(80)
        stock_exported_once()
        mark("real_stock_export_inserts_one_input_and_debits_storage_once_across_restart")
        s.command(f"item replace block {remote_furnace} container.1 with minecraft:coal 1")
        s.sprint(320)

        def stock_cooked_once():
            s.slot(0, "raw_iron", 0, remote_furnace)
            s.slot(2, "iron_ingot", 1, remote_furnace)
            s.condition(f"unless data block {remote_cpu} ae2_crafting_job")
            s.condition(f'unless data block {remote_drive} Items[{{Slot:0b}}].components."minecraft:custom_data"."ae2:cell"')
            s.condition(f'if data block {remote_chest} Items[{{id:"minecraft:iron_ingot",count:1}}]')
            delivered(2)

        stock_cooked_once()
        s.stop()
        s.start()
        await_remote_loaded(True)
        s.sprint(320)
        stock_cooked_once()
        mark("stock_exported_input_cooks_once_without_phantom_job_or_duplicate")
        result["stock_export_fixture"] = "ordinary stock export, command-configured filters, fuel inserted after input persistence check; actual transfer and cooking"
        s.command(f"forceload remove {ticket}")
        # Two distinct CPU clusters, two providers and two real export
        # requests on one powered ME network. Hold both machine output faces
        # closed until both independently planned jobs are waiting.
        concurrent_ticket = "4200 4200"
        fa, pa, db, pb, fb = ("4200 200 4200", "4201 200 4200", "4202 200 4200",
                               "4203 200 4200", "4204 200 4200")
        ca, power, cb = "4201 200 4199", "4202 200 4199", "4203 200 4199"
        ba, bb = "4201 200 4201", "4203 200 4201"
        da, dest_b = "4201 200 4202", "4203 200 4202"
        gold_key = "minecraft:gold_ingot|0|0|"
        raw_gold_key = "minecraft:raw_gold|0|0|"

        def await_concurrent_loaded():
            deadline = time.monotonic() + 60
            while time.monotonic() < deadline:
                if s.probe_condition(f"if loaded {fa}")[0]:
                    return
                time.sleep(.20)
            raise AssertionError("Concurrent AE2 fixture chunk did not load")

        s.command(f"forceload add {concurrent_ticket}")
        await_concurrent_loaded()
        s.command("fill 4200 199 4199 4204 199 4202 minecraft:stone")
        for pos, block in ((fa, "ironfurnaces:iron_furnace"), (fb, "ironfurnaces:iron_furnace"),
                           (pa, "ae2:pattern_provider"), (pb, "ae2:pattern_provider"),
                           (db, "ae2:drive"), (power, "ae2:creative_energy_cell"),
                           (ca, "ae2:1k_crafting_storage"), (cb, "ae2:1k_crafting_storage"),
                           (da, "minecraft:chest"), (dest_b, "minecraft:chest"),
                           (ba, "ae2:export_bus[facing=south]"), (bb, "ae2:export_bus[facing=south]")):
            s.command(f"setblock {pos} {block}")
            s.condition(f"if block {pos} {block}")
        s.sprint(20)
        for furnace, face in ((fa, 5), (fb, 4)):
            s.command(f"item replace block {furnace} container.1 with minecraft:coal 1")
            sides = ",".join(f"Side{i}:{int(i == face)}" for i in range(6))
            s.command(f"data merge block {furnace} {{{sides},AutoInput:0,AutoOutput:1}}")
        gold_pattern = pattern.replace("minecraft:raw_iron", "minecraft:raw_gold").replace("minecraft:iron_ingot", "minecraft:gold_ingot")
        s.command(f"item replace block {pa} container.0 with {pattern} 1")
        s.command(f"item replace block {pb} container.0 with {gold_pattern} 1")
        two_items = f'ae2:item_storage_cell_1k[minecraft:custom_data={{"ae2:cell":{{k:["{raw_gold_key}","{raw_key}"],a:[L;1L,1L]}}}}]'
        s.command(f"item replace block {db} container.0 with {two_items} 1")
        for bus, product in ((ba, "iron_ingot"), (bb, "gold_ingot")):
            s.command(f'data merge block {bus} {{ae2_filter:{{id:"minecraft:{product}",count:1}},ae2_bus_settings:{{cards:["ae2:crafting_card"],craft_only:1b}}}}')
        s.sprint(320)

        # Assignment order is not part of the contract. Resolve by distinct
        # pending output keys, and require two separate persisted job holders.
        iron_cpu = next((cpu for cpu in (ca, cb)
                         if s.probe_condition(f'if data block {cpu} ae2_crafting_job.pending[{{key:"{KEY}",count:1L}}]')[0]), None)
        require(iron_cpu is not None, "No real iron processing job waiting")
        gold_cpu = cb if iron_cpu == ca else ca

        def concurrent_waiting(cpu, key, furnace, raw, product, destination):
            s.condition(f'if data block {cpu} ae2_crafting_job.pending[{{key:"{key}",count:1L}}]')
            s.condition(f"unless data block {cpu} ae2_crafting_job.tasks[0]")
            s.slot(0, raw, 0, furnace)
            s.slot(2, product, 1, furnace)
            s.condition(f"unless data block {destination} Items[0]")

        def concurrent_storage_empty():
            s.condition(f'if data block {db} Items[{{Slot:0b,id:"ae2:item_storage_cell_1k",count:1}}]')
            s.condition(f'unless data block {db} Items[{{Slot:0b}}].components."minecraft:custom_data"."ae2:cell"')

        def both_waiting():
            concurrent_waiting(iron_cpu, KEY, fa, "raw_iron", "iron_ingot", da)
            concurrent_waiting(gold_cpu, gold_key, fb, "raw_gold", "gold_ingot", dest_b)
            concurrent_storage_empty()

        both_waiting()
        s.stop()
        s.start()
        await_concurrent_loaded()
        s.sprint(80)
        both_waiting()
        mark("two_real_cpu_jobs_wait_for_distinct_products_across_restart")

        def one_delivered(cpu, provider, furnace, raw, product, destination):
            s.condition(f"unless data block {cpu} ae2_crafting_job")
            s.condition(f'unless data block {provider} Items[{{id:"minecraft:{product}"}}]')
            s.slot(0, raw, 0, furnace)
            s.slot(2, product, 0, furnace)
            s.condition(f'if data block {destination} Items[{{id:"minecraft:{product}",count:1}}]')
            data = next(line for line in s.command(f"data get block {destination} Items")
                        if "has the following block data:" in line)
            require(data.count(f"minecraft:{product}") == 1 and data.count("Slot:") == 1, data)

        s.command(f"data merge block {fa} {{Side5:2}}")
        s.sprint(320)
        one_delivered(iron_cpu, pa, fa, "raw_iron", "iron_ingot", da)
        concurrent_waiting(gold_cpu, gold_key, fb, "raw_gold", "gold_ingot", dest_b)
        concurrent_storage_empty()
        mark("first_cpu_settles_without_consuming_second_cpu_pending_return")
        s.command(f"data merge block {fb} {{Side4:2}}")
        s.sprint(320)

        def both_delivered():
            one_delivered(iron_cpu, pa, fa, "raw_iron", "iron_ingot", da)
            one_delivered(gold_cpu, pb, fb, "raw_gold", "gold_ingot", dest_b)
            concurrent_storage_empty()

        both_delivered()
        s.stop()
        s.start()
        await_concurrent_loaded()
        s.sprint(320)
        both_delivered()
        mark("two_concurrent_cpu_requests_deliver_one_each_without_cross_delivery_or_duplicate")
        result["concurrent_cpu_fixture"] = {
            "iron_cpu": iron_cpu, "gold_cpu": gold_cpu,
            "separate_clusters": True, "duplicate_check_ticks": 320,
            "configuration": "command-configured patterns and filters; actual concurrent requests, dispatch, return and settlement",
        }
        s.command(f"forceload remove {concurrent_ticket}")
        result["status"] = "passed"
    except Exception as error:
        result.update(status="failed", error=str(error))
        raise
    finally:
        try:
            s.stop()
            if depths and result["status"] == "passed":
                check_sessions(s, result)
            elif pack_dir and result["status"] == "passed":
                logs = []
                for i in range(1, s.generation + 1):
                    log = s.root / f"server-{i}.log"
                    require(b"RUNNING IN OFFLINE" in log.read_bytes(), "Expected offline server")
                    logs.append(sha256(log))
                require(logs and result["checks"], "Missing native pack evidence")
                result.update(server_logs=logs, restarts=len(logs) - 1)
        except Exception as error:
            if result["status"] != "failed":
                result.update(status="failed", error=str(error))
                raise
        finally:
            (s.root / "results.json").write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    runtime = ap.add_mutually_exclusive_group(required=True)
    runtime.add_argument("--ae2", type=lambda p: Path(p).resolve())
    runtime.add_argument("--depths15-pack", type=lambda p: Path(p).resolve(),
                         help="Use the seven-mod 15.1 ZIP with all four companion packages enabled")
    runtime.add_argument("--trio15-native", type=lambda p: Path(p).resolve(),
                         help="Directory with the three exact dev.15 native archives")
    runtime.add_argument("--pack14-native", type=lambda p: Path(p).resolve(),
                         help="Directory with the three exact native pack 14 archives")
    runtime.add_argument("--ae2-timing-package", type=lambda p: Path(p).resolve())
    runtime.add_argument("--ae2-native-source-sha256", help="Expected launcher digest for a paired native build")
    for key in ("engine", "resources", "run-dir", "foundry"):
        ap.add_argument("--" + key, type=lambda p: Path(p).resolve(), required=True)
    ap.add_argument("--ae2-rebuilt-sha256", help="Expected digest from the pinned CI source rebuild")
    ap.add_argument("--accept-eula", action="store_true", required=True)
    scenario = ap.add_mutually_exclusive_group()
    scenario.add_argument("--generator-recovery", action="store_true",
                          help="test generator isolation, full network drain and recovery over three restarts")
    scenario.add_argument("--terminal-power", action="store_true",
                          help="compare one and five coal across a long idle period")
    scenario.add_argument("--provider-ports", action="store_true",
                          help="check the individual item and energy providers with real neighbors")
    scenario.add_argument("--component-lots", action="store_true",
                          help="follow marked raw iron through both buses and a factory")
    scenario.add_argument("--factory-contention", action="store_true",
                          help="test three identical requests through two lanes and full chests")
    scenario.add_argument("--same-product-only", action="store_true", help="two requests for the same product")
    scenario.add_argument("--timing-only", action="store_true", help="compare dispatch to two adjacent furnaces")
    scenario.add_argument("--factory-only", action="store_true", help="exercise electric factory bus transfers separately")
    run(ap.parse_args())
