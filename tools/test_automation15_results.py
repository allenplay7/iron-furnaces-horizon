"""Reject changed seven-mod ME processing and rendered terminal records."""
import argparse
from copy import deepcopy
from pathlib import Path

from check_automation15_results import read, verify


def test(folder):
    report, *inputs = read(folder)
    verify(report, *inputs)
    controls = [
        ("pattern/client_sha256", "bad"),
        ("pattern/server_sha256", "bad"),
        ("pattern/package_hashes/jei_hzn", "wrong"),
        ("pattern/partners", {}),
        ("pattern/sdk", "old"),
        ("pattern/pack_sha256", "wrong"),
        ("pattern/checks", []),
        ("pattern/screens/encoded-pattern.png", "bad"),
        ("pattern/restarts", 0),
        ("power/client_logs", {}),
        ("power/installed", ["server"]),
        ("power/network/online-mode", "true"),
        ("power/network/server-ip", "0.0.0.0"),
        ("power/offline_loopback", False),
        ("power/outage/drained_fe", 1),
        ("power/outage/restored_fe", 0),
        ("power/outage/disconnected_ticks", 0),
        ("power/withdrawal_fe", 0),
        ("power/network_view/online/terminal/server/with_channel/true", False),
        ("power/network_view/offline/drive/server/powered/false", False),
        ("power/network_view/restored/terminal/state", "ae2:terminal[powered=false,with_channel=false]"),
        ("generator-recovery/energy_samples/no_duplicate_after_reload/acceptor_fe", 27631),
        ("generator-recovery/empty_network/normal/fe", 27630),
        ("generator-recovery/empty_network/sprint/view/drive/server/powered", {"true": True, "false": True}),
        ("generator-recovery/empty_network/live_ticks", [1, 2, 3, 4]),
        ("generator-recovery/empty_network/phases", []),
        ("power/network_view/before_join/drive/server/powered/true", False),
        ("power/network_view/after_logout/terminal/server/with_channel/true", False),
        ("full/server_logs", []),
        ("full/native_mods", []),
        ("full/ae2_mode", "trio15-native"),
        ("factory-only/status", "failed"),
        ("factory-contention/contention/outputs", 4),
        ("factory-contention/contention/factory_fe", 11999),
        ("component-lots/lots/unmarked_raw", 0),
        ("timing-only/checks", []),
        ("same-product-only/restarts", 1),
        ("terminal-power/energy_samples/10944/five_coal", 0),
    ]
    for key, value in controls:
        changed = deepcopy(report)
        target = changed
        *fields, name = key.split("/")
        for field in fields:
            target = target[field]
        if target[name] == value:
            raise ValueError("Unchanged " + key)
        target[name] = value
        try:
            verify(changed, *inputs)
        except AssertionError:
            continue
        raise AssertionError("Accepted " + key)
    print("Rejected", len(controls), "altered automation reports.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    test(parser.parse_args().folder)
