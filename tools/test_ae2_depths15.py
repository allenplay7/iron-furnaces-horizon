"""Exercise seven-mod AE2 test safeguards without a game installation."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from zipfile import ZipFile

import ae2_depths15 as pack


class Depths(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.world = self.root / "server"
        self.world.mkdir()
        self.props = self.world / "server.properties"
        self.props.write_text("online-mode=false\nserver-ip=127.0.0.1\n")
        self.archive = self.root / "fixture.zip"
        with ZipFile(self.archive, "x") as z:
            for name in pack.PARTNERS:
                z.writestr("horizon-mods/" + name, name)
        self.fixture = SimpleNamespace(root=self.root, world=self.world, generation=1)
        self.result = {}

    def install(self):
        with patch.object(pack, "GUIDE_PACK", pack.digest(self.archive)):
            pack.install(self.archive, self.world, self.result, server=True)

    def log(self, name, text="RUNNING IN OFFLINE\nwasm mods loaded (1)\n"):
        (self.root / name).write_text(text)

    def test_wrong_zip(self):
        with self.assertRaisesRegex(AssertionError, "Pack changed"):
            pack.install(self.archive, self.world, self.result, server=True)
        self.assertFalse((self.world / "horizon-mods").exists())

    def test_preserves_allowlist(self):
        whitelist = self.world / "whitelist.json"
        whitelist.write_text('[{"name":"FoundryME"}]')
        self.install()
        self.assertEqual(json.loads(whitelist.read_bytes()), [{"name": "FoundryME"}])
        self.assertEqual(set(self.result["partners"]), set(pack.PARTNERS))
        for name in pack.PARTNERS:
            self.assertEqual((self.world / "horizon-mods" / name).read_bytes(), name.encode())
        self.assertEqual((self.world / "horizon-mods.txt").read_bytes(), pack.configuration())

    def test_nonlocal(self):
        self.props.write_text("online-mode=false\nserver-ip=0.0.0.0\n")
        with self.assertRaisesRegex(AssertionError, "loopback"):
            self.install()

    def test_mismatched_client_log(self):
        self.install()
        self.log("server-1.log")
        self.log("client-peer.log")
        self.result["installed"].append("client-deposit")
        with self.assertRaisesRegex(AssertionError, "partner installation"):
            pack.check_sessions(self.fixture, self.result)

    def test_missing_restart(self):
        self.install()
        self.log("server-1.log")
        self.fixture.generation = 2
        with self.assertRaisesRegex(AssertionError, "Missing server"):
            pack.check_sessions(self.fixture, self.result)

    def test_server_refusal_after_restart(self):
        self.install()
        self.log("server-1.log")
        self.log("server-2.log", "RUNNING IN OFFLINE\nwasm mods loaded (1)\nstopped its group\n")
        self.fixture.generation = 2
        with self.assertRaisesRegex(AssertionError, "stopped its group"):
            pack.check_sessions(self.fixture, self.result)

    def test_missing_offline_marker(self):
        self.install()
        self.log("server-1.log", "wasm mods loaded (1)\n")
        with self.assertRaisesRegex(AssertionError, "offline"):
            pack.check_sessions(self.fixture, self.result)

    def test_missing_partner_client(self):
        self.install()
        self.log("server-1.log")
        self.log("client-deposit.log")
        with self.assertRaisesRegex(AssertionError, "partner installation"):
            pack.check_sessions(self.fixture, self.result)

    def test_three_clients_two_starts(self):
        self.install()
        self.log("server-1.log")
        self.log("server-2.log")
        self.fixture.generation = 2
        for role in ["deposit", "withdraw", "peer"]:
            client = self.root / ("client-" + role)
            client.mkdir()
            with patch.object(pack, "GUIDE_PACK", pack.digest(self.archive)):
                pack.install(self.archive, client, self.result)
            self.log(client.name + ".log", "wasm mods loaded (1)\n")
        pack.check_sessions(self.fixture, self.result)
        self.assertEqual(len(self.result["client_logs"]), 3)
        self.assertEqual(self.result["restarts"], 1)
        self.log("client-peer.log", "wasm mods loaded (0)\n")
        with self.assertRaisesRegex(AssertionError, "loaded WASM"):
            pack.check_sessions(self.fixture, self.result)

    def test_changed_runtime(self):
        engine = self.root / "horizon-engine.exe"
        engine.touch()
        metadata = self.root / "native-mods.json"
        native = [dict(id=name, version=version, sha256=sha) for name, (version, sha) in pack.GUIDE_TRIO.items()]
        build = dict(horizon=pack.PIN, target="server", left_out=[], mods=native)
        for delta in (dict(target="client"), dict(left_out=["jei_hzn"]), dict(mods=native[:-1]),
                      dict(mods=[dict(mod, version="0.0.0") for mod in native])):
            metadata.write_bytes(json.dumps({**build, **delta}).encode())
            with patch.object(pack, "GUIDE_PACK", pack.digest(self.archive)):
                with self.assertRaisesRegex(AssertionError, "native builds"):
                    pack.check_build(self.archive, engine, None, "server")


if __name__ == "__main__":
    unittest.main()
