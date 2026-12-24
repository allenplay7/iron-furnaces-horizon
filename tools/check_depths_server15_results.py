"""Compare dedicated Windows pack 15.1 sessions with the offline launcher tests."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from zipfile import ZipFile

from check_dedicated15_results import ARCHIVES, CLIENT_INDEX, LOCAL, SUMS
from windows_depths15 import GUIDE_PACK, GUIDE_TRIO, LAUNCHER, LIBRARIES, PIN, contents, digest, require, verify_runtime

BASELINES = {"Windows15.1": "13b54793c841f84035c1509ff54be665e65302668a7cfb542d67977e4763eafe",
             "Survival15": "0a927e1aae7fcd14dd944e64b5b48ccbefdeb50bf146b8176d1e1658cb094ac5"}


def validate_build(build, probe, pack):
    native, partners = contents(pack)
    client, server = build["client"], build["server"]
    require(build["launcher"] == LAUNCHER and server["target"] == "server" and not server["left_out"]
            and server["horizon"] == PIN and client["pack_sha256"] == GUIDE_PACK, "Wrong export")
    require({m["id"]: (m["version"], m["sha256"]) for m in server["mods"]} == GUIDE_TRIO
            and len(server["mods"]) == 3 and {k: tuple(v) for k, v in client["native_sources"].items()} == GUIDE_TRIO,
            "Native source mismatch")
    require(set(build["runtime"]) == set(ARCHIVES), "Missing runtime")
    for target, item in build["runtime"].items():
        require(item["release_signature_verified"] is True and item["sdk_tag"] == "sdk-" + PIN
                and item["signed_sums_sha256"] == SUMS and item["runtime_archive_sha256"] == ARCHIVES[target],
                "Wrong runtime")
    files = build["runtime"]["client"]["runtime_files_sha256"]
    require(sha256(json.dumps(files, sort_keys=True, separators=(",", ":")).encode()).hexdigest() == CLIENT_INDEX
            and files["horizon-client.exe"] == client["exe_sha256"], "Client runtime")
    runtime = build["runtime"]["server"]["runtime_files_sha256"]
    verify_runtime(runtime)
    restored = probe["restored"]
    require(probe["verified_signature"] is True and probe["rejected"] == [
                "existing_destination", "engine/horizon-engine.exe", "engine/horizon_jei.dll",
                "engine/ae2_horizon_drive.dll", "engine/horizon-native-mods/jei_hzn/horizon-mod.toml",
                "instance/horizon-mods/foundry_depths-0.1.0.hmod", "instance/horizon-mods.txt"]
            and restored["target"] == "server" and restored["sdk"] == PIN and restored["pack_sha256"] == GUIDE_PACK
            and restored["runtime_files_sha256"] == runtime, "Rebuilt server")
    require(sha256(json.dumps(server, separators=(",", ":")).encode()).hexdigest() ==
            build["manifest_sha256"] == restored["manifest_sha256"], "Server manifest")
    require(restored["verified_files"] == client["verified_files"] == {k: len(v) for k, v in native.items()}
            and restored["partners"] == {k: sha256(v).hexdigest() for k, v in partners.items()}, "Installed files")
    libs = server["libraries"]
    require(len(libs) == 4 and {v["mod"]: v["file"] for v in libs} == LIBRARIES
            and {v["file"]: v["sha256"] for v in libs} == restored["libraries"], "Exported libraries")


def compare_runs(runs, previous, build):
    require(set(runs) == {"duo", "owners", "spectator"}, "Expected three sessions")
    for key, run in runs.items():
        require(run["status"] == "passed" and run["sdk"] == PIN and run["simultaneous_clients"] == 2
                and run["local_server"] == LOCAL and not run.get("gui_atlas_diagnostics"), key)
        require(run["server_sha256"] == build["runtime"]["server"]["runtime_files_sha256"]["horizon-engine.exe"]
                and run["client_sha256"] == build["client"]["exe_sha256"]
                and run["native_sources"] == build["client"]["native_sources"], key)
        for field in ("checks", "partners", "extra_packages"):
            require(run[field] == previous[key][field], (key, field))
    require(runs["owners"]["rainbow"] == previous["owners"]["rainbow"], "Rainbow ownership")
    require(runs["spectator"]["spectator"] == previous["spectator"]["spectator"], "Spectator")
    duo, old = runs["duo"], previous["duo"]
    for field, key in (("depths", "checks"), ("depths", "idle_ticks"), ("shared_page", "pages"),
                       ("world_fuels", "budgets"), ("world_fuels", "base_fe")):
        require(duo[field][key] == old[field][key], (field, key))
    silver = duo["silver"]
    require([x["counts"] for x in silver["single_withdrawals"]] == [[1, 0], [0, 1]], "Single withdrawals")
    require(len(silver["attempts"]) == 5 and silver["counts"] == silver["single_withdrawals"][-1]["counts"],
            "Ownership after both individual withdrawals and the 320-tick retry")
    for x in silver["single_withdrawals"] + silver["attempts"]:
        require(x["server_counts"] == x["counts"] and sorted(x["counts"]) == [0, 1]
                and x["initial_client_counts"] in ([0, 0], x["counts"]), "Duplicate silver")


def verify(folder, report, screens, pack):
    previous = {}
    for name, checksum in BASELINES.items():
        path = folder / f"Foundry-{name}-results.json"
        require(digest(path) == checksum, name)
        previous.update(json.loads(path.read_bytes())["runs"])
    validate_build(report["build"], report["probe"], pack)
    runs = report["runs"]
    compare_runs(runs, previous, report["build"])
    duo = runs["duo"]
    frames = dict(duo["named_frames"])
    for field in ("silver", "world_fuels", "shared_page", "depths"):
        frames.update(duo[field]["frames"])
    require(len(frames) == 25 and len(set(frames.values())) == 25, "Incomplete visual record")
    with ZipFile(screens) as z:
        require(len(z.namelist()) == len(frames) and {key + ".png" for key in frames} == set(z.namelist()),
                "Screenshot names")
        for name, checksum in frames.items():
            data = z.read(name + ".png")
            require(data.startswith(b"\x89PNG\r\n\x1a\n") and sha256(data).hexdigest() == checksum, name)


if __name__ == "__main__":
    from windows_depths15 import NAME
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    root = parser.parse_args().folder
    verify(root, json.loads((root / "Foundry-DepthsServer15.1-results.json").read_bytes()),
           root / "Foundry-DepthsServer15.1-screens.zip", root / NAME)
    print("The dedicated export, partner files, three two-player runs and captures passed.")
