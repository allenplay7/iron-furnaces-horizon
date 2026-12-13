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


class LoopbackClient:
    """One real client with its own control socket, game directory and homes."""

    def __init__(self, args, fixture, name, suffix, *, rendered=False):
        self.args = args
        self.fixture = fixture
        self.name = name
        self.rendered = rendered
        self.directory = args.run_dir / ("client" + suffix)
        self.directory.mkdir()
        self.sock = self.directory / "ctl.sock"
        self.log = args.run_dir / ("client" + suffix + ".log")
        self.process = None

    def start(self):
        env = {k: v for k, v in self.fixture.env.items()
               if not k.startswith("HORIZON_SESSION")}
        for key in ("HORIZON_HOME", "HORIZON_LAUNCHER_HOME", "XDG_DATA_HOME",
                    "XDG_CONFIG_HOME", "XDG_CACHE_HOME", "XDG_RUNTIME_DIR"):
            folder = self.directory / key.lower()
            folder.mkdir(mode=0o700)
            env[key] = str(folder)
        env["HORIZON_CONTROL"] = str(self.sock)
        address = f"127.0.0.1:{self.fixture.port}"
        with self.log.open("w") as log:
            self.process = subprocess.Popen(
                [str(self.args.client), *([] if self.rendered else ["--headless"]),
                 "--resources", str(self.args.resources),
                 "--game-dir", str(self.directory), "--server", address, "--name", self.name,
                 "--control", "--control-socket", str(self.sock), "--render-distance", "3"],
                cwd=self.directory, env=env, stdin=subprocess.DEVNULL, stdout=log,
                stderr=subprocess.STDOUT,
            )

    def ctl(self, *words):
        proc = subprocess.run(
            [str(self.args.ctl), "--socket", str(self.sock), "--timeout", "8", *words],
            timeout=12, text=True, capture_output=True)
        require(proc.returncode == 0, (self.name, words, proc.stdout, proc.stderr))
        answer = json.loads(proc.stdout)
        require(not answer.get("error"), answer)
        return answer

    def until(self, predicate):
        end = time.monotonic() + 120
        last = None
        while time.monotonic() < end:
            require(self.process.poll() is None,
                    f"{self.name} exited ({self.process.returncode}); see {self.log.name}")
            try:
                current = self.ctl("status")
            except (ValueError, AssertionError, subprocess.TimeoutExpired) as error:
                last = str(error)
            else:
                last = current
                if predicate(current):
                    return current
            time.sleep(0.25)
        raise TimeoutError(("Client predicate not reached", self.name, last))

    def held(self, item):
        state = self.until(lambda state: (state.get("held") or {}).get("item")
                           in (f"minecraft:{item}", item))
        require(state["held"]["count"] == 1, (self.name, state["held"]))
        return state["held"]

    def stop(self):
        if self.process and self.process.poll() is None:
            try:
                self.ctl("quit")
                self.process.wait(timeout=10)
            except Exception:
                self.process.kill()
                self.process.wait(timeout=10)


def run(args):
    provenance(args.engine, "server")
    provenance(args.client, "client")
    require(not args.run_dir.exists(), "Expected a fresh run directory")
    require(not args.run_dir.is_relative_to(args.resources),
            "Keep the run separate from prepared resources")
    fixture = Dedicated(args, fixture_client=True)
    names = (PLAYER, "FurnacePeer")
    # Only the two disposable offline identities are allowlisted.
    allowlist = []
    for name in names:
        offline_id = uuid.UUID(bytes=hashlib.md5(
            f"OfflinePlayer:{name}".encode("utf-8"), usedforsecurity=False
        ).digest(), version=3)
        allowlist.append({"uuid": str(offline_id), "name": name})
    with (fixture.world / "whitelist.json").open("x", encoding="utf-8") as out:
        json.dump(allowlist, out)
    clients = [LoopbackClient(args, fixture, names[0], ""),
               LoopbackClient(args, fixture, names[1], "-peer")]
    result = {"sdk": PIN, "server_sha256": sha256(args.engine),
              "client_sha256": sha256(args.client),
              "classification": "two real Horizon clients, offline loopback; command transfer, not GUI",
              "joined": [], "outputs": {}}

    def verify_players():
        for client in clients:
            fixture.condition(f"if entity @a[name={client.name}]")
            client.until(lambda state: bool(state.get("server") and state.get("player")))

    try:
        fixture.start()
        fixture.command("tick unfreeze")
        for client in clients:
            client.start()
            client.until(lambda state: bool(state.get("server") and state.get("player")))
            result["joined"].append(client.name)
        verify_players()

        # Both clients remain connected to the same dedicated server. Produce
        # two distinct recipes and transfer one result to each via the server
        # console. The item command copies; clear the source immediately and
        # assert that it is empty. This is not a player slot-click test.
        fixture.command("tick freeze")
        for client, raw, ingot in zip(clients, ("raw_iron", "raw_gold"),
                                     ("iron_ingot", "gold_ingot")):
            fixture.seed("iron", count=1)
            if raw != "raw_iron":
                fixture.command(f"item replace block {POS} container.0 with minecraft:{raw} 1")
                fixture.slot(0, raw, 1)
            fixture.sprint(160)
            fixture.slot(0, raw, 0)
            fixture.slot(2, ingot, 1)
            fixture.condition(f"unless items entity {client.name} hotbar.0 *")
            fixture.command(f"item replace entity {client.name} hotbar.0 from block {POS} container.2")
            fixture.condition(f"if items entity {client.name} hotbar.0 minecraft:{ingot}")
            fixture.command(f"item replace block {POS} container.2 with minecraft:air")
            fixture.slot(2, ingot, 0)
            fixture.sprint(320)
            fixture.slot(2, ingot, 0)
            result["outputs"][client.name] = {"recipe": raw, "result": ingot,
                                              "count": 1, "no_more_output_ticks": 320}

        fixture.command("tick unfreeze")
        verify_players()
        result["synchronized_hotbars"] = {
            clients[0].name: clients[0].held("iron_ingot"),
            clients[1].name: clients[1].held("gold_ingot"),
        }
        # Recheck each connection and both distinct stacks after the other
        # client's result has arrived; no shared inventory or ghost output.
        verify_players()
        clients[0].held("iron_ingot")
        clients[1].held("gold_ingot")
        fixture.condition(f"unless items entity {names[0]} hotbar.0 minecraft:gold_ingot")
        fixture.condition(f"unless items entity {names[1]} hotbar.0 minecraft:iron_ingot")
        result.update(status="passed", simultaneous_clients=2)
    except Exception as error:
        result.update(status="failed", error=str(error))
        raise
    finally:
        try:
            for client in reversed(clients):
                client.stop()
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
