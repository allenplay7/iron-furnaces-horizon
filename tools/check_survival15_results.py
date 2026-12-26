"""Verify the Windows survival and machine results against dev.15 and pack 15.1."""
import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from zipfile import ZipFile

from check_native_build import digest
from check_pack15_results import EXTRA
from test_combined_partners import partners
from check_windows15_results import check_build
from smoke import TIERS, require
from test_crafting_table import OPTIONAL, ingredients
from test_power import CASES as POWER
from test_survival_upgrades import ROUTES
from trio15_pins import GUIDE_TRIO, PACKAGE, PIN

MACHINES = {
    "tools": "redstone copy_reload wireless wireless_unloaded rainbow_network modes_skins",
    "generation": "generator_economics special_fuels energy_link generator_swap factory_swap",
    "factory": "factory_lanes factory_safety factory_mixed_split factory_tier_batches factory_recipe_modes",
    "storage": "migration vanilla_upgrade power_reload factory_reservation_restart factory_input_replacement",
    "transfer": "automation processing_retry_restart factory_hopper_pattern hopper_routes",
}
GROUPS = {k: ["power_" + case for case in cases.split()] for k, cases in MACHINES.items()}
GROUPS.update(craft=["crafting", "silver_crafting"], routes=["survival_upgrade_routes", "settings"],
              survival_drops=["survival_drops"], seasonal=["seasonal"], rainbow_coal=["rainbow_coal"])
STAGES = ("original", "pumpkin", "gift", "reloaded", "reset")


def recipes(package):
    tables = {"crafting": {}, "silver_crafting": {}}
    with ZipFile(package) as z:
        for name in z.namelist():
            if not name.startswith("data/ironfurnaces/recipe/") or not name.endswith(".json"):
                continue
            recipe = json.loads(z.read(name))
            if recipe["type"] not in ("minecraft:crafting_shaped", "minecraft:crafting_shapeless"):
                continue
            tags = OPTIONAL.intersection(ingredients(recipe).values())
            if tags and tags != {"#c:ingots/silver"}:
                continue
            result = recipe["result"]
            table = tables["silver_crafting" if tags else "crafting"]
            table[Path(name).stem] = {result["id"]: result.get("count", 1)}
    require([len(t) for t in tables.values()] == [35, 5], "Wrong recipe set")
    return tables


def controls(settings):
    expected = [("AugmentTab", 1, False), ("AugmentTab", 0, False)]
    for side, initial in enumerate((2, 1, 4, 4, 4, 4)):
        expected.extend([(f"Side{side}", (initial + 1) % 5, False), (f"Side{side}", initial, True)])
    for field, values in (("AutoInput", [1, 0]), ("AutoOutput", [1, 0]),
                          ("RedstoneMode", [1, 2, 3, 4, 0]), ("RedstoneValue", [1, 0, 0, 15, 15]),
                          ("Side0", [0]), ("AutoSplit", [1, 0])):
        expected.extend((field, v, False) for v in values)
    clicks = [dict(field=k, expected=v, actual=v, right=r) for k, v, r in expected]
    require(settings == dict(clicks=clicks, reset_faces=6), "Settings")


def machines(d):
    power = {k.removeprefix("power_"): v for k, v in d.items() if k.startswith("power_")}
    require(set(power) == set(POWER) and all(power.values()), "Power case coverage")
    batches = {k: dict(ticks=t, batch=b, energy=4000) for k, t, b in TIERS}
    batches["limited_output"] = dict(input_consumed=1, output_added=1, energy=4000)
    require(power["factory_tier_batches"] == batches, "Factory cost or throughput")
    for key, energy, rate in (("normal", 32000, 40), ("speed", 16000, 80), ("fuel", 64000, 30)):
        require(power["generator_economics"][key] == dict(energy=energy, rate=rate), key)
    require(power["energy_link"] == dict(generated=32000, two_operations=8000, remaining=24000)
            and power["special_fuels"] == dict(smoking=48000, blasting=10000, rainbow_coal_final_use=4000)
            and power["rainbow_network"]["bonus_energy"] == 500000, "Generator accounting")
    require(power["wireless_unloaded"] == dict(source_distance=1014, initial_chunk="unloaded",
                                              cost=2000, result="one smelt"), "Remote heater")
    saved = power["factory_reservation_restart"]
    require(saved["results"] == 2 and saved["total_energy_debit"] == 8000
            and saved["paid_checkpoint"]["energy"] == 2575, "Reservation")
    swapped = power["factory_input_replacement"]
    require((swapped["cancelled_paid_energy"], swapped["completed_energy"],
             swapped["output_count"], swapped["remaining_input"]) == (1000, 4000, 1, 1), "Replacement")
    for name in ("factory_hopper_pattern", "processing_retry_restart"):
        require(power[name]["energy_debit"] == 4000 and power[name]["delivered"] == 1, name)


def skin_and_fuel(wall, coal):
    rows = {k: dict(burn=8*t, cook=int(t > 1),
                    input=dict(item="minecraft:raw_iron", count=1) if t > 1 else None,
                    output=None if t > 1 else dict(item="minecraft:iron_ingot", count=1))
            for k, t, _ in TIERS}
    require(wall["stages"] == {k: rows for k in STAGES}
            and set(wall["frames"]) == {k + ".png" for k in STAGES}
            and wall["retained_uses"] == 26 and wall["resets"] == 13
            and wall["outputs_at_180"] == wall["outputs_at_500"] == 13, "Skin transitions")
    checkpoints = dict(loaded=(5118, 0, 0, 0), first=(5119, 57, 104, 0),
                       first_complete=(5119, 0, 1, 1), last=(None, 1, 160, 1),
                       last_complete=(None, 0, 1, 2), idle=(None, 0, 0, 2))
    for k in ("first", "last"):
        checkpoints[k + "_restart"] = checkpoints[k]
    require(coal == {k: dict(damage=a, progress=b, remaining=c, output=d)
                     for k, (a, b, c, d) in checkpoints.items()}, "Rainbow Coal")


def faces(z, package, upstream):
    from check_wall_frames import textures, samples, identify, np
    bank = textures(package, upstream, expected=PACKAGE)
    rows = {k: samples(BytesIO(z.read("seasonal/" + k + ".png")))[13:26] for k in STAGES}
    observed = {}
    for group in (STAGES[:3], ("reset", "pumpkin", "reloaded")):
        matches = identify(np.concatenate([rows[k] for k in group]), bank, "smelting", True)
        for i, k in enumerate(group):
            observed[k] = matches[i*13:i*13+13]
    return observed


def multiplayer(report, native):
    build = report["build"]
    runs = report["runs"]
    for name in ("owners", "spectator"):
        duo = runs[name]
        require(duo["status"] == "passed" and duo["client_sha256"] == build["exe_sha256"]
                and duo["native_version"] == build["build"] and duo["sdk"] == PIN
                and duo["launcher_sha256"] == build["launcher_sha256"]
                and duo["native_sources"] == native and duo["extra_packages"] == EXTRA
                and duo["partners"] == [list(p) for p in partners(GUIDE_TRIO)]
                and duo["simultaneous_clients"] == 2 and duo["jei_observer"] is False
                and duo["local_server"] == dict(offline=True, loopback=True, whitelist=True,
                                                rcon=False, query=False, names=["FurnaceMenuCI", "FurnaceMenuPeer"]),
                name)
    menu = runs["spectator"]
    require(not menu["gui_atlas_diagnostics"] and len(set(menu["checks"])) == 7
            and "spectator_attempted_shift_click_in_open_menu" in menu["checks"]
            and menu["spectator"] == dict(screen_after_switch="inventory", spectator_ingots=0,
                                          survival_ingots=1, recipe_awards=1), "Spectator")
    owners = runs["owners"]
    rainbow = owners["rainbow"]
    # The nine generators ran for 32 ticks before the redstone pause.
    # At 1000 FE/t Netherite has just spent its full coal budget.
    rates = (40, 40, 100, 160, 240, 320, 360, 500, 1000)
    paused = [32000 - 32 * rate for rate in rates]
    require(rainbow["required_tiers"] == [k for k, _, _ in TIERS[:9]]
            and rainbow["before_logout_fe_per_three_ticks"] == 150000
            and rainbow["after_rejoin_fe_per_three_ticks"] == 150000
            and rainbow["during_logout_fe_per_eight_ticks"] == 0
            and rainbow["paused_budgets"] == paused
            and rainbow["emerald_boundary_fe"] in ([50000, 0, 50000, 50000], [50000, 50000, 0, 50000])
            and "returning_owner_loaded_verified_partners" in owners["checks"]
            and len(set(owners["checks"])) == 10, "Ownership")


def verify(report, screens, package, *, pixels=False, upstream=None):
    require(digest(package) == PACKAGE, "Unexpected standalone archive")
    runs = report["runs"]
    require(set(runs) == {*GROUPS, 'owners', 'spectator'}, "Wrong test groups")
    native = {k: list(v) for k, v in GUIDE_TRIO.items()}
    d = {}
    for name, cases in GROUPS.items():
        group = runs[name]
        require(set(group) == {"installed", *cases} and all(
            v["status"] == "passed" for v in group.values()), name)
        check_build(report, group["installed"]["detail"], native, True)
        for case in cases:
            d[case] = group[case]["detail"]
    for name, expected in recipes(package).items():
        require(d[name] == expected, name)
    require(d["survival_drops"] == {k: dict(placed=1, picked_up=1, raw_iron=7)
                                    for k, _, _ in TIERS}, "Drops")
    routes = {"ironfurnaces:upgrade_" + suffix:
              dict(source=f"ironfurnaces:{a}_furnace" if a else "minecraft:furnace",
                   target=f"ironfurnaces:{b}_furnace", retained_input=7, invalid_repeat_spent=0)
              for suffix, a, b in ROUTES}
    require(d["survival_upgrade_routes"] == routes and len(routes) == 16, "Upgrade routes")
    multiplayer(report, native)
    controls(d["settings"])
    machines(d)
    skin_and_fuel(d["seasonal"], d["rainbow_coal"])
    with ZipFile(screens) as z:
        files = {k + "/results.json" for k in runs} | {"seasonal/" + k + ".png" for k in STAGES}
        require(set(z.namelist()) == files == set(report["files"]) and len(z.namelist()) == len(files),
                "Archive layout")
        for key in sorted(files):
            group, file = key.split("/")
            data = z.read(key)
            checksum = sha256(data).hexdigest()
            require(checksum == report["files"][key], key)
            if file == "results.json":
                require(json.loads(data) == runs[group], key)
            else:
                require(d["seasonal"]["frames"][file] == checksum, file)
        if pixels or upstream:
            measured = faces(z, package, upstream)
            require(report["faces"] == measured, "Changed texture measurements")
    require(set(report["faces"]) == set(STAGES), "Missing frames")
    for stage, rows in report["faces"].items():
        require([r["tier"] for r in rows] == [k for k, _, _ in TIERS], stage)
        for r in rows:
            skin = {"pumpkin": "spooky", "gift": "xmas", "reloaded": "xmas"}.get(stage, "ordinary")
            name = r["tier"] if skin == "ordinary" else skin
            require(r["texture"] == name + "_furnace_front_on" and r["skin"] == skin
                    and 0.90 <= r["correlation"] <= 1
                    and r["correlation"] - r["closest_other"] >= 0.01, stage)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path)
    parser.add_argument("screens", type=Path)
    parser.add_argument("package", type=Path)
    parser.add_argument("--pixels", action="store_true", help="Resample screenshots with Pillow and NumPy")
    parser.add_argument("--upstream", type=Path, help="Also compare textures to the Fabric resources directory")
    args = parser.parse_args()
    verify(json.loads(args.report.read_bytes()), args.screens, args.package,
           pixels=args.pixels, upstream=args.upstream)
    print("Verified 32 single-player cases, 65 seasonal faces and two multiplayer scenarios.")
