"""Check two simultaneous localized Jade views on an isolated offline server."""
import argparse
import hashlib
import json
from pathlib import Path
import time
import uuid

from rendered_loopback_client import LoopbackClient
from smoke import require
from test_dedicated import Dedicated, PIN, POS
from test_hosted_client import provenance, sha256
from test_jade_factory import BLOCK, ORDER, STAGES, advance
from test_registry_partners import PARTNERS


def install(directory, archive):
    mods = directory / "horizon-mods"
    mods.mkdir()
    (mods / "jade_horizon.hmod").write_bytes(archive)
    (directory / "horizon-mods.txt").write_text("mod.jade_horizon:true\n", encoding="ascii")


def check_log(path):
    log = path.read_text(encoding="utf-8", errors="replace")
    require("wasm mods loaded (1)" in log, path.name)
    for reason in ("refused:", "stopped its group", "Decode(Eof)"):
        require(reason not in log, (path.name, reason))


def checkpoint(s, expected, energy):
    state = ",".join(f"LaneProgress{i}:{v}" for i, v in enumerate(expected))
    s.condition(f"if data block {POS} {{energy:{energy},{state}}}")
    for lane, ticks in enumerate(expected):
        s.slot(7 + lane, "raw_iron", int(ticks > 0))
        s.slot(13 + lane, "iron_ingot", int(ticks == 0))


def run(args):
    require(not args.run_dir.exists() and not args.run_dir.is_relative_to(args.resources),
            "Use a new run directory outside game resources")
    for binary, target in ((args.engine, "server"), (args.client, "client")):
        provenance(binary, target)
        record = json.loads(binary.with_name("native-mods.json").read_bytes())
        require(not record["left_out"] and [(m["id"], m["version"], m["sha256"]) for m in record["mods"]] == [
            ("ironfurnaces_foundry", "0.3.5-dev.10", "d3ae13497d63c364698c06cb61abfc310512857bbaadeb6dbeb4942881687819")
        ], "Expected standalone Foundry dev.10")
    archive = args.partner.read_bytes()
    digest = hashlib.sha256(archive).hexdigest()
    require(digest == PARTNERS["jade-factory"][2], "Wrong Jade archive")
    s = Dedicated(args, fixture_client=True)
    install(s.world, archive)
    players = {"en_us": ("FoundryEN", 0.5, "north"), "fr_fr": ("FoundryFR", 4.5, "south")}
    allowlist = [{"uuid": str(uuid.UUID(bytes=hashlib.md5(
        f"OfflinePlayer:{name}".encode(), usedforsecurity=False
    ).digest(), version=3)), "name": name} for name, _, _ in players.values()]
    (s.world / "whitelist.json").write_text(json.dumps(allowlist), encoding="ascii")
    clients = {}
    frames = {}
    try:
        s.start()
        # Stay in the force-loaded chunk, including the ground under each player.
        s.command("fill 2 199 0 6 199 6 minecraft:stone")
        s.factory_fixture(tier="diamond")
        s.command(f"data merge block {POS} {{energy:24000}}")
        for lane in ORDER:
            s.replace_factory_input(7 + lane, "raw_iron")
            s.sprint(10)
        advance(s, 0)
        checkpoint(s, *STAGES["full"][1:])
        s.stop()
        check_log(s.root / "server-1.log")
        s.start()
        checkpoint(s, *STAGES["full"][1:])
        for lang, (name, z, _) in players.items():
            s.condition(f"if block 4 199 {int(z)} minecraft:stone")
            client = LoopbackClient(args, s, name, "-" + lang, rendered=True)
            clients[lang] = client
            install(client.directory, archive)
            (client.directory / "options.txt").write_text(
                f"lang:{lang}\ntutorialStep:none\nchatVisibility:2\nguiScale:3\n", encoding="ascii")
            client.start()
            client.until(lambda state: bool(state.get("server") and state.get("player")))
            s.condition(f"if entity @a[name={name}]")
            s.command(f"gamemode survival {name}")
            s.command(f"tp {name} 4.5 200 {z}")
        for name, (ticks, expected, energy) in STAGES.items():
            if ticks:
                advance(s, ticks)
            for lang, client in clients.items():
                client.ctl("look-at-block", "4", "200", "2", players[lang][2])
            s.command("tick unfreeze")
            # The second client still has the offline chat warning over Jade on login.
            time.sleep(10 if name == "full" else 3)
            s.command("tick freeze")
            checkpoint(s, expected, energy)
            for lang, client in clients.items():
                client.ctl("wait", "8")
                target = client.ctl("looking-at")
                require(BLOCK in json.dumps(target), target)
                path = s.root / f"jade-{name}-{lang}-3.png"
                client.ctl("screenshot", str(path))
                frames[path.name] = sha256(path)
                s.condition(f"if entity @a[name={client.name}]")
        s.command(f"data merge block {POS} {{RedstoneMode:0}}")
        s.sprint(320)
        checkpoint(s, [0] * 6, 0)
    finally:
        for client in clients.values():
            client.stop()
        s.stop()
    for path in [s.root / "server-2.log", *(c.log for c in clients.values())]:
        check_log(path)
    result = dict(sdk=PIN, partner_sha256=digest, server_sha256=sha256(args.engine),
                  client_sha256=sha256(args.client), screenshots=frames, stages=STAGES,
                  outputs_after_320_extra_ticks=6, restarted_at_full=True, players=list(players))
    (s.root / "results.json").write_text(json.dumps({
        "jade-factory": dict(status="passed", detail=result)}, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("engine", "client", "resources", "ctl", "partner", "run-dir"):
        parser.add_argument("--" + key, type=lambda x: Path(x).resolve(), required=True)
    parser.add_argument("--accept-eula", action="store_true", required=True)
    parser.set_defaults(wsl_distro=None, offscreen=True)
    run(parser.parse_args())
