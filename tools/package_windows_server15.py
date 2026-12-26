"""Make a deterministic, source-only Windows server utility for Python 3.11+."""
from pathlib import Path
import argparse
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo


def package(output, *, depths=False, dev16=False, dev17=False):
    if sum((depths, dev16, dev17)) > 1:
        raise ValueError("Select only one server profile")
    here = Path(__file__).resolve().parent
    modules = ["windows_server15.py", "trio15_pins.py", "check_server_runtime.py",
               "check_native_build.py", "smoke.py"]
    main = "windows_depths15" if depths else "windows_server15"
    if depths:
        modules.append("windows_depths15.py")
    data = {"__main__.py": f'import runpy\nrunpy.run_module("{main}", run_name="__main__")\n'.encode()}
    for name in modules:
        data[name] = (here / name).read_bytes().replace(b"\r\n", b"\n")
    # Ship one immutable profile. A standalone archive cannot select the wrong SDK at run time.
    pins = ("windows_server17_pins.py" if dev17 else
            "windows_server16_pins.py" if dev16 else "windows_server_pins.py")
    data["windows_server_pins.py"] = (here / pins).read_bytes().replace(b"\r\n", b"\n")
    if dev16 or dev17:
        del data["trio15_pins.py"]
    for name in ("LICENSE", "NOTICE", "MODIFICATIONS.md"):
        data[name] = (here.parent / name).read_bytes().replace(b"\r\n", b"\n")
    with ZipFile(output, "x") as z:
        for name, content in sorted(data.items()):
            entry = ZipInfo(name)
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            # Avoid zlib version differences for new portable tools.
            if depths or dev16 or dev17:
                z.writestr(entry, content)
            else:
                z.writestr(entry, content, compress_type=ZIP_DEFLATED, compresslevel=9)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    profile = parser.add_mutually_exclusive_group()
    profile.add_argument("--dev17", action="store_true", help="Build the standalone dev.17 tool")
    profile.add_argument("--dev16", action="store_true", help="Build the standalone dev.16 tool")
    profile.add_argument("--depths", action="store_true", help="Build the seven-mod 15.1 tool")
    args = parser.parse_args()
    package(args.output, depths=args.depths, dev16=args.dev16, dev17=args.dev17)
