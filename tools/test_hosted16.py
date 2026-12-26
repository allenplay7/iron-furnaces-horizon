"""Regression checks for signed downloads and the offline dedicated gate."""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from build_launcher_client import ORIGIN, TAG, release
from verify_hosted16 import PIN, verify_gameplay


class Releases(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.calls = []
        self.assets = {"sdk.json": sha256(b"verified").hexdigest()}

    def fetch(self, args, check):
        self.assertTrue(check)
        self.calls.append(args[-3])
        Path(args[-1]).write_bytes(b"verified")

    def test_moved_channel(self):
        def signed(stage, tag, signature):
            self.assertEqual(tag, TAG)
            self.assertEqual(signature, "SHA256SUMS.v2.sig")
            if len(self.calls) == 2:
                (stage / "untrusted").touch()
                raise ValueError("different signed release")
            return "sum", self.assets
        with patch("build_launcher_client.subprocess.run", self.fetch), \
                patch("build_launcher_client.release_sums", signed):
            dest = release(self.root, None, TAG, self.assets, nightly=True)
        self.assertEqual(self.calls[0], ORIGIN + "nightly/SHA256SUMS")
        self.assertEqual(self.calls[-1], ORIGIN + TAG.rsplit("-", 1)[0] + "/sdk.json")
        self.assertFalse((dest / "untrusted").exists())
        self.assertEqual((dest / "sdk.json").read_bytes(), b"verified")

    def test_wrong_archive(self):
        with patch("build_launcher_client.subprocess.run", self.fetch), \
                patch("build_launcher_client.release_sums", side_effect=ValueError("signature")):
            with self.assertRaises(ValueError):
                release(self.root, None, TAG, self.assets, nightly=True)
        self.assertEqual(len(self.calls), 4)
        self.assertEqual(list(self.root.iterdir()), [])

    def test_modified_payload(self):
        with patch("build_launcher_client.subprocess.run", self.fetch), \
                patch("build_launcher_client.release_sums", return_value=("sum", {"sdk.json": "0"*64})):
            with self.assertRaisesRegex(AssertionError, "Corrupt"):
                release(self.root, None, TAG, {"sdk.json": None}, nightly=True)
        self.assertEqual(list(self.root.iterdir()), [])

    def test_incomplete_cache_stays_offline(self):
        with patch("build_launcher_client.subprocess.run") as fetch:
            with self.assertRaises(FileNotFoundError):
                release(self.root, self.root / "cache", TAG, self.assets, nightly=True)
            fetch.assert_not_called()
        self.assertEqual(list(self.root.iterdir()), [])


class WindowsProfile(unittest.TestCase):
    def test_windows_profile_and_isolation(self):
        import subprocess
        import sys
        from zipfile import ZipFile
        import build_launcher_client as client
        import windows_server17_pins as target
        from package_windows_server15 import package
        for name in ("PIN", "PACKAGE", "VERSION", "TAG"):
            self.assertEqual(getattr(target, name), getattr(client, name))
        with TemporaryDirectory() as tmp:
            first, second = Path(tmp) / "a.pyz", Path(tmp) / "b.pyz"
            with self.assertRaises(ValueError):
                package(first, dev17=True, depths=True)
            for path in (first, second):
                package(path, dev17=True)
            self.assertEqual(first.read_bytes(), second.read_bytes())
            with ZipFile(first) as z:
                self.assertNotIn("trio15_pins.py", z.namelist())
                self.assertIn(target.PACKAGE.encode(), z.read("windows_server_pins.py"))
            help_text = subprocess.check_output([sys.executable, "-I", first, "--help"], text=True)
            self.assertIn(target.VERSION, help_text)
            self.assertIn(target.TAG, help_text)
            wrong = Path(tmp) / "wrong.hmod"
            wrong.write_bytes(b"untrusted")
            proc = subprocess.run([sys.executable, "-I", first, "--verify", tmp, "--package", wrong],
                                  capture_output=True, text=True)
            self.assertNotEqual(proc.returncode, 0)
            self.assertIn("exact dev.17", proc.stderr)


class Gameplay(unittest.TestCase):
    def setUp(self):
        self.server = dict(manifest_sha256="manifest", signed_runtime={
            "runtime_files_sha256": {"horizon-engine": "engine"}})
        self.row = dict(status="passed", offline=True, expected_sdk=PIN, recorded_sdk=PIN,
                        recorded_target="server", engine_sha256="engine",
                        native_export_manifest_sha256="manifest", cases={str(i): i for i in range(60)})
        self.settings = {"server-ip": "127.0.0.1", "online-mode": "false"}
        self.logs = {f"server-{i}.log": str(i) for i in range(1, 31)}

    def verify(self):
        verify_gameplay(self.row, self.server, self.settings, self.logs)

    def test_reject_unverified_execution(self):
        for key in self.row:
            with self.subTest(field=key), patch.dict(self.row, {key: {}}), self.assertRaises(AssertionError):
                self.verify()
        for mapping, key, value in ((self.settings, "server-ip", "0.0.0.0"),
                                    (self.settings, "online-mode", "true"),
                                    (self.logs, "server-2.log", "1")):
            with patch.dict(mapping, {key: value}), self.assertRaises(AssertionError):
                self.verify()

    def test_all_cases_must_match(self):
        with patch("verify_hosted16.normalize", return_value="changed"), self.assertRaises(AssertionError):
            self.verify()
        with patch("verify_hosted16.normalize", return_value="baseline"), \
                patch("verify_hosted16.LINUX_CASES", "baseline"):
            self.verify()


if __name__ == "__main__":
    unittest.main()
