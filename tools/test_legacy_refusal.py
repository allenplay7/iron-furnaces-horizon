"""Negative controls for Foundry's opt-in project-ID migration rehearsal."""
import argparse
import gzip
import json
from pathlib import Path
import shutil
import subprocess
from types import SimpleNamespace

from smoke import require
from test_dedicated import Dedicated
from test_foundry_save_migration import digest, world_snapshot


def run(args):
    root = args.fixture.resolve()
    receipt = json.loads((root / "results.json").read_text())
    require(receipt.get("original_sdk") and receipt.get("exact_old_release") is False,
            "Provide a stopped synthetic legacy rehearsal directory")
    original = root / "old/server/world"
    before = world_snapshot(original)
    args.run_dir.mkdir(parents=True, exist_ok=False)
    code = b"\x08\x00\x05ModId\x00\x0cironfurnaces\x08\x00\x0aModVersion\x00\x050.3.2\x00"
    prefix = b"\x09\x00\x0eLoadingModList\x0a\x00\x00\x00"
    single = prefix + b"\x01" + code
    other = code.replace(b"ironfurnaces", b"othermodtest")
    cases = (
        ("ordinary_build_declines_legacy_id", args.ordinary, single, "ironfurnaces"),
        ("bridge_declines_other_version", args.bridge, single.replace(b"0.3.2", b"0.3.1"), "ironfurnaces"),
        ("bridge_declines_other_id", args.bridge, prefix + b"\x01" + other, "othermodtest"),
        ("bridge_declines_extra_missing_mod", args.bridge, prefix + b"\x02" + code + other, "othermodtest"),
    )
    checked = []
    for name, engine, replacement, missing in cases:
        s = Dedicated(SimpleNamespace(engine=engine.resolve(), resources=args.resources.resolve(),
                                      run_dir=args.run_dir / name))
        copied = s.world / "world"
        shutil.copytree(original, copied)
        path = copied / "level.dat"
        raw = gzip.decompress(path.read_bytes())
        require(raw.count(single) == 1, "Unexpected fixture mod record")
        if replacement != single:
            path.write_bytes(gzip.compress(raw.replace(single, replacement), mtime=0))
        saved = digest(path)
        cmd = s.server_command()
        p = subprocess.run(cmd, cwd=s.world, env=s.env, input="stop\n",
                           capture_output=True, text=True, timeout=150)
        log = p.stdout + p.stderr
        (s.root / "refusal.log").write_text(log, encoding="utf-8")
        require(p.returncode == 2 and "Mods are missing" in log and missing in log
                and "The world was not opened" in log and "Done (" not in log, log[-700:])
        require(digest(path) == saved, "Refused world metadata changed")
        checked.append(name)
    require(world_snapshot(original) == before, "Original fixture changed")
    result = dict(status="passed", checks=checked, original_unchanged=True,
                  ordinary_sha256=digest(args.ordinary), bridge_sha256=digest(args.bridge))
    (args.run_dir / "results.json").write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("fixture", "ordinary", "bridge", "resources", "run-dir"):
        parser.add_argument("--" + key, required=True, type=Path)
    parser.add_argument("--accept-eula", action="store_true", required=True)
    run(parser.parse_args())
