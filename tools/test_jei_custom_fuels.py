"""Check custom blasting fuels in a world data pack with the packaged JEI viewer."""
import hashlib
import json
import time

from smoke import CASES, WORLD, main, require
from test_jei_handbook import paired_sources, prepare


def add_pack(s):
    prepare(s)
    write_pack(s.game_dir / "saves" / WORLD)


def write_pack(world):
    pack = world / "datapacks" / "qa_fuels"
    pack.mkdir(parents=True)
    meta = dict(description="Foundry generator tests", pack_format=121,
                min_format=[121, 0], max_format=[121, 0])
    (pack / "pack.mcmeta").write_text(json.dumps({"pack": meta}), encoding="ascii")
    for namespace, key, energy in (("qa", "echo_shard", 12359), ("ironfurnaces", "iron_ingot", 9999),
                                   ("ironfurnaces", "quartz", 0)):
        folder = pack / "data" / namespace / "recipe" / "generator_blasting"
        folder.mkdir(parents=True, exist_ok=True)
        recipe = dict(type="ironfurnaces:generator_blasting", ingredient="minecraft:" + key, energy=energy)
        (folder / (key + ".json")).write_text(json.dumps(recipe), encoding="ascii")


def inspect(call, folder, key, tab, suffix=""):
    query = "nether quartz" if key == "quartz" else key.replace("_", " ")
    call("click-at", 384, 224)
    call("type", query)
    call("key", "enter", "tap")
    call("wait", 7)
    call("click-at", 394 if key == "quartz" else 376, 35, "right")
    call("wait", 8)
    call("click-at", tab, 19)
    call("scroll-at", 50, 40, 0)
    file = folder / (key + suffix + ".png")
    call("wait", 7)
    call("screenshot", str(file))
    call("key", "escape", "tap")
    call("wait", 5)
    call("click-at", 384, 224)
    for _ in query:
        call("key", "backspace", "tap")
    call("key", "enter", "tap")
    return hashlib.sha256(file.read_bytes()).hexdigest()


def lookups(call, folder):
    call("wait", 30)
    size = call("ui")["gui_size"]
    require(size in ([427, 240], [426, 240]), size)
    return {key: inspect(call, folder, key, tab)
            for key, tab in (("echo_shard", 150), ("iron_ingot", 198), ("quartz", 126))}


def change_echo_recipe(world):
    file = world / "datapacks/qa_fuels/data/qa/recipe/generator_blasting/echo_shard.json"
    updated = json.loads(file.read_text(encoding="ascii"))
    require(updated["energy"] == 12359, "Unexpected initial echo shard value")
    updated["energy"] = 4739
    file.write_text(json.dumps(updated), encoding="ascii")


def hosted(s, actor, mark, peer=None):
    packs = s.command("datapack list enabled")
    require(any("file/qa_fuels" in line for line in packs), packs)
    def call(*words):
        return actor.ctl(*map(str, words))
    frames = lookups(call, s.root)
    actor.ctl("close")
    s.command("tick freeze")
    budgets = {"echo_shard": [12340, 6160, 24680], "iron_ingot": [9980, 4980, 19960], "quartz": [0, 0, 0]}

    def consume(pos, key, total, stored=0):
        s.command(f"item replace block {pos} container.6 with minecraft:{key}")
        s.sprint(1)
        s.condition(f"if data block {pos} {{GeneratorTotal:{total}}}")
        s.sprint(200)
        s.condition(f"if data block {pos} {{energy:{stored + total},GeneratorRemaining:0}}")
        s.slot(6, key, 0 if total else 1, pos)

    for row, (key, totals) in enumerate(budgets.items()):
        for i, efficiency in enumerate((None, "speed", "fuel")):
            pos = f"{8 + i * 2} 200 {2 + 2 * row}"
            s.command(f"setblock {pos} ironfurnaces:netherite_furnace")
            s.sprint(1)
            for slot, aug in ((5, "generator"), (4, efficiency), (3, "blasting")):
                if aug:
                    s.command(f"item replace block {pos} container.{slot} with ironfurnaces:augment_{aug}")
            s.sprint(1)
            consume(pos, key, totals[i])
            mark(f"server_world_fuel_{key}_{efficiency or 'base'}")

    # Only the server has the data pack. Both clients stay connected.
    change_echo_recipe(s.world / "world")
    s.command("reload")
    # Reloading the client's resource tables can block control replies.
    # Keep both original connections and don't retry a click or the reload.
    started = time.monotonic()
    actor.ctl("wait", "30", timeout=180)
    if peer is not None:
        peer.ctl("wait", "1", timeout=180)
    ready_seconds = round(time.monotonic() - started, 3)
    call("interact", 4, 200, 2, "north")
    call("wait", 18)
    frames["echo_shard-reloaded"] = inspect(call, s.root, "echo_shard", 150, "-reloaded")
    call("close")
    budgets["echo_shard_reloaded"] = [4720, 2360, 9440]
    for i, total in enumerate(budgets["echo_shard_reloaded"]):
        consume(f"{8 + i * 2} 200 2", "echo_shard", total, budgets["echo_shard"][i])
        mark(f"server_world_fuel_reloaded_{('base', 'speed', 'fuel')[i]}")
    return dict(visual_review_required=True, frames=frames, budgets=budgets,
                post_reload_wait_seconds=ready_seconds,
                base_fe={k: budgets[k][0] for k in ("echo_shard", "iron_ingot", "quartz")})


def run(s):
    manifest = json.loads(s.args.game.with_name("native-mods.json").read_text(encoding="utf-8"))
    sources = paired_sources(manifest)
    require(s.args.windowed, "Use --windowed")
    packs = s.command("datapack list enabled")
    require(any("file/qa_fuels" in line for line in packs["chat"]), packs)
    p = (4, 200, 2)
    s.setblock(p, "ironfurnaces:iron_furnace")
    s.held("minecraft:echo_shard")
    s.command("gamemode survival")
    s.call("tp", 4.5, 200, 0.5)
    s.call("interact", *p, "north")
    frames = lookups(s.call, s.run)
    s.call("close")
    s.command("gamemode creative")
    budgets = {"echo_shard": [12340, 6160, 24680], "iron_ingot": [9980, 4980, 19960], "quartz": [0, 0, 0]}
    for row, (key, totals) in enumerate(budgets.items()):
        for i, efficiency in enumerate((None, "speed", "fuel")):
            pos = (8 + i * 2, 200, 2 + 2 * row)
            block = "block " + " ".join(map(str, pos))
            s.setblock(pos, "ironfurnaces:netherite_furnace")
            for slot, aug in ((5, "generator"), (4, efficiency), (3, "blasting")):
                if aug:
                    s.command(f"item replace {block} container.{slot} with ironfurnaces:augment_{aug}")
            s.sprint(1)
            s.command(f"item replace {block} container.6 with minecraft:{key}")
            s.sprint(1)
            total = totals[i]
            actual = s.integer(pos, "GeneratorTotal")
            require(actual == total, (key, efficiency, total, actual))
            s.sprint(200)
            require(s.integer(pos, "energy") == total, (key, efficiency, "stored"))
            require(s.integer(pos, "GeneratorRemaining") == 0, (key, efficiency, "outstanding"))
            s.expect_slot(pos, 6, f"minecraft:{key}", 0 if total else 1)
            print(key, efficiency, actual, flush=True)

    # Change the new recipe in the open world. A cached client catalog would
    # still display the original amounts after this reload.
    change_echo_recipe(s.game_dir / "saves" / WORLD)
    s.command("reload")
    s.call("wait", 30)
    s.command("gamemode survival")
    s.call("interact", *p, "north")
    s.call("wait", 18)
    frames["echo_shard-reloaded"] = inspect(s.call, s.run, "echo_shard", 150, "-reloaded")
    s.call("close")
    totals = [4720, 2360, 9440]
    for i, total in enumerate(totals):
        pos = (8 + i * 2, 200, 2)
        s.command(f"item replace block {pos[0]} 200 2 container.6 with minecraft:echo_shard")
        s.sprint(1)
        require(s.integer(pos, "GeneratorTotal") == total, (i, "reload"))
        s.sprint(200)
        require(s.integer(pos, "energy") == budgets["echo_shard"][i] + total, (i, "sum"))
        require(s.integer(pos, "GeneratorRemaining") == 0, (i, "remaining"))
        s.expect_slot(pos, 6, "minecraft:echo_shard", 0)
    budgets["echo_shard_reloaded"] = totals
    return dict(visual_review_required=True, sdk=manifest["horizon"], sources=sources, frames=frames, budgets=budgets)


if __name__ == "__main__":
    CASES.clear()
    CASES["custom_fuels"] = run
    main(prepare=add_pack)
