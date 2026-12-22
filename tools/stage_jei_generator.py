"""Extend a disposable, retargeted JEI 0.10.12 checkout with generator pages."""
import argparse
import hashlib
import io
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path
import tomllib


def apply(root):
    manifest = tomllib.loads((root / "horizon-mod.toml").read_text(encoding="utf-8"))
    if (manifest["id"], manifest["version"], manifest["native"]["horizon"]) != (
        "jei_hzn", "0.10.12", "c666da0ce8ba97d5542e9d321d40f9df10455e29"
    ):
        raise ValueError("Use the retargeted Hippeds JEI 0.10.12 source")
    src = root / "src"
    catalog = (src / "catalog.rs").read_text(encoding="utf-8")
    render = (src / "render.rs").read_text(encoding="utf-8")
    model = (src / "model.rs").read_text(encoding="utf-8")
    if "generator_fe:" in model:
        raise ValueError("Already adapted")

    def edit(text, old, new):
        if text.count(old) != 1:
            raise ValueError(f"Unexpected upstream source at {old}")
        return text.replace(old, new)

    catalog = edit(catalog, "let machines = crate::plugins::machines();",
                   "let mut machines = crate::plugins::machines();")
    anchor = "        catalog.synthetic(host, &mut recipes);"
    catalog = edit(catalog, anchor, anchor + """
        foundry_fuels(host, &catalog, &mut machines, &mut recipes);""")
    catalog += "\n" + Path(__file__).with_name("jei_generator.rs").read_text(encoding="utf-8")
    model = edit(model, "pub struct Recipe {", """pub struct Recipe {
    /// Total per fuel use, ordered by default, speed and fuel efficiency.
    pub generator_fe: Option<[u32; 3]>,""")
    render = edit(render, "let body_w = match category {", """let body_w = match category {
            _ if recipe.generator_fe.is_some() => 142.0,""")
    anchor = "        if category == Category::Brewing {"
    render = edit(render, anchor, """        if let Some([normal, speed, fuel]) = recipe.generator_fe {
            let rect = [body[0] + 6.0, body[1] + 11.0, CELL, CELL];
            let _ = icon(draw, "slot", [18.0, 18.0], rect);
            draw_item(draw, mouse, catalog, rect, recipe.inputs[0][0], hits);
            for (offset, label, amount, color) in [
                (5.0, "Base", normal, 0xff1e_4f43),
                (16.0, "Speed", speed, 0xff35_4561),
                (27.0, "Fuel", fuel, 0xff35_4561),
            ] {
                let at = [body[0] + 29.0, body[1] + offset];
                draw.text(label, at, color, false);
                draw.text(&format!("{amount} FE"), [at[0] + 32.0, at[1]], color, false);
            }
            continue;
        }
""" + anchor)
    # Only an already instrumented CI tree emits hitbox receipts.
    marker = '                    Target::Transfer(index) => {\n                        let Some(recipe) = catalog.index.recipes.get(index) else { continue };'
    if "Foundry CI observation only" in render:
        render = edit(render, marker, """                    Target::Body(index) => {
                        let Some(recipe) = catalog.index.recipes.get(index) else { continue };
                        let Some([a, b, c]) = recipe.generator_fe else { continue };
                        ("energy", format!("{}={a},{b},{c}", recipe.id))
                    }
""" + marker)
    for name, data in (("model", model), ("catalog", catalog), ("render", render)):
        (src / (name + ".rs")).write_text(data, encoding="utf-8", newline="\n")


def sync_fuels(dest):
    # The single-player window also reads the client recipe table. Explicitly
    # request the mod-owned type on join and reload, alongside JEI's machines.
    lib = dest / "src/lib.rs"
    code = lib.read_text(encoding="utf-8")
    anchor = "        for kind in vanilla.chain(machines) {"
    if code.count(anchor) != 1:
        raise ValueError("Unexpected JEI datapack_sync hook")
    code = code.replace(anchor, """        let fuel = "ironfurnaces:generator_blasting";
        let extra = host.recipe_types().iter().any(|kind| kind == fuel)
            .then(|| fuel.to_owned());
        for kind in vanilla.chain(machines).chain(extra) {""")
    lib.write_text(code, encoding="utf-8", newline="\n")


def stage(checkout, dest, observer=False, guide=False, sync=False):
    """Export the pinned source without editing the supplied repository."""
    if sync and not guide:
        raise ValueError("Fuel sync requires --guide")
    if guide and observer:
        raise ValueError("The item guide is tested without the observer")
    revision = "4b0f4bb48744a7b2d01286e5781efd938858490d"
    raw = subprocess.check_output([
        "git", "-C", str(checkout), "-c", "core.autocrlf=false", "archive",
        "--format=zip", revision])
    dest.mkdir(parents=True, exist_ok=False)
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        if "MIT License" not in archive.read("LICENSE").decode():
            raise ValueError("Unexpected JEI license")
        for entry in archive.infolist():
            if entry.is_dir():
                continue
            name = entry.filename
            if name.startswith("assets/assets/"):
                if archive.read(name) != archive.read(name.removeprefix("assets/")):
                    raise ValueError(f"Conflicting asset {name}")
                continue
            archive.extract(entry, dest)
    path = dest / "horizon-mod.toml"
    manifest = path.read_text(encoding="utf-8")
    for src, target in (
        ("2b77287de099c9316278ba7ac4d83590fdb7ef30", "c666da0ce8ba97d5542e9d321d40f9df10455e29"),
        ("e59da9094f0c2fdda6c627fe9eff22dec6a906f0", "4b21053b491513f3991272cca1898e39889de06c"),
    ):
        if manifest.count(src) != 1:
            raise ValueError(f"Expected exact native pin {src}")
        manifest = manifest.replace(src, target)
    path.write_text(manifest, encoding="utf-8", newline="\r\n")
    if observer:
        with tempfile.TemporaryDirectory(dir=dest.parent) as temp:
            subprocess.run([sys.executable, Path(__file__).with_name("instrument_jei_hitboxes.py"),
                            dest, temp], check=True)
    apply(dest)
    if observer:
        # Recreate the instrumented test source, including the license header
        # used for the original test build of our own new helper.
        catalog = dest / "src/catalog.rs"
        data = catalog.read_bytes().replace(
            b"// SPDX-License-Identifier: MIT\n// Optional JEI",
            b"// SPDX-License-Identifier: Apache-2.0\n// Optional JEI")
        catalog.write_bytes(data)
    else:
        path.write_text(manifest.replace('version = "0.10.12"', 'version = "0.10.12+foundry.5"')
                        .replace('name = "Hipped´s Just Enough Items for Horizon"',
                                 'name = "Hippeds JEI + Foundry Generator Guide (local)"')
                        .replace('Native Rust port of Just Enough Items for Horizon.',
                                 'Unofficial local adaptation with generator energy pages for Foundry dev.5.'),
                        encoding="utf-8", newline="\n")
        (dest / "NOTICE").write_text(
            "Unofficial local variant for Foundry 0.3.5-dev.5 on Horizon c666da0.\n"
            f"Based on https://github.com/HippedPainter68/hippeds-jei/tree/{revision}\n"
            "Original source and assets retain the MIT terms in LICENSE.\n"
            "Local changes on December 22, 2026, under the same MIT terms include a new SDK target,\n"
            "deduplication of identical assets and three read-only generator categories.\n"
            "The upstream README describes the original build. This variant uses its own manifest.\n"
            "Only install one jei_hzn package per instance.\n",
            encoding="utf-8", newline="\n")
        target = dest.parent / "jei_hzn-0.10.12+foundry.5.hmod"
        if guide:
            from jei_handbook import install
            install(dest)
            path.write_text(path.read_text(encoding="utf-8")
                            .replace("0.10.12+foundry.5", "0.10.12+foundry.5.1")
                            .replace("Foundry Generator Guide", "Foundry Item Guide")
                            .replace("generator energy pages", "a W item guide and generator energy pages"),
                            encoding="utf-8", newline="\n")
            with (dest / "NOTICE").open("a", encoding="utf-8", newline="\n") as notice:
                notice.write("This revision adds an inventory guide for all 43 Foundry entries. "
                             "Hover a Foundry item and press W outside search to open it.\n")
            target = dest.parent / "jei_hzn-0.10.12+foundry.5.1.hmod"
            if sync:
                sync_fuels(dest)
                path.write_text(path.read_text(encoding="utf-8")
                                .replace("0.10.12+foundry.5.1", "0.10.12+foundry.5.2"),
                                encoding="utf-8", newline="\n")
                with (dest / "NOTICE").open("a", encoding="utf-8", newline="\n") as notice:
                    notice.write("December 23, 2026. Sync generator blasting recipes on join and reload.\n")
                target = dest.parent / "jei_hzn-0.10.12+foundry.5.2.hmod"
        with zipfile.ZipFile(target, "x") as archive:
            for file in sorted(dest.rglob("*"), key=lambda p: tuple(
                    part.casefold() for part in p.relative_to(dest).parts)):
                if file.is_file() and file.name != ".gitignore":
                    info = zipfile.ZipInfo(file.relative_to(dest).as_posix(), (2026, 1, 1, 0, 0, 0))
                    info.create_system = 3
                    info.external_attr = 0o100644 << 16
                    archive.writestr(info, file.read_bytes())
        print(f"{target.name} SHA-256 {hashlib.sha256(target.read_bytes()).hexdigest()}")
    digest = hashlib.sha256()
    paths = {p.relative_to(dest).as_posix(): p for p in dest.rglob("*") if p.is_file() and p.name != ".gitignore"}
    for name, path in sorted(paths.items()):
        data = path.read_bytes()
        digest.update(name.encode())
        digest.update(len(data).to_bytes(8, "little"))
        digest.update(data)
    if observer and digest.hexdigest() != "a4d6ca742c5a380cbc1696f959885b9b60edc3eea5acd659835e8557ea5330af":
        raise ValueError(f"Unexpected observer source digest {digest.hexdigest()}")
    print(f"Staged {len(paths)} files with launcher digest {digest.hexdigest()}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkout", type=Path, help="local Hippeds JEI git checkout")
    parser.add_argument("destination", type=Path, help="new staging folder")
    parser.add_argument("--observer", action="store_true", help="add test-only hitbox logging")
    parser.add_argument("--guide", action="store_true", help="include the W item guide")
    parser.add_argument("--sync-fuels", action="store_true", help="sync world fuel recipes with --guide")
    args = parser.parse_args()
    stage(args.checkout.resolve(), args.destination.resolve(), args.observer, args.guide, args.sync_fuels)
