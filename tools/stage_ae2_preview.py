"""Reproduce the optional, local-only native AE2 preview.8 QA source tree.

Supply a checkout of gtlux34/ae2-horizon. Only the exact pinned git objects
are read. The upstream license, notices and artwork terms travel with the
staged tree. Never include this tree in the Foundry archive.
"""
import argparse
import hashlib
import io
import os
from pathlib import Path
import subprocess
import zipfile

REV = "94a3b27debcfff2460dd68ed9f307c0c34e22d79"
EXPECTED = "440f85bc8781914595ba45b9d3b3e6f66a8ed3a57da48f00e9c73d8b62d66d19"
TIMING = "e69fe7fd9c2403860d522d7a96610c2683764f7845288f18cabf6f49acd9e58e"
TIMING6 = "c6e9c1ca36e6ee1afd1b2e4139621dc23f04b3bc6abd3df3686b2a6f7d3e9bc9"
TIMING10 = "12f36b961d68d52d4147e25854932924118045a70692b2a955021e6bf61c5d85"
TIMING9 = "616ee4c68d95f14e3d14fe0798e5e4fc8453bfeeaa32292d175c51dd8a803675"
TIMING8 = "b76aa32d887ab1b428eaefbb98dfa35f33b8c6c273e115ea072ff4e1a75cab8c"
TIMING7 = "522a25eae7ace54befb17ee324fba80f6f9ffd318c3dc2fac002d3273f7d282a"


def export_sources(source, dest, extra_files=()):
    dest.mkdir(parents=True, exist_ok=False)
    patch = Path(__file__).with_name("ae2-preview8.patch").resolve()
    # Reproduce the Windows checkout used by the Linux server test. The
    # launcher identifies native sources by exact bytes, including newlines.
    files = ["src", "data", "assets", "Cargo.toml", "horizon-mod.toml", "LICENSE",
             "NOTICE", "COPYING.GPL-3.0", "COPYING.CC-BY-NC-SA-3.0"]
    archive = subprocess.check_output([
        "git", "-C", str(source), "-c", "core.autocrlf=true", "archive",
        "--format=zip", REV, *files, *extra_files])
    with zipfile.ZipFile(io.BytesIO(archive)) as package:
        package.extractall(dest)
    for line in patch.read_text(encoding="utf-8").splitlines():
        if line.startswith("+++ b/src/"):
            name = line[len("+++ b/"):]
            (dest / name).write_bytes(subprocess.check_output(
                ["git", "-C", str(source), "show", f"{REV}:{name}"]))
    subprocess.run(["git", "-c", "core.autocrlf=false", "apply", str(patch)],
                   cwd=dest, env=dict(os.environ, GIT_CEILING_DIRECTORIES=str(dest.parent)), check=True)


def stage(source, dest, timing=False, version="0.3.5-dev.5"):
    export_sources(source, dest)
    cargo = dest / "Cargo.toml"
    cargo.write_bytes(cargo.read_bytes().replace(b'"cdylib", ', b'') + b'\n')
    manifest = dest / "horizon-mod.toml"
    prefix = manifest.read_text(encoding="utf-8").split("[wasm]")[0]
    manifest.write_text(prefix + """[native]
game = "26.3"
horizon = "c666da0ce8ba97d5542e9d321d40f9df10455e29"
mixins = "4b21053b491513f3991272cca1898e39889de06c"
""", newline="\n", encoding="utf-8")

    verify(dest, EXPECTED)
    if timing:
        from ae2_timing_consumer import add_timing_consumer
        add_timing_consumer(dest, version)
        verify(dest, {"0.3.5-dev.5": TIMING, "0.3.5-dev.6": TIMING6, "0.3.5-dev.7": TIMING7, "0.3.5-dev.8": TIMING8, "0.3.5-dev.9": TIMING9, "0.3.5-dev.10": TIMING10}[version])


def verify(dest, expected):
    digest = hashlib.sha256()
    paths = {p.relative_to(dest).as_posix(): p for p in dest.rglob("*") if p.is_file()}
    for name, path in sorted(paths.items()):
        data = path.read_bytes()
        digest.update(name.encode())
        digest.update(len(data).to_bytes(8, "little"))
        digest.update(data)
    if digest.hexdigest() != expected:
        raise ValueError(f"Unexpected partner source digest {digest.hexdigest()}")
    print(f"Verified {len(paths)} AE2 files, launcher source digest {expected}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--foundry-timing", action="store_true",
                        help="add a QA-only consumer of the Foundry timing API")
    parser.add_argument("--foundry-version", choices=("0.3.5-dev.5", "0.3.5-dev.6", "0.3.5-dev.7", "0.3.5-dev.8", "0.3.5-dev.9", "0.3.5-dev.10"), default="0.3.5-dev.5")
    args = parser.parse_args()
    stage(args.source.resolve(), args.destination.resolve(), args.foundry_timing, args.foundry_version)
