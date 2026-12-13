"""Exercise player-driven furnace input and output with a rendered offline client.

The server commands arrange a disposable fixture and observe authoritative
inventory state; they do not transfer ingredients or results into the furnace.
A simultaneous headless peer checks that the result belongs only to the actor.
"""
import argparse
import hashlib
import json
from pathlib import Path
import time
import uuid

from smoke import require
from test_dedicated import Dedicated, PIN, POS
from test_hosted_client import LoopbackClient, provenance, sha256

ACTOR = "FurnaceMenuCI"
PEER = "FurnaceMenuPeer"


def run(args):
    provenance(args.engine, "server")
    provenance(args.client, "client")
    require(not args.run_dir.exists(), "Expected a fresh run directory")
    require(not args.run_dir.is_relative_to(args.resources), "Keep resources separate")
    fixture = Dedicated(args, fixture_client=True)
    allowlist = [{"uuid": str(uuid.UUID(bytes=hashlib.md5(
        f"OfflinePlayer:{name}".encode(), usedforsecurity=False
    ).digest(), version=3)), "name": name} for name in (ACTOR, PEER)]
    (fixture.world / "whitelist.json").write_text(json.dumps(allowlist), encoding="utf-8")
    actor = LoopbackClient(args, fixture, ACTOR, "-actor", rendered=True)
    peer = LoopbackClient(args, fixture, PEER, "-peer")
    result = {"sdk": PIN, "server_sha256": sha256(args.engine),
              "client_sha256": sha256(args.client),
              "classification": "rendered offline loopback client menu clicks; headless peer; command fixture setup",
              "checks": []}

    def mark(name):
        result["checks"].append(name)

    def eventually(expression, timeout=30):
        deadline = time.monotonic() + timeout
        last = None
        while time.monotonic() < deadline:
            require(actor.process.poll() is None and peer.process.poll() is None,
                    "A client exited during menu verification")
            ok, last = fixture.probe_condition(expression)
            if ok:
                return
            time.sleep(0.2)
        raise AssertionError((expression, last))

    def inventory_count(client, item, count):
        deadline = time.monotonic() + 20
        last = None
        while time.monotonic() < deadline:
            last = client.ctl("inventory")
            if last.get("counts", {}).get("minecraft:" + item, 0) == count:
                return
            time.sleep(0.2)
        raise AssertionError((client.name, item, count, last))

    try:
        fixture.start()
        fixture.seed("iron", count=1)
        # Reset the seeded ingredients before either player connects.
        fixture.command(f"item replace block {POS} container.0 with minecraft:air")
        fixture.command(f"item replace block {POS} container.1 with minecraft:air")
        fixture.slot(0, "raw_iron", 0)
        fixture.slot(1, "coal", 0)
        fixture.slot(2, "iron_ingot", 0)
        fixture.command("fill 2 199 -1 6 199 5 minecraft:stone")
        fixture.command("tick unfreeze")
        for client in (actor, peer):
            client.start()
            client.until(lambda state: bool(state.get("server") and state.get("player")))
            fixture.condition(f"if entity @a[name={client.name}]")
            fixture.command(f"gamemode survival {client.name}")
            fixture.command(f"clear {client.name}")
        mark("two_clients_joined")
        fixture.command(f"tp {ACTOR} 4.5 200 0.5")
        fixture.command(f"tp {PEER} 6.5 200 4.5")
        fixture.command(f"item replace entity {ACTOR} hotbar.0 with minecraft:raw_iron 1")
        fixture.command(f"item replace entity {ACTOR} hotbar.1 with minecraft:coal 1")
        inventory_count(actor, "raw_iron", 1)
        inventory_count(actor, "coal", 1)
        actor.ctl("interact", "4", "200", "2", "north")
        actor.until(lambda state: state.get("screen") not in (None, "", "playing"))
        result["opened_menu"] = actor.ctl("menu")
        mark("player_opened_menu")
        # Native furnace GUI uses hotbar IDs 0/1 and output ID 302,
        # matching the existing integrated-world menu smoke test.
        actor.ctl("click-slot", "0", "shift")
        eventually(f'if data block {POS} Items[{{Slot:0b,id:"minecraft:raw_iron",count:1}}]')
        inventory_count(actor, "raw_iron", 0)
        mark("player_input_transfer")
        actor.ctl("click-slot", "1", "shift")
        eventually(f"unless items entity {ACTOR} hotbar.1 minecraft:coal")
        inventory_count(actor, "coal", 0)
        eventually(f'if data block {POS} Items[{{Slot:2b,id:"minecraft:iron_ingot",count:1}}]')
        fixture.slot(0, "raw_iron", 0)
        mark("player_fuel_transfer_and_recipe")
        actor.ctl("click-slot", "302", "shift")
        eventually(f"unless data block {POS} Items[{{Slot:2b}}]")
        inventory_count(actor, "iron_ingot", 1)
        inventory_count(peer, "iron_ingot", 0)
        mark("player_result_extraction_and_peer_isolation")
        actor.ctl("close")
        fixture.command("tick freeze")
        fixture.sprint(320)
        fixture.slot(2, "iron_ingot", 0)
        fixture.command("tick unfreeze")
        inventory_count(actor, "iron_ingot", 1)
        inventory_count(peer, "iron_ingot", 0)
        for client in (actor, peer):
            fixture.condition(f"if entity @a[name={client.name}]")
        mark("no_duplicate_after_320_ticks")
        result.update(status="passed", simultaneous_clients=2)
    except Exception as error:
        result.update(status="failed", error=str(error))
        raise
    finally:
        try:
            for client in (peer, actor):
                client.stop()
        finally:
            try:
                fixture.stop()
            finally:
                (args.run_dir / "results.json").write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    for key in ("engine", "client", "ctl", "resources", "run-dir"):
        ap.add_argument("--" + key, type=lambda path: Path(path).resolve(), required=True)
    ap.add_argument("--accept-eula", action="store_true")
    args = ap.parse_args()
    if not args.accept_eula:
        ap.error("The disposable server requires explicit acceptance of the Minecraft EULA.")
    run(args)
