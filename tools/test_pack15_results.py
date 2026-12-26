"""Negative controls for the offline report. Does not launch the game."""
from copy import deepcopy
import json
from pathlib import Path
import sys

from check_pack15_results import verify


def reject(original, screens, path, replacement):
    data = deepcopy(original)
    *keys, leaf = path.split("/")
    node = data
    for key in keys:
        node = node[key]
    if node[leaf] == replacement:
        raise ValueError("Control would not change the fixture")
    node[leaf] = replacement
    try:
        verify(data, screens)
    except AssertionError:
        return
    raise AssertionError("Accepted invalid result " + path)


def test(report, screens):
    data = json.loads(report.read_bytes())
    verify(data, screens)
    controls = [
        ("builds/server/runtime/release_signature_verified", False),
        ("builds/client/libraries", []),
        ("automation/full/server_logs", []),
        ("automation/component-lots/offline_loopback", False),
        ("runs/power/outage/drained_fe", 40),
        ("runs/power/outage/restored_fe", 0),
        ("runs/duo/local_server/loopback", False),
        ("runs/duo/silver/counts", [1, 1]),
        ("runs/duo/depths/checks/voidium/retained_input", 6),
        ("runs/guide/guide/detail/inventory_unchanged", False),
        ("runs/combined/combined/detail/extra_transfers/smoking/checks", []),
        ("runs/control/control/detail/checks/upgrade_vibranium/result", "unexpected"),
        ("runs/blasting/wall_blasting/detail/outputs_at_500", 38),
        ("runs/automation_awards/automation_awards/detail/first_tick/duplicate_xp", 1),
        ("runs/factory_awards/factory_awards/detail/blasting/awards", 2),
        ("runs/recipe_award/recipe_award/detail/duplicate_xp", 1),
    ]
    for path, replacement in controls:
        reject(data, screens, path, replacement)
    data["files"]["power/terminal-outage.png"] = "0" * 64
    try:
        verify(data, screens)
    except AssertionError:
        print("Rejected", len(controls) + 1, "invalid reports.")
        return
    raise AssertionError("Unexpected screenshot hash accepted")


if __name__ == "__main__":
    test(*map(Path, sys.argv[1:]))
