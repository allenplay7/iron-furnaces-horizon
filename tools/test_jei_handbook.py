"""Drive the actual, uninstrumented W guide on a rendered Foundry furnace."""
import hashlib
import json

from jei_handbook import pages
from package_ae2_timing import SOURCE_SHA, VERSION
import package_ae2_hints
import package_ae2_swaps
import package_ae2_names
import package_ae2_reopen
import package_transfer_notice
import package_page_controls
from smoke import CASES, main, require

PIN = "c666da0ce8ba97d5542e9d321d40f9df10455e29"

EXPECTED = {
    "ironfurnaces_foundry": ("0.3.5-dev.10", "d3ae13497d63c364698c06cb61abfc310512857bbaadeb6dbeb4942881687819"),
    "jei_hzn": ("0.10.12+foundry.5.2", "360e3fc5c9b81337c5bca1548b088ad52e98d2b359473344565a2fe3a52b65c0"),
}


DISPLAY = dict(EXPECTED, jei_hzn=("0.10.12+foundry.6",
    "250d1b5990b3b83ff837ea8cb4b3fe230ccae1d9dc25884bb24728537571cd2b"))


TIMING = dict(DISPLAY, ae2_horizon=(VERSION, SOURCE_SHA))
STOCK = dict(DISPLAY,
             ae2_horizon=("0.8.6-preview.8+foundry.10.1", "7e8b85558e87c508cb871dee6b6c8f7a3d00240ab5cee9ebf191b8815301a566"),
             jei_hzn=("0.10.12+foundry.10.1", "d818c54ab848832b05581e7ce453bb9f2c49be9826c7095260e97db0245389df"))


HINTS = dict(STOCK,
             ironfurnaces_foundry=("0.3.5-dev.11", "5815c0d457b3e2fc9c37bd64f4a40d4fc5afe43da75803441967b0986b0544f2"),
             jei_hzn=(package_ae2_hints.JEI_VERSION, package_ae2_hints.JEI_SOURCE),
             ae2_horizon=(package_ae2_hints.VERSION, package_ae2_hints.SOURCE))


NOTICE_PAIR = dict(HINTS, jei_hzn=(package_transfer_notice.VERSION, package_transfer_notice.SOURCE))


PAGES = dict(HINTS, jei_hzn=(package_page_controls.VERSION, package_page_controls.SOURCE))


SWAPS = dict(PAGES,
             ironfurnaces_foundry=("0.3.5-dev.12", "23e0cf789dd4de617dc51c20dd004d99005a6bf893b668285cedacf2012eba63"),
             ae2_horizon=(package_ae2_swaps.VERSION, package_ae2_swaps.SOURCE))


NAMES = dict(SWAPS,
             ironfurnaces_foundry=("0.3.5-dev.13", "f0877dbda9ffe9d8ac3e5de5ee3084831be53eb554ad222338fe75a5f8af1b2d"),
             ae2_horizon=(package_ae2_names.VERSION, package_ae2_names.SOURCE))


REOPEN = dict(NAMES,
              ironfurnaces_foundry=("0.3.5-dev.14", "69c9fcd3a3a700ef1a79d26850c76462526167765b16ac0d0b54e29536077d9d"),
              ae2_horizon=(package_ae2_reopen.VERSION, package_ae2_reopen.SOURCE))


def paired_sources(manifest, *, allow_timing=False):
    allowed = (EXPECTED, DISPLAY, TIMING, STOCK, HINTS, NOTICE_PAIR, PAGES, SWAPS, NAMES, REOPEN) if allow_timing else (EXPECTED, DISPLAY)
    pin = PIN
    if allow_timing and manifest["horizon"] != PIN:
        from trio15_pins import PIN as pin, SOURCES, GUIDE_TRIO
        allowed = (SOURCES, GUIDE_TRIO)
    pair = {m["id"]: (m["version"], m["sha256"]) for m in manifest["mods"]}
    require(manifest["target"] == "client" and not manifest["left_out"]
            and manifest["horizon"] == pin
            and len(manifest["mods"]) == len(pair) and pair in allowed,
            "Use an exact supported set of JEI and optional AE2 archives")
    return pair


def prepare(s):
    (s.game_dir / "options.txt").write_text("tutorialStep:none\nchatVisibility:2\n", encoding="ascii")


def guide(s, *, allow_timing=False):
    manifest = json.loads(s.args.game.with_name("native-mods.json").read_text(encoding="utf-8"))
    sources = paired_sources(manifest, allow_timing=allow_timing)
    require(s.args.windowed, "Use --windowed")
    p = (4, 200, 2)
    s.call("options-set", "chatVisibility", 2)
    s.setblock(p, "ironfurnaces:iron_furnace")
    s.held("ironfurnaces:iron_furnace")
    s.command("gamemode survival")
    s.call("tp", 4.5, 200, 0.5)
    s.call("interact", *p, "north")
    s.call("wait", 30)
    size = s.call("ui")["gui_size"]
    require(size in ([427, 240], [426, 240]), ("Expected a 1280x720 screen at scale 3", size))
    before = s.call("menu")
    frames = {}

    def capture(name):
        s.call("wait", 4)
        file = s.run / (name + ".png")
        s.call("screenshot", str(file))
        frames[name] = hashlib.sha256(file.read_bytes()).hexdigest()

    def key(k):
        s.call("key", k, "tap")
        s.call("wait", 3)

    def hover(x, y):
        s.call("scroll-at", x, y, 0)
        s.call("wait", 5)

    # Focused text input takes priority over the registered guide key.
    s.call("click-at", 384, 224)
    s.call("type", "rainbow coal")
    hover(376, 35)
    key("w")
    capture("typing")
    key("enter")
    hover(376, 35)
    capture("hover")
    key("w")
    keys = list(pages())
    start = keys.index("rainbow_coal")
    for offset in range(len(keys)):
        i = (start + offset) % len(keys)
        capture(f"page-{i+1:02}-{keys[i]}")
        key("right")
    capture("loop")
    key("left")
    capture("previous")
    s.call("click-at", 213, 209)
    capture("next-button")
    s.call("scroll-at", 210, 103, -1)
    capture("wheel")
    s.call("click-at", 122, 209)
    capture("previous-button")
    s.call("click-at", 303, 209)
    capture("closed")
    hover(90, 178)
    key("w")
    capture("hotbar")
    for scale in (2, 1, 3):
        s.call("options-set", "guiScale", scale)
        s.call("wait", 10)
        capture("scale-" + str(scale))
    key("escape")
    capture("escape")
    require(s.call("screen")["screen"] == "container", "Guide closed the underlying furnace")
    after = s.call("menu")
    require(before["carried"] == after["carried"] is None, "Unexpected carried item")
    require(before["slots"] == after["slots"], "Browsing the guide changed the inventory")
    return dict(sdk=manifest["horizon"], sources=sources, frames=frames, gui=size,
                inventory_unchanged=True, pixel_review_required=True)


if __name__ == "__main__":
    CASES.clear()
    CASES["guide"] = guide
    main(prepare=prepare)
