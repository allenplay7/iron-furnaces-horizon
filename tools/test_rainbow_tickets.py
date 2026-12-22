"""Check saved Rainbow tickets and actual server chunk residency in an offline world."""
import gzip
import re
import struct
import uuid

from smoke import WORLD, require
from test_power import CASES, main

HOME = (4, 200, 2)
REMOVED = (1024, 200, 2)
SHARED = (-1023, 200, 2)
SECOND = (-1020, 200, 2)
OTHER = (2048, 200, 2)
ALL = {(0, 0), (64, 0), (-64, 0), (128, 0)}
LIVE = {(0, 0), (-64, 0)}


def tickets(s):
    # Only this controller is in use in the isolated fixture. Check all
    # saved chunk arrays as well as the number of Rainbow owner records.
    s.call("save")
    world = s.game_dir / "saves" / WORLD
    # This fixture only visits the Overworld. Resolve its dimension
    # directory and require the ticket file even when the list empties.
    path, = world.rglob("mod_chunk_tickets.dat")
    raw = gzip.decompress(path.read_bytes())
    chunks = [struct.unpack(">ii", item) for item in re.findall(
        b"\x0b\x00\x09chunk_pos\x00\x00\x00\x02(.{8})", raw, re.S)]
    require(len(chunks) == raw.count(b"chunk_pos") == raw.count(b"rainbow")
            == raw.count(b"natural_spawning"), "Unexpected saved ticket format")
    require(len(chunks) == len(set(chunks)), "Duplicate ticket")
    return sorted(chunks)


def server_loaded(s, pos):
    answer = s.command("execute if loaded " + " ".join(map(str, pos)))["chat"]
    require(answer in (["Test passed"], ["Test failed"]), answer)
    return answer == ["Test passed"]


def observe(s, expected):
    s.sprint(40)
    for elapsed in range(0, 1201, 100):
        if elapsed:
            s.sprint(100)
        state = [server_loaded(s, p) for p in (REMOVED, SHARED, OTHER)]
        wanted = [(x >> 4, z >> 4) in expected for x, _, z in (REMOVED, SHARED, OTHER)]
        if state == wanted:
            break
    saved = tickets(s)
    print("Server", state, "saved", saved, flush=True)
    require(saved == sorted(expected) and state == wanted, (saved, expected, state, wanted))
    return dict(chunks=saved, loaded=state, ticks=40 + elapsed)


def place(s, pos):
    x, y, z = pos
    s.call("tp", x + .5, y, z - 1.5)
    s.wait_loaded(pos)
    s.call("fill", x-1, y-1, z-3, x+1, y-1, z+1, "minecraft:stone")
    s.call("tp", x + .5, y, z - 1.5)
    s.call("wait", 10)
    s.held("ironfurnaces:iron_furnace")
    s.call("wait", 6)
    s.call("place", *pos)
    s.sprint(2)
    require(s.call("block", *pos)["block"] == "ironfurnaces:iron_furnace", pos)
    query = "data get block " + " ".join(map(str, pos)) + " Owner"
    require(str(uuid.UUID(s.owner()).int) in str(s.command(query)["chat"]), "Placement owner missing")


def setup(s):
    for pos in (REMOVED, SHARED, SECOND, OTHER):
        place(s, pos)
    s.call("tp", .5, 200, .5)
    s.wait_loaded(HOME)
    s.machine(HOME, "million", "generator")
    s.merge(HOME, Owner=s.owner())
    before = observe(s, ALL)
    # Remove one whole location and one of a pair. A third furnace
    # changes owners without moving. No player is near any of the three.
    for x, y, z in (REMOVED, SHARED):
        s.command(f"setblock {x} {y} {z} minecraft:air")
        require(s.command(f"execute if block {x} {y} {z} minecraft:air")["chat"] == ["Test passed"], x)
    s.merge(OTHER, Owner="00000000-0000-0000-0000-000000000123")
    require("00000000-0000-0000-0000-000000000123" in str(
        s.command("data get block 2048 200 2 Owner")["chat"]), "Owner did not change")
    return before


def finish(s):
    after = observe(s, LIVE)
    s.stop()
    s.start()
    reopened = observe(s, LIVE)
    s.call("tp", SECOND[0]+.5, 200, .5)
    s.wait_loaded(SECOND)
    require(s.call("block", *SECOND)["block"] == "ironfurnaces:iron_furnace", "Shared furnace lost")
    s.setblock(SECOND, "minecraft:air")
    s.call("tp", .5, 200, .5)
    s.wait_loaded(HOME)
    empty = observe(s, {(0, 0)})
    s.interact(HOME, "ironfurnaces:augment_factory")
    s.sprint(3)
    require(tickets(s) == [], "Rainbow deactivation left saved tickets")
    return dict(reclaimed=after, reopened=reopened, last_removed=empty, after_mode_change=[])


def regression(s):
    return dict(before=setup(s), **finish(s))


if __name__ == "__main__":
    CASES.clear()
    CASES["rainbow_tickets"] = regression
    main()
