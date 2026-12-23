"""Click actual JEI controls on the three-column Iron Furnace sidebar."""
from check_native_build import digest
from smoke import CASES, main, require
from test_combined_partners import NOTICE_PAIR, PAGES, SWAPS, NAMES, REOPEN, prepare, validate
from test_pack_hints import checked


def pages(s):
    require(s.args.windowed, "Use the rendered client")
    sources = validate(s)
    require(sources in (PAGES, NOTICE_PAIR, SWAPS, NAMES, REOPEN), "Use pack 11.1, 11.2, 12, 13 or 14")
    pos = (4, 200, 2)
    s.setblock(pos, "ironfurnaces:iron_furnace")
    s.interact(pos, close=False)
    s.call("wait", 12)
    require(s.call("ui")["gui_size"] in ([426, 240], [427, 240]), "Expected GUI scale 3")
    inventory = s.call("inventory")["counts"]
    frames = {}

    def capture(key, x=None):
        if x is not None:
            s.call("click-at", x, 16)
        s.call("scroll-at", 50, 40, 0)
        s.call("wait", 8)
        path = s.run / (key + ".png")
        s.call("screenshot", str(path))
        frames[key] = digest(path)
        require(s.call("inventory")["counts"] == inventory, "Inventory changed")
        print(key, flush=True)

    capture("first")
    capture("last", 372)
    capture("wrap", 416)
    capture("second", 416)
    # These positions were part of the old 18-pixel buttons. The narrowed
    # button sprites must leave the label inert on both sides.
    capture("left-label", 381)
    capture("right-label", 407)
    capture("back", 372)
    s.call("close")
    return dict(frames=frames, sources=sources, inventory_unchanged=True)


if __name__ == "__main__":
    CASES.clear()
    CASES["pages"] = lambda s: checked(s, pages)
    main(prepare, partner=True)
