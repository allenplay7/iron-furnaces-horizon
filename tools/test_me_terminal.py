"""Check manual ME terminal storage of an actual cooked Foundry output across restart."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import time
import uuid
import tomllib
import zipfile

from rendered_loopback_client import LoopbackClient
from smoke import require
from test_dedicated import Dedicated, PIN, POS
from test_hosted_client import provenance, sha256

NAME = "FoundryME"
PREVIEW = "dc7ac7ec89a38b4cff7c3d47c95f1d4882d637e216e174a50a8437be03c4c8c4"


def run(args):
    require(sha256(args.ae2) == PREVIEW, "Expected AE2 preview.6")
    with zipfile.ZipFile(args.ae2) as archive:
        manifest = tomllib.loads(archive.read("horizon-mod.toml").decode())
        require(hashlib.sha512(archive.read("mod.wasm")).hexdigest() == manifest["wasm"]["sha512"],
                "AE2 module checksum mismatch")
    foundry = "0dbe85850bd4881126f32bdadd51b7c096a172a6f7cf344e055fed0f0c046de3"
    for binary in (args.engine, args.client):
        mods = json.loads(binary.with_name("native-mods.json").read_text())["mods"]
        require([(m["id"], m["version"], m["sha256"]) for m in mods]
                == [("ironfurnaces_foundry", "0.3.4", foundry)], "Expected only Foundry 0.3.4")
    provenance(args.client, "client")
    provenance(args.engine, "server")
    s = Dedicated(args, fixture_client=True)
    result = dict(sdk=PIN, client_sha256=sha256(args.client), server_sha256=sha256(args.engine),
                  foundry_source_sha256=foundry, ae2_sha256=PREVIEW, checks=[], status="incomplete")
    mark = result["checks"].append

    def install(directory):
        mods = directory / "horizon-mods"
        mods.mkdir()
        shutil.copyfile(args.ae2, mods / "ae2_horizon.hmod")
        (directory / "horizon-mods.txt").write_text("mod.ae2_horizon:true\n")

    def connect(c):
        install(c.directory)
        s.command("tick unfreeze")
        c.start()
        c.until(lambda state: bool(state.get("server") and state.get("player")))
        s.condition(f"if entity @a[name={NAME}]")
        s.command(f"tp {NAME} 4.5 200 0.5")
        time.sleep(1)

    def open_at(c, x):
        s.command(f"tp {NAME} {x}.5 200 0.5")
        time.sleep(1)
        c.ctl("interact", str(x), "200", "2", "north")
        c.until(lambda state: state.get("screen") not in (None, "", "playing"))
        time.sleep(1)

    def stored(present):
        s.condition('if data block 7 200 2 Items[{Slot:0b,id:"ae2:item_storage_cell_1k",count:1}]')
        lines = s.command("data get block 7 200 2 Items")
        data = next(line for line in lines if "has the following block data:" in line)
        if present:
            require('a: [L; 1L]' in data and 'k: ["minecraft:iron_ingot|0|0|"]' in data, data)
            s.condition(f'unless data entity {NAME} Inventory[{{id:"minecraft:iron_ingot"}}]')
        else:
            require("minecraft:iron_ingot" not in data, data)
            s.condition(f'if data entity {NAME} Inventory[{{id:"minecraft:iron_ingot",count:1}}]')

    def count(c, n):
        for _ in range(25):
            inventory = c.ctl("inventory")
            if inventory.get("counts", {}).get("minecraft:iron_ingot", 0) == n:
                return
            time.sleep(.2)
        raise AssertionError(inventory)

    offline = uuid.UUID(bytes=hashlib.md5(f"OfflinePlayer:{NAME}".encode(), usedforsecurity=False).digest(), version=3)
    (s.world / "whitelist.json").write_text(json.dumps([dict(uuid=str(offline), name=NAME)]))
    install(s.world)
    c = LoopbackClient(args, s, NAME, "-deposit", rendered=True)
    try:
        s.start()
        s.seed("iron", 1)
        s.command("fill 1 199 -2 10 199 5 minecraft:stone")
        for x, block in enumerate(("ironfurnaces:iron_furnace", "ae2:energy_acceptor", "ae2:drive", "ae2:terminal"), 5):
            s.command(f"setblock {x} 200 2 {block}")
            s.condition(f"if block {x} 200 2 {block}")
        s.sprint(2)
        s.command("item replace block 5 200 2 container.5 with ironfurnaces:augment_generator 1")
        s.command("item replace block 7 200 2 container.0 with ae2:item_storage_cell_1k 1")
        s.sprint(2)
        s.command("data merge block 5 200 2 {Side5:2}")
        s.command("item replace block 5 200 2 container.6 with minecraft:coal 1")
        s.sprint(160)
        s.slot(2, "iron_ingot", 1)
        s.condition("if data block 6 200 2 {energy:5920}")
        mark("actual_recipe_and_network_power")
        connect(c)
        count(c, 0)
        open_at(c, 4)
        c.ctl("click-slot", "302", "shift")
        count(c, 1)
        for _ in range(40):
            if s.probe_condition(f"unless data block {POS} Items[{{Slot:2b}}]")[0]:
                break
            time.sleep(.15)
        s.slot(2, "iron_ingot", 0)
        s.condition(f'if data entity {NAME} Inventory[{{id:"minecraft:iron_ingot",count:1}}]')
        mark("player_took_one_ingot")
        c.ctl("close")
        open_at(c, 8)
        slots = [x["slot"] for x in c.ctl("menu")["slots"] if x["slot"] < 36
                 and (x.get("stack") or {}).get("item") == "minecraft:iron_ingot"]
        require(len(slots) == 1, slots)
        c.ctl("click-slot", str(slots[0]), "shift")
        count(c, 0)

        time.sleep(1)
        stored(True)
        mark("shift_click_deposit")
        c.ctl("close")
        c.stop()
        s.stop()
        s.start()
        c = LoopbackClient(args, s, NAME, "-withdraw", rendered=True)
        connect(c)
        count(c, 0)
        stored(True)
        mark("one_ingot_in_drive_and_none_in_player_after_restart")
        open_at(c, 8)
        c.ctl("click-slot", "300", "shift")
        count(c, 1)
        mark("withdraw_after_restart")
        c.ctl("click-slot", "300", "shift")
        time.sleep(1)
        count(c, 1)
        s.slot(2, "iron_ingot", 0)
        stored(False)
        mark("empty_retry_no_duplicate")
        result["status"] = "passed"
    finally:
        try:
            c.stop()
        finally:
            s.stop()
        (s.root / "results.json").write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    for key in ("engine", "client", "ctl", "resources", "run-dir", "ae2"):
        ap.add_argument("--" + key, type=lambda p: Path(p).resolve(), required=True)
    ap.add_argument("--wsl-distro", required=True)
    ap.add_argument("--accept-eula", action="store_true", required=True)
    run(ap.parse_args())
