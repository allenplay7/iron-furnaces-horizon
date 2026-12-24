"""Fetch the pinned Mojang preparation inputs into ephemeral CI storage."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import subprocess
import tempfile
from urllib.parse import urlparse

HOSTS = {"piston-meta.mojang.com", "piston-data.mojang.com",
         "libraries.minecraft.net", "resources.download.minecraft.net",
         "launcher.mojang.com", "launchermeta.mojang.com"}


def fetch(url, sha1, path):
    parsed = urlparse(url)
    if parsed.scheme != "https" or parsed.netloc not in HOSTS:
        raise ValueError(f"Not an official Mojang input host: {parsed.netloc}")
    if not re.fullmatch(r"[0-9a-f]{40}", sha1):
        raise ValueError("Invalid input digest")
    path.parent.mkdir(parents=True, exist_ok=True)
    # Each worker owns a fresh staging directory on the destination volume.
    # Pass a short relative output name to curl instead of a shared absolute
    # .partial path. Never publish a file until its pinned digest is verified.
    with tempfile.TemporaryDirectory(prefix=".fetch-", dir=path.parent) as stage:
        temp = Path(stage) / "payload"
        subprocess.run(["curl", "-fsS", "--retry", "3", "--connect-timeout", "15",
                        "--max-time", "300", "--proto", "=https", url, "-o", temp.name],
                       cwd=stage, check=True)
        try:
            with temp.open("rb") as stream:
                actual = hashlib.file_digest(stream, "sha1").hexdigest()
        except FileNotFoundError as exc:
            raise RuntimeError(f"curl returned success but staged input is missing: {path.name}") from exc
        if actual != sha1:
            raise ValueError(f"SHA-1 mismatch for {path.name}")
        temp.replace(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lock", type=Path, help="research-lock.json from the pinned Horizon source")
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    pins = json.loads(args.lock.read_text())["minecraft"]
    version = pins["version"]
    if version not in ("26.3", "26.4.1"):
        raise ValueError(f"Expected Minecraft 26.3 or 26.4.1, got {version}")
    root = args.destination
    root.mkdir(parents=True, exist_ok=False)
    target = root / "versions" / version
    version_json = target / f"{version}.json"
    fetch(f"https://piston-meta.mojang.com/v1/packages/{pins['manifest_sha1']}/{version}.json",
          pins["manifest_sha1"], version_json)
    version_data = json.loads(version_json.read_text())
    if version_data["id"] != version:
        raise ValueError("Unexpected Minecraft version metadata")
    pending = {}
    for side, path in (("client", target / f"{version}.jar"), ("server", root / "server.jar")):
        download = version_data["downloads"][side]
        if download["sha1"] != pins[f"{side}_sha1"]:
            raise ValueError(f"Mojang {side} file does not match the SDK pin")
        pending[path] = (download["url"], download["sha1"])
    for lib in version_data["libraries"]:
        artifact = lib.get("downloads", {}).get("artifact")
        if artifact is None:
            continue
        path = PurePosixPath(artifact["path"])
        if path.is_absolute() or ".." in path.parts:
            raise ValueError("Unsafe Mojang library path")
        pending[root / "libraries" / path] = (artifact["url"], artifact["sha1"])
    index = version_data["assetIndex"]
    if not re.fullmatch(r"[0-9]+", index["id"]):
        raise ValueError("Unexpected asset index id")
    pending[root / "assets" / "indexes" / (index["id"] + ".json")] = (index["url"], index["sha1"])
    with ThreadPoolExecutor(max_workers=8) as pool:
        for result in pool.map(lambda pair: fetch(*pair[1], pair[0]), pending.items()):
            pass
    print(f"Verified pinned Mojang {version} inputs ({len(pending) + 1} files).")


if __name__ == "__main__":
    main()
