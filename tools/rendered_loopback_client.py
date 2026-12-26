"""Isolated real loopback clients for the rendered menu fixture (from draft #8)."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import time

from smoke import require


class LoopbackClient:
    """One real client with its own control socket, game directory and homes."""

    def __init__(self, args, fixture, name, suffix, *, rendered=False):
        self.args = args
        self.fixture = fixture
        self.name = name
        self.rendered = rendered
        games = getattr(args, "client_games", None)
        self.directory = (games or args.run_dir) / ("client" + suffix)
        self.directory.mkdir()
        # Keep the control endpoint beside the logs when only client files
        # are placed on a separate volume. The server owns the world lock.
        self.sock = (args.run_dir / ("client" + suffix + "-ctl.sock")
                     if games else self.directory / "ctl.sock")
        self._socket_dir = None
        self.log = args.run_dir / ("client" + suffix + ".log")
        self.process = None

    def start(self):
        if os.name == "posix":
            # Horizon binds inside .horizon-control-<pid>-<counter>/s
            # beside the endpoint first. Even when ctl.sock fits, the
            # staged name can exceed sockaddr_un on an Actions runner.
            self._socket_dir = tempfile.TemporaryDirectory(prefix="if-ctl-", dir="/tmp")
            self.sock = Path(self._socket_dir.name) / "ctl.sock"
        env = {k: v for k, v in self.fixture.env.items()
               if not k.startswith("HORIZON_SESSION")}
        for key in ("HORIZON_HOME", "HORIZON_LAUNCHER_HOME", "XDG_DATA_HOME",
                    "XDG_CONFIG_HOME", "XDG_CACHE_HOME", "XDG_RUNTIME_DIR"):
            folder = self.directory / key.lower()
            folder.mkdir(mode=0o700)
            env[key] = str(folder)
        env["HORIZON_CONTROL"] = str(self.sock)
        address = f"127.0.0.1:{self.fixture.port}"
        display = [] if self.rendered else ["--headless"]
        if self.rendered and (self.args.wsl_distro or getattr(self.args, "offscreen", False)
                              or getattr(self.args, "rainbow_owners", False)
                              or getattr(self.args, "spectator_menu", False)):
            display = ["--offscreen"]
        with self.log.open("w") as log:
            self.process = subprocess.Popen(
                [str(self.args.client), *display,
                 "--resources", str(self.args.resources),
                 "--game-dir", str(self.directory), "--server", address, "--name", self.name,
                 "--control", "--control-socket", str(self.sock), "--render-distance", "3"],
                cwd=self.directory, env=env, stdin=subprocess.DEVNULL, stdout=log,
                stderr=subprocess.STDOUT,
            )

    def ctl(self, *words, timeout=8):
        proc = subprocess.run(
            [str(self.args.ctl), "--socket", str(self.sock), "--timeout", str(timeout), *words],
            timeout=timeout + 4, text=True, capture_output=True)
        require(proc.returncode == 0, (self.name, words, proc.stdout, proc.stderr))
        answer = json.loads(proc.stdout)
        require(not answer.get("error"), answer)
        return answer

    def until(self, predicate, *, timeout=None):
        end = time.monotonic() + (timeout if timeout is not None else (360 if self.args.wsl_distro else 120))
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
        if self._socket_dir is not None:
            self._socket_dir.cleanup()
            self._socket_dir = None

