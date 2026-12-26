"""Compare rendered JEI generator pages with actual FE in the same world."""
import re
import json
import time

from smoke import require


def check_generator_pages(s, actor, click, hit, wait, read, mark, replay=None):
    trace = []
    observed = iter(json.loads(replay.read_text(encoding="utf-8"))) if replay else None

    def locate(kind, label, contains=False):
        if observed is None:
            match = hit(kind, label, contains=contains)
        else:
            time.sleep(.5)
            match = next(observed)
            require(match[:2] == [kind, label], match)
            match = match[2:]
        trace.append([kind, label, *match])
        return match

    catalog = wait(lambda _: read("categories.txt"), "JEI registration")
    cases = (
        ("fuel", "minecraft:coal", "coal", 32000),
        ("fuel", "ironfurnaces:rainbow_coal", "rainbow coal", 4000),
        ("blasting", "minecraft:iron_ingot", "iron ingot", 20000),
        ("smoking", "minecraft:apple", "apple", 64000),
    )
    counts = dict(re.findall(r"type=ironfurnaces:generator_([a-z]+) recipes=([0-9]+)", catalog))
    require(set(counts) == {"fuel", "blasting", "smoking"}, catalog)
    require(int(counts["blasting"]) >= 12 and min(map(int, counts.values())) > 0, counts)
    mark("three_generator_categories_include_twelve_blasting_fuels")
    if replay:
        # Let the fresh world's chat and tutorial notices fade first.
        time.sleep(16)
    values = {}
    for mode, item, query, expected in cases:
        page = "ironfurnaces:generator_" + mode
        click(locate("search", "search"))
        actor.ctl("type", query)
        click(locate("item", item), right=True)
        click(locate("tab", page))
        if replay:
            wait(lambda _: "Machine(" in read("tabs.txt"), "rendered recipe tabs")
            time.sleep(.8)
            actor.ctl("screenshot", str(s.root / (item.split(":")[1] + ".png")))
            mark("captured_for_visual_review_" + item.split(":")[1])
        else:
            row = hit("energy", page + "#" + item + "=", contains=True)[2]
            amounts = [int(n) for n in row.split("=")[1].split(",")]
            require(amounts == [expected, expected // 2, expected * 2], row)
            require("transfer\t" + page not in read("foundry-ci-hits.txt"), row)
            values[item] = amounts
            mark("generator_lookup_" + item.split(":")[1])
        actor.ctl("key", "escape", "tap")
        click(locate("search", "search"))
        for _ in query:
            actor.ctl("key", "backspace", "tap")

    if replay:
        require(not read("foundry-ci-hits.txt"), "Expected a build without the observer")
        return {"counts": counts, "mode": "click replay, requires screenshot review"}
    (s.root / "viewer-clicks.json").write_text(json.dumps(trace, indent=2), encoding="utf-8")
    actor.ctl("close")
    s.command("tick freeze")
    for mode, item, _, _ in cases:
        for index, efficiency in enumerate((None, "speed", "fuel")):
            pos = f"{8 + index} 200 2"
            s.command(f"setblock {pos} minecraft:air")
            s.command(f"setblock {pos} ironfurnaces:netherite_furnace")
            s.sprint(1)
            for slot, aug in ((5, "generator"), (4, efficiency), (3, None if mode == "fuel" else mode)):
                if aug:
                    s.command(f"item replace block {pos} container.{slot} with ironfurnaces:augment_{aug} 1")
            s.command(f"data merge block {pos} {{Side0:0,Side1:0,Side2:0,Side3:0,Side4:0,Side5:0}}")
            s.sprint(1)
            s.command(f"item replace block {pos} container.6 with {item} 1")
            total = values[item][index]
            s.sprint(1)
            s.condition(f"if data block {pos} {{GeneratorTotal:{total}}}")
            # One Rainbow Coal use leaves a reusable item in the slot.
            if item == "ironfurnaces:rainbow_coal":
                s.command(f"item replace block {pos} container.6 with minecraft:air")
            s.sprint(200)
            s.condition(f"if data block {pos} {{energy:{total},GeneratorRemaining:0}}")
            mark(f"generator_measured_{item.split(':')[1]}_{efficiency or 'base'}")
    return {"counts": counts, "fe_per_use_base_speed_fuel": values}
