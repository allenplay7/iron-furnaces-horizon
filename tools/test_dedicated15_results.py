"""Regression checks for Windows server evidence. Runs offline without the game."""
from copy import deepcopy
import json
from pathlib import Path
import sys

from check_dedicated15_results import verify


def test(report, package, screens, linux):
    original = json.loads(report.read_bytes())
    verify(original, package, screens, linux)
    controls = [
        ("server/manifest/target", "client"),
        ("server/manifest/left_out", ["ironfurnaces_foundry"]),
        ("server/manifest/rust_target", "x86_64-unknown-linux-gnu"),
        ("server/manifest/profile", "development"),
        ("server/runtime/release_signature_verified", False),
        ("server/runtime/runtime_files_sha256/horizon-engine.exe", "bad"),
        ("server/native/libraries/horizon_patch.dll", "bad"),
        ("client/runtime/runtime_files_sha256/horizon-client.exe", "bad"),
        ("client/native/source_sha256", "bad"),
        ("probe/rejected", []),
        ("client/manifest_sha256", "bad"),
        ("multiplayer/factory/result/factory_auto_split/occupied_lanes_idle/ticks", 0),
        ("multiplayer/factory/result/factory_auto_split/occupied_lanes_idle/server_items", []),
        ("multiplayer/lighting/result/checks", []),
        ("resources/files", 23649),
        ("dedicated/offline", False),
        ("dedicated/native_export_manifest_sha256", "bad"),
        ("dedicated/cases/copper/ticks", 181),
        ("dedicated/cases/factory_auto_split_completion_nbt", []),
        ("dedicated/cases/ordinary_remote_chunk_reload/outputs", 2),
        ("settings/server-ip", "0.0.0.0"),
        ("settings/enable-rcon", "true"),
        ("starts", {}),
        ("multiplayer/duo/server/whitelist", False),
        ("multiplayer/duo/result/checks", []),
        ("multiplayer/duo/result/full_inventory_rejection/remaining_output", 0),
        ("multiplayer/duo/result/disconnect_award/bank_pending_after_offline_tick", True),
        ("multiplayer/duo/result/partial_inventory_extraction/duplicate_recipe_awards", 1),
        ("multiplayer/factory/result/factory_auto_split/after_restart", [5, 0]),
        ("multiplayer/lighting/result/light/gold_ticks/server-custom", 41),
        ("multiplayer/lighting/result/light/disabled", []),
        ("multiplayer/lighting/result/light/frames/server-restored", "bad"),
    ]
    for key, value in controls:
        changed = deepcopy(original)
        obj = changed
        *keys, field = key.split("/")
        for part in keys:
            obj = obj[part]
        if obj[field] == value:
            raise ValueError("Invalid test fixture " + key)
        obj[field] = value
        try:
            verify(changed, package, screens, linux)
        except AssertionError:
            continue
        raise AssertionError("Accepted " + key)
    print("Rejected", len(controls), "changed reports.")


if __name__ == "__main__":
    test(*map(Path, sys.argv[1:]))
