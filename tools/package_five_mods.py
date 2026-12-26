"""Assemble the five tested archives without changing any embedded license or content."""
import argparse
import hashlib
from pathlib import Path
import tomllib
from zipfile import ZipFile, ZipInfo

from package_ae2_reopen import ARCHIVE as AE2_REOPEN
from check_ui_delta import REOPEN as FOUNDRY_REOPEN
from package_ae2_names import ARCHIVE as AE2_NAMES
from check_ui_delta import NAMES as FOUNDRY_NAMES
from package_ae2_swaps import ARCHIVE as AE2_SWAPS
from check_ui_delta import SWAPS as FOUNDRY_SWAPS
from package_ae2_timing import ARCHIVE_SHA
from test_ae2_processing_return import FOUNDRY_SHA
from package_stock_terminal import JEI_SHA, STOCK_ARCHIVE, VIEWER_ARCHIVE
from package_ae2_hints import ARCHIVE as AE2_HINTS, JEI_ARCHIVE as JEI_HINTS
from package_page_controls import ARCHIVE as JEI_PAGES
from package_transfer_notice import ARCHIVE as JEI_NOTICE
from check_ui_delta import HINTS as FOUNDRY_HINTS
from test_combined_partners import HINTS, NOTICE_PAIR, PAGES, SWAPS, NAMES, REOPEN, STOCK, TIMING, partners

NATIVE = dict(ironfurnaces_foundry=FOUNDRY_SHA, ae2_horizon=ARCHIVE_SHA, jei_hzn=JEI_SHA)


def build(archives, partners_dir, output, *, stock=False, hints=False, notice=False, pages=False,
          swaps=False, names=False, reopen=False):
    if sum((stock, hints, notice, pages, swaps, names, reopen)) > 1:
        raise ValueError("Choose one pack version")
    sources = STOCK if stock else TIMING
    native = dict(NATIVE, ae2_horizon=STOCK_ARCHIVE, jei_hzn=VIEWER_ARCHIVE) if stock else NATIVE
    if hints or notice or pages:
        sources = PAGES if pages else NOTICE_PAIR if notice else HINTS
        native = dict(ironfurnaces_foundry=FOUNDRY_HINTS, ae2_horizon=AE2_HINTS,
                      jei_hzn=JEI_PAGES if pages else JEI_NOTICE if notice else JEI_HINTS)
    if swaps:
        sources = SWAPS
        native = dict(ironfurnaces_foundry=FOUNDRY_SWAPS, ae2_horizon=AE2_SWAPS, jei_hzn=JEI_PAGES)
    if names:
        sources = NAMES
        native = dict(ironfurnaces_foundry=FOUNDRY_NAMES, ae2_horizon=AE2_NAMES, jei_hzn=JEI_PAGES)
    if reopen:
        sources = REOPEN
        native = dict(ironfurnaces_foundry=FOUNDRY_REOPEN, ae2_horizon=AE2_REOPEN, jei_hzn=JEI_PAGES)
    files = {}
    for name, (version, _) in sources.items():
        path = archives / f"{name}-{version}.hmod"
        files["horizon-native-mods/" + path.name] = (path, name, version, native[name])
    for name, version, sha in partners(sources):
        path = partners_dir / (name + ".hmod")
        files["horizon-mods/" + path.name] = (path, name, version, sha)
    payload = {}
    for dest, (path, name, version, sha) in sorted(files.items()):
        data = path.read_bytes()
        if hashlib.sha256(data).hexdigest() != sha:
            raise ValueError("Wrong archive for " + name)
        with ZipFile(path) as package:
            info = tomllib.loads(package.read("horizon-mod.toml").decode())
            if (info["id"], info["version"]) != (name, version) or package.testzip():
                raise ValueError("Invalid package " + name)
            if not package.read("LICENSE"):
                raise ValueError("Missing license for " + name)
        payload[dest] = data
    guide = Path(__file__).resolve().parents[1] / "docs/FOUNDRY-FIVE-MODS.md"
    readme = guide.read_text(encoding="utf-8")
    if stock:
        for name in ("ae2_horizon", "jei_hzn"):
            readme = readme.replace(TIMING[name][0], STOCK[name][0])
        readme += "\n" + guide.with_name("FOUNDRY-STOCK-MENU.md").read_text(encoding="utf-8")
    if hints or notice or pages:
        for name in TIMING:
            readme = readme.replace(TIMING[name][0], sources[name][0])
        readme += "\n" + guide.with_name("FOUNDRY-PACK11.md").read_text(encoding="utf-8")
        if notice or pages:
            readme = readme.replace("## Five-mod preview 11\n", "## Five-mod preview 11.1\n")
            readme = readme.replace("JEI +foundry.11 draws", "JEI +foundry.11.1 draws")
            readme += ("\n### Sending a recipe to a factory\n\n"
                       "Click + to request an ingredient. Shift-click + to fill a compatible lane. "
                       "The short Transfer requested message confirms the click. Check the slots for "
                       "the server result. A full factory or incompatible stack can prevent a move. "
                       "Keep the same builds on both sides.\n")
        if pages:
            readme = readme.replace("preview 11.1", "preview 11.2")
            readme = readme.replace("JEI +foundry.11.1 draws", "JEI +foundry.11.2 draws")
            readme += ("\n### Browsing narrow panels\n\n"
                       "The page counter now fits between narrower arrow buttons. Very narrow "
                       "panels show just the current page or the arrows alone.\n")
    if swaps or names or reopen:
        for name in TIMING:
            readme = readme.replace(TIMING[name][0], sources[name][0])
        readme += "\n" + guide.with_name(f"FOUNDRY-PACK{14 if reopen else 13 if names else 12}.md").read_text(encoding="utf-8")
    payload["README.md"] = readme.encode()
    payload["SHA256SUMS.txt"] = "".join(
        f"{hashlib.sha256(data).hexdigest()}  {dest}\n" for dest, data in payload.items()
    ).encode()
    with ZipFile(output, "x") as bundle:
        for name, data in payload.items():
            entry = ZipInfo(name)
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            bundle.writestr(entry, data)
    print(output.name, hashlib.sha256(output.read_bytes()).hexdigest())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archives", type=Path, help="directory with three versioned native preview archives")
    parser.add_argument("partners", type=Path, help="directory with jade_horizon.hmod and vastores.hmod")
    parser.add_argument("output", type=Path, help="new zip file")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--reopen", action="store_true", help="build pack 14 with the menu fix")
    group.add_argument("--names", action="store_true", help="build pack 13 with custom furnace titles")
    group.add_argument("--swaps", action="store_true", help="build pack 12 with Creative augment replacement")
    group.add_argument("--hints", action="store_true", help="use the dev.11 inventory preview")
    group.add_argument("--pages", action="store_true", help="use pack 11.2 with narrow JEI page controls")
    group.add_argument("--notice", action="store_true", help="use pack 11.1 with compact JEI transfer notices")
    group.add_argument("--stock", action="store_true", help="use the paired stock terminal previews")
    args = parser.parse_args()
    build(args.archives, args.partners, args.output, stock=args.stock, hints=args.hints, notice=args.notice, pages=args.pages,
          swaps=args.swaps, names=args.names, reopen=args.reopen)
