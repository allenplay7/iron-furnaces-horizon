"""Offline tests for the Windows seven-mod dedicated export."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from zipfile import ZIP_STORED, ZipFile

from package_windows_server15 import package
import windows_depths15 as tool


class DepthsExport(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.pack = self.root / tool.NAME
        self.pack.write_bytes(b"wrong")
        self.dest = self.root / "export"
        self.mods = {name: b"content" for name in tool.PARTNERS}

    def test_refuse_existing_root(self):
        with self.assertRaisesRegex(AssertionError, "new destination"):
            tool.build(self.root, self.pack, self.root / "missing")

    def test_wrong_pack_before_launch(self):
        with self.assertRaisesRegex(AssertionError, "exact seven"):
            tool.build(self.dest, self.pack, self.root / "missing")
        self.assertFalse(self.dest.exists())

    def test_launcher_hash(self):
        with patch.object(tool, "contents", return_value=({}, self.mods)):
            with self.assertRaisesRegex(AssertionError, "launcher"):
                tool.build(self.dest, self.pack, self.pack)
        self.assertFalse(self.dest.exists())

    def test_build_requires_opt_in(self):
        with patch.object(sys, "argv", ["tool", "--build", str(self.dest), "--launcher", str(self.pack)]):
            with patch.object(sys, "stderr"), self.assertRaises(SystemExit) as fail:
                tool.main()
            self.assertEqual(fail.exception.code, 2)
            self.assertFalse(self.dest.exists())

    def test_partner_checks(self):
        instance = self.root / "instance"
        tool.prepare_instance(instance, self.mods)
        with patch.object(tool, "contents", return_value=({}, self.mods)), \
                patch.object(tool, "verify_engine", return_value={}):
            self.assertEqual(set(tool.verify(self.root, self.pack)["partners"]), set(tool.PARTNERS))
            settings = instance / "horizon-mods.txt"
            settings.write_bytes(tool.configuration().replace(b"true", b"false", 1))
            with self.assertRaisesRegex(AssertionError, "settings"):
                tool.verify(self.root, self.pack)
            settings.write_bytes(tool.configuration())
            mods = instance / "horizon-mods"
            extra = mods / "extra.hmod"
            extra.write_bytes(b"unexpected")
            with self.assertRaisesRegex(AssertionError, "Unexpected"):
                tool.verify(self.root, self.pack)
            extra.unlink()
            jade = mods / "jade_horizon.hmod"
            jade.write_bytes(b"changed")
            with self.assertRaisesRegex(AssertionError, "Changed"):
                tool.verify(self.root, self.pack)
            jade.unlink()
            with self.assertRaisesRegex(AssertionError, "Unexpected"):
                tool.verify(self.root, self.pack)

    def test_client_omissions_and_traversal(self):
        manifest = dict(horizon=tool.PIN, base=tool.TAG, target="server",
                        rust_target="x86_64-pc-windows-gnu", profile="optimized", route="prebuilt",
                        rust="1.99.1", horizon_mixins="4b21053b491513f3991272cca1898e39889de06c",
                        left_out=[], mods=[dict(id=k, version=v, sha256=h) for k, (v, h) in tool.GUIDE_TRIO.items()])
        libs = [dict(mod=name, file=path) for name, path in tool.LIBRARIES.items()]
        libs[-1]["file"] = "../horizon_patch.dll"
        for change, error in ((dict(target="client"), "build"), (dict(left_out=["jei_hzn"]), "mods"),
                              (dict(mods=manifest["mods"][:2]), "mods"), (dict(libraries=libs), "libraries")):
            with self.subTest(error=error):
                (self.root / "native-mods.json").write_bytes(json.dumps({**manifest, **change}).encode())
                with self.assertRaisesRegex(AssertionError, error):
                    tool.verify_native(self.root, {})

    def test_portable_utility(self):
        a, b = self.root / "a.pyz", self.root / "b.pyz"
        for name in a, b:
            package(name, depths=True)
        self.assertEqual(a.read_bytes(), b.read_bytes())
        with ZipFile(a) as archive:
            self.assertTrue(all(i.compress_type == ZIP_STORED for i in archive.infolist()))
            self.assertIn("trio15_pins.py", archive.namelist())
            self.assertIn("windows_depths15.py", archive.namelist())
        help_text = subprocess.check_output([sys.executable, "-B", a, "--help"], cwd=self.root)
        self.assertIn(b"--pack", help_text)


if __name__ == "__main__":
    unittest.main()
