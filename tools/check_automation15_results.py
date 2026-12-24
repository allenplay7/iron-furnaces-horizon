"""Check Windows 15.1 automated ME jobs against the verified build and Linux cases."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
from zipfile import ZipFile

from ae2_depths15 import HASHES, check_view
from check_native_build import digest
from check_pack15_results import AUTOMATION
from smoke import require
from trio15_pins import GUIDE_PACK, GUIDE_TRIO, PACKAGE, PIN
from windows_depths15 import NAME

LINUX = "c44cac6dc0f277e509eee4a2f8369b46973c11a5c97a80fe7302df7990192cb9"
WINDOWS = "67774246cae63930eb3ca18224ff048ca3074b4a720197d6b5ee889af78c1b5c"
NETWORK = {"server-ip": "127.0.0.1", "online-mode": "false", "white-list": "true",
           "enable-query": "false", "enable-rcon": "false"}
CLIENTS = {"pattern": ["client-deposit"], "power": ["client-deposit", "client-withdraw", "client-peer"]}
SCREENS = {"pattern": {"encoded-pattern.png"}, "power": {"terminal-outage.png", "terminal-withdrawal.png"}}


def baseline(folder):
    def load(filename, expected):
        path = folder / filename
        require(digest(path) == expected, filename)
        return json.loads(path.read_bytes())
    require(digest(folder / NAME) == GUIDE_PACK, "Unexpected pack")
    return (load("Foundry-pack15-results.json", LINUX),
            load("Foundry-DepthsServer15.1-results.json", WINDOWS))


def check_power(row):
    outage = row["outage"]
    require(row["power"] == dict(generated=6400, stored=5880, consumed=520)
            and outage["before_fe"] > 0 and outage["drained_fe"] == 0 and outage["restored_fe"] > 13
            and outage["disconnected_ticks"] == ((outage["before_fe"] + 12) // 13) * 4 + 32
            and row["withdrawal_fe"] > 13 and row["withdrawal_tick"] > outage["disconnected_ticks"],
            "Invalid terminal energy or withdrawal")
    for stage in ("before_join", "after_logout"):
        validate_flags(row["network_view"][stage], True)
    for stage in ("joined", "online", "offline", "restored"):
        check_view(row["network_view"][stage], stage != "offline")


def validate_flags(view, enabled):
    for name, keys in (("terminal", ("powered", "with_channel")), ("drive", ("powered",))):
        for key in keys:
            require(view[name]["server"][key] == {"true": enabled, "false": not enabled}, (name, key))


def check_idle(row):
    evidence = row["empty_network"]
    before, after = evidence["sprint"], evidence["normal"]
    phases, live = evidence["phases"], evidence["live_ticks"]
    require(before["tick"] % 4 == 0 and before["fe"] == 27630 and len(phases) == 4, "Idle start")
    require([p["tick"] - before["tick"] for p in phases] == [5, 10, 15, 20], "Paused phases")
    require(live == sorted(set(live)) and all(sum(t % 4 == i for t in live) >= 4 for i in range(4))
            and phases[-1]["tick"] + 12 <= min(live) <= max(live) <= after["tick"]
            and after["tick"] - phases[-1]["tick"] >= 40, "Live terminal flags")
    for item in phases + [after]:
        elapsed = item["tick"] - before["tick"]
        require(before["fe"] - item["fe"] == 13 * (elapsed // 4), "Idle cost")
    for item in [before] + phases:
        validate_flags(item["view"], item["tick"] % 4 != 0)
    for name, fields in (("terminal", ("powered", "with_channel")), ("drive", ("powered",))):
        for field in fields:
            value = after["view"][name]["server"][field]
            require(value in ({"true": True, "false": False}, {"true": False, "false": True}), "Idle flags")


def verify(rows, pictures, linux, windows):
    build = windows["build"]
    require(set(rows) == set(AUTOMATION) | set(CLIENTS), "Incomplete scenario list")
    frames = {}
    for name, row in rows.items():
        old = linux["runs" if name in CLIENTS else "automation"][name]
        count, starts = AUTOMATION.get(name, (7, 3) if name == "pattern" else (10, 2))
        roles = CLIENTS.get(name, [])
        require(row["checks"] == old["checks"] and len(set(row["checks"])) == len(row["checks"]) == count
                and row["status"] == "passed" and row["sdk"] == PIN, name)
        require(row["server_sha256"] == build["runtime"]["server"]["runtime_files_sha256"]["horizon-engine.exe"]
                and row["package_hashes"] == HASHES and row["ae2_sha256"] == HASHES["ae2_horizon"]
                and row["ae2_native_source_sha256"] == GUIDE_TRIO["ae2_horizon"][1]
                and row["partners"] == windows["probe"]["restored"]["partners"]
                and row["pack_sha256"] == GUIDE_PACK, ("Mixed build", name))
        require(row["network"] == NETWORK and row["offline_loopback"] is True
                and row["installed"] == ["server"] + roles and row["restarts"] == starts - 1
                and len(set(row["server_logs"])) == len(row["server_logs"]) == starts
                and set(row["client_logs"]) == {role + ".log" for role in roles}
                and all(re.fullmatch("[0-9a-f]{64}", h) for h in
                        row["server_logs"] + list(row["client_logs"].values())), ("Wrong sessions", name))
        if roles:
            require(row["client_sha256"] == build["client"]["exe_sha256"]
                    and row["foundry_source_sha256"] == GUIDE_TRIO["ironfurnaces_foundry"][1]
                    and set(row["screens"]) == SCREENS[name], name)
            frames.update(row["screens"])
        else:
            require(row["foundry_sha256"] == PACKAGE and row["ae2_mode"] == "depths15.1-native"
                    and row["native_mods"] == build["server"]["mods"], name)
            for field in ("lots", "contention", "energy_samples"):
                if field in old:
                    require(row[field] == old[field], (name, field))
    check_power(rows["power"])
    check_idle(rows["generator-recovery"])
    with ZipFile(pictures) as z:
        require(len(z.namelist()) == 3 and set(z.namelist()) == set(frames), "Wrong capture set")
        for name, checksum in frames.items():
            data = z.read(name)
            require(data.startswith(b"\x89PNG\r\n\x1a\n") and sha256(data).hexdigest() == checksum, name)


def read(folder):
    report = json.loads((folder / "Foundry-Automation15.1-results.json").read_bytes())
    return (report, folder / "Foundry-Automation15.1-screens.zip", *baseline(folder))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    verify(*read(parser.parse_args().folder))
    print("Verified 94 checks across 42 dedicated starts and four client sessions.")
