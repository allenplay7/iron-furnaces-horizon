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

    def check(self, names=None, target="client"):
        bundle = runtime.WINDOWS_RUNTIME if target == "client" else runtime.WINDOWS_SERVER_RUNTIME
        (self.root / "native-mods.json").write_text(json.dumps(self.record))
        with tarfile.open(self.sdk / bundle, "w:xz") as archive:
            for name in names or self.names:
                info = tarfile.TarInfo(name)
                info.size = len(name.encode())
                archive.addfile(info, BytesIO(name.encode()))
        # This fixture covers archive layout and executable comparison only.
        # The real signed_assets check runs separately on the downloaded SDK.
        with patch.object(runtime, "signed_assets", return_value=("fixture", "fixture")) as read:
            result = runtime.check(self.sdk, PIN, [self.root], target=target, windows=True)
            read.assert_called_once_with(self.sdk, PIN, bundle)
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

    def server(self):
        self.record["target"] = "server"
        (self.root / "horizon-engine.exe").write_bytes(b"bin/horizon-client.exe")

    def test_server_runtime(self):
        self.server()
        result = self.check(target="server")
        self.assertEqual(set(result["runtime_files_sha256"]),
                         {"horizon-engine.exe", "horizon_mod_host.dll", "mod_api.dll"})

    def test_server_cannot_use_client_record(self):
        with self.assertRaisesRegex(AssertionError, "Wrong prebuilt native target"):
            self.check(target="server")

    def test_client_cannot_use_server_record(self):
        self.server()
        with self.assertRaisesRegex(AssertionError, "Wrong prebuilt native target"):
            self.check()

    def test_server_does_not_fall_back_to_matching_client(self):
        self.server()
        (self.root / "horizon-engine.exe").write_bytes(b"wrong")
        with self.assertRaisesRegex(AssertionError, "mismatch"):
            self.check(target="server")

    def test_server_requires_host(self):
        self.server()
        with self.assertRaisesRegex(AssertionError, "Incomplete"):
            self.check([n for n in self.names if "host" not in n], target="server")


if __name__ == "__main__":
    main()
