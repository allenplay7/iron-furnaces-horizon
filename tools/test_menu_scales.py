"""Exercise scaled Foundry menus using the rendered client and real mouse input."""
import hashlib
import json

from check_power_visual import CASES, click, main
from smoke import require
from test_rendered_settings import controls

POS = (4, 200, 2)
SOURCES = {
    "0.3.5-dev.11": "5815c0d457b3e2fc9c37bd64f4a40d4fc5afe43da75803441967b0986b0544f2",
    "0.3.5-dev.14": "69c9fcd3a3a700ef1a79d26850c76462526167765b16ac0d0b54e29536077d9d",
}
PIN = "c666da0ce8ba97d5542e9d321d40f9df10455e29"


def menus(s):
    record = json.loads(s.args.game.with_name("native-mods.json").read_text(encoding="utf-8"))
    require(record["horizon"] == PIN and record["target"] == "client" and
            len(record["mods"]) == 1 and not record["left_out"], "Use a standalone client")
    mod, = record["mods"]
    require(mod["id"] == "ironfurnaces_foundry" and mod["version"] in SOURCES and
            SOURCES[mod["version"]] == mod["sha256"], "Expected Foundry dev.11 or dev.14")
    frames, scales = {}, {}
    s.command("tick freeze")
    s.call("close")
    s.machine(POS, "diamond", "factory")
    s.merge(POS, energy=40000)
    for lane in range(6):
        s.replace(POS, 7 + lane, "minecraft:raw_iron", 4)
    s.sprint(40)
    for lane in range(6):
        require(s.integer(POS, f"LaneProgress{lane}") == 40, ("lane", lane))
    energy = s.integer(POS, "energy")
    require(energy == 28000, ("unexpected factory energy", energy))
    s.interact(POS, close=False)
    positions = {307 + 6 * row + lane: (28 + 21 * lane, 6 + 49 * row)
                 for row in range(2) for lane in range(6)}
    augments = {303: (26, 35), 304: (80, 35), 305: (134, 35)}

    def layout(expected, heater=False):
        ui = s.call("ui")
        width, height = ui["gui_size"]
        ox, oy = (width - (176 if heater else 276)) // 2, (height - (166 if heater else 184)) // 2
        visible = {int(w["id"][5:]): w["bounds"] for w in ui["widgets"]
                   if w["id"].startswith("slot-") and w["id"][5:].isdigit() and
                   300 <= int(w["id"][5:]) < 319}
        require(set(visible) == set(expected), (expected, visible))
        require(ox >= 0 and oy >= 10, ("layout cut off", ox, oy))
        for slot, (x, y) in expected.items():
            a, b, w, h = visible[slot]
            require(abs(a - ox - x) <= 1 and abs(b - oy - y) <= 1 and w == h == 16,
                    ("slot geometry", slot, visible[slot], ox, oy, x, y))
            require(0 <= a <= width - w and 0 <= b <= height - h, ("slot clipped", slot))
        return (ox, oy), (width, height)

    def at_scale(scale, expected, heater=False):
        s.call("options-set", "guiScale", scale)
        s.call("wait", 10)
        origin, size = layout(expected, heater)
        require(abs(size[0] * scale - 1280) < scale and size[1] * scale == 720, (scale, size))
        return origin, size

    def capture(name, origin, point):
        x, y = (a + b for a, b in zip(origin, point))
        s.call("scroll-at", x, y, 0)
        s.call("wait", 6)
        path = s.run / (name + ".png")
        s.call("screenshot", str(path))
        frames[name] = hashlib.sha256(path.read_bytes()).hexdigest()

    def toggle(x, y, field, n, right=False):
        click(s, x, y, right)
        actual = s.integer(POS, field)
        require(actual == n, (field, n, actual))

    for scale in (3, 2, 1):
        origin, size = at_scale(scale, positions)
        print("Factory", scale, size, flush=True)
        before = s.call("menu")
        for label, point in (("base", (-9, -8)), ("energy", (16, 20)), ("side", (198, 29)),
                             ("split", (228, 154)), ("shortcut", (16, 63)), ("tab", (166, 9))):
            capture(f"factory-{scale}-{label}", origin, point)
        toggle(166, 9, "AugmentTab", 1)
        layout(augments)
        capture(f"factory-{scale}-augments", origin, (166, 9))
        toggle(166, 9, "AugmentTab", 0)
        layout(positions)
        toggle(198, 29, "Side0", 3)
        toggle(198, 29, "Side0", 2, True)
        # Exercise the new left edge of Auto Out and the gap between the
        # buttons. An inactive click must leave *both* switches unchanged.
        toggle(228, 67, "AutoOutput", 1)
        toggle(203, 67, "AutoInput", 1)
        click(s, 226, 67)
        require([s.integer(POS, key) for key in ("AutoInput", "AutoOutput")] == [1, 1],
                "A click in the gap changed the machine")
        toggle(203, 67, "AutoInput", 0)
        toggle(249, 67, "AutoOutput", 0)
        toggle(228, 154, "AutoSplit", 1)
        toggle(16, 63, "AutoSplit", 0)
        toggle(264, 97, "RedstoneMode", 4)
        toggle(263, 116, "RedstoneValue", 1)
        capture(f"factory-{scale}-comparator", origin, (264, 97))
        toggle(193, 116, "RedstoneValue", 0)
        toggle(192, 97, "RedstoneMode", 0)
        after = s.call("menu")
        require(after["slots"] == before["slots"] and after["carried"] is before["carried"] is None,
                ("menu inventory changed", scale))
        require(s.integer(POS, "energy") == energy, "Frozen factory spent energy")
        scales[scale] = dict(gui=size, origin=origin, factory_slots=len(positions), augment_slots=3)
    s.call("close")
    s.sprint(40)
    for lane in range(6):
        s.expect_slot(POS, 7 + lane, "minecraft:raw_iron", 3)
        s.expect_slot(POS, 13 + lane, "minecraft:iron_ingot", 1)
    require(s.integer(POS, "energy") == 16000, "Expected one batch costing 24000 FE")
    s.machine(POS, "iron", "generator")
    s.replace(POS, 6, "minecraft:coal", 2)
    s.sprint(80)
    require(s.integer(POS, "energy") == 3200, "Unexpected generator rate")
    s.interact(POS, close=False)
    for scale in (1, 2, 3):
        origin, size = at_scale(scale, {306: (56, 40)})
        capture(f"generator-{scale}-base", origin, (-9, -8))
        capture(f"generator-{scale}-energy", origin, (115, 43))
    s.call("close")
    s.setblock(POS, "minecraft:air")
    s.setblock(POS, "ironfurnaces:heater")
    s.sprint(1)
    s.merge(POS, energy=640000)
    s.sprint(1)
    s.interact(POS, close=False)
    for scale in (3, 2, 1):
        origin, size = at_scale(scale, {300: (80, 37)}, True)
        capture(f"heater-{scale}-base", origin, (-9, -8))
        capture(f"heater-{scale}-energy", origin, (88, 69))
        capture(f"heater-{scale}-receiver", origin, (88, 44))
    require(s.integer(POS, "energy") == 640000, "Heater charge changed")
    require(len(frames) == len(set(frames.values())) == 39, "Missing or duplicate frames")
    s.call("close")
    s.call("options-set", "guiScale", 3)
    s.call("wait", 10)
    return dict(sdk=PIN, source=mod["sha256"], version=mod["version"], scales=scales, frames=frames,
                factory=dict(cost=24000, outputs=6, remaining_inputs=18), generator=3200,
                heater=640000, visual_review_required=True)


if __name__ == "__main__":
    CASES.clear()
    CASES["menus"] = menus
    CASES["settings"] = controls
    main(keep_tutorial=True)
