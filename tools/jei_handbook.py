"""Add a read-only inventory guide to the optional, pinned JEI source tree."""
import json
from pathlib import Path
import re

from smoke import ROOT, TIERS


def pages():
    """Return each Foundry registry key with its section and three short explanations."""
    native = ROOT / "native-v3/src"
    energy = (native / "energy_rules.rs").read_text(encoding="utf-8")
    rates = energy.split("pub const fn base_generation_rate(", 1)[1].split("\n}", 1)[0]
    rates = {name.lower(): int(rate.replace("_", ""))
             for keys, rate in re.findall(r"((?:Tier::\w+(?: \| )?)+) => ([\d_]+),", rates)
             for name in re.findall(r"Tier::(\w+)", keys)}
    entries = {}
    for index, (tier, ticks, batch) in enumerate(TIERS):
        lanes, fe = (2, "80,000") if index < 2 else (4, "200,000") if index < 4 else (6, "1,000,000")
        rate = rates["rainbow" if tier == "million" else tier]
        entries[tier + "_furnace"] = ("FURNACES  /  DEFAULTS", [
            ("Smelting", f"{ticks} tick{'s' if ticks != 1 else ''} per 200-tick recipe. Up to {batch} per batch."),
            ("Factory", f"{lanes} parallel lanes. Stores {fe} FE."),
            ("Generator", f"{rate:,} FE per tick with the Generator augment.")])
    entries.update({
        "augment_blasting": ("RECIPE AUGMENT", [
            ("Install", "Use on a furnace to select blasting recipes."),
            ("Smelting", "Try raw iron. Food needs the Smoking augment."),
            ("Generator", "Burn blasting fuels such as iron ingots for FE.")]),
        "augment_smoking": ("RECIPE AUGMENT", [
            ("Install", "Use on a furnace to select smoking recipes."),
            ("Cooking", "Try raw beef. Ores need a different recipe mode."),
            ("Generator", "Use food for 16,000 FE per nutrition point.")]),
        "augment_speed": ("EFFICIENCY AUGMENT", [
            ("Cooking", "Halves cook time, down to a minimum of one tick."),
            ("Factory", "Doubles the energy cost of each lane operation."),
            ("Generator", "Twice the rate with half the fuel budget.")]),
        "augment_fuel": ("EFFICIENCY AUGMENT", [
            ("Cooking", "Fuel lasts longer. Cook time rises by 25%, rounded up."),
            ("Factory", "Halves the normal energy cost per lane operation."),
            ("Generator", "Twice the fuel budget at 75% of the base rate.")]),
        "augment_factory": ("MACHINE AUGMENT", [
            ("Power", "Supply FE. Each lane pays for its own work."),
            ("Routing", "Enable Auto Split to share matching input stacks."),
            ("Capacity", "Two, four or six lanes depending on furnace tier.")]),
        "augment_generator": ("MACHINE AUGMENT", [
            ("Fuel", "Insert fuel to generate FE. Keep an output face open."),
            ("Variants", "Blasting uses special fuels. Smoking uses food."),
            ("Look up FE", "Right-click a fuel in JEI and pick a Generator tab.")]),
        "heater": ("WIRELESS HEAT", [
            ("Power", "Supply FE to the transmitter. It stores 1,000,000 FE by default."),
            ("Link", "Insert a Wireless Heat Receiver to bind it here."),
            ("Heat", "Move the linked receiver to the furnace fuel slot.")]),
        "item_heater": ("WIRELESS HEAT", [
            ("Link", "Put this receiver in a powered transmitter."),
            ("Install", "Move it to the fuel slot of a furnace in the same dimension."),
            ("Cost", "Each ignition draws 2,000 FE. Speed needs 4,000 FE available.")]),
        "item_copy": ("SETTINGS LINKER", [
            ("Copy", "Right-click the source furnace with the linker."),
            ("Apply", "Sneak and right-click the destination furnace."),
            ("Settings", "Copies the side, automation and redstone settings.")]),
        "rainbow_coal": ("FUEL", [
            ("Use", "Lasts for 5,120 uses in a furnace fuel slot."),
            ("Generator", "Each use provides 4,000 FE at base efficiency."),
            ("Durability", "Check the item bar before loading another batch.")]),
        "rainbow_core": ("RAINBOW CRAFTING", [
            ("Assembly", "Place one core in the center of a crafting table."),
            ("Casing", "Fill the eight outer slots with Rainbow Plating."),
            ("Result", "The Rainbow Furnace processes up to 64 items at once.")]),
        "rainbow_plating": ("RAINBOW CRAFTING", [
            ("Assembly", "Place eight plates around one Rainbow Core."),
            ("Result", "The Rainbow Furnace has six lanes in factory mode."),
            ("Generator", "One Rainbow generator per owner can earn a bonus.")]),
    })
    for item, style in (("item_spooky", "pumpkin"), ("item_xmas", "gift")):
        entries[item] = ("FURNACE DECORATION", [
            ("Apply", f"Right-click a furnace to give it a {style} design."),
            ("Operation", "The tier and installed augments still work."),
            ("Remove", "Sneak and right-click with an empty hand.")])
    rules = (native / "rules.rs").read_text(encoding="utf-8")
    for item, vanilla, source, target in re.findall(
            r'"ironfurnaces:(upgrade_\w+)" => \((?:"(minecraft:furnace)"|Tier::(\w+)\.block_id\(\)), Tier::(\w+)\)',
            rules):
        source = "Vanilla" if vanilla else source
        entries[item] = ("FURNACE UPGRADE", [
            ("Start with", f"{source} Furnace"),
            ("Apply", "Right-click that furnace with this upgrade."),
            ("Result", f"{target} Furnace")])
    items = ROOT / "content/ironfurnaces/assets/ironfurnaces/items"
    if len(entries) != 43 or set(entries) != {p.stem for p in items.glob("*.json")}:
        raise ValueError("Guide coverage changed. Check tier stats, item models and upgrades.")
    return entries


def install(root):
    src = root / "src"

    def change(file, before, after):
        data = file.read_text(encoding="utf-8")
        if data.count(before) != 1:
            raise ValueError(f"Unexpected guide anchor in {file.name}: {before}")
        file.write_text(data.replace(before, after), encoding="utf-8", newline="\n")

    rows = []
    for key, (category, lines) in pages().items():
        text = ", ".join(f'("{a}", "{b}")' for a, b in lines)
        rows.append(f'    ("ironfurnaces:{key}", "{category}", [{text}]),')
    template = Path(__file__).with_suffix(".rs").read_text(encoding="utf-8").rstrip() + "\n\n"
    (src / "foundry_guide.rs").write_text(
        template.replace("    // GENERATED_PAGES", "\n".join(rows)), encoding="utf-8", newline="\n")
    change(src / "lib.rs", "mod brewing;", "mod brewing;\nmod foundry_guide;")
    change(src / "model.rs", "pub const KEYS: [Key; 24] = [", """pub const KEYS: [Key; 25] = [
    Key {
        id: "foundry_guide",
        label: "key.jei.foundryGuide",
        key: "key.keyboard.w",
        modifiers: 0,
    },""")
    lang = root / "assets/jei_hzn/lang/en_us.json"
    change(lang, '  "key.jei.showRecipe":', '  "key.jei.foundryGuide": "Foundry Guide",\n  "key.jei.showRecipe":')
    json.loads(lang.read_text(encoding="utf-8"))
    ui = src / "ui.rs"
    change(ui, "pub(crate) struct State {", """pub(crate) struct State {
    pub guide: crate::foundry_guide::Guide,""")
    change(ui, "    pub fn close(&mut self) {", """    pub fn close(&mut self) {
        self.guide.page = None;""")
    change(ui, "        self.recipes.is_open() || self.config_open\n",
           "        self.guide.page.is_some() || self.recipes.is_open() || self.config_open\n")
    anchor = "        if button != 0 && button != 1 {"
    change(ui, anchor, """        if self.guide.page.is_some() {
            self.swallowed_button = Some(button);
            if button == 0 { self.guide.click(mouse); }
            return true;
        }
""" + anchor)
    anchor = "        if vertical == 0.0 {"
    change(ui, anchor, """        if self.guide.page.is_some() {
            if vertical != 0.0 { self.guide.turn(if vertical > 0.0 { -1 } else { 1 }); }
            return true;
        }
""" + anchor)
    anchor = '        if pressed("toggle_overlay") && !repeat {'
    change(ui, anchor, """        if self.guide.page.is_some() {
            if key == "escape" || (pressed("foundry_guide") && !repeat) {
                self.guide.page = None;
            } else if key == "left" || key == "page.up" {
                self.guide.turn(-1);
            } else if key == "right" || key == "page.down" {
                self.guide.turn(1);
            }
            return true;
        }
""" + anchor)
    anchor = '        if pressed("show_recipe") {'
    change(ui, anchor, """        if pressed("foundry_guide") && !repeat {
            if let Some(entry) = self.catalog.as_ref().and_then(|c| c.entries.get(id as usize)) {
                if self.guide.open(&entry.key) { return true; }
            }
            return self.modal();
        }
""" + anchor)
    anchor = "        if self.stale_filter {"
    render = src / "render.rs"
    change(render, anchor, """        if self.guide.page.is_some() {
            self.guide.draw(draw, catalog, screen.mouse);
            return;
        }
""" + anchor)
    change(render, """                let _ = draw.gui_tooltip(
                    &entry.tooltip_lines(host, self.settings.mod_name, self.settings.tooltip_tags),
                    mouse,
                );""", """                let mut lines = entry.tooltip_lines(host, self.settings.mod_name, self.settings.tooltip_tags);
                if !self.searching && entry.key.starts_with("ironfurnaces:") {
                    if let Some((bound, mods)) = crate::ui::binding(host, "foundry_guide") {
                        let key = bound.strip_prefix("key.keyboard.").unwrap_or(&bound);
                        if key != "unknown" && !key.starts_with("key.mouse.") {
                            lines.push(mod_api::Text::literal(format!(
                                "[{}{}] Foundry guide", modifier_prefix(mods), key_name(key)
                            )));
                        }
                    }
                }
                let _ = draw.gui_tooltip(&lines, mouse);""")
