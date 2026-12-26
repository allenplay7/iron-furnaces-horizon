"""Offline checks for the handoff between migration and refusal tests."""
import gzip
from pathlib import Path
import tempfile
import unittest
import zipfile

from stage_legacy_rehearsal import TEST
from test_foundry_save_migration import (
    BASELINES, REHEARSAL_PACKAGE, TARGETS, backup_and_restore, digest,
    restore_fixture, snapshot_digest, world_snapshot,
)
from test_legacy_refusal import (
    LIST, NAMESPACE, check_fixture, check_saved_record, current_record,
)


class LegacyReceiptTest(unittest.TestCase):
    def setUp(self):
        project, pin, package = BASELINES["0.3.2"]
        self.snapshot = {"level.dat": "level", "region/file": "region"}
        self.receipt = dict(
            status="passed", exact_old_release=True, bridge_starts=1,
            old_save_unchanged=True, original_snapshot_sha256=snapshot_digest(self.snapshot),
            old=dict(project=project, version="0.3.2", sdk=pin, package_sha256=package),
        )

    def test_exact_stopped_fixture(self):
        check_fixture(self.receipt, dict(reversed(list(self.snapshot.items()))))

    def test_rehearsal_must_match_both_pins(self):
        self.receipt["exact_old_release"] = False
        with self.assertRaisesRegex(AssertionError, "archive or SDK"):
            check_fixture(self.receipt, self.snapshot)
        self.receipt["old"].update(sdk=TEST)
        with self.assertRaisesRegex(AssertionError, "archive or SDK"):
            check_fixture(self.receipt, self.snapshot)
        self.receipt["old"].update(package_sha256=REHEARSAL_PACKAGE)
        check_fixture(self.receipt, self.snapshot)
        self.receipt["exact_old_release"] = True
        with self.assertRaisesRegex(AssertionError, "archive or SDK"):
            check_fixture(self.receipt, self.snapshot)

    def test_changed_region(self):
        self.snapshot["region/file"] = "changed"
        with self.assertRaisesRegex(AssertionError, "Fixture changed"):
            check_fixture(self.receipt, self.snapshot)

    def test_incomplete_run(self):
        for key, value in (("status", "failed"), ("bridge_starts", 0),
                           ("old_save_unchanged", False), ("exact_old_release", None)):
            with self.subTest(key=key), self.assertRaisesRegex(AssertionError, "completed"):
                check_fixture({**self.receipt, key: value}, self.snapshot)


class BackupTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        root = Path(folder.name)
        self.source = root / "source"
        self.destination = root / "copy"
        self.zip = root / "backup.zip"
        (self.source / "region").mkdir(parents=True)
        (self.source / "region/r.mca").write_bytes(b"chunk")
        (self.source / "level.dat").write_bytes(b"world")
        self.files = world_snapshot(self.source)

    def test_backup_is_reusable_and_independent(self):
        sha = backup_and_restore(self.source, self.files, self.zip, self.destination)
        (self.destination / "region/r.mca").write_bytes(b"new")
        restored = self.destination.parent / "rollback"
        restore_fixture(self.zip, self.files, restored)
        self.assertEqual(world_snapshot(restored), self.files)
        self.assertEqual(world_snapshot(self.source), self.files)
        self.assertEqual(digest(self.zip), sha)

    def test_existing_backup_and_destination_are_protected(self):
        backup_and_restore(self.source, self.files, self.zip, self.destination)
        with self.assertRaises(FileExistsError):
            backup_and_restore(self.source, self.files, self.zip, self.destination)
        with self.assertRaises(FileExistsError):
            restore_fixture(self.zip, self.files, self.destination)

    def test_reject_unexpected_member_before_copy(self):
        with zipfile.ZipFile(self.zip, "x") as z:
            for name in self.files:
                z.write(self.source / name, name)
            z.writestr("../outside", b"bad")
        with self.assertRaisesRegex(AssertionError, "inventory"):
            restore_fixture(self.zip, self.files, self.destination)
        self.assertFalse(self.destination.exists())
        self.assertFalse((self.source.parent / "outside").exists())

    def test_reject_changed_region_with_valid_crc(self):
        with zipfile.ZipFile(self.zip, "x") as z:
            z.writestr("level.dat", b"world")
            z.writestr("region/r.mca", b"changed")
        with self.assertRaisesRegex(AssertionError, "restored world differs"):
            restore_fixture(self.zip, self.files, self.destination)

    def test_saved_id_version_and_namespace(self):
        level = self.source.parent / "level.dat"
        for version, package in TARGETS.items():
            expected = current_record(dict(version=version, package_sha256=package))
            raw = LIST + b"\x01" + expected + NAMESPACE
            level.write_bytes(gzip.compress(raw))
            check_saved_record(level, expected)
            for wrong in (raw.replace(version.encode(), b"0.3.5-dev.99"),
                          raw.replace(b"ironfurnaces_foundry", b"otherproject_foundry"),
                          raw.replace(NAMESPACE, b"")):
                level.write_bytes(gzip.compress(wrong))
                with self.assertRaises(AssertionError):
                    check_saved_record(level, expected)

    def test_target_digest_must_match_version(self):
        for version in ("0.3.5-dev.99", "0.3.5-dev.11"):
            with self.assertRaisesRegex(AssertionError, "target package"):
                current_record(dict(version=version, package_sha256=TARGETS["0.3.5-dev.14"]))


if __name__ == "__main__":
    unittest.main()
