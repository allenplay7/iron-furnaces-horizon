"""Rebuild two optional previews with server-owned AE2 terminal stock."""
import argparse
import hashlib
import io
from pathlib import Path
import zipfile

from check_native_build import package_source_digest
from package_ae2_timing import ARCHIVE_SHA, VERSION

JEI_SHA = "18fc8ef122e4ea077e44ab7852a6f0d78a23d1a935403e9388940fcce2a54e28"
AE2 = "0.8.6-preview.8+foundry.10.1"
JEI = "0.10.12+foundry.10.1"


STOCK_ARCHIVE = "fde513f7062dde22ea78da59cd03ca8d7b65e2b1d06a01248168866d57e3f2be"
VIEWER_ARCHIVE = "8f567ae9884cb189cdc9073da1c2f894baf249bdf7a48f59fe7ed96db0328404"


def replace(text, before, after, count=1):
    if text.count(before) != count:
        raise ValueError("Unexpected source near " + before[:90])
    return text.replace(before, after)


def stock(files):
    for key in ("Cargo.toml", "Cargo.lock", "horizon-mod.toml"):
        files[key] = replace(files[key], VERSION.encode(), AE2.encode())
    files["NOTICE"] += (b"\nFoundry local preview 10.1. Added separate storage terminal menus for "
                        b"server-authoritative stock updates. Normal chests are unchanged.\n")
    files["src/stock_menu.rs"] = Path(__file__).with_name("ae2_stock_menu.rs").read_text(
        encoding="utf8").encode()
    for suffix, slots in (("", 54), ("_compact", 27)):
        files[f"data/ae2/horizon/menu/stock_terminal{suffix}.json"] = (
            '{"slots": %d, "data_slots": 0}\n' % slots).encode()
    lib = files["src/lib.rs"].decode().replace("\r\n", "\n")
    lib = replace(lib, "mod terminal;", "mod stock_menu;\nmod terminal;")
    lib = replace(lib, "        let terminal = registrar.block_key(terminal::BLOCK);",
                  "        stock_menu::register(registrar);\n        let terminal = registrar.block_key(terminal::BLOCK);")
    files["src/lib.rs"] = lib.encode()
    terminal = files["src/terminal.rs"].decode().replace("\r\n", "\n")
    terminal = replace(terminal, "Query, ROWS, SLOTS", "Query, SLOTS")
    terminal = replace(terminal,
        "            host.open_menu(click.player, if compact { 3 } else { ROWS }, Text::translate(TITLE, Vec::new()), view, MenuReplace::CloseFirst).ok()??",
        """            let id = crate::stock_menu::id(compact);
            let key = host.menu_keys().into_iter().find(|&key| key.id(host) == id)?;
            let window = player.open_mod_menu(host, key, Text::translate(TITLE, Vec::new()),
                Vec::new(), Some(click.pos), MenuReplace::CloseFirst).ok()??;
            host.menu_set_items(click.player, window, view).ok()?;
            window""")
    terminal = replace(terminal,
        "                let Ok(Some(window)) = host.open_menu(uuid, if query.compact { 3 } else { ROWS }, Text::translate(TITLE, Vec::new()), items.clone(), MenuReplace::InPlace) else { return; };",
        """                let id = crate::stock_menu::id(query.compact);
                let Some(key) = host.menu_keys().into_iter().find(|&key| key.id(host) == id) else { return; };
                let Ok(Some(window)) = player.open_mod_menu(host, key, Text::translate(TITLE, Vec::new()),
                    Vec::new(), Some(session.terminal), MenuReplace::InPlace) else { return; };""")
    files["src/terminal.rs"] = terminal.encode()
    ui = files["src/terminal_ui.rs"].decode().replace("\r\n", "\n")
    ui = replace(ui, "use mod_api::text::TextContent;", "use crate::stock_menu;")
    ui = replace(ui, '''matches!(screen.menu, Some("minecraft:generic_9x6" | "minecraft:generic_9x3"))
        && screen.title.is_some_and(|title| matches!(&title.content, TextContent::Translatable { key, .. } if key == TITLE))''',
        "matches!(screen.menu, Some(stock_menu::STANDARD | stock_menu::COMPACT))")
    ui = replace(ui, '"minecraft:generic_9x3"', 'stock_menu::COMPACT', count=2)
    ui = replace(ui, "        let fraction = if last_row == 0 {", """        if !crafting && !pattern {
            draw.text(&translated(host, TITLE, "ME Terminal"), [x + 8.0, y + 6.0], INK, false);
            draw.text(&translated(host, "container.inventory", "Inventory"), [x + 8.0, y + screen.rect[3] - 96.0], INK, false);
        }
        let fraction = if last_row == 0 {""")
    files["src/terminal_ui.rs"] = ui.encode()


def viewer(files):
    files["horizon-mod.toml"] = replace(files["horizon-mod.toml"], b"0.10.12+foundry.6", JEI.encode())
    files["NOTICE"] += b"\nFoundry local preview 10.1. Respect both AE2 stock terminal menu sizes.\n"
    files["src/render.rs"] = replace(files["src/render.rs"], b'let terminal = matches!(screen.menu, Some("ae2:crafting_terminal"',
        b'let terminal = matches!(screen.menu, Some("ae2:stock_terminal" | "ae2:stock_terminal_compact"\n            | "ae2:crafting_terminal"')


def build(source, expected, dest, update):
    raw = source.read_bytes()
    if hashlib.sha256(raw).hexdigest() != expected:
        raise ValueError("Unexpected input " + source.name)
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        files = {key: z.read(key) for key in z.namelist()}
    update(files)
    dest.parent.mkdir(exist_ok=True, parents=True)
    with zipfile.ZipFile(dest, "x") as z:
        for key, data in sorted(files.items()):
            entry = zipfile.ZipInfo(key)
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            z.writestr(entry, data)
    expected_out = STOCK_ARCHIVE if update is stock else VIEWER_ARCHIVE
    if hashlib.sha256(dest.read_bytes()).hexdigest() != expected_out:
        raise ValueError("Stock menu archive drift")
    print(dest.name, hashlib.sha256(dest.read_bytes()).hexdigest(), package_source_digest(dest)[1])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    build(args.base / f"ae2_horizon-{VERSION}.hmod", ARCHIVE_SHA, args.out / f"ae2_horizon-{AE2}.hmod", stock)
    build(args.base / "jei_hzn-0.10.12+foundry.6.hmod", JEI_SHA, args.out / f"jei_hzn-{JEI}.hmod", viewer)
