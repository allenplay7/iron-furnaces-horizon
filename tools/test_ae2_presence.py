"""Read-only item handler discovery in a disposable world, next to the tested AE2 WASM."""
import argparse
import json
from pathlib import Path
import shutil
import tomllib
import zipfile

from check_native_build import digest, verify
from smoke import require
from test_ae2_processing_return import AE2_DIRECT_SHA, FOUNDRY_SHA, PIN, check_wasm_log
from test_dedicated import Dedicated

SOURCE = Path(__file__).with_name("check_item_presence.rs")
FACES = ["unsided", "down", "up", "north", "south", "west", "east"]


def stage(dest):
    dest.mkdir(parents=True, exist_ok=False)
    (dest / "src").mkdir()
    shutil.copyfile(SOURCE, dest / "src/lib.rs")
    shutil.copyfile(SOURCE.parent.parent / "LICENSE", dest / "LICENSE")
    (dest / "Cargo.toml").write_text(f"""[package]
name = "foundry-test-observer"
version = "0.1.0"
edition = "2024"
license = "Apache-2.0"

[dependencies]
horizon-mod-api = {{ path = ".horizon/sdk/api/crates/horizon-mod-api" }}

[package.metadata.horizon]
sdk = "{PIN}"
""", encoding="utf-8", newline="\n")
    (dest / "horizon-mod.toml").write_text("""id = "if6_presence"
name = "Disposable Foundry server observer"
version = "0.1.0"
api = "0.2"
side = "server"
capabilities = ["registries"]
license = "Apache-2.0"
""", encoding="utf-8", newline="\n")


def run(args):
    require(PIN == "c666da0ce8ba97d5542e9d321d40f9df10455e29", "Unexpected SDK")
    require(not args.run_dir.exists() and not args.run_dir.is_relative_to(args.engine.parent)
            and not args.run_dir.is_relative_to(args.resources), "Use a fresh separate directory")
    require(digest(args.ae2) == AE2_DIRECT_SHA and digest(args.foundry) == FOUNDRY_SHA,
            "Use the tested AE2 and Foundry archives")
    build = verify(args.engine.parent, args.foundry, PIN, "server", "0.3.5-dev.10")
    with zipfile.ZipFile(args.observer) as z:
        require(tomllib.loads(z.read("horizon-mod.toml").decode())["id"] == "if6_presence",
                "Expected the isolated test observer")
        require(z.read("src/lib.rs") == SOURCE.read_bytes(), "Wrong observer source")
    s = Dedicated(args)
    mods = s.world / "horizon-mods"
    mods.mkdir()
    shutil.copyfile(args.ae2, mods / "ae2_horizon.hmod")
    shutil.copyfile(args.observer, mods / "if6_presence.hmod")
    (s.world / "horizon-mods.txt").write_text("mod.ae2_horizon:true\nmod.if6_presence:true\n")
    scores = {}
    try:
        s.start()
        s.command("scoreboard objectives add if6_presence dummy")
        for block, expected in (("minecraft:stone", False), ("minecraft:chest", True),
                                ("ae2:charger", True), ("ae2:inscriber", True),
                                ("ironfurnaces:iron_furnace", True), ("minecraft:air", False)):
            s.command("setblock 5 200 2 minecraft:air")
            s.command("setblock 4 200 2 " + block)
            s.condition("if block 4 200 2 " + block)
            s.sprint(3)
            # A stale result or a missing tick cannot satisfy either control.
            s.command("scoreboard players set observer if6_presence -1")
            s.command("setblock 5 200 2 minecraft:glass")
            s.sprint(3)
            # Two bits per query. 0 = absent, 1 = present, 2 = unknown.
            score = sum(1 << (2 * i) for i in range(len(FACES))) if expected else 0
            s.condition(f"if score observer if6_presence matches {score}")
            scores[block] = score
    finally:
        s.stop()
    check_wasm_log(s.lines, expected=2)
    receipt = dict(status="passed", server=build, ae2_sha256=AE2_DIRECT_SHA,
                   observer_sha256=digest(args.observer), observer_source=digest(SOURCE),
                   faces=FACES, scores=scores)
    (s.root / "results.json").write_text(json.dumps(receipt, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    commands.add_parser("stage").add_argument("destination", type=Path)
    test = commands.add_parser("run")
    for option in ("engine", "foundry", "ae2", "observer", "resources", "run-dir"):
        test.add_argument("--" + option, required=True, type=lambda p: Path(p).resolve())
    test.add_argument("--accept-eula", action="store_true", required=True)
    options = parser.parse_args()
    if options.action == "stage":
        stage(options.destination)
    else:
        run(options)
