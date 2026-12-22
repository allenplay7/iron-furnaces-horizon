"""Offline checks for the handoff between migration and refusal tests."""
import unittest

from stage_legacy_rehearsal import TEST
from test_foundry_save_migration import BASELINES, REHEARSAL_PACKAGE, snapshot_digest
from test_legacy_refusal import check_fixture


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


if __name__ == "__main__":
    unittest.main()
