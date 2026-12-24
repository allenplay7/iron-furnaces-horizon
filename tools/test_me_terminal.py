"""Check manual ME terminal storage of an actual cooked Foundry output across restart."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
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
from test_ae2_processing_return import AE2_DIRECT_SHA, ProcessingServer, check_wasm_log

NAME = "FoundryME"
PREVIEW = "dc7ac7ec89a38b4cff7c3d47c95f1d4882d637e216e174a50a8437be03c4c8c4"


def finish(server, client, peer, wasm_clients, result):
    """Stop both clients before the server and include late failures in the receipt."""
    try:
        with ExitStack() as cleanup:
            cleanup.callback(server.stop)
            cleanup.callback(client.stop)
            if peer:
                cleanup.callback(peer.stop)
        for session in wasm_clients:
            check_wasm_log(session.log.read_text(encoding="utf-8", errors="replace").splitlines())
        if result.get("pack_sha256") and result["status"] == "passed":
            from ae2_depths15 import check_sessions
            check_sessions(server, result)
            if "outage" in result:
                from ae2_depths15 import check_view
                for stage in ("online", "offline", "restored"):
                    check_view(result["network_view"][stage], stage != "offline")
        if wasm_clients:
            result["wasm_client_sessions"] = len(wasm_clients)
    except Exception:
        result["status"] = "failed"
        raise
    finally:
        (server.root / "results.json").write_text(json.dumps(result, indent=2) + "\n")


def run(args):
    timing_package = getattr(args, "ae2_timing_package", None)
    stock_package = getattr(args, "stock_package", None)
    depths = getattr(args, "depths15_pack", None)
    trio15 = depths or getattr(args, "trio15_native", None)
    if trio15:
        from trio15_pins import VERSION, PIN as TRIO_PIN
        if depths:
            import ae2_depths15
            check_build = ae2_depths15.check_build
        else:
            from build_trio15 import check_build
        require(PIN == TRIO_PIN, "Select the dev.15 SDK")
        foundry_archive = None if depths else trio15 / f"ironfurnaces_foundry-{VERSION}.hmod"
        for target, engine in (("client", args.client), ("server", args.engine)):
            hashes, trio = check_build(trio15, engine, foundry_archive, target)
        package_hash = hashes["ae2_horizon"]
        args.native_pair = True
    elif stock_package:
        from package_stock_terminal import STOCK_ARCHIVE
        from package_ae2_timing import verify_libraries
        from test_jei_handbook import STOCK, HINTS, NOTICE_PAIR, PAGES, SWAPS, NAMES, REOPEN, paired_sources
        from package_ae2_names import ARCHIVE as NAMES_ARCHIVE
        from package_ae2_reopen import ARCHIVE as REOPEN_ARCHIVE
        from package_ae2_swaps import ARCHIVE as SWAPS_ARCHIVE
        from package_ae2_hints import ARCHIVE as HINTS_ARCHIVE
        package_hash = sha256(stock_package)
        trio = paired_sources(json.loads(args.client.with_name("native-mods.json").read_bytes()),
                              allow_timing=True)
        allowed = {STOCK_ARCHIVE: (STOCK,), HINTS_ARCHIVE: (HINTS, NOTICE_PAIR, PAGES),
                   SWAPS_ARCHIVE: (SWAPS,), NAMES_ARCHIVE: (NAMES,), REOPEN_ARCHIVE: (REOPEN,)}
        require(trio in allowed.get(package_hash, ()), "Unexpected AE2 stock archive")
        for binary in (args.client, args.engine):
            record = json.loads(binary.with_name("native-mods.json").read_bytes())
            require(not record["left_out"], "Launcher omitted a native mod")
            verify_libraries(record, binary, trio)
        args.native_pair = True
    elif timing_package:
        import package_ae2_timing as companion
        for binary in (args.client, args.engine):
            companion.verify_pair(timing_package, binary)
        args.native_pair = True
    archive_sha = None if args.native_pair else sha256(args.ae2)
    direct = archive_sha == AE2_DIRECT_SHA
    paired = args.native_pair or direct
    if args.encode_pattern and not paired:
        raise ValueError("Pattern encoding requires a paired preview.8 fixture")
    partner = None
    if stock_package or trio15:
        archive_sha = package_hash
        foundry = trio["ironfurnaces_foundry"][1]
        partner = trio["ae2_horizon"][1]
        expected = sorted((name, *identity) for name, identity in trio.items())
    elif timing_package:
        archive_sha = companion.ARCHIVE_SHA
        foundry, partner = companion.FOUNDRY_SOURCE, companion.SOURCE_SHA
        expected = [("ae2_horizon", companion.VERSION, partner),
                    ("ironfurnaces_foundry", companion.FOUNDRY, foundry)]
    elif args.native_pair:
        foundry = "bd94ee2d665c566886f72b6de68d3340390ad39845ca8319f47af62c924e5fdd"
        partner = "440f85bc8781914595ba45b9d3b3e6f66a8ed3a57da48f00e9c73d8b62d66d19"
        expected = [("ae2_horizon", "0.8.6-preview.8", partner),
                    ("ironfurnaces_foundry", "0.3.5-dev.5", foundry)]
    else:
        require(archive_sha == PREVIEW or direct, "Expected the preview.6 or direct provider test archive")
        with zipfile.ZipFile(args.ae2) as archive:
            manifest = tomllib.loads(archive.read("horizon-mod.toml").decode())
            if direct:
                require(manifest["id"] == "ae2_horizon" and manifest["version"] == "0.8.6-preview.8+foundry.6",
                        "Unexpected direct provider module")
                require(tomllib.loads(archive.read("Cargo.toml").decode())["package"]["metadata"]["horizon"]["sdk"] == PIN,
                        "AE2 and Foundry SDK mismatch")
            require(hashlib.sha512(archive.read("mod.wasm")).hexdigest() == manifest["wasm"]["sha512"],
                    "AE2 module checksum mismatch")
        foundry = "0dbe85850bd4881126f32bdadd51b7c096a172a6f7cf344e055fed0f0c046de3"
        if direct:
            foundry = "d3ae13497d63c364698c06cb61abfc310512857bbaadeb6dbeb4942881687819"
        expected = [("ironfurnaces_foundry", "0.3.5-dev.10" if direct else "0.3.4", foundry)]
    for binary in (args.engine, args.client):
        mods = json.loads(binary.with_name("native-mods.json").read_text())["mods"]
        require(sorted((m["id"], m["version"], m["sha256"]) for m in mods) == expected,
                "Unexpected native mod set")
    provenance(args.client, "client")
    provenance(args.engine, "server")
    args.ae2_native_source_sha256 = partner
    s = (Dedicated if args.native_pair else ProcessingServer)(args, fixture_client=True)
    wasm_clients = []
    result = dict(sdk=PIN, client_sha256=sha256(args.client), server_sha256=sha256(args.engine),
                  foundry_source_sha256=foundry, ae2_sha256=archive_sha,
                  ae2_native_source_sha256=partner, checks=[], status="incomplete")
    if trio15:
        result.update(package_hashes=hashes, offline_loopback=True)
    mark = result["checks"].append

    def capture(client, name):
        if not (timing_package or stock_package or trio15):
            return
        # The initial offline-server chat warning fades after joining.
        time.sleep(5)
        client.ctl("wait", "8")
        path = args.run_dir / (name + ".png")
        client.ctl("screenshot", str(path))
        result.setdefault("screens", {})[path.name] = sha256(path)

    def install(directory):
        if depths:
            ae2_depths15.install(depths, directory, result, server=directory == s.world)
        if args.native_pair:
            return
        mods = directory / "horizon-mods"
        mods.mkdir()
        shutil.copyfile(args.ae2, mods / "ae2_horizon.hmod")
        (directory / "horizon-mods.txt").write_text("mod.ae2_horizon:true\n")

    def connect(c):
        install(c.directory)
        if timing_package or stock_package or trio15:
            # Keep test commands and first-run tutorial toasts off the artifact.
            (c.directory / "options.txt").write_text(
                "tutorialStep:none\nchatVisibility:2\nguiScale:2\n", encoding="ascii")
        s.command("tick unfreeze")
        c.start()
        c.until(lambda state: bool(state.get("server") and state.get("player")))
        if not args.native_pair:
            check_wasm_log(c.log.read_text(encoding="utf-8", errors="replace").splitlines())
            wasm_clients.append(c)
        s.condition(f"if entity @a[name={c.name}]")
        s.command(f"tp {c.name} 4.5 200 0.5")
        time.sleep(1)

    def open_at(c, x):
        # Approach from opposite faces so one player's body cannot intercept
        # the other's interaction with the terminal.
        z, face = ("0.5", "north") if c.name == NAME else ("4.5", "south")
        s.command(f"tp {c.name} {x}.5 200 {z}")
        time.sleep(1)
        c.ctl("interact", str(x), "200", "2", face)
        c.until(lambda state: state.get("screen") not in (None, "", "playing"))
        time.sleep(1)

    def stored(present, owner=NAME):
        s.condition('if data block 7 200 2 Items[{Slot:0b,id:"ae2:item_storage_cell_1k",count:1}]')
        lines = s.command("data get block 7 200 2 Items")
        data = next(line for line in lines if "has the following block data:" in line)
        if present:
            require('a: [L; 1L]' in data and 'k: ["minecraft:iron_ingot|0|0|"]' in data, data)
            if owner is not None:
                s.condition(f'unless data entity {owner} Inventory[{{id:"minecraft:iron_ingot"}}]')
        else:
            require("minecraft:iron_ingot" not in data, data)
            s.condition(f'if data entity {owner} Inventory[{{id:"minecraft:iron_ingot",count:1}}]')

    def count(c, n):
        for _ in range(25):
            inventory = c.ctl("inventory")
            if inventory.get("counts", {}).get("minecraft:iron_ingot", 0) == n:
                return
            time.sleep(.2)
        raise AssertionError(inventory)

    def terminal_stock(client, visible):
        # The block flag alone cannot establish storage access. Read the actual
        # view sent to the player and independently check the drive and inventory.
        for _ in range(40):
            menu = client.ctl("menu")
            slots = {entry["slot"]: entry.get("stack") for entry in menu["slots"]}
            # The controller reports occupied slots only. An empty list is
            # valid only in a live container with nothing on the cursor.
            row = slots.get(300)
            if client.ctl("screen")["screen"] == "container" and menu["carried"] is None:
                if not visible and not slots:
                    return
                if (visible and set(slots) == {300} and row and
                        row["item"] == "minecraft:iron_ingot" and row["count"] == 1):
                    return
            time.sleep(.2)
        raise AssertionError(("Unexpected terminal view", visible, slots.get(300), list(slots)))

    peer = None
    other = "FoundryMEPeer"
    names = (NAME, other) if paired else (NAME,)
    allowlist = [dict(name=name, uuid=str(uuid.UUID(
        bytes=hashlib.md5(f"OfflinePlayer:{name}".encode(), usedforsecurity=False).digest(), version=3)))
        for name in names]
    (s.world / "whitelist.json").write_text(json.dumps(allowlist))
    install(s.world)
    c = LoopbackClient(args, s, NAME, "-deposit", rendered=True)
    try:
        s.start()
        if args.encode_pattern:
            from test_pattern_encoding import encode_and_process
            encode_and_process(s, c, connect, open_at, mark, capture)
            result["status"] = "passed"
            return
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
        # 40 FE/t for 160 ticks. Preview.8 bills channel energy in addition
        # to the 12 FE drive and terminal load every four ticks. The acceptor
        # rounds up to whole FE each time (power.rs::GridPower::take_split).
        cost = 13 if paired else 12
        stored_fe = 40 * 160 - cost * (160 // 4)
        s.condition(f"if data block 6 200 2 {{energy:{stored_fe}}}")
        s.condition("if data block 5 200 2 {energy:0,GeneratorRemaining:25600}")
        result["power"] = dict(generated=6400, consumed=cost * 40, stored=stored_fe)
        mark("actual_recipe_and_network_power")
        # Three cold client starts can exceed the 32,000 FE in a single coal.
        # Keep normal ticks and idle costs running through logins and restart.
        if paired:
            s.command("item replace block 5 200 2 container.6 with minecraft:coal 4")
            s.condition('if data block 5 200 2 Items[{Slot:6b,id:"minecraft:coal",count:4}]')
        if depths:
            result["network_view"] = {"before_join": ae2_depths15.network_view(s)}
        connect(c)
        count(c, 0)
        if depths:
            result["network_view"]["joined"] = ae2_depths15.network_view(s, c)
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
        if depths:
            result["network_view"]["online"] = ae2_depths15.network_view(s, c)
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
        if trio15:
            s.command("tick freeze")
            if depths:
                s.condition(f"unless entity @a[name={c.name}]")
                s.sprint(40)
                result["network_view"]["after_logout"] = ae2_depths15.network_view(s)
            s.command("data merge block 5 200 2 {Side5:0}")
            before = s.number("data get block 6 200 2", r"\benergy: (\d+)")
            require(before > 0, "Expected stored network energy before isolation")
            # The drive and terminal bill 13 FE every four ticks. Allow one
            # more billing interval and a full refresh with no energy.
            ticks = ((before + 12) // 13) * 4 + 32
            s.sprint(ticks)
            s.condition("if data block 6 200 2 {energy:0}")
            # Player data is unavailable while logged out. Recheck it after login.
            stored(True, owner=None)
            result["outage"] = dict(before_fe=before, disconnected_ticks=ticks, drained_fe=0)
            mark("generator_disconnected_and_drive_retained_ingot")
        s.stop()
        s.start()
        c = LoopbackClient(args, s, NAME, "-withdraw", rendered=True)
        connect(c)
        count(c, 0)
        stored(True)
        mark("one_ingot_in_drive_and_none_in_player_after_restart")
        open_at(c, 8)
        if trio15:
            s.condition("if data block 6 200 2 {energy:0}")
            terminal_stock(c, False)
            if depths:
                result["network_view"]["offline"] = ae2_depths15.network_view(s, c)
            capture(c, "terminal-outage")
            c.ctl("click-slot", "300", "shift")
            time.sleep(1)
            count(c, 0)
            stored(True)
            s.condition("if data block 6 200 2 {energy:0}")
            mark("unpowered_withdrawal_rejected_after_restart")
            s.command("data merge block 5 200 2 {Side5:2}")
            terminal_stock(c, True)
            restored = s.number("data get block 6 200 2", r"\benergy: (\d+)")
            require(restored > cost, "Generator failed to supply network after reconnect")
            stored(True)
            if depths:
                result["network_view"]["restored"] = ae2_depths15.network_view(s, c)
            result["outage"].update(restored_fe=restored)
            mark("same_open_menu_refreshed_on_generator_reconnect")
        clients = [c]
        if paired:
            peer = LoopbackClient(args, s, other, "-peer", rendered=True)
            connect(peer)
            count(peer, 0)
            open_at(peer, 8)
            clients.append(peer)
        stored(True)
        capture(c, "terminal-withdrawal")
        result["withdrawal_tick"] = s.game_time()
        energy = s.number("data get block 6 200 2", r"\benergy: (\d+)")
        result["withdrawal_fe"] = energy
        require(energy > cost, ("Terminal not powered for withdrawal", energy))
        with ThreadPoolExecutor(max_workers=len(clients)) as pool:
            attempts = [pool.submit(client.ctl, "click-slot", "300", "shift") for client in clients]
            for attempt in attempts:
                attempt.result()
        for _ in range(25):
            owners = [client.name for client in clients if s.probe_condition(
                f'if data entity {client.name} Inventory[{{id:"minecraft:iron_ingot",count:1}}]')[0]]
            if owners:
                break
            time.sleep(.2)
        require(len(owners) == 1, ("Expected one withdrawal", owners))
        for client in clients:
            count(client, int(client.name == owners[0]))
        mark("withdraw_after_restart")
        if peer:
            mark("concurrent_rendered_withdrawal_has_one_recipient")
        for client in clients:
            client.ctl("click-slot", "300", "shift")
        time.sleep(1)
        for client in clients:
            count(client, int(client.name == owners[0]))
        s.slot(2, "iron_ingot", 0)
        stored(False, owners[0])
        mark("empty_retry_no_duplicate")
        result["status"] = "passed"
    except Exception:
        result["status"] = "failed"
        raise
    finally:
        finish(s, c, peer, wasm_clients, result)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    runtime = ap.add_mutually_exclusive_group(required=True)
    runtime.add_argument("--ae2", type=lambda p: Path(p).resolve())
    runtime.add_argument("--native-pair", action="store_true", help="test preview.8 with two offline players")
    for key in ("engine", "client", "ctl", "resources", "run-dir"):
        ap.add_argument("--" + key, type=lambda p: Path(p).resolve(), required=True)
    runtime.add_argument("--depths15-pack", type=lambda p: Path(p).resolve(),
                         help="Use the seven-mod 15.1 ZIP with all four companion packages enabled")
    runtime.add_argument("--trio15-native", type=lambda p: Path(p).resolve(),
                         help="Exact native dev.15 archives. Test the open terminal during power recovery.")
    runtime.add_argument("--stock-package", type=lambda p: Path(p).resolve())
    runtime.add_argument("--ae2-timing-package", type=lambda p: Path(p).resolve())
    ap.add_argument("--wsl-distro")
    ap.add_argument("--offscreen", action="store_true")
    ap.add_argument("--accept-eula", action="store_true", required=True)
    ap.add_argument("--encode-pattern", action="store_true")
    args = ap.parse_args()
    run(args)
