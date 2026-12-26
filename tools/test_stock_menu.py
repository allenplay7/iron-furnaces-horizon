"""Exercise storage terminals and an ordinary chest in the same rendered world."""
from check_native_build import digest
from smoke import CASES, require, main
from test_combined_partners import HINTS, NOTICE_PAIR, PAGES, STOCK, SWAPS, NAMES, REOPEN, prepare, validate

ITEM = "minecraft:iron_ingot"
CELL = "data get block 6 200 2 Items"


def run(s):
    require(validate(s) in (STOCK, HINTS, NOTICE_PAIR, PAGES, SWAPS, NAMES, REOPEN), "Expected the stock-menu trio")
    frames = {}
    checks = []

    def click(slot, action="shift"):
        s.call("click-slot", slot, *([action] if action else []))
        s.call("wait", 28)

    def capture(key):
        s.call("wait", 6)
        s.call("scroll-at", 20, 40, 0)
        s.call("wait", 8)
        frame = s.run / (key + ".png")
        s.call("screenshot", str(frame))
        frames[key] = digest(frame)

    def menu():
        return s.call("menu")

    def expect(player, cell, cursor=0):
        actual = s.call("inventory")["counts"].get(ITEM, 0)
        snapshot = menu()
        carried = snapshot["carried"]
        held = sum(p["stack"]["count"] for p in snapshot["slots"]
                   if p["slot"] < 36 and p["stack"]["item"] == ITEM)
        expected = s.command(CELL)["chat"]
        if cell:
            require(any('k: ["minecraft:iron_ingot|0|0|"]' in line and
                        f'a: [L; {cell}L]' in line for line in expected), expected)
        else:
            require(any("ae2:item_storage_cell_1k" in line and ITEM not in line for line in expected), expected)
        # Horizon inventory totals include the cursor. Verify all three
        # quantities independently so a duplicated slot cannot hide in the sum.
        require(actual == player + cursor and held == player, (actual, held, player, cursor))
        require((carried is None and not cursor) or
                (cursor and carried and carried["item"] == ITEM and carried["count"] == cursor), carried)
        require(player + cell + cursor == 7, "Expected exactly seven ingots")

    def open_at(x):
        s.call("tp", x + .5, 200, .5)
        s.call("interact", x, 200, 2, "north")
        s.call("wait", 25)

    def inventory_slot():
        slots = [p["slot"] for p in menu()["slots"]
                 if p["slot"] < 36 and p["stack"]["item"] == ITEM]
        require(len(slots) == 1, slots)
        return slots[0]

    s.command("gamemode creative")
    s.command("clear @s")
    s.command("fill 2 199 -1 10 199 5 minecraft:stone")
    s.setblock((4, 200, 2), "minecraft:chest")
    s.command("item replace block 4 200 2 container.0 with minecraft:iron_ingot 7")
    for x, z, block in ((6, 2, "drive"), (6, 1, "creative_energy_cell"), (7, 2, "terminal")):
        s.command(f"setblock {x} 200 {z} ae2:{block}")
    # Let the server size the newly placed drive before inserting a cell.
    s.sprint(20)
    s.command("item replace block 6 200 2 container.0 with ae2:item_storage_cell_1k")
    s.sprint(80)
    s.command("gamemode survival")
    s.command("tick unfreeze")
    open_at(4)
    capture("chest")
    click(300)
    expect(7, 0)
    click(inventory_slot())
    s.expect_slot((4, 200, 2), 0, ITEM, 7)
    click(300)
    expect(7, 0)
    checks.append("ordinary_chest_deposit_and_withdrawal")
    s.call("close")
    open_at(7)
    click(inventory_slot())
    expect(0, 7)
    capture("standard")
    checks.append("deposit_seven")
    s.call("click-at", 106, 72)
    s.call("wait", 44)
    capture("compact")
    expect(0, 7)
    click(300)
    expect(7, 0)
    click(inventory_slot())
    expect(0, 7)
    checks.append("compact_withdraw_and_redeposit")
    s.call("click-at", 106, 99)
    s.call("wait", 44)
    capture("restored")
    expect(0, 7)
    click(300, "right")
    expect(0, 3, 4)
    click(300, None)
    expect(0, 7)
    checks.append("right_click_rounds_up_and_returns_four")
    click(300, None)
    expect(0, 0, 7)
    click(300, None)
    expect(0, 7)
    checks.append("cursor_withdraw_and_redeposit")
    click(300)
    expect(7, 0)
    click(300)
    expect(7, 0)
    s.call("close")
    s.command("tick freeze")
    s.sprint(320)
    require(s.call("inventory")["counts"].get(ITEM) == 7, "Unexpected count after idle")
    checks.append("final_withdraw_empty_retry_and_idle")
    return dict(checks=checks, frames=frames)


if __name__ == "__main__":
    CASES.clear()
    CASES["stock"] = run
    main(prepare=prepare, partner=True)
