"""Time repeated data pack reloads in isolated offline launcher servers."""
import argparse
import json
from pathlib import Path
import re
import statistics
import tempfile
import time
from types import SimpleNamespace

from check_native_build import digest, verify
from hosted_silver import install, verify_sessions
from package_ae2_timing import verify_libraries
from smoke import require
from test_dedicated import POS
from test_foundry_save_migration import NEW_PACKAGE, NEW_PIN
from test_hosted_player_menu import LauncherFixture
from test_jei_custom_fuels import write_pack
from test_jei_handbook import HINTS, NOTICE_PAIR, PAGES, SWAPS, NAMES, REOPEN, paired_sources
from check_ui_delta import SWAPS as SWAPS_PACKAGE, NAMES as NAMES_PACKAGE, REOPEN as REOPEN_PACKAGE


def check_build(mode, client, package):
    root = client.parent
    record = root / "native-mods.json"
    require(root.parent.name == "versions", "Use an isolated launcher installation")
    if mode == "base":
        require(root.name == "nightly-2026-12-20-c666da0" and not record.exists(),
                "Select the unmodified December 20 base")
        return {}
    if mode == "foundry":
        version = {NEW_PACKAGE: "0.3.5-dev.11", SWAPS_PACKAGE: "0.3.5-dev.12",
                   NAMES_PACKAGE: "0.3.5-dev.13", REOPEN_PACKAGE: "0.3.5-dev.14"}.get(digest(package))
        require(version, "Wrong standalone archive")
        build = verify(root, package, NEW_PIN, "client", version)
        return build
    meta = json.loads(record.read_bytes())
    sources = paired_sources(meta, allow_timing=True)
    require(sources in (HINTS, NOTICE_PAIR, PAGES, SWAPS, NAMES, REOPEN), "Wrong partner builds")
    verify_libraries(meta, client, sources)
    return {"mods": meta["mods"], "manifest_sha256": digest(record)}


def measure(args, mode, directory):
    client = getattr(args, mode).resolve(strict=True)
    build = check_build(mode, client, args.package)
    s = LauncherFixture(SimpleNamespace(client=client, launcher=args.launcher.resolve(strict=True),
                                        run_dir=directory / "instance"), fixture_client=True)
    world = s.world / "world"
    write_pack(world)
    if mode == "pack":
        sources = {m["id"]: (m["version"], m["sha256"]) for m in build["mods"]}
        build["partners"] = install(args.partners, sources, s, ())
    samples = []
    try:
        s.start()
        if mode == "pack":
            verify_sessions(s, ())
        require(any("file/qa_fuels" in line for line in s.command("datapack list enabled")),
                "Custom fuel pack missing")
        if mode != "base":
            s.command(f"setblock {POS} ironfurnaces:netherite_furnace")
            s.sprint(1)
            for slot, name in ((5, "generator"), (3, "blasting")):
                s.command(f"item replace block {POS} container.{slot} with ironfurnaces:augment_{name}")
            s.sprint(1)
        path = world / "datapacks/qa_fuels/data/qa/recipe/generator_blasting/echo_shard.json"
        recipe = json.loads(path.read_bytes())
        stored = 0
        for ordinal, amount in enumerate((4739, 12359, 4739), 1):
            recipe["energy"] = amount
            path.write_text(json.dumps(recipe), encoding="ascii")
            start = len(s.lines)
            before = time.monotonic()
            s.game_time()
            control = time.monotonic()
            lines = s.command("reload")
            elapsed = time.monotonic() - control
            require(any("Reloading!" in line for line in lines), lines)
            if mode != "base":
                s.command(f"item replace block {POS} container.6 with minecraft:echo_shard")
                s.sprint(1)
                total = 20 * (amount // 20)
                s.condition(f"if data block {POS} {{GeneratorTotal:{total}}}")
                s.sprint(200)
                stored += total
                s.condition(f"if data block {POS} {{energy:{stored},GeneratorRemaining:0}}")
                s.slot(6, "echo_shard", 0)
            s.game_time()
            warnings = [int(t) for line in s.lines[start:]
                        for t in re.findall(r"Running (\d+)ms .*behind", line)]
            row = dict(n=ordinal, requested_fe=amount,
                       cumulative_verified_fe=stored if mode != "base" else None,
                       baseline_ms=round((control-before)*1000), reload_ms=round(elapsed*1000),
                       server_behind_ms=warnings)
            samples.append(row)
            print(mode, row, flush=True)
    finally:
        s.stop()
        log = s.root / "server-1.log"
        if log.exists():
            (args.output / (mode + ".log")).write_bytes(log.read_bytes())
    return dict(build=build, version=client.parent.name, executable_sha256=digest(client),
                samples=samples, median_reload_ms=statistics.median(x["reload_ms"] for x in samples))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    for key in ("base", "foundry", "pack", "launcher", "partners", "package", "output", "scratch"):
        ap.add_argument("--" + key, type=Path, required=True)
    ap.add_argument("--accept-eula", action="store_true", required=True)
    args = ap.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    for mode in ("base", "foundry", "pack"):
        with tempfile.TemporaryDirectory(dir=args.scratch.resolve(strict=True)) as scratch:
            result = measure(args, mode, Path(scratch))
            (args.output / (mode + ".json")).write_text(json.dumps(result, indent=2) + "\n")
