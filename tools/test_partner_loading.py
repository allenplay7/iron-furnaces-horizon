"""Regression checks for false partner passes in offline game tests."""
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from test_ae2_processing_return import Dedicated, ProcessingServer, check_wasm_log
from test_combined_partners import partners
from test_jei_handbook import DISPLAY, EXPECTED, PIN, HINTS, NOTICE_PAIR, PAGES, SWAPS, NAMES, REOPEN, STOCK, TIMING, paired_sources
from test_registry_partners import check_load
from test_me_terminal import finish


LOADED = "Horizon: wasm mods loaded (1): packages 311 ms"
STOPPED = "wasm mod libae2_horizon.so stopped its group: Load"


class PartnerLoading(unittest.TestCase):
    def test_returning_player_checks_both_archives(self):
        from hashlib import sha256
        from hosted_silver import install_client
        from trio15_pins import GUIDE_TRIO
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            mods = ("jade", "vastores")
            packages = [(name, "test", sha256(name.encode()).hexdigest()) for name in mods]
            for name in mods:
                (root / (name + ".hmod")).write_bytes(name.encode())
            with patch("hosted_silver.partners", return_value=packages):
                valid = root / "owner"
                valid.mkdir()
                self.assertEqual(install_client(root, GUIDE_TRIO, valid), packages)
                self.assertEqual((valid / "horizon-mods.txt").read_text().splitlines(),
                                 ["mod.jade:true", "mod.vastores:true"])
                (root / "vastores.hmod").write_bytes(b"changed")
                wrong = root / "changed"
                wrong.mkdir()
                with self.assertRaisesRegex(AssertionError, "Wrong partner package vastores"):
                    install_client(root, GUIDE_TRIO, wrong)
                self.assertFalse((wrong / "horizon-mods.txt").exists())

    def test_exact_jei_pairs(self):
        for pair in (EXPECTED, DISPLAY):
            mods = [dict(id=k, version=v, sha256=h) for k, (v, h) in pair.items()]
            record = dict(target="client", horizon=PIN, left_out=[], mods=mods[::-1])
            self.assertEqual(paired_sources(record), pair)

    def test_native_ae2_and_jei_require_exact_opt_in(self):
        mods = [dict(id=k, version=v, sha256=h) for k, (v, h) in TIMING.items()]
        record = dict(target="client", horizon=PIN, left_out=[], mods=mods)
        with self.assertRaises(AssertionError):
            paired_sources(record)
        self.assertEqual(paired_sources(record, allow_timing=True), TIMING)
        for bad in (mods + mods[:1], mods[:-1] + [dict(mods[-1], sha256="other")],
                    [dict(m, version="changed") for m in mods]):
            with self.assertRaises(AssertionError):
                paired_sources(dict(record, mods=bad), allow_timing=True)
        for sources in (TIMING, DISPLAY, EXPECTED, STOCK, HINTS, NOTICE_PAIR, PAGES, SWAPS, NAMES, REOPEN):
            ids = list(sources) + [p[0] for p in partners(sources)]
            self.assertEqual(ids.count("ae2_horizon"), 1)
            self.assertEqual(len(set(ids)), 5)

    def test_stock_menus_require_matching_viewer(self):
        for ae in (TIMING, STOCK, HINTS, NOTICE_PAIR, PAGES, SWAPS, NAMES, REOPEN):
            for jei in (TIMING, STOCK, HINTS, NOTICE_PAIR, PAGES, SWAPS, NAMES, REOPEN):
                sources = dict(ae, jei_hzn=jei["jei_hzn"])
                mods = [dict(id=k, version=v, sha256=h) for k, (v, h) in sources.items()]
                record = dict(target="client", horizon=PIN, left_out=[], mods=mods)
                if sources in (TIMING, STOCK, HINTS, NOTICE_PAIR, PAGES, SWAPS, NAMES, REOPEN):
                    self.assertEqual(paired_sources(record, allow_timing=True), sources)
                else:
                    with self.assertRaises(AssertionError):
                        paired_sources(record, allow_timing=True)

    def test_tooltips_require_matching_foundry_and_ae2(self):
        for base in (STOCK, HINTS, SWAPS, NAMES, REOPEN):
            for ae in (STOCK, HINTS, SWAPS, NAMES, REOPEN):
                trio = dict(base, ae2_horizon=ae["ae2_horizon"])
                mods = [dict(id=k, version=v, sha256=h) for k, (v, h) in trio.items()]
                record = dict(target="client", horizon=PIN, left_out=[], mods=mods)
                if base == ae:
                    self.assertEqual(paired_sources(record, allow_timing=True), trio)
                else:
                    with self.assertRaises(AssertionError):
                        paired_sources(record, allow_timing=True)

    def test_reject_unverified_jei_builds(self):
        mods = [dict(id=k, version=v, sha256=h) for k, (v, h) in DISPLAY.items()]
        record = dict(target="client", horizon=PIN, left_out=[], mods=mods)
        for override in (dict(target="server"), dict(horizon="different"),
                         dict(left_out=["other"]), dict(mods=mods[:1]),
                         dict(mods=mods + mods[:1]),
                         dict(mods=[dict(m, sha256=EXPECTED[m["id"]][1]) for m in mods])):
            with self.subTest(override=override), self.assertRaises(AssertionError):
                paired_sources({**record, **override})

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
