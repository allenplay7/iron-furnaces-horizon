"""Reject changes to the pack 15.1 dedicated Windows report."""
import argparse
from copy import deepcopy
import json
from pathlib import Path

from check_depths_server15_results import verify
from windows_depths15 import NAME


def test(folder):
    screens = folder / "Foundry-DepthsServer15.1-screens.zip"
    data = json.loads((folder / "Foundry-DepthsServer15.1-results.json").read_bytes())
    verify(folder, data, screens, folder / NAME)
    failures = [
        ("build/launcher", "wrong"),
        ("build/client/native_sources", {}),
        ("build/server/target", "client"),
        ("build/runtime/server/release_signature_verified", False),
        ("build/runtime/client/runtime_files_sha256/horizon-client.exe", "changed"),
        ("build/runtime/server/runtime_files_sha256/horizon-engine.exe", "changed"),
        ("probe/rejected", []),
        ("probe/restored/partners", {}),
        ("probe/restored/libraries", {}),
        ("probe/restored/verified_files/jei_hzn", 120),
        ("runs/duo/checks", []),
        ("runs/duo/local_server/whitelist", False),
        ("runs/duo/extra_packages", {}),
        ("runs/duo/depths/checks/stellarite/retained_input", 6),
        ("runs/duo/world_fuels/budgets/echo_shard_reloaded", [0, 0, 0]),
        ("runs/duo/shared_page/pages/peer-fresh", [303, 304, 305]),
        ("runs/duo/simultaneous_clients", 1),
        ("runs/duo/silver/counts", [1, 0]),
        ("runs/duo/silver/attempts/0/counts", [1, 1]),
        ("runs/duo/silver/attempts/2/server_counts", [0, 0]),
        ("runs/duo/silver/single_withdrawals/0/initial_client_counts", [1, 1]),
        ("runs/duo/world_fuels/frames/quartz", "bad"),
        ("runs/spectator/spectator/spectator_ingots", 1),
        ("runs/spectator/spectator/recipe_awards", 2),
        ("runs/owners/rainbow/during_logout_fe_per_eight_ticks", 50000),
        ("runs/owners/rainbow/after_rejoin_fe_per_three_ticks", 0),
    ]
    for path, bad in failures:
        changed = deepcopy(data)
        field = changed
        *others, key = path.split("/")
        for name in others:
            field = field[int(name)] if isinstance(field, list) else field[name]
        if bad == field[key]:
            raise AssertionError("Unchanged " + path)
        field[key] = bad
        try:
            verify(folder, changed, screens, folder / NAME)
        except AssertionError:
            continue
        raise AssertionError("Accepted " + path)
    print("Rejected", len(failures), "changed pack server records.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    test(parser.parse_args().folder)
