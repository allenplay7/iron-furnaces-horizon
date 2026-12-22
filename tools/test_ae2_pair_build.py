"""Offline controls for the optional AE2 native pair. No Horizon install needed."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from check_native_build import digest, package_source_digest
import package_ae2_timing as pair


class TimingPair(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.archive = self.root / "sample.hmod"
        with ZipFile(self.archive, "w") as archive:
            archive.writestr("horizon-mod.toml", 'id="ae2_horizon"\n')
            archive.writestr("src/lib.rs", "// paired test")
        self.source = package_source_digest(self.archive)[1]
        self.archive_hash = digest(self.archive)
        self.mods = [
            dict(id="ae2_horizon", version=pair.VERSION, sha256=self.source),
            dict(id="ironfurnaces_foundry", version=pair.FOUNDRY, sha256=pair.FOUNDRY_SOURCE)]
        self.libraries = []
        for kind, name in [("mod", m["id"]) for m in self.mods] + [("patch", "horizon_patch")]:
            path = self.root / (name + ".so")
            path.write_bytes(name.encode())
            self.libraries.append(dict(kind=kind, mod=name, file=path.name, sha256=digest(path)))

    def check(self):
        record = dict(mods=self.mods, left_out=[], libraries=self.libraries)
        (self.root / "native-mods.json").write_text(json.dumps(record), encoding="utf8")
        with patch.multiple(pair, ARCHIVE_SHA=self.archive_hash, SOURCE_SHA=self.source):
            pair.verify_pair(self.archive, self.root / "horizon-engine")

    def test_both_libraries_and_patch(self):
        self.check()

    def test_altered_archive(self):
        with ZipFile(self.archive, "a") as archive:
            archive.writestr("extra", "wrong")
        with self.assertRaisesRegex(ValueError, "archive"):
            self.check()

    def test_mismatched_foundry(self):
        self.mods[1]["version"] = "0.3.5-dev.9"
        with self.assertRaisesRegex(ValueError, "pinned mods"):
            self.check()

    def test_replaced_companion(self):
        self.mods[0]["sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "pinned mods"):
            self.check()

    def test_duplicate_library(self):
        self.libraries[1]["file"] = self.libraries[0]["file"]
        with self.assertRaisesRegex(ValueError, "libraries"):
            self.check()

    def test_missing_patch(self):
        self.libraries.pop()
        with self.assertRaisesRegex(ValueError, "libraries"):
            self.check()

    def test_changed_dll(self):
        (self.root / self.libraries[0]["file"]).write_bytes(b"wrong")
        with self.assertRaisesRegex(ValueError, "library"):
            self.check()


if __name__ == "__main__":
    unittest.main()
