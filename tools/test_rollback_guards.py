"""Exercise recovery refusal on independent copies of a generated migration fixture."""
import argparse
import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

from smoke import require
from test_foundry_rollback import run
from test_foundry_save_migration import BASELINES, digest, world_snapshot


def check(args):
    root = args.fixture.resolve(strict=True)
    record = json.loads((root / "results.json").read_bytes())
    version = record["old"]["version"]
    project = BASELINES[version][0]
    require(record["status"] == "passed" and record.get("original_config_sha256")
            and record.get("converted_config_sha256"), "Use a fresh completed migration")
    old = Path("old/server")
    new = Path("new/server")
    settings = old / "config" / (project + ".json")
    converted = new / "config/ironfurnaces_foundry.json"
    required = [Path("results.json"), Path("stopped-world.zip"), settings, converted]
    hashes = {name: digest(root / name) for name in required}
    snapshots = {side: world_snapshot(root / side / "world") for side in (old, new)}

    def region(side):
        region_files = [name for name in snapshots[side] if "/region/" in "/" + name
                        and name.endswith(".mca")]
        require(region_files, "No saved region")
        return side / "world" / region_files[0]

    cases = [(settings, "Original config changed"),
             (converted, "Converted config changed"),
             (Path("stopped-world.zip"), "Backup changed"),
             (region(old), "Original changed"),
             (region(new), "Converted save changed"),
             (Path("results.json"), "Missing migration-time configuration checksums")]
    failures = []
    for changed, expected in cases:
        with TemporaryDirectory() as directory:
            copy = Path(directory) / "fixture"
            for side in (old, new):
                shutil.copytree(root / side / "world", copy / side / "world")
            for name in required:
                (copy / name).parent.mkdir(exist_ok=True, parents=True)
                shutil.copyfile(root / name, copy / name)
            if changed == Path("results.json"):
                (copy / changed).write_text(json.dumps({k: v for k, v in record.items()
                                                        if k != "original_config_sha256"}))
            else:
                with (copy / changed).open("ab") as stream:
                    stream.write(b"test damage")
            out = Path(directory) / "recovery"
            # A failed guard must never get as far as constructing a server.
            with patch("test_foundry_rollback.Dedicated", side_effect=RuntimeError("Reached server setup")):
                try:
                    run(SimpleNamespace(**{**vars(args), "fixture": copy, "run_dir": out}))
                except AssertionError as error:
                    require(str(error) == expected, ("Unexpected refusal", changed, error))
                else:
                    raise AssertionError(("Accepted a damaged fixture", changed))
            require(not out.exists(), "Recovery folder created before validation")
            require(all(digest(root / name) == sha for name, sha in hashes.items()), "Fixture file changed")
            for side in (old, new):
                require(world_snapshot(root / side / "world") == snapshots[side], "Fixture world changed")
            failures.append(dict(file=changed.as_posix(), refusal=expected))
    return dict(status="passed", version=version, rejected=failures, original_files_unchanged=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("fixture", "old-engine", "old-resources", "old-package", "output"):
        parser.add_argument("--" + arg, type=Path, required=True)
    args = parser.parse_args()
    report = check(args)
    with args.output.open("x", encoding="utf-8") as stream:
        json.dump(report, stream, indent=2)
        stream.write("\n")
    print("All six damaged copies refused before server setup.")
