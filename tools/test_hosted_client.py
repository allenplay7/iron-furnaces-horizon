"""Join a disposable modded server with the actual Horizon client."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import time
import uuid

from test_dedicated import Dedicated, PIN, POS
from smoke import require

PLAYER = "FurnaceCI"


def sha256(path):
    with path.open("rb") as data:
        return hashlib.file_digest(data, "sha256").hexdigest()


def provenance(binary, target):
    info = json.loads(binary.with_name("native-mods.json").read_text())
    require(info.get("horizon") == PIN and info.get("target") == target,
            f"Expected a pinned native {target} build")


def run(args):
    provenance(args.engine, "server")
    provenance(args.client, "client")
    require(not args.run_dir.exists(), "Expected a fresh run directory")
    require(not args.run_dir.is_relative_to(args.resources),
            "Keep the run separate from prepared resources")
    fixture = Dedicated(args, fixture_client=True)
    # Give only this offline test identity access to the new loopback world.
    # Match Java's UUID.nameUUIDFromBytes("OfflinePlayer:" + name).
    offline_id = uuid.UUID(bytes=hashlib.md5(
        f"OfflinePlayer:{PLAYER}".encode("utf-8"), usedforsecurity=False
    ).digest(), version=3)
    with (fixture.world / "whitelist.json").open("x", encoding="utf-8") as allowlist:
        json.dump([{"uuid": str(offline_id), "name": PLAYER}], allowlist)
    client_dir = args.run_dir / "client"
    client_dir.mkdir()
    sock = client_dir / "ctl.sock"
    address = f"127.0.0.1:{fixture.port}"
    result = {"sdk": PIN, "server_sha256": sha256(args.engine),
              "client_sha256": sha256(args.client), "classification": "real Horizon client, offline loopback"}
    client = None

    def ctl(*words):
        proc = subprocess.run([str(args.ctl), "--socket", str(sock), "--timeout", "8", *words],
                              timeout=12, text=True, capture_output=True)
        require(proc.returncode == 0, (words, proc.stdout, proc.stderr))
        answer = json.loads(proc.stdout)
        require(not answer.get("error"), answer)
        return answer

    def until(snapshot):
        end = time.monotonic() + 120
        last = None
        while time.monotonic() < end:
            require(client.poll() is None, f"Client exited ({client.returncode}); see client.log")
            try:
                current = ctl("status")
            except (ValueError, AssertionError, subprocess.TimeoutExpired) as error:
                last = str(error)
            else:
                last = current
                if snapshot(current):
                    return current
            time.sleep(0.25)
        raise TimeoutError(("Client predicate not reached", last))

    try:
        fixture.start()
        fixture.command("tick unfreeze")
        env = {k: v for k, v in fixture.env.items() if not k.startswith("HORIZON_SESSION")}
        env["HORIZON_HOME"] = str(client_dir / "home")
        env["HORIZON_CONTROL"] = str(sock)
        with (args.run_dir / "client.log").open("w") as log:
            client = subprocess.Popen(
                [str(args.client), "--headless", "--resources", str(args.resources),
                 "--game-dir", str(client_dir), "--server", address, "--name", PLAYER,
                 "--control", "--control-socket", str(sock), "--render-distance", "3"],
                cwd=client_dir, env=env, stdin=subprocess.DEVNULL, stdout=log,
                stderr=subprocess.STDOUT,
            )
        until(lambda state: bool(state.get("server") and state.get("player")))
        fixture.condition(f"if entity @a[name={PLAYER}]")
        result["joined"] = True

        fixture.command("tick freeze")
        fixture.seed("iron", count=1)
        fixture.sprint(160)
        fixture.slot(2, "iron_ingot", 1)
        fixture.command(f"item replace entity {PLAYER} hotbar.0 from block {POS} container.2")
        fixture.condition(f"if items entity {PLAYER} hotbar.0 minecraft:iron_ingot")
        fixture.command("tick unfreeze")
        state = until(lambda state: (state.get("held") or {}).get("item") in
                      ("minecraft:iron_ingot", "iron_ingot"))
        require(state["held"]["count"] == 1, state["held"])
        result.update(status="passed", synchronized_hotbar=state["held"])
    except Exception as error:
        result.update(status="failed", error=str(error))
        raise
    finally:
        try:
            if client and client.poll() is None:
                try:
                    ctl("quit")
                    client.wait(timeout=10)
                except Exception:
                    client.kill()
                    client.wait(timeout=10)
        finally:
            try:
                fixture.stop()
            finally:
                (args.run_dir / "results.json").write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    for key in ("engine", "client", "ctl", "resources", "run-dir"):
        ap.add_argument("--" + key, type=lambda path: Path(path).resolve(), required=True)
    ap.add_argument("--accept-eula", action="store_true")
    options = ap.parse_args()
    if not options.accept_eula:
        ap.error("The disposable server requires explicit acceptance of the Minecraft EULA.")
    run(options)
