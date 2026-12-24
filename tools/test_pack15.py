"""Offline checks for exact pack 15 inputs and the published ZIP layout."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

from build_trio15 import verify_archives, build
from package_pack15 import inputs, check
from test_jei_handbook import paired_sources, PIN as OLD, REOPEN
from trio15_pins import PIN, SOURCES, GUIDE_TRIO, GUIDE_PACK
from package_guide15 import (corrected, viewer_only, corrected_inputs, OLD as OLD_JEI, NEW,
                             build as fix_guide, NAME)


def manifest(sources=SOURCES, pin=PIN):
    return dict(target="client", left_out=[], horizon=pin, mods=[
        dict(id=k, version=v, sha256=h) for k, (v, h) in sources.items()])


class PackTests(unittest.TestCase):
    def setUp(self):
        scratch = TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name)

    def test_all_power_cases_in_windows_groups(self):
        from check_survival15_results import MACHINES, POWER
        self.assertCountEqual([case for group in MACHINES.values() for case in group.split()], POWER)

    def test_trailing_empty_slots_after_frozen_reload(self):
        from test_skin_fuel import inventory
        from unittest.mock import Mock
        session = Mock()
        session.slots.return_value = [{"item": "minecraft:raw_iron", "count": 2}]
        slots = inventory(session, (0, 200, 0))
        self.assertEqual(slots, session.slots.return_value + [None] * 18)
        session.slots.return_value = [None] * 20
        with self.assertRaises(AssertionError):
            inventory(session, (0, 200, 0))

    def test_pins_and_versions(self):
        for pair, pin in ((SOURCES, PIN), (GUIDE_TRIO, PIN), (REOPEN, OLD)):
            self.assertEqual(paired_sources(manifest(pair, pin), allow_timing=True), pair)
            for other in (PIN, OLD):
                if other != pin:
                    with self.assertRaises(AssertionError):
                        paired_sources(manifest(pair, other), allow_timing=True)

    def test_guide_correction(self):
        self.assertEqual(inputs(7).items() - corrected_inputs().items(), {(OLD_JEI, inputs(7)[OLD_JEI])})
        self.assertEqual(set(corrected_inputs()) - set(inputs(7)), {NEW})
        self.assertEqual(len(corrected_inputs()), 7)
        self.assertEqual(set(GUIDE_TRIO.items()) - set(SOURCES.items()), {("jei_hzn", GUIDE_TRIO["jei_hzn"])})
        self.assertEqual(len(GUIDE_PACK), 64)

    def test_viewer_requires_verified_trio(self):
        output = self.root / "guide"
        with self.assertRaisesRegex(AssertionError, "archive set"):
            viewer_only(self.root, output)
        self.assertFalse(output.exists())

    def test_viewer_rejects_repacked_input(self):
        with self.assertRaisesRegex(AssertionError, "base viewer"):
            corrected(b"unverified")

    def test_guide_requires_exact_source(self):
        mixed = dict(SOURCES, jei_hzn=(GUIDE_TRIO["jei_hzn"][0], SOURCES["jei_hzn"][1]))
        with self.assertRaises(AssertionError):
            paired_sources(manifest(mixed), allow_timing=True)

    def test_guide_rejects_changed_base(self):
        from package_pack15 import PACKS
        with ZipFile(self.root / PACKS[7], "w") as z:
            z.writestr(OLD_JEI, b"changed")
        with self.assertRaises((AssertionError, KeyError)):
            fix_guide(self.root, self.root)
        self.assertFalse((self.root / NAME).exists())

    def test_wrong_or_extra_mod(self):
        for case in ("duplicate", "replaced", "omitted", "server"):
            record = manifest()
            if case == "duplicate":
                record["mods"].append(record["mods"][0])
            if case == "replaced":
                record["mods"][0]["sha256"] = "0" * 64
            if case == "omitted":
                record["left_out"].append("jei_hzn")
            if case == "server":
                record["target"] = "server"
            with self.assertRaises(AssertionError, msg=case):
                paired_sources(record, allow_timing=True)

    def test_preview_is_opt_in(self):
        with self.assertRaises(AssertionError):
            paired_sources(manifest())

    def test_content_is_additive(self):
        self.assertLess(inputs(3).items(), inputs(5).items())
        self.assertLess(inputs(5).items(), inputs(7).items())
        self.assertEqual(len(inputs(7)), 7)
        with self.assertRaises(AssertionError):
            inputs(6)

    def test_incomplete_and_extra_archives(self):
        names = list(inputs(3))
        for name in names[:2]:
            (self.root / Path(name).name).touch()
        with self.assertRaisesRegex(AssertionError, "set"):
            verify_archives(self.root)
        (self.root / Path(names[-1]).name).touch()
        with self.assertRaisesRegex(AssertionError, "package"):
            verify_archives(self.root)
        (self.root / "spare.hmod").touch()
        with self.assertRaisesRegex(AssertionError, "set"):
            verify_archives(self.root)

    def test_reject_replaced_package_even_with_local_sums(self):
        invalid = self.root / "test.zip"
        with ZipFile(invalid, "w") as archive:
            for name in inputs(3):
                archive.writestr(name, b"")
            archive.writestr("SHA256SUMS.txt", b"")
        with self.assertRaisesRegex(AssertionError, "Unexpected bytes"):
            check(invalid, 3)

    def test_wrong_furnace_cannot_start(self):
        fake = self.root / "wrong.hmod"
        fake.touch()
        with self.assertRaisesRegex(AssertionError, "dev.15"):
            build(self.root, fake, self.root / "new")
        self.assertFalse((self.root / "new").exists())


if __name__ == "__main__":
    unittest.main()
