"""Exercise the five-mod pack on two offline, rendered survival clients."""
from concurrent.futures import ThreadPoolExecutor
import shutil
import time

from check_native_build import digest
from smoke import require
from test_ae2_processing_return import check_wasm_log
from test_combined_partners import PRODUCT, RAW, NATIVE_TRIOS, partners
from test_dedicated import POS


def install(folder, sources, server, clients):
    for directory in (server.world, *(c.directory for c in clients)):
        install_client(folder, sources, directory)
    return partners(sources)


def install_client(folder, sources, directory):
    require(sources in NATIVE_TRIOS, "Use the exact three native builds")
    packs = partners(sources)
    mods = directory / "horizon-mods"
    mods.mkdir()
    for mod, _, sha in packs:
        name = mod + ".hmod"
        shutil.copyfile(folder / name, mods / name)
        require(digest(mods / name) == sha, "Wrong partner package " + mod)
    (directory / "horizon-mods.txt").write_text(
        "".join(f"mod.{mod}:true\n" for mod, _, _ in packs), encoding="ascii")
    return packs


def verify_sessions(server, clients):
    check_wasm_log(server.lines)
    for client in clients:
        check_wasm_log(client.log.read_text(encoding="utf-8", errors="replace").splitlines())


def named_menu(server, actor, peer):
    # Mimic a dev.12 placement with a name component and no explicit block title.
    server.command('data merge block 4 200 2 {components:{"minecraft:custom_name":"Team Kiln"}}')
    server.condition('if data block 4 200 2 {components:{"minecraft:custom_name":"Team Kiln"}}')
    server.condition('unless data block 4 200 2 CustomName')
    frames = {}
    for label, client, z, face in (("actor", actor, "0.5", "north"), ("peer", peer, "4.5", "south")):
        server.command(f"tp {client.name} 4.5 200 {z}")
        time.sleep(1)
        client.ctl("interact", "4", "200", "2", face)
        # The general status calls both inventories and containers "inventory".
        # Read the detailed screen to distinguish an open furnace from a player bag.
        client.until(lambda state: state.get("screen") == "inventory")
        client.ctl("wait", "16")
        screen = client.ctl("screen")
        require(screen["screen"] == "container" and
                "".join(part["text"] for part in screen["title"]) == "Team Kiln",
                ("Wrong shared furnace title", label, screen.get("title")))
        key = "named-" + label
        path = server.root / (key + ".png")
        client.ctl("screenshot", str(path))
        frames[key] = digest(path)
    for client in (actor, peer):
        client.ctl("close")
        client.until(lambda state: state.get("screen") == "playing")
    return frames


def shared_page(server, actor, peer, eventually):
    """A second viewer must not interrupt the first, then a fresh session resets."""
    frames = {}
    pages = {}
    normal = [300, 301, 302]
    augments = [303, 304, 305]

    def show(client, key, expected):
        client.ctl("wait", "12")
        ui = client.ctl("ui")
        visible = sorted(int(w["id"][5:]) for w in ui["widgets"]
                         if w["id"].startswith("slot-") and w["id"][5:].isdigit()
                         and 300 <= int(w["id"][5:]) < 319)
        require(ui["screen"] == "container" and visible == expected,
                (key, ui["screen"], visible, expected))
        pages[key] = visible
        path = server.root / (key + ".png")
        client.ctl("screenshot", str(path))
        frames[key] = digest(path)
        print(key, visible, flush=True)

    def open_menu(client, face):
        client.ctl("interact", "4", "200", "2", face)
        client.until(lambda state: state.get("screen") == "inventory")

    def close(client):
        client.ctl("close")
        client.until(lambda state: state.get("screen") == "playing")

    for first, second, face, other, label in (
            (actor, peer, "north", "south", "actor"),
            (peer, actor, "south", "north", "peer")):
        open_menu(first, face)
        show(first, label + "-main", normal)
        width, height = first.ctl("ui")["gui_size"]
        first.ctl("click-at", str((width - 276) // 2 + 166), str((height - 184) // 2 + 9))
        eventually("if data block 4 200 2 {AugmentTab:1}")
        show(first, label + "-tab", augments)
        open_menu(second, other)
        show(second, label + "-joined", augments)
        show(first, label + "-retained", augments)
        close(second)
        eventually("if data block 4 200 2 {AugmentTab:1}")
        close(first)
        open_menu(second, other)
        eventually("if data block 4 200 2 {AugmentTab:0}")
        show(second, label + "-fresh", normal)
        close(second)
    return dict(frames=frames, pages=pages)


def race(server, actor, peer, mark, eventually):
    clients = (actor, peer)
    verify_sessions(server, clients)
    frames = {}

    def snap(client, name):
        client.ctl("wait", "8")
        path = server.root / (name + ".png")
        client.ctl("screenshot", str(path))
        frames[name] = digest(path)

    def open_at(client, x):
        z, facing = ("0.5", "north") if client is actor else ("4.5", "south")
        server.command(f"tp {client.name} {x}.5 200 {z}")
        time.sleep(1)
        client.ctl("interact", str(x), "200", "2", facing)
        client.until(lambda state: state.get("screen") not in (None, "", "playing"))
        client.ctl("wait", "30")

    def amount(client, item):
        return client.ctl("inventory")["counts"].get(item, 0)

    server.command("tick unfreeze")
    server.command("fill 7 199 -1 8 199 5 minecraft:stone")
    server.command(f"item replace entity {actor.name} hotbar.0 with {RAW}")
    open_at(actor, 4)
    require(amount(actor, RAW) == 1 and not amount(peer, RAW), "Expected one raw silver")
    for action in (("click-at", 384, 224), ("type", "raw silver"), ("key", "enter", "tap"),
                   ("wait", 8), ("click-at", 376, 35, "right"), ("wait", 8),
                   ("click-at", 222, 16), ("scroll-at", 50, 40, 0)):
        actor.ctl(*map(str, action))
    snap(actor, "network-recipe")
    actor.ctl("click-at", "266", "95")
    eventually(f'if data block {POS} Items[{{Slot:0b,id:"{RAW}",count:1}}]')
    eventually(f'unless data entity {actor.name} Inventory[{{id:"{RAW}"}}]')
    actor.ctl("key", "escape", "tap")
    actor.ctl("wait", "6")
    actor.ctl("click-slot", "1", "shift")
    eventually(f'unless data entity {actor.name} Inventory[{{id:"minecraft:coal"}}]')
    actor.ctl("close")
    server.command("tick freeze")
    server.sprint(180)
    server.condition(f'if data block {POS} Items[{{Slot:2b,id:"{PRODUCT}",count:1}}]')
    server.slot(0, "raw_iron", 0)
    mark("rendered_jei_silver_and_survival_coal_to_one_ingot")

    server.command(f"data merge block {POS} {{Side5:2,AutoOutput:0}}")
    for pos, block in (("6 200 2", "drive"), ("6 200 1", "creative_energy_cell"),
                       ("5 200 2", "import_bus[facing=west]"), ("7 200 2", "terminal")):
        server.command(f"setblock {pos} ae2:{block}")
        server.condition(f"if block {pos} ae2:{block}")
    server.command('data merge block 5 200 2 {ae2_filter:{id:"vastores:silver_ingot",count:1}}')
    server.command("item replace block 6 200 2 container.0 with ae2:item_storage_cell_1k")
    server.sprint(160)
    server.slot(2, "iron_ingot", 0)
    cell = "data get block 6 200 2 Items"
    contents = server.command(cell)
    require(any('k: ["vastores:silver_ingot|0|0|"]' in line and 'a: [L; 1L]' in line
                for line in contents), contents)
    mark("me_cell_holds_one_silver_after_import")
    server.command("tick unfreeze")
    for client in clients:
        open_at(client, 7)
        require(not amount(client, PRODUCT), "Unexpected silver before withdrawal")
        snap(client, "terminal-" + ("actor" if client is actor else "peer"))

    def withdraw(order):
        with ThreadPoolExecutor(max_workers=len(order)) as pool:
            clicks = [pool.submit(c.ctl, "click-slot", "300", "shift") for c in order]
            for click in clicks:
                click.result()
        # A client can predict the shift-click before the authoritative update.
        # Check server ownership independently and require both clients to converge.
        first = [amount(c, PRODUCT) for c in clients]
        for _ in range(25):
            owners = [server.probe_condition(
                f'if data entity {c.name} Inventory[{{id:"{PRODUCT}"}}]')[0] for c in clients]
            if any(owners):
                break
            time.sleep(.2)
        require(sum(owners) == 1, ("server owners", owners, "initial clients", first))
        expected = [int(value) for value in owners]
        for _ in range(25):
            counts = [amount(c, PRODUCT) for c in clients]
            if counts == expected:
                break
            time.sleep(.2)
        require(counts == expected, ("server", expected, "clients", counts, "first", first))
        for c, count in zip(clients, counts):
            check = "if" if count else "unless"
            predicate = f'id:"{PRODUCT}"' + (",count:1" if count else "")
            server.condition(f"{check} data entity {c.name} Inventory[{{{predicate}}}]")
        empty = server.command(cell)
        require(any("ae2:item_storage_cell_1k" in line and PRODUCT not in line for line in empty), empty)
        return dict(initial_client_counts=first, server_counts=expected, counts=counts)

    def redeposit(previous):
        owner = clients[previous["counts"].index(1)]
        slots = [entry["slot"] for entry in owner.ctl("menu")["slots"]
                 if entry["slot"] < 36 and entry["stack"]["item"] == PRODUCT]
        require(len(slots) == 1, slots)
        owner.ctl("click-slot", str(slots[0]), "shift")
        eventually(f'unless data entity {owner.name} Inventory[{{id:"{PRODUCT}"}}]')
        time.sleep(1)
        contents = server.command(cell)
        require(any('k: ["vastores:silver_ingot|0|0|"]' in line and 'a: [L; 1L]' in line
                    for line in contents), contents)
        require(all(not amount(c, PRODUCT) for c in clients), "Client kept deposited silver")

    attempts = [withdraw(clients)]
    for i in range(4):
        redeposit(attempts[-1])
        attempts.append(withdraw(clients[::-1] if i % 2 == 0 else clients))
    singles = []
    previous = attempts[-1]
    for index, client in enumerate(clients):
        redeposit(previous)
        previous = withdraw((client,))
        require(previous["counts"][index] == 1, ("Single withdrawal failed", index, previous))
        singles.append(previous)
    mark("each_player_independently_withdrew_the_same_ingot")
    counts = previous["counts"]
    mark("concurrent_terminal_clicks_have_one_recipient")
    for client in clients:
        client.ctl("click-slot", "300", "shift")
    time.sleep(1)
    server.command("tick freeze")
    server.sprint(320)
    for client, count in zip(clients, counts):
        require(amount(client, PRODUCT) == count and not amount(client, RAW), counts)
        condition = "if" if count else "unless"
        match = f'id:"{PRODUCT}"' + (",count:1" if count else "")
        server.condition(f"{condition} data entity {client.name} Inventory[{{{match}}}]")
    server.slot(2, "iron_ingot", 0)
    contents = server.command(cell)
    require(any("ae2:item_storage_cell_1k" in line and PRODUCT not in line for line in contents), contents)
    mark("empty_retries_and_320_ticks_preserve_single_owner")
    return dict(frames=frames, attempts=attempts, single_withdrawals=singles, counts=counts)
