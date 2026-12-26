"""Capture the complete default generator blasting catalogue in packaged JEI."""
import hashlib
import json

from smoke import CASES, main, require
from test_jei_handbook import DISPLAY, paired_sources, prepare


def pages(s):
    sources = paired_sources(json.loads(s.args.game.with_name("native-mods.json").read_bytes()))
    require(sources == DISPLAY, "Expected the JEI .6 display preview")
    require(s.args.windowed, "A rendered game is required")
    pos = (4, 200, 2)
    s.setblock(pos, "ironfurnaces:iron_furnace")
    s.held(None)
    s.command("gamemode survival")
    s.call("tp", 4.5, 200, 0.5)
    s.call("interact", *pos, "north")
    s.call("wait", 30)
    size = s.call("ui")["gui_size"]
    require(size in ([427, 240], [426, 240]), size)
    frames = {}

    def capture(name):
        s.call("wait", 7)
        file = s.run / (name + ".png")
        s.call("screenshot", str(file))
        frames[name] = hashlib.sha256(file.read_bytes()).hexdigest()

    s.call("click-at", 384, 224)
    s.call("type", "iron ingot")
    s.call("key", "enter", "tap")
    s.call("wait", 7)
    s.call("click-at", 376, 35, "right")
    s.call("wait", 8)
    s.call("click-at", 198, 19)
    s.call("wait", 7)
    s.call("click-at", 213, 39)
    for page in range(1, 5):
        s.call("scroll-at", 50, 40, 0)
        capture(f"page-{page}")
        for row in range(3):
            s.call("scroll-at", 157, 84 + row * 44, 0)
            capture(f"fuel-{page}-{row}")
        s.call("click-at", 302, 54)
    s.call("close")
    return dict(sources=sources, frames=frames, pixel_check_required=True)


if __name__ == "__main__":
    CASES.clear()
    CASES["blasting_pages"] = pages
    main(prepare=prepare)
