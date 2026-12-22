"""Compile the pinned JEI sidebar logic with a recording, fixed-width drawing context."""
from argparse import ArgumentParser
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from check_native_build import digest
from package_page_controls import ARCHIVE


def function(source, signature):
    """The selected top-level functions end at an unindented closing brace."""
    start = source.index(signature)
    return source[start:source.index("\n}", start) + 2]


def run(archive, rustc):
    if digest(archive) != ARCHIVE:
        raise ValueError("Expected the exact JEI +foundry.11.2 archive")
    with ZipFile(archive) as files:
        render, model, ui = (files.read(f"src/{name}.rs").decode()
                             for name in ("render", "model", "ui"))
    constants = [line for line in render.splitlines()
                 if line.startswith(("const CELL:", "const MARGIN:", "const ROW:", "const WHITE:"))]
    source = "\n".join([
        *constants, "mod model { use super::Rect;",
        function(model, "pub fn inside("), function(model, "pub fn pages("), "}",
        function(ui, "pub(crate) fn in_rect("), function(ui, "pub(crate) fn hit("),
        function(render, "fn center("), function(render, "fn text_center("),
        function(render, "fn button("), function(render, "fn page_row("),
        render[render.index("struct Grid {"):render.index("    fn draw_background(")], "}",
        Path(__file__).with_name("jei_page_probe.rs").read_text(encoding="utf-8"),
    ])
    with TemporaryDirectory() as temp:
        folder = Path(temp)
        code = folder / "sidebar.rs"
        code.write_text(source, encoding="utf-8")
        binary = folder / ("sidebar-test.exe" if os.name == "nt" else "sidebar-test")
        subprocess.run([rustc, "--edition=2024", "--test", code, "-o", binary], check=True)
        subprocess.run([binary], check=True)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--rustc", default="rustc")
    args = parser.parse_args()
    run(args.archive, args.rustc)
