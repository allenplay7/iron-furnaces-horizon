"""Smoke test a pinned native client through the signed-in local launcher."""
import argparse
import getpass
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import time
from types import SimpleNamespace
import uuid

from smoke import Session, WORLD, require

BASE = "nightly-2026-11-22-f1bb66f"
PIN = "f1bb66f353cf67f2aa4665293fc75c8d91186fc7"


def execute(launcher, *args, timeout=120):
    out = subprocess.run([str(launcher), *args], capture_output=True, text=True,
                         encoding="utf-8", errors="replace", timeout=timeout)
    if out.returncode:
        detail = (out.stdout + out.stderr).lower()
        reasons = {
            "sign in": "Horizon sign-in required on the runner account",
            "not installed": "Pinned Nightly not installed on the runner account",
            "not prepared": "Pinned Nightly needs local Minecraft 26.3 preparation",
            "trust-native-code": "Native mods have not been enabled in the local launcher",
        }
        msg = next((v for k, v in reasons.items() if k in detail),
                   f"Local launcher command {args[0]} exited {out.returncode}")
        raise RuntimeError(msg)
    return out.stdout


class Flowberry(Session):
    def __init__(self, options, instance, build, ctl):
        super().__init__(SimpleNamespace(run_dir=options.run_dir, ctl=ctl))
        self.launcher = options.launcher
        self.instance = instance
        self.build = build
        self.endpoint = self.run / "control.json"

    def start(self):
        env = os.environ.copy()
        env.update(HORIZON_NO_AUDIO="1", HORIZON_NO_DISCORD="1")
        cmd = [str(self.launcher), "play", "--instance", self.instance, "--version", self.build,
               "--world", WORLD, "--creative", "--arg=--headless", "--arg=--no-pause",
               "--arg=--render-distance", "--arg=2",
               "--arg=--control-socket", f"--arg={self.endpoint}"]
        with (self.run / "client.log").open("w", encoding="utf-8") as log:
            self.process = subprocess.Popen(cmd, stdout=log, stderr=subprocess.STDOUT,
                                            env=env, cwd=self.run)
        deadline = time.monotonic() + 120
        while not self.endpoint.is_file():
            if self.process.poll() is not None:
                detail = (self.run / "client.log").read_text(errors="replace").lower()
                if "sign in" in detail or "signed in" in detail:
                    raise RuntimeError("Horizon sign-in required on the Windows runner account")
                if "prepare" in detail:
                    raise RuntimeError("The pinned Nightly must be prepared under the Windows runner account")
                raise RuntimeError(f"Horizon Play exited before control became ready ({self.process.returncode})")
            if time.monotonic() >= deadline:
                raise TimeoutError("Horizon did not open the private control endpoint")
            time.sleep(.2)
        self.call("wait-ready", 60, timeout=65)
        require(self.call("state").get("world") == WORLD, "Unexpected game world")
        self.command("tick freeze")
        self.call("tp", .5, 200, .5)
        self.call("wait-ready", 60, timeout=65)
        self.call("fill", -2, 199, -2, 6, 199, 4, "minecraft:bedrock")


def find_launcher():
    account = getpass.getuser().lower()
    service = account in {"system", "localsystem", "local service", "network service"}
    for value in (os.environ.get("FLOWBERRY_HORIZON_LAUNCHER"),
                  os.environ.get("HORIZON_LAUNCHER_EXE"), shutil.which("horizon-launcher.exe")):
        if value and Path(value).is_file():
            return Path(value).resolve()
    if os.name == "nt":
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Horizon\Launcher") as key:
                installed = Path(winreg.QueryValueEx(key, "InstallDir")[0]) / "horizon-launcher.exe"
                if installed.is_file():
                    return installed.resolve()
        except OSError:
            pass
    for root in (os.environ.get("LOCALAPPDATA"), os.environ.get("APPDATA")):
        if not root:
            continue
        for subdir in ("Programs/Horizon", "Programs/Horizon Launcher",
                       "Horizon Launcher", "horizon-launcher"):
            program = Path(root) / subdir / "horizon-launcher.exe"
            if program.is_file():
                return program.resolve()
    if service:
        raise RuntimeError("Local launcher not found. The runner is using a Windows service account; use an account with its own Horizon installation and sign-in.")
    raise RuntimeError("Local launcher not found. Set the FLOWBERRY_HORIZON_LAUNCHER repository variable to its full .exe path.")


def run(options, evidence):
    options.launcher = options.launcher or find_launcher()
    home = Path(os.environ.get("HORIZON_LAUNCHER_HOME") or
                (Path(os.environ["APPDATA"]) / "horizon-launcher"))
    base = home / "versions" / BASE
    ctl = base / "horizon-ctl.exe"
    if not ctl.is_file():
        raise RuntimeError(f"Pinned Nightly {BASE} is not visible to the runner account")
    evidence["stage"] = "native build"
    instance = "IronFurnacesCI-" + uuid.uuid4().hex[:10]
    execute(options.launcher, "instance", "create", instance)
    session = None
    try:
        stdout = execute(options.launcher, "native-build", str(options.content),
                         "--instance", instance, "--version", BASE, timeout=1000)
        match = re.search(r"\bnative-f1bb66f-[0-9a-f]+\b", stdout)
        require(match, "Native build did not report a pinned version")
        build = match.group()
        manifest = json.loads((home / "versions" / build / "native-mods.json").read_text())
        require(manifest.get("horizon") == PIN and manifest.get("target") == "client",
                "Wrong native client provenance")
        evidence.update(stage="launcher play", native_build=build)
        session = Flowberry(options, instance, build, ctl)
        session.start()
        pos = (4, 200, 2)
        session.seed(pos, "iron", 1)
        session.sprint(159)
        session.expect_slot(pos, 2, "minecraft:iron_ingot", 0)
        session.sprint(1)
        session.expect_slot(pos, 0, "minecraft:raw_iron", 0)
        session.expect_slot(pos, 2, "minecraft:iron_ingot", 1)
        evidence.update(stage="done", classification="real Windows client, integrated server",
                        cook_ticks=160, result="1 minecraft:iron_ingot")
    finally:
        try:
            if session:
                session.stop()
        finally:
            execute(options.launcher, "instance", "delete", instance)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--launcher", type=lambda p: Path(p).resolve())
    for field in ("content", "run-dir", "evidence"):
        parser.add_argument("--" + field, type=lambda p: Path(p).resolve(), required=True)
    opts = parser.parse_args()
    data = {"sdk": PIN, "stage": "preflight", "status": "failed"}
    try:
        run(opts, data)
        data["status"] = "passed"
    except Exception as exc:
        # Launcher output, control traffic, world and account data stay on the PC.
        if isinstance(exc, (RuntimeError, TimeoutError)) and str(exc).startswith((
                "Pinned ", "Horizon ", "Local launcher ", "The pinned ", "Native mods ")):
            data["error"] = str(exc)
        else:
            data["error"] = f"{type(exc).__name__} during {data['stage']}"
    finally:
        opts.evidence.write_text(json.dumps(data, indent=2) + "\n")
        print(json.dumps(data, indent=2))
    raise SystemExit(0 if data["status"] == "passed" else 1)
