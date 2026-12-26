"""Negative controls for Windows pack 15 results. Does not start the game."""
from copy import deepcopy
import json
from pathlib import Path
import sys

from check_windows15_results import verify


def test(report, screens):
    original = json.loads(report.read_bytes())
    verify(original, screens)
    controls = [
        ("runtime/release_signature_verified", False),
        ("build/manifest/target", "server"),
        ("build/packages", {}),
        ("runs/full/timings/detail/iron/ticks", 180),
        ("runs/xp/automation_awards/detail/sequential/duplicate_xp", 1),
        ("runs/inventory/foundry/detail/extractions", []),
        ("runs/smoking/wall_smoking/detail/outputs_at_500", 38),
        ("runs/smelting/installed/detail/extra_packages", {}),
        ("runs/blasting/installed/detail/verified_files/ironfurnaces_foundry", 584),
        ("runs/duo/launcher_sha256", None),
        ("runs/duo/local_server/offline", False),
        ("runs/duo/local_server/loopback", False),
        ("runs/duo/silver/counts", [1, 1]),
        ("runs/duo/silver/attempts", []),
        ("runs/duo/world_fuels/budgets/echo_shard_reloaded", [0, 0, 0]),
        ("runs/migration/verified_backup/level.dat", "0" * 64),
        ("runs/migration/input_counts/iron", 3),
        ("runs/migration/installed/26.3/extra_packages", {}),
        ("runs/migration/original_unchanged", False),
        ("runs/migration/layouts/after-13/tab", 1),
        ("runs/migration/frames", {}),
        ("runs/migration/final_cell", 1),
        ("runs/guide/guide/detail/inventory_unchanged", False),
        ("runs/combined/combined/detail/extra_transfers/smoking/checks", []),
        ("runs/terrain/terrain/detail/checks", {}),
        ("runs/mining/mining/detail/checks/voidium/count", 2),
        ("runs/depths/depths/detail/checks/wrong_upgrade_vibranium/result", "unexpected"),
        ("runs/mining/mining/detail/packages", {}),
        ("runs/depths/depths/detail/checks", {}),
        ("files/migration/after-01.png", "0" * 64),
    ]
    if "direct" in original["runs"]:
        controls.extend([
            ("runs/direct/prompt/missing", []),
            ("runs/direct/layouts/restart-01/tab", 1),
            ("runs/direct/verified_backup/level.dat", "0" * 64),
        ])
    for path, replacement in controls:
        data = deepcopy(original)
        node = data
        keys = path.split("/", 1) if path.startswith("files/") else path.split("/")
        for key in keys[:-1]:
            node = node[key]
        if node[keys[-1]] == replacement:
            raise ValueError("Unchanged fixture " + path)
        node[keys[-1]] = replacement
        try:
            verify(data, screens)
        except AssertionError:
            continue
        raise AssertionError("Accepted invalid result " + path)
    print("Rejected", len(controls), "invalid Windows reports.")


if __name__ == "__main__":
    test(*map(Path, sys.argv[1:]))
