"""Offline regressions for pinned-input staging; no real network or game."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from fetch_ci_minecraft import fetch

URL = "https://libraries.minecraft.net/example.jar"
PAYLOAD = b"verified test fixture"
DIGEST = hashlib.sha1(PAYLOAD).hexdigest()


class FetchTests(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.TemporaryDirectory()
        self.addCleanup(self.root.cleanup)
        self.path = Path(self.root.name) / "library.jar"

    def fake_curl(self, args, *, cwd, check):
        self.assertTrue(check)
        self.assertEqual(args[-3:], [URL, "-o", "payload"])
        self.assertEqual(Path(cwd).parent, self.path.parent)
        (Path(cwd) / args[-1]).write_bytes(PAYLOAD)

    def test_verified_payload_and_cleanup(self):
        with patch("fetch_ci_minecraft.subprocess.run", side_effect=self.fake_curl):
            fetch(URL, DIGEST, self.path)
        self.assertEqual(self.path.read_bytes(), PAYLOAD)
        self.assertEqual(list(self.path.parent.iterdir()), [self.path])

    def test_missing_output_fails_closed(self):
        with patch("fetch_ci_minecraft.subprocess.run"):
            with self.assertRaisesRegex(RuntimeError, "staged input is missing"):
                fetch(URL, DIGEST, self.path)
        self.assertFalse(self.path.exists())
        self.assertEqual(list(self.path.parent.iterdir()), [])

    def test_wrong_digest_never_replaces_existing_file(self):
        self.path.write_bytes(b"previous")
        with patch("fetch_ci_minecraft.subprocess.run", side_effect=self.fake_curl):
            with self.assertRaisesRegex(ValueError, "SHA-1 mismatch"):
                fetch(URL, "0" * 40, self.path)
        self.assertEqual(self.path.read_bytes(), b"previous")
        self.assertEqual(list(self.path.parent.iterdir()), [self.path])

    def test_curl_failure_propagates(self):
        with patch("fetch_ci_minecraft.subprocess.run", side_effect=subprocess.CalledProcessError(23, "curl")):
            with self.assertRaises(subprocess.CalledProcessError):
                fetch(URL, DIGEST, self.path)
        self.assertFalse(self.path.exists())
        self.assertEqual(list(self.path.parent.iterdir()), [])

    def test_parallel_workers_use_distinct_staging_paths(self):
        stages = []
        def record(args, *, cwd, check):
            stages.append(cwd)
            self.fake_curl(args, cwd=cwd, check=check)
        paths = [self.path.with_name(f"library-{i}.jar") for i in range(16)]
        with patch("fetch_ci_minecraft.subprocess.run", side_effect=record):
            with ThreadPoolExecutor(max_workers=8) as pool:
                list(pool.map(lambda path: fetch(URL, DIGEST, path), paths))
        self.assertEqual(len(set(stages)), len(paths))
        self.assertTrue(all(path.read_bytes() == PAYLOAD for path in paths))
        self.assertEqual(set(self.path.parent.iterdir()), set(paths))

    def test_invalid_host_or_digest_never_invokes_curl(self):
        with patch("fetch_ci_minecraft.subprocess.run") as curl:
            with self.assertRaises(ValueError):
                fetch("https://example.com/file", DIGEST, self.path)
            with self.assertRaises(ValueError):
                fetch(URL, "invalid", self.path)
            curl.assert_not_called()


if __name__ == "__main__":
    unittest.main()
