"""Negative controls against the exact completed offline gameplay run. No saves are edited."""
import argparse
import json
from pathlib import Path
from unittest.mock import patch

from check_pack14_results import check_automation, check_inventory, check_viewer
from smoke import require


def reject(root, check, folder, mutate):
    path = root / folder / "results.json"
    before = path.read_bytes()
    report = json.loads(before)
    mutate(report)
    changed = json.dumps(report).encode()
    require(json.loads(changed) != json.loads(before), "Negative control did not change its input")
    read = Path.read_bytes
    # Simulate a damaged report in memory. Keep the same native archives, logs and screenshots.
    with patch.object(Path, "read_bytes", lambda p: changed if p == path else read(p)):
        try:
            check(root)
        except AssertionError:
            pass
        else:
            raise AssertionError(("Invalid result accepted", folder))
    require(path.read_bytes() == before, "Original evidence changed")


def run(root):
    check_inventory(root)
    check_automation(root)
    check_viewer(root)
    for phase in ("closed", "settled_40_ticks", "reloaded"):
        reject(root, check_inventory, "inventory-sync-recipe_award",
               lambda r: r["recipe_award"]["detail"]["mixed_bank"][phase].update(client_gold=2))
    reject(root, check_inventory, "inventory-sync-foundry",
           lambda r: r["foundry"]["detail"]["extractions"][2].update(authoritative=2))
    reject(root, check_automation, "pack14-timing-only", lambda r: r["checks"].pop())
    reject(root, check_automation, "pack14-component-lots", lambda r: r["lots"].update(ingots=6))
    reject(root, check_automation, "pack14-factory-contention",
           lambda r: r["contention"].update(order=[5, 7, 7]))
    reject(root, check_automation, "pack14-factory-contention",
           lambda r: r["server_logs"].reverse())
    reject(root, check_automation, "pack14-terminal-power",
           lambda r: r["energy_samples"]["10944"].update(one_coal=13))
    reject(root, check_automation, "pack14-generator-recovery",
           lambda r: r["energy_samples"]["still_disconnected"].update(acceptor_fe=1))
    reject(root, check_automation, "pack14-generator-recovery",
           lambda r: r["energy_samples"]["no_duplicate_after_reload"].update(acceptor_fe=27631))
    reject(root, check_viewer, "pack14-viewer", lambda r: r.pop("blasting"))
    reject(root, check_viewer, "pack14-viewer",
           lambda r: r["smoking"]["detail"]["checks"].pop("full_retry"))
    reject(root, check_viewer, "pack14-viewer",
           lambda r: r["smelting"]["detail"].update(frame="0" * 64))
    print("Rejected all 14 altered reports. Original files preserved.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    run(parser.parse_args().root)
