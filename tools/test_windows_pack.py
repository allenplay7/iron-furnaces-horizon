"""Negative checks for the installed native content audit and the optional multiplayer setup."""
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from check_windows_pack import compare_tree
from hosted_depths import install, verify_offline
from package_depths_pack import PROVIDER


class InstalledContent(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.expected = {"a.txt": b"first", "assets/b.txt": b"second"}
        (self.root / "assets").mkdir()
        for name, data in self.expected.items():
            (self.root / name).write_bytes(data)

    def test_exact(self):
        self.assertEqual(compare_tree(self.root, self.expected), 2)

    def test_changed(self):
        (self.root / "assets/b.txt").write_bytes(b"change")
        with self.assertRaisesRegex(AssertionError, "Changed installed"):
            compare_tree(self.root, self.expected)

    def test_missing(self):
        (self.root / "a.txt").unlink()
        with self.assertRaisesRegex(AssertionError, "Missing installed"):
            compare_tree(self.root, self.expected)

    def test_extra(self):
        (self.root / "extra").touch()
        with self.assertRaisesRegex(AssertionError, "Extra installed"):
            compare_tree(self.root, self.expected)

    def test_require_loopback_and_exact_players(self):
        import json
        props = self.root / "server.properties"
        entries = self.root / "whitelist.json"
        expected = [{"name": "first"}, {"name": "second"}]
        entries.write_text(json.dumps(expected))
        config = ("online-mode=false\nserver-ip=127.0.0.1\nwhite-list=true\n"
                  "enable-rcon=false\nenable-query=false\n")
        props.write_text(config)
        self.assertTrue(verify_offline(self.root, expected)["loopback"])
        props.write_text(config.replace("127.0.0.1", "0.0.0.0"))
        with self.assertRaisesRegex(AssertionError, "Unexpected server"):
            verify_offline(self.root, expected)
        props.write_text(config)
        entries.write_text(json.dumps(expected + [{"name": "other"}]))
        with self.assertRaisesRegex(AssertionError, "Unexpected test players"):
            verify_offline(self.root, expected)

    def test_wrong_optional_provider(self):
        (self.root / PROVIDER).write_bytes(b"wrong")
        with self.assertRaisesRegex(AssertionError, "Unexpected content package"):
            install(self.root, self.root)
        self.assertFalse((self.root / "horizon-mods.txt").exists())

    def test_server_requires_full_pack(self):
        cmd = [sys.executable, str(Path(__file__).with_name("test_hosted_player_menu.py")),
               "--launcher", "unused", "--client", "unused", "--ctl", "unused", "--resources", "unused",
               "--run-dir", "unused", "--depths", "unused"]
        proc = subprocess.run(cmd, capture_output=True, text=True, cwd=self.root)
        self.assertEqual(proc.returncode, 2)
        self.assertIn("--depths requires --stack-partners", proc.stderr)

    def test_upgrade_requires_target(self):
        cmd = [sys.executable, str(Path(__file__).with_name("test_stock_upgrade.py")),
               "--old-client", "unused", "--new-client", "unused", "--foundry", "unused", "--ctl", "unused",
               "--resources", "unused", "--partner", "unused", "--run-dir", "unused", "--from-pages"]
        proc = subprocess.run(cmd, capture_output=True, text=True, cwd=self.root)
        self.assertEqual(proc.returncode, 2)
        self.assertIn("--from-pages requires --reopen", proc.stderr)


if __name__ == "__main__":
    unittest.main()
