"""Verify every shipped blasting fuel against a pinned standalone Foundry server."""
import argparse
import json
from pathlib import Path
import zipfile

from check_native_build import digest, verify
from check_ui_delta import LIGHT, HINTS, SWAPS, NAMES, REOPEN
from smoke import require
from test_dedicated import Dedicated, PIN

VERSIONS = {LIGHT: "0.3.5-dev.10", HINTS: "0.3.5-dev.11", SWAPS: "0.3.5-dev.12",
            NAMES: "0.3.5-dev.13", REOPEN: "0.3.5-dev.14"}
# Fabric 26.3 generator_blasting recipes at e1fabfe, independent of the server and viewer.
FUELS = {
    "amethyst_shard": 40000, "copper_ingot": 10000, "diamond": 500000,
    "emerald": 125000, "gold_ingot": 40000, "iron_ingot": 20000,
    "lapis_lazuli": 40000, "nether_star": 1000000, "netherite_ingot": 750000,
    "prismarine_shard": 40000, "quartz": 40000, "redstone": 10000,
}
RATES = {"base": 5000, "speed": 10000, "fuel": 3750}
CAP = 1000000


def amounts(value):
    return {"base": value, "speed": value // 2, "fuel": value * 2}


def verify_recipes(pack):
    version = VERSIONS.get(digest(pack))
    require(version, "Expected an exact dev.10, dev.11, dev.12, dev.13 or dev.14 archive")
    with zipfile.ZipFile(pack) as archive:
        recipes = [json.loads(archive.read(f)) for f in archive.namelist()
                   if f.startswith("data/ironfurnaces/recipe/generator_blasting/") and f.endswith(".json")]
    require(len(recipes) == len(FUELS) and all(r["type"] == "ironfurnaces:generator_blasting"
                                              for r in recipes), "Changed fuel catalogue")
    require({r["ingredient"]: r["energy"] for r in recipes} ==
            {"minecraft:" + key: fe for key, fe in FUELS.items()}, "Changed ingredients or budgets")
    return version


def hopper_check(s):
    # Fresh generators in the same loaded chunk. No Auto Input, so only a
    # vanilla hopper can deliver the item through the top face.
    machines = [(key, f"{x} 200 14", f"{x} 201 14") for x, key in enumerate(FUELS, 1)]
    for key, pos, hopper in machines:
        s.send(f"setblock {pos} ironfurnaces:unobtainium_furnace")
        s.send(f"setblock {hopper} minecraft:hopper[facing=down]")
    s.sprint(1)
    for key, pos, hopper in machines:
        s.send(f"item replace block {pos} container.3 with ironfurnaces:augment_blasting")
        s.send(f"item replace block {pos} container.5 with ironfurnaces:augment_generator")
        s.send(f"data merge block {pos} {{Side1:0,AutoInput:0}}")
        s.send(f"item replace block {hopper} container.0 with minecraft:{key}")
    s.sprint(32)
    for key, pos, hopper in machines:
        s.slot(0, key, 1, hopper)
        s.slot(6, key, 0, pos)
        s.condition(f"if data block {pos} {{energy:0,GeneratorRemaining:0}}")
        s.send(f"data merge block {pos} {{Side1:4}}")
    for ticks in (240, 320):
        s.sprint(ticks)
        for key, pos, hopper in machines:
            s.slot(0, key, 0, hopper)
            s.slot(6, key, 0, pos)
            s.condition(f"if data block {pos} {{energy:{FUELS[key]},GeneratorTotal:{FUELS[key]},"
                        "GeneratorRemaining:0,GenerationRate:0}")
    return dict(blocked_ticks=32, delivered_fe=FUELS, guard_ticks=320)


def exercise(s):
    rows = []
    for z, (mode, rate) in enumerate(RATES.items()):
        for x, (key, value) in enumerate(FUELS.items(), 1):
            total = amounts(value)[mode]
            rows.append(dict(key=key, mode=mode, rate=rate, total=total, pos=f"{x} 200 {2+4*z}",
                             sink=f"{x} 200 {3+4*z}", finish=(min(CAP, total) + rate - 1) // rate))
    for row in rows:
        s.send(f"setblock {row['pos']} ironfurnaces:unobtainium_furnace")
        if row["total"] > CAP:
            s.send(f"setblock {row['sink']} ironfurnaces:heater")
    s.sprint(1)
    for row in rows:
        pos, mode = row["pos"], row["mode"]
        for slot, aug in ((3, "blasting"), (4, mode), (5, "generator")):
            if aug != "base":
                s.send(f"item replace block {pos} container.{slot} with ironfurnaces:augment_{aug}")
    s.sprint(1)
    # Check a normal furnace fuel, an unsmelted metal and the wrong form of quartz.
    for row, item in zip(rows[::12], ("coal", "raw_iron", "quartz_block")):
        s.send(f"item replace block {row['pos']} container.6 with minecraft:{item}")
    s.sprint(5)
    for row, item in zip(rows[::12], ("coal", "raw_iron", "quartz_block")):
        s.slot(6, item, 1, row["pos"])
        s.condition(f"if data block {row['pos']} {{energy:0,GenerationRate:0,GeneratorRemaining:0}}")
    for row in rows:
        s.send(f"item replace block {row['pos']} container.6 with minecraft:{row['key']}")

    def check(row, stored, rate, remaining):
        state = (f"{{GeneratorTotal:{row['total']},GeneratorRemaining:{remaining},"
                 f"GenerationRate:{rate},energy:{stored}}}")
        s.condition(f"if data block {row['pos']} {state}")
        s.condition(f"if block {row['pos']} ironfurnaces:unobtainium_furnace[lit={str(rate > 0).lower()}]")

    def checkpoint(row, tick):
        total, rate = row["total"], row["rate"]
        stored = min(CAP, total, tick * rate)
        prior = min(CAP, total, max(0, tick - 1) * rate)
        check(row, stored, stored - prior, total - stored)

    current = 0
    # Include the last productive tick and first idle tick of every machine.
    ticks = {1, 320} | {r["finish"] + delta for r in rows for delta in (-1, 0, 1)}
    for tick in sorted(t for t in ticks if t > 0):
        s.sprint(tick - current)
        current = tick
        for row in rows:
            if tick in (1, 320) or abs(tick - row["finish"]) <= 1:
                checkpoint(row, tick)
            if tick == 1:
                s.slot(6, row["key"], 0, row["pos"])
    print("Verified 36 ignitions, tick boundaries and capacity stops", flush=True)
    s.stop()
    s.start()
    for row in rows:
        checkpoint(row, current)
    overflow = [r for r in rows if r["total"] > CAP]
    require(len(overflow) == 2, "Expected two capacity-limited fuels")
    for row in overflow:
        s.command(f"data merge block {row['pos']} {{Side3:2}}")
    s.sprint(1)
    for row in overflow:
        check(row, 0, 0, row["total"] - CAP)
        s.condition(f"if data block {row['sink']} {{energy:{CAP}}}")
    elapsed = 0
    for row in sorted(overflow, key=lambda r: r["total"]):
        rate, left = row["rate"], row["total"] - CAP
        duration = (left + rate - 1) // rate
        s.sprint(duration - 1 - elapsed)
        last = left - (duration - 1) * rate
        check(row, left - last, rate, last)
        s.sprint(1)
        check(row, left, last, 0)
        elapsed = duration
        row["resumed_ticks"] = duration
        row["last_fe"] = last
    s.sprint(320)
    for row in rows:
        check(row, min(CAP, row["total"]) if row not in overflow else row["total"] - CAP, 0, 0)
        if row in overflow:
            s.condition(f"if data block {row['sink']} {{energy:{CAP}}}")
        s.slot(6, row["key"], 0, row["pos"])
    return dict(rows=rows, hoppers=hopper_check(s), rejected=["coal", "raw_iron", "quartz_block"], restart_tick=current,
                guard_ticks=320, total_fe=sum(r["total"] for r in rows))


def run(args):
    version = verify_recipes(args.package)
    build = verify(args.engine.parent, args.package, PIN, "server", version)
    require(not args.run_dir.exists() and not args.run_dir.is_relative_to(args.resources)
            and not args.run_dir.is_relative_to(args.engine.parent), "Use a new isolated run directory")
    server = Dedicated(args)
    try:
        server.start()
        result = exercise(server)
    finally:
        server.stop()
    (args.run_dir / "results.json").write_text(json.dumps(dict(
        status="passed", build=build, engine_sha256=digest(args.engine), **result), indent=2) + "\n",
        encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("engine", "resources", "package", "run-dir"):
        parser.add_argument("--" + key, type=lambda x: Path(x).resolve(), required=True)
    parser.add_argument("--accept-eula", action="store_true", required=True)
    run(parser.parse_args())
