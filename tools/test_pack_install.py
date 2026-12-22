"""Exercise the PowerShell preflight on local pack copies. No game or saves required."""
import argparse
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from check_native_build import digest
from test_transfer_notice import check


def verify(previous, current):
    check(previous, current)
    script = Path(__file__).with_name("check_pack_install.ps1").resolve()
    shell = shutil.which("pwsh") or shutil.which("powershell")
    if not shell:
        raise RuntimeError("PowerShell required for the install check")

    def exercise(root, *messages, build=None):
        def snapshot():
            return {file.relative_to(root): digest(file) for file in root.rglob("*") if file.is_file()}
        args = [shell, "-NoProfile", "-NonInteractive", "-File", str(script), "-Instance", str(root)]
        if build:
            args.extend(["-Build", build])
        initial = snapshot()
        proc = subprocess.run(args, capture_output=True, text=True, errors="replace", timeout=30)
        assert snapshot() == initial, "The checker changed files"
        if messages:
            assert proc.returncode != 0 and all(m in proc.stderr for m in messages), proc.stderr
        else:
            assert proc.returncode == 0 and "archives match" in proc.stdout, (proc.stdout, proc.stderr)

    with TemporaryDirectory(prefix="foundry-") as temp:
        root = Path(temp)
        first, second = root / "old", root / "new [test]"
        for package, folder in ((previous, first), (current, second)):
            with ZipFile(package) as z:
                z.extractall(folder)
        exercise(first, build="11")
        exercise(second)
        exercise(first, "Missing", "Extra")
        native = "horizon-native-mods"
        furnace, = (second / native).glob("iron*.hmod")
        single = root / "single"
        (single / native).mkdir(parents=True)
        shutil.copyfile(furnace, single / native / furnace.name)
        exercise(single, build="Standalone")
        exercise(single, "Missing")
        prior, = (first / native).glob("jei*.hmod")
        shutil.copyfile(prior, second / native / prior.name)
        exercise(second, "Extra")
        (second / native / prior.name).unlink()
        (second / "horizon-mods/jade_horizon.hmod").write_bytes(b"wrong package")
        exercise(second, "Different SHA-256")
        (second / "horizon-mods/vastores.hmod").rename(second / native / "vastores.hmod")
        exercise(second, "Different SHA-256", "Missing", "Extra")
        print("All eight install checks passed without modifying the fixtures.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("previous", type=Path)
    parser.add_argument("current", type=Path)
    args = parser.parse_args()
    verify(args.previous, args.current)
