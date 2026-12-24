"""Exercise the PowerShell preflight on local pack copies. No game or saves required."""
import argparse
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from check_native_build import digest
from test_transfer_notice import check


def verify(previous, current, pages=None, swaps=None, names=None, reopen=None, depths=None, pack15=None, correction=None):
    check(previous, current)
    if pages:
        from test_page_package import check_pages
        check_pages(current, pages)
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
        exercise(second, build="11.1")
        if pages:
            third = root / "pages"
            with ZipFile(pages) as z:
                z.extractall(third)
            exercise(third, build="11.2")
            exercise(third, "Missing", "Extra", build="11.1")
            exercise(second, "Missing", "Extra")
        if swaps:
            fourth = root / "swaps"
            with ZipFile(swaps) as z:
                z.extractall(fourth)
            exercise(fourth, build="12")
            exercise(fourth, "Missing", "Extra", build="11.2")
            standalone = root / "swaps-alone"
            native12 = standalone / "horizon-native-mods"
            native12.mkdir(parents=True)
            furnace12, = (fourth / "horizon-native-mods").glob("iron*.hmod")
            shutil.copyfile(furnace12, native12 / furnace12.name)
            exercise(standalone, build="Standalone12")
            exercise(standalone, "Missing", "Extra", build="Standalone")
            (fourth / "horizon-native-mods" / furnace12.name).write_bytes(b"wrong version")
            exercise(fourth, "Different SHA-256", build="12")
        if names:
            latest = root / "names"
            with ZipFile(names) as z:
                z.extractall(latest)
            exercise(latest, build="13")
            exercise(latest, "Missing", "Extra", build="12")
            standalone = root / "names-alone"
            native13 = standalone / "horizon-native-mods"
            native13.mkdir(parents=True)
            furnace13, = (latest / "horizon-native-mods").glob("iron*.hmod")
            shutil.copyfile(furnace13, native13 / furnace13.name)
            exercise(standalone, build="Standalone13")
            exercise(standalone, "Missing", "Extra", build="Standalone12")
            furnace13.write_bytes(b"wrong version")
            exercise(latest, "Different SHA-256", build="13")
        if reopen:
            latest = root / "reopen"
            with ZipFile(reopen) as z:
                z.extractall(latest)
            exercise(latest)
            exercise(latest, "Missing", "Extra", build="13")
            standalone = root / "reopen-alone"
            native14 = standalone / "horizon-native-mods"
            native14.mkdir(parents=True)
            furnace14, = (latest / "horizon-native-mods").glob("iron*.hmod")
            shutil.copyfile(furnace14, native14 / furnace14.name)
            exercise(standalone, build="Standalone14")
            exercise(standalone, "Missing", "Extra", build="Standalone13")
            furnace14.write_bytes(b"wrong version")
            exercise(latest, "Different SHA-256")
        if depths:
            from package_depths_pack import PROVIDER
            from package_depths import ARCHIVE
            optional = root / "depths"
            with ZipFile(depths) as z:
                z.extractall(optional)
            exercise(optional, build="14Depths")
            exercise(optional, "Extra")
            content = optional / "horizon-mods"
            (content / ARCHIVE).write_bytes(b"changed")
            exercise(optional, "Different SHA-256", build="14Depths")
            (content / ARCHIVE).unlink()
            exercise(optional, "Missing", build="14Depths")
            (content / PROVIDER).unlink()
            exercise(optional)
        if pack15:
            from package_pack15 import PACKS
            from trio15_pins import ZIP_DIGESTS
            for count, label in ((3, "Native15"), (5, "15"), (7, "15Depths")):
                source = pack15 / PACKS[count]
                assert digest(source) == ZIP_DIGESTS[count], source
                folder = root / (label + " [fresh]")
                with ZipFile(source) as z:
                    z.extractall(folder)
                exercise(folder, build=label)
                exercise(folder, "Missing", "Extra", build="14Depths")
                furnace, = (folder / "horizon-native-mods").glob("iron*.hmod")
                if count == 3:
                    isolated = root / "single15"
                    target = isolated / "horizon-native-mods"
                    target.mkdir(parents=True)
                    shutil.copyfile(furnace, target / furnace.name)
                    exercise(isolated, build="Standalone15")
                    exercise(isolated, "Missing", build="Native15")
                if count == 7:
                    exercise(folder, "Extra", build="15")
                furnace.write_bytes(b"changed")
                exercise(folder, "Different SHA-256", build=label)
        if correction:
            from trio15_pins import GUIDE_PACK
            assert digest(correction) == GUIDE_PACK
            folder = root / "guide [test]"
            with ZipFile(correction) as z:
                z.extractall(folder)
            exercise(folder, build="15.1Depths")
            exercise(folder, "Missing", "Extra", build="15Depths")
            viewer, = (folder / "horizon-native-mods").glob("jei*.hmod")
            viewer.write_bytes(b"wrong viewer")
            exercise(folder, "Different SHA-256", build="15.1Depths")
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
        exercise(second, "Extra", build="11.1")
        (second / native / prior.name).unlink()
        (second / "horizon-mods/jade_horizon.hmod").write_bytes(b"wrong package")
        exercise(second, "Different SHA-256", build="11.1")
        (second / "horizon-mods/vastores.hmod").rename(second / native / "vastores.hmod")
        exercise(second, "Different SHA-256", "Missing", "Extra", build="11.1")
        print(f"All {(11 if pages else 8) + (5 if swaps else 0) + (5 if names else 0) + (5 if reopen else 0) + (5 if depths else 0) + (12 if pack15 else 0) + (3 if correction else 0)} install checks passed without modifying the fixtures.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("previous", type=Path)
    parser.add_argument("current", type=Path)
    parser.add_argument("--pages", type=Path)
    parser.add_argument("--swaps", type=Path)
    parser.add_argument("--names", type=Path)
    parser.add_argument("--reopen", type=Path)
    parser.add_argument("--depths", type=Path)
    parser.add_argument("--pack15", type=Path, help="directory with all three pack 15 ZIPs")
    parser.add_argument("--correction", type=Path, help="seven-mod 15.1 ZIP")
    args = parser.parse_args()
    verify(args.previous, args.current, args.pages, args.swaps, args.names, args.reopen, args.depths, args.pack15, args.correction)
