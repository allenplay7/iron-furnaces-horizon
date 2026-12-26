"""Inputs and restart checks for the seven-mod Foundry 15.1 AE2 game tests."""
from hashlib import sha256
from io import BytesIO
import json
from zipfile import ZipFile

from check_native_build import digest, package_source_digest
from package_ae2_timing import verify_libraries
from smoke import require
from trio15_pins import EXPECTED, GUIDE_JEI, GUIDE_PACK, GUIDE_TRIO, PACKAGE, PIN
from windows_depths15 import PARTNERS, configuration, write_files, compare

HASHES = dict(EXPECTED, jei_hzn=GUIDE_JEI)


def check_build(pack, engine, foundry, target):
    require(digest(pack) == GUIDE_PACK, "Expected the exact seven-mod pack 15.1")
    if foundry is not None:
        require(digest(foundry) == PACKAGE, "Expected Foundry dev.15")
    require(target in ("client", "server") and engine.is_file(), "Missing native executable")
    m = json.loads(engine.with_name("native-mods.json").read_bytes())
    require(m["horizon"] == PIN and m["target"] == target and not m["left_out"]
            and len(m["mods"]) == len(GUIDE_TRIO)
            and {v["id"]: (v["version"], v["sha256"]) for v in m["mods"]} == GUIDE_TRIO,
            "Expected all three exact native builds for pack 15.1")
    verify_libraries(m, engine, GUIDE_TRIO)
    with ZipFile(pack) as archive:
        for name, (version, source) in GUIDE_TRIO.items():
            data = archive.read(f"horizon-native-mods/{name}-{version}.hmod")
            require(sha256(data).hexdigest() == HASHES[name], name)
            meta, calculated = package_source_digest(BytesIO(data))
            require((meta["id"], meta["version"], calculated) == (name, version, source), name)
    return HASHES, GUIDE_TRIO


def install(pack, directory, result, *, server=False):
    require(digest(pack) == GUIDE_PACK, "Pack changed before installation")
    with ZipFile(pack) as archive:
        files = {name: archive.read("horizon-mods/" + name) for name in PARTNERS}
    if server:
        props = directory / "server.properties"
        require({"online-mode=false", "server-ip=127.0.0.1"} <= set(props.read_text().splitlines()),
                "Use the offline loopback fixture")
    write_files(directory / "horizon-mods", files)
    compare(directory / "horizon-mods", files)
    with (directory / "horizon-mods.txt").open("xb") as f:
        f.write(configuration())
    if server:
        with props.open("a", encoding="ascii") as f:
            f.write("white-list=true\nenable-query=false\nenable-rcon=false\n")
        whitelist = directory / "whitelist.json"
        if not whitelist.exists():
            whitelist.write_bytes(b"[]")
        result.update(pack_sha256=GUIDE_PACK, partners={k: sha256(v).hexdigest() for k, v in files.items()})
    result.setdefault("installed", []).append("server" if server else directory.name)


def check_sessions(server, result):
    from test_ae2_processing_return import check_wasm_log
    props = dict(row.split("=", 1) for row in (server.world / "server.properties").read_text().splitlines()
                 if "=" in row and not row.startswith("#"))
    required = {"server-ip": "127.0.0.1", "online-mode": "false", "white-list": "true",
                "enable-query": "false", "enable-rcon": "false"}
    require(all(props.get(k) == v for k, v in required.items()), "Unexpected network configuration")
    logs = [server.root / f"server-{i}.log" for i in range(1, server.generation + 1)]
    require(logs and len(logs) == len(list(server.root.glob("server-*.log"))), "Missing server session")
    clients = sorted(server.root.glob("client-*.log"))
    require(sorted(result["installed"]) == sorted(["server"] + [p.stem for p in clients]),
            "Missing partner installation")
    for path in logs + clients:
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
        check_wasm_log(lines)
        if path in logs:
            require(any("RUNNING IN OFFLINE" in line for line in lines), "Expected offline server")
    result.update(server_logs=[digest(p) for p in logs], restarts=len(logs) - 1, network=required,
                  client_logs={p.name: digest(p) for p in clients})


def network_view(server, client=None, *, terminal_x=8):
    """Read the network's block flags independently from its energy meter."""
    def measure(x, block, flags):
        pos = [str(x), "200", "2"]
        observed = {}
        for flag in flags:
            observed[flag] = {value: server.probe_condition(
                f"if block {' '.join(pos)} {block}[{flag}={value}]")[0] for value in ("true", "false")}
            require(sum(observed[flag].values()) == 1, ("Ambiguous property", block, flag))
        row = dict(server=observed)
        if client:
            rendered = client.ctl("block", *pos)["state"]
            require(rendered.startswith(block + "["), ("Unexpected network block", rendered))
            row["state"] = rendered
        return row

    return dict(terminal=measure(terminal_x, "ae2:terminal", ("powered", "with_channel")),
                drive=measure(terminal_x - 1, "ae2:drive", ("powered",)))


def check_view(view, active):
    require(set(view) == {"terminal", "drive"}, "Incomplete terminal observation")
    for key, flags in (("terminal", ["powered", "with_channel"]), ("drive", ["powered"])):
        row = view[key]
        require(row["state"].startswith("ae2:" + key + "[") and row["state"].endswith("]"), key)
        state = dict(entry.split("=") for entry in row["state"].split("[")[1][:-1].split(","))
        for flag in flags:
            require(row["server"][flag] == {"true": active, "false": not active}
                    and state[flag] == str(active).lower(), ("Inconsistent state", key, flag))


def empty_network(server):
    """Compare a tick sprint with ordinary ticks on the same unoccupied network."""
    import time

    def sample():
        return dict(view=network_view(server, terminal_x=7), tick=server.game_time(),
                    fe=server.number("data get block 5 200 2", r"\benergy: (\d+)"))

    before = sample()
    # The energy meter bills 13 FE per four ticks. A paused screenshot of
    # a single phase can miss the network's active state. Sample the same
    # powered network at all four offsets and during uninterrupted gameplay.
    phases = []
    for _ in range(4):
        server.sprint(5)
        phases.append(sample())
    live = []
    server.command("tick unfreeze")
    try:
        deadline = time.monotonic() + 20
        while server.game_time() < phases[-1]["tick"] + 12:
            require(time.monotonic() < deadline, "Ordinary ticks stalled")
            time.sleep(.15)
        # The tick query is conditional on all three properties in one command.
        # A missing response is a failure, never an observation to discard.
        command = ("execute if block 7 200 2 ae2:terminal[powered=true,with_channel=true] "
                   "if block 6 200 2 ae2:drive[powered=true] run time query gametime")
        while any(sum(t % 4 == i for t in live) < 4 for i in range(4)):
            require(time.monotonic() < deadline, "Missing terminal phases")
            tick = server.number(command, r"The game time is (\d+) tick")
            if not live or tick != live[-1]:
                live.append(tick)
            if len(live) % 5 == 2:
                time.sleep(.07)
        while server.game_time() < phases[-1]["tick"] + 40:
            require(time.monotonic() < deadline, "Ordinary ticks stalled")
            time.sleep(.1)
    finally:
        server.command("tick freeze")
    after = sample()
    require(before["fe"] == 27630, "Wrong post-restart energy")
    for item in phases + [after]:
        elapsed = item["tick"] - before["tick"]
        require(before["fe"] - item["fe"] == 13 * (elapsed // 4), ("Unexpected idle cost", item))
    return dict(sprint=before, phases=phases, live_ticks=live, normal=after)
