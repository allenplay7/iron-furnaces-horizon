"""Check dev.16 local evidence against the package, baseline and saved screenshots."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from zipfile import ZipFile

from build_launcher_client import PACKAGE, PIN, TAG, VERSION
from check_native_build import digest, package_source_digest
from smoke import require
from trio15_pins import PACKAGE as PREVIOUS
from verify_hosted16 import verify_gameplay
from windows_server16_pins import RUNTIME_INDEX


def verify_results(data, package, screens):
    require(digest(package) == PACKAGE, "Incorrect package")
    _, source = package_source_digest(package)
    linux = data["linux"]
    for target in ("client", "server"):
        proof = linux[target]
        native = proof["build"]
        runtime = proof["signed_runtime"]
        require(native["version"] == VERSION and native["target"] == target
                and native["sdk"] == PIN and native["source_sha256"] == source
                and native["package_sha256"] == PACKAGE and len(native["libraries"]) == 2
                and runtime["release_signature_verified"] is True and runtime["sdk_tag"] == "sdk-" + PIN
                and runtime["signed_sums_sha256"] ==
                "bd12e05f31170a47a9747cb6a15f56e2802e7e7794c9e5933cf63c0ec1920060",
                "Different Linux build")
    require(linux["server"]["client_manifest_sha256"] == linux["client"]["manifest_sha256"]
            and linux["server"]["nightly"] == TAG, "Client and server pairing")
    verify_gameplay(linux["dedicated"], linux["server"], linux["settings"], linux["starts"])
    for name, count in (("duo", 22), ("factory", 15), ("lighting", 2)):
        row = data["multiplayer"][name]
        require(row["status"] == "passed" and row["sdk"] == PIN and row["simultaneous_clients"] == 2
                and len(set(row["checks"])) == count
                and row["client_sha256"] ==
                linux["client"]["signed_runtime"]["runtime_files_sha256"]["horizon-client"]
                and row["server_sha256"] == linux["dedicated"]["engine_sha256"],
                "Two-player run " + name)
    require("two_rendered_clients_contested_one_result_no_duplicate_after_320_ticks"
            in data["multiplayer"]["duo"]["checks"]
            and "auto_split_setting_and_uneven_distribution_persist_after_restart"
            in data["multiplayer"]["factory"]["checks"], "Missing restart tests")
    light = data["multiplayer"]["lighting"]["light"]
    require(light["gold_ticks"] == {"server-initial": 41, "server-custom": 23, "server-restored": 41},
            "Server hints")
    windows = data["windows"]
    files = windows["runtime_files_sha256"]
    require(windows["checked_sdk_signature"] is True and windows["mod_files"] == 585
            and windows["sdk"] == PIN and windows["package_sha256"] == PACKAGE
            and sha256(json.dumps(files, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
            == RUNTIME_INDEX, "Windows server")
    migration = data["migration"]
    new = migration["new"]
    require(migration["status"] == "passed" and migration["offline_loopback"] is True
            and migration["old"]["package_sha256"] == PREVIOUS and new["package_sha256"] == PACKAGE
            and new["recorded_mod_source_sha256"] == source and new["sdk"] == PIN
            and new["native_export_manifest_sha256"] == windows["manifest_sha256"]
            and new["engine_sha256"] == files["horizon-engine.exe"]
            and migration["old_save_unchanged"] is True and migration["candidate_restarts"] == 4
            and len(migration["migrated_tiers"]) == 13 and migration["verified_silver_generation"] == 137,
            "Migration evidence")
    integrated = data["integrated"]
    require(set(integrated) == {"reopen", "paid", "recipe_award", "foundry", "stock"}
            and all(row["status"] == "passed" for row in integrated.values()), "Integrated tests")
    inv = integrated["foundry"]["detail"]["extractions"]
    require(inv == integrated["stock"]["detail"]["extractions"] and
            [i["authoritative"] for i in inv] == [8, 8, 1], "Inventory mismatch")
    require(integrated["recipe_award"]["detail"]["duplicate_xp"] == 0
            and integrated["paid"]["detail"]["outputs"] == 1, "Recipe or energy test")
    visual = data["visual"]
    require(visual["package_sha256"] == PACKAGE and visual["upstream_art_compared"] is True,
            "Different wall package")
    images = {}
    for mode in ("smelting", "smoking", "blasting"):
        case = data["walls"][mode]["wall_" + mode]
        detail = case["detail"]
        require(case["status"] == "passed" and detail["recipe"] == mode
                and detail["outputs_at_180"] == detail["outputs_at_500"] == 39
                and detail["hot_light"] == [14] * 39, "Wall simulation")
        for heat in ("hot", "cold"):
            filename = f"wall-{heat}.png"
            name = mode + "/" + filename
            frame = visual["frames"][name]
            require(frame["sha256"] == detail["screenshots"][filename]
                    and len(frame["faces"]) == 39
                    and all(f["correlation"] > f["closest_other"] for f in frame["faces"]),
                    "Wall comparison")
            images[name] = frame["sha256"]
    for group, folder in ((light, "lighting"), (integrated["reopen"]["detail"], "menus"),
                          (integrated["paid"]["detail"], "menus")):
        for title, checksum in group["frames"].items():
            images[f"{folder}/{title}.png"] = checksum
    with ZipFile(screens) as z:
        require(len(images) == len(z.namelist()) == 22 and set(images) == set(z.namelist()),
                "Screenshot inventory")
        for name, checksum in images.items():
            require(sha256(z.read(name)).hexdigest() == checksum, "Changed capture " + name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="Folder with dev.16 results, package and screens ZIP")
    root = parser.parse_args().directory
    verify_results(json.loads((root / "Foundry-dev16-results.json").read_bytes()),
                   root / f"ironfurnaces_foundry-{VERSION}.hmod", root / "Foundry-dev16-screens.zip")
    print("Verified dev.16 results, package identity and 22 game captures.")
