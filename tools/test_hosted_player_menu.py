"""Exercise player-driven furnace input and output with a rendered offline client.

The server commands arrange a disposable fixture and observe authoritative
inventory state. The separate generator scenario supplies fuel by command.
A simultaneous headless peer checks that the result belongs only to the actor.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import re
from pathlib import Path
import time
import uuid

from smoke import create_scratch, require
from test_dedicated import Dedicated, PIN, POS
from test_hosted_client import provenance, sha256
from rendered_loopback_client import LoopbackClient

ACTOR = "FurnaceMenuCI"
PEER = "FurnaceMenuPeer"


class LauncherFixture(Dedicated):
    """Use the launcher's server command with the selected native client build."""

    def server_command(self):
        client = self.args.client
        self.env["HORIZON_LAUNCHER_HOME"] = str(client.parents[2])
        return [str(self.args.launcher), "server", "--dir", str(self.world),
                "--version", client.parent.name]


class InstalledFixture(Dedicated):
    """Start the selected native program in dedicated mode, without launcher staging."""

    def server_command(self):
        return [str(self.args.client), "--resources", str(self.args.resources), "--dedicated", "--nogui"]


def run(args):
    mode = args.jei_mode
    ingredient, search, output, incompatible = {
        "smelting": ("raw_iron", "raw iron", "iron_ingot", "raw_gold"),
        "blasting": ("raw_iron", "raw iron", "iron_ingot", "raw_gold"),
        "smoking": ("beef", "raw beef", "cooked_beef", "chicken"),
    }[mode]
    if args.engine:
        provenance(args.engine, "server")
    else:
        require(args.client.parent.parent.name == "versions"
                and re.fullmatch(r"native-[0-9a-f]+-[0-9a-f]+", args.client.parent.name),
                "Select an installed native client in an isolated launcher home")
    provenance(args.client, "client")
    if args.jei_world_fuels or args.stack_partners:
        from trio15_pins import SOURCES as TRIO15, GUIDE_TRIO
        from test_jei_handbook import HINTS, NOTICE_PAIR, PAGES, SWAPS, NAMES, REOPEN, STOCK, paired_sources
        from test_jei_custom_fuels import hosted, write_pack
        record = json.loads(args.client.with_name("native-mods.json").read_bytes())
        from package_ae2_timing import verify_libraries
        pair = paired_sources(record, allow_timing=True)
        verify_libraries(record, args.client, pair)
        if args.engine:
            server = json.loads(args.engine.with_name("native-mods.json").read_bytes())
            require(not server["left_out"] and len(server["mods"]) == len(pair)
                    and {m["id"]: (m["version"], m["sha256"]) for m in server["mods"]} == pair,
                    "Client/server source mismatch")
            verify_libraries(server, args.engine, pair)
    require(not args.run_dir.exists(), "Expected a fresh run directory")
    require(not args.run_dir.is_relative_to(args.resources), "Keep resources separate")
    create_scratch(args.client_games, args.run_dir, args.resources)
    fixture_type = LauncherFixture if args.launcher else Dedicated
    if args.installed_server:
        require((args.client.parent / ".installed").is_file(), "Expected an installed Horizon build")
        fixture_type = InstalledFixture
    fixture = fixture_type(args, fixture_client=True)
    if args.server_tables:
        create_scratch(args.server_tables, args.run_dir, args.resources)
        overlay = fixture.world / ".horizon-cache" / "mod-content"
        overlay.parent.mkdir()
        overlay.symlink_to(args.server_tables, target_is_directory=True)
        require(overlay.samefile(args.server_tables), "Could not isolate server resource tables")
    allowlist = [{"uuid": str(uuid.UUID(bytes=hashlib.md5(
        f"OfflinePlayer:{name}".encode(), usedforsecurity=False
    ).digest(), version=3)), "name": name} for name in (ACTOR, PEER)]
    (fixture.world / "whitelist.json").write_text(json.dumps(allowlist), encoding="utf-8")
    actor = LoopbackClient(args, fixture, ACTOR, "-actor", rendered=True)
    peer = LoopbackClient(args, fixture, PEER, "-peer", rendered=args.spectator_menu or bool(args.stack_partners))
    result = {"sdk": PIN,
              "client_sha256": sha256(args.client),
              "classification": "rendered offline loopback client menu clicks; headless peer; command fixture setup",
              "checks": [], "jei_observer": args.jei, "recipe_mode": mode,
              "ingredient": ingredient, "output": output}

    if args.launcher:
        record = json.loads(args.client.with_name("native-mods.json").read_text())
        result.update(launcher_sha256=sha256(args.launcher), native_version=args.client.parent.name,
                      native_sources={m["id"]: (m["version"], m["sha256"]) for m in record["mods"]},
                      classification="Launcher server, offline loopback, two native test clients")
        expected = {"ironfurnaces_foundry", "jei_hzn"} if args.jei else {"ironfurnaces_foundry"}
        if args.jei_world_fuels or args.stack_partners:
            expected = set(pair)
        require(set(result["native_sources"]) == expected, "Unexpected launcher mod set")
    elif args.installed_server:
        result.update(server_sha256=result["client_sha256"], native_version=args.client.parent.name,
                      server_mode="installed client --dedicated --nogui")
    else:
        result["server_sha256"] = sha256(args.engine)
    if args.wsl_distro:
        records = [json.loads(binary.with_name("native-mods.json").read_text())
                   for binary in (args.client, args.engine)]
        def sources(record):
            return {mod["id"]: (mod["version"], mod["sha256"]) for mod in record["mods"]}
        require(sources(records[0]) == sources(records[1]), "Client/server source mismatch")
        result["native_sources"] = sources(records[0])
        if args.jei:
            expected = set(pair) if args.jei_world_fuels or args.stack_partners else {"ironfurnaces_foundry", "jei_hzn"}
            require(set(result["native_sources"]) == expected,
                    "Expected the paired JEI and Foundry builds")
        result["classification"] = "Windows rendered actor and headless peer, offline Linux WSL loopback"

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

    def take_recipe(client, recipe, expected):
        reply = fixture.command(f"recipe take {client.name} minecraft:{recipe}")
        message = (f"Took 1 recipe(s) from {client.name}" if expected else
                   "No recipes could be forgotten")
        require(any(line.endswith(message) for line in reply), (message, reply))

    def reset_recipe(client, recipe):
        fixture.command(f"recipe give {client.name} minecraft:{recipe}")
        take_recipe(client, recipe, True)
        take_recipe(client, recipe, False)

    def inventory_count(client, item, count):
        deadline = time.monotonic() + 20
        last = None
        while time.monotonic() < deadline:
            last = client.ctl("inventory")
            if last.get("counts", {}).get("minecraft:" + item, 0) == count:
                return
            time.sleep(0.2)
        raise AssertionError((client.name, item, count, last))

    def check_gui_atlas():
        if args.require_gui_atlas:
            # Check the pinned renderer's rejection diagnostics after the
            # rendered actor has opened the menu and exercised the recipe.
            log = actor.log.read_text(encoding="utf-8", errors="replace")
            require(bool(log.strip()), "Missing rendered client diagnostics")
            warnings = [line for line in log.splitlines()
                        if "atlas ironfurnaces:gui skipped" in line
                        or "atlas ironfurnaces:gui:" in line
                        or ("sprite source " in line and "ironfurnaces:" in line
                            and "skipped" in line)]
            result["gui_atlas_diagnostics"] = warnings
            require(not warnings, ("Foundry GUI atlas or sprite rejected", warnings))
            mark("no_gui_atlas_rejection_diagnostics")

    def jei_file(name):
        # Only the fresh actor's isolated directories are searched, never a
        # real player's home or the peer's data.
        paths = list(actor.directory.rglob(name))
        require(len(paths) <= 1, ("ambiguous JEI receipt", name, paths))
        return paths[0] if paths else None

    def jei_text(name):
        path = jei_file(name)
        # A Windows writer can hold an exclusive handle while replacing a
        # receipt. Never substitute stale hitboxes or accept a missing file.
        if not path:
            return ""
        deadline = time.monotonic() + 2
        while True:
            try:
                return path.read_text(encoding="utf-8")
            except (PermissionError, FileNotFoundError):
                if time.monotonic() >= deadline:
                    raise
                time.sleep(0.025)

    def jei_wait(predicate, description, timeout=25):
        deadline = time.monotonic() + timeout
        last = None
        while time.monotonic() < deadline:
            require(actor.process.poll() is None and peer.process.poll() is None,
                    "A client exited during JEI verification")
            last = jei_text("foundry-ci-hits.txt")
            value = predicate(last)
            if value:
                return value
            time.sleep(0.2)
        raise AssertionError((description, last))

    def jei_hit(kind, label, *, contains=False):
        def find(text):
            for line in reversed(text.splitlines()):
                columns = line.split("\t")
                if len(columns) != 6 or columns[0] != kind:
                    continue
                if (label in columns[1]) if contains else (label == columns[1]):
                    try:
                        x, y, w, h = map(float, columns[2:])
                    except ValueError:
                        continue
                    if w > 0 and h > 0:
                        return (x + w / 2, y + h / 2, columns[1])
            return None
        return jei_wait(find, (kind, label))

    def jei_click(hit, right=False):
        x, y, _ = hit
        actor.ctl("click-at", str(x), str(y), *(["right"] if right else []))

    def jei_transfer():
        # The instrumented observer describes real rendered targets, not a
        # test-only transfer API. Click the same controls a player would use.
        categories = jei_wait(lambda _: jei_text("categories.txt") or None,
                              "JEI catalog receipt")
        result["jei_categories"] = categories
        # Pinned JEI catalog.rs writes the machine index, display title,
        # vanilla recipe type and count, not the namespaced machine ID.
        # The rendered tab and transfer checks below still require the
        # actual Iron Furnaces IDs, rather than accepting vanilla tabs.
        for category_mode in ("smelting", "blasting", "smoking"):
            pattern = rf"Machine\([0-9]+\) Iron Furnaces {category_mode.title()} type=minecraft:{category_mode} recipes=([0-9]+)"
            matches = [match for line in categories.splitlines()
                       if (match := re.fullmatch(pattern, line))]
            require(len(matches) == 1, (category_mode, categories))
            require(int(matches[0].group(1)) > 0, (category_mode, categories))
        mark("jei_three_machine_categories_have_recipes")

        # Right-click a furnace catalyst in the actual JEI item grid.
        # Catalyst uses must expose every recipe in all three registered
        # machine categories, not merely the recipes using the block as an
        # ingredient. Match category indices/counts against the live catalog.
        catalyst_counts = {}
        for line in categories.splitlines():
            match = re.fullmatch(
                r"Machine\(([0-9]+)\) Iron Furnaces (Smelting|Blasting|Smoking) "
                r"type=minecraft:[a-z]+ recipes=([0-9]+)", line)
            if match:
                catalyst_counts[match[1]] = int(match[3])
        require(len(catalyst_counts) == 3, catalyst_counts)
        def check_catalyst(item, query, expected):
            old_tabs = jei_file("tabs.txt")
            if old_tabs:
                old_tabs.unlink()
            jei_click(jei_hit("search", "search"))
            actor.ctl("type", query)
            jei_click(jei_hit("item", "ironfurnaces:" + item), right=True)

            def catalyst_recipes(_):
                tabs = jei_text("tabs.txt")
                observed = dict((index, int(count)) for index, count in
                                re.findall(r"^Machine\(([0-9]+)\) recipes=([0-9]+)$",
                                           tabs, re.MULTILINE))
                if all(observed.get(index) == count
                       for index, count in expected.items()):
                    return tabs
                return None

            tabs = jei_wait(catalyst_recipes, "full catalyst categories: " + item)
            actor.ctl("key", "escape", "tap")
            # Reset via actual UI input before the next query.
            jei_click(jei_hit("search", "search"))
            for _ in query:
                actor.ctl("key", "backspace", "tap")
            return tabs

        result["jei_iron_furnace_catalyst_tabs"] = check_catalyst(
            "iron_furnace", "iron furnace", catalyst_counts)
        mark("jei_iron_furnace_catalyst_exposes_all_three_full_categories")

        # The pinned adapter declares every tier in all three categories.
        # Use the published English item names (golden/rainbow differ from
        # their IDs). Run the expanded matrix once, in the smelting world;
        # the original iron catalyst remains checked in all three worlds.
        if mode == "smelting":
            additional = {
                "copper_furnace": "copper furnace",
                "silver_furnace": "silver furnace",
                "gold_furnace": "golden furnace",
                "diamond_furnace": "diamond furnace",
                "emerald_furnace": "emerald furnace",
                "crystal_furnace": "crystal furnace",
                "obsidian_furnace": "obsidian furnace",
                "netherite_furnace": "netherite furnace",
                "million_furnace": "rainbow furnace",
                "allthemodium_furnace": "allthemodium furnace",
                "vibranium_furnace": "vibranium furnace",
                "unobtainium_furnace": "unobtainium furnace",
            }
            result["jei_all_tier_catalyst_tabs"] = {
                "iron_furnace": result["jei_iron_furnace_catalyst_tabs"]}
            for item, query in additional.items():
                result["jei_all_tier_catalyst_tabs"][item] = check_catalyst(
                    item, query, catalyst_counts)
            require(len(result["jei_all_tier_catalyst_tabs"]) == 13,
                    result["jei_all_tier_catalyst_tabs"])
            mark("jei_all_13_tier_catalysts_expose_three_full_categories")

            result["jei_augment_catalyst_tabs"] = {}
            for augment in ("blasting", "smoking"):
                line = next(line for line in categories.splitlines()
                            if f"Iron Furnaces {augment.title()} type=" in line)
                index = re.match(r"Machine\(([0-9]+)\)", line).group(1)
                result["jei_augment_catalyst_tabs"][augment] = check_catalyst(
                    "augment_" + augment, "augment: " + augment,
                    {index: catalyst_counts[index]})
            mark("jei_blasting_and_smoking_augment_catalysts_expose_full_category")

        # A left-click on the result exercises Recipes, distinct from the
        # right-click Uses lookup. Wait for this machine's own recipe target.
        query = "steak" if output == "cooked_beef" else output.replace("_", " ")
        actor.ctl("type", query)
        jei_click(jei_hit("item", "minecraft:" + output))
        jei_click(jei_hit("tab", "ironfurnaces:" + mode))
        by_result = jei_hit("transfer", "ironfurnaces:" + mode + "#", contains=True)
        result["jei_output_recipe"] = by_result[2]
        mark("jei_" + output + "_recipe_lookup")
        actor.ctl("key", "escape", "tap")
        jei_click(jei_hit("search", "search"))
        for _ in query:
            actor.ctl("key", "backspace", "tap")
        actor.ctl("type", search)
        jei_click(jei_hit("item", "minecraft:" + ingredient), right=True)
        if mode == "smelting":
            jei_hit("tab", "ironfurnaces:blasting")
        jei_click(jei_hit("tab", "ironfurnaces:" + mode))
        transfer = jei_hit("transfer", "ironfurnaces:" + mode + "#", contains=True)
        recipe_marker = "cooked_beef_from_smoking" if mode == "smoking" else "raw_iron"
        require(recipe_marker in transfer[2], ("unexpected recipe", transfer))
        result["jei_selected_recipe"] = transfer[2]
        mark("jei_" + ingredient + "_uses_and_machine_recipe_lookup")
        fixture.slot(0, ingredient, 0)
        inventory_count(actor, ingredient, 1)
        def request_transfer(maximum=False):
            # Each request must produce a new receipt, not reuse the previous
            # click's observer file. The route is client-side evidence only.
            old_route = jei_file("transfer-route.txt")
            if old_route:
                old_route.unlink()
            target = jei_hit("transfer", transfer[2])
            if maximum:
                actor.ctl("key", "shift", "down")
                try:
                    jei_click(target)
                finally:
                    actor.ctl("key", "shift", "up")
            else:
                jei_click(target)
            route = jei_wait(lambda _: jei_text("transfer-route.txt") or None,
                             "fresh JEI native recipe transfer route")
            require(transfer[2] in route and "path=recipe_id" in route, route)
            return route

        # The native furnace transfer explicitly refuses to clear an
        # incompatible occupied lane. Populate it before the GUI request;
        # no fuel is present, so the fixture cannot consume the occupied input.
        fixture.command(f"item replace block {POS} container.0 with minecraft:{incompatible} 64")
        fixture.slot(0, incompatible, 64)
        fixture.slot(1, "coal", 0)
        inventory_count(actor, ingredient, 1)
        result["jei_blocked_transfer_route"] = request_transfer()
        # Observe the server and both clients for at least 40 server ticks.
        # This checks conservation after a real request, not a simulated
        # NoRoom return or a claimed server-side acknowledgement.
        deadline = time.monotonic() + 15
        start = fixture.game_time()
        while True:
            fixture.slot(0, incompatible, 64)
            fixture.slot(1, "coal", 0)
            fixture.slot(2, output, 0)
            fixture.condition(f"if items entity {ACTOR} hotbar.0 minecraft:{ingredient}")
            inventory_count(actor, ingredient, 1)
            inventory_count(actor, incompatible, 0)
            inventory_count(peer, ingredient, 0)
            inventory_count(peer, incompatible, 0)
            elapsed = fixture.game_time() - start
            if elapsed >= 40:
                break
            require(time.monotonic() < deadline, "Server did not advance during blocked transfer")
            time.sleep(0.2)
        result["jei_blocked_transfer_observed_ticks"] = elapsed
        mark("jei_incompatible_full_input_preserved")

        # Foundry's non-max transfer treats an already populated compatible
        # input as satisfied. A second click must not take another item from
        # the player, even if there is room. Also exercise a completely full
        # compatible lane. Fuel remains absent, so neither fixture can cook.
        for occupied in (1, 64):
            fixture.command(f"item replace block {POS} container.0 with minecraft:{ingredient} {occupied}")
            fixture.slot(0, ingredient, occupied)
            inventory_count(actor, ingredient, 1)
            result[f"jei_compatible_{occupied}_route"] = request_transfer()
            start = fixture.game_time()
            deadline = time.monotonic() + 15
            while True:
                fixture.slot(0, ingredient, occupied)
                fixture.slot(1, "coal", 0)
                fixture.slot(2, output, 0)
                inventory_count(actor, ingredient, 1)
                inventory_count(peer, ingredient, 0)
                elapsed = fixture.game_time() - start
                if elapsed >= 40:
                    break
                require(time.monotonic() < deadline, "Server did not advance during compatible transfer")
                time.sleep(0.2)
            result[f"jei_compatible_{occupied}_observed_ticks"] = elapsed
            mark(f"jei_nonmax_compatible_{occupied}_preserved")

        # Max transfer must fill only the four free spaces, drawing from two
        # real player slots. A second shift-click at capacity must conserve
        # the remaining three items, including the simultaneous peer's stock.
        fixture.command(f"item replace block {POS} container.0 with minecraft:{ingredient} 60")
        fixture.command(f"item replace entity {ACTOR} hotbar.0 with minecraft:{ingredient} 2")
        fixture.command(f"item replace entity {ACTOR} hotbar.2 with minecraft:{ingredient} 5")
        fixture.command(f"item replace entity {PEER} hotbar.0 with minecraft:{ingredient} 4")
        fixture.slot(0, ingredient, 60)
        inventory_count(actor, ingredient, 7)
        inventory_count(peer, ingredient, 4)
        result["jei_max_partial_route"] = request_transfer(maximum=True)
        eventually(f'if data block {POS} Items[{{Slot:0b,id:"minecraft:{ingredient}",count:64}}]')
        inventory_count(actor, ingredient, 3)
        inventory_count(peer, ingredient, 4)
        fixture.slot(1, "coal", 0)
        fixture.slot(2, output, 0)
        mark("jei_max_partial_fills_four_from_two_sources")
        result["jei_max_full_route"] = request_transfer(maximum=True)
        start = fixture.game_time()
        deadline = time.monotonic() + 15
        while True:
            fixture.slot(0, ingredient, 64)
            fixture.slot(1, "coal", 0)
            fixture.slot(2, output, 0)
            inventory_count(actor, ingredient, 3)
            inventory_count(peer, ingredient, 4)
            elapsed = fixture.game_time() - start
            if elapsed >= 40:
                break
            require(time.monotonic() < deadline, "Server did not advance during full max transfer")
            time.sleep(0.2)
        result["jei_max_full_observed_ticks"] = elapsed
        mark("jei_max_full_input_and_both_inventories_preserved")

        # Same recipe, different component variants: the occupied stack has
        # a non-default stack cap of 16. Only matching sources may contribute.
        # This exercises real menu transfer, not the FakeHost transfer plan.
        variant = lambda cap: f"minecraft:{ingredient}[minecraft:max_stack_size={cap}]"
        fixture.command(f"item replace block {POS} container.0 with {variant(16)} 13")
        fixture.command(f"item replace entity {ACTOR} hotbar.0 with {variant(32)} 3")
        fixture.command(f"item replace entity {ACTOR} hotbar.2 with {variant(16)} 2")
        fixture.command(f"item replace entity {ACTOR} hotbar.3 with {variant(16)} 5")
        fixture.command(f"item replace entity {PEER} hotbar.0 with {variant(16)} 4")
        def component_path(slot, count, cap):
            return (f'{{Slot:{slot}b,id:"minecraft:{ingredient}",count:{count},'
                    f'components:{{"minecraft:max_stack_size":{cap}}}}}')
        def component_checkpoint(furnace_count, second_count, third_count):
            fixture.condition(f"if data block {POS} Items[{component_path(0, furnace_count, 16)}]")
            fixture.condition(f"if data entity {ACTOR} Inventory[{component_path(0, 3, 32)}]")
            if second_count:
                fixture.condition(f"if data entity {ACTOR} Inventory[{component_path(2, second_count, 16)}]")
            else:
                fixture.condition(f"unless data entity {ACTOR} Inventory[{{Slot:2b}}]")
            fixture.condition(f"if data entity {ACTOR} Inventory[{component_path(3, third_count, 16)}]")
            fixture.condition(f"if data entity {PEER} Inventory[{component_path(0, 4, 16)}]")
            inventory_count(actor, ingredient, 3 + second_count + third_count)
            inventory_count(peer, ingredient, 4)
            fixture.slot(1, "coal", 0)
            fixture.slot(2, output, 0)
        component_checkpoint(13, 2, 5)
        result["jei_component_max_route"] = request_transfer(maximum=True)
        eventually(f"if data block {POS} Items[{component_path(0, 16, 16)}]")
        component_checkpoint(16, 0, 4)
        mark("jei_component_max_preserves_variant_and_stack_cap")
        result["jei_component_full_route"] = request_transfer(maximum=True)
        start = fixture.game_time()
        deadline = time.monotonic() + 15
        while True:
            component_checkpoint(16, 0, 4)
            elapsed = fixture.game_time() - start
            if elapsed >= 40:
                break
            require(time.monotonic() < deadline, "Server did not advance during component full transfer")
            time.sleep(0.2)
        result["jei_component_full_observed_ticks"] = elapsed
        mark("jei_component_full_preserves_both_inventories")

        # Leave capacity but remove all matching actor sources. A matching
        # stack owned by the peer must never satisfy the actor's request.
        fixture.command(f"item replace block {POS} container.0 with {variant(16)} 13")
        fixture.command(f"item replace entity {ACTOR} hotbar.3 with minecraft:air")
        def unmatched_checkpoint():
            fixture.condition(f"if data block {POS} Items[{component_path(0, 13, 16)}]")
            fixture.condition(f"if data entity {ACTOR} Inventory[{component_path(0, 3, 32)}]")
            fixture.condition(f"unless data entity {ACTOR} Inventory[{{Slot:2b}}]")
            fixture.condition(f"unless data entity {ACTOR} Inventory[{{Slot:3b}}]")
            fixture.condition(f"if data entity {PEER} Inventory[{component_path(0, 4, 16)}]")
            inventory_count(actor, ingredient, 3)
            inventory_count(peer, ingredient, 4)
            fixture.slot(1, "coal", 0)
            fixture.slot(2, output, 0)
        unmatched_checkpoint()
        result["jei_component_unmatched_route"] = request_transfer(maximum=True)
        start = fixture.game_time()
        deadline = time.monotonic() + 15
        while True:
            unmatched_checkpoint()
            elapsed = fixture.game_time() - start
            if elapsed >= 40:
                break
            require(time.monotonic() < deadline, "Server did not advance during unmatched component transfer")
            time.sleep(0.2)
        result["jei_component_unmatched_observed_ticks"] = elapsed
        mark("jei_component_unmatched_actor_does_not_use_peer_inventory")

        # Empty lane, no matching actor ingredient at all: neither normal
        # nor maximum JEI transfer may synthesize an item or borrow the
        # peer's stack. Give the actor an unrelated item to verify it is
        # not removed as a side effect of a failed transfer.
        fixture.command(f"item replace block {POS} container.0 with minecraft:air")
        fixture.command(f"item replace entity {ACTOR} hotbar.0 with minecraft:{incompatible} 3")
        def missing_source_checkpoint():
            fixture.slot(0, ingredient, 0)
            fixture.condition(f"unless data block {POS} Items[{{Slot:0b}}]")
            fixture.slot(1, "coal", 0)
            fixture.slot(2, output, 0)
            fixture.condition(f'if data entity {ACTOR} Inventory[{{Slot:0b,id:"minecraft:{incompatible}",count:3}}]')
            fixture.condition(f"if data entity {PEER} Inventory[{component_path(0, 4, 16)}]")
            inventory_count(actor, ingredient, 0)
            inventory_count(actor, incompatible, 3)
            inventory_count(peer, ingredient, 4)

        for maximum in (False, True):
            label = "max" if maximum else "normal"
            missing_source_checkpoint()
            result[f"jei_missing_source_{label}_route"] = request_transfer(maximum=maximum)
            start = fixture.game_time()
            deadline = time.monotonic() + 15
            while True:
                missing_source_checkpoint()
                elapsed = fixture.game_time() - start
                if elapsed >= 40:
                    break
                require(time.monotonic() < deadline,
                        "Server did not advance during missing-source transfer")
                time.sleep(0.2)
            result[f"jei_missing_source_{label}_observed_ticks"] = elapsed
            mark(f"jei_missing_source_{label}_does_not_borrow_peer_items")

        # Positive maximum transfer into an empty lane: unlike the earlier
        # 60/64 case, this must create the input stack, not extend one.
        # Actor has 70 plain ingredients spread across two slots; the peer
        # retains its independent component-bearing stack. No fuel is present.
        fixture.command(f"item replace entity {ACTOR} hotbar.0 with minecraft:{ingredient} 40")
        fixture.command(f"item replace entity {ACTOR} hotbar.2 with minecraft:{ingredient} 30")
        fixture.condition(f"unless data block {POS} Items[{{Slot:0b}}]")
        inventory_count(actor, ingredient, 70)
        inventory_count(peer, ingredient, 4)
        result["jei_empty_max_fill_route"] = request_transfer(maximum=True)
        eventually(f'if data block {POS} Items[{{Slot:0b,id:"minecraft:{ingredient}",count:64}}]')
        inventory_count(actor, ingredient, 6)
        inventory_count(peer, ingredient, 4)
        fixture.condition(f"if data entity {PEER} Inventory[{component_path(0, 4, 16)}]")
        fixture.slot(1, "coal", 0)
        fixture.slot(2, output, 0)
        mark("jei_empty_max_creates_full_stack_from_two_actor_sources")
        result["jei_empty_max_retry_route"] = request_transfer(maximum=True)
        start = fixture.game_time()
        deadline = time.monotonic() + 15
        while True:
            fixture.slot(0, ingredient, 64)
            fixture.slot(1, "coal", 0)
            fixture.slot(2, output, 0)
            inventory_count(actor, ingredient, 6)
            inventory_count(peer, ingredient, 4)
            fixture.condition(f"if data entity {PEER} Inventory[{component_path(0, 4, 16)}]")
            elapsed = fixture.game_time() - start
            if elapsed >= 40:
                break
            require(time.monotonic() < deadline,
                    "Server did not advance during empty-max retry")
            time.sleep(0.2)
        result["jei_empty_max_retry_observed_ticks"] = elapsed
        mark("jei_empty_max_retry_preserves_full_lane_and_both_inventories")

        # The empty-lane seed comes from the first matching actor stack.
        # Verify that its non-default cap and components survive creation of
        # a new destination stack, rather than just extending an existing one.
        fixture.command(f"item replace block {POS} container.0 with minecraft:air")
        fixture.command(f"item replace entity {ACTOR} hotbar.0 with {variant(16)} 10")
        fixture.command(f"item replace entity {ACTOR} hotbar.2 with {variant(32)} 3")
        fixture.command(f"item replace entity {ACTOR} hotbar.3 with {variant(16)} 10")
        fixture.condition(f"unless data block {POS} Items[{{Slot:0b}}]")
        fixture.condition(f"if data entity {ACTOR} Inventory[{component_path(0, 10, 16)}]")
        fixture.condition(f"if data entity {ACTOR} Inventory[{component_path(2, 3, 32)}]")
        fixture.condition(f"if data entity {ACTOR} Inventory[{component_path(3, 10, 16)}]")
        inventory_count(actor, ingredient, 23)
        inventory_count(peer, ingredient, 4)
        result["jei_empty_component_max_fill_route"] = request_transfer(maximum=True)
        eventually(f"if data block {POS} Items[{component_path(0, 16, 16)}]")

        def empty_component_checkpoint():
            fixture.condition(f"if data block {POS} Items[{component_path(0, 16, 16)}]")
            fixture.condition(f"unless data entity {ACTOR} Inventory[{{Slot:0b}}]")
            fixture.condition(f"if data entity {ACTOR} Inventory[{component_path(2, 3, 32)}]")
            fixture.condition(f"if data entity {ACTOR} Inventory[{component_path(3, 4, 16)}]")
            fixture.condition(f"if data entity {PEER} Inventory[{component_path(0, 4, 16)}]")
            inventory_count(actor, ingredient, 7)
            inventory_count(peer, ingredient, 4)
            fixture.slot(1, "coal", 0)
            fixture.slot(2, output, 0)

        empty_component_checkpoint()
        mark("jei_empty_component_max_creates_capped_matching_stack")
        result["jei_empty_component_max_retry_route"] = request_transfer(maximum=True)
        start = fixture.game_time()
        deadline = time.monotonic() + 15
        while True:
            empty_component_checkpoint()
            elapsed = fixture.game_time() - start
            if elapsed >= 40:
                break
            require(time.monotonic() < deadline,
                    "Server did not advance during empty component-max retry")
            time.sleep(0.2)
        result["jei_empty_component_max_retry_observed_ticks"] = elapsed
        mark("jei_empty_component_max_retry_preserves_components_and_both_inventories")
        fixture.command(f"item replace entity {ACTOR} hotbar.3 with minecraft:air")

        # Restore the original one-ingredient fixture for the existing
        # end-to-end non-max cooking, extraction and duplication assertions.
        fixture.command(f"item replace entity {ACTOR} hotbar.0 with minecraft:{ingredient} 1")
        fixture.command(f"item replace entity {ACTOR} hotbar.2 with minecraft:air")
        fixture.command(f"item replace entity {PEER} hotbar.0 with minecraft:air")
        inventory_count(actor, ingredient, 1)
        inventory_count(peer, ingredient, 0)
        fixture.command(f"item replace block {POS} container.0 with minecraft:air")
        fixture.slot(0, ingredient, 0)
        # Same recipe and inventory must now succeed after capacity is freed.
        result["jei_transfer_route"] = request_transfer()
        eventually(f'if data block {POS} Items[{{Slot:0b,id:"minecraft:{ingredient}",count:1}}]')
        inventory_count(actor, ingredient, 0)
        inventory_count(peer, ingredient, 0)
        mark("jei_actual_player_ingredient_transfer")

    try:
        if args.jei_world_fuels or args.stack_partners:
            (actor.directory / "options.txt").write_text("tutorialStep:none\nchatVisibility:2\n", encoding="ascii")
            result.update(native_sources=pair, jei_observer=False)
            if args.jei_world_fuels:
                write_pack(fixture.world / "world")
            if args.stack_partners:
                from hosted_silver import install, named_menu, race, shared_page, verify_sessions
                (peer.directory / "options.txt").write_bytes((actor.directory / "options.txt").read_bytes())
                result["partners"] = install(args.stack_partners, pair, fixture, (actor, peer))
                if args.depths:
                    from hosted_depths import install as install_depths
                    require(pair in (REOPEN, TRIO15, GUIDE_TRIO), "The optional recipes require pack 14 or 15")
                    result["extra_packages"] = install_depths(
                        args.depths, fixture.world, actor.directory, peer.directory)
                if args.wsl_distro:
                    result["classification"] = "Offline WSL dedicated server and two rendered Windows survival clients"
                elif args.launcher:
                    result["classification"] = "Offline launcher server and two rendered survival clients"
                elif args.installed_server:
                    result["classification"] = "Installed native build in dedicated mode and two rendered survival clients"
                else:
                    result["classification"] = "Offline dedicated server and two rendered survival clients"
        if args.server_hints:
            config = fixture.world / "config/ironfurnaces_foundry.json"
            config.parent.mkdir(exist_ok=True)
            with config.open("x", encoding="utf-8") as stream:
                json.dump({"furnaces": {"gold_furnace": {"speed": 41}},
                           "misc": {"lightupdates": False}}, stream)
        fixture.start()
        fixture.seed("iron", count=1)
        # Reset the seeded ingredients before either player connects.
        fixture.command(f"item replace block {POS} container.0 with minecraft:air")
        fixture.command(f"item replace block {POS} container.1 with minecraft:air")
        fixture.slot(0, "raw_iron", 0)
        fixture.slot(1, "coal", 0)
        fixture.slot(2, output, 0)
        if mode != "smelting":
            augment = f"ironfurnaces:augment_{mode}"
            fixture.command(f"item replace block {POS} container.3 with {augment} 1")
            fixture.condition(f'if data block {POS} Items[{{Slot:3b,id:"{augment}",count:1}}]')
            mark("fixture_recipe_augment_installed")
        fixture.command("fill 2 199 -1 6 199 5 minecraft:stone")
        fixture.command("tick unfreeze")
        for client in (actor, peer):
            client.start()
            client.until(lambda state: bool(state.get("server") and state.get("player")),
                         timeout=args.join_timeout)
            fixture.condition(f"if entity @a[name={client.name}]")
            fixture.command(f"gamemode survival {client.name}")
            fixture.command(f"clear {client.name}")
        mark("two_clients_joined")
        if args.stack_partners and args.jei_world_fuels and pair in (NAMES, REOPEN, TRIO15, GUIDE_TRIO):
            result["named_frames"] = named_menu(fixture, actor, peer)
            mark("two_open_named_furnace_menus")
            if pair in (REOPEN, TRIO15, GUIDE_TRIO):
                result["shared_page"] = shared_page(fixture, actor, peer, eventually)
                mark("shared_tab_retained_then_reset_both_orders")
                if args.depths:
                    from hosted_depths import progression
                    result["depths"] = progression(fixture, actor, peer, eventually)
                    mark("both_players_crafted_and_applied_upgrades_without_losing_inputs")
        if args.furnace_light:
            from test_furnace_light import multiplayer
            result["light"] = multiplayer(fixture, actor, peer, args.run_dir if args.server_hints else None)
            mark("server_light_setting_reaches_both_clients")
            result.update(status="passed", simultaneous_clients=2,
                          classification="Offline server lighting, rendered actor and headless peer")
            return
        if args.rainbow_owners:
            from test_rainbow_owners import exercise
            def prepare_return(client):
                from hosted_silver import install_client
                require(install_client(args.stack_partners, pair, client.directory) == result["partners"],
                        "Changed reconnect partners")
                if args.depths:
                    require(install_depths(args.depths, client.directory) == result["extra_packages"],
                            "Changed reconnect content")

            result["rainbow"] = exercise(fixture, actor, peer, mark,
                                         prepare_return if args.stack_partners else None)
            result.update(status="passed", simultaneous_clients=2)
            return
        iron_recipe = "iron_ingot_from_smelting_raw_iron"
        gold_recipe = "gold_ingot_from_smelting_raw_gold"
        if args.spectator_menu:
            from test_spectator_menu import exercise
            for client in (actor, peer):
                reset_recipe(client, gold_recipe)
            result["spectator"] = exercise(fixture, actor, peer, mark, gold_recipe,
                                           take_recipe, eventually, inventory_count)
            check_gui_atlas()
            result.update(status="passed", simultaneous_clients=2, ingredient="raw_gold",
                          output="gold_ingot", classification="Two rendered offline clients, spectator and survival")
            return
        if args.verify_recipe_awards:
            for client in (actor, peer):
                reset_recipe(client, iron_recipe)
                reset_recipe(client, gold_recipe)
            mark("positive_and_negative_recipe_controls")
        fixture.command(f"tp {ACTOR} 4.5 200 0.5")
        fixture.command(f"tp {PEER} 4.5 200 4.5" if args.contested_restart else f"tp {PEER} 6.5 200 4.5")
        fixture.command(f"item replace entity {ACTOR} hotbar.0 with minecraft:{ingredient} 1")
        fixture.command(f"item replace entity {ACTOR} hotbar.1 with minecraft:coal 1")
        inventory_count(actor, ingredient, 1)
        inventory_count(actor, "coal", 1)
        actor.ctl("interact", "4", "200", "2", "north")
        actor.until(lambda state: state.get("screen") not in (None, "", "playing"))
        result["opened_menu"] = actor.ctl("menu")
        mark("player_opened_menu")
        if args.jei_world_fuels:
            result["world_fuels"] = hosted(fixture, actor, mark, peer if args.stack_partners else None)
            for client in (actor, peer):
                require(client.process.poll() is None, "Client exited during reload")
                fixture.condition(f"if entity @a[name={client.name}]")
                inventory_count(client, ingredient, int(client is actor))
                inventory_count(client, "coal", int(client is actor))
            mark("both_clients_online_after_reload_and_inventories_intact")
            if args.stack_partners:
                result["silver"] = race(fixture, actor, peer, mark, eventually)
                if pair in (STOCK, HINTS, NOTICE_PAIR, PAGES, SWAPS, NAMES, REOPEN, TRIO15, GUIDE_TRIO):
                    for attempt in result["silver"]["attempts"]:
                        require(attempt["initial_client_counts"] in ([0, 0], attempt["server_counts"]),
                                ("Premature client inventory change", attempt))
                    mark("no_simultaneous_client_claims")
            check_gui_atlas()
            result.update(status="passed", simultaneous_clients=2)
            return
        if args.jei_generator:
            from test_jei_generator import check_generator_pages
            result["jei_observer"] = not args.viewer_replay
            result["generator"] = check_generator_pages(
                fixture, actor, jei_click, jei_hit, jei_wait, jei_text, mark, args.viewer_replay)
            check_gui_atlas()
            result.update(status="passed", simultaneous_clients=2)
            return
        # Native furnace GUI uses hotbar IDs 0/1 and output ID 302,
        # matching the existing integrated-world menu smoke test.
        if args.jei:
            jei_transfer()
            # Close the recipe overlay, not the furnace, before moving fuel.
            actor.ctl("key", "escape", "tap")
        else:
            actor.ctl("click-slot", "0", "shift")
            eventually(f'if data block {POS} Items[{{Slot:0b,id:"minecraft:raw_iron",count:1}}]')
            inventory_count(actor, "raw_iron", 0)
            mark("player_input_transfer")
        actor.ctl("click-slot", "1", "shift")
        eventually(f"unless items entity {ACTOR} hotbar.1 minecraft:coal")
        inventory_count(actor, "coal", 0)
        eventually(f'if data block {POS} Items[{{Slot:2b,id:"minecraft:{output}",count:1}}]')
        fixture.slot(0, ingredient, 0)
        mark("player_fuel_transfer_and_recipe")
        actor.ctl("click-slot", "302", "shift")
        eventually(f"unless data block {POS} Items[{{Slot:2b}}]")
        inventory_count(actor, output, 1)
        inventory_count(peer, output, 0)
        mark("player_result_extraction_and_peer_isolation")
        actor.ctl("close")
        fixture.command("tick freeze")
        fixture.sprint(320)
        fixture.slot(2, output, 0)
        fixture.command("tick unfreeze")
        inventory_count(actor, output, 1)
        inventory_count(peer, output, 0)
        for client in (actor, peer):
            fixture.condition(f"if entity @a[name={client.name}]")
        mark("no_duplicate_after_320_ticks")
        if args.verify_recipe_awards:
            take_recipe(actor, iron_recipe, True)
            take_recipe(peer, iron_recipe, False)
            take_recipe(actor, iron_recipe, False)
            mark("only_iron_recipient_learned_smelting")
        check_gui_atlas()
        if args.factory_auto_split:
            # Command setup only; both setting changes below are real rendered
            # mouse clicks and the dedicated server is the authoritative oracle.
            fixture.command("tick freeze")
            fixture.factory_fixture()
            fixture.condition(f"if data block {POS} {{AutoSplit:0,energy:0}}")
            fixture.command(f"item replace block {POS} container.9 with minecraft:raw_iron 5")
            fixture.sprint(20)
            fixture.slot(9, "raw_iron", 5)
            fixture.slot(10, "raw_iron", 0)
            fixture.command("tick unfreeze")

            def open_factory():
                actor.ctl("interact", "4", "200", "2", "north")
                actor.until(lambda state: state.get("screen") not in (None, "", "playing"))
                deadline = time.monotonic() + 30
                while time.monotonic() < deadline:
                    ui = actor.ctl("ui")
                    nodes = {n["id"]: n for n in ui["widgets"]}
                    if all(f"slot-{i}" in nodes for i in (309, 310)):
                        a, b = (nodes[f"slot-{i}"]["bounds"] for i in (309, 310))
                        # Active iron lanes 2/3 have layout positions (70,6)
                        # and (91,6). Resolve the rendered GUI origin rather
                        # than assuming a window size or GUI scale.
                        require(abs(b[0] - a[0] - 21) < 0.5 and abs(b[1] - a[1]) < 0.5,
                                ("Unexpected factory slot layout", a, b))
                        return a[0] - 70, a[1] - 6
                    time.sleep(0.2)
                raise AssertionError("Rendered factory lanes did not appear")

            def click_split(origin, relative):
                x, y = (int(round(o + d)) for o, d in zip(origin, relative))
                actor.ctl("click-at", str(x), str(y))
                return [x, y]

            origin = open_factory()
            def setting(x, y, expected, *, right=False):
                # Each state change needs a click and a server observation.
                px, py = (str(round(o + d)) for o, d in zip(origin, (x, y)))
                actor.ctl("click-at", px, py, *(["right"] if right else []))
                eventually(f"if data block {POS} {{{expected}}}")

            def check_page(visible, hidden):
                deadline = time.monotonic() + 15
                while time.monotonic() < deadline:
                    ids = {w["id"] for w in actor.ctl("ui")["widgets"]}
                    if (all(f"slot-{n}" in ids for n in visible)
                            and all(f"slot-{n}" not in ids for n in hidden)):
                        return
                    time.sleep(0.2)
                raise AssertionError(("Stale tab layout", visible, hidden, sorted(ids)))

            augments, lanes = (303, 304, 305), (309, 310, 315, 316)
            setting(166, 9, "AugmentTab:1")
            check_page(augments, lanes)
            setting(166, 9, "AugmentTab:0")
            check_page(lanes, augments)
            mark("rendered_augment_tab_exchanges_visible_slots")
            for x, key in ((205, "AutoInput"), (251, "AutoOutput")):
                for value in (1, 0):
                    setting(x, 67, f"{key}:{value}")
            mark("rendered_automatic_input_output_toggle_both_ways")
            for mode in (1, 2, 3, 4):
                setting(192 + 18 * mode, 97, f"RedstoneMode:{mode}")
            for value in range(1, 16):
                setting(263, 116, f"RedstoneValue:{value}")
            setting(263, 116, "RedstoneValue:15")
            setting(193, 116, "RedstoneValue:14")
            for value in range(13, -1, -1):
                setting(193, 116, f"RedstoneValue:{value}")
            setting(193, 116, "RedstoneValue:0")
            setting(192, 97, "RedstoneMode:0,RedstoneValue:0")
            mark("rendered_five_redstone_modes_and_bounded_value")
            sides_off = ",".join(f"Side{n}:0" for n in range(6))
            setting(228, 136, sides_off)
            for side in range(6):
                x, y = 198 + 30 * (side % 3), 29 + 18 * (side // 3)
                for value in (1, 2, 3, 4, 0):
                    setting(x, y, f"Side{side}:{value}")
                for value in (4, 3, 2, 1):
                    setting(x, y, f"Side{side}:{value}", right=True)
            fixture.condition(f"if data block {POS} {{Side0:1,Side1:1,Side2:1,Side3:1,Side4:1,Side5:1}}")
            setting(228, 136, sides_off)
            fixture.slot(9, "raw_iron", 5)
            fixture.slot(10, "raw_iron", 0)
            mark("rendered_six_faces_forward_reverse_reset_keeps_inventory")
            main_click = click_split(origin, (16, 63))
            eventually(f"if data block {POS} {{AutoSplit:1}}")
            eventually(f'if data block {POS} Items[{{Slot:9b,id:"minecraft:raw_iron",count:3}}]')
            fixture.slot(10, "raw_iron", 2)
            mark("rendered_main_auto_split_enables_uneven_distribution")
            actor.ctl("close")
            fixture.command("tick freeze")
            for client in (actor, peer):
                client.stop()
                fixture.condition(f"unless entity @a[name={client.name}]")
            fixture.stop()
            fixture.start()
            fixture.condition(f"if data block {POS} {{AutoSplit:1,energy:0}}")
            fixture.slot(9, "raw_iron", 3)
            fixture.slot(10, "raw_iron", 2)
            mark("auto_split_setting_and_uneven_distribution_persist_after_restart")
            fixture.command("tick unfreeze")
            # Keep control socket paths below the Unix-domain socket limit.
            actor = LoopbackClient(args, fixture, ACTOR, "-sra", rendered=True)
            peer = LoopbackClient(args, fixture, PEER, "-srb")
            for client in (actor, peer):
                client.start()
                client.until(lambda state: bool(state.get("server") and state.get("player")))
                fixture.condition(f"if entity @a[name={client.name}]")
            fixture.command(f"tp {ACTOR} 4.5 200 0.5")
            origin = open_factory()
            panel_click = click_split(origin, (228, 154))
            eventually(f"if data block {POS} {{AutoSplit:0}}")
            actor.ctl("close")
            fixture.command("tick freeze")
            for slot, count in ((9, 1), (10, 6)):
                fixture.command(f"item replace block {POS} container.{slot} with minecraft:raw_iron {count}")
            fixture.sprint(320)
            fixture.slot(9, "raw_iron", 1)
            fixture.slot(10, "raw_iron", 6)
            fixture.slot(15, "iron_ingot", 0)
            fixture.slot(16, "iron_ingot", 0)
            fixture.condition(f"if data block {POS} {{AutoSplit:0,energy:0}}")
            fixture.command("tick unfreeze")
            inventory_count(actor, output, 1)
            inventory_count(peer, output, 0)
            mark("rendered_panel_auto_split_disables_redistribution_and_preserves_items")
            result["factory_auto_split"] = {
                "main_click": main_click, "panel_click": panel_click,
                "disabled_initial": [5, 0], "enabled": [3, 2],
                "after_restart": [3, 2], "disabled_after_320_ticks": [1, 6],
                "energy": 0, "outputs": 0,
            }

            # Java split(false, ...) returns when all active lanes are occupied.
            # No FE and no output isolate ordinary tick scheduling from the
            # separate full split on recipe completion. Re-enable via the UI.
            origin = open_factory()
            enable_again_click = click_split(origin, (16, 63))
            eventually(f"if data block {POS} {{AutoSplit:1}}")
            actor.ctl("close")
            fixture.command("tick freeze")
            for slot, count in ((9, 1), (10, 6)):
                fixture.command(f"item replace block {POS} container.{slot} with minecraft:raw_iron {count}")
                fixture.slot(slot, "raw_iron", count)
            fixture.condition(f"if data block {POS} {{AutoSplit:1,energy:0}}")
            fixture.sprint(20)
            # Capture actual server data before the strict assertions so the
            # failure artifact distinguishes a scheduling mismatch from setup.
            result["factory_auto_split"]["occupied_lanes_idle"] = {
                "enable_again_click": enable_again_click,
                "initial": [1, 6], "java_expected": [1, 6],
                "ticks": 20, "energy": 0,
                "server_items": fixture.command(f"data get block {POS} Items"),
            }
            fixture.condition(f"if data block {POS} {{AutoSplit:1,energy:0}}")
            fixture.slot(15, "iron_ingot", 0)
            fixture.slot(16, "iron_ingot", 0)
            fixture.slot(9, "raw_iron", 1)
            fixture.slot(10, "raw_iron", 6)
            mark("enabled_auto_split_preserves_occupied_lanes_without_completion")
            fixture.command("tick unfreeze")
        if args.contested_restart:
            fixture.command("tick freeze")
            for client in (actor, peer):
                client.stop()
            for name in (ACTOR, PEER):
                fixture.condition(f"unless entity @a[name={name}]")
            other = "5 200 2"
            for pos in (POS, other):
                fixture.command(f"setblock {pos} minecraft:air")
                fixture.command(f"setblock {pos} ironfurnaces:iron_furnace")
            fixture.sprint(1)
            for pos in (POS, other):
                fixture.command(f"item replace block {pos} container.0 with minecraft:raw_gold 1")
                fixture.command(f"item replace block {pos} container.1 with minecraft:coal 1")
            fixture.sprint(57)

            def pending():
                for pos in (POS, other):
                    fixture.condition(f"if data block {pos} {{CookTime:57,BurnTime:1224}}")
                    fixture.slot(0, "raw_gold", 1, pos)
                    fixture.slot(2, "gold_ingot", 0, pos)
            pending()
            fixture.stop()
            fixture.start()
            pending()
            mark("both_pending_after_server_restart")
            fixture.sprint(103)
            for pos in (POS, other):
                fixture.slot(0, "raw_gold", 0, pos)
                fixture.slot(2, "gold_ingot", 1, pos)
            mark("two_simultaneous_recipes_completed")
            fixture.command("tick unfreeze")
            actor = LoopbackClient(args, fixture, ACTOR, "-return-a", rendered=True)
            peer = LoopbackClient(args, fixture, PEER, "-return-b", rendered=True)
            for client in (actor, peer):
                client.start()
                client.until(lambda state: bool(state.get("server") and state.get("player")))
                fixture.condition(f"if entity @a[name={client.name}]")
                inventory_count(client, output, int(client is actor))
                inventory_count(client, "gold_ingot", 0)
                client.ctl("interact", "4", "200", "2", "north" if client is actor else "south")
                client.until(lambda state: state.get("screen") not in (None, "", "playing"))
            mark("returning_players_retained_distinct_inventories_and_opened_shared_menu")
            if args.verify_recipe_awards:
                for client in (actor, peer):
                    take_recipe(client, gold_recipe, False)
            with ThreadPoolExecutor(max_workers=2) as pool:
                list(pool.map(lambda c: c.ctl("click-slot", "302", "shift"), (actor, peer)))
            eventually(f"unless data block {POS} Items[{{Slot:2b}}]")
            fixture.command("tick freeze")
            fixture.sprint(320)
            fixture.command("tick unfreeze")
            fixture.slot(2, "gold_ingot", 0)
            fixture.slot(2, "gold_ingot", 1, other)
            winners = [c for c in (actor, peer) if fixture.probe_condition(
                f'if data entity {c.name} Inventory[{{id:"minecraft:gold_ingot",count:1}}]')[0]]
            require(len(winners) == 1, "Expected a single recipient")
            for client in (actor, peer):
                inventory_count(client, "gold_ingot", int(client in winners))
                inventory_count(client, output, int(client is actor))
                if client not in winners:
                    fixture.condition(f'unless data entity {client.name} Inventory[{{id:"minecraft:gold_ingot"}}]')
            if args.verify_recipe_awards:
                for client in (actor, peer):
                    take_recipe(client, gold_recipe, client in winners)
                    take_recipe(client, gold_recipe, False)
                mark("only_contested_gold_recipient_learned_after_restart")
            result["contested_recipient"] = winners[0].name
            mark("two_rendered_clients_contested_one_result_no_duplicate_after_320_ticks")
            if args.verify_recipe_awards:
                # The other furnace still holds its independently cooked gold
                # result. Exercise a real successful click followed by logout
                # before any additional world tick, not a synthetic NBT award.
                for client in (actor, peer):
                    client.ctl("close")
                    take_recipe(client, gold_recipe, False)
                # A rejected shift-click by a second player with no compatible
                # destination must not claim the other furnace's bank. Use a
                # rendered client and the same real result for the subsequent
                # successful extraction/disconnect control.
                bank = 'RecipesUsed."minecraft:' + gold_recipe + '"'
                bank_one = f'{{RecipesUsed:{{"minecraft:{gold_recipe}":1}}}}'
                fixture.command(f"tp {PEER} 5.5 200 4.5")
                fixture.command(f"clear {PEER}")
                for group, size in (("hotbar", 9), ("inventory", 27)):
                    for index in range(size):
                        fixture.command(
                            f"item replace entity {PEER} {group}.{index} with minecraft:cobblestone 64")
                inventory_count(peer, "cobblestone", 2304)
                full_counts = peer.ctl("inventory")["counts"]

                def rejected_checkpoint():
                    fixture.slot(2, "gold_ingot", 1, other)
                    fixture.condition(f"if data block {other} {bank_one}")
                    fixture.condition(f"unless data block {other} PendingExtraction")
                    fixture.condition(f"unless data block {other} FoundryRecipePlayer")
                    for slot in range(36):
                        fixture.condition(
                            f'if data entity {PEER} Inventory[{{Slot:{slot}b,id:"minecraft:cobblestone",count:64}}]')
                    require(peer.ctl("inventory")["counts"] == full_counts,
                            "Rejected shift-click changed the full player inventory")
                    inventory_count(actor, "gold_ingot", int(actor in winners))
                    for client in (actor, peer):
                        take_recipe(client, gold_recipe, False)

                peer.ctl("interact", "5", "200", "2", "south")
                peer.until(lambda state: state.get("screen") not in (None, "", "playing"))
                fixture.command("tick freeze")
                rejected_checkpoint()
                rejected_tick = fixture.game_time()
                peer.ctl("click-slot", "302", "shift")
                # Give the rendered client time to send the click while the
                # world is frozen, then check again after actual server ticks.
                time.sleep(1)
                require(fixture.game_time() == rejected_tick,
                        "World advanced during rejected extraction")
                rejected_checkpoint()
                fixture.sprint(4)
                rejected_checkpoint()
                result["full_inventory_rejection"] = {
                    "actor": peer.name, "slot": 302, "incompatible_items": 2304,
                    "frozen_tick": rejected_tick, "subsequent_ticks": 4,
                    "remaining_output": 1, "remaining_recipe_bank": 1,
                    "pending_extraction": False, "recipe_awards": 0,
                }
                mark("full_inventory_shift_click_preserves_output_recipe_bank_and_both_players")
                peer.ctl("close")
                fixture.command(f"clear {PEER}")
                if peer in winners:
                    fixture.command(f"item replace entity {PEER} hotbar.0 with minecraft:gold_ingot 1")
                inventory_count(peer, "cobblestone", 0)
                inventory_count(peer, "gold_ingot", int(peer in winners))
                fixture.command("tick unfreeze")
                fixture.command(f"tp {ACTOR} 5.5 200 0.5")
                actor.ctl("interact", "5", "200", "2", "north")
                actor.until(lambda state: state.get("screen") not in (None, "", "playing"))
                fixture.condition(f"if data block {other} {bank}")
                before = int(actor in winners)
                fixture.command("tick freeze")
                # Simulate a saved bank from a changed datapack: a real
                # cooked gold recipe plus a now non-cooking and a missing ID.
                # Positive give/take controls prove the crafting ID is valid
                # and neither player knows it before the output click.
                for client in (actor, peer):
                    reset_recipe(client, "crafting_table")
                stale_bank = (
                    '{RecipesUsed:{"minecraft:' + gold_recipe + '":1,'
                    '"minecraft:crafting_table":1,"foundry_qa:missing_recipe":1}}'
                )
                fixture.command(f"data merge block {other} {stale_bank}")
                fixture.condition(f"if data block {other} {stale_bank}")
                frozen = fixture.game_time()
                actor.ctl("click-slot", "302", "shift")
                eventually(f"unless data block {other} Items[{{Slot:2b}}]")
                inventory_count(actor, "gold_ingot", before + 1)
                inventory_count(peer, "gold_ingot", 1 - before)
                require(fixture.game_time() == frozen,
                        "World advanced during frozen extraction; logout window not established")
                result["disconnect_award"] = {
                    "frozen_tick": frozen,
                    "bank_pending_after_click": fixture.probe_condition(
                        f"if data block {other} {bank}")[0],
                    "pending_extraction_after_click": fixture.probe_condition(
                        f"if data block {other} PendingExtraction")[0],
                    "actor_gold_before": before,
                    "actor_gold_after_click": before + 1,
                }
                # Recipe ownership has already been awarded synchronously, but
                # the XP bank must still belong to the pending furnace tick.
                fixture.condition(f"if data block {other} {bank}")
                fixture.condition(f"if data block {other} PendingExtraction")
                fixture.condition(f"unless data block {other} FoundryRecipePlayer")
                for client in (actor, peer):
                    take_recipe(client, "crafting_table", False)
                mark("stale_non_cooking_bank_does_not_unlock_before_tick")
                mark("recipe_recipient_settled_before_tick_xp_bank_pending")
                actor.stop()
                deadline = time.monotonic() + 30
                while not fixture.probe_condition(f"unless entity @a[name={ACTOR}]")[0]:
                    require(time.monotonic() < deadline,
                            "Actor did not leave while world was frozen")
                    time.sleep(0.2)
                require(fixture.game_time() == frozen,
                        "World advanced before logout; pending-award window not established")
                fixture.condition(f"if entity @a[name={PEER}]")
                mark("successful_extraction_then_logout_without_world_tick")
                fixture.sprint(1)
                result["disconnect_award"]["bank_pending_after_offline_tick"] = (
                    fixture.probe_condition(f"if data block {other} {bank}")[0])
                require(not result["disconnect_award"]["bank_pending_after_offline_tick"],
                        "Offline furnace tick did not settle the bank")
                fixture.condition(f"unless data block {other} PendingExtraction")
                fixture.condition(f"unless data block {other} FoundryRecipePlayer")
                mark("offline_tick_consumed_recipe_bank_and_pending_markers")
                fixture.command("tick unfreeze")
                actor = LoopbackClient(args, fixture, ACTOR, "-award-rejoin", rendered=True)
                actor.start()
                actor.until(lambda state: bool(state.get("server") and state.get("player")))
                fixture.condition(f"if entity @a[name={ACTOR}]")
                inventory_count(actor, "gold_ingot", before + 1)
                inventory_count(peer, "gold_ingot", 1 - before)
                fixture.command("tick freeze")
                fixture.sprint(320)
                fixture.command("tick unfreeze")
                fixture.slot(2, "gold_ingot", 0, other)
                inventory_count(actor, "gold_ingot", before + 1)
                inventory_count(peer, "gold_ingot", 1 - before)
                take_recipe(peer, gold_recipe, False)
                # Java unlockRecipes awards to the extracting ServerPlayer
                # before clearing the bank. Rejoining must not lose the award.
                take_recipe(actor, gold_recipe, True)
                fixture.command("tick freeze")
                fixture.sprint(320)
                fixture.command("tick unfreeze")
                take_recipe(actor, gold_recipe, False)
                take_recipe(peer, gold_recipe, False)
                fixture.condition(f"unless data block {other} {bank}")
                fixture.condition(f"unless data block {other} PendingExtraction")
                fixture.condition(f"unless data block {other} FoundryRecipePlayer")
                for client in (actor, peer):
                    take_recipe(client, "crafting_table", False)
                fixture.condition(f"unless data block {other} RecipesUsed")
                mark("stale_recipe_bank_cleared_without_unrelated_unlock_after_reconnect")
                mark("logout_recipe_award_preserved_only_for_recipient")

                # A partially fitting shift-click is a successful extraction,
                # unlike the full-inventory rejection above. Cook two new
                # results normally; allow the peer to accept exactly one.
                for client in (actor, peer):
                    client.ctl("close")
                    fixture.command(f"clear {client.name}")
                    reset_recipe(client, gold_recipe)
                fixture.command("tick freeze")
                fixture.command(f"setblock {other} minecraft:air")
                fixture.command(f"setblock {other} ironfurnaces:iron_furnace")
                fixture.sprint(1)
                fixture.command(f"item replace block {other} container.0 with minecraft:raw_gold 2")
                fixture.command(f"item replace block {other} container.1 with minecraft:coal 1")
                fixture.sprint(320)
                fixture.slot(0, "raw_gold", 0, other)
                fixture.slot(2, "gold_ingot", 2, other)
                fixture.condition(f'if data block {other} {{RecipesUsed:{{"minecraft:{gold_recipe}":2}}}}')
                for group, size in (("hotbar", 9), ("inventory", 27)):
                    for index in range(size):
                        item = "gold_ingot 63" if group == "hotbar" and index == 0 else "cobblestone 64"
                        fixture.command(f"item replace entity {PEER} {group}.{index} with minecraft:{item}")
                inventory_count(peer, "gold_ingot", 63)
                inventory_count(peer, "cobblestone", 2240)
                fixture.command("tick unfreeze")
                fixture.command(f"tp {PEER} 5.5 200 4.5")
                peer.ctl("interact", "5", "200", "2", "south")
                peer.until(lambda state: state.get("screen") not in (None, "", "playing"))
                fixture.command("tick freeze")
                partial_tick = fixture.game_time()
                peer.ctl("click-slot", "302", "shift")
                eventually(f'if data block {other} Items[{{Slot:2b,id:"minecraft:gold_ingot",count:1}}]')
                inventory_count(peer, "gold_ingot", 64)
                inventory_count(peer, "cobblestone", 2240)
                inventory_count(actor, "gold_ingot", 0)
                require(fixture.game_time() == partial_tick, "World advanced during partial extraction")
                fixture.condition(f'if data entity {PEER} Inventory[{{Slot:0b,id:"minecraft:gold_ingot",count:64}}]')
                for slot in range(1, 36):
                    fixture.condition(
                        f'if data entity {PEER} Inventory[{{Slot:{slot}b,id:"minecraft:cobblestone",count:64}}]')
                fixture.condition(f"if data block {other} PendingExtraction")
                fixture.condition(f"unless data block {other} FoundryRecipePlayer")
                take_recipe(peer, gold_recipe, True)
                take_recipe(actor, gold_recipe, False)
                fixture.sprint(1)
                fixture.condition(f"unless data block {other} {bank}")
                fixture.condition(f"unless data block {other} PendingExtraction")
                fixture.slot(2, "gold_ingot", 1, other)
                peer.ctl("close")
                fixture.command("tick unfreeze")
                fixture.command(f"tp {ACTOR} 5.5 200 0.5")
                actor.ctl("interact", "5", "200", "2", "north")
                actor.until(lambda state: state.get("screen") not in (None, "", "playing"))
                actor.ctl("click-slot", "302", "shift")
                eventually(f"unless data block {other} Items[{{Slot:2b}}]")
                inventory_count(actor, "gold_ingot", 1)
                fixture.command("tick freeze")
                fixture.sprint(320)
                fixture.slot(2, "gold_ingot", 0, other)
                fixture.condition(f"unless data block {other} {bank}")
                fixture.condition(f"unless data block {other} PendingExtraction")
                fixture.condition(f"unless data block {other} FoundryRecipePlayer")
                fixture.command("tick unfreeze")
                inventory_count(actor, "gold_ingot", 1)
                inventory_count(peer, "gold_ingot", 64)
                take_recipe(actor, gold_recipe, False)
                take_recipe(peer, gold_recipe, False)
                result["partial_inventory_extraction"] = {
                    "recipient": peer.name, "initial_output": 2, "first_take": 1,
                    "remaining_output_after_first_take": 1, "second_take": 1,
                    "duplicate_recipe_awards": 0, "subsequent_ticks": 320,
                }
                mark("partial_inventory_shift_click_awards_once_and_preserves_remainder")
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
                if args.stack_partners and result.get("status") == "passed":
                    verify_sessions(fixture, (actor, peer))
                    if args.depths:
                        from hosted_depths import verify_offline
                        result["local_server"] = verify_offline(fixture.world, allowlist)
            except Exception as error:
                result.update(status="failed", error=str(error))
                raise
            finally:
                if args.jei:
                    for name in ("categories.txt", "tabs.txt", "station-screen.txt",
                                 "foundry-ci-hits.txt", "transfer-click.txt", "transfer-route.txt"):
                        path = jei_file(name)
                        if path:
                            (args.run_dir / ("jei-" + name)).write_bytes(path.read_bytes())
                (args.run_dir / "results.json").write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    server = ap.add_mutually_exclusive_group(required=True)
    server.add_argument("--engine", type=lambda path: Path(path).resolve())
    server.add_argument("--launcher", type=lambda path: Path(path).resolve(),
                        help="use launcher server with --client from an isolated launcher home")
    server.add_argument("--installed-server", action="store_true",
                        help="run the same installed native client in dedicated mode for a five-mod test")
    ap.add_argument("--server-tables", type=lambda path: Path(path).resolve(),
                    help="fresh scratch folder for dedicated resource tables (requires directory symlinks)")
    ap.add_argument("--server-start-timeout", type=int, default=300,
                    help="seconds to allow for dedicated server resource loading")
    for key in ("client", "ctl", "resources", "run-dir"):
        ap.add_argument("--" + key, type=lambda path: Path(path).resolve(), required=True)
    ap.add_argument("--verify-recipe-awards", action="store_true",
                    help="check recipe discovery for the winner and absence for the peer")
    ap.add_argument("--server-hints", action="store_true",
                    help="capture a gold furnace hint before and after server-only config reloads")
    ap.add_argument("--furnace-light", action="store_true",
                    help="measure the effect of a server light setting on both clients")
    ap.add_argument("--factory-auto-split", action="store_true",
                    help="test both rendered factory Auto Split buttons, distribution and restart")
    ap.add_argument("--contested-restart", action="store_true",
                    help="restart with two pending furnaces and race two rendered players for one result")
    ap.add_argument("--wsl-distro", help="Run the exported server under this WSL distribution")
    ap.add_argument("--client-games", type=lambda value: Path(value).resolve(),
                    help="fresh scratch directory for the two clients, separate from the server and logs")
    ap.add_argument("--join-timeout", type=int,
                    help="seconds to allow each client to load resources and join on first startup")
    ap.add_argument("--offscreen", action="store_true",
                    help="render the interactive clients without opening visible windows")
    ap.add_argument("--accept-eula", action="store_true")
    ap.add_argument("--rainbow-owners", action="store_true",
                    help="check two-player Rainbow ownership, disconnect and reconnect")
    ap.add_argument("--spectator-menu", action="store_true",
                    help="switch to spectator with a furnace open and check the survival recipient")
    ap.add_argument("--require-gui-atlas", action="store_true",
                    help="fail on pinned renderer diagnostics for rejected Foundry GUI atlas or sprites")
    ap.add_argument("--jei-generator", action="store_true", help="read generator FE pages and measure output")
    ap.add_argument("--depths", type=Path, help="directory with Vast Depths and foundry_depths for pack 14 or 15")
    ap.add_argument("--stack-partners", type=Path,
                    help="add Jade and Vast Ores to the native trio and race two rendered clients for silver")
    ap.add_argument("--jei-world-fuels", action="store_true", help="test a server-only fuel data pack")
    ap.add_argument("--viewer-replay", type=Path, help="replay recorded coordinates on the uninstrumented viewer")
    ap.add_argument("--jei", action="store_true",
                    help="drive the rendered JEI overlay using the read-only hitbox observer")
    ap.add_argument("--jei-mode", choices=("smelting", "blasting", "smoking"), default="smelting",
                    help="use a fresh furnace with this recipe mode")
    args = ap.parse_args()
    if args.join_timeout is not None and args.join_timeout <= 0:
        ap.error("--join-timeout must be positive")
    if args.server_start_timeout <= 0:
        ap.error("--server-start-timeout must be positive")
    if args.installed_server and not args.stack_partners:
        ap.error("--installed-server requires --stack-partners with exact native source checks")
    if args.server_tables and args.wsl_distro:
        ap.error("--server-tables needs a local server")
    if args.client_games and args.server_tables and (
            args.server_tables.is_relative_to(args.client_games)
            or args.client_games.is_relative_to(args.server_tables)):
        ap.error("Use separate directories for --client-games and --server-tables")
    if args.spectator_menu and (args.jei or args.contested_restart or args.factory_auto_split or args.rainbow_owners):
        ap.error("--spectator-menu requires a standalone Foundry menu test")
    if args.jei_world_fuels and (not args.jei or args.jei_generator or args.jei_mode != "smelting"
                                 or args.contested_restart):
        ap.error("--jei-world-fuels requires --jei alone with the default scenario")
    if args.rainbow_owners and (args.jei or args.contested_restart or args.factory_auto_split or args.require_gui_atlas):
        ap.error("--rainbow-owners runs independently of menu and viewer checks")
    if args.depths and not args.stack_partners:
        ap.error("--depths requires --stack-partners")
    if args.stack_partners and not (args.jei_world_fuels or args.rainbow_owners or args.spectator_menu):
        ap.error("--stack-partners needs a world-fuel, ownership or spectator test")
    if args.viewer_replay and not args.jei_generator:
        ap.error("--viewer-replay requires --jei-generator")
    if not args.engine and args.wsl_distro:
        ap.error("--wsl-distro requires a dedicated --engine export")
    if args.jei_generator and (not args.jei or args.jei_mode != "smelting" or args.contested_restart):
        ap.error("--jei-generator requires --jei with the default scenario")
    if args.server_hints and not args.furnace_light:
        ap.error("--server-hints requires the furnace light reload scenario")
    if args.furnace_light and (args.jei or args.contested_restart or args.factory_auto_split
                               or args.rainbow_owners or args.spectator_menu or args.require_gui_atlas):
        ap.error("--furnace-light requires a standalone Foundry fixture without menu checks")
    if args.factory_auto_split and (args.jei or args.contested_restart):
        ap.error("--factory-auto-split requires the ordinary Foundry-only rendered fixture")
    if args.verify_recipe_awards and (args.jei or not args.contested_restart):
        ap.error("--verify-recipe-awards requires a Foundry-only --contested-restart fixture")
    if args.jei_mode != "smelting" and not args.jei:
        ap.error("--jei-mode requires --jei")
    if not args.accept_eula:
        ap.error("The disposable server requires explicit acceptance of the Minecraft EULA.")
    run(args)
