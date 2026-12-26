"""Offline regression tests for source CI. No signed binaries or Minecraft needed."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

import package_v3
from stage_verified_candidate import PIN, compare_sources, direct_result, stage

LOG = f"""SDK {PIN[:7]} (build {PIN}) in ./.horizon/sdk
Built ./target/horizon-mod/ironfurnaces_foundry.hmod
Nightly compatibility: exact-build-only ([[native.mixin]]). Pinned to Nightly build {PIN}. Rebuild for each Nightly.
error: ironfurnaces_foundry: uses game-modifying native features ([[native.mixin]]) which are not yet supported by direct `cargo horizon-mod build`
"""


class SourceGate(unittest.TestCase):
    def test_status(self):
        self.assertEqual(direct_result(0, "Built native library example.so"), "passed")
        self.assertEqual(direct_result(1, LOG), "unsupported")

    def test_unexpected_failure(self):
        for code, message in [(0, LOG), (0, ""), (2, LOG), (1, "error: failed"),
                              (1, LOG + "panicked"), (1, "error[E123]: failed\n" + LOG),
                              (1, LOG.replace(PIN, "other")), (1, LOG.replace("mixin", "patch"))]:
            with self.subTest(code=code, message=message), self.assertRaises(AssertionError):
                direct_result(code, message)


class ArchiveGate(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.root = Path(tmp.name)
        package_v3.package(workspace=cls.root)
        cls.package, = (cls.root / "dist").glob("*.hmod")
        cls.diagnostic = cls.root / "sdk.hmod"

    def modify(self, file, replacement):
        with ZipFile(self.package) as source, ZipFile(self.diagnostic, "w") as output:
            for name in source.namelist():
                if name != file:
                    output.writestr(name, source.read(name))
                elif replacement is not None:
                    output.writestr(name, replacement)

    def test_matching_files(self):
        self.assertEqual(compare_sources(self.package, self.package)["matching_non_lock_files"], 584)

    def test_changed_source(self):
        self.modify("Cargo.toml", b"changed")
        with self.assertRaisesRegex(AssertionError, "source differs"):
            compare_sources(self.package, self.diagnostic)

    def test_missing_file(self):
        self.modify("LICENSE", None)
        with self.assertRaisesRegex(AssertionError, "file list"):
            compare_sources(self.package, self.diagnostic)

    def test_changed_lock(self):
        self.modify("Cargo.lock", b"package = []")
        with self.assertRaisesRegex(AssertionError, "locked dependency"):
            compare_sources(self.package, self.diagnostic)

    def test_changed_download(self):
        self.modify("NOTICE", b"changed")
        with self.assertRaisesRegex(AssertionError, "deterministic archive"):
            compare_sources(self.diagnostic, self.package)

    def test_no_launcher_no_candidate(self):
        log = self.root / "log"
        out = self.root / "out"
        log.write_text(LOG)
        with self.assertRaises(ValueError):
            stage(self.package, self.package, self.root, out, 1, log)
        self.assertFalse(out.exists())


if __name__ == "__main__":
    unittest.main()
