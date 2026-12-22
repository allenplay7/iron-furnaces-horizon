"""Regression checks for false partner passes in offline game tests."""
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from test_ae2_processing_return import Dedicated, ProcessingServer, check_wasm_log
from test_registry_partners import check_load
from test_me_terminal import finish


LOADED = "Horizon: wasm mods loaded (1): packages 311 ms"
STOPPED = "wasm mod libae2_horizon.so stopped its group: Load"


class PartnerLoading(unittest.TestCase):
    def test_success_message_alone(self):
        check_wasm_log([LOADED])
        check_wasm_log([LOADED.replace("(1)", "(2)")], expected=2)
        with self.assertRaises(AssertionError):
            check_wasm_log([LOADED], expected=2)

    def test_missing_or_failed_imports(self):
        for lines in ([], ["wasm mod ae2_horizon refused: incompatible transport"],
                      [LOADED, STOPPED], [LOADED, "fault: Decode(Eof)"]):
            with self.subTest(lines=lines), self.assertRaises(AssertionError):
                check_wasm_log(lines)

    def test_shutdown_detects_late_fault(self):
        server = ProcessingServer.__new__(ProcessingServer)
        server.args = SimpleNamespace(ae2_native_source_sha256=None)
        server.process = object()
        server.lines = [LOADED]
        with patch.object(Dedicated, "stop", side_effect=lambda: server.lines.append(STOPPED)):
            with self.assertRaisesRegex(AssertionError, "stopped its group"):
                server.stop()

    def test_jade_uses_current_generation(self):
        with tempfile.TemporaryDirectory() as temp:
            run = Path(temp)
            s = SimpleNamespace(run=run, generation=1, args=SimpleNamespace(only="jade"))
            (run / "client-1.log").write_text(LOADED)
            check_load(s)
            s.generation = 2
            for lines in ("", "wasm mod jade_horizon refused: incompatible transport",
                          LOADED + "\nwasm mod jade_horizon stopped its group"):
                (run / "client-2.log").write_text(lines)
                with self.subTest(lines=lines), self.assertRaises(AssertionError):
                    check_load(s)

    def test_terminal_catches_late_fault_in_earlier_client(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            order = []
            server = SimpleNamespace(root=root, stop=lambda: order.append("server"))
            def session(name):
                log = root / (name + ".log")
                log.write_text(LOADED)
                return SimpleNamespace(log=log, stop=lambda: order.append(name))
            deposit, withdraw, peer = (session(name) for name in ("deposit", "withdraw", "peer"))
            deposit.log.write_text(LOADED + "\n" + STOPPED)
            with self.assertRaisesRegex(AssertionError, "stopped its group"):
                finish(server, withdraw, peer, [deposit, withdraw, peer], {"status": "passed"})
            self.assertEqual(order, ["peer", "withdraw", "server"])
            self.assertEqual(json.loads((root / "results.json").read_text())["status"], "failed")


if __name__ == "__main__":
    unittest.main()
