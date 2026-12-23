"""Check complete pack 14 gameplay results before staging the standalone candidate."""
import argparse
import json
from pathlib import Path
import re

from check_native_build import digest
from rebuild_pack_14 import EXPECTED, REOPEN
from smoke import require
from test_jei_handbook import PIN
from test_jei_packaged_transfer import MODES, TRANSFER_COUNT


def passed(result):
    require(result["status"] == "passed", "Gameplay case did not pass")
    return result["detail"]


def check_inventory(root):
    def read(name):
        report = json.loads((root / f"inventory-sync-{name}/results.json").read_bytes())
        return passed(report[name])

    for name in ("stock", "foundry"):
        data = read(name)
        rows = data["extractions"]
        require(data["stock_furnace"] is (name == "stock")
                and [(r["material"], r["expected"]) for r in rows] ==
                [("iron", 8), ("gold", 8), ("gold", 1)], "Missing shift-click control")
        for row in rows:
            require(row["authoritative"] == row["closed_client"] == row["expected"]
                    == row["click_counts"][-1] == max(row["click_counts"]),
                    "Inventory did not agree after transfer")
    bank = read("recipe_award")["mixed_bank"]
    require(bank["loaded_width"] == 3 and bank["opened_width"] == 19
            and bank["inventory_before"] == bank["duplicate_xp"] == 0
            and bank["inventory_after"] == bank["inventory_final"] == bank["collected_xp"] == 1
            and bank["stale_crafting_awarded"] is False, "Invalid mixed recipe result")
    for phase in ("closed", "settled_40_ticks", "reloaded"):
        row = bank[phase]
        require(row["client_gold"] == row["clear_query_gold"] == 1
                and row["client_gold_locations"] == [dict(section="hotbar", slot=8, count=1)]
                and row["nearby_gold_entities"] == row["furnace_gold"] == 0,
                ("Gold count or location changed", phase))


def check_automation(root):
    server = digest(root / "pack14-server/horizon-engine")
    for name, count, restarts in (("timing-only", 9, 1), ("component-lots", 7, 3),
                                  ("factory-contention", 11, 3)):
        data = json.loads((root / f"pack14-{name}/results.json").read_bytes())
        mods = data["native_mods"]
        require(data["status"] == "passed" and data["ae2_mode"] == "pack14-native"
                and data["sdk"] == PIN and data["server_sha256"] == server
                and len(mods) == len(REOPEN)
                and {m["id"]: (m["version"], m["sha256"]) for m in mods} == REOPEN
                and data["package_hashes"] == EXPECTED and data["offline_loopback"] is True
                and data["restarts"] == restarts and len(data["server_logs"]) == restarts + 1
                and all(re.fullmatch("[0-9a-f]{64}", h) for h in data["server_logs"])
                and len(set(data["checks"])) == len(data["checks"]) == count,
                ("Incomplete AE2 results", name))
        for i, expected in enumerate(data["server_logs"], 1):
            require(digest(root / f"pack14-{name}/server-{i}.log") == expected,
                    ("Server log changed", name, i))
        if name == "timing-only":
            require("shorter_second" in data["checks"] and "speed_augment_first" in data["checks"]
                    and "all_four_outputs_survive_restart_without_replay" in data["checks"],
                    "Unexpected dispatch behavior")
        elif name == "component-lots":
            require(data["lots"] == dict(lots={"11": 3, "22": 2}, unmarked_raw=1,
                                         ingots=5, spent_fe=20000, restarts=3),
                    "Tagged items or factory charge changed")
        else:
            row = data["contention"]
            require(row["inputs"] == row["outputs"] == 3 and row["factory_fe"] == 12000
                    and sorted(row["order"]) == [5, 7, 9], "Competing request lost or repeated")


def check_viewer(root):
    folder = root / "pack14-viewer"
    data = json.loads((folder / "results.json").read_bytes())
    require(data.keys() == MODES.keys(), "Missing JEI category")
    for name, (ingredient, *_) in MODES.items():
        row = passed(data[name])
        require(row["sdk"] == PIN and row["sources"] == {k: list(v) for k, v in REOPEN.items()}
                and row["ingredient"] == "minecraft:" + ingredient
                and len(row["checks"]) == TRANSFER_COUNT
                and row["checks"]["full_inventory_partial_debit"]["hotbar"] == [3]
                and row["frame"] == digest(folder / (name + ".png")),
                ("Incomplete JEI transfer evidence", name))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    root = parser.parse_args().root
    check_inventory(root)
    check_automation(root)
    check_viewer(root)
    print("Verified standalone inventory, AE2 dispatch and factory jobs, and JEI transfers.")
