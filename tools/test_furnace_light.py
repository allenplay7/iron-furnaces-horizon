"""Measure stored block light while changing the server setting on a burning furnace."""
import json
import time

from smoke import CASES, main, require


def measure(s, pos, *, active, level, suppressed=False):
    x, y, z = pos
    expected = "".join(format(max(0, level - distance), "x") for distance in (2, 1, 0))
    deadline = time.monotonic() + 10
    while True:
        state = s.call("block", *pos)["state"]
        actual = s.call("light", x, y, z - 2, *pos)["block"]
        if (f"lit={str(active).lower()}" in state and
                f"light_mode={'off' if suppressed else 'normal'}" in state and actual == expected):
            return dict(state=state, light=[int(v, 16) for v in reversed(actual)])
        require(time.monotonic() < deadline, (state, actual, expected))
        time.sleep(0.1)


def lighting(s):
    path = s.game_dir / "config/ironfurnaces_foundry.json"
    original = path.read_bytes()
    settings = json.loads(original)
    require(settings["misc"]["lightupdates"] is False, "Unexpected light default")
    pos = (4, 200, 2)
    s.seed(pos)
    history = {"cold": measure(s, pos, active=False, level=0)}
    s.sprint(7)
    history["burning"] = measure(s, pos, active=True, level=14)

    def change(disabled):
        settings["misc"]["lightupdates"] = disabled
        path.write_text(json.dumps(settings), encoding="utf-8")
        deadline = time.monotonic() + 15
        while True:
            s.call("wait", 10)
            s.sprint(1)
            if f"light_mode={'off' if disabled else 'normal'}" in s.call("block", *pos)["state"]:
                break
            require(time.monotonic() < deadline, "Light setting was not reloaded")
            time.sleep(0.1)
        return measure(s, pos, active=True, level=0 if disabled else 14, suppressed=disabled)

    try:
        history["disabled"] = change(True)
        progress = s.integer(pos, "CookTime")
        s.sprint(7)
        require(s.integer(pos, "CookTime") == progress + 7, "Dark furnace stopped cooking")
        s.stop()
        s.start()
        history["reopened"] = measure(s, pos, active=True, level=0, suppressed=True)
        require(s.integer(pos, "CookTime") == progress + 7, "Save lost cooking progress")
        history["restored"] = change(False)
        s.sprint(2000)
        s.expect_slot(pos, 2, "minecraft:iron_ingot", 8)
        history["cooled"] = measure(s, pos, active=False, level=0)
    finally:
        path.write_bytes(original)
    return history


def multiplayer(fixture, actor, peer, captures=None):
    """Exercise the server config while two offline players watch the same machine."""
    from test_dedicated import POS
    path = fixture.world / "config/ironfurnaces_foundry.json"
    original = path.read_bytes()
    settings = json.loads(original)
    clients = (actor, peer)
    for index, client in enumerate(clients):
        fixture.command(f"tp {client.name} {3 + index}.5 200 0.5")
    fixture.command("tick freeze")
    fixture.seed("iron", count=1)
    fixture.sprint(7)

    def observe(disabled):
        deadline = time.monotonic() + 20
        expected = "000" if disabled else "cde"
        while True:
            seen = []
            for client in clients:
                state = client.ctl("block", *POS.split())["state"]
                light = client.ctl("light", "4", "200", "0", *POS.split())["block"]
                seen.append(dict(state=state, block_light=light))
            if all("lit=true" in row["state"] and
                   f"light_mode={'off' if disabled else 'normal'}" in row["state"] and
                   row["block_light"] == expected for row in seen):
                return seen
            require(time.monotonic() < deadline, (disabled, seen))
            fixture.sprint(1)
            time.sleep(0.25)

    frames, timings = {}, {}

    def capture(name, ticks):
        if captures is None:
            return
        from check_native_build import digest
        probe = "6 200 2"
        fixture.command(f"setblock {probe} minecraft:air")
        fixture.command(f"setblock {probe} ironfurnaces:gold_furnace")
        fixture.sprint(1)
        fixture.command(f"item replace block {probe} container.0 with minecraft:raw_iron 1")
        fixture.command(f"item replace block {probe} container.1 with minecraft:coal 1")
        fixture.sprint(ticks - 1)
        fixture.condition(f"if data block {probe} {{CookTime:{ticks - 1},CookTotal:{ticks}}}")
        fixture.slot(2, "iron_ingot", 0, probe)
        fixture.sprint(1)
        fixture.slot(2, "iron_ingot", 1, probe)
        timings[name] = ticks
        if not frames:
            fixture.command(f"item replace entity {actor.name} hotbar.0 with ironfurnaces:gold_furnace 1")
            actor.ctl("select", "9")
            actor.ctl("wait", "10")
            actor.ctl("interact", *POS.split(), "north")
            actor.until(lambda state: state.get("screen") not in (None, "", "playing"))
        actor.ctl("wait", "20")
        slot = next(item for item in actor.ctl("menu")["slots"] if item["slot"] == 0)
        require(slot["stack"]["item"] == "ironfurnaces:gold_furnace", slot)
        ui = actor.ctl("ui")
        x, y, w, h = next(w["bounds"] for w in ui["widgets"] if w["id"] == "slot-0")
        require(w == h == 16 and ui["gui_size"][1] == 240, ui["gui_size"])
        actor.ctl("scroll-at", str(x + 8), str(y + 8), "0")
        actor.ctl("wait", "8")
        frame = captures / (name + ".png")
        actor.ctl("screenshot", str(frame))
        frames[name] = digest(frame)

    try:
        first = observe(False)
        capture("server-initial", 41)
        if captures:
            settings["furnaces"]["gold_furnace"]["speed"] = 23
        settings["misc"]["lightupdates"] = True
        path.write_text(json.dumps(settings), encoding="utf-8")
        disabled = observe(True)
        capture("server-custom", 23)
    finally:
        path.write_bytes(original)
    restored = observe(False)
    capture("server-restored", 41)
    fixture.sprint(160)
    fixture.slot(2, "iron_ingot", 1)
    return dict(initial=first, disabled=disabled, restored=restored, ingots=1, frames=frames, gold_ticks=timings)


if __name__ == "__main__":
    CASES.clear()
    CASES["lighting"] = lighting
    main()
