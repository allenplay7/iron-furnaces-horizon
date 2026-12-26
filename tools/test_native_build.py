"""Offline controls for the native build check. No game assets required."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

from check_native_build import digest, package_source_digest, verify


class NativeBuildTest(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.package = self.root / "sample.hmod"
        self.write_fixture("ironfurnaces_foundry")

    def write_fixture(self, project, pin="testpin", game="26.3"):
        with ZipFile(self.package, "w") as archive:
            archive.writestr("horizon-mod.toml", f'id="{project}"\nversion="1.0.0"\n'
                             f'[native]\nhorizon="{pin}"\ngame="{game}"\n')
            archive.writestr("src/lib.rs", "// fixture")
        manifest, source = package_source_digest(self.package)
        self.record = dict(horizon=pin, target="server", libraries=[], mods=[
            dict(id=manifest["id"], version="1.0.0", sha256=source)])
        for kind, name in (("mod", manifest["id"]), ("patch", "horizon_patch")):
            path = self.root / (name + ".so")
            path.write_bytes(name.encode())
            self.record["libraries"].append(dict(kind=kind, mod=name, file=path.name,
                                                 sha256=digest(path)))

    def check(self):
        (self.root / "native-mods.json").write_text(json.dumps(self.record))
        return verify(self.root, self.package, "testpin", "server", "1.0.0")

    def test_matching_build(self):
        self.assertEqual(self.check()["package_sha256"], digest(self.package))

    def test_legacy_id_requires_explicit_selection(self):
        self.write_fixture("ironfurnaces")
        with self.assertRaisesRegex(AssertionError, "wrong package manifest"):
            self.check()
        result = verify(self.root, self.package, "testpin", "server", "1.0.0",
                        project="ironfurnaces")
        self.assertIn("ironfurnaces.so", result["libraries"])
        (self.root / "horizon_patch.so").write_bytes(b"changed")
        with self.assertRaisesRegex(AssertionError, "library mismatch"):
            verify(self.root, self.package, "testpin", "server", "1.0.0",
                   project="ironfurnaces")

    def test_changed_package_same_version(self):
        with ZipFile(self.package, "a") as archive:
            archive.writestr("src/ui.rs", "// changed")
        with self.assertRaisesRegex(AssertionError, "does not match"):
            self.check()

    def test_game_must_match_sdk(self):
        for pin, game, wrong in (
            ("0342a42bd8279d6d5ba4b06ef6f3271b797f5667", "26.4.1", "26.3"),
            ("4d72ee15124290ff73153c4e6ae696e730b69484", "26.4.1", "26.3"),
            ("fe2aeab55844548807f4d4569ef6d4eae54906b1", "26.4.1", "26.3"),
            ("c666da0ce8ba97d5542e9d321d40f9df10455e29", "26.3", "26.4.1"),
        ):
            for version in (game, wrong):
                with self.subTest(pin=pin, version=version):
                    self.write_fixture("ironfurnaces_foundry", pin, version)
                    (self.root / "native-mods.json").write_text(json.dumps(self.record))
                    if version == game:
                        verify(self.root, self.package, pin, "server", "1.0.0")
                    else:
                        with self.assertRaisesRegex(AssertionError, "wrong package manifest"):
                            verify(self.root, self.package, pin, "server", "1.0.0")

    def test_wrong_target(self):
        self.record["target"] = "client"
        with self.assertRaisesRegex(AssertionError, "wrong native export"):
            self.check()

    def test_additional_mod(self):
        self.record["mods"].append(dict(id="other"))
        with self.assertRaisesRegex(AssertionError, "only the specified"):
            self.check()

    def test_changed_library(self):
        (self.root / "ironfurnaces_foundry.so").write_bytes(b"changed")
        with self.assertRaisesRegex(AssertionError, "library mismatch"):
            self.check()

    def test_missing_patch(self):
        self.record["libraries"].pop()
        with self.assertRaisesRegex(AssertionError, "Missing patch"):
            self.check()

    def test_sibling_path(self):
        self.record["libraries"][0]["file"] = "../outside.so"
        with self.assertRaisesRegex(AssertionError, "library path"):
            self.check()


if __name__ == "__main__":
    unittest.main()
