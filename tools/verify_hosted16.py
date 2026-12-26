"""Run dev.16 on a private offline dedicated server and record verified results."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys

from build_launcher_server import PIN, SDK, TAG, client_input, server_info
from check_dedicated15_results import LINUX_CASES, normalize
from check_native_build import digest
from smoke import require


def verify_gameplay(row, server, settings, starts):
    require(row["offline"] is True and row["status"] == "passed"
            and row["expected_sdk"] == row["recorded_sdk"] == PIN
            and row["recorded_target"] == "server"
            and row["engine_sha256"] == server["signed_runtime"]["runtime_files_sha256"]["horizon-engine"]
            and row["native_export_manifest_sha256"] == server["manifest_sha256"],
            "Dedicated results do not match the verified offline server")
    require(settings.get("server-ip") == "127.0.0.1" and settings.get("online-mode") == "false",
            "Expected a loopback-only offline world")
    require(set(starts) == {f"server-{i}.log" for i in range(1, 31)}
            and len(set(starts.values())) == 30, "Expected 30 independent server logs")
    require(len(row["cases"]) == 60 and normalize(row["cases"]) == LINUX_CASES,
            "Gameplay differed from the reviewed 60-case baseline")


def run(package, client_root, server_root, run_dir, report):
    require(not report.exists(), "Choose a fresh output file")
    client = client_input(client_root, package)
    folder = server_root / "server"
    sdk = server_root / "mirror" / SDK
    server = server_info(folder, package, sdk, client)
    require(server == json.loads((server_root / "verified-server.json").read_bytes()),
            "Server changed since compilation")
    resources = client_root / "launcher-home/versions" / TAG / ".local/horizon-client/26.4.1"
    require(json.loads((resources / "horizon-resources.json").read_bytes())["minecraft"] == "26.4.1",
            "Wrong game resources")
    test = Path(__file__).with_name("test_dedicated.py")
    subprocess.run([sys.executable, test, "--engine", folder / "horizon-engine", "--offline",
                    "--run-dir", run_dir, "--resources", resources, "--accept-eula"],
                   env=dict(os.environ, HORIZON_PIN=PIN), check=True)
    row = json.loads((run_dir / "results.json").read_bytes())
    properties = (run_dir / "server/server.properties").read_text()
    settings = dict(line.split("=", 1) for line in properties.splitlines()
                    if line.partition("=")[0] in ("server-ip", "online-mode"))
    starts = {p.name: digest(p) for p in run_dir.glob("server-*.log") if p.stat().st_size}
    verify_gameplay(row, server, settings, starts)
    require(server_info(folder, package, sdk, client) == server, "Server changed during tests")
    with report.open("x", encoding="utf-8") as out:
        json.dump(dict(client=client, server=server, dedicated=row, starts=starts,
                       settings=settings, normalized_cases_sha256=LINUX_CASES), out, indent=2)
        out.write("\n")
    print("Verified 60 offline dedicated cases across 30 server starts.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("package", "client_root", "server_root", "run_dir", "report"):
        parser.add_argument(key, type=Path)
    parser.add_argument("--accept-eula", action="store_true", required=True,
                        help="Only pass if you have accepted the Minecraft EULA")
    args = parser.parse_args()
    run(args.package.resolve(strict=True), args.client_root.resolve(strict=True),
        args.server_root.resolve(strict=True), args.run_dir.resolve(), args.report.resolve())
