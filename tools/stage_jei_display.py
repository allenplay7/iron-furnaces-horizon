# SPDX-License-Identifier: MIT
"""Build a separate JEI viewer from the verified guide and fuel-sync preview."""
import argparse
import hashlib
from pathlib import Path
import zipfile

BASE = "14d157958d26f1274f3d739b801bacc66bbdca804bc8e7ac8ca7d9ea992ab2da"
VERSION = "0.10.12+foundry.6"


def update(data, before, after):
    if data.count(before) != 1:
        raise ValueError("Unexpected JEI implementation")
    return data.replace(before, after)


def render(source):
    # The recipe category covers multiple tiers with different durations.
    # Give the recipe's unscaled time and preserve fractional seconds.
    source = update(source, "                model::cooking_time(false, recipe.ticks)", """                let foundry = matches!(category, Category::Machine(index)
                    if catalog.machines.get(index).is_some_and(|m| matches!(m.id.as_str(),
                        "ironfurnaces:smelting" | "ironfurnaces:smoking" | "ironfurnaces:blasting")));
                if foundry {
                    let ticks = recipe.ticks;
                    if ticks % 20 == 0 {
                        format!("Base {}s", ticks / 20)
                    } else {
                        format!("Base {}.{:02}s", ticks / 20, (ticks % 20) * 5)
                    }
                } else {
                    model::cooking_time(false, recipe.ticks)
                }""")
    # AE2 draws a 195-unit terminal and left controls over a vanilla menu.
    # Reserve space before Grid::new computes both the visuals and hitboxes.
    return update(source, "        let right = left + width;", """        let terminal = matches!(screen.menu, Some("ae2:crafting_terminal"
            | "ae2:crafting_terminal_compact" | "ae2:crafting_terminal_tall"
            | "ae2:pattern_encoding_terminal" | "ae2:pattern_encoding_terminal_compact"
            | "ae2:pattern_encoding_terminal_tall"))
            || (matches!(screen.menu, Some("minecraft:generic_9x3" | "minecraft:generic_9x6"))
                && screen.title.is_some_and(|title| matches!(&title.content,
                    mod_api::text::TextContent::Translatable { key, .. } if key == "block.ae2.terminal")));
        let right = left + if terminal { width.max(195.0) } else { width };
        let left = if terminal { (left - 20.0).max(0.0) } else { left };""")


def build(archive, folder):
    if hashlib.sha256(archive.read_bytes()).hexdigest() != BASE:
        raise ValueError("Expected the unmodified JEI 0.10.12+foundry.5.2 local preview")
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / f"jei_hzn-{VERSION}.hmod"
    with zipfile.ZipFile(archive) as base, zipfile.ZipFile(target, "x") as out:
        for entry in base.infolist():
            content = base.read(entry)
            if entry.filename == "src/render.rs":
                content = render(content.decode("utf-8")).encode("utf-8")
            elif entry.filename == "horizon-mod.toml":
                content = update(content, b'0.10.12+foundry.5.2', VERSION.encode())
                content = content.replace(b"Foundry dev.5", b"Foundry dev.6")
            elif entry.filename == "NOTICE":
                content += (b"December 23, 2026. Foundry dev.6 preview. Label base recipe duration "
                            b"and keep JEI controls clear of AE2 terminals.\n")
            out.writestr(entry, content)
    print(target.name, hashlib.sha256(target.read_bytes()).hexdigest())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    build(args.base, args.output)
