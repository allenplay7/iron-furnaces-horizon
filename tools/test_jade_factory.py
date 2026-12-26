"""Check synchronized factory progress on the optional Jade adapter."""
import hashlib
import json
import time

from smoke import CASES, main, require
from test_registry_partners import check_load, prepare

POS = (4, 200, 2)
BLOCK = "ironfurnaces:diamond_furnace"
ORDER = (1, 4, 0, 5, 2, 3)


def setup(s):
    prepare(s)
    with (s.game_dir / "options.txt").open("a", encoding="ascii") as f:
        f.write("chatVisibility:2\n")


STAGES = {
    "full": (0, [40, 60, 20, 10, 50, 30], 13500),
    "partial": (30, [70, 0, 50, 40, 0, 60], 5000),
    "done": (40, [0] * 6, 0),
}


def advance(s, ticks):
    if ticks:
        s.command("data merge block 4 200 2 {RedstoneMode:0}")
        s.sprint(ticks)
    # Stop the machine while the server runs normally for Jade's network updates.
    s.command("data merge block 4 200 2 {RedstoneMode:1}")


def checkpoint(s, expected, energy):
    progress = [s.integer(POS, f"LaneProgress{i}") for i in range(6)]
    require(progress == expected and s.integer(POS, "energy") == energy, (expected, progress, energy))
    for lane, ticks in enumerate(progress):
        s.expect_slot(POS, 7 + lane, "minecraft:raw_iron", int(ticks > 0))
        s.expect_slot(POS, 13 + lane, "minecraft:iron_ingot", int(ticks == 0))


def run(s):
    check_load(s)
    s.setblock(POS, BLOCK)
    s.interact(POS, "ironfurnaces:augment_factory")
    s.held(None)
    s.sprint(1)
    s.command("data merge block 4 200 2 {energy:24000,AutoSplit:0}")
    for lane in ORDER:
        s.command(f"item replace block 4 200 2 container.{7+lane} with minecraft:raw_iron 1")
        s.sprint(10)
    s.command("gamemode survival")
    s.call("tp", 4.5, 200, -1.5)
    frames = {}
    for name, (ticks, expected, energy) in STAGES.items():
        advance(s, ticks)
        s.call("look-at-block", *POS, "north")
        s.command("tick unfreeze")
        time.sleep(2)
        s.command("tick freeze")
        s.call("wait", 8)
        checkpoint(s, expected, energy)
        for lang in ("en_us", "fr_fr"):
            s.call("options-set", "lang", lang)
            for scale in (1, 2, 3):
                s.call("options-set", "guiScale", scale)
                s.call("wait", 10)
                target = s.call("looking-at")
                require(BLOCK in json.dumps(target), target)
                path = s.run / f"jade-{name}-{lang}-{scale}.png"
                s.call("screenshot", str(path))
                frames[path.name] = hashlib.sha256(path.read_bytes()).hexdigest()
        s.call("options-set", "lang", "en_us")
    s.command("data merge block 4 200 2 {RedstoneMode:0}")
    s.sprint(320)
    checkpoint(s, [0] * 6, 0)
    check_load(s)
    return dict(screenshots=frames, stages=STAGES, outputs_after_320_extra_ticks=6)


if __name__ == "__main__":
    CASES.clear()
    CASES["jade-factory"] = run
    main(prepare=setup, partner=True)
