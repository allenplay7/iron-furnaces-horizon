"""Make a deterministic, source-only Windows server utility for Python 3.11+."""
from pathlib import Path
import sys
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo


def package(output):
    here = Path(__file__).resolve().parent
    modules = ["windows_server15.py", "build_launcher_client.py", "check_server_runtime.py",
               "check_native_build.py", "smoke.py"]
    data = {"__main__.py": b'import runpy\nrunpy.run_module("windows_server15", run_name="__main__")\n'}
    for name in modules:
        data[name] = (here / name).read_bytes().replace(b"\r\n", b"\n")
    for name in ("LICENSE", "NOTICE", "MODIFICATIONS.md"):
        data[name] = (here.parent / name).read_bytes().replace(b"\r\n", b"\n")
    with ZipFile(output, "x") as z:
        for name, content in sorted(data.items()):
            entry = ZipInfo(name)
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            z.writestr(entry, content, compress_type=ZIP_DEFLATED, compresslevel=9)


if __name__ == "__main__":
    package(Path(sys.argv[1]))
