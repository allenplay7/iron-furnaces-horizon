"""Offline checks for the local installed-server fixture and parser."""
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest

from test_hosted_player_menu import InstalledFixture


class InstalledMode(unittest.TestCase):
    def test_dedicated_command_is_local_only(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            args = SimpleNamespace(run_dir=root / "test", resources=root / "prepared",
                                   client=root / "native/horizon-client", wsl_distro=None)
            server = InstalledFixture(args, fixture_client=True)
            self.assertEqual(server.server_command(), [
                str(args.client), "--resources", str(args.resources), "--dedicated", "--nogui"])
            props = dict(line.split("=", 1) for line in
                         (server.world / "server.properties").read_text().splitlines())
            self.assertEqual(props["server-ip"], "127.0.0.1")
            self.assertEqual(props["online-mode"], "false")
            self.assertEqual(int(props["server-port"]), server.port)

    def reject(self, error, *args):
        script = Path(__file__).with_name("test_hosted_player_menu.py")
        proc = subprocess.run([
            sys.executable, script, "--installed-server", "--client", "unused", "--ctl", "unused",
            "--resources", "unused", "--run-dir", "unused", "--jei", "--jei-world-fuels", *args,
        ], capture_output=True, text=True)
        self.assertEqual(proc.returncode, 2, proc.stderr)
        self.assertIn(error, proc.stderr)

    def test_installed_and_export_are_exclusive(self):
        self.reject("not allowed with argument", "--engine", "unused")

    def test_full_partner_validation_required(self):
        self.reject("--installed-server requires --stack-partners")

    def test_no_wsl_switch_with_installed_mode(self):
        self.reject("--wsl-distro requires", "--stack-partners", "unused", "--wsl-distro", "unused")

    def test_distinct_server_and_client_scratch(self):
        self.reject("separate directories", "--stack-partners", "unused",
                    "--client-games", "scratch", "--server-tables", "scratch/server")

    def test_positive_timeout(self):
        self.reject("--server-start-timeout must be positive", "--server-start-timeout", "0")


if __name__ == "__main__":
    unittest.main()
