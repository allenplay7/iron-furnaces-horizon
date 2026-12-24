"""Check Windows pack 15 build, play, upgrade and screenshot records offline."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
from zipfile import ZipFile

from check_pack15_results import EXTRA, MODES, recorded_frames
from package_guide15 import corrected_inputs
from trio15_pins import GUIDE_TRIO, GUIDE_PACK
from check_windows_pack import DEPTHS_PACK
from package_pack15 import inputs
from smoke import TIERS, require
from test_combined_partners import REOPEN, partners
from trio15_pins import PIN, SOURCES, ZIP_DIGESTS, PACKAGE as FURNACE_PACKAGE


def check_migration(m, installed, native, *, direct=False):
    old = {k: list(v) for k, v in (SOURCES if direct else REOPEN).items()}
    game = "26.4.1" if direct else "26.3"
    origin = "pack15" if direct else "26.3"
    changed = {k: v[0] for k, v in old.items() if v != native[k]}
    require(m["status"] == "passed" and (m["old_sources"], m["new_sources"]) == (old, native)
            and (m["old_resources"], m["new_resources"]) == (game, "26.4.1"), "Upgrade route")
    earlier = m["installed"][origin]
    require(earlier["pack_sha256"] == (ZIP_DIGESTS[7] if direct else DEPTHS_PACK) and earlier["native_sources"] == old
            and earlier["extra_packages"] == EXTRA and m["installed"]["26.4.1"] == installed,
            "Installed migration builds")
    items = m["prompt"]["missing"]
    require(m["prompt"]["mode"] == "missing-mods" and len(items) == len(changed)
            and {v["mod"]: v["saved_version"] for v in items} == changed
            and all(not v["blocks"] and not v.get("content") and v["code"]
                    and v["current_version"] == native[v["mod"]][0] for v in items), "Upgrade warning")
    files = m["original_snapshot"]
    backup = {k: v for k, v in files.items() if k != "session.lock"}
    require(m["original_unchanged"] and m["backup_verified"] and "level.dat" in backup
            and all(re.fullmatch("[0-9a-f]{64}", v) for v in files.values())
            and m["original_files"] == len(files) and m["verified_backup_files"] == len(backup)
            and m["verified_backup"] == backup, "Backup mismatch")
    tiers = [k for k, _, _ in TIERS]
    layouts = {f"{stage}-{n:02}": dict(slots=[303, 304, 305] if stage == "before"
                                        else [300, 301, 302], tab=int(stage == "before"))
               for stage in ("before", "after", "restart") for n in range(1, 14)}
    require(m["tiers"] == tiers and m["input_counts"] == dict(zip(tiers, range(1, 14)))
            and m["layouts"] == layouts and set(m["frames"]) ==
            {*(key + ".png" for key in layouts), "pack-upgrade.png", "migrated-cell.png"},
            "Changed wall or menu")
    require(m["verified_after_restart_ticks"] == 320 and m["final_cell"] == 0
            and m["final_player"] == 1, "Migration silver count")


def check_build(report, installed, native, corrected):
    build = report["build"]
    runtime = report["runtime"]
    manifest = build["manifest"]
    files = runtime["runtime_files_sha256"]
    require(runtime["sdk_tag"] == "sdk-" + PIN and runtime["release_signature_verified"] is True
            and len(files) == 9 and files["horizon-client.exe"] == build["exe_sha256"]
            and "horizon_mod_host.dll" in files and manifest["horizon"] == PIN
            and manifest["profile"] == "optimized" and manifest["target"] == "client"
            and manifest["rust_target"] == "x86_64-pc-windows-gnu" and manifest["route"] == "prebuilt"
            and not manifest["left_out"] and report["resources"]["game"] == "26.4.1", "Runtime")
    expected = corrected_inputs() if corrected else inputs(7)
    pack = GUIDE_PACK if corrected else ZIP_DIGESTS[7]
    require(build["mode"] == "installed" and build["pack_sha256"] == pack
            and build["packages"] == expected and build["native_sources"] == native
            and build["verified_files"] == dict(ae2_horizon=1494, ironfurnaces_foundry=585, jei_hzn=121)
            and len(manifest["mods"]) == 3
            and {m["id"]: [m["version"], m["sha256"]] for m in manifest["mods"]} == native
            and len(build["libraries"]) == 4 and build["libraries"] ==
            {v["file"]: v["sha256"] for v in manifest["libraries"]}, "Installation")
    keys = ("build", "pack_sha256", "native_sources", "verified_files", "exe_sha256",
            "manifest_sha256", "libraries")
    require(installed == dict({k: build[k] for k in keys}, extra_packages=EXTRA), "Wrong build")


def verify(report, screens):
    runs = report["runs"]
    installed = runs["full"]["installed"]["detail"]
    corrected = installed["pack_sha256"] == GUIDE_PACK
    native = {k: list(v) for k, v in (GUIDE_TRIO if corrected else SOURCES).items()}
    check_build(report, installed, native, corrected)
    check_migration(runs["migration"], installed, native)
    groups = dict(full="timings economics augments upgrades menu hoppers blocked batch_capacity "
                       "remainders augment_swap persistence", inventory="stock foundry",
                  xp="recipe_award factory_awards automation_awards",
                  **{k: "wall_" + k for k in MODES},
                  **{k: k for k in ("guide", "terrain", "depths", "mining", "combined")})
    expected = {*groups, "duo", "migration"}
    if corrected:
        expected.add("direct")
    require(set(runs) == expected, "Unexpected run list")
    if corrected:
        check_migration(runs["direct"], installed, native, direct=True)
    details = {}
    for name, keys in groups.items():
        cases = runs[name]
        require(set(cases) == {"installed", *keys.split()}
                and cases["installed"]["detail"] == installed
                and all(case["status"] == "passed" for case in cases.values()), name)
        details.update({k: cases[k]["detail"] for k in keys.split()})
    require(details["timings"] == {k: dict(ticks=t, first_batch=n) for k, t, n in TIERS}
            and details["economics"] == dict(ordinary_tiers=9, outputs_per_coal=8)
            and details["upgrades"]["inventory_and_work"] == "preserved"
            and details["batch_capacity"]["consumed_inputs"] == 3
            and details["persistence"]["continued_cooking"] == "passed", "Core gameplay")
    for name in ("stock", "foundry"):
        rows = details[name]["extractions"]
        require([r["expected"] for r in rows] == [8, 8, 1] and all(
            r["authoritative"] == r["closed_client"] == r["expected"] == r["click_counts"][-1]
            for r in rows), name)
    mixed = details["recipe_award"]["mixed_bank"]
    require(details["recipe_award"]["duplicate_xp"] == mixed["duplicate_xp"] == 0
            and mixed["loaded_width"] == 3 and mixed["opened_width"] == 19
            and not mixed["stale_crafting_awarded"] and mixed["inventory_final"] == 1, "Recipe XP")
    for name in ("blasting", "smoking", "blasting_gold"):
        row = details["factory_awards"][name]
        require(row["duplicate_xp"] == 0 and row["awards"] == 1, name)
    for name in ("sequential", "first_tick"):
        require(details["automation_awards"][name]["duplicate_xp"] == 0, name)
    require(report["wall_frames"]["package_sha256"] == FURNACE_PACKAGE, "Wrong wall package")
    for mode in MODES:
        wall = details["wall_" + mode]
        require(wall["recipe"] == mode and wall["hot_light"] == [14] * 39 and wall["saved_tick"] == 57
                and wall["outputs_at_180"] == wall["outputs_at_500"] == 39
                and set(wall["screenshots"]) == {"wall-cold.png", "wall-hot.png"}, mode)
        for file, digest in wall["screenshots"].items():
            frame = report["wall_frames"]["frames"][mode + "/" + file]
            require(frame["sha256"] == digest and len(frame["faces"]) == 39, file)
            suffix = "_furnace_front" + ("_on" if file == "wall-hot.png" else "")
            suffix += {"smelting": "", "blasting": "_blast", "smoking": "_smoke"}[mode]
            for index, face in enumerate(frame["faces"]):
                skin = ("ordinary", "spooky", "xmas")[index // 13]
                tier = TIERS[index % 13][0]
                require(face["tier"] == tier and face["skin"] == skin
                        and face["texture"] == (tier if skin == "ordinary" else skin) + suffix
                        and 0.9 <= face["correlation"] <= 1.0
                        and face["correlation"] - face["closest_other"] >= 0.00999, file)
    for name, count in (("depths", 24), ("terrain", 3), ("mining", 3)):
        row = details[name]
        require(row["packages"] == EXTRA and len(row["checks"]) == count, name)
    for metal, tier, dim in (("stellarite", "allthemodium", "overworld"),
                             ("infernium", "vibranium", "the_nether"),
                             ("voidium", "unobtainium", "the_end")):
        raw = "vastdepths:raw_" + metal
        terrain = details["terrain"]["checks"][metal]
        mined = details["mining"]["checks"][metal]
        recipes = details["depths"]["checks"]
        require(terrain["dimension"] == dim and terrain["ore"] == "vastdepths:" + metal + "_ore"
                and terrain["loaded_count"] > 0 and terrain["inventory"] == {terrain["tool"]: 1, raw: 1}
                and mined["drop"] == raw and mined["ingot"] == "vastdepths:" + metal + "_ingot"
                and mined["tick"] == 160 and mined["count"] == 1 and mined["extra_ticks"] == 320, metal)
        for name in (tier + "_furnace", "upgrade_" + tier):
            require(recipes[name]["result"] == "ironfurnaces:" + name
                    and recipes["mixed_" + name]["result"] is None
                    and recipes["wrong_" + name]["result"] is None, name)
    guide, combined = details["guide"], details["combined"]
    require(len(guide["frames"]) == 56 and guide["inventory_unchanged"] and guide["sources"] == native,
            "Guide")
    require(len(combined["checks"]) == 8 and combined["sources"] == native, "Combined")
    for mode in MODES:
        row = combined["iron"] if mode == "smelting" else combined["extra_transfers"][mode]
        require(len(row["checks"]) == 15 and row["sdk"] == PIN and row["sources"] == native, mode)

    duo = runs["duo"]
    local, silver = duo["local_server"], duo["silver"]
    require(duo["status"] == "passed" and len(set(duo["checks"])) == 25
            and duo["client_sha256"] == installed["exe_sha256"] and duo["native_version"] == installed["build"]
            and duo["launcher_sha256"] == report["build"]["launcher_sha256"] and duo["sdk"] == PIN
            and duo["native_sources"] == native and duo["extra_packages"] == EXTRA
            and duo["partners"] == [list(p) for p in partners(SOURCES)] and not duo["gui_atlas_diagnostics"]
            and local["offline"] and local["loopback"] and local["whitelist"]
            and not local["rcon"] and not local["query"] and len(set(local["names"])) == 2
            and duo["simultaneous_clients"] == 2, "Launcher multiplayer")
    require(len(duo["depths"]["checks"]) == 3
            and all(v["retained_input"] == 7 for v in duo["depths"]["checks"].values())
            and duo["world_fuels"]["budgets"] == dict(echo_shard=[12340, 6160, 24680],
                iron_ingot=[9980, 4980, 19960], quartz=[0, 0, 0], echo_shard_reloaded=[4720, 2360, 9440]),
            "Partner state")
    require(len(silver["attempts"]) == 5 and sorted(silver["counts"]) == [0, 1]
            and sorted(v["counts"] for v in silver["single_withdrawals"]) == [[0, 1], [1, 0]]
            and all(v["counts"] == v["server_counts"] and sorted(v["counts"]) == [0, 1]
                    for v in silver["attempts"] + silver["single_withdrawals"]), "Silver withdrawals")
    with ZipFile(screens) as z:
        files = report["files"]
        require(sorted(z.namelist()) == sorted(files), "Capture set changed")
        for key, digest in files.items():
            group, name = key.split("/")
            data = z.read(key)
            require(group in runs and sha256(data).hexdigest() == digest, key)
            if name == "results.json":
                require(json.loads(data) == runs[group], key)
            else:
                require(name.endswith(".png") and data.startswith(b"\x89PNG\r\n\x1a\n")
                        and (digest in json.dumps(runs[group])
                             or key in ("full/furnace-world.png", "full/furnace-menu.png")), key)
        for name, run in runs.items():
            require(name + "/results.json" in files, name)
            captures = {v for k, v in files.items() if k.startswith(name + "/") and k.endswith(".png")}
            for key, digest in recorded_frames(run):
                require(digest in captures, key)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path)
    parser.add_argument("screens", type=Path)
    args = parser.parse_args()
    verify(json.loads(args.report.read_bytes()), args.screens)
    print("Verified Windows pack 15 gameplay, migration and captures.")
