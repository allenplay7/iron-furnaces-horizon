"""Leave each machine on its augment tab and reopen through the real player menu."""
from check_native_build import digest
from check_power_visual import click
from smoke import require
from test_power import CASES, main

POS = (4, 200, 2)
AUGMENTS = [303, 304, 305]


def reopen(s):
    require(s.args.windowed, "Use a rendered client")
    s.call("options-set", "chatVisibility", 2)
    s.command("gamemode survival")
    frames = {}
    checks = {}

    def check(label, expected, tab):
        s.call("wait", 7)
        ui = s.call("ui")
        require(ui["screen"] == "container", (label, ui["screen"]))
        visible = sorted(int(w["id"][5:]) for w in ui["widgets"]
                         if w["id"].startswith("slot-") and w["id"][5:].isdigit()
                         and 300 <= int(w["id"][5:]) < 319)
        server = s.integer(POS, "AugmentTab")
        path = s.run / (label + ".png")
        s.call("screenshot", str(path))
        frames[label] = digest(path)
        print(label, visible, server, flush=True)
        require(visible == expected and server == tab, (label, visible, server, expected, tab))
        checks[label] = dict(slots=visible, server_tab=server)

    for mode, slots in [("ordinary", [300, 301, 302]), ("factory", [309, 310, 315, 316]),
                        ("generator", [306])]:
        s.call("close")
        if mode == "ordinary":
            s.machine(POS)
        else:
            s.machine(POS, "iron", mode)
        s.merge(POS, RedstoneValue=7, Side2=3, AutoInput=1)
        s.replace(POS, 4, "ironfurnaces:augment_speed")
        s.sprint(1)
        s.interact(POS, close=False)
        click(s, 166, 9)
        s.sprint(1)
        check(mode + "-tab", AUGMENTS, 1)
        s.call("close")
        if mode == "factory":
            s.call("save")
            s.stop()
            s.start()
            s.call("options-set", "chatVisibility", 2)
            s.call("tp", 4.5, 200, .5)
            s.wait_loaded(POS)
            require(s.integer(POS, "AugmentTab") == 1, "Restart did not retain the old tab")
            s.command("gamemode survival")
        key = None
        if mode == "generator":
            s.command('data merge block 4 200 2 {lock:{items:"minecraft:stick"}}')
            s.interact(POS, close=False)
            s.call("wait", 6)
            require(s.call("screen")["screen"] == "playing", "Lock admitted player")
            require(s.integer(POS, "AugmentTab") == 1, "Failed open changed tab")
            key = "minecraft:stick"
        s.interact(POS, key, close=False)
        check(mode + "-reopened", slots, 0)
        click(s, 166, 9)
        s.sprint(1)
        check(mode + "-retoggled", AUGMENTS, 1)
        s.call("click-slot", 304)
        s.call("wait", 5)
        s.expect_slot(POS, 4, "ironfurnaces:augment_speed", 0)
        require(s.call("menu")["carried"]["count"] == 1, "Failed to remove speed")
        s.call("click-slot", 304)
        s.call("wait", 5)
        s.expect_slot(POS, 4, "ironfurnaces:augment_speed", 1)
        require(s.call("menu")["carried"] is None, "Failed to reinstall speed")
        click(s, 166, 9)
        s.sprint(1)
        check(mode + "-back", slots, 0)
        for k, v in dict(RedstoneValue=7, Side2=3, AutoInput=1).items():
            require(s.integer(POS, k) == v, (mode, k, "Setting changed"))
        s.call("close")
    return dict(checks=checks, frames=frames, lock=True, restart=True)


def paid(s):
    """Reopening a partially paid operation must not advance, refund or reset it."""
    s.call("options-set", "chatVisibility", 2)
    s.command("gamemode survival")
    s.machine(POS, "iron", "factory")
    s.merge(POS, energy=4000)
    s.replace(POS, 9, "minecraft:raw_iron")
    s.sprint(56)
    s.interact(POS, close=False)
    click(s, 166, 9)
    s.sprint(1)
    s.call("close")

    def checkpoint(tab):
        values = {k: s.integer(POS, k) for k in ("energy", "LaneProgress2", "LaneReserved2")}
        require(values == dict(energy=2575, LaneProgress2=57, LaneReserved2=2575), values)
        require(s.integer(POS, "AugmentTab") == tab, ("Wrong saved tab", tab))
        s.expect_slot(POS, 9, "minecraft:raw_iron", 1)
        s.expect_slot(POS, 15, "minecraft:iron_ingot", 0)
        return values

    before = checkpoint(1)
    s.interact(POS, close=False)
    s.call("wait", 8)
    menu = s.call("ui")
    require(menu["screen"] == "container", "Missing factory window")
    visible = [w["id"] for w in menu["widgets"]]
    require(all("slot-" + str(i) in visible for i in (309, 310, 315, 316)), "Lost factory slots")
    path = s.run / "paid.png"
    s.call("screenshot", str(path))
    after = checkpoint(0)
    s.call("close")
    s.sprint(102)
    s.expect_slot(POS, 9, "minecraft:raw_iron", 1)
    s.expect_slot(POS, 15, "minecraft:iron_ingot", 0)
    s.sprint(1)
    for delay in (0, 320):
        if delay:
            s.sprint(delay)
        s.expect_slot(POS, 9, "minecraft:raw_iron", 0)
        s.expect_slot(POS, 15, "minecraft:iron_ingot", 1)
        require(s.integer(POS, "energy") == s.integer(POS, "LaneReserved2") == 0, "FE imbalance")
    return dict(before=before, after=after, output_tick=160, outputs=1, energy_spent=4000,
                no_duplicate_ticks=320, frames={"paid": digest(path)})


if __name__ == "__main__":
    CASES.clear()
    CASES["reopen"] = reopen
    CASES["paid"] = paid
    main()
