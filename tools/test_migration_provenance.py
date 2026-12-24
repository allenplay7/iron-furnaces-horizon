"""Synthetic migration preflight tests; no Horizon engine or game is executed."""
import hashlib
import json
import shutil
from pathlib import Path
import tempfile
import unittest
import zipfile

from test_foundry_save_migration import (
    BASELINES, NEW_PIN, RESOURCES, digest, provenance, world_snapshot,
)
from check_native_build import package_source_digest

OLD_PIN = BASELINES["0.3.4"][1]


class MigrationProvenanceTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        self.engine = root / "horizon-engine"
        self.engine.write_bytes(b"synthetic engine")
        self.record = root / "native-mods.json"
        self.package = root / "candidate.hmod"
        self.resources = root / "resources"
        self.resources.mkdir()
        for name in RESOURCES:
            (self.resources / name).write_bytes(b"synthetic resource")
        (self.resources / "horizon-resources.json").write_text('{"minecraft":"26.3"}')
        manifest = (
            'id = "ironfurnaces_foundry"\nversion = "0.3.5-dev.14"\n[native]\n'
            'game = "26.3"\nhorizon = "' + NEW_PIN + '"\n'
        ).encode()
        # Deliberately write entries out of order. Compute expected framing
        # directly, with a fixed two-byte source and explicit LE size.
        with zipfile.ZipFile(self.package, "w") as archive:
            archive.writestr("uses.json", b"excluded")
            archive.writestr("src/lib.rs", b"ok")
            archive.writestr("horizon-mod.toml", manifest)
        framed = (b"horizon-mod.toml" + len(manifest).to_bytes(8, "little")
                  + manifest + b"src/lib.rs" + b"\x02\x00\x00\x00\x00\x00\x00\x00" + b"ok")
        self.expected_source = hashlib.sha256(framed).hexdigest()
        self.expected_archive = digest(self.package)
        self.data = {"horizon": NEW_PIN, "target": "server", "base": "test",
                     "route": "prebuilt", "horizon_mixins": "test", "libraries": [], "mods": [
            {"id": "ironfurnaces_foundry", "version": "0.3.5-dev.14", "sha256": self.expected_source}
        ]}
        for kind, file in (("mod", "mod.so"), ("patch", "patch.so")):
            library = root / file
            library.write_bytes(kind.encode())
            self.data["libraries"].append(dict(kind=kind, file=file, mod="ironfurnaces_foundry",
                                               sha256=digest(library)))

    def test_replaced_library(self):
        (self.engine.parent / "mod.so").write_bytes(b"changed")
        with self.assertRaisesRegex(AssertionError, "library mismatch"):
            self.verify()

    def test_no_patch(self):
        self.data["libraries"].pop()
        with self.assertRaisesRegex(AssertionError, "Missing patch"):
            self.verify()

    def verify(self, version="0.3.5-dev.14"):
        self.record.write_text(json.dumps(self.data))
        return provenance(self.engine, self.resources, self.package,
                          NEW_PIN, self.expected_archive, version)

    def test_exact_package_and_record(self):
        self.assertEqual(package_source_digest(self.package)[1], self.expected_source)
        result = self.verify()
        self.assertEqual(result["recorded_mod_source_sha256"], self.expected_source)
        self.assertEqual(set(result["prepared_resource_sha256"]), set(RESOURCES))

    def test_different_source_digest(self):
        self.data["mods"][0]["sha256"] = "0" * 64
        with self.assertRaises(AssertionError):
            self.verify()

    def test_extra_mod(self):
        self.data["mods"].append({"id": "other"})
        with self.assertRaises(AssertionError):
            self.verify()

    def test_wrong_target(self):
        self.data["target"] = "client"
        with self.assertRaises(AssertionError):
            self.verify()

    def test_wrong_version(self):
        with self.assertRaises(AssertionError):
            self.verify("0.3.3")

    def test_changed_archive(self):
        with self.package.open("ab") as stream:
            stream.write(b"tampered")
        with self.assertRaises(AssertionError):
            self.verify()

    def test_empty_resource(self):
        (self.resources / RESOURCES[0]).write_bytes(b"")
        with self.assertRaisesRegex(AssertionError, "missing prepared input"):
            self.verify()

    def test_missing_resource(self):
        (self.resources / RESOURCES[0]).unlink()
        with self.assertRaises(AssertionError):
            self.verify()


    def test_wrong_prepared_game(self):
        (self.resources / "horizon-resources.json").write_text('{"minecraft":"26.4.1"}')
        with self.assertRaisesRegex(AssertionError, "Wrong prepared Minecraft resources"):
            self.verify()

    def test_wrong_export_pin(self):
        self.data["horizon"] = OLD_PIN
        with self.assertRaises(AssertionError):
            self.verify()

    def test_wrong_manifest_pin_even_with_matching_archive_hash(self):
        with zipfile.ZipFile(self.package, "w") as archive:
            archive.writestr("horizon-mod.toml",
                'id = "ironfurnaces_foundry"\nversion = "0.3.5-dev.14"\n[native]\n'
                'game = "26.3"\nhorizon = "' + OLD_PIN + '"\n')
        self.expected_archive = digest(self.package)
        self.data["mods"][0]["sha256"] = package_source_digest(self.package)[1]
        with self.assertRaises(AssertionError):
            self.verify()


class MigrationWorldSnapshotTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.original = self.root / "original"
        (self.original / "region").mkdir(parents=True)
        (self.original / "level.dat").write_bytes(b"synthetic level")
        (self.original / "region" / "r.0.0.mca").write_bytes(b"synthetic region")

    def test_copy_and_mutation_are_distinguishable(self):
        before = world_snapshot(self.original)
        copied = self.root / "copy"
        shutil.copytree(self.original, copied)
        self.assertEqual(world_snapshot(copied), before)
        (copied / "region" / "r.0.0.mca").write_bytes(b"changed region")
        self.assertNotEqual(world_snapshot(copied), before)
        self.assertEqual(world_snapshot(self.original), before)

    def test_missing_level_dat(self):
        (self.original / "level.dat").unlink()
        with self.assertRaises(AssertionError):
            world_snapshot(self.original)

    def test_nested_symlink_refused(self):
        outside = self.root / "outside.dat"
        outside.write_bytes(b"outside world")
        try:
            (self.original / "region" / "external.dat").symlink_to(outside)
        except (OSError, NotImplementedError):
            self.skipTest("symlink creation not available")
        with self.assertRaises(AssertionError):
            world_snapshot(self.original)


if __name__ == "__main__":
    unittest.main()
