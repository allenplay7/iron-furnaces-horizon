"""Pin AE2 to Foundry dev.11 and keep the JEI sidebar behind inventory tooltips."""
import argparse
import hashlib
import io
from pathlib import Path
from zipfile import ZipFile, ZipInfo

from check_native_build import package_source_digest
from package_stock_terminal import AE2, JEI, STOCK_ARCHIVE, VIEWER_ARCHIVE, replace

VERSION = "0.8.6-preview.8+foundry.11"
ARCHIVE = "24c97db2ab03c9e1e90c9401d9dec1193511e1464bad36ed2ccebe6c1f273ed0"
SOURCE = "a88958f3caf810429119dc4a9ce00b48b1792d3975a0d6d740e0fa25d308365c"


JEI_VERSION = "0.10.12+foundry.11"
JEI_ARCHIVE = "1b6839221481934f6ebde2eeb55f6e65d0f274cdc6e079aa8e20713d38bf5d58"
JEI_SOURCE = "d8fbcfd16f209056a27754b6c6f05dcf2eb95d91f51ed63c4d58387ab475848e"


def viewer(files):
    key = "horizon-mod.toml"
    files[key] = replace(files[key], JEI.encode(), JEI_VERSION.encode())
    files[key] = replace(files[key], b"for Foundry dev.6.", b"for Foundry dev.11.")
    files["NOTICE"] += b"\nLocal preview 11. Draw sidebars before the inventory tooltips. Keep JEI dialogs above the menu.\n"
    code = files["src/lib.rs"]
    code = replace(code, b"ScreenRenderPostEvent, ScreenView", b"ScreenRenderForegroundEvent, ScreenRenderPostEvent, ScreenView")
    files["src/lib.rs"] = replace(code, b"""    fn screen_render_post(&self, host: &dyn ClientHost, event: &mut ScreenRenderPostEvent<'_>) {
        if active(host, event.screen) {
            self.state().draw(host, event.screen, event.draw);
        }
    }""", b"""    fn screen_render_foreground(&self, host: &dyn ClientHost, event: &mut ScreenRenderForegroundEvent<'_>) {
        if active(host, event.screen) {
            let mut state = self.state();
            // Sidebars must stay below vanilla and modded inventory tooltips.
            if !state.recipes.is_open() && !state.config_open && state.guide.page.is_none() {
                state.draw(host, event.screen, event.draw);
            }
        }
    }

    fn screen_render_post(&self, host: &dyn ClientHost, event: &mut ScreenRenderPostEvent<'_>) {
        if active(host, event.screen) {
            let mut state = self.state();
            if state.recipes.is_open() || state.config_open || state.guide.page.is_some() {
                state.draw(host, event.screen, event.draw);
            }
        }
    }""")


def build(source, dest, *, jei=False):
    data = source.read_bytes()
    if hashlib.sha256(data).hexdigest() != (VIEWER_ARCHIVE if jei else STOCK_ARCHIVE):
        raise ValueError("Expected the exact partner +foundry.10.1 archive")
    with ZipFile(io.BytesIO(data)) as base:
        files = {key: base.read(key) for key in base.namelist()}
    if jei:
        viewer(files)
    else:
        for key in ("Cargo.toml", "Cargo.lock", "horizon-mod.toml"):
            files[key] = replace(files[key], AE2.encode(), VERSION.encode())
        key = "horizon-mod.toml"
        files[key] = replace(files[key], b"0.3.5-dev.10", b"0.3.5-dev.11", 2)
        files["NOTICE"] += b"\nLocal preview 11. The exact Foundry dependency is now 0.3.5-dev.11. No AE2 code changes.\n"
    with ZipFile(dest, "x") as z:
        for key, value in sorted(files.items()):
            entry = ZipInfo(key)
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            z.writestr(entry, value)
    digest = hashlib.sha256(dest.read_bytes()).hexdigest()
    identity = package_source_digest(dest)[1]
    print(dest.name, digest, identity)
    if (digest, identity) != ((JEI_ARCHIVE, JEI_SOURCE) if jei else (ARCHIVE, SOURCE)):
        raise ValueError("Unexpected partner package or source identity")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("previous", type=Path, help="directory with the two +foundry.10.1 packages")
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    args.destination.mkdir(parents=True, exist_ok=True)
    build(args.previous / f"ae2_horizon-{AE2}.hmod", args.destination / f"ae2_horizon-{VERSION}.hmod")
    build(args.previous / f"jei_hzn-{JEI}.hmod", args.destination / f"jei_hzn-{JEI_VERSION}.hmod", jei=True)
