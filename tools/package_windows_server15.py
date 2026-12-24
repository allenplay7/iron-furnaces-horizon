"""Make a deterministic, source-only Windows server utility for Python 3.11+."""
from pathlib import Path
import argparse
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo


def package(output, *, depths=False):
    here = Path(__file__).resolve().parent
    modules = ["windows_server15.py", "build_launcher_client.py", "check_server_runtime.py",
               "check_native_build.py", "smoke.py"]
    main = "windows_depths15" if depths else "windows_server15"
    if depths:
        modules.extend(["windows_depths15.py", "trio15_pins.py"])
    data = {"__main__.py": f'import runpy\nrunpy.run_module("{main}", run_name="__main__")\n'.encode()}
    for name in modules:
        data[name] = (here / name).read_bytes().replace(b"\r\n", b"\n")
    for name in ("LICENSE", "NOTICE", "MODIFICATIONS.md"):
        data[name] = (here.parent / name).read_bytes().replace(b"\r\n", b"\n")
    with ZipFile(output, "x") as z:
        for name, content in sorted(data.items()):
            entry = ZipInfo(name)
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            # Keep the original standalone archive stable. Store the pack utility
            # uncompressed so zlib and zlib-ng produce byte-identical downloads.
            if depths:
                z.writestr(entry, content)
            else:
                z.writestr(entry, content, compress_type=ZIP_DEFLATED, compresslevel=9)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--depths", action="store_true", help="Build the seven-mod 15.1 tool")
    args = parser.parse_args()
    package(args.output, depths=args.depths)
