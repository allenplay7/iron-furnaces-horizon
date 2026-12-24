"""Offline Windows runtime checks using synthetic files and an isolated SDK fixture."""
from io import BytesIO
import json
from pathlib import Path
import tarfile
from tempfile import TemporaryDirectory
from unittest import TestCase, main
from unittest.mock import patch

import check_server_runtime as runtime
from trio15_pins import PIN


class WindowsRuntime(TestCase):
    def setUp(self):
        work = TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)
        self.sdk = self.root / ("sdk-" + PIN)
        self.sdk.mkdir()
        (self.sdk / "sdk.json").write_text(json.dumps({
            "build": {"commit": PIN, "game": "26.4.1"},
            "toolchain": {"rust": "1.99.1"}, "mixins": {"rev": "same"}}))
        self.record = dict(horizon=PIN, target="client", horizon_mixins="same", rust="1.99.1",
                           rust_target="x86_64-pc-windows-gnu", route="prebuilt")
        self.names = ["bin/horizon-client.exe", "deps/horizon_mod_host.dll",
                      "deps/mod_api.dll", "deps/libmod_api.dll.a"]
        for name in self.names[:-1]:
            (self.root / Path(name).name).write_bytes(name.encode())

    def check(self, names=None):
        (self.root / "native-mods.json").write_text(json.dumps(self.record))
        with tarfile.open(self.sdk / runtime.WINDOWS_RUNTIME, "w:xz") as archive:
            for name in names or self.names:
                info = tarfile.TarInfo(name)
                info.size = len(name.encode())
                archive.addfile(info, BytesIO(name.encode()))
        # This fixture covers archive layout and executable comparison only.
        # The real signed_assets check runs separately on the downloaded SDK.
        with patch.object(runtime, "signed_assets", return_value=("fixture", "fixture")) as read:
            result = runtime.check(self.sdk, PIN, [self.root], target="client", windows=True)
            read.assert_called_once_with(self.sdk, PIN, runtime.WINDOWS_RUNTIME)
        return result

    def test_runtime_without_linker_inputs(self):
        self.assertEqual(set(self.check()["runtime_files_sha256"]),
                         {"horizon-client.exe", "horizon_mod_host.dll", "mod_api.dll"})

    def test_modified_runtime(self):
        (self.root / "mod_api.dll").write_bytes(b"wrong")
        with self.assertRaisesRegex(AssertionError, "mismatch"):
            self.check()

    def test_wrong_abi(self):
        self.record["rust_target"] = "x86_64-unknown-linux-gnu"
        with self.assertRaisesRegex(AssertionError, "ABI"):
            self.check()

    def test_unexpected_or_duplicate_entries(self):
        for bad in ("../foreign.dll", "bin/other.exe", "deps/mod_api.dll", "../mod_api.dll.a"):
            with self.subTest(name=bad), self.assertRaises(AssertionError):
                self.check(self.names + [bad])

    def test_missing_runtime(self):
        for name in self.names[:2]:
            with self.assertRaisesRegex(AssertionError, "Incomplete"):
                self.check([entry for entry in self.names if entry != name])

    def test_server_rejected_before_read(self):
        with self.assertRaisesRegex(AssertionError, "Windows client"):
            runtime.check(self.sdk, PIN, [self.root], target="server", windows=True)


if __name__ == "__main__":
    main()
