"""Reject altered Windows 15.1 survival measurements and substituted screenshots."""
from copy import deepcopy
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
from zipfile import ZipFile

from check_survival15_results import verify


def test(report, screens, package, *, pixels=False):
    original = json.loads(report.read_bytes())
    verify(original, screens, package, pixels=pixels)
    controls = [
        ("runtime/release_signature_verified", False),
        ("build/pack_sha256", ""),
        ("runs/transfer/installed/detail/native_sources", {}),
        ("runs/craft/crafting/status", "skipped"),
        ("runs/craft/crafting/detail/augment_speed", {}),
        ("runs/craft/silver_crafting/detail/silver_furnace", {}),
        ("runs/routes/settings/detail/clicks/2/actual", 4),
        ("runs/routes/settings/detail/clicks/3/right", False),
        ("runs/routes/settings/detail/reset_faces", 5),
        ("runs/routes/survival_upgrade_routes/detail/ironfurnaces:upgrade_copper/invalid_repeat_spent", 1),
        ("runs/survival_drops/survival_drops/detail/crystal/raw_iron", 6),
        ("runs/factory/power_factory_tier_batches/detail/million/batch", 1),
        ("runs/generation/power_energy_link/detail/remaining", 25000),
        ("runs/tools/power_wireless_unloaded/detail/initial_chunk", "loaded"),
        ("runs/storage/power_factory_reservation_restart/detail/results", 3),
        ("runs/transfer/power_factory_hopper_pattern/detail/delivered", 0),
        ("runs/seasonal/seasonal/detail/stages/reloaded/iron/burn", 1279),
        ("runs/seasonal/seasonal/detail/stages/gift/unobtainium/output", None),
        ("runs/seasonal/seasonal/detail/resets", 12),
        ("runs/rainbow_coal/rainbow_coal/detail/first_restart/damage", 5118),
        ("runs/rainbow_coal/rainbow_coal/detail/last_restart/remaining", 0),
        ("runs/rainbow_coal/rainbow_coal/detail/idle/output", 3),
        ("faces/reset/0/skin", "spooky"),
        ("faces/pumpkin/0/correlation", 0.5),
        ("runs/owners/rainbow/paused_budgets", [32000] * 9),
        ("runs/owners/local_server/loopback", False),
        ("runs/owners/local_server/whitelist", False),
        ("runs/owners/rainbow/during_logout_fe_per_eight_ticks", 50000),
        ("runs/owners/rainbow/after_rejoin_fe_per_three_ticks", 300000),
        ("runs/spectator/launcher_sha256", ""),
        ("runs/spectator/spectator/spectator_ingots", 1),
        ("runs/spectator/spectator/recipe_awards", 2),
        ("files", {}),
    ]
    for path, replacement in controls:
        data = deepcopy(original)
        node = data
        *parents, key = path.split("/")
        for parent in parents:
            node = node[int(parent) if isinstance(node, list) else parent]
        if node[key] == replacement:
            raise ValueError("Unchanged control " + path)
        node[key] = replacement
        try:
            verify(data, screens, package)
        except AssertionError:
            continue
        raise AssertionError("Accepted " + path)
    print("Rejected", len(controls), "changed records.")
    if not pixels:
        return
    # Replace a valid image, including all self-reported hashes. Only the
    # independent pixel check should catch the wrong skin.
    data = deepcopy(original)
    run = data["runs"]["seasonal"]
    with ZipFile(screens) as src:
        files = {key: src.read(key) for key in src.namelist()}
    files["seasonal/gift.png"] = files["seasonal/pumpkin.png"]
    run["seasonal"]["detail"]["frames"]["gift.png"] = sha256(files["seasonal/gift.png"]).hexdigest()
    files["seasonal/results.json"] = json.dumps(run).encode()
    buffer = BytesIO()
    with ZipFile(buffer, "w") as z:
        for key, value in files.items():
            data["files"][key] = sha256(value).hexdigest()
            z.writestr(key, value)
    verify(data, buffer, package)
    try:
        verify(data, buffer, package, pixels=True)
    except AssertionError as error:
        if "Unexpected furnace face" not in str(error):
            raise
        print("Rejected a swapped image with rewritten hashes.")
        return
    raise AssertionError("Accepted swapped image")


if __name__ == "__main__":
    test(*map(Path, sys.argv[1:4]), pixels="--pixels" in sys.argv[4:])
