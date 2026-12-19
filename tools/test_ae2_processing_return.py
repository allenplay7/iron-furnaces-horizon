"""Hosted-only real AE2 processing return regression with a seeded pending CPU job.

No pattern request or input dispatch is claimed: setup injects the pending job
and raw material, then the real furnace, provider and CPU must settle it.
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
