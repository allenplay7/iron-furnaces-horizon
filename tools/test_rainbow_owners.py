"""Check Rainbow bonus ownership with two real offline loopback clients."""
import re
import time
import uuid

from rendered_loopback_client import LoopbackClient
from smoke import require


def identity(server, name):
    for line in server.command(f"data get entity {name} UUID"):
        found = re.search(r"\[I;\s*(-?\d+),\s*(-?\d+),\s*(-?\d+),\s*(-?\d+)\]", line)
        if found:
            return str(uuid.UUID(bytes=b"".join((int(n) & 0xffffffff).to_bytes(4, "big")
                                             for n in found.groups())))
    raise AssertionError(f"Could not read offline player identity for {name}")


def exercise(s, actor, peer, mark, prepare_return=None):
    owner = identity(s, actor.name)
    other = identity(s, peer.name)
    require(owner != other, "Distinct players required")
    s.command("tick freeze")
    tiers = ("copper", "iron", "silver", "gold", "diamond", "emerald", "crystal", "obsidian", "netherite")
    rainbow, heater, second = "12 200 10", "13 200 10", "12 200 12"
    positions = [f"{x} 200 10" for x in range(len(tiers))]

    def claim(pos, player):
        s.command(f'data merge block {pos} {{Owner:"{player}"}}')
        s.condition(f'if data block {pos} {{Owner:"{player}"}}')

    def charge():
        return s.number(f"data get block {heater} energy", r"has the following block data:\s*(\d+)")

    def bonus(enabled):
        s.condition(f"if data block {rainbow} {{RainbowGen:{int(enabled)},GenerationRate:{50000 if enabled else 0}}}")

    def stage(pos, tier):
        s.command(f"setblock {pos} ironfurnaces:{tier}_furnace")
        s.condition(f"if block {pos} ironfurnaces:{tier}_furnace")

    def install(pos, player):
        s.command(f"item replace block {pos} container.5 with ironfurnaces:augment_generator")
        s.condition(f'if data block {pos} Items[{{Slot:5b,id:"ironfurnaces:augment_generator"}}]')
        claim(pos, player)

    def measure():
        before = charge()
        s.sprint(3)
        after = charge()
        require(after - before == 150000, ("Wrong bonus for three ticks", before, after))
        return after - before

    for p, tier in zip(positions, tiers):
        stage(p, tier)
    stage(rainbow, "million")
    stage(second, "million")
    s.command(f"setblock {heater} ironfurnaces:heater")
    s.sprint(1)
    for p in positions:
        install(p, other if p == positions[0] else owner)
    install(rainbow, owner)
    install(second, other)
    s.command(f"data merge block {rainbow} {{Side5:2}}")
    s.sprint(1)
    for p in positions:
        s.command(f"item replace block {p} container.6 with minecraft:coal 64")
    s.sprint(8)
    for p in positions:
        rate = s.number(f"data get block {p} GenerationRate", r"has the following block data:\s*(\d+)")
        require(rate > 0, ("Required tier was idle", p))
    bonus(False)
    require(charge() == 0, "Peer generator counted toward owner's required tiers")
    mark("eight_owned_plus_one_peer_tier_produce_no_bonus")
    claim(positions[0], owner)
    s.sprint(3)
    bonus(True)
    first = measure()
    mark("nine_owned_tiers_enable_50000_fe_per_tick_despite_peer_rainbow")
    claim(second, owner)
    s.sprint(3)
    bonus(False)
    baseline = charge()
    s.sprint(4)
    require(charge() == baseline, "Duplicate Rainbow credited after settling")
    mark("second_owned_rainbow_suppresses_bonus")
    claim(second, other)
    s.sprint(3)
    bonus(True)
    mark("peer_rainbow_restores_single_owner_eligibility")
    actor.stop()
    deadline = time.monotonic() + 30
    while time.monotonic() < deadline:
        gone, _ = s.probe_condition(f"unless entity @a[name={actor.name}]")
        if gone:
            break
        time.sleep(.25)
    else:
        raise AssertionError("Owner remained connected")
    s.condition(f"if entity @a[name={peer.name}]")
    baseline = charge()
    s.sprint(8)
    bonus(False)
    require(charge() == baseline, "Offline owner received bonus with peer present")
    mark("offline_owner_no_energy_while_peer_remains")
    # Login duration depends on client startup. Pause every fuel clock so
    # the three-tick ownership check cannot straddle a coal boundary.
    def remaining(p):
        return s.number(f"data get block {p} GeneratorRemaining", r"has the following block data:\s*(\d+)")

    paused = [remaining(p) for p in positions]
    for p in positions:
        s.command(f"data merge block {p} {{RedstoneMode:1}}")
    s.command("tick unfreeze")
    returning = LoopbackClient(s.args, s, actor.name, "-owner-back", rendered=bool(prepare_return))
    if prepare_return:
        prepare_return(returning)
    try:
        returning.start()
        returning.until(lambda state: bool(state.get("server") and state.get("player")),
                        timeout=getattr(s.args, "join_timeout", None))
        s.command("tick freeze")
        require(identity(s, actor.name) == owner, "Owner changed on reconnect")
        s.condition(f"if entity @a[name={peer.name}]")
        require(charge() == baseline, "Energy changed while generators were gated")
        require([remaining(p) for p in positions] == paused, "Fuel consumed while gated")
        mark("all_nine_fuel_budgets_preserved_during_login")
        for p in positions:
            s.command(f"data merge block {p} {{RedstoneMode:0}}")
        s.sprint(4)
        bonus(True)
        resumed = measure()
        mark("same_owner_rejoins_and_recovers_exactly_one_bonus")

        # Exercise the boundary separately. Emerald spends its 32,000 FE
        # coal budget in 100 ticks. A queued coal must restore eligibility
        # after the tick with zero remaining burn. Empty the test receiver
        # before measuring to keep its capacity out of the result.
        emerald = positions[tiers.index("emerald")]
        budget = remaining(emerald)
        require(budget > 640 and budget % 320 == 0, budget)
        s.sprint(budget // 320 - 2)
        s.command(f"data merge block {heater} {{energy:0}}")
        require(charge() == 0, "Receiver reset failed")
        samples = []
        for expected in (320, 0, 31680, 31360):
            before = charge()
            s.sprint(1)
            require(remaining(emerald) == expected, ("Emerald fuel", expected))
            delta = charge() - before
            require(delta in (0, 50000), ("Unexpected Rainbow rate", delta))
            bonus(delta > 0)
            samples.append(delta)
        # Block tick order can expose the boundary on this tick or the next.
        require(samples in ([50000, 0, 50000, 50000], [50000, 50000, 0, 50000]), samples)
        mark("one_idle_bonus_tick_at_emerald_fuel_boundary_then_automatic_resume")
        if prepare_return:
            from test_ae2_processing_return import check_wasm_log
            check_wasm_log(returning.log.read_text(encoding="utf-8", errors="replace").splitlines())
            mark("returning_owner_loaded_verified_partners")
        return dict(required_tiers=list(tiers), before_logout_fe_per_three_ticks=first,
                    during_logout_fe_per_eight_ticks=0, after_rejoin_fe_per_three_ticks=resumed,
                    paused_budgets=paused, emerald_boundary_fe=samples,
                    setup="Command-assigned owner fields using two live players' server identities")
    finally:
        returning.stop()
