"""Fast tests of Windows export checks and the portable tool. No launcher or game."""
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from package_windows_server15 import package
from windows_server15 import FURNACE, build, check_content, digest, verify_runtime


class WindowsServerTool(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.mod = self.root / "input.hmod"
        self.mod.write_bytes(b"wrong")

    def test_build_refuses_existing_directory(self):
        with self.assertRaisesRegex(AssertionError, "new export"):
            build(self.mod, self.root, self.root / "absent")

    def test_refuses_wrong_archive_before_launcher(self):
        with self.assertRaisesRegex(AssertionError, "exact dev.15"):
            build(self.mod, self.root / "new", self.root / "absent")

    def test_refuses_changed_launcher(self):
        with patch("windows_server15.PACKAGE", digest(self.mod)):
            with self.assertRaisesRegex(AssertionError, "launcher"):
                build(self.mod, self.root / "new", self.mod)

    def test_wrong_runtime(self):
        with self.assertRaisesRegex(AssertionError, "Runtime files"):
            verify_runtime({"horizon-engine.exe": "modified"})

    def test_mod_files_are_compared(self):
        base = self.root / "horizon-native-mods" / FURNACE
        base.mkdir(parents=True)
        with ZipFile(self.mod, "w") as z:
            for i in range(585):
                z.writestr(str(i), b"ingredient")
                (base / str(i)).write_bytes(b"ingredient")
        with patch("windows_server15.PACKAGE", digest(self.mod)):
            self.assertEqual(check_content(self.root, self.mod), 585)
            (base / "0").write_bytes(b"changed")
            with self.assertRaisesRegex(AssertionError, "Changed mod file"):
                check_content(self.root, self.mod)
            (base / "extra").touch()
            with self.assertRaisesRegex(AssertionError, "Unexpected exported"):
                check_content(self.root, self.mod)

    def test_tool_reproducible(self):
        first, second = self.root / "one.pyz", self.root / "two.pyz"
        package(first)
        package(second)
        self.assertEqual(digest(first), digest(second))
        with self.assertRaises(FileExistsError):
            package(first)
        with ZipFile(first) as z:
            self.assertTrue(all(k.endswith(".py") or k in {"LICENSE", "NOTICE", "MODIFICATIONS.md"}
                                for k in z.namelist()))
        subprocess.run([sys.executable, "-I", first, "--help"], stdout=subprocess.PIPE, check=True)

    def test_explicit_native_consent(self):
        tool = self.root / "tool.pyz"
        package(tool)
        for args in (["--build", self.root / "out", "--launcher", self.mod],
                     ["--verify", self.root, "--trust-native-code"]):
            proc = subprocess.run([sys.executable, "-I", tool, "--package", self.mod, *args],
                                  capture_output=True)
            self.assertEqual(proc.returncode, 2)
        self.assertFalse((self.root / "out").exists())


if __name__ == "__main__":
    unittest.main()
