"""Run the optional three-step upgrade chain with two offline Survival players."""
from collections import Counter
import json
import shutil
import time

from check_native_build import digest
from package_depths import ARCHIVE, DEPTHS, METALS, TIERS
from package_depths_pack import LINK, PROVIDER
from smoke import require


def install(folder, *directories):
    receipt = {}
    for name, mod, checksum in ((PROVIDER, "vastdepths", DEPTHS), (ARCHIVE, "foundry_depths", LINK)):
        source = folder / name
        require(digest(source) == checksum, "Unexpected content package " + name)
        for directory in directories:
            target = directory / "horizon-mods" / name
            require(not target.exists(), name)
            shutil.copyfile(source, target)
            require(digest(target) == checksum, name)
            with (directory / "horizon-mods.txt").open("a", encoding="ascii") as dest:
                dest.write("mod." + mod + ":true\n")
        receipt[mod] = checksum
    return receipt


def verify_offline(world, allowlist):
    properties = (world / "server.properties").read_text(encoding="utf-8")
    settings = dict(line.split("=", 1) for line in properties.splitlines()
                    if "=" in line and not line.startswith("#"))
    required = {"online-mode": "false", "server-ip": "127.0.0.1", "white-list": "true",
                "enable-rcon": "false", "enable-query": "false"}
    require(all(settings.get(key) == value for key, value in required.items()),
            "Unexpected server settings")
    rows = json.loads((world / "whitelist.json").read_bytes())
    require(len(rows) == 2 and {row["name"] for row in rows} == {row["name"] for row in allowlist},
            "Unexpected test players")
    return dict(loopback=True, offline=True, whitelist=True, rcon=False, query=False,
                names=sorted(row["name"] for row in rows))


def progression(server, actor, peer, eventually):
    station = "9 200 2"
    table = "11 200 2"
    checks, frames = {}, {}
    server.command("fill 8 199 -1 12 199 5 minecraft:stone")
    server.command(f"setblock {table} minecraft:crafting_table")
    server.command(f"setblock {station} ironfurnaces:netherite_furnace")
    time.sleep(1)
    server.command(f"item replace block {station} container.0 with minecraft:raw_iron 7")
    saved = f'if data block {station} Items[{{Slot:0b,id:"minecraft:raw_iron",count:7}}]'
    server.condition(saved)

    def inventory(player, expected):
        for _ in range(40):
            counts = player.ctl("inventory")["counts"]
            if counts == expected:
                return
            time.sleep(.15)
        raise AssertionError((player.name, counts, expected))

    def capture(player, key):
        player.ctl("wait", "12")
        path = server.root / (key + ".png")
        player.ctl("screenshot", str(path))
        frames[key] = digest(path)

    for i, (metal, tier) in enumerate(zip(METALS, TIERS)):
        crafter, observer = (actor, peer) if i % 2 == 0 else (peer, actor)
        print("Crafting", metal, crafter.name, flush=True)
        server.command(f"tp {observer.name} 9.5 200 4.5")
        server.command(f"tp {crafter.name} 11.5 200 0.5")
        crafter.ctl("select", "1")
        center = "minecraft:netherite_scrap" if i == 0 else f"vastdepths:{METALS[i-1]}_ingot"
        upgrade = "ironfurnaces:upgrade_" + tier
        target = "ironfurnaces:" + tier + "_furnace"
        grid = [center if j == 4 else f"vastdepths:{metal}_" + ("ingot" if j % 2 else "block")
                for j in range(9)]
        for j, item in enumerate(grid):
            server.command(f"item replace entity {crafter.name} hotbar.{j} with {item}")
        inventory(crafter, dict(Counter(grid)))
        inventory(observer, {})
        time.sleep(1)
        crafter.ctl("interact", *table.split(), "north")
        crafter.until(lambda s: s.get("screen") == "inventory")
        for j in range(9):
            crafter.ctl("click-slot", str(j))
            crafter.ctl("click-slot", str(100 + j))
        capture(crafter, "craft-" + metal)
        crafter.ctl("click-slot", "200")
        crafter.ctl("click-slot", "0")
        crafter.ctl("close")
        inventory(crafter, {upgrade: 1})
        eventually(f'if data entity {crafter.name} Inventory[{{id:"{upgrade}",count:1}}]')
        for item in set(grid):
            server.condition(f'unless data entity {crafter.name} Inventory[{{id:"{item}"}}]')
        server.command(f"tp {crafter.name} 9.5 200 .5")
        time.sleep(1)
        crafter.ctl("interact", *station.split(), "north")
        eventually(f"if block {station} {target}")
        eventually(f'unless data entity {crafter.name} Inventory[{{id:"{upgrade}"}}]')
        inventory(crafter, {})
        inventory(observer, {})
        server.condition(saved)
        for player in (crafter, observer):
            require(player.ctl("block", *station.split())["block"] == target, "Wrong tier on client")
        observer.ctl("interact", *station.split(), "south")
        observer.until(lambda s: s.get("screen") == "inventory")
        capture(observer, "inspect-" + metal)
        slot, = [row["stack"] for row in observer.ctl("menu")["slots"] if row["slot"] == 300]
        require(slot["item"] == "minecraft:raw_iron" and slot["count"] == 7, slot)
        observer.ctl("close")
        observer.until(lambda s: s.get("screen") == "playing")
        server.condition(saved)
        checks[metal] = dict(crafter=crafter.name, observer=observer.name, upgrade=upgrade,
                             block=target, retained_input=7, ingredients=dict(Counter(grid)))
    server.command("tick freeze")
    server.sprint(320)
    server.condition(saved)
    server.condition(f"if block {station} ironfurnaces:unobtainium_furnace")
    for player in (actor, peer):
        inventory(player, {})
        server.condition(f"unless data entity {player.name} Inventory[0]")
    server.command("tick unfreeze")
    return dict(checks=checks, frames=frames, idle_ticks=320)
