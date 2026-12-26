"""Check the offline pack 15 report and its unmodified captured frames."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from zipfile import ZipFile

from smoke import require
from package_depths import DEPTHS
from package_depths_pack import LINK
from test_combined_partners import partners
from trio15_pins import EXPECTED, PIN, SOURCES, ZIP_DIGESTS
from package_pack15 import PACKS

AUTOMATION = {"timing-only": (9, 2), "generator-recovery": (9, 4), "terminal-power": (3, 1),
              "component-lots": (7, 4), "factory-contention": (11, 4), "provider-ports": (6, 1),
              "same-product-only": (2, 3), "factory-only": (4, 3), "full": (26, 15)}
NATIVE = {k: list(v) for k, v in SOURCES.items()}
EXTRA = {"vastdepths": DEPTHS, "foundry_depths": LINK}
MODES = ("smelting", "blasting", "smoking")


def verify(report, screens):
    require(report["packages"] == {PACKS[k]: v for k, v in ZIP_DIGESTS.items()},
            "Incorrect delivery hashes")
    executables = {}
    for target, binary in (("client", "horizon-client"), ("server", "horizon-engine")):
        data = report["builds"][target]
        require(data["hashes"] == EXPECTED and data["sources"] == NATIVE and
                data["sdk"] == PIN and data["target"] == target and
                data["runtime"]["release_signature_verified"] is True and
                len(data["libraries"]) == 4 and {v["mod"] for v in data["libraries"]}
                == {*SOURCES, "horizon_patch"}, "Build receipt mismatch")
        executables[target] = data["runtime"]["runtime_files_sha256"][binary]
    for name, (count, starts) in AUTOMATION.items():
        r = report["automation"][name]
        require(r["status"] == "passed" and r["sdk"] == PIN and r["offline_loopback"]
                and r["package_hashes"] == EXPECTED and r["ae2_mode"] == "trio15-native"
                and r["server_sha256"] == executables["server"]
                and len(r["checks"]) == count and len(r["server_logs"]) == starts
                and r["restarts"] == starts - 1, name)
    runs = report["runs"]
    for name, count in (("power", 10), ("pattern", 7), ("duo", 24)):
        r = runs[name]
        require(r["status"] == "passed" and r["sdk"] == PIN and len(r["checks"]) == count
                and all(r[k + "_sha256"] == v for k, v in executables.items()), name)
        if name != "duo":
            require(r["package_hashes"] == EXPECTED and r["offline_loopback"], name)
    power = runs["power"]
    outage = power["outage"]
    require(outage["before_fe"] > 0 and outage["drained_fe"] == 0 and outage["restored_fe"] > 13
            and power["withdrawal_fe"] > 13 and "empty_retry_no_duplicate" in power["checks"]
            and "unpowered_withdrawal_rejected_after_restart" in power["checks"]
            and "same_open_menu_refreshed_on_generator_reconnect" in power["checks"], "Power recovery")
    duo = runs["duo"]
    local = duo["local_server"]
    require(local["offline"] and local["loopback"] and local["whitelist"]
            and not local["rcon"] and not local["query"] and len(set(local["names"])) == 2
            and duo["simultaneous_clients"] == 2 and duo["native_sources"] == NATIVE
            and duo["extra_packages"] == EXTRA and sorted(duo["silver"]["counts"]) == [0, 1]
            and duo["partners"] == [list(p) for p in partners(SOURCES)]
            and len(duo["depths"]["checks"]) == 3
            and all(v["retained_input"] == 7 for v in duo["depths"]["checks"].values())
            and duo["world_fuels"]["budgets"]["echo_shard_reloaded"] == [4720, 2360, 9440],
            "Multiplayer consistency")

    def result(name, key=None):
        case = runs[name][key or name]
        require(case["status"] == "passed", name)
        detail = case["detail"]
        if name != "terrain":
            require(detail["sources"] == NATIVE, name)
        return detail

    combined = result("combined")
    require(len(combined["checks"]) == 8, "Silver case incomplete")
    for mode in MODES:
        for row in (result("viewer", mode), combined["iron"] if mode == "smelting" else
                    combined["extra_transfers"][mode]):
            require(len(row["checks"]) == 15 and row["sdk"] == PIN
                    and row["sources"] == NATIVE, mode)
        wall = result(mode, "wall_" + mode)
        require(wall["recipe"] == mode and wall["packages"] == EXTRA
                and wall["hot_light"] == [14] * 39 and wall["saved_tick"] == 57
                and wall["outputs_at_180"] == wall["outputs_at_500"] == 39, mode)
        for frame, digest in wall["screenshots"].items():
            entry = report["wall_frames"]["frames"][mode + "/" + frame]
            require(digest == entry["sha256"] and len(entry["faces"]) == 39, frame)
    guide = result("guide")
    require(len(guide["frames"]) == 56 and guide["inventory_unchanged"], "Guide")
    control = result("control")
    require(control["packages"] == {"vastdepths": DEPTHS} and len(control["checks"]) == 12
            and sum(v.get("result", False) is None for v in control["checks"].values()) == 6,
            "Disabled recipe control")
    for name, count in (("depths", 24), ("terrain", 3), ("mining", 3)):
        row = result(name)
        require(row["packages"] == EXTRA and len(row["checks"]) == count, name)
    for name in ("stock", "foundry"):
        rows = result(name)["extractions"]
        require([v["expected"] for v in rows] == [8, 8, 1] and all(
            v["authoritative"] == v["closed_client"] == v["expected"] == v["click_counts"][-1]
            for v in rows), name)
    require(result("recipe_award")["duplicate_xp"] == 0, "Duplicate payout")
    factory = result("factory_awards")
    for name in ("blasting", "smoking", "blasting_gold"):
        require(factory[name]["duplicate_xp"] == 0 and factory[name]["awards"] == 1, name)
    for name in ("sequential", "first_tick"):
        require(result("automation_awards")[name]["duplicate_xp"] == 0, name)

    with ZipFile(screens) as archive:
        require(sorted(archive.namelist()) == sorted(report["files"]), "File set changed")
        for path, expected in report["files"].items():
            blob = archive.read(path)
            require(sha256(blob).hexdigest() == expected, path)
            name, file = path.split("/")
            if file == "results.json":
                require(json.loads(blob) == runs[name], path)
            else:
                require(file.endswith(".png") and expected in json.dumps(runs[name]), path)
        for name, data in runs.items():
            require(name + "/results.json" in report["files"], name)
            for file, digest in recorded_frames(data):
                require(digest in [v for k, v in report["files"].items() if
                                   k.startswith(name + "/") and k.endswith(".png")], file)


def recorded_frames(obj):
    if isinstance(obj, dict):
        for key, value in obj.items():
            if key in ("screens", "frames", "named_frames", "screenshots"):
                yield from value.items()
            elif key == "frame":
                yield key, value
            else:
                yield from recorded_frames(value)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path)
    parser.add_argument("screens", type=Path)
    args = parser.parse_args()
    verify(json.loads(args.report.read_bytes()), args.screens)
    print("Checked pack 15 results and game captures.")
