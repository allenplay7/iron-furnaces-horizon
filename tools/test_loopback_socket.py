"""Reproduce the Linux control-socket limit in the award reconnect job."""
import os
from pathlib import Path
import socket
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from rendered_loopback_client import LoopbackClient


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
