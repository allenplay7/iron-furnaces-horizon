"""Run AE2 dispatch, component and contention scenarios on a pack 11.1, 11.2, 12, 13 or 14 server."""
import argparse
import json
from pathlib import Path
from types import SimpleNamespace

from check_native_build import digest
from hosted_silver import install
from package_ae2_timing import verify_libraries
from smoke import require
from test_ae2_contention import factory_contention
from test_ae2_dispatch import compare_machines
from test_ae2_lots import lots
from test_ae2_processing_return import check_wasm_log
from test_combined_partners import NOTICE_PAIR, PAGES, PIN, SWAPS, NAMES, REOPEN
from test_dedicated import Dedicated


def server_build(engine):
    record = json.loads(engine.with_name("native-mods.json").read_bytes())
    mods = record["mods"]
    sources = {m["id"]: (m["version"], m["sha256"]) for m in mods}
    require(record["target"] == "server" and record["horizon"] == PIN and not record["left_out"]
            and len(mods) == len(sources)
            and sources in (NOTICE_PAIR, PAGES, SWAPS, NAMES, REOPEN),
            "Expected a complete pack 11.1, 11.2, 12, 13 or 14 dedicated export")
    verify_libraries(record, engine, sources)
    return record, sources


def run(args):
    record, sources = server_build(args.engine)
    root = args.run_dir
    require(not any(root.is_relative_to(path) for path in (
        args.resources, args.engine.parent, args.partner)), "Use separate scratch space")
    root.mkdir(parents=True, exist_ok=False)
    result = dict(status="incomplete", sdk=PIN, server_sha256=digest(args.engine),
                  mods=record["mods"], offline_loopback=True, scenarios={})
    try:
        for label, scenario in (("contention", factory_contention), ("lots", lots),
                                ("dispatch", lambda s, mark: compare_machines(s, mark, True))):
            print("Starting", label, flush=True)
            config = SimpleNamespace(engine=args.engine, resources=args.resources, run_dir=root / label)
            server = Dedicated(config, fixture_client=True)
            result["partners"] = install(args.partner, sources, server, ())
            row = result["scenarios"][label] = dict(checks=[])
            try:
                server.start()
                row["measurements"] = scenario(server, row["checks"].append)
            finally:
                server.stop()
            logs = []
            for i in range(1, server.generation + 1):
                logfile = server.root / f"server-{i}.log"
                lines = logfile.read_text(encoding="utf8").splitlines()
                check_wasm_log(lines)
                require(any("RUNNING IN OFFLINE" in line for line in lines), "Expected offline mode")
                logs.append(digest(logfile))
            row.update(server_log_sha256=logs, restarts=len(logs) - 1)
            require(row["checks"] and (label == "dispatch" or row["measurements"]["restarts"] == row["restarts"]),
                    ("Incomplete run", label))
            print("Passed", label, len(row["checks"]), "checks", flush=True)
        result["status"] = "passed"
    finally:
        (root / "results.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("engine", "resources", "partner", "run-dir"):
        parser.add_argument("--" + key, type=lambda p: Path(p).resolve(), required=True)
    parser.add_argument("--accept-eula", action="store_true", required=True)
    run(parser.parse_args())
