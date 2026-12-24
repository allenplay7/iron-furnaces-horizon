"""Offline checks for exact pack 15 inputs and the published ZIP layout."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

from build_trio15 import verify_archives, build
from package_pack15 import inputs, check
from test_jei_handbook import paired_sources, PIN as OLD, REOPEN
from trio15_pins import PIN, SOURCES


def manifest(sources=SOURCES, pin=PIN):
    return dict(target="client", left_out=[], horizon=pin, mods=[
        dict(id=k, version=v, sha256=h) for k, (v, h) in sources.items()])


class PackTests(unittest.TestCase):
    def setUp(self):
        scratch = TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name)

    def test_pins_and_versions(self):
        for pair, pin in ((SOURCES, PIN), (REOPEN, OLD)):
            self.assertEqual(paired_sources(manifest(pair, pin), allow_timing=True), pair)
            for other in (PIN, OLD):
                if other != pin:
                    with self.assertRaises(AssertionError):
                        paired_sources(manifest(pair, other), allow_timing=True)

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
