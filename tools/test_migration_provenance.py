"""Synthetic migration preflight tests; no Horizon engine or game is executed."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
import zipfile

from test_foundry_save_migration import (
    NEW_PIN, RESOURCES, digest, package_source_digest, provenance,
)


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
        manifest = (
            'id = "ironfurnaces_foundry"\nversion = "0.3.4"\n[native]\n'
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
        self.data = {"horizon": NEW_PIN, "target": "server", "mods": [
            {"id": "ironfurnaces_foundry", "version": "0.3.4", "sha256": self.expected_source}
        ]}

    def verify(self, version="0.3.4"):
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

    def test_missing_resource(self):
        (self.resources / RESOURCES[0]).unlink()
        with self.assertRaises(AssertionError):
            self.verify()


if __name__ == "__main__":
    unittest.main()
