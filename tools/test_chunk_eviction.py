"""Real distant-chunk eviction regression, using the pinned dedicated harness."""
import argparse
import hashlib
import json
from pathlib import Path
import time

from test_dedicated import Dedicated, PIN
from smoke import require


def exercise(s):
    pos = "4096 200 4096"
    ticket = "4096 4096"
    power = "4096 200 4097"

    def await_loaded():
        deadline = time.monotonic() + 45
        while time.monotonic() < deadline:
            loaded, output = s.probe_condition(f"if loaded {pos}")
            if loaded:
                return
            time.sleep(.2)
        raise AssertionError(("Distant factory chunk did not load", pos, output))

    s.command(f"forceload add {ticket}")
    await_loaded()
    s.command(f"setblock {power} minecraft:air")
    s.command(f"setblock {pos} minecraft:air")
    s.command(f"setblock {pos} ironfurnaces:iron_furnace")
    s.condition(f"if block {pos} ironfurnaces:iron_furnace")
    s.sprint(1)
    s.command(f"item replace block {pos} container.5 with ironfurnaces:augment_factory 1")
    s.condition(f'if data block {pos} Items[{{Slot:5b,id:"ironfurnaces:augment_factory",count:1}}]')
    s.sprint(1)
    s.command(f"data merge block {pos} {{energy:4000,AutoSplit:0,AutoInput:0,AutoOutput:0,RedstoneMode:0}}")
    s.command(f"item replace block {pos} container.9 with minecraft:raw_iron 1")
    s.slot(9, "raw_iron", 1, pos)
    s.sprint(57)
    s.condition(f"if data block {pos} {{energy:2575,LaneProgress2:57,LaneReserved2:2575}}")
    # Pause before ticket removal so asynchronous eviction cannot change paid ticks.
    s.command(f"data merge block {pos} {{RedstoneMode:1}}")
    s.sprint(1)
    checkpoint = "energy:2575,LaneProgress2:57,LaneReserved2:2575,RedstoneMode:1"
    s.condition(f"if data block {pos} {{{checkpoint}}}")
    s.command(f"forceload remove {ticket}")
    elapsed = 0
    while elapsed < 1200:
        if s.probe_condition(f"unless loaded {pos}")[0]:
            break
        s.sprint(100)
        elapsed += 100
    s.condition(f"unless loaded {pos}")
    s.sprint(200)
    s.condition(f"unless loaded {pos}")
    s.command(f"forceload add {ticket}")
    await_loaded()
    s.condition(f"if block {pos} ironfurnaces:iron_furnace")
    s.condition(f"if data block {pos} {{{checkpoint}}}")
    s.slot(9, "raw_iron", 1, pos)
    s.slot(15, "iron_ingot", 0, pos)
    s.command(f"setblock {power} minecraft:redstone_block")
    s.sprint(102)
    s.condition(f"if data block {pos} {{energy:25,LaneProgress2:159,LaneReserved2:25}}")
    s.slot(15, "iron_ingot", 0, pos)
    s.sprint(1)
    s.sprint(200)
    s.slot(9, "raw_iron", 0, pos)
    s.slot(15, "iron_ingot", 1, pos)
    s.condition(f"if data block {pos} {{energy:0,LaneProgress2:0,LaneReserved2:0}}")
    s.command(f"forceload remove {ticket}")
    return {"fixture": "distant chunk eviction, redstone-paused operation",
            "eviction_wait_ticks": elapsed, "unloaded_ticks": 200,
            "preserved_progress": 57, "preserved_reservation": 2575,
            "energy_debit": 4000, "outputs": 1}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    for name in ("engine", "resources", "run-dir"):
        ap.add_argument("--" + name, required=True, type=lambda p: Path(p).resolve())
    ap.add_argument("--accept-eula", action="store_true")
    args = ap.parse_args()
    if not args.accept_eula:
        ap.error("Explicit Minecraft EULA acceptance required")
    require(not args.run_dir.exists() and not args.run_dir.is_relative_to(args.resources)
            and not args.run_dir.is_relative_to(args.engine.parent), "Use a fresh isolated run directory")
    info = json.loads(args.engine.with_name("native-mods.json").read_text())
    require(info.get("horizon") == PIN and info.get("target") == "server", "Expected pinned server export")
    with args.engine.open("rb") as engine:
        digest = hashlib.file_digest(engine, "sha256").hexdigest()
    s = Dedicated(args)
    result = {"sdk": PIN, "engine_sha256": digest, "classification": "dedicated gameplay, no clients"}
    try:
        s.start()
        result["factory_chunk_unload_reload"] = exercise(s)
        result["status"] = "passed"
    except Exception as error:
        result.update(status="failed", error=str(error))
        raise
    finally:
        try:
            s.stop()
        except Exception as error:
            result.update(status="failed", cleanup_error=str(error))
            raise
        finally:
            (s.root / "results.json").write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    main()
