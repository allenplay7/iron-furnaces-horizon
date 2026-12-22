"""Check client isolation, startup timeouts and the Linux reconnect socket limit."""
import os
from pathlib import Path
import socket
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from rendered_loopback_client import LoopbackClient
from smoke import create_scratch


class ClientScratch(unittest.TestCase):
    def test_reload_timeout_is_per_call(self):
        with tempfile.TemporaryDirectory() as temp:
            args = SimpleNamespace(run_dir=Path(temp), ctl="ctl")
            client = LoopbackClient(args, None, "Player", "-actor")
            with patch("rendered_loopback_client.subprocess.run") as run:
                run.return_value = SimpleNamespace(returncode=0, stdout="{}", stderr="")
                client.ctl("wait", "30", timeout=180)
                client.ctl("inventory")
                self.assertEqual(len(run.call_args_list), 2)
                for command, seconds in zip(run.call_args_list, (180, 8)):
                    argv = command.args[0]
                    self.assertEqual(argv[argv.index("--timeout") + 1], str(seconds))
                    self.assertEqual(command.kwargs["timeout"], seconds + 4)
                run.return_value = SimpleNamespace(returncode=1, stdout="", stderr="timeout")
                with self.assertRaises(AssertionError):
                    client.ctl("wait", "30", timeout=180)
                self.assertEqual(run.call_count, 3)

    def test_reject_overlap_or_reuse(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            run, resources = root / "run", root / "resources"
            resources.mkdir()
            for path in (run, run / "extra", root, resources, resources / "extra"):
                with self.subTest(path=path), self.assertRaises(AssertionError):
                    create_scratch(path, run, resources)
            self.assertFalse(run.exists())
            self.assertFalse(list(resources.iterdir()))
            create_scratch(root / "cache", run, resources)
            with self.assertRaises(FileExistsError):
                create_scratch(root / "cache", run, resources)

    def test_separate_games_keep_logs_and_control_local(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            run, games = root / "run", root / "games"
            run.mkdir()
            games.mkdir()
            args = SimpleNamespace(run_dir=run, client_games=games)
            for suffix in ("-actor", "-peer"):
                client = LoopbackClient(args, None, "Player", suffix)
                self.assertTrue(client.directory.is_dir())
                self.assertEqual(client.directory, games / ("client" + suffix))
                self.assertEqual(client.sock, run / ("client" + suffix + "-ctl.sock"))
                self.assertEqual(client.log, run / ("client" + suffix + ".log"))
                with self.assertRaises(FileExistsError):
                    LoopbackClient(args, None, "Player", suffix)

    def test_extended_startup_does_not_extend_other_checks(self):
        with tempfile.TemporaryDirectory() as temp:
            args = SimpleNamespace(run_dir=Path(temp), wsl_distro=None)
            client = LoopbackClient(args, None, "Player", "-actor")
            client.process = Mock()
            client.process.poll.return_value = None
            client.ctl = Mock(return_value={"player": True})
            with patch("rendered_loopback_client.time.monotonic", side_effect=[0, 121, 0, 121]):
                self.assertTrue(client.until(bool, timeout=600)["player"])
                with self.assertRaises(TimeoutError):
                    client.until(bool)
            client.ctl.assert_called_once_with("status")


@unittest.skipUnless(sys.platform.startswith("linux"), "Linux socket limit")
class LoopbackSocket(unittest.TestCase):
    def test_private_rejoin_endpoints(self):
        runner = Path("/home/runner/work/_temp/ironfurnaces-ci/recipe-award-loopback")
        staging = ".horizon-control-12345-0/s"
        with tempfile.TemporaryDirectory(dir="/tmp") as temp:
            root = Path(temp)
            run = root / ("x" * (len(os.fsencode(runner)) - len(os.fsencode(root)) - 1))
            run.mkdir()
            args = SimpleNamespace(run_dir=run, client="unused", resources=root,
                                   wsl_distro=None, offscreen=True)
            fixture = SimpleNamespace(env={}, port=25565)
            clients = [LoopbackClient(args, fixture, "Player", suffix, rendered=True)
                       for suffix in ("-award-rejoin", "-peer")]
            original = clients[0].directory / staging
            self.assertEqual(len(os.fsencode(original)), 108)
            original.parent.mkdir(mode=0o700)
            with socket.socket(socket.AF_UNIX) as sock, self.assertRaises(OSError):
                sock.bind(str(original))

            with patch("rendered_loopback_client.subprocess.Popen") as spawn:
                spawn.return_value.poll.return_value = 0
                try:
                    for client in clients:
                        client.start()
                        endpoint = client.sock
                        self.assertEqual(endpoint.parent.stat().st_mode & 0o777, 0o700)
                        self.assertEqual(spawn.call_args.kwargs["env"]["HORIZON_CONTROL"], str(endpoint))
                        argv = spawn.call_args.args[0]
                        self.assertEqual(argv[argv.index("--control-socket") + 1], str(endpoint))
                        staged = endpoint.parent / staging
                        staged.parent.mkdir(mode=0o700)
                        with socket.socket(socket.AF_UNIX) as sock:
                            sock.bind(str(staged))
                            staged.chmod(0o600)
                            staged.rename(endpoint)
                            self.assertTrue(endpoint.is_socket())
                    self.assertNotEqual(clients[0].sock.parent, clients[1].sock.parent)
                    clients[0].stop()
                    self.assertTrue(clients[1].sock.is_socket())
                finally:
                    for client in clients:
                        client.stop()
                for client in clients:
                    self.assertFalse(client.sock.parent.exists())


if __name__ == "__main__":
    unittest.main()
