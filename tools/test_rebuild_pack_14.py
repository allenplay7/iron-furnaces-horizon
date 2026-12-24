"""Offline failure checks for rebuilding the exact pack 14 preview."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import rebuild_pack_14 as builder
from check_native_build import digest


class RebuildTests(unittest.TestCase):
    def setUp(self):
        scratch = TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name)
        self.out = self.root / "result"
        self.inputs = self.root / "inputs"
        self.inputs.mkdir()

    def build(self, *, native=False):
        builder.rebuild(self.out, self.root / "ae2", self.root / "jei",
                        None if native else self.inputs)

    def test_existing_output_is_never_replaced(self):
        self.out.mkdir()
        marker = self.out / "SHA256SUMS.txt"
        marker.write_bytes(b"keep")
        with self.assertRaisesRegex(FileExistsError, "new output directory"):
            self.build(native=True)
        self.assertEqual(marker.read_bytes(), b"keep")

    def test_missing_partner_does_not_start_build(self):
        with self.assertRaisesRegex(ValueError, "jade_horizon.hmod"):
            self.build()
        self.assertFalse(self.out.exists())

    def test_wrong_partner_does_not_start_build(self):
        bad = self.inputs / "jade_horizon.hmod"
        bad.write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError, "jade_horizon.hmod"):
            self.build()
        self.assertEqual(bad.read_bytes(), b"changed")
        self.assertFalse(self.out.exists())

    def test_wrong_foundry_is_rejected_before_partner_builds(self):
        archive = self.root / "unexpected.hmod"
        archive.write_bytes(b"unexpected")
        with patch.object(builder.package_v3, "package", return_value=archive):
            with self.assertRaisesRegex(ValueError, "unchanged Foundry"):
                self.build(native=True)
        self.assertFalse(self.out.exists())

    def test_drift_in_outer_zip_is_rejected_before_delivery(self):
        def altered(archives, partners_dir, output, *, reopen):
            self.assertTrue(reopen)
            output.write_bytes(b"unexpected")

        with patch.object(builder, "check_inputs"), patch.object(builder, "build_native"), \
                patch.object(builder.pack, "build", side_effect=altered):
            with self.assertRaisesRegex(ValueError, "differs from the tested"):
                self.build()
        self.assertFalse(self.out.exists())

    def test_existing_workspace_is_rejected(self):
        sentinel = self.root / "unchanged"
        sentinel.write_bytes(b"keep")
        with self.assertRaisesRegex(FileExistsError, "empty workspace"):
            builder.package_v3.package(workspace=self.root)
        self.assertEqual(sentinel.read_bytes(), b"keep")

    def test_furnace_stage_is_isolated(self):
        package = builder.package_v3.package(workspace=self.inputs)
        self.assertEqual(package.parent, self.inputs / "dist")
        from build_launcher_client import PACKAGE
        self.assertEqual(digest(package), PACKAGE)
        self.assertNotEqual(PACKAGE, builder.EXPECTED["ironfurnaces_foundry"])
        with self.assertRaisesRegex(ValueError, "unchanged Foundry"):
            self.build(native=True)
        self.assertTrue((self.inputs / ".build/migration-v3/mod/Cargo.toml").is_file())


if __name__ == "__main__":
    unittest.main()
