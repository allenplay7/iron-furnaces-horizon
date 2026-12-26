"""Dedicated migration regression: legacy, released or preview saves -> Foundry dev.11, dev.14, dev.15, dev.16 or dev.17.

Build each native server export from its corresponding verified archive using
the official signed SDK and matching prepared Minecraft resources for each pin before
calling this harness. Check the exact archive, launcher-recorded source digest,
mod inventory and export pin before starting either server. A launcher record
is not a cryptographic attestation of the executable; retain signed SDK build
receipts separately.
Only a newly created fixture world is copied; never supply a personal save.
No client, JEI or AE2 is exercised. Do not upload worlds or native exports.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import shutil
import time
import zipfile
from types import SimpleNamespace

from check_native_build import digest, game_for_pin, verify
from smoke import TIERS, require
from test_dedicated import Dedicated, POS

# Pin each old archive and publisher project independently of the export under test.
BASELINES = {
    "0.3.2": ("ironfurnaces", "0b14f8acfd97fa2c750e42795249dcc981178ca4",
              "e364bb5a7ab071dfad3356c03f3ece1ee7e86cf806df2fe4b977b75852858c21"),
    "0.3.3": ("ironfurnaces_foundry", "f1bb66f353cf67f2aa4665293fc75c8d91186fc7",
              "b396d519fbdb179133b48d03af39038ffae31bb91588469bae9327ac75719ad0"),
    "0.3.4": ("ironfurnaces_foundry", "7ec3f5b46c2cd06bff377e8080bffef3e7edff19",
              "93f2a1abbf2695c84f9ddd043efd0ba15fd0bb7967b7398112502c8895d4a85c"),
    "0.3.5-dev.5": ("ironfurnaces_foundry", "c666da0ce8ba97d5542e9d321d40f9df10455e29",
                    "32ce06a0108184e4ea88db43c037f71ca66fe23e33a19aa3da93847caf4581ce"),
    "0.3.5-dev.6": ("ironfurnaces_foundry", "c666da0ce8ba97d5542e9d321d40f9df10455e29",
                    "9385cdb3405404e0a470375417122993633ab158c888f48224d2dec94487e25c"),
    "0.3.5-dev.7": ("ironfurnaces_foundry", "c666da0ce8ba97d5542e9d321d40f9df10455e29",
                    "0370d0e343f6fe909ea7b9f8a65fb52d4a76ecc756bdf3f54c30c87b23334ee4"),
    "0.3.5-dev.8": ("ironfurnaces_foundry", "c666da0ce8ba97d5542e9d321d40f9df10455e29",
                    "52ef849ffe596683be35d5eacc0262ef111badf6d237c7c4c5962ef6c0e7badf"),
    "0.3.5-dev.9": ("ironfurnaces_foundry", "c666da0ce8ba97d5542e9d321d40f9df10455e29",
                    "45465226d7f2c9fb441991e396aaf4cf575431c0f73028167dfdab2daa75804a"),
    "0.3.5-dev.10": ("ironfurnaces_foundry", "c666da0ce8ba97d5542e9d321d40f9df10455e29",
                     "4afaa6a617f84daca393276f3db3bc508994d3dffdd5a0d39d247c78cb29e4b0"),
}
NEW_PIN = "c666da0ce8ba97d5542e9d321d40f9df10455e29"
NEW_PACKAGE = "d016331583e21164d651d05cc8cc3c64d0ddb24187caee4061445bfe429b8fa3"
TARGETS = {
    "0.3.5-dev.11": NEW_PACKAGE,
    "0.3.5-dev.14": "b1f8f6956705684e17d00e135cf6ed930e2dbbf599b04070e159825db39a9850",
}
TARGET_PINS = {key: NEW_PIN for key in TARGETS}
TARGETS["0.3.5-dev.15"] = "1cd33ac0a8872fd64c697471338d7bfb4dc73ba941e2218c0147332a5670ef4c"
TARGET_PINS["0.3.5-dev.15"] = "fe2aeab55844548807f4d4569ef6d4eae54906b1"
TARGETS["0.3.5-dev.16"] = "c5508282f212ab1241a062a53fec468518cf1a1edcd2d163497f511990e72c7b"
TARGET_PINS["0.3.5-dev.16"] = "4d72ee15124290ff73153c4e6ae696e730b69484"
TARGETS["0.3.5-dev.17"] = "a8d485fece603b6dd84ad7178635334fc93a521b1b4dd1b55ac002f2ff57ba62"
TARGET_PINS["0.3.5-dev.17"] = "0342a42bd8279d6d5ba4b06ef6f3271b797f5667"
LATER_BASELINES = {
    "0.3.5-dev.16": TARGETS["0.3.5-dev.16"],
    "0.3.5-dev.15": TARGETS["0.3.5-dev.15"],
    "0.3.5-dev.14": TARGETS["0.3.5-dev.14"],
    "0.3.5-dev.11": NEW_PACKAGE,
    "0.3.5-dev.12": "6d475136c4650d751bddf1ca7ea27a886133a7372a939ad7dd6710927cf31d98",
    "0.3.5-dev.13": "03136c069438c063e07a2d6edcfcf27c292e139f9d3083931e20ecc42bf3c482",
}
for version, archive in LATER_BASELINES.items():
    BASELINES[version] = ("ironfurnaces_foundry", TARGET_PINS.get(version, NEW_PIN), archive)
REHEARSAL_PACKAGE = "f04f297d62a363c61c55404bd2b9ba62256b2cf10f41384006b31f8e6fc58d1b"
BRIDGE_PACKAGE = "08422a64ba1c9236bdd3228536db07d7793e8c10ef3653194aaf3f942dc09017"
ORDINARY = "10 200 2"
WET_SPONGE = "12 200 2"
BLOCKED = "11 200 2"
RAINBOW = "13 200 2"
DESTINATION = "5 200 2"
REMOTE = "4100 200 4100"
REMOTE_TICKET = "4100 4100"
RESOURCES = ("horizon-resources.json", "facts.json", "block-tags.json",
             "registries.json", "commands.json")


def provenance(engine, resources, package, pin, expected, version, project="ironfurnaces_foundry"):
    manifest = engine.parent / "native-mods.json"
    record = json.loads(manifest.read_text(encoding="utf-8"))
    build = verify(engine.parent, package, pin, "server", version, project=project)
    require(build["package_sha256"] == expected, ("wrong package archive", package.name))
    resource_digests = {}
    for name in RESOURCES:
        require((resources / name).is_file() and (resources / name).stat().st_size > 0,
                ("missing prepared input", name))
        resource_digests[name] = digest(resources / name)
    metadata = json.loads((resources / "horizon-resources.json").read_bytes())
    require(metadata.get("minecraft") == game_for_pin(pin),
            ("Wrong prepared Minecraft resources for SDK", pin))
    return {"project": project, "sdk": pin, "package_sha256": expected, "version": version,
            "recorded_mod_source_sha256": build["source_sha256"],
            "libraries": build["libraries"], "base": record["base"],
            "mixins": record["horizon_mixins"], "route": record["route"],
            "engine_sha256": digest(engine),
            "native_export_manifest_sha256": digest(manifest),
            "prepared_resource_sha256": resource_digests}


def world_snapshot(world):
    require(world.is_dir() and not world.is_symlink(), "missing fixture world")
    result = {}
    for path in sorted(world.rglob("*")):
        require(not path.is_symlink(), ("unexpected symlink in fixture", path.name))
        if path.is_file():
            result[path.relative_to(world).as_posix()] = digest(path)
        else:
            require(path.is_dir(), ("unexpected non-regular world entry", path.name))
    require("level.dat" in result, "missing saved level.dat")
    return result


def snapshot_digest(snapshot):
    encoded = json.dumps(snapshot, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def backup_and_restore(original, snapshot, archive, destination):
    # The only allowed paths come from the freshly stopped, local fixture.
    with zipfile.ZipFile(archive, "x", compression=zipfile.ZIP_DEFLATED) as backup:
        for name in snapshot:
            backup.write(original / name, name)
    restore_fixture(archive, snapshot, destination)
    require(world_snapshot(original) == snapshot, "original changed during backup")
    return digest(archive)


def restore_fixture(archive, snapshot, destination):
    # snapshot keys are always produced by world_snapshot on our local fixture.
    with zipfile.ZipFile(archive) as backup:
        require(sorted(backup.namelist()) == sorted(snapshot), "backup inventory differs")
        destination.mkdir(exist_ok=False)
        for name in snapshot:
            path = destination / name
            path.parent.mkdir(parents=True, exist_ok=True)
            with backup.open(name) as source, path.open("xb") as output:
                shutil.copyfileobj(source, output)
    require(world_snapshot(destination) == snapshot, "restored world differs from stopped original")


def check_pending(s, progress, energy, burn):
    check_power(s, progress)
    s.condition(f"if block {POS} ironfurnaces:iron_furnace")
    s.condition(f"if block {ORDINARY} ironfurnaces:iron_furnace")
    s.condition(f"if data block {POS} {{energy:{energy},LaneProgress2:{progress},LaneReserved2:{energy},AutoSplit:0,AutoInput:0,AutoOutput:1,Side5:2}}")
    s.condition(f'if data block {POS} Items[{{Slot:5b,id:"ironfurnaces:augment_factory",count:1}}]')
    s.condition(f"if data block {ORDINARY} {{CookTime:{progress},CookTotal:160,BurnTime:{burn},BurnTotal:1280,Side0:2,Side1:1,Side2:4,AutoInput:0,AutoOutput:0}}")
    for pos, slot, output in ((POS, 9, 15), (ORDINARY, 0, 2)):
        s.slot(slot, "raw_iron", 1, pos)
        s.slot(output, "iron_ingot", 0, pos)
        s.condition(f'if data block {pos} Items[{{Slot:{slot}b}}].components."minecraft:custom_data"{{migration_marker:334}}')
    s.slot(1, "coal", 0, ORDINARY)
    check_destination(s, delivered=False)


def remote_loaded(s, expected):
    # Like the existing dedicated remote-chunk fixture, require command-visible
    # loading/eviction rather than assuming that removing a ticket unloads it.
    before = s.game_time()
    s.command(f"forceload {'add' if expected else 'remove'} {REMOTE_TICKET}")
    expression = ("if" if expected else "unless") + " loaded " + REMOTE
    deadline = time.monotonic() + 60
    while time.monotonic() < deadline:
        observed, output = s.probe_condition(expression)
        if observed:
            require(s.game_time() == before, "Clock advanced during remote ticket change")
            return
        time.sleep(.20)
    raise AssertionError(("Remote migration chunk did not reach requested state", expected, output))


def check_remote_pending(s, progress, burn):
    s.condition(f"if block {REMOTE} ironfurnaces:iron_furnace")
    s.condition(f"if data block {REMOTE} {{CookTime:{progress},CookTotal:160,BurnTime:{burn},BurnTotal:1280}}")
    s.slot(0, "raw_gold", 1, REMOTE)
    s.slot(1, "coal", 0, REMOTE)
    s.slot(2, "gold_ingot", 0, REMOTE)
    s.condition(f'if data block {REMOTE} Items[{{Slot:0b}}].components."minecraft:custom_data"{{migration_marker:335}}')


def check_wet_pending(s, progress, burn):
    """Observe the real vanilla lava-fuel remainder, not a fabricated NBT bucket."""
    s.condition(f"if block {WET_SPONGE} ironfurnaces:iron_furnace")
    s.condition(f"if data block {WET_SPONGE} {{CookTime:{progress},CookTotal:160,BurnTime:{burn},AutoInput:0,AutoOutput:0}}")
    s.slot(0, "wet_sponge", 1, WET_SPONGE)
    s.slot(1, "bucket", 1, WET_SPONGE)
    s.slot(2, "sponge", 0, WET_SPONGE)


def check_wet_completed(s):
    s.slot(0, "wet_sponge", 0, WET_SPONGE)
    s.slot(1, "water_bucket", 1, WET_SPONGE)
    s.slot(2, "sponge", 1, WET_SPONGE)


def check_component_blocked(s):
    """A same-item output with incompatible components must not consume fuel."""
    s.condition(f"if block {BLOCKED} ironfurnaces:iron_furnace")
    s.condition(f"if data block {BLOCKED} {{AutoInput:0,AutoOutput:0,CookTime:0,BurnTime:0}}")
    s.slot(0, "raw_iron", 1, BLOCKED)
    s.slot(1, "coal", 1, BLOCKED)
    s.slot(2, "iron_ingot", 1, BLOCKED)
    s.condition(f'if data block {BLOCKED} Items[{{Slot:2b}}].components."minecraft:custom_data"{{migration_blocker:336}}')


def finish_component_blocked(s):
    check_component_blocked(s)
    # Remove the original, command-seeded blocker, not the input or fuel.
    s.command(f"item replace block {BLOCKED} container.2 with minecraft:air")
    s.slot(2, "iron_ingot", 0, BLOCKED)
    s.sprint(159)
    s.condition(f"if data block {BLOCKED} {{CookTime:159,CookTotal:160}}")
    s.slot(0, "raw_iron", 1, BLOCKED)
    s.slot(1, "coal", 0, BLOCKED)
    s.slot(2, "iron_ingot", 0, BLOCKED)
    s.sprint(1)

    def completed_blocked():
        s.slot(0, "raw_iron", 0, BLOCKED)
        s.slot(1, "coal", 0, BLOCKED)
        s.slot(2, "iron_ingot", 1, BLOCKED)
        s.condition(f'unless data block {BLOCKED} Items[{{Slot:2b}}].components."minecraft:custom_data"{{migration_blocker:336}}')

    completed_blocked()
    s.stop()
    s.start()
    completed_blocked()
    s.sprint(320)
    completed_blocked()


def check_rainbow(s, *, progress, burn, inputs, outputs, damage):
    """Observe durability and paid burn through a real old-release save."""
    s.condition(f"if block {RAINBOW} ironfurnaces:iron_furnace")
    s.condition(f"if data block {RAINBOW} {{CookTime:{progress},BurnTime:{burn},AutoInput:0,AutoOutput:0}}")
    s.slot(0, "raw_iron", inputs, RAINBOW)
    s.slot(2, "iron_ingot", outputs, RAINBOW)
    if damage is None:
        s.slot(1, "coal", 0, RAINBOW)
    else:
        s.condition(f'if data block {RAINBOW} Items[{{Slot:1b,id:"ironfurnaces:rainbow_coal",count:1,components:{{"minecraft:damage":{damage}}}}}]')


def tier_fixtures():
    # Same forced chunk as the existing fixtures, but a separate row.
    return [(tier, ticks, batch, f"{i + 1} 200 10")
            for i, (tier, ticks, batch) in enumerate(TIERS)]


def stage_idle_tiers(s):
    """Store real recipe inputs without fuel on every tier in the old world."""
    for tier, _, _, pos in tier_fixtures():
        s.command(f"setblock {pos} ironfurnaces:{tier}_furnace")
        s.condition(f"if block {pos} ironfurnaces:{tier}_furnace")
    s.sprint(1)
    for _, _, batch, pos in tier_fixtures():
        s.command(f"data merge block {pos} {{AutoInput:0,AutoOutput:0}}")
        s.command(f"item replace block {pos} container.0 with minecraft:raw_iron {batch}")
    check_idle_tiers(s)


def check_idle_tiers(s):
    for tier, _, batch, pos in tier_fixtures():
        s.condition(f"if block {pos} ironfurnaces:{tier}_furnace")
        s.condition(f"if data block {pos} {{AutoInput:0,AutoOutput:0}}")
        s.slot(0, "raw_iron", batch, pos)
        s.slot(1, "coal", 0, pos)
        s.slot(2, "iron_ingot", 0, pos)


def finish_migrated_tiers(s):
    """Stagger fuel insertion so all migrated tiers complete on one tick."""
    check_idle_tiers(s)
    fixtures = tier_fixtures()
    longest = max(ticks for _, ticks, _, _ in fixtures)
    elapsed = 0
    for tier, ticks, batch, pos in sorted(fixtures, key=lambda row: -row[1]):
        offset = longest - ticks
        if offset > elapsed:
            s.sprint(offset - elapsed)
            elapsed = offset
        s.command(f"item replace block {pos} container.1 with minecraft:coal 1")
        s.slot(1, "coal", 1, pos)
    require(elapsed == longest - 1, "tier staging did not reach completion boundary")
    for tier, ticks, batch, pos in fixtures:
        s.condition(f"if block {pos} ironfurnaces:{tier}_furnace")
        s.slot(0, "raw_iron", batch, pos)
        s.slot(1, "coal", int(ticks == 1), pos)
        s.slot(2, "iron_ingot", 0, pos)
        if ticks > 1:
            s.condition(f"if data block {pos} {{CookTime:{ticks - 1},CookTotal:{ticks}}}")
    s.sprint(1)
    check_completed_tiers(s)
    s.stop()
    s.start()
    check_completed_tiers(s)
    s.sprint(320)
    check_completed_tiers(s)
    return {tier: {"cook_ticks": ticks, "output_count": batch}
            for tier, ticks, batch, _ in fixtures}


def check_completed_tiers(s):
    for tier, _, batch, pos in tier_fixtures():
        s.condition(f"if block {pos} ironfurnaces:{tier}_furnace")
        s.slot(0, "raw_iron", 0, pos)
        s.slot(1, "coal", 0, pos)
        s.slot(2, "iron_ingot", batch, pos)


HEATER = "8 200 2"
WIRELESS = "9 200 2"
GENERATOR = "3 200 6"
REDSTONE = "4 200 6"
AUTO = "9 200 6"
SOURCE = "8 200 6"


def stage_power(s):
    for pos in (WIRELESS, GENERATOR, REDSTONE, AUTO):
        s.command(f"setblock {pos} ironfurnaces:iron_furnace")
    s.command(f"setblock {SOURCE} minecraft:chest")
    s.command(f"setblock {HEATER} ironfurnaces:heater")
    s.sprint(1)
    s.command(f"item replace block {HEATER} container.0 with ironfurnaces:item_heater 1")
    s.command(f"item replace block {GENERATOR} container.5 with ironfurnaces:augment_generator 1")
    s.sprint(1)
    s.command(f"data merge block {GENERATOR} {{energy:79975,Side0:0,Side1:0,Side2:0,Side3:0,Side4:0,Side5:0}}")
    s.command(f"item replace block {GENERATOR} container.6 with minecraft:coal 1")
    s.command(f"item replace block {WIRELESS} container.1 from block {HEATER} container.0")
    s.command(f"item replace block {HEATER} container.0 with minecraft:air")
    s.command(f"data merge block {HEATER} {{energy:2000}}")
    s.command(f"item replace block {WIRELESS} container.0 with minecraft:raw_iron 2")
    s.command(f"data merge block {WIRELESS} {{Side4:0,AutoInput:0,AutoOutput:0}}")
    # A disabled west face must not pull before the upgrade, even with
    # automatic input enabled. The copied world will enable just that face.
    s.command(f"data merge block {AUTO} {{Side4:0,AutoInput:1,AutoOutput:0}}")
    s.command(f"item replace block {SOURCE} container.0 with minecraft:raw_iron 1")
    s.command(f"item replace block {AUTO} container.1 with minecraft:coal 1")
    s.command(f"data merge block {REDSTONE} {{RedstoneMode:1,Side4:0,AutoInput:0,AutoOutput:0}}")
    s.command(f"item replace block {REDSTONE} container.0 with minecraft:raw_gold 1")
    s.command(f"item replace block {REDSTONE} container.1 with minecraft:coal 1")


def check_power(s, progress=None):
    s.condition(f"if data block {AUTO} {{Side4:0,AutoInput:1,AutoOutput:0}}")
    s.slot(0, "raw_iron", 1, SOURCE)
    s.slot(0, "raw_iron", 0, AUTO)
    s.slot(1, "coal", 1, AUTO)
    s.slot(2, "iron_ingot", 0, AUTO)
    s.condition(f"if data block {GENERATOR} {{energy:80000,GeneratorTotal:32000,GeneratorRemaining:31975}}")
    s.condition(f'if data block {GENERATOR} Items[{{Slot:5b,id:"ironfurnaces:augment_generator",count:1}}]')
    s.slot(6, "coal", 0, GENERATOR)
    s.condition(f"if data block {HEATER} {{energy:0}}")
    s.slot(0, "air", 0, HEATER)
    s.condition(f'if data block {WIRELESS} Items[{{Slot:1b,id:"ironfurnaces:item_heater",count:1}}].components."minecraft:custom_data"{{HeaterPosX:8,HeaterPosY:200,HeaterPosZ:2}}')
    s.condition(f"if data block {REDSTONE} {{RedstoneMode:1,CookTime:0,BurnTime:0}}")
    s.slot(0, "raw_gold", 1, REDSTONE)
    s.slot(1, "coal", 1, REDSTONE)
    s.slot(2, "gold_ingot", 0, REDSTONE)
    if progress is not None:
        s.condition(f"if data block {WIRELESS} {{CookTime:{progress},BurnTime:{161-progress}}}")
    done = int(progress is None)
    s.slot(0, "raw_iron", 2 - done, WIRELESS)
    s.slot(2, "iron_ingot", done, WIRELESS)


def stage(s):
    s.start()
    s.factory_fixture()
    s.command(f"setblock {DESTINATION} minecraft:chest")
    s.condition(f"if block {DESTINATION} minecraft:chest")
    s.command(f"setblock {ORDINARY} ironfurnaces:iron_furnace")
    s.condition(f"if block {ORDINARY} ironfurnaces:iron_furnace")
    s.command(f"setblock {WET_SPONGE} ironfurnaces:iron_furnace")
    s.condition(f"if block {WET_SPONGE} ironfurnaces:iron_furnace")
    s.command(f"setblock {BLOCKED} ironfurnaces:iron_furnace")
    s.condition(f"if block {BLOCKED} ironfurnaces:iron_furnace")
    s.command(f"setblock {RAINBOW} ironfurnaces:iron_furnace")
    s.condition(f"if block {RAINBOW} ironfurnaces:iron_furnace")
    remote_loaded(s, True)
    s.command(f"setblock {REMOTE} ironfurnaces:iron_furnace")
    s.condition(f"if block {REMOTE} ironfurnaces:iron_furnace")
    s.sprint(1)
    s.command(f"data merge block {ORDINARY} {{Side0:2,Side1:1,Side2:4,AutoInput:0,AutoOutput:0}}")
    for slot in range(27):
        s.command(f"item replace block {DESTINATION} container.{slot} with minecraft:cobblestone 64")
    check_destination(s, delivered=False)
    stage_idle_tiers(s)
    stage_power(s)
    s.command(f"data merge block {POS} {{energy:4000,Side5:2,AutoOutput:1}}")
    for pos, slot in ((POS, 9), (ORDINARY, 0)):
        s.command(f"item replace block {pos} container.{slot} with minecraft:raw_iron[minecraft:custom_data={{migration_marker:334}}] 1")
    s.command(f"item replace block {ORDINARY} container.1 with minecraft:coal 1")
    s.command(f"data merge block {REMOTE} {{AutoInput:0,AutoOutput:0}}")
    s.command(f"item replace block {REMOTE} container.0 with minecraft:raw_gold[minecraft:custom_data={{migration_marker:335}}] 1")
    s.command(f"item replace block {REMOTE} container.1 with minecraft:coal 1")
    s.command(f"data merge block {WET_SPONGE} {{AutoInput:0,AutoOutput:0}}")
    s.command(f"item replace block {WET_SPONGE} container.0 with minecraft:wet_sponge 1")
    s.command(f"item replace block {WET_SPONGE} container.1 with minecraft:lava_bucket 1")
    s.slot(0, "wet_sponge", 1, WET_SPONGE)
    s.slot(1, "lava_bucket", 1, WET_SPONGE)
    s.command(f"data merge block {BLOCKED} {{AutoInput:0,AutoOutput:0}}")
    s.command(f"item replace block {BLOCKED} container.0 with minecraft:raw_iron 1")
    s.command(f"item replace block {BLOCKED} container.1 with minecraft:coal 1")
    s.command(f"item replace block {BLOCKED} container.2 with minecraft:iron_ingot[minecraft:custom_data={{migration_blocker:336}}] 1")
    s.command(f"data merge block {RAINBOW} {{AutoInput:0,AutoOutput:0}}")
    s.command(f"item replace block {RAINBOW} container.0 with minecraft:raw_iron 3")
    s.command(f"item replace block {RAINBOW} container.1 with ironfurnaces:rainbow_coal[minecraft:damage=5118] 1")
    # Java consumes one durability point per ignition; final use removes fuel.
    # Reuse the established dedicated regression's exact burn boundaries.
    check_rainbow(s, progress=0, burn=0, inputs=3, outputs=0, damage=5118)
    s.sprint(57)
    check_rainbow(s, progress=57, burn=104, inputs=3, outputs=0, damage=5119)
    check_pending(s, 57, 2575, 1224)
    check_remote_pending(s, 57, 1224)
    wet_burn = s.number(f"data get block {WET_SPONGE} BurnTime",
                        r"has the following block data: (-?\d+)")
    require(wet_burn > 103, ("insufficient remaining lava burn", wet_burn))
    check_wet_pending(s, 57, wet_burn)
    check_idle_tiers(s)
    check_component_blocked(s)
    return wet_burn


def check_destination(s, *, delivered):
    s.condition(f"if block {DESTINATION} minecraft:chest")
    s.slot(0, "iron_ingot" if delivered else "cobblestone", 1 if delivered else 64, DESTINATION)
    for slot in range(1, 27):
        s.slot(slot, "cobblestone", 64, DESTINATION)


def completed(s, *, delivered=False):
    check_power(s)
    s.slot(9, "raw_iron", 0)
    s.slot(15, "iron_ingot", 0 if delivered else 1)
    check_destination(s, delivered=delivered)
    s.slot(0, "raw_iron", 0, ORDINARY)
    s.slot(2, "iron_ingot", 1, ORDINARY)
    s.condition(f"if data block {POS} {{energy:0,LaneProgress2:0,LaneReserved2:0,Side5:2,AutoOutput:1}}")
    check_wet_completed(s)
    if delivered:
        s.condition(f'unless data block {POS} Items[{{id:"minecraft:iron_ingot"}}]')


def label_baseline(receipt):
    """Keep the staging and restart descriptions accurate for non-release inputs."""
    if receipt.get("exact_old_release") is False:
        label = "retargeted source"
    elif "-dev." in receipt["old"]["version"]:
        label = "local preview"
    else:
        return
    for key in ("classification", "failed_phase"):
        if key in receipt:
            receipt[key] = receipt[key].replace("old-release", label)
    receipt["checkpoints"] = [c.replace("old-release", label) for c in receipt["checkpoints"]]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("old-engine", "old-resources", "old-package",
                "new-engine", "new-resources", "new-package", "run-dir"):
        parser.add_argument("--" + key, type=Path, required=True)
    parser.add_argument("--accept-eula", action="store_true")
    parser.add_argument("--from-version", choices=BASELINES, required=True)
    parser.add_argument("--to-version", choices=TARGETS, default="0.3.5-dev.11")
    parser.add_argument("--legacy-rehearsal", action="store_true",
                        help="0.3.2 with only the SDK pin retargeted to November 22")
    parser.add_argument("--bridge-engine", type=Path)
    parser.add_argument("--bridge-package", type=Path)
    args = parser.parse_args()
    if (bool(args.bridge_engine) != bool(args.bridge_package)
            or (args.bridge_engine and args.from_version != "0.3.2")):
        parser.error("The migration bridge requires both bridge paths and a 0.3.2 baseline")
    if args.from_version in LATER_BASELINES:
        if int(args.to_version.split(".")[-1]) <= int(args.from_version.split(".")[-1]):
            parser.error("Choose a newer Foundry preview than the baseline")
    if args.from_version == "0.3.2" and args.to_version in ("0.3.5-dev.15", "0.3.5-dev.16", "0.3.5-dev.17"):
        parser.error("The 0.3.2 bridge requires a 26.3 intermediate save")
    project, old_pin, old_package = BASELINES[args.from_version]
    if args.legacy_rehearsal:
        if args.from_version != "0.3.2":
            parser.error("The legacy rehearsal applies only to the old ironfurnaces project")
        from stage_legacy_rehearsal import TEST
        old_pin = TEST
        old_package = REHEARSAL_PACKAGE
    if not args.accept_eula:
        parser.error("Explicit --accept-eula required; see https://aka.ms/MinecraftEULA")
    for key in ("old_engine", "old_resources", "old_package",
                "new_engine", "new_resources", "new_package"):
        setattr(args, key, getattr(args, key).resolve(strict=True))
    root = args.run_dir.resolve()
    if root.exists() or any(root.is_relative_to(p) for p in (
            args.old_engine.parent, args.new_engine.parent,
            args.old_resources, args.new_resources)):
        parser.error("Choose a fresh scratch directory outside both exports and resource trees")
    receipt = {
        "classification": "dedicated gameplay, copied disposable old-release save, no clients",
        "old": provenance(args.old_engine, args.old_resources, args.old_package, old_pin, old_package, args.from_version, project),
        "new": provenance(args.new_engine, args.new_resources, args.new_package, TARGET_PINS[args.to_version],
                          TARGETS[args.to_version], args.to_version),
        "export_package_binding": "archive, launcher source and native library digests checked",
        "offline_loopback": True,
    }
    if args.from_version == "0.3.2":
        receipt["exact_old_release"] = not args.legacy_rehearsal
    if args.legacy_rehearsal:
        receipt.update(classification="project-ID rehearsal, 0.3.2 source on November 22 SDK, copied disposable save",
                       original_package_sha256=BASELINES["0.3.2"][2],
                       original_sdk=BASELINES["0.3.2"][1])
    if args.bridge_engine:
        from stage_legacy_bridge import BRIDGE_VERSION
        args.bridge_engine = args.bridge_engine.resolve(strict=True)
        require(not root.is_relative_to(args.bridge_engine.parent), "Keep the export separate")
        receipt["bridge"] = provenance(
            args.bridge_engine, args.new_resources, args.bridge_package, NEW_PIN,
            BRIDGE_PACKAGE, BRIDGE_VERSION)
    root.mkdir(parents=True, exist_ok=False)
    receipt["checkpoints"] = []
    phase = "old-release staging"
    try:
        old = Dedicated(SimpleNamespace(engine=args.old_engine, resources=args.old_resources,
                                         run_dir=root / "old"), fixture_client=True)
        try:
            wet_burn = stage(old)
            receipt["wet_sponge_saved_burn_ticks"] = wet_burn
            receipt["checkpoints"].append("old-release staged at 57 paid ticks")
            old.stop()
            old_config = old.world / "config" / (project + ".json")
            custom_rate = bool(args.bridge_engine) or args.from_version in LATER_BASELINES
            if custom_rate:
                config = old_config
                settings = json.loads(config.read_text(encoding="utf-8"))
                settings["furnaces"]["silver_furnace"]["generation"] = 137
                config.write_text(json.dumps(settings, indent=2), encoding="utf-8")
            phase = "old-release same-version restart control"
            old.start()
            check_pending(old, 57, 2575, 1224)
            check_wet_pending(old, 57, wet_burn)
            remote_loaded(old, True)
            check_remote_pending(old, 57, 1224)
            check_idle_tiers(old)
            check_component_blocked(old)
            check_rainbow(old, progress=57, burn=104, inputs=3, outputs=0, damage=5119)
            receipt["checkpoints"].append("old-release restart preserved pending state")
        finally:
            old.stop()
        phase = "stopped fixture snapshot and copy"
        original = old.world / "world"
        before = world_snapshot(original)
        require(old_config.is_file() and not old_config.is_symlink(), "Missing original furnace settings")
        config_digest = digest(old_config)
        receipt["original_config_sha256"] = config_digest
        new = Dedicated(SimpleNamespace(engine=args.new_engine, resources=args.new_resources,
                                         run_dir=root / "new"), fixture_client=True)
        copied = new.world / "world"
        backup = root / "stopped-world.zip"
        backup_hash = backup_and_restore(original, before, backup, copied)
        receipt["checkpoints"].append("restored ZIP matches every stopped world file")
        phase = "copy stopped settings alongside the restored world"
        new_config = new.world / "config/ironfurnaces_foundry.json"
        new_config.parent.mkdir(exist_ok=True)
        with old_config.open("rb") as source, new_config.open("xb") as output:
            shutil.copyfileobj(source, output)
        require(digest(new_config) == config_digest, "configuration copy differs")
        if args.bridge_engine:
            phase = "one-time server migration hook"
            new.args.engine = args.bridge_engine
            try:
                new.start()
                check_pending(new, 57, 2575, 1224)
                check_wet_pending(new, 57, wet_burn)
                check_idle_tiers(new)
                check_component_blocked(new)
                check_rainbow(new, progress=57, burn=104, inputs=3, outputs=0, damage=5119)
            finally:
                new.stop()
            new.args.engine = args.new_engine
            receipt["checkpoints"].append("bridge preserved frozen state and saved once before removing it")
        try:
            phase = "candidate first load of old-release save"
            new.start()
            check_pending(new, 57, 2575, 1224)
            check_wet_pending(new, 57, wet_burn)
            remote_loaded(new, True)
            check_remote_pending(new, 57, 1224)
            check_idle_tiers(new)
            check_component_blocked(new)
            check_rainbow(new, progress=57, burn=104, inputs=3, outputs=0, damage=5119)
            receipt["checkpoints"].append("candidate first load preserved pending state, including remote gold recipe")
            phase = "candidate remote pending chunk eviction"
            remote_loaded(new, False)
            receipt["checkpoints"].append("remote pending chunk became command-visible unloaded")
            phase = "candidate completion boundary"
            new.sprint(102)
            check_pending(new, 159, 25, 1122)
            check_wet_pending(new, 159, wet_burn - 102)
            check_rainbow(new, progress=159, burn=2, inputs=3, outputs=0, damage=5119)
            new.sprint(1)
            completed(new)
            check_rainbow(new, progress=0, burn=1, inputs=2, outputs=1, damage=5119)
            new.condition(f"unless loaded {REMOTE}")
            receipt["checkpoints"].append("three local recipes completed at 160 total paid ticks, including wet sponge and water bucket, while remote stayed unloaded")
            phase = "candidate blocked-output restart and final Rainbow Coal ignition"
            # Advance one tick into the final paid burn before restarting.
            # The entire retry interval is still exactly 320 ticks, so the
            # remote chunk and existing backpressure assertions are unchanged.
            new.sprint(1)
            check_rainbow(new, progress=1, burn=160, inputs=2, outputs=1, damage=None)
            new.stop()
            new.start()
            completed(new)
            check_rainbow(new, progress=1, burn=160, inputs=2, outputs=1, damage=None)
            new.sprint(158)
            check_rainbow(new, progress=159, burn=2, inputs=2, outputs=1, damage=None)
            new.sprint(1)
            new.sprint(160)
            completed(new)
            check_rainbow(new, progress=0, burn=0, inputs=1, outputs=2, damage=None)
            receipt["checkpoints"].append("Rainbow Coal durability survived migration; final ignition removed fuel, paid burn survived restart and exactly two outputs remained")
            new.condition(f"unless loaded {REMOTE}")
            check_component_blocked(new)
            receipt["checkpoints"].append("full destination and component-blocked ordinary furnace preserved through restart and 320 retry ticks; remote still unloaded")
            phase = "candidate disabled output and delivery"
            # A full destination survived both the upgrade and candidate restart.
            # Free capacity only after temporarily disabling the output face.
            new.command(f"data merge block {POS} {{Side5:0}}")
            new.command(f"item replace block {DESTINATION} container.0 with minecraft:air")
            new.slot(0, "iron_ingot", 0, DESTINATION)
            new.sprint(10)
            new.slot(15, "iron_ingot", 1)
            new.slot(0, "iron_ingot", 0, DESTINATION)
            new.command(f"data merge block {POS} {{Side5:2}}")
            new.sprint(1)
            completed(new, delivered=True)
            receipt["checkpoints"].append("one output delivered after enabling face")
            phase = "candidate post-delivery restart and duplicate guard"
            new.stop()
            new.start()
            completed(new, delivered=True)
            new.sprint(320)
            completed(new, delivered=True)
            new.condition(f"unless loaded {REMOTE}")
            phase = "candidate remote migrated recipe reload and completion"
            remote_loaded(new, True)
            check_remote_pending(new, 57, 1224)
            new.sprint(102)
            check_remote_pending(new, 159, 1122)
            new.sprint(1)
            new.slot(0, "raw_gold", 0, REMOTE)
            new.slot(2, "gold_ingot", 1, REMOTE)
            new.sprint(320)
            new.slot(2, "gold_ingot", 1, REMOTE)
            completed(new, delivered=True)
            check_rainbow(new, progress=0, burn=0, inputs=1, outputs=2, damage=None)
            receipt["checkpoints"].append("remote migrated recipe retained 57 ticks across eviction and two restarts, then completed exactly once; exhausted Rainbow Coal did not produce a third output")
            phase = "all migrated tier identity, recipe timing and output conservation"
            receipt["migrated_tiers"] = finish_migrated_tiers(new)
            receipt["checkpoints"].append("all 13 migrated tiers completed at their exact tick boundaries and retained outputs through restart and 320 ticks")
            phase = "migrated component-blocked ordinary furnace unblocked"
            finish_component_blocked(new)
            check_power(new)
            receipt["checkpoints"].append("component-blocked furnace retained original input, fuel and marked output until cleared; one fresh 160-tick recipe and no duplicate after restart and 320 ticks")
            phase = "migrated automatic input"
            new.command(f"data merge block {AUTO} {{Side4:1}}")
            new.sprint(159)
            new.slot(0, "raw_iron", 0, SOURCE)
            new.slot(0, "raw_iron", 1, AUTO)
            new.slot(1, "coal", 0, AUTO)
            new.slot(2, "iron_ingot", 0, AUTO)
            new.condition(f"if data block {AUTO} {{CookTime:159,AutoInput:1,Side4:1}}")
            new.sprint(1)
            new.slot(2, "iron_ingot", 1, AUTO)
            new.sprint(320)
            new.slot(0, "raw_iron", 0, SOURCE)
            new.slot(0, "raw_iron", 0, AUTO)
            new.slot(2, "iron_ingot", 1, AUTO)
            receipt["checkpoints"].append("saved Auto Input waited for west face, pulled once and cooked one ingot")
            if custom_rate:
                phase = "copied furnace configuration in the ordinary build"
                pos = "14 204 2"
                new.command(f"setblock {pos} ironfurnaces:silver_furnace")
                new.sprint(1)
                new.command(f"item replace block {pos} container.5 with ironfurnaces:augment_generator 1")
                # Entering generator mode ejects inventory from the previous mode.
                new.sprint(1)
                new.condition(f'if data block {pos} {{AugmentMachine:"ironfurnaces:augment_generator"}}')
                new.command(f"item replace block {pos} container.6 with minecraft:coal 1")
                new.slot(6, "coal", 1, pos)
                new.sprint(1)
                new.slot(6, "coal", 0, pos)
                new.condition(f"if data block {pos} {{energy:137,GenerationRate:137,GeneratorRemaining:31863}}")
                receipt["checkpoints"].append("copied settings applied 137 FE/t in the ordinary build")
                receipt["verified_silver_generation"] = 137
            if args.bridge_engine:
                receipt.update(legacy_config_sha256=config_digest, bridge_starts=1)
        finally:
            new.stop()
        phase = "original fixture integrity"
        require(digest(old_config) == config_digest, "original config changed")
        receipt["converted_config_sha256"] = digest(new_config)
        require(world_snapshot(original) == before, "original fixture save was modified")
        receipt["checkpoints"].append("original stopped fixture remained byte-identical")
        require(digest(backup) == backup_hash, "backup changed during migration")
        receipt.update(status="passed", saved_progress_ticks=57, saved_reserved_fe=2575,
                       backup_sha256=backup_hash, backup_unchanged=True,
                       converted_snapshot_sha256=snapshot_digest(world_snapshot(copied)),
                       total_factory_debit_fe=4000, remaining_ticks_to_output=103,
                       ordinary_outputs=1, factory_outputs=1, duplicate_check_ticks=320,
                       wet_sponge_outputs=1, wet_sponge_water_buckets=1,
                       wet_sponge_lava_buckets_consumed=1, wet_sponge_resume_ticks=103,
                       generator_stored_fe=80000, generator_remaining_fe=31975,
                       wireless_debit_fe=2000, wireless_outputs=1, redstone_coal_retained=1,
                       copied_files=len(before), old_save_unchanged=True,
                       original_snapshot_sha256=snapshot_digest(before),
                       old_same_version_restarts=old.generation - 1,
                       candidate_restarts=new.generation - 1 - int(bool(args.bridge_engine)),
                       auto_input_outputs=1, auto_input_guard_ticks=320, full_sink_retry_ticks=320,
                       rainbow_initial_damage=5118, rainbow_saved_damage=5119,
                       rainbow_saved_progress_ticks=57, rainbow_saved_burn_ticks=104,
                       rainbow_final_ignition_restart=True, rainbow_outputs=2,
                       rainbow_remaining_input=1, rainbow_duplicate_check_ticks_at_least=320,
                       migrated_tier_restarts=1, migrated_tier_duplicate_check_ticks=320,
                       component_blocked_restarts=1, component_blocked_cook_ticks=160,
                       component_blocked_duplicate_check_ticks=320,
                       component_blocked_new_outputs=1, component_blocked_coal_consumed=1,
                       disabled_output_ticks=10, factory_delivered_to_chest=1,
                       post_delivery_duplicate_check_ticks=320,
                       remote_saved_progress_ticks=57, remote_unloaded_sprint_ticks=754,
                       remote_restarts_while_unloaded=2, remote_gold_outputs=1,
                       remote_duplicate_check_ticks=320,
                       remote_unload_evidence="command-visible unloaded, not independent heap instrumentation",
                       transport="vanilla chest, not AE2")
    except BaseException as error:
        receipt.update(status="failed", failed_phase=phase,
                       error_type=type(error).__name__, error=str(error))
        raise
    finally:
        label_baseline(receipt)
        (root / "results.json").write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
