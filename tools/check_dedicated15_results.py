"""Verify offline Windows dedicated results and compare all 60 records to Linux."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
from zipfile import ZipFile

from check_native_build import digest, check_source
from smoke import require
from windows_server15 import FURNACE, LAUNCHER, PACKAGE, PIN, TAG, VERSION, verify_runtime

# Normalized Linux cases in the separately distributed Foundry-dev15-results.json.
LINUX_CASES = "d75b1ff209f4c2fc02a6a51996349079b534df2de2ff7d9b18e1a23de020d8ce"
CLIENT_INDEX = "ab6a0f7a06d8058bb61fcb60d699aac5eec1f24260b18a53acb36b621642c55d"
SUMS = "ea0bc73372ba40ad96a0de67b4b02e82af8c3fabd4d4dfdba2e86c27b7e95953"
ARCHIVES = dict(server="ba189f2c149c20a60ad65a5b1c28f187f7ff223ad6557c1562d0961c3ae4de72",
                client="4d0e39a0ac9219f02e17b0d9b0ef9ea8346a23116bb507599b6cfe48037a31e7")
LOCAL = dict(offline=True, loopback=True, whitelist=True, rcon=False, query=False,
             names=["FurnaceMenuCI", "FurnaceMenuPeer"])


def normalize(cases):
    rows = cases.copy()
    for name, data in cases.items():
        if not name.endswith("_nbt"):
            continue
        require(len(data) == 2 and re.fullmatch(
            r"\[\d\d:\d\d:\d\d\] \[Server thread/INFO\]: \[Not Secure\] \[Server\] if_test_barrier_[a-f0-9]{32}",
            data[1]), name)
        m = re.fullmatch(r"\[\d\d:\d\d:\d\d\] \[Server thread/INFO\]: System chat: "
                         r"4, 200, 2 has the following block data: (.+)", data[0])
        require(m, name)
        rows[name] = m[1]
    return sha256(json.dumps(rows, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def build_check(row, package, target):
    runtime, manifest, native = row["runtime"], row["manifest"], row["native"]
    files = runtime["runtime_files_sha256"]
    require(runtime["release_signature_verified"] is True and runtime["sdk_tag"] == "sdk-" + PIN
            and runtime["signed_sums_sha256"] == SUMS and runtime["runtime_archive_sha256"] == ARCHIVES[target],
            "Wrong runtime receipt")
    if target == "server":
        verify_runtime(files)
        require(row["engine_sha256"] == files["horizon-engine.exe"] and row["launcher_sha256"] == LAUNCHER,
                "Wrong server executable")
    else:
        raw = json.dumps(files, sort_keys=True, separators=(",", ":")).encode()
        require(sha256(raw).hexdigest() == CLIENT_INDEX and row["client_sha256"] == files["horizon-client.exe"],
                "Wrong client runtime")
    source = check_source(manifest, package, PIN, target, VERSION, FURNACE)
    require(manifest["base"] == TAG and manifest["rust_target"] == "x86_64-pc-windows-gnu"
            and manifest["profile"] == "optimized" and manifest["route"] == "prebuilt"
            and manifest["rust"] == "1.99.1" and manifest["horizon_mixins"] ==
            "4b21053b491513f3991272cca1898e39889de06c", "Toolchain")
    raw = json.dumps(manifest, separators=(",", ":")).encode()
    require(sha256(raw).hexdigest() == row["manifest_sha256"], "Manifest digest")
    libs = {v["file"]: v["sha256"] for v in manifest["libraries"]}
    require(len(manifest["libraries"]) == 2 and set(libs) == {"iron_furnaces_horizon.dll", "horizon_patch.dll"}
            and {v["kind"] for v in manifest["libraries"]} == {"patch", "mod"}
            and native == dict(target=target, sdk=PIN, version=VERSION, package_sha256=PACKAGE,
                               source_sha256=source, libraries=libs), "Mod libraries")


def verify(report, package, screens, linux):
    require(digest(package) == PACKAGE, "Wrong standalone mod")
    server = report["server"]
    client = report["client"]
    build_check(server, package, "server")
    build_check(client, package, "client")
    probe = report["probe"]
    restored = probe["restored"]
    require(probe["verified_signature"] is True and probe["rejected"] == [
                "existing_destination", "horizon-engine.exe", "horizon_mod_wasm.dll", "iron_furnaces_horizon.dll",
                "horizon_patch.dll", "horizon-native-mods/ironfurnaces_foundry/horizon-mod.toml"]
            and restored["manifest_sha256"] == server["manifest_sha256"]
            and restored["libraries"] == server["native"]["libraries"] and restored["mod_files"] == 585
            and restored["runtime_files_sha256"] == server["runtime"]["runtime_files_sha256"],
            "Export repeat")
    require(report["resources"] == dict(game="26.4.1", files=23650,
            index_sha256="0ce349f0e5c20327aa8ad5e7b716829ce33811188a28dbcd77ab76189a06c4a2"),
            "Resource mismatch")
    dedicated = report["dedicated"]
    require(dedicated["status"] == "passed" and dedicated["offline"] is True
            and dedicated["recorded_sdk"] == dedicated["expected_sdk"] == PIN
            and dedicated["engine_sha256"] == server["engine_sha256"]
            and dedicated["recorded_target"] == "server"
            and dedicated["native_export_manifest_sha256"] == server["manifest_sha256"], "Wrong dedicated run")
    baseline = json.loads(linux.read_bytes())
    require(baseline["server-build"]["package_sha256"] == PACKAGE
            and baseline["dedicated"]["status"] == "passed" and baseline["pin"] == PIN
            and len(dedicated["cases"]) == 60 and normalize(dedicated["cases"]) ==
            normalize(baseline["dedicated"]["cases"]) == LINUX_CASES, "Windows and Linux cases")
    logs = report["starts"]
    require(set(logs) == {f"server-{i}.log" for i in range(1, 31)} and len(set(logs.values())) == 30
            and all(re.fullmatch("[a-f0-9]{64}", v) for v in logs.values()), "Server start records")
    require(report["settings"] == {"server-ip": "127.0.0.1", "white-list": "true", "online-mode": "false",
                                   "enable-query": "false", "enable-rcon": "false"}, "Loopback settings")
    groups = report["multiplayer"]
    require(set(groups) == {"duo", "factory", "lighting"}, "Multiplayer groups")
    for name, group in groups.items():
        run = group["result"]
        require(group["server"] == LOCAL and run["status"] == "passed" and run["sdk"] == PIN
                and run["client_sha256"] == client["client_sha256"] and run["server_sha256"] == server["engine_sha256"]
                and run["simultaneous_clients"] == 2 and not run.get("gui_atlas_diagnostics"), name)
    duo = groups["duo"]["result"]
    require(duo["checks"] == baseline["multi"]["checks"] and len(set(duo["checks"])) == 22, "Contested recipe")
    require(duo["contested_recipient"] in LOCAL["names"], "Unknown winner")
    full = duo["full_inventory_rejection"]
    partial = duo["partial_inventory_extraction"]
    logout = duo["disconnect_award"]
    require(full["remaining_output"] == full["remaining_recipe_bank"] == 1
            and full["recipe_awards"] == 0 and not full["pending_extraction"]
            and full["incompatible_items"] == 2304, "Full inventory")
    require(partial["initial_output"] == 2 and partial["first_take"] ==
            partial["remaining_output_after_first_take"] == partial["second_take"] == 1
            and partial["duplicate_recipe_awards"] == 0 and partial["subsequent_ticks"] == 320,
            "Partial inventory")
    require(logout["actor_gold_after_click"] - logout["actor_gold_before"] == 1
            and logout["bank_pending_after_click"] and logout["pending_extraction_after_click"]
            and not logout["bank_pending_after_offline_tick"], "Logout")
    factory = groups["factory"]["result"]
    split = factory["factory_auto_split"]
    require(split["disabled_initial"] == [5, 0] and split["enabled"] == split["after_restart"] == [3, 2]
            and split["disabled_after_320_ticks"] == [1, 6] and split["energy"] == split["outputs"] == 0,
            "Factory restart")
    idle = split["occupied_lanes_idle"]
    require(len(factory["checks"]) == len(set(factory["checks"])) == 15 and idle["ticks"] == 20
            and idle["initial"] == idle["java_expected"] == [1, 6] and idle["energy"] == 0
            and idle["server_items"] and idle["server_items"][0].endswith(
                '[{count: 1, Slot: 5b, id: "ironfurnaces:augment_factory"}, '
                '{count: 1, Slot: 9b, id: "minecraft:raw_iron"}, {count: 6, Slot: 10b, id: "minecraft:raw_iron"}]'),
            "Idle factory inventory")
    lighting = groups["lighting"]["result"]
    require(lighting["checks"] == ["two_clients_joined", "server_light_setting_reaches_both_clients"],
            "Light checks")
    light = lighting["light"]
    require(light["gold_ticks"] == {"server-initial": 41, "server-custom": 23, "server-restored": 41}
            and light["ingots"] == 1 and set(light["frames"]) == set(light["gold_ticks"]), "Cook times")
    for stage, value in (("initial", "cde"), ("disabled", "000"), ("restored", "cde")):
        mode = "off" if stage == "disabled" else "normal"
        require(len(light[stage]) == 2 and all(p["block_light"] == value and "lit=true" in p["state"]
                and "light_mode=" + mode in p["state"] for p in light[stage]), stage)
    with ZipFile(screens) as z:
        expected = {key + "/results.json" for key in (*groups, "dedicated")}
        expected.update("lighting/" + key + ".png" for key in light["frames"])
        require(set(z.namelist()) == expected and len(z.namelist()) == len(expected), "Archive layout")
        for key in expected:
            name, file = key.split("/")
            data = z.read(key)
            if file == "results.json":
                run = dedicated if name == "dedicated" else groups[name]["result"]
                require(json.loads(data) == run, key)
            else:
                require(sha256(data).hexdigest() == light["frames"][Path(file).stem]
                        and data.startswith(b"\x89PNG\r\n\x1a\n"), key)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path)
    parser.add_argument("package", type=Path)
    parser.add_argument("screens", type=Path)
    parser.add_argument("linux", type=Path)
    args = parser.parse_args()
    verify(json.loads(args.report.read_bytes()), args.package, args.screens, args.linux)
    print("Verified Windows server and client records, Linux comparison and three multiplayer scenarios.")
