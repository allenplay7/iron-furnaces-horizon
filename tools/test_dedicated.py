"""Run real furnace tests on a disposable, loopback-only dedicated Horizon server.

Requires a matching native server export and privately prepared Minecraft 26.3 or 26.4.1
resources. No client is connected: this checks the dedicated simulation, not
multiplayer synchronization or JEI. Never upload the export, resources or world.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import socket
import subprocess
import threading
import time
import uuid

from smoke import TIERS, require

# The workflow selects an independently pinned SDK before loading any export.
# Retain the historical default for local and older-branch fixtures; never infer
# the expected revision from the artifact under test.
SUPPORTED_PINS = (
    "7ec3f5b46c2cd06bff377e8080bffef3e7edff19",
    "c666da0ce8ba97d5542e9d321d40f9df10455e29",
    "fe2aeab55844548807f4d4569ef6d4eae54906b1",
    "4d72ee15124290ff73153c4e6ae696e730b69484",
    "0342a42bd8279d6d5ba4b06ef6f3271b797f5667",
)
PIN = os.environ.get("HORIZON_PIN", SUPPORTED_PINS[0])
if PIN not in SUPPORTED_PINS:
    raise ValueError(f"Unsupported explicit Horizon test pin: {PIN!r}")
POS = "4 200 2"


class Dedicated:
    def __init__(self, args, *, fixture_client=False):
        self.args = args
        self.root = args.run_dir
        self.world = self.root / "server"
        if getattr(args, "wsl_distro", None):
            # Thousands of prepared files make a Windows-mounted server
            # directory very slow. Use a fresh sibling of the WSL export.
            self.root.mkdir(parents=True, exist_ok=False)
            self.world = args.engine.parent.parent / ("foundry-fixture-" + uuid.uuid4().hex)
        self.world.mkdir(parents=True, exist_ok=False)
        with socket.socket() as probe:
            probe.bind(("127.0.0.1", 0))
            self.port = probe.getsockname()[1]
        online = str(not fixture_client).lower()
        (self.world / "server.properties").write_text(
            f"server-ip=127.0.0.1\nserver-port={self.port}\nonline-mode={online}\n"
            "level-name=world\nlevel-seed=5\nview-distance=3\nsimulation-distance=3\n"
            "pause-when-empty-seconds=-1\nspawn-protection=0\n", encoding="ascii")
        (self.world / "eula.txt").write_text("eula=true\n", encoding="ascii")
        self.env = {k:v for k,v in os.environ.items()
                    if not k.startswith("HORIZON_") and k not in ("XDG_RUNTIME_DIR",)}
        for key in ("HORIZON_HOME", "HORIZON_LAUNCHER_HOME", "XDG_DATA_HOME",
                    "XDG_CONFIG_HOME", "XDG_CACHE_HOME", "XDG_RUNTIME_DIR"):
            folder = self.root / key.lower()
            folder.mkdir(mode=0o700)
            self.env[key] = str(folder)
        # Do not let the Windows engine resolve launcher settings, trash, or
        # desktop paths against the interactive user's installation.
        for key, name in (("HORIZON_LAUNCHER_LOCATION_FILE", "launcher-location.json"),
                          ("HORIZON_LAUNCHER_TRASH", "launcher-trash"),
                          ("HORIZON_LAUNCHER_CLIPBOARD", "launcher-clipboard"),
                          ("HORIZON_LAUNCHER_DESKTOP", "launcher-desktop")):
            self.env[key] = str(self.root / name)
        self.env.update(HORIZON_NO_AUDIO="1", HORIZON_NO_DISCORD="1",
                        HORIZON_LAUNCHER_NO_SELF_UPDATE="1")
        self.generation = 0
        self.process = None
        self.results = {}

    def wait(self, pattern, start=0, timeout=60):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            for line in self.lines[start:]:
                if re.search(pattern, line):
                    return line
            if self.process.poll() is not None:
                raise RuntimeError(("Dedicated server exited", self.process.returncode, self.lines[-20:]))
            time.sleep(.05)
        raise TimeoutError((pattern, self.lines[-20:]))

    def server_command(self):
        flags = ["--dedicated", "--nogui"]
        distro = getattr(self.args, "wsl_distro", None)
        if not distro:
            return [str(self.args.engine), "--resources", str(self.args.resources), *flags]
        # Keep the client and server on localhost. WSL translates the new
        # fixture's working directory, while the export stays on Linux.
        require(os.name == "nt", "WSL mode requires a Windows test driver")
        require(re.fullmatch(r"[A-Za-z0-9_.-]+", distro), "Invalid WSL distribution")
        def linux_path(path):
            parts = path.parts
            roots = {Path(f"//{host}/{distro}/").anchor.lower()
                     for host in ("wsl.localhost", "wsl$")}
            require(path.anchor.lower() in roots, "Use a WSL UNC path to the Linux export")
            return "/" + "/".join(parts[1:])

        engine = linux_path(self.args.engine)
        home = linux_path(self.world)
        from check_native_build import game_for_pin
        resources = engine.rsplit("/", 1)[0] + "/.local/horizon-client/" + game_for_pin(PIN)
        return ["wsl.exe", "-d", distro, "--cd", home, "--exec",
                "env", "-i", "PATH=/usr/bin:/bin", "HOME=" + home,
                "HORIZON_NO_AUDIO=1", "HORIZON_NO_DISCORD=1",
                "HORIZON_LAUNCHER_NO_SELF_UPDATE=1",
                *[key + "=" + home + "/" + key.lower() for key in (
                    "HORIZON_HOME", "HORIZON_LAUNCHER_HOME", "XDG_DATA_HOME",
                    "XDG_CONFIG_HOME", "XDG_CACHE_HOME")],
                engine, "--resources", resources, *flags]

    def start(self):
        self.generation += 1
        self.lines = []
        log = self.root / f"server-{self.generation}.log"
        self.process = subprocess.Popen(
            self.server_command(),
            cwd=self.root if getattr(self.args, 'wsl_distro', None) else self.world,
            env=self.env, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace")
        def collect():
            with log.open("w", encoding="utf-8") as out:
                for line in self.process.stdout:
                    self.lines.append(line.rstrip())
                    out.write(line)
                    out.flush()
        self.reader = threading.Thread(target=collect, daemon=True)
        self.reader.start()
        # Queue before the main loop to preserve exact paid ticks on restart.
        self.send("tick freeze")
        self.wait(r"Done \(", timeout=getattr(self.args, "server_start_timeout", 300))
        self.command("tick freeze")
        self.command("forceload add 4 2")
        deadline = time.monotonic() + 45
        while time.monotonic() < deadline:
            loaded, output = self.probe_condition("if loaded " + POS)
            if loaded:
                break
            # Forced chunks are loaded asynchronously. Keep game time frozen.
            time.sleep(0.20)
        else:
            raise AssertionError(("Forced test chunk did not load", POS, output))

    def send(self, command):
        self.process.stdin.write(command + "\n")
        self.process.stdin.flush()

    def command(self, command):
        start = len(self.lines)
        marker = "if_test_barrier_" + uuid.uuid4().hex
        self.send(command)
        self.send("say " + marker)
        self.wait(r"\[Server\] " + marker + r"$", start)
        return self.lines[start:]

    def probe_condition(self, expression):
        marker = "if_test_assert_" + uuid.uuid4().hex
        output = self.command("execute " + expression + " run say " + marker)
        return any(line.endswith("[Server] " + marker) for line in output), output

    def condition(self, expression):
        passed, output = self.probe_condition(expression)
        require(passed, (expression, output))

    def number(self, command, pattern):
        for line in self.command(command):
            match = re.search(pattern, line)
            if match:
                return int(match.group(1))
        raise AssertionError(("Missing numeric response", command))

    def game_time(self):
        return self.number("time query gametime", r"The game time is (-?\d+) tick")

    def sprint(self, ticks):
        before = self.game_time()
        self.command(f"tick sprint {ticks}")
        deadline = time.monotonic() + 60
        while time.monotonic() < deadline:
            current = self.game_time()
            if current >= before + ticks:
                require(current == before + ticks, ("Unexpected tick count", before, current, ticks))
                return
        raise TimeoutError(("Tick sprint did not finish", before, ticks))

    def seed(self, tier, count=64):
        self.command("setblock " + POS + " minecraft:air")
        self.command("setblock " + POS + f" ironfurnaces:{tier}_furnace")
        self.condition("if block " + POS + f" ironfurnaces:{tier}_furnace")
        self.sprint(1)
        for slot, item, count in ((0, "raw_iron", count), (1, "coal", 1)):
            self.command(f"item replace block {POS} container.{slot} with minecraft:{item} {count}")
            self.slot(slot, item, count)

    def slot(self, index, item, count, pos=POS):
        if count:
            path = f'Items[{{Slot:{index}b,id:"minecraft:{item}",count:{count}}}]'
            self.condition(f"if data block {pos} {path}")
        else:
            self.condition(f"unless data block {pos} Items[{{Slot:{index}b}}]")

    def stop(self):
        if self.process is None:
            return
        try:
            if self.process.poll() is None:
                self.send("stop")
                self.process.wait(timeout=120)
            require(self.process.returncode == 0, ("Server exit", self.process.returncode))
        finally:
            if self.process.poll() is None:
                self.process.kill()
                self.process.wait()
            self.reader.join(timeout=5)
            self.process = None

    def blocked_and_capacity(self):
        """Exercise actual server recipes with blocked and partially full outputs."""
        for label, stack, item, count in (
            ("full", "minecraft:iron_ingot", "iron_ingot", 64),
            ("different_item", "minecraft:diamond", "diamond", 1),
            ("different_components",
             "minecraft:iron_ingot[minecraft:custom_data={ironfurnaces_test:1}]",
             "iron_ingot", 1),
        ):
            self.seed("iron", count=9)
            self.command(f"item replace block {POS} container.2 with {stack} {count}")
            self.slot(2, item, count)
            if label == "different_components":
                self.condition(f'if data block {POS} Items[{{Slot:2b}}].components."minecraft:custom_data".ironfurnaces_test')
            self.sprint(400)
            self.slot(0, "raw_iron", 9)
            self.slot(1, "coal", 1)
            self.slot(2, item, count)
            if label == "different_components":
                self.condition(f'if data block {POS} Items[{{Slot:2b}}].components."minecraft:custom_data".ironfurnaces_test')
            self.results["blocked_" + label] = {"ticks": 400, "input": 9, "fuel": 1,
                                                 "output": count}

        self.seed("million")
        self.command(f"item replace block {POS} container.2 with minecraft:iron_ingot 61")
        self.slot(2, "iron_ingot", 61)
        self.sprint(20)
        self.slot(2, "iron_ingot", 64)
        self.slot(0, "raw_iron", 61)
        self.sprint(40)
        self.slot(2, "iron_ingot", 64)
        self.slot(0, "raw_iron", 61)
        self.results["partial_batch_capacity"] = {"produced": 3, "remaining_input": 61,
                                                  "blocked_ticks": 40}

    def ordinary_mid_cook_backpressure_restart(self):
        """A blocked output cancels ordinary cook progress, not paid fuel.

        Java ordinary furnace tick resets cookTime when a recipe is invalid
        (including output capacity/identity); this is not factory lane pause.
        Use real machine ticks and a stopped save, with command-seeded output.
        """
        outcomes = {}
        for label, blocker, count in (
            ("full", "minecraft:iron_ingot", 64),
            ("different_components",
             "minecraft:iron_ingot[minecraft:custom_data={blocker:71}]", 1),
        ):
            self.seed("iron", count=1)
            self.sprint(57)
            self.condition(f"if data block {POS} {{CookTime:57,BurnTime:1224,BurnTotal:1280}}")
            self.slot(0, "raw_iron", 1)
            self.slot(1, "coal", 0)
            self.slot(2, "iron_ingot", 0)
            self.command(f"item replace block {POS} container.2 with {blocker} {count}")
            marker = 'Items[{Slot:2b}].components."minecraft:custom_data"{blocker:71}'

            def checkpoint(burn):
                self.condition(f"if data block {POS} {{CookTime:0,BurnTime:{burn},BurnTotal:1280}}")
                self.slot(0, "raw_iron", 1)
                self.slot(1, "coal", 0)
                self.slot(2, "iron_ingot", count)
                if label == "different_components":
                    self.condition(f"if data block {POS} {marker}")

            self.sprint(1)
            checkpoint(1223)
            self.stop()
            self.start()
            checkpoint(1223)
            self.sprint(40)
            checkpoint(1183)
            # Remove only the command-seeded blocker; do not grant fresh fuel.
            self.command(f"item replace block {POS} container.2 with minecraft:air")
            self.slot(2, "iron_ingot", 0)
            self.sprint(159)
            self.condition(f"if data block {POS} {{CookTime:159,BurnTime:1024}}")
            self.slot(0, "raw_iron", 1)
            self.slot(2, "iron_ingot", 0)
            self.sprint(1)
            self.condition(f"if data block {POS} {{CookTime:0,BurnTime:1023}}")
            self.slot(0, "raw_iron", 0)
            self.slot(1, "coal", 0)
            self.slot(2, "iron_ingot", 1)
            self.condition(f"unless data block {POS} {marker}")
            self.sprint(320)
            self.slot(2, "iron_ingot", 1)
            outcomes[label] = {
                "cancelled_cook_ticks": 57, "saved_burn_ticks": 1223,
                "blocked_ticks_after_restart": 40, "fresh_cook_ticks": 160,
                "coal_consumed": 1, "new_outputs": 1, "duplicate_check_ticks": 320,
            }
        self.results["ordinary_mid_cook_backpressure_restart"] = {
            "cases": outcomes, "restarts": 2,
            "transport": "command-seeded output, actual server machine ticks; not AE2",
        }

    def recipe_remainders(self):
        """Check the vanilla lava fuel and wet sponge container remainders."""
        for input_item, output_item, remainder in (
            ("raw_iron", "iron_ingot", "bucket"),
            ("wet_sponge", "sponge", "water_bucket"),
        ):
            self.seed("iron", count=1)
            self.command(f"item replace block {POS} container.0 with minecraft:{input_item} 1")
            self.command(f"item replace block {POS} container.1 with minecraft:lava_bucket 1")
            self.slot(0, input_item, 1)
            self.slot(1, "lava_bucket", 1)
            self.sprint(1)
            self.slot(1, "bucket", 1)
            self.sprint(159)
            self.slot(0, input_item, 0)
            self.slot(2, output_item, 1)
            self.slot(1, remainder, 1)
            self.results["remainder_" + input_item] = {"output": output_item, "fuel_remainder": remainder}

    def factory_fixture(self, recipe_mode=None, *, tier="iron"):
        """Install augments via server commands; not a player UI or AE2 test."""
        self.command(f"setblock {POS} minecraft:air")
        self.command(f"setblock {POS} ironfurnaces:{tier}_furnace")
        self.condition(f"if block {POS} ironfurnaces:{tier}_furnace")
        self.sprint(1)
        for slot, augment in [(5, "factory")] + ([(3, recipe_mode)] if recipe_mode else []):
            item = f"ironfurnaces:augment_{augment}"
            self.command(f"item replace block {POS} container.{slot} with {item} 1")
            self.condition(f'if data block {POS} Items[{{Slot:{slot}b,id:"{item}",count:1}}]')
        self.sprint(1)
        self.command(f"data merge block {POS} {{AutoSplit:0,AutoInput:0,AutoOutput:0}}")

    def replace_factory_input(self, slot, item):
        self.command(f"item replace block {POS} container.{slot} with minecraft:{item} 1")
        self.slot(slot, item, 1)

    def factory_tier_batches(self):
        """Real powered lanes across all tiers, using the existing Java timing baseline."""
        found = {}
        for tier, ticks, batch in TIERS:
            self.factory_fixture(tier=tier)
            self.command(f"data merge block {POS} {{energy:3999}}")
            self.command(f"item replace block {POS} container.9 with minecraft:raw_iron 64")
            self.slot(9, "raw_iron", 64)
            self.sprint(2)
            self.slot(9, "raw_iron", 64)
            self.slot(15, "iron_ingot", 0)
            self.condition(f"if data block {POS} {{energy:3999,LaneProgress2:0,LaneReserved2:0}}")
            self.command(f"data merge block {POS} {{energy:4000}}")
            if ticks > 1:
                self.sprint(ticks - 1)
                self.slot(15, "iron_ingot", 0)
                self.condition(f"if data block {POS} {{LaneProgress2:{ticks - 1}}}")
                stored = self.number(f"data get block {POS} energy",
                                     r"has the following block data: (-?\d+)")
                reserved = self.number(f"data get block {POS} LaneReserved2",
                                       r"has the following block data: (-?\d+)")
                require(0 < stored == reserved < 4000, (tier, stored, reserved))
            self.sprint(1)
            self.slot(9, "raw_iron", 64 - batch)
            self.slot(15, "iron_ingot", batch)
            self.condition(f"if data block {POS} {{energy:0,LaneProgress2:0,LaneReserved2:0}}")
            self.sprint(2)
            self.slot(9, "raw_iron", 64 - batch)
            self.slot(15, "iron_ingot", batch)
            found[tier] = {"ticks": ticks, "batch": batch, "energy_debit": 4000}
        self.factory_fixture(tier="million")
        self.command(f"data merge block {POS} {{energy:4000}}")
        self.command(f"item replace block {POS} container.9 with minecraft:raw_iron 64")
        self.command(f"item replace block {POS} container.15 with minecraft:iron_ingot 63")
        self.slot(9, "raw_iron", 64)
        self.slot(15, "iron_ingot", 63)
        self.sprint(20)
        self.slot(9, "raw_iron", 63)
        self.slot(15, "iron_ingot", 64)
        self.condition(f"if data block {POS} {{energy:0,LaneProgress2:0,LaneReserved2:0}}")
        self.sprint(20)
        self.slot(9, "raw_iron", 63)
        self.slot(15, "iron_ingot", 64)
        found["capacity_limited"] = {"input_consumed": 1, "output_added": 1, "energy_debit": 4000}
        self.results["factory_tier_batches"] = found

    def factory_recipe_modes(self):
        """Actual powered recipe selection, timing and rejection on the server."""
        for mode, valid, invalid, output, recipe_name in (
            ("smoking", "beef", "raw_iron", "cooked_beef", "cooked_beef_from_smoking"),
            ("blasting", "raw_iron", "beef", "iron_ingot", "iron_ingot_from_blasting_raw_iron"),
        ):
            recipe = json.loads((self.args.resources / "data/minecraft/recipe" /
                                 f"{recipe_name}.json").read_text(encoding="utf-8"))
            require(recipe["type"] == f"minecraft:{mode}", recipe)
            duration = max(1, 160 * recipe["cookingtime"] // 200)
            cost = 20 * recipe["cookingtime"]
            self.factory_fixture(mode)
            self.command(f"data merge block {POS} {{energy:{cost}}}")
            self.replace_factory_input(9, valid)
            self.replace_factory_input(10, invalid)
            if duration > 1:
                self.sprint(duration - 1)
                self.slot(15, output, 0)
            self.sprint(1)
            self.slot(9, valid, 0)
            self.slot(15, output, 1)
            self.slot(10, invalid, 1)
            self.slot(16, output, 0)
            self.condition(f"if data block {POS} {{energy:0,LaneProgress3:0,LaneReserved3:0}}")
            self.sprint(10)
            self.slot(15, output, 1)
            self.slot(10, invalid, 1)
            self.results["factory_" + mode] = {"recipe": recipe_name, "ticks": duration,
                                               "energy": cost, "wrong_mode": "retained"}

    def factory_reservation_restart(self):
        """Two pending lanes share only one operation's FE across a restart."""
        self.factory_fixture()
        self.command(f"data merge block {POS} {{energy:4000}}")
        for slot in (9, 10):
            self.replace_factory_input(slot, "raw_iron")
        self.sprint(57)
        def checkpoint(first, second, progress, energy):
            self.condition(f"if data block {POS} {{energy:{energy},LaneProgress{first}:{progress},"
                           f"LaneReserved{first}:{energy},LaneProgress{second}:0,LaneReserved{second}:0}}")
        active = [lane for lane in (2, 3)
                  if self.probe_condition(f"if data block {POS} {{LaneProgress{lane}:57}}")[0]]
        require(len(active) == 1, ("Exactly one funded lane", active))
        first = active[0]
        second = 5 - first
        checkpoint(first, second, 57, 2575)
        for lane in (2, 3):
            self.slot(7 + lane, "raw_iron", 1)
            self.slot(13 + lane, "iron_ingot", 0)
        self.stop()
        self.start()
        checkpoint(first, second, 57, 2575)
        self.sprint(102)
        checkpoint(first, second, 159, 25)
        self.sprint(1)
        self.slot(7 + first, "raw_iron", 0)
        self.slot(13 + first, "iron_ingot", 1)
        self.slot(7 + second, "raw_iron", 1)
        self.slot(13 + second, "iron_ingot", 0)
        checkpoint(first, second, 0, 0)
        self.sprint(160)
        checkpoint(first, second, 0, 0)
        self.slot(13 + first, "iron_ingot", 1)
        self.slot(7 + second, "raw_iron", 1)
        self.slot(13 + second, "iron_ingot", 0)
        self.command(f"data merge block {POS} {{energy:4000}}")
        self.sprint(159)
        checkpoint(second, first, 159, 25)
        self.slot(13 + second, "iron_ingot", 0)
        self.sprint(1)
        self.sprint(160)
        checkpoint(second, first, 0, 0)
        for lane in (2, 3):
            self.slot(7 + lane, "raw_iron", 0)
            self.slot(13 + lane, "iron_ingot", 1)
        self.results["factory_reservation_restart"] = {
            "transport": "direct server fixture, not AE2",
            "checkpoint_ticks": 57, "checkpoint_energy": 2575,
            "first_lane": first, "second_lane": second,
            "total_energy_debit": 8000, "results": 2}


    def factory_independent_blocked_lane_restart(self):
        """A blocked lane must not reserve FE or starve a different recipe."""
        self.factory_fixture()
        self.command(f"data merge block {POS} {{energy:8000}}")
        self.replace_factory_input(9, "raw_iron")
        self.replace_factory_input(10, "raw_gold")
        self.command(f"item replace block {POS} container.15 with minecraft:iron_ingot 64")
        self.slot(15, "iron_ingot", 64)
        self.sprint(57)
        self.condition(f"if data block {POS} {{energy:6575,LaneProgress2:0,LaneReserved2:0,LaneProgress3:57,LaneReserved3:2575}}")
        self.slot(9, "raw_iron", 1)
        self.slot(10, "raw_gold", 1)
        self.slot(15, "iron_ingot", 64)
        self.slot(16, "gold_ingot", 0)
        self.stop()
        self.start()
        self.condition(f"if data block {POS} {{energy:6575,LaneProgress2:0,LaneReserved2:0,LaneProgress3:57,LaneReserved3:2575}}")
        self.slot(9, "raw_iron", 1)
        self.slot(10, "raw_gold", 1)
        self.slot(15, "iron_ingot", 64)
        self.slot(16, "gold_ingot", 0)
        self.sprint(102)
        self.slot(16, "gold_ingot", 0)
        self.sprint(1)
        self.slot(10, "raw_gold", 0)
        self.slot(16, "gold_ingot", 1)
        self.slot(9, "raw_iron", 1)
        self.slot(15, "iron_ingot", 64)
        idle = "energy:4000,LaneProgress2:0,LaneReserved2:0,LaneProgress3:0,LaneReserved3:0"
        self.sprint(160)
        self.condition(f"if data block {POS} {{{idle}}}")
        self.slot(16, "gold_ingot", 1)
        self.slot(9, "raw_iron", 1)
        self.slot(15, "iron_ingot", 64)
        self.stop()
        self.start()
        self.condition(f"if data block {POS} {{{idle}}}")
        self.slot(16, "gold_ingot", 1)
        self.slot(9, "raw_iron", 1)
        self.slot(15, "iron_ingot", 64)
        # Free exactly one output space using the actual sided ITEMS route.
        # A direct /item replace of the occupied output did not establish
        # the requested count in the previous run. Observe the transfer
        # before measuring paid cooking ticks, regardless of tick ordering.
        hopper, support = "4 199 2", "4 198 2"
        self.command(f"data merge block {POS} {{Side0:0}}")
        self.command(f"setblock {support} minecraft:stone")
        self.command(f"setblock {hopper} minecraft:hopper[facing=down]")
        self.condition(f"if block {hopper} minecraft:hopper[facing=down]")
        self.sprint(1)
        for slot in range(5):
            item, count = ("iron_ingot", 63) if slot == 0 else ("cobblestone", 64)
            self.command(f"item replace block {hopper} container.{slot} with minecraft:{item} {count}")
            self.slot(slot, item, count, hopper)
        self.slot(15, "iron_ingot", 64)
        self.condition(f"if data block {POS} {{{idle}}}")
        self.command(f"data merge block {POS} {{Side0:2}}")
        for _ in range(20):
            self.sprint(1)
            if self.probe_condition(
                f'if data block {hopper} Items[{{Slot:0b,id:"minecraft:iron_ingot",count:64}}]'
            )[0]:
                break
        else:
            raise AssertionError("Factory output did not transfer into the one available hopper space")
        self.slot(15, "iron_ingot", 63)
        self.slot(16, "gold_ingot", 1)
        self.slot(9, "raw_iron", 1)
        # Depending on block-entity tick order, the factory may have paid
        # its first tick in the same tick as the hopper's extraction.
        paid = [n for n in (0, 1) if self.probe_condition(
            f"if data block {POS} {{LaneProgress2:{n}}}"
        )[0]]
        require(len(paid) == 1, ("Expected zero or one paid tick after extraction", paid))
        n = paid[0]
        self.condition(f"if data block {POS} {{energy:{4000-25*n},LaneReserved2:{3975 if n else 0},LaneProgress3:0,LaneReserved3:0}}")
        self.sprint(159 - n)
        self.slot(15, "iron_ingot", 63)
        self.slot(9, "raw_iron", 1)
        self.condition(f"if data block {POS} {{energy:25,LaneProgress2:159,LaneReserved2:25,LaneProgress3:0,LaneReserved3:0}}")
        self.sprint(1)
        self.sprint(160)
        self.slot(9, "raw_iron", 0)
        self.slot(10, "raw_gold", 0)
        self.slot(15, "iron_ingot", 64)
        self.slot(16, "gold_ingot", 1)
        self.condition(f"if data block {POS} {{energy:0,LaneProgress2:0,LaneReserved2:0,LaneProgress3:0,LaneReserved3:0}}")
        self.slot(0, "iron_ingot", 64, hopper)
        for slot in range(1, 5):
            self.slot(slot, "cobblestone", 64, hopper)
        self.command(f"setblock {hopper} minecraft:air")
        self.command(f"setblock {support} minecraft:air")
        self.results["factory_independent_blocked_lane_restart"] = {
            "transport": "vanilla hopper extraction, not AE2",
            "preexisting_output_transferred": 1,
            "blocked_recipe": "raw_iron", "independent_recipe": "raw_gold",
            "new_outputs": {"iron_ingot": 1, "gold_ingot": 1},
            "energy_debit": 8000, "restarts": 2, "duplicate_check_ticks": 160,
        }

    def factory_mixed_split(self):
        """The last occupied group is selected before the first donor seeds vacancies."""
        observations = []
        for initial, expected in ((8, [(6, 1, 1, 6)]), (2, [(1, 1, 0, 6), (1, 1, 3, 3)])):
            self.factory_fixture(tier="gold")
            self.command(f"data merge block {POS} {{energy:0,AutoSplit:1}}")
            self.command(f"item replace block {POS} container.8 with minecraft:raw_iron {initial}")
            self.command(f"item replace block {POS} container.11 with minecraft:raw_gold 6")
            for counts in expected:
                self.sprint(1)
                for slot, count in enumerate(counts, 8):
                    item = "raw_iron" if slot < (11 if initial == 8 else 10) else "raw_gold"
                    self.slot(slot, item, count)
                self.condition(f"if data block {POS} {{energy:0}}")
                observations.append(counts)
        self.results["factory_mixed_split"] = observations

    def factory_auto_split_safety(self):
        """Port the existing local-world factory safety fixture to dedicated CI."""
        self.factory_fixture()
        self.command(f"data merge block {POS} {{energy:8000,AutoSplit:1}}")
        self.command(f"item replace block {POS} container.9 with minecraft:raw_iron 64")
        self.slot(9, "raw_iron", 64)
        self.sprint(1)
        for slot in (9, 10):
            self.slot(slot, "raw_iron", 32)
        self.sprint(159)
        # Java performs a full split before EACH completing lane, in lane order.
        # 32/32 -> 31/32 -> 32/31 (split) -> 32/30 (second completion).
        # Capture the authoritative state even if the exact expectation fails.
        self.results["factory_auto_split_completion_nbt"] = self.command(f"data get block {POS} Items")
        for slot, count in ((9, 32), (10, 30)):
            self.slot(slot, "raw_iron", count)
            self.slot(slot + 6, "iron_ingot", 1)
        self.condition(f"if data block {POS} {{energy:0,LaneReserved2:0,LaneReserved3:0}}")
        self.sprint(20)
        for slot, count in ((9, 32), (10, 30)):
            self.slot(slot, "raw_iron", count)
            self.slot(slot + 6, "iron_ingot", 1)
        self.condition(f"if data block {POS} {{energy:0,LaneReserved2:0,LaneReserved3:0}}")

        # With only enough FE for one lane, an occupied uneven pair must wait
        # until that lane actually completes, then balance before consumption.
        self.factory_fixture()
        self.command(f"data merge block {POS} {{energy:4000,AutoSplit:1}}")
        for slot, count in ((9, 1), (10, 6)):
            self.command(f"item replace block {POS} container.{slot} with minecraft:raw_iron {count}")
            self.slot(slot, "raw_iron", count)
        self.sprint(159)
        self.slot(9, "raw_iron", 1)
        self.slot(10, "raw_iron", 6)
        self.slot(15, "iron_ingot", 0)
        self.slot(16, "iron_ingot", 0)
        self.sprint(1)
        self.results["factory_auto_split_single_completion_nbt"] = self.command(f"data get block {POS} Items")
        self.slot(9, "raw_iron", 3)
        self.slot(10, "raw_iron", 3)
        self.slot(15, "iron_ingot", 1)
        self.slot(16, "iron_ingot", 0)
        self.condition(f"if data block {POS} {{energy:0,LaneReserved2:0,LaneReserved3:0}}")
        self.sprint(20)
        self.slot(9, "raw_iron", 3)
        self.slot(10, "raw_iron", 3)
        self.slot(15, "iron_ingot", 1)
        self.slot(16, "iron_ingot", 0)

        # Java fillEmptySlots only borrows from stacks with count > 1.
        # A singleton in the later lane must not move into the earlier
        # empty lane, even with Auto Split enabled at recipe completion.
        self.factory_fixture()
        self.command(f"data merge block {POS} {{energy:4000,AutoSplit:1}}")
        self.replace_factory_input(10, "raw_iron")
        self.slot(9, "raw_iron", 0)
        self.sprint(159)
        self.results["factory_auto_split_empty_lane_before_completion_nbt"] = self.command(f"data get block {POS} Items")
        self.slot(9, "raw_iron", 0)
        self.slot(10, "raw_iron", 1)
        self.slot(15, "iron_ingot", 0)
        self.slot(16, "iron_ingot", 0)
        self.condition(f"if data block {POS} {{energy:25,LaneProgress2:0,LaneReserved2:0,LaneProgress3:159,LaneReserved3:25}}")
        self.sprint(1)
        self.results["factory_auto_split_empty_lane_completion_nbt"] = self.command(f"data get block {POS} Items")
        for slot in (9, 10):
            self.slot(slot, "raw_iron", 0)
        self.slot(15, "iron_ingot", 0)
        self.slot(16, "iron_ingot", 1)
        self.condition(f"if data block {POS} {{energy:0,LaneProgress2:0,LaneReserved2:0,LaneProgress3:0,LaneReserved3:0}}")
        self.sprint(20)
        self.slot(15, "iron_ingot", 0)
        self.slot(16, "iron_ingot", 1)
        self.condition(f"if data block {POS} {{energy:0,LaneReserved2:0,LaneReserved3:0}}")
        self.results["factory_auto_split_empty_lane_completion"] = {
            "initial_inputs": [0, 1], "outputs": [0, 1],
            "energy_debit": 4000, "idle_duplicate_check_ticks": 20,
        }

        self.factory_fixture()
        self.command(f"data merge block {POS} {{energy:0,AutoSplit:1}}")
        for slot, count, marker in ((9, 5, 1), (10, 3, 2)):
            self.command(f"item replace block {POS} container.{slot} with "
                         f"minecraft:raw_iron[minecraft:custom_data={{marker:{marker}}}] {count}")
        self.sprint(1)
        for slot, count, marker in ((9, 5, 1), (10, 3, 2)):
            self.slot(slot, "raw_iron", count)
            self.condition(f'if data block {POS} Items[{{Slot:{slot}b}}].components."minecraft:custom_data"{{marker:{marker}}}')

        self.factory_fixture()
        self.command(f"data merge block {POS} {{energy:4000}}")
        self.replace_factory_input(9, "raw_iron")
        self.command(f"item replace block {POS} container.15 with minecraft:iron_ingot 64")
        self.slot(15, "iron_ingot", 64)
        self.sprint(160)
        self.slot(9, "raw_iron", 1)
        self.slot(15, "iron_ingot", 64)
        self.condition(f"if data block {POS} {{energy:4000,LaneProgress2:0,LaneReserved2:0}}")
        self.results["factory_auto_split_safety"] = {
            "input_distribution": [32, 32], "after_two_completions": [32, 30],
            "outputs": 2, "energy_debit": 8000,
            "single_completion": {"before": [1, 6], "after": [3, 3], "outputs": 1, "energy_debit": 4000},
            "idle_duplicate_check_ticks": 20,
            "distinct_components": "retained", "blocked_output_energy": 4000}

    def factory_storage_retry_restart(self):
        """Actual transactional ITEMS I/O into chests, not an AE2 network."""
        source, destination = "3 200 2", "5 200 2"
        self.factory_fixture()
        for pos in (source, destination):
            self.command(f"setblock {pos} minecraft:air")
            self.command(f"setblock {pos} minecraft:chest")
            self.condition(f"if block {pos} minecraft:chest")
        self.sprint(1)
        self.command(f"item replace block {source} container.0 with "
                     "minecraft:raw_iron[minecraft:custom_data={marker:42}] 1")
        self.slot(0, "raw_iron", 1, source)
        for slot in range(27):
            self.command(f"item replace block {destination} container.{slot} with minecraft:cobblestone 64")
            self.slot(slot, "cobblestone", 64, destination)
        self.command(f"data merge block {POS} {{energy:8000,Side4:0,Side5:2,"
                     "AutoInput:1,AutoOutput:1,AutoSplit:0}")
        self.sprint(10)
        self.slot(0, "raw_iron", 1, source)
        self.condition(f"if data block {POS} {{energy:8000,LaneProgress2:0}}")
        self.command(f"data merge block {POS} {{Side4:1}}")
        self.sprint(57)
        self.slot(0, "raw_iron", 0, source)
        self.slot(9, "raw_iron", 1)
        marker = 'Items[{Slot:9b}].components."minecraft:custom_data"{marker:42}'
        fields = "energy:6575,LaneProgress2:57,LaneReserved2:2575,Side4:1,Side5:2,AutoInput:1,AutoOutput:1"
        self.condition(f"if data block {POS} {marker}")
        self.condition(f"if data block {POS} {{{fields}}}")
        self.stop()
        self.start()
        self.condition(f"if data block {POS} {{{fields}}}")
        self.condition(f"if data block {POS} {marker}")
        self.sprint(102)
        self.slot(15, "iron_ingot", 0)
        self.sprint(1)
        self.slot(9, "raw_iron", 0)
        self.slot(15, "iron_ingot", 1)
        self.sprint(200)
        self.slot(15, "iron_ingot", 1)
        self.condition(f"if data block {POS} {{energy:4000,LaneProgress2:0,LaneReserved2:0}}")
        for slot in range(27):
            self.slot(slot, "cobblestone", 64, destination)
        self.stop()
        self.start()
        self.slot(15, "iron_ingot", 1)
        self.command(f"data merge block {POS} {{Side5:0}}")
        self.command(f"item replace block {destination} container.0 with minecraft:air")
        self.slot(0, "iron_ingot", 0, destination)
        self.sprint(10)
        self.slot(15, "iron_ingot", 1)
        self.slot(0, "iron_ingot", 0, destination)
        self.command(f"data merge block {POS} {{Side5:2}}")
        self.sprint(1)
        self.slot(15, "iron_ingot", 0)
        self.slot(0, "iron_ingot", 1, destination)
        self.sprint(200)
        self.slot(0, "iron_ingot", 1, destination)
        for slot in range(1, 27):
            self.slot(slot, "cobblestone", 64, destination)
        self.condition(f'unless data block {POS} Items[{{id:"minecraft:iron_ingot"}}]')
        self.condition(f'unless data block {POS} Items[{{id:"minecraft:raw_iron"}}]')
        self.condition(f'unless data block {source} Items[{{id:"minecraft:raw_iron"}}]')
        self.condition(f"if data block {POS} {{energy:4000,LaneProgress2:0,LaneReserved2:0}}")
        self.results["factory_storage_retry_restart"] = {
            "transport": "vanilla chests, not AE2", "input": 1, "delivered": 1,
            "energy_debit": 4000, "restarts": 2, "retry_ticks": 200,
            "disabled_input_and_output": "blocked", "input_components": "preserved"}



    def factory_redstone_pause_restart(self):
        """Exercise actual neighbour power, preserving paid factory progress."""
        powered = "4 200 3"
        self.command(f"setblock {powered} minecraft:air")
        self.factory_fixture()
        self.command(f"data merge block {POS} {{energy:8000,RedstoneMode:1}}")
        self.replace_factory_input(9, "raw_iron")

        def checkpoint(energy, progress, remaining, mode):
            self.condition(f"if data block {POS} {{energy:{energy},LaneProgress2:{progress},"
                           f"LaneReserved2:{remaining},RedstoneMode:{mode}}}")

        # Requires a signal: no reservation or debit while the neighbour is off.
        self.sprint(40)
        checkpoint(8000, 0, 0, 1)
        self.slot(9, "raw_iron", 1)
        self.slot(15, "iron_ingot", 0)
        self.command(f"setblock {powered} minecraft:redstone_block")
        self.condition(f"if block {powered} minecraft:redstone_block")
        self.sprint(57)
        checkpoint(6575, 57, 2575, 1)

        # Removing real neighbour power pauses the paid operation, including
        # across a server restart; no input or output may change while paused.
        self.command(f"setblock {powered} minecraft:air")
        self.condition(f"if block {powered} minecraft:air")
        self.sprint(200)
        checkpoint(6575, 57, 2575, 1)
        self.slot(9, "raw_iron", 1)
        self.slot(15, "iron_ingot", 0)
        self.stop()
        self.start()
        checkpoint(6575, 57, 2575, 1)
        self.sprint(40)
        checkpoint(6575, 57, 2575, 1)
        self.slot(9, "raw_iron", 1)
        self.slot(15, "iron_ingot", 0)
        self.command(f"setblock {powered} minecraft:redstone_block")
        self.sprint(102)
        checkpoint(4025, 159, 25, 1)
        self.slot(15, "iron_ingot", 0)
        self.sprint(1)
        checkpoint(4000, 0, 0, 1)
        self.slot(9, "raw_iron", 0)
        self.slot(15, "iron_ingot", 1)

        # Invert the control: the same neighbour must now prevent a fresh
        # operation, and removing it must permit exactly one further result.
        self.command(f"data merge block {POS} {{RedstoneMode:2}}")
        self.replace_factory_input(9, "raw_iron")
        self.sprint(200)
        checkpoint(4000, 0, 0, 2)
        self.slot(9, "raw_iron", 1)
        self.slot(15, "iron_ingot", 1)
        self.command(f"setblock {powered} minecraft:air")
        self.sprint(159)
        checkpoint(25, 159, 25, 2)
        self.slot(15, "iron_ingot", 1)
        self.sprint(1)
        self.sprint(200)
        checkpoint(0, 0, 0, 2)
        self.slot(9, "raw_iron", 0)
        self.slot(15, "iron_ingot", 2)
        self.results["factory_redstone_pause_restart"] = {
            "paused_progress": 57, "paused_energy": 6575, "paused_reservation": 2575,
            "unpowered_pause_ticks": 240, "powered_inverted_pause_ticks": 200,
            "restarts": 1, "outputs": 2, "total_energy_debit": 8000}

    def ordinary_redstone_reset_restart(self):
        """Match Java ordinary furnace redstone stop/restart, not factory pause."""
        powered = "4 200 3"
        for mode, disabled, enabled in (
            (1, "minecraft:air", "minecraft:redstone_block"),
            (2, "minecraft:redstone_block", "minecraft:air"),
        ):
            self.command(f"setblock {powered} {disabled}")
            self.seed("iron", count=1)
            self.command(f"item replace block {POS} container.1 with minecraft:coal 2")
            self.command(f"data merge block {POS} {{RedstoneMode:{mode}}}")
            self.sprint(40)
            self.condition(f"if data block {POS} {{CookTime:0,BurnTime:0}}")
            self.slot(1, "coal", 2)
            self.command(f"setblock {powered} {enabled}")
            self.sprint(57)
            self.condition(f"if data block {POS} {{CookTime:57,BurnTime:1224}}")
            self.slot(1, "coal", 1)
            self.slot(2, "iron_ingot", 0)
            self.command(f"setblock {powered} {disabled}")
            self.sprint(1)
            self.condition(f"if data block {POS} {{CookTime:0,BurnTime:0}}")
            self.slot(0, "raw_iron", 1)
            self.slot(1, "coal", 1)
            self.stop()
            self.start()
            self.sprint(40)
            self.condition(f"if data block {POS} {{RedstoneMode:{mode},CookTime:0,BurnTime:0}}")
            self.slot(1, "coal", 1)
            self.slot(2, "iron_ingot", 0)
            self.command(f"setblock {powered} {enabled}")
            self.sprint(159)
            self.condition(f"if data block {POS} {{CookTime:159}}")
            self.slot(2, "iron_ingot", 0)
            self.sprint(1)
            self.slot(0, "raw_iron", 0)
            self.slot(1, "coal", 0)
            self.slot(2, "iron_ingot", 1)
            self.sprint(160)
            self.slot(2, "iron_ingot", 1)
        self.command(f"setblock {powered} minecraft:air")
        self.results["ordinary_redstone_reset_restart"] = {
            "modes": [1, 2], "interrupted_ticks": 57,
            "restart_progress": 0, "fresh_ticks_to_output": 160,
            "coal_consumed_per_case": 2, "outputs_per_case": 1,
            "duplicate_check_ticks": 160, "restarts": 2,
        }

    def ordinary_comparator_signal_restart(self):
        """Actual comparator and dust outputs, independent of direct signal mode."""
        furnace, comparator = "8 210 8", "9 210 8"
        analog_wire, direct_wire = "10 210 8", "8 210 9"
        # Separate both signal paths so comparator dust cannot feed direct dust.
        self.command("fill 7 210 7 11 211 10 minecraft:air")
        self.command("fill 7 209 7 11 209 10 minecraft:stone")
        self.command(f"setblock {furnace} ironfurnaces:iron_furnace")
        self.sprint(1)
        self.command(f"data merge block {furnace} {{RedstoneMode:0,RedstoneValue:0,AutoInput:0,AutoOutput:0}}")
        self.command(f"setblock {comparator} minecraft:comparator[facing=west,mode=compare]")
        for wire in (analog_wire, direct_wire):
            self.command(f"setblock {wire} minecraft:redstone_wire")

        def check(analog, direct, fresh=False):
            self.sprint(8)
            self.condition(f"if block {analog_wire} minecraft:redstone_wire[power={analog}]")
            self.condition(f"if block {direct_wire} minecraft:redstone_wire[power={direct}]")
            if fresh:
                # after_restore only writes the cache on a signal change.
                # A newly placed empty furnace can have absent (implicit zero)
                # cache keys. Still reject any unexpected nonzero cache.
                require((analog, direct) == (0, 0), "Fresh cache must be zero")
                for key in ("LastComparator", "LastSignal"):
                    present, _ = self.probe_condition(f"if data block {furnace} {key}")
                    if present:
                        self.condition(f"if data block {furnace} {{{key}:0}}")
            else:
                self.condition(f"if data block {furnace} {{LastComparator:{analog},LastSignal:{direct}}}")

        check(0, 0, fresh=True)
        # One full ordinary inventory slot yields floor(14/3)+1 = 5.
        # No fuel: inventory fullness changes without any smelting.
        self.command(f"item replace block {furnace} container.0 with minecraft:raw_iron 64")
        check(5, 0)
        self.command(f"data merge block {furnace} {{RedstoneMode:3}}")
        check(5, 5)
        self.command(f"data merge block {furnace} {{RedstoneMode:4,RedstoneValue:3}}")
        check(5, 2)
        self.command(f"item replace block {furnace} container.2 with minecraft:iron_ingot 64")
        check(10, 7)
        self.stop()
        self.start()
        self.slot(0, "raw_iron", 64, furnace)
        self.slot(2, "iron_ingot", 64, furnace)
        self.condition(f"if data block {furnace} {{RedstoneMode:4,RedstoneValue:3}}")
        check(10, 7)
        self.command(f"data merge block {furnace} {{RedstoneValue:15}}")
        check(10, 0)
        self.command(f"item replace block {furnace} container.0 with minecraft:air")
        self.command(f"item replace block {furnace} container.2 with minecraft:air")
        check(0, 0)
        self.results["ordinary_comparator_signal_restart"] = {
            "ordinary_slots": 3, "analog_levels": [0, 5, 10, 0],
            "direct_modes": [0, 3, 4], "threshold": 3,
            "direct_levels": [0, 5, 2, 7, 0], "restarts": 1,
            "observed": "vanilla comparator and separate redstone wire block states",
        }

    def rainbow_coal_final_uses_restart(self):
        """Actual ordinary furnace fuel durability and final-use persistence."""
        self.seed("iron", count=3)
        self.command(f"item replace block {POS} container.1 with ironfurnaces:rainbow_coal[minecraft:damage=5118] 1")
        def remaining_damage(value):
            self.condition(f'if data block {POS} Items[{{Slot:1b,id:"ironfurnaces:rainbow_coal",count:1,components:{{"minecraft:damage":{value}}}}}]')

        # Java Fabric 26.3 consumes one durability point per ignition
        # and removes the fuel on its final use (5120).
        remaining_damage(5118)
        self.sprint(57)
        remaining_damage(5119)
        self.condition(f"if data block {POS} {{CookTime:57,BurnTime:104}}")
        self.slot(2, "iron_ingot", 0)
        self.stop()
        self.start()
        remaining_damage(5119)
        self.condition(f"if data block {POS} {{CookTime:57,BurnTime:104}}")
        self.sprint(103)
        self.slot(2, "iron_ingot", 1)
        self.slot(0, "raw_iron", 2)
        remaining_damage(5119)
        # Final ignition consumes the item, not the already paid burn.
        self.sprint(1)
        self.slot(1, "coal", 0)
        self.condition(f"if data block {POS} {{CookTime:1,BurnTime:160}}")
        self.stop()
        self.start()
        self.slot(1, "coal", 0)
        self.condition(f"if data block {POS} {{CookTime:1,BurnTime:160}}")
        self.sprint(159)
        self.slot(2, "iron_ingot", 2)
        self.slot(0, "raw_iron", 1)
        self.sprint(320)
        self.slot(2, "iron_ingot", 2)
        self.slot(0, "raw_iron", 1)
        self.slot(1, "coal", 0)
        self.condition(f"if data block {POS} {{BurnTime:0,CookTime:0}}")
        self.results["rainbow_coal_final_uses_restart"] = {
            "initial_damage": 5118, "damage_after_first_ignition": 5119,
            "fuel_removed_on_final_ignition": True, "restarts": 2,
            "outputs": 2, "remaining_input": 1, "duplicate_check_ticks": 320,
        }

    def ordinary_tier_batch_restart(self):
        """Stagger all tier recipes to one tick before completion, then restart once.

        The one-tick unobtainium tier has no partial state: save it with its
        input/fuel still waiting, then require completion on the first tick.
        All machines are in the same forced chunk, isolated from other fixtures.
        """
        fixtures = [(tier, ticks, batch, f"{i + 1} 200 10")
                    for i, (tier, ticks, batch) in enumerate(TIERS)]
        for tier, _, _, pos in fixtures:
            self.command(f"setblock {pos} minecraft:air")
            self.command(f"setblock {pos} ironfurnaces:{tier}_furnace")
            self.condition(f"if block {pos} ironfurnaces:{tier}_furnace")
        self.sprint(1)
        elapsed = 0
        longest = max(ticks for _, ticks, _, _ in fixtures)
        for tier, ticks, batch, pos in sorted(fixtures, key=lambda row: -row[1]):
            offset = longest - ticks
            if offset > elapsed:
                self.sprint(offset - elapsed)
                elapsed = offset
            self.command(f"item replace block {pos} container.0 with minecraft:raw_iron {batch}")
            self.command(f"item replace block {pos} container.1 with minecraft:coal 1")
            self.slot(0, "raw_iron", batch, pos)
            self.slot(1, "coal", 1, pos)
        require(elapsed == longest - 1, ("tier staging did not reach pre-completion", elapsed))

        def snapshot():
            result = {}
            for tier, ticks, batch, pos in fixtures:
                self.slot(0, "raw_iron", batch, pos)
                self.slot(1, "coal", int(ticks == 1), pos)
                self.slot(2, "iron_ingot", 0, pos)
                if ticks == 1:
                    result[tier] = {"pending_ticks": 1, "unspent_coal": 1}
                    continue
                values = {key: self.number(
                    f"data get block {pos} {key}",
                    r"has the following block data:\s*(-?\d+)(?:[bBsSlL])?\s*$")
                    for key in ("CookTime", "CookTotal", "BurnTime", "BurnTotal")}
                require(values["CookTime"] == ticks - 1 and values["CookTotal"] == ticks,
                        (tier, "unexpected pre-completion state", values))
                require(0 < values["BurnTime"] <= values["BurnTotal"],
                        (tier, "invalid saved fuel state", values))
                result[tier] = values
            return result

        before = snapshot()
        self.stop()
        self.start()
        require(snapshot() == before, ("tier progress/fuel changed on reload", before))
        self.sprint(1)
        for tier, ticks, batch, pos in fixtures:
            self.slot(0, "raw_iron", 0, pos)
            self.slot(1, "coal", 0, pos)
            self.slot(2, "iron_ingot", batch, pos)
        self.sprint(320)
        for tier, ticks, batch, pos in fixtures:
            self.slot(0, "raw_iron", 0, pos)
            self.slot(2, "iron_ingot", batch, pos)
            self.command(f"setblock {pos} minecraft:air")
        self.results["ordinary_tier_batch_restart"] = {
            "tiers": {tier: {"ticks": ticks, "batch": batch, "saved_state": before[tier]}
                      for tier, ticks, batch, _ in fixtures},
            "restarts": 1, "remaining_ticks_to_output": 1, "duplicate_check_ticks": 320,
        }

    def ordinary_remote_chunk_reload(self):
        """Require a remote chunk to become command-visible unloaded and resume.

        Keep the clock frozen during ticket removal/reacquisition to separate
        streaming from cooking. A server that cannot unload while frozen must
        fail this fixture rather than report a false chunk-eviction pass.
        """
        pos = "4100 200 4100"
        ticket = "4100 4100"

        def await_loaded(expected):
            expression = ("if" if expected else "unless") + " loaded " + pos
            deadline = time.monotonic() + 60
            while time.monotonic() < deadline:
                observed, output = self.probe_condition(expression)
                if observed:
                    return
                time.sleep(.20)
            raise AssertionError(("Remote chunk did not reach requested loaded state",
                                  expected, pos, output))

        self.command(f"forceload add {ticket}")
        await_loaded(True)
        self.command(f"setblock {pos} minecraft:air")
        self.command(f"setblock {pos} ironfurnaces:iron_furnace")
        self.condition(f"if block {pos} ironfurnaces:iron_furnace")
        self.sprint(1)
        self.command(f"item replace block {pos} container.0 with minecraft:raw_iron 1")
        self.command(f"item replace block {pos} container.1 with minecraft:coal 1")
        self.sprint(57)

        def checkpoint():
            self.condition(f"if data block {pos} {{CookTime:57,BurnTime:1224,BurnTotal:1280}}")
            self.slot(0, "raw_iron", 1, pos)
            self.slot(1, "coal", 0, pos)
            self.slot(2, "iron_ingot", 0, pos)

        checkpoint()
        before = self.game_time()
        self.command(f"forceload remove {ticket}")
        await_loaded(False)
        require(self.game_time() == before, "Clock advanced during ticket removal")
        self.sprint(320)
        self.condition(f"unless loaded {pos}")
        before = self.game_time()
        self.command(f"forceload add {ticket}")
        await_loaded(True)
        require(self.game_time() == before, "Clock advanced during ticket reacquisition")
        checkpoint()
        self.sprint(102)
        self.condition(f"if data block {pos} {{CookTime:159,BurnTime:1122}}")
        self.slot(2, "iron_ingot", 0, pos)
        self.sprint(1)
        self.slot(0, "raw_iron", 0, pos)
        self.slot(1, "coal", 0, pos)
        self.slot(2, "iron_ingot", 1, pos)
        self.sprint(320)
        self.slot(2, "iron_ingot", 1, pos)
        self.command(f"setblock {pos} minecraft:air")
        self.command(f"forceload remove {ticket}")
        self.results["ordinary_remote_chunk_reload"] = {
            "position": pos, "saved_cook_ticks": 57, "saved_burn_ticks": 1224,
            "unloaded_ticks": 320, "remaining_cook_ticks": 103,
            "outputs": 1, "duplicate_check_ticks": 320,
            "unload_evidence": "execute unless loaded before and after sprint; "
                               "not independent heap or region-file instrumentation",
        }

    def ordinary_fuel_economy(self):
        """Compare each non-batch tier with the existing local-world coal fixture."""
        tested = []
        for tier, _, batch in TIERS:
            if batch != 1:
                continue
            self.seed(tier, count=9)
            self.sprint(2000)
            self.slot(0, "raw_iron", 1)
            self.slot(1, "coal", 0)
            self.slot(2, "iron_ingot", 8)
            self.condition(f"if data block {POS} {{BurnTime:0}}")
            tested.append(tier)
        self.results["ordinary_fuel_economy"] = {
            "tiers": tested, "outputs_per_coal": 8, "remaining_input": 1}

    def fuel_and_recipe_augments(self):
        """Dedicated recipe and fuel economics; direct slot setup, not a GUI test."""
        for augment, expected in (("speed", 4), ("fuel", 16)):
            self.seed("iron", count=32)
            item = f"ironfurnaces:augment_{augment}"
            self.command(f"item replace block {POS} container.4 with {item} 1")
            self.condition(f'if data block {POS} Items[{{Slot:4b,id:"{item}",count:1}}]')
            self.sprint(4000)
            self.slot(0, "raw_iron", 32 - expected)
            self.slot(1, "coal", 0)
            self.slot(2, "iron_ingot", expected)
            self.condition(f"if data block {POS} {{BurnTime:0}}")
            self.results["fuel_augment_" + augment] = {
                "outputs_per_coal": expected, "remaining_input": 32 - expected}

        for mode, valid, invalid, output, recipe_name in (
            ("smoking", "beef", "raw_iron", "cooked_beef", "cooked_beef_from_smoking"),
            ("blasting", "raw_iron", "beef", "iron_ingot", "iron_ingot_from_blasting_raw_iron"),
        ):
            recipe = json.loads((self.args.resources / "data/minecraft/recipe" /
                                 f"{recipe_name}.json").read_text(encoding="utf-8"))
            require(recipe["type"] == f"minecraft:{mode}", recipe)
            duration = max(1, 160 * recipe["cookingtime"] // 200)
            self.seed("iron", count=1)
            item = f"ironfurnaces:augment_{mode}"
            self.command(f"item replace block {POS} container.3 with {item} 1")
            self.condition(f'if data block {POS} Items[{{Slot:3b,id:"{item}",count:1}}]')
            self.command(f"item replace block {POS} container.0 with minecraft:{invalid} 1")
            self.sprint(200)
            self.slot(0, invalid, 1)
            self.slot(1, "coal", 1)
            self.slot(2, output, 0)
            self.condition(f"if data block {POS} {{BurnTime:0}}")
            self.command(f"item replace block {POS} container.0 with minecraft:{valid} 1")
            self.sprint(duration - 1)
            self.slot(0, valid, 1)
            self.slot(2, output, 0)
            self.sprint(1)
            self.slot(0, valid, 0)
            self.slot(2, output, 1)
            self.results["fuel_recipe_" + mode] = {
                "recipe": recipe_name, "ticks": duration, "wrong_mode": "retained",
                "wrong_mode_fuel": "preserved"}

    def factory_changed_ingredient_reservation(self):
        """Changing components invalidates paid progress; release only unused FE."""
        self.factory_fixture()
        self.command(f"data merge block {POS} {{energy:4000}}")
        self.replace_factory_input(9, "raw_iron")
        self.sprint(57)
        self.condition(f"if data block {POS} {{energy:2575,LaneProgress2:57,LaneReserved2:2575}}")
        self.slot(15, "iron_ingot", 0)
        # Same item ID, different component identity. The old work cannot be
        # applied to the replacement; spent energy must not be refunded.
        self.command(f"item replace block {POS} container.9 with "
                     "minecraft:raw_iron[minecraft:custom_data={marker:73}] 1")
        self.sprint(1)
        self.condition(f"if data block {POS} {{energy:2575,LaneProgress2:0,LaneReserved2:0}}")
        self.slot(9, "raw_iron", 1)
        self.slot(15, "iron_ingot", 0)
        marker = 'Items[{Slot:9b}].components."minecraft:custom_data"{marker:73}'
        self.condition(f"if data block {POS} {marker}")
        self.sprint(200)
        self.condition(f"if data block {POS} {{energy:2575,LaneProgress2:0,LaneReserved2:0}}")
        self.stop()
        self.start()
        self.condition(f"if data block {POS} {{energy:2575,LaneProgress2:0,LaneReserved2:0}}")
        self.condition(f"if data block {POS} {marker}")
        self.slot(15, "iron_ingot", 0)
        # Top up only the spent 1,425 FE. A complete new operation is required.
        self.command(f"data merge block {POS} {{energy:4000}}")
        self.sprint(159)
        self.condition(f"if data block {POS} {{energy:25,LaneProgress2:159,LaneReserved2:25}}")
        self.slot(9, "raw_iron", 1)
        self.slot(15, "iron_ingot", 0)
        self.sprint(1)
        self.sprint(200)
        self.slot(9, "raw_iron", 0)
        self.slot(15, "iron_ingot", 1)
        self.condition(f"if data block {POS} {{energy:0,LaneProgress2:0,LaneReserved2:0}}")
        self.results["factory_changed_ingredient_reservation"] = {
            "initial_paid_ticks": 57, "spent_before_replacement": 1425,
            "unused_reservation_released": 2575, "new_operation_cost": 4000,
            "restarts": 1, "outputs": 1, "transport": "direct server fixture, not AE2"}

    def legacy_recipe_id_migration(self):
        """Inject the old save schema into a real machine, then verify migration."""
        self.seed("iron", count=2)
        self.sprint(160)
        self.slot(2, "iron_ingot", 1)
        self.sprint(40)
        self.slot(0, "raw_iron", 1)
        recipe = "iron_ingot_from_smelting_raw_iron"
        qualified = "minecraft:" + recipe
        self.condition(f'if data block {POS} {{CookTime:40,Recipe:"{qualified}",RecipeIdsVersion:1}}')
        self.condition(f'if data block {POS} RecipesUsed."{qualified}"')
        # Represent the old 0.2 bare recipe ID and an existing qualified
        # counter. The next tick must merge counters, not discard or duplicate.
        self.command(f'data merge block {POS} {{RecipeIdsVersion:0,Recipe:"{recipe}",'
                     f'RecipesUsed:{{"{recipe}":2,"{qualified}":1}}}}')
        self.sprint(1)
        self.condition(f'if data block {POS} {{CookTime:41,Recipe:"{qualified}",RecipeIdsVersion:1,'
                       f'RecipesUsed:{{"{qualified}":3}}}}')
        self.condition(f'unless data block {POS} RecipesUsed."{recipe}"')
        self.stop()
        self.start()
        self.condition(f'if data block {POS} {{CookTime:41,RecipeIdsVersion:1,RecipesUsed:{{"{qualified}":3}}}}')
        self.sprint(118)
        self.slot(2, "iron_ingot", 1)
        self.sprint(1)
        self.slot(0, "raw_iron", 0)
        self.slot(2, "iron_ingot", 2)
        self.sprint(200)
        self.slot(2, "iron_ingot", 2)
        self.condition(f'if data block {POS} {{RecipeIdsVersion:1,RecipesUsed:{{"{qualified}":4}}}}')
        self.condition(f'unless data block {POS} RecipesUsed."{recipe}"')
        self.results["legacy_recipe_id_migration"] = {
            "fixture": "injected legacy NBT, not an original 0.2 world",
            "preserved_progress": 40, "merged_counter": 3,
            "final_counter": 4, "additional_outputs": 1, "restarts": 1}

    def generator_to_factory_restart(self):
        """Actual FE capability transfer from a generator to a factory, with backpressure."""
        generator, factory = POS, "5 200 2"
        for pos, augment in ((generator, "generator"), (factory, "factory")):
            self.command(f"setblock {pos} minecraft:air")
            self.command(f"setblock {pos} ironfurnaces:iron_furnace")
            self.condition(f"if block {pos} ironfurnaces:iron_furnace")
            self.sprint(1)
            item = f"ironfurnaces:augment_{augment}"
            self.command(f"item replace block {pos} container.5 with {item} 1")
            self.condition(f'if data block {pos} Items[{{Slot:5b,id:"{item}",count:1}}]')
            self.sprint(1)
            self.command(f"data merge block {pos} {{Side0:0,Side1:0,Side2:0,Side3:0,Side4:0,Side5:0,AutoSplit:0,AutoInput:0,AutoOutput:0,RedstoneMode:0}}")
        # Start just below capacity to exercise a partial tick. This initial
        # stored energy is injected, but all subsequent FE moves use the engine.
        self.command(f"data merge block {generator} {{energy:79975}}")
        self.command(f"item replace block {generator} container.6 with minecraft:coal 1")
        self.slot(6, "coal", 1, generator)
        self.sprint(1)
        self.slot(6, "coal", 0, generator)
        self.condition(f"if data block {generator} {{energy:80000,GeneratorTotal:32000,GeneratorRemaining:31975}}")
        self.sprint(100)
        self.condition(f"if data block {generator} {{energy:80000,GeneratorRemaining:31975,GenerationRate:0}}")
        self.condition(f"if data block {factory} {{energy:0}}")
        # Seed while the container is initialized. The pinned server rejected
        # /item replace on this second block immediately after frozen startup.
        # Keep the ingredient across the restart instead of relying on that
        # command path; no FE is available to process it yet.
        self.command(f"item replace block {factory} container.9 with minecraft:raw_iron 1")
        self.slot(9, "raw_iron", 1, factory)
        self.stop()
        self.start()
        self.condition(f"if data block {generator} {{energy:80000,GeneratorRemaining:31975}}")
        self.condition(f"if data block {factory} {{energy:0}}")
        for pos, augment in ((generator, "generator"), (factory, "factory")):
            self.condition(f"if block {pos} ironfurnaces:iron_furnace")
            self.condition(f'if data block {pos} Items[{{Slot:5b,id:"ironfurnaces:augment_{augment}",count:1}}]')
        self.slot(9, "raw_iron", 1, factory)
        # Initialize both restored block entities while output is still off.
        self.sprint(1)
        self.condition(f"if data block {generator} {{energy:80000,GeneratorRemaining:31975}}")
        self.condition(f"if data block {factory} {{energy:0,LaneProgress2:0}}")
        self.slot(9, "raw_iron", 1, factory)
        self.slot(15, "iron_ingot", 0, factory)
        # Enable the east output face; the adjacent factory consumes one
        # standard operation and leaves all other transferred energy stored.
        self.command(f"data merge block {generator} {{Side5:2}}")
        self.sprint(1000)
        self.slot(6, "coal", 0, generator)
        self.slot(9, "raw_iron", 0, factory)
        self.slot(15, "iron_ingot", 1, factory)
        self.condition(f"if data block {generator} {{energy:27975,GeneratorRemaining:0}}")
        self.condition(f"if data block {factory} {{energy:80000}}")
        self.sprint(200)
        self.slot(15, "iron_ingot", 1, factory)
        self.condition(f"if data block {generator} {{energy:27975,GeneratorRemaining:0}}")
        self.condition(f"if data block {factory} {{energy:80000}}")
        self.results["generator_to_factory_restart"] = {
            "transport": "native ENERGY capability between two Iron Furnaces, not AE2",
            "initial_injected_fe": 79975, "coal_generated_fe": 32000,
            "full_buffer_remaining_fe": 31975, "full_buffer_pause_ticks": 100,
            "factory_input_saved_across_restart": True,
            "factory_cost_fe": 4000, "generator_final_fe": 27975,
            "factory_final_fe": 80000, "outputs": 1, "restarts": 1}

    def generator_downward_java_mode_contract(self):
        """Compare plain vs factory receiver against the pinned Java energy mode contract.

        Java Fabric 26.3, e1fabfe21abf5b11de1efb2b2f773d5561539d4c,
        BlockIronFurnaceTileBase: factory receives FE; ordinary mode does not.
        Competitor 0.2.26 reports accepting FE in ordinary mode; that is not
        the Java expectation. Seed stored FE only; transfer uses the engine.
        """
        generator, receiver = "8 205 8", "8 204 8"
        for pos in (generator, receiver):
            self.command(f"setblock {pos} minecraft:air")
            self.command(f"setblock {pos} ironfurnaces:iron_furnace")
            self.condition(f"if block {pos} ironfurnaces:iron_furnace")
        self.sprint(1)
        self.command(f"item replace block {generator} container.5 with ironfurnaces:augment_generator 1")
        self.condition(f'if data block {generator} Items[{{Slot:5b,id:"ironfurnaces:augment_generator",count:1}}]')
        self.sprint(1)
        for pos in (generator, receiver):
            self.command(f"data merge block {pos} {{Side0:0,Side1:0,Side2:0,Side3:0,Side4:0,Side5:0,AutoSplit:0,AutoInput:0,AutoOutput:0,RedstoneMode:0,energy:0}}")
        self.command(f"data merge block {generator} {{energy:5000,GeneratorRemaining:0,Side0:2}}")
        self.slot(6, "coal", 0, generator)
        self.slot(5, "air", 0, receiver)
        self.sprint(20)
        self.condition(f"if data block {receiver} {{energy:0}}")
        self.condition(f"if data block {generator} {{energy:5000,GeneratorRemaining:0}}")
        # Pause the output while the receiver changes mode. Seed 50 FE of
        # remaining capacity to test bounded transfer and full rejection.
        self.command(f"data merge block {generator} {{Side0:0}}")
        self.command(f"item replace block {receiver} container.5 with ironfurnaces:augment_factory 1")
        self.condition(f'if data block {receiver} Items[{{Slot:5b,id:"ironfurnaces:augment_factory",count:1}}]')
        self.sprint(1)
        self.command(f"data merge block {receiver} {{energy:79950}}")
        self.command(f"data merge block {generator} {{Side0:2}}")
        self.sprint(20)
        self.condition(f"if data block {receiver} {{energy:80000}}")
        self.condition(f"if data block {generator} {{energy:4950,GeneratorRemaining:0}}")
        self.stop()
        self.start()
        self.sprint(20)
        self.condition(f"if data block {receiver} {{energy:80000}}")
        self.condition(f"if data block {generator} {{energy:4950,GeneratorRemaining:0,Side0:2}}")
        self.results["generator_downward_java_mode_contract"] = {
            "plain_receiver_fe": 0, "generator_after_plain_fe": 5000,
            "factory_initial_fe": 79950, "transferred_fe": 50,
            "factory_final_fe": 80000, "generator_final_fe": 4950,
            "full_receiver_rejected_after_restart": True,
            "transport": "native ENERGY capability, dedicated server",
        }
        for pos in (generator, receiver):
            self.command(f"setblock {pos} minecraft:air")

    def hoppers(self):
        """Use real vanilla hoppers, not direct insertion into the furnace."""
        furnace = "12 202 10"
        top = "12 203 10"
        side = "11 202 10"
        bottom = "12 201 10"
        sink = "12 200 10"
        for pos, block in ((sink, "chest"), (bottom, "hopper[facing=down]"),
                           (furnace, "ironfurnaces:copper_furnace"),
                           (top, "hopper[facing=down]"), (side, "hopper[facing=east]")):
            key = block if ":" in block else "minecraft:" + block
            self.command(f"setblock {pos} {key}")
            self.condition(f"if block {pos} {key}")
        self.sprint(1)
        # All faces disabled initially; then restore the same placement
        # defaults used in smoke.py (top input, bottom output, side fuel).
        self.command(f"data merge block {furnace} {{Side0:0,Side1:0,Side2:0,Side3:0,Side4:0,Side5:0}}")
        self.command(f"item replace block {top} container.0 with minecraft:raw_iron 8")
        self.command(f"item replace block {side} container.0 with minecraft:coal 1")
        self.sprint(40)
        self.slot(0, "raw_iron", 8, top)
        self.slot(0, "coal", 1, side)
        self.slot(0, "raw_iron", 0, furnace)
        self.slot(1, "coal", 0, furnace)
        self.command(f"data merge block {furnace} {{Side0:2,Side1:1,Side2:4,Side3:4,Side4:4,Side5:4}}")
        self.sprint(2000)
        self.slot(0, "iron_ingot", 8, sink)
        self.slot(0, "raw_iron", 0, top)
        self.slot(0, "coal", 0, side)
        self.slot(0, "raw_iron", 0, furnace)
        self.slot(2, "iron_ingot", 0, furnace)
        self.slot(0, "iron_ingot", 0, bottom)
        self.results["sided_hoppers"] = {"disabled_input_retained": True, "delivered": 8}

        # Disable only extraction while allowing another real hopper-fed
        # recipe. A restart must preserve the disabled face and its output.
        self.command(f"data merge block {furnace} {{Side0:0}}")
        self.condition(f"if data block {furnace} {{Side0:0,Side1:1}}")
        self.command(f"item replace block {top} container.0 with minecraft:raw_iron 1")
        self.command(f"item replace block {side} container.0 with minecraft:coal 1")
        self.sprint(400)
        self.slot(0, "raw_iron", 0, top)
        self.slot(0, "raw_iron", 0, furnace)
        self.slot(2, "iron_ingot", 1, furnace)
        self.slot(0, "iron_ingot", 0, bottom)
        self.slot(0, "iron_ingot", 8, sink)
        self.stop()
        self.start()
        self.condition(f"if data block {furnace} {{Side0:0,Side1:1}}")
        self.slot(2, "iron_ingot", 1, furnace)
        self.sprint(40)
        self.slot(2, "iron_ingot", 1, furnace)
        self.slot(0, "iron_ingot", 8, sink)
        self.command(f"data merge block {furnace} {{Side0:2}}")
        self.sprint(80)
        self.slot(2, "iron_ingot", 0, furnace)
        self.slot(0, "iron_ingot", 0, bottom)
        self.slot(0, "iron_ingot", 9, sink)
        self.sprint(160)
        self.slot(0, "iron_ingot", 9, sink)
        self.results["sided_output_restart"] = {
            "disabled_output_retained": 1, "sink_before_enable": 8,
            "sink_after_enable": 9, "duplicate_check_ticks": 160,
        }

    def hopper_fuel_face_remainders(self):
        """Java fuel faces expose empty buckets, not fuel or cooked outputs.

        Seed the three inventory states explicitly; extraction uses real
        vanilla hoppers and the native sided ITEMS handler.
        """
        furnace, bottom, sink = "10 202 12", "10 201 12", "10 200 12"
        # Fresh fixture in the forced chunk; no dropped stacks from the
        # preceding hopper regression can contaminate this inventory.
        for pos, block in ((sink, "minecraft:chest"), (bottom, "minecraft:hopper[facing=down]"),
                           (furnace, "ironfurnaces:copper_furnace")):
            self.command(f"setblock {pos} {block}")
            self.condition(f"if block {pos} {block}")
        self.sprint(1)
        self.command(f"data merge block {furnace} {{Side0:4,Side1:0,Side2:0,Side3:0,Side4:0,Side5:0}}")
        self.command(f"item replace block {furnace} container.2 with minecraft:iron_ingot 1")
        self.command(f"item replace block {furnace} container.1 with minecraft:coal 1")
        self.sprint(40)
        self.slot(1, "coal", 1, furnace)
        self.slot(2, "iron_ingot", 1, furnace)
        self.slot(0, "coal", 0, sink)

        self.command(f"item replace block {furnace} container.1 with minecraft:water_bucket 1")
        self.sprint(40)
        self.slot(1, "water_bucket", 1, furnace)
        self.slot(2, "iron_ingot", 1, furnace)
        self.slot(0, "water_bucket", 0, sink)

        self.command(f"item replace block {furnace} container.1 with minecraft:bucket 1")
        self.sprint(80)
        self.slot(1, "bucket", 0, furnace)
        self.slot(0, "bucket", 0, bottom)
        self.slot(0, "bucket", 1, sink)
        self.slot(2, "iron_ingot", 1, furnace)

        # Switching to combined input/output permits the retained ingot
        # to leave, without extracting a newly seeded fuel stack.
        self.command(f"item replace block {furnace} container.1 with minecraft:coal 1")
        self.command(f"data merge block {furnace} {{Side0:3}}")
        self.sprint(80)
        self.slot(1, "coal", 1, furnace)
        self.slot(2, "iron_ingot", 0, furnace)
        self.slot(0, "bucket", 1, sink)
        self.slot(1, "iron_ingot", 1, sink)
        self.sprint(160)
        self.slot(0, "bucket", 1, sink)
        self.slot(1, "iron_ingot", 1, sink)
        self.results["hopper_fuel_face_remainders"] = {
            "fixture": "seeded inventory, real vanilla hopper extraction",
            "fuel_face_retained": ["coal", "water_bucket", "iron_ingot"],
            "fuel_face_extracted": "empty bucket",
            "combined_face_extracted": "iron_ingot",
            "duplicate_check_ticks": 160,
        }

    def hopper_recipe_filter(self):
        """Real hopper insertion must respect active recipe and fuel filters."""
        furnace, top, side = "8 202 12", "8 203 12", "7 202 12"
        bottom, sink = "8 201 12", "8 200 12"
        for pos, block in (
            (sink, "minecraft:chest"),
            (bottom, "minecraft:hopper[facing=down]"),
            (furnace, "ironfurnaces:copper_furnace"),
            (top, "minecraft:hopper[facing=down]"),
            (side, "minecraft:hopper[facing=east]"),
        ):
            self.command(f"setblock {pos} {block}")
            self.condition(f"if block {pos} {block}")
        self.sprint(1)
        self.command(f"item replace block {furnace} container.3 with ironfurnaces:augment_smoking 1")
        self.condition(f'if data block {furnace} Items[{{Slot:3b,id:"ironfurnaces:augment_smoking",count:1}}]')
        self.command(f"data merge block {furnace} {{Side0:2,Side1:1,Side2:4,Side3:4,Side4:4,Side5:4,AutoInput:0,AutoOutput:0}}")
        self.command(f"item replace block {top} container.0 with minecraft:raw_iron 1")
        self.command(f"item replace block {side} container.0 with minecraft:dirt 1")
        self.sprint(80)
        self.slot(0, "raw_iron", 1, top)
        self.slot(0, "dirt", 1, side)
        self.slot(0, "raw_iron", 0, furnace)
        self.slot(1, "dirt", 0, furnace)
        self.slot(2, "cooked_beef", 0, furnace)
        self.slot(0, "cooked_beef", 0, sink)
        self.command(f"item replace block {top} container.0 with minecraft:beef 1")
        self.command(f"item replace block {side} container.0 with minecraft:coal 1")
        self.sprint(400)
        self.slot(0, "beef", 0, top)
        self.slot(0, "coal", 0, side)
        self.slot(0, "beef", 0, furnace)
        self.slot(2, "cooked_beef", 0, furnace)
        self.slot(0, "cooked_beef", 0, bottom)
        self.slot(0, "cooked_beef", 1, sink)
        self.sprint(160)
        self.slot(0, "cooked_beef", 1, sink)
        self.condition(f"unless data block {sink} Items[{{Slot:1b}}]")
        self.results["hopper_recipe_filter"] = {
            "recipe_mode": "smoking", "rejected_recipe": "raw_iron",
            "rejected_fuel": "dirt", "delivered": "1 cooked_beef",
            "duplicate_check_ticks": 160, "transport": "real vanilla hoppers",
        }

    def hopper_blasting_recipe_filter(self):
        """Blasting must reject food and accept ore through real hoppers."""
        furnace, top, side = "6 202 12", "6 203 12", "5 202 12"
        bottom, sink = "6 201 12", "6 200 12"
        for pos, block in (
            (sink, "minecraft:chest"),
            (bottom, "minecraft:hopper[facing=down]"),
            (furnace, "ironfurnaces:copper_furnace"),
            (top, "minecraft:hopper[facing=down]"),
            (side, "minecraft:hopper[facing=east]"),
        ):
            self.command(f"setblock {pos} {block}")
            self.condition(f"if block {pos} {block}")
        self.sprint(1)
        self.command(f"item replace block {furnace} container.3 with ironfurnaces:augment_blasting 1")
        self.condition(f'if data block {furnace} Items[{{Slot:3b,id:"ironfurnaces:augment_blasting",count:1}}]')
        self.command(f"data merge block {furnace} {{Side0:2,Side1:1,Side2:4,Side3:4,Side4:4,Side5:4,AutoInput:0,AutoOutput:0}}")
        self.command(f"item replace block {top} container.0 with minecraft:beef 1")
        self.command(f"item replace block {side} container.0 with minecraft:dirt 1")
        self.sprint(80)
        self.slot(0, "beef", 1, top)
        self.slot(0, "dirt", 1, side)
        self.slot(0, "beef", 0, furnace)
        self.slot(1, "dirt", 0, furnace)
        self.slot(2, "iron_ingot", 0, furnace)
        self.slot(0, "iron_ingot", 0, sink)
        self.command(f"item replace block {top} container.0 with minecraft:raw_iron 1")
        self.command(f"item replace block {side} container.0 with minecraft:coal 1")
        self.sprint(400)
        self.slot(0, "raw_iron", 0, top)
        self.slot(0, "coal", 0, side)
        self.slot(0, "raw_iron", 0, furnace)
        self.slot(2, "iron_ingot", 0, furnace)
        self.slot(0, "iron_ingot", 0, bottom)
        self.slot(0, "iron_ingot", 1, sink)
        self.sprint(160)
        self.slot(0, "iron_ingot", 1, sink)
        self.condition(f"unless data block {sink} Items[{{Slot:1b}}]")
        self.results["hopper_blasting_recipe_filter"] = {
            "recipe_mode": "blasting", "rejected_recipe": "beef",
            "rejected_fuel": "dirt", "delivered": "1 iron_ingot",
            "duplicate_check_ticks": 160, "transport": "real vanilla hoppers",
        }


    def hopper_wet_sponge_remainder(self):
        """Real hopper-fed lava and wet sponge; retain the water remainder."""
        furnace, top, side = "4 202 12", "4 203 12", "3 202 12"
        bottom, sink = "4 201 12", "4 200 12"
        for pos, block in (
            (sink, "minecraft:chest"),
            (bottom, "minecraft:hopper[facing=down]"),
            (furnace, "ironfurnaces:copper_furnace"),
            (top, "minecraft:hopper[facing=down]"),
            (side, "minecraft:hopper[facing=east]"),
        ):
            self.command(f"setblock {pos} {block}")
            self.condition(f"if block {pos} {block}")
        self.sprint(1)
        # Keep the empty fuel bucket inside until the sponge finishes.
        self.command(f"data merge block {furnace} {{Side0:0,Side1:1,Side2:4,Side3:4,Side4:4,Side5:4,AutoInput:0,AutoOutput:0}}")
        self.command(f"item replace block {top} container.0 with minecraft:wet_sponge 1")
        self.command(f"item replace block {side} container.0 with minecraft:lava_bucket 1")
        self.sprint(400)
        self.slot(0, "wet_sponge", 0, top)
        self.slot(0, "lava_bucket", 0, side)
        self.slot(0, "wet_sponge", 0, furnace)
        self.slot(1, "water_bucket", 1, furnace)
        self.slot(2, "sponge", 1, furnace)
        self.slot(0, "sponge", 0, sink)

        # Restart with the actual recipe-generated water bucket and output.
        self.stop()
        self.start()
        self.condition(f"if data block {furnace} {{Side0:0,Side1:1}}")
        self.slot(1, "water_bucket", 1, furnace)
        self.slot(2, "sponge", 1, furnace)
        # A fuel-only face cannot drain either the filled bucket or output.
        self.command(f"data merge block {furnace} {{Side0:4}}")
        self.sprint(80)
        self.slot(1, "water_bucket", 1, furnace)
        self.slot(2, "sponge", 1, furnace)
        self.slot(0, "sponge", 0, sink)
        self.command(f"data merge block {furnace} {{Side0:3}}")
        self.sprint(80)
        self.slot(1, "water_bucket", 1, furnace)
        self.slot(2, "sponge", 0, furnace)
        self.slot(0, "sponge", 0, bottom)
        self.slot(0, "sponge", 1, sink)
        self.sprint(160)
        self.slot(0, "sponge", 1, sink)
        self.condition(f"unless data block {sink} Items[{{Slot:1b}}]")
        self.slot(1, "water_bucket", 1, furnace)
        self.results["hopper_wet_sponge_remainder"] = {
            "transport": "real vanilla hoppers", "fuel": "lava_bucket",
            "input": "wet_sponge", "retained_remainder": "water_bucket",
            "restarts": 1, "delivered": "1 sponge", "duplicate_check_ticks": 160,
        }


    def hopper_component_identity_restart(self):
        """Distinct item components must not be merged by sided insertion."""
        furnace, top, fuel = "2 202 12", "2 203 12", "1 202 12"
        bottom, sink = "2 201 12", "2 200 12"
        for pos, block in (
            (sink, "minecraft:chest"),
            (bottom, "minecraft:hopper[facing=down]"),
            (furnace, "ironfurnaces:copper_furnace"),
            (top, "minecraft:hopper[facing=down]"),
            (fuel, "minecraft:hopper[facing=east]"),
        ):
            self.command(f"setblock {pos} {block}")
            self.condition(f"if block {pos} {block}")
        self.sprint(1)
        self.command(f"data merge block {furnace} {{Side0:2,Side1:1,Side2:4,Side3:4,Side4:4,Side5:4,AutoInput:0,AutoOutput:0}}")
        # With no fuel, the first item stays in the single recipe slot.
        # The next item has the same ID but a different component payload.
        self.command(f"item replace block {top} container.0 with minecraft:raw_iron[minecraft:custom_data={{marker:81}}] 1")
        self.sprint(40)
        self.slot(0, "raw_iron", 1, furnace)
        self.slot(0, "raw_iron", 0, top)
        self.command(f"item replace block {top} container.0 with minecraft:raw_iron[minecraft:custom_data={{marker:82}}] 1")

        def checkpoint():
            self.slot(0, "raw_iron", 1, furnace)
            self.slot(0, "raw_iron", 1, top)
            self.condition(f'if data block {furnace} Items[{{Slot:0b}}].components."minecraft:custom_data"{{marker:81}}')
            self.condition(f'if data block {top} Items[{{Slot:0b}}].components."minecraft:custom_data"{{marker:82}}')
            self.slot(2, "iron_ingot", 0, furnace)
            self.slot(0, "iron_ingot", 0, sink)

        self.sprint(80)
        checkpoint()
        self.stop()
        self.start()
        checkpoint()
        self.sprint(80)
        checkpoint()

        # Only after both identities survive a save/reopen do we fuel the
        # machine. Both recipe inputs must eventually be consumed once.
        self.command(f"item replace block {fuel} container.0 with minecraft:coal 1")
        self.sprint(600)
        self.slot(0, "raw_iron", 0, top)
        self.slot(0, "raw_iron", 0, furnace)
        self.slot(2, "iron_ingot", 0, furnace)
        self.slot(0, "iron_ingot", 0, bottom)
        self.slot(0, "iron_ingot", 2, sink)
        self.sprint(160)
        self.slot(0, "iron_ingot", 2, sink)
        self.condition(f"unless data block {sink} Items[{{Slot:1b}}]")
        self.results["hopper_component_identity_restart"] = {
            "transport": "real vanilla hoppers", "distinct_input_components": [81, 82],
            "restarts": 1, "delivered": "2 iron_ingot", "duplicate_check_ticks": 160,
        }

    def hopper_output_backpressure_restart(self):
        """Actual hopper/chest backpressure, with output retried after reopen."""
        furnace, top, fuel = "14 202 12", "14 203 12", "13 202 12"
        bottom, sink = "14 201 12", "14 200 12"
        for pos, block in (
            (sink, "minecraft:chest"),
            (bottom, "minecraft:hopper[facing=down]"),
            (furnace, "ironfurnaces:copper_furnace"),
            (top, "minecraft:hopper[facing=down]"),
            (fuel, "minecraft:hopper[facing=east]"),
        ):
            self.command(f"setblock {pos} {block}")
            self.condition(f"if block {pos} {block}")
        self.sprint(1)
        self.command(f"data merge block {furnace} {{Side0:2,Side1:1,Side2:4,Side3:4,Side4:4,Side5:4,AutoInput:0,AutoOutput:0}}")
        for pos, size in ((bottom, 5), (sink, 27)):
            for slot in range(size):
                self.command(f"item replace block {pos} container.{slot} with minecraft:cobblestone 64")
                self.slot(slot, "cobblestone", 64, pos)
        self.command(f"item replace block {top} container.0 with minecraft:raw_iron 2")
        self.command(f"item replace block {fuel} container.0 with minecraft:coal 1")
        self.sprint(600)
        self.slot(0, "raw_iron", 0, top)
        self.slot(0, "raw_iron", 0, furnace)
        self.slot(2, "iron_ingot", 2, furnace)

        def full_transport():
            for pos, size in ((bottom, 5), (sink, 27)):
                for slot in range(size):
                    self.slot(slot, "cobblestone", 64, pos)
            self.slot(2, "iron_ingot", 2, furnace)

        full_transport()
        self.stop()
        self.start()
        full_transport()
        self.sprint(80)
        full_transport()

        # Free one hopper slot but leave the destination full. Both ingots
        # may move into the hopper, but cannot reach the chest yet.
        self.command(f"item replace block {bottom} container.0 with minecraft:air")
        self.sprint(80)
        self.slot(2, "iron_ingot", 0, furnace)
        self.slot(0, "iron_ingot", 2, bottom)
        self.stop()
        self.start()
        self.slot(0, "iron_ingot", 2, bottom)
        self.slot(2, "iron_ingot", 0, furnace)
        # Admit exactly one ingot at a time; do not clear the destination.
        for remaining in (1, 0):
            self.command(f"item replace block {sink} container.0 with minecraft:iron_ingot 63")
            self.sprint(80)
            self.slot(0, "iron_ingot", 64, sink)
            self.slot(0, "iron_ingot", remaining, bottom)
            self.slot(2, "iron_ingot", 0, furnace)
        self.sprint(160)
        self.slot(0, "iron_ingot", 64, sink)
        self.slot(0, "iron_ingot", 0, bottom)
        self.slot(2, "iron_ingot", 0, furnace)
        for pos, size in ((bottom, 5), (sink, 27)):
            for slot in range(1, size):
                self.slot(slot, "cobblestone", 64, pos)
        self.results["hopper_output_backpressure_restart"] = {
            "transport": "real vanilla hoppers and chest, not AE2",
            "retained_in_furnace": 2, "retained_in_hopper": 2,
            "restarts": 2, "delivered": 2, "destination_capacity_per_retry": 1,
            "duplicate_check_ticks": 160,
        }

    def auto_io_chest_backpressure_restart(self):
        """Furnace-owned transactional I/O against real passive chests."""
        furnace, source, fuel, sink = "8 206 8", "8 207 8", "7 206 8", "8 205 8"
        for pos, block in ((furnace, "ironfurnaces:copper_furnace"),
                           (source, "minecraft:chest"), (fuel, "minecraft:chest"),
                           (sink, "minecraft:chest")):
            self.command(f"setblock {pos} {block}")
            self.condition(f"if block {pos} {block}")
        self.sprint(1)
        self.command(f"data merge block {furnace} {{Side0:2,Side1:1,Side2:0,Side3:0,Side4:4,Side5:0,AutoInput:0,AutoOutput:0}}")
        self.command(f"item replace block {source} container.0 with minecraft:raw_iron 2")
        self.command(f"item replace block {source} container.1 with minecraft:dirt 1")
        self.command(f"item replace block {fuel} container.0 with minecraft:coal 1")
        for slot in range(27):
            self.command(f"item replace block {sink} container.{slot} with minecraft:cobblestone 64")
        self.sprint(40)
        self.slot(0, "raw_iron", 2, source)
        self.slot(0, "coal", 1, fuel)
        self.slot(0, "raw_iron", 0, furnace)
        self.command(f"data merge block {furnace} {{AutoInput:1}}")
        self.sprint(600)
        self.slot(0, "raw_iron", 0, source)
        self.slot(1, "dirt", 1, source)
        self.slot(0, "coal", 0, fuel)
        self.slot(2, "iron_ingot", 2, furnace)
        # One unit of destination capacity exists, but AutoOutput is off.
        self.command(f"item replace block {sink} container.0 with minecraft:iron_ingot 63")
        self.sprint(40)
        self.slot(0, "iron_ingot", 63, sink)
        self.slot(2, "iron_ingot", 2, furnace)
        self.stop()
        self.start()
        self.condition(f"if data block {furnace} {{AutoInput:1,AutoOutput:0,Side0:2,Side1:1,Side4:4}}")
        self.slot(2, "iron_ingot", 2, furnace)
        self.slot(0, "iron_ingot", 63, sink)
        self.command(f"data merge block {furnace} {{AutoOutput:1}}")
        self.sprint(40)
        self.slot(0, "iron_ingot", 64, sink)
        self.slot(2, "iron_ingot", 1, furnace)
        self.stop()
        self.start()
        self.condition(f"if data block {furnace} {{AutoInput:1,AutoOutput:1}}")
        self.sprint(80)
        self.slot(2, "iron_ingot", 1, furnace)
        self.slot(0, "iron_ingot", 64, sink)
        self.command(f"item replace block {sink} container.0 with minecraft:iron_ingot 63")
        self.sprint(40)
        self.slot(2, "iron_ingot", 0, furnace)
        self.slot(0, "iron_ingot", 64, sink)
        self.sprint(160)
        self.slot(2, "iron_ingot", 0, furnace)
        self.slot(0, "iron_ingot", 64, sink)
        self.slot(1, "dirt", 1, source)
        for slot in range(1, 27):
            self.slot(slot, "cobblestone", 64, sink)
        self.results["auto_io_chest_backpressure_restart"] = {
            "transport": "furnace AutoInput/AutoOutput and passive chests, not AE2",
            "disabled_input_retained": 2, "invalid_input_retained": 1,
            "disabled_output_retained": 2, "restarts": 2,
            "destination_capacity_per_retry": 1, "delivered": 2,
            "duplicate_check_ticks": 160,
        }

    def generator_recipe_fuel_hopper_restart(self):
        """Real fuel-face transport, food/custom recipe FE, and a paid budget across restart."""
        hopper = "4 201 2"
        results = {}
        # Java food burn = nutrition * 800, then 20 FE per burn unit.
        # A normal apple has nutrition 4; redstone's registered blast recipe
        # yields 10000 FE before the speed augment halves its budget.
        for recipe, efficiency, valid, budget, rate in (
            ("smoking", None, "apple", 64000, 160),
            ("blasting", "speed", "redstone", 5000, 320),
        ):
            self.command(f"setblock {hopper} minecraft:air")
            self.command(f"setblock {POS} minecraft:air")
            self.command(f"setblock {POS} ironfurnaces:gold_furnace")
            self.condition(f"if block {POS} ironfurnaces:gold_furnace")
            self.command(f"setblock {hopper} minecraft:hopper[facing=down]")
            self.condition(f"if block {hopper} minecraft:hopper[facing=down]")
            self.sprint(1)
            for index, augment in ((3, recipe), (5, "generator"), (4, efficiency)):
                if augment is None:
                    continue
                item = f"ironfurnaces:augment_{augment}"
                self.command(f"item replace block {POS} container.{index} with {item} 1")
                self.condition(f'if data block {POS} Items[{{Slot:{index}b,id:"{item}",count:1}}]')
            self.command(f"data merge block {POS} {{Side0:0,Side1:4,Side2:0,Side3:0,Side4:0,Side5:0,AutoInput:0,AutoOutput:0,RedstoneMode:0}}")
            self.sprint(1)
            self.command(f"item replace block {hopper} container.0 with minecraft:coal 1")
            self.sprint(32)
            self.slot(0, "coal", 1, hopper)
            self.slot(6, "coal", 0)
            self.condition(f"if data block {POS} {{energy:0,GeneratorRemaining:0}}")

            # Even a valid fuel must not enter through a disabled face.
            self.command(f"data merge block {POS} {{Side1:0}}")
            self.command(f"item replace block {hopper} container.0 with minecraft:{valid} 1")
            self.slot(0, valid, 1, hopper)
            self.sprint(32)
            self.slot(0, valid, 1, hopper)
            self.slot(6, valid, 0)
            self.condition(f"if data block {POS} {{energy:0,GeneratorRemaining:0}}")
            self.command(f"data merge block {POS} {{Side1:4}}")
            for _ in range(20):
                self.sprint(1)
                if self.probe_condition(
                    f"if data block {POS} {{energy:{rate},GeneratorRemaining:{budget-rate}}}"
                )[0]:
                    break
            else:
                raise AssertionError(("Generator did not ignite transported fuel", recipe))
            self.slot(0, valid, 0, hopper)
            self.slot(6, valid, 0)
            self.condition(f"if data block {POS} {{GeneratorTotal:{budget}}}")
            # Thirteen further ticks produce a nonzero, still incomplete
            # budget in both cases. The final blast tick is deliberately partial.
            self.sprint(13)
            paid = 14 * rate
            self.condition(f"if data block {POS} {{energy:{paid},GeneratorTotal:{budget},GeneratorRemaining:{budget-paid}}}")
            self.stop()
            self.start()
            self.condition(f"if data block {POS} {{energy:{paid},GeneratorTotal:{budget},GeneratorRemaining:{budget-paid},Side1:4}}")
            self.slot(0, valid, 0, hopper)
            self.slot(6, valid, 0)
            ticks_left = (budget - paid + rate - 1) // rate
            if ticks_left > 1:
                self.sprint(ticks_left - 1)
                before_last = paid + (ticks_left - 1) * rate
                self.condition(f"if data block {POS} {{energy:{before_last},GeneratorRemaining:{budget-before_last}}}")
            self.sprint(1)
            self.condition(f"if data block {POS} {{energy:{budget},GeneratorRemaining:0}}")
            self.sprint(160)
            self.condition(f"if data block {POS} {{energy:{budget},GeneratorRemaining:0,GenerationRate:0}}")
            self.slot(0, valid, 0, hopper)
            self.slot(6, valid, 0)
            results[recipe] = {
                "fuel": valid, "efficiency": efficiency, "fuel_items_consumed": 1,
                "total_fe": budget, "rate_fe_per_tick": rate, "paid_fe_at_restart": paid,
                "wrong_fuel_and_disabled_face_rejected": True, "duplicate_check_ticks": 160,
            }
        self.command(f"setblock {hopper} minecraft:air")
        self.results["generator_recipe_fuel_hopper_restart"] = {
            "transport": "real vanilla hopper on configured fuel face", "restarts": 2,
            "cases": results,
        }



    def wireless_bound_receiver_restart(self):
        """Bind a real heater receiver, then preserve one paid wireless cook."""
        heater = "8 200 2"
        for pos, block in ((POS, "ironfurnaces:iron_furnace"),
                           (heater, "ironfurnaces:heater")):
            self.command(f"setblock {pos} minecraft:air")
            self.command(f"setblock {pos} {block}")
            self.condition(f"if block {pos} {block}")
        self.sprint(1)
        self.command(f"data merge block {POS} {{Side0:0,Side1:0,Side2:0,Side3:0,Side4:0,Side5:0,AutoInput:0,AutoOutput:0,RedstoneMode:0}}")
        self.command(f"data merge block {heater} {{energy:1999}}")
        self.command(f"item replace block {heater} container.0 with ironfurnaces:item_heater 1")
        self.sprint(1)

        def receiver(pos, slot):
            self.condition(f'if data block {pos} Items[{{Slot:{slot}b,id:"ironfurnaces:item_heater",count:1}}]')
            self.condition(f'if data block {pos} Items[{{Slot:{slot}b}}].components."minecraft:custom_data"{{HeaterPosX:8,HeaterPosY:200,HeaterPosZ:2}}')

        # Let the actual heater tick bind the item; copy the bound stack
        # through the engine's container command rather than inventing its NBT.
        receiver(heater, 0)
        self.command(f"item replace block {POS} container.1 from block {heater} container.0")
        receiver(POS, 1)
        self.command(f"item replace block {heater} container.0 with minecraft:air")
        self.slot(0, "air", 0, heater)
        self.command(f"item replace block {POS} container.0 with minecraft:raw_iron 2")
        self.slot(0, "raw_iron", 2)
        self.sprint(40)
        self.condition(f"if data block {heater} {{energy:1999}}")
        self.condition(f"if data block {POS} {{CookTime:0,BurnTime:0}}")
        self.slot(2, "iron_ingot", 0)

        # Only the initial FE is injected. The actual native wireless
        # ignition must debit exactly 2000 FE, not consume the receiver.
        self.command(f"data merge block {heater} {{energy:2000}}")
        self.sprint(57)
        self.condition(f"if data block {heater} {{energy:0}}")
        self.condition(f"if data block {POS} {{CookTime:57,BurnTime:104,BurnTotal:160}}")
        receiver(POS, 1)
        self.slot(2, "iron_ingot", 0)
        self.stop()
        self.start()
        self.condition(f"if data block {heater} {{energy:0}}")
        self.condition(f"if data block {POS} {{CookTime:57,BurnTime:104,BurnTotal:160}}")
        receiver(POS, 1)
        self.slot(0, "raw_iron", 2)
        self.sprint(102)
        self.slot(2, "iron_ingot", 0)
        self.sprint(1)
        self.slot(2, "iron_ingot", 1)
        self.slot(0, "raw_iron", 1)
        self.sprint(320)
        self.slot(2, "iron_ingot", 1)
        self.slot(0, "raw_iron", 1)
        self.condition(f"if data block {heater} {{energy:0}}")
        receiver(POS, 1)
        self.slot(0, "air", 0, heater)
        self.results["wireless_bound_receiver_restart"] = {
            "binding": "actual heater tick, command transfer (not player UI)",
            "initial_insufficient_fe": 1999, "paid_fe": 2000,
            "saved_progress_ticks": 57, "restarts": 1, "outputs": 1,
            "receiver_retained": True, "duplicate_check_ticks": 320,
        }

    def run(self):
        self.start()
        for tier, ticks, batch in TIERS:
            self.seed(tier)
            if ticks > 1:
                self.sprint(ticks - 1)
                self.slot(2, "iron_ingot", 0)
            self.sprint(1)
            self.slot(2, "iron_ingot", batch)
            self.slot(0, "raw_iron", 64 - batch)
            self.results[tier] = {"ticks": ticks, "batch": batch}
        self.seed("iron", count=1)
        self.sprint(40)
        self.slot(2, "iron_ingot", 0)
        self.condition(f"if data block {POS} {{CookTime:40}}")
        self.stop()
        self.start()
        self.condition(f"if data block {POS} {{CookTime:40}}")
        self.slot(0, "raw_iron", 1)
        self.sprint(119)
        self.slot(2, "iron_ingot", 0)
        self.sprint(1)
        self.slot(2, "iron_ingot", 1)
        self.slot(0, "raw_iron", 0)
        self.sprint(320)
        self.slot(2, "iron_ingot", 1)
        self.results["restart"] = {"saved_ticks": 40, "result": 1, "duplicate_check_ticks": 320}
        self.hoppers()
        self.hopper_fuel_face_remainders()
        self.hopper_recipe_filter()
        self.hopper_blasting_recipe_filter()
        self.hopper_wet_sponge_remainder()
        self.hopper_component_identity_restart()
        self.hopper_output_backpressure_restart()
        self.auto_io_chest_backpressure_restart()
        self.blocked_and_capacity()
        self.ordinary_mid_cook_backpressure_restart()
        self.recipe_remainders()
        self.factory_tier_batches()
        self.factory_recipe_modes()
        self.factory_reservation_restart()
        self.factory_independent_blocked_lane_restart()
        self.factory_auto_split_safety()
        self.factory_mixed_split()
        self.factory_storage_retry_restart()
        self.factory_redstone_pause_restart()
        self.ordinary_redstone_reset_restart()
        self.ordinary_fuel_economy()
        self.ordinary_tier_batch_restart()
        self.rainbow_coal_final_uses_restart()
        self.ordinary_comparator_signal_restart()
        self.fuel_and_recipe_augments()
        self.factory_changed_ingredient_reservation()
        self.legacy_recipe_id_migration()
        self.generator_to_factory_restart()
        self.generator_downward_java_mode_contract()
        self.generator_recipe_fuel_hopper_restart()
        self.wireless_bound_receiver_restart()
        self.ordinary_remote_chunk_reload()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("engine", "resources", "run-dir"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--offline", action="store_true",
                        help="Use offline mode on the loopback-only test server.")
    parser.add_argument("--accept-eula", action="store_true",
                        help="Only pass if you have accepted the Minecraft EULA.")
    args = parser.parse_args()
    if not args.accept_eula:
        parser.error("Explicit --accept-eula is required; see https://aka.ms/MinecraftEULA")
    for key in ("engine", "resources"):
        setattr(args, key, getattr(args, key).resolve(strict=True))
    args.run_dir = args.run_dir.resolve()
    if args.run_dir.exists() or args.run_dir.is_relative_to(args.resources) or args.run_dir.is_relative_to(args.engine.parent):
        parser.error("Use a fresh run directory outside the resources and exported engine folders")
    for name in ("horizon-resources.json", "facts.json", "block-tags.json", "registries.json", "commands.json"):
        if not (args.resources / name).is_file():
            parser.error("Missing prepared resource: " + name)
    manifest = args.engine.parent / "native-mods.json"
    if not manifest.is_file():
        parser.error("Use the standalone native server export, not the stock engine")
    try:
        provenance = json.loads(manifest.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        parser.error(f"Invalid native export record: {error}")
    if not isinstance(provenance, dict) or provenance.get("horizon") != PIN or provenance.get("target") != "server":
        parser.error(f"Native export must record server target and exact Horizon revision {PIN}")
    with args.engine.open("rb") as binary:
        digest = hashlib.file_digest(binary, "sha256").hexdigest()
    session = Dedicated(args, fixture_client=args.offline)
    result = {"offline": args.offline, "expected_sdk": PIN, "recorded_sdk": provenance["horizon"],
              "recorded_target": provenance["target"], "engine_sha256": digest,
              "native_export_manifest_sha256": hashlib.sha256(manifest.read_bytes()).hexdigest(),
              "classification": "dedicated gameplay, no clients", "cases": session.results}
    try:
        session.run()
        result["status"] = "passed"
    except Exception as error:
        result.update(status="failed", error=str(error))
        raise
    finally:
        try:
            session.stop()
        except Exception as error:
            result.update(status="failed", cleanup_error=str(error))
            raise
        finally:
            (session.root / "results.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
