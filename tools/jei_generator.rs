// SPDX-License-Identifier: MIT
// Optional JEI 0.10.12 client adapter for Foundry dev.5. This lives in
// JEI's catalog module to avoid a dependency cycle with Foundry.
fn foundry_fuels(
    host: &dyn ClientHost,
    catalog: &Catalog,
    machines: &mut Vec<crate::plugins::MachineCategory>,
    recipes: &mut Vec<Recipe>,
) {
    let generator = "ironfurnaces:augment_generator";
    if catalog.by_key(generator).is_none()
        || !machines.iter().any(|m| m.id == "ironfurnaces:smelting")
    {
        return;
    }
    // Resolve ingredients once per catalog load. Preserve the server's
    // first matching recipe rule, including an explicit zero override.
    let mut fuels = Vec::new();
    for recipe in host.recipes_of_type("ironfurnaces:generator_blasting").iter() {
        let Some(json) = recipe.json.get("ingredient") else { continue };
        let Ok(Some(ingredient)) = host.recipe_ingredient(&json.to_string()) else { continue };
        let energy = recipe.json.get("energy").and_then(|v| v.as_u64()).unwrap_or(0);
        fuels.push((ingredient, energy.min(i32::MAX as u64) / 20));
    }
    for (kind, label, catalyst) in [
        ("fuel", "Generator Fuel", generator),
        ("blasting", "Generator Blasting", "ironfurnaces:augment_blasting"),
        ("smoking", "Generator Food", "ironfurnaces:augment_smoking"),
    ] {
        let id = format!("ironfurnaces:generator_{kind}");
        let index = machines.len();
        let start = recipes.len();
        for (i, entry) in catalog.entries.iter().take(catalog.listed).enumerate() {
            let item = entry.stack.item();
            if catalog.by_item(item) != Some(i as u32) { continue; }
            let stack = ItemStack::of(item);
            let burn = match kind {
                "fuel" if entry.key == "ironfurnaces:rainbow_coal" => 200_u64,
                "fuel" => host.item_burn_time(item).unwrap_or(0).max(0) as u64,
                "blasting" => fuels.iter().find_map(|(ingredient, amount)| {
                    ingredient.test(host, &stack).then_some(*amount)
                }).unwrap_or(0),
                _ => match host.item_default_component(item, "minecraft:food") {
                    Some(Tag::Compound(food)) => match food.get(&"nutrition".into()) {
                        Some(Tag::Int(n)) => (*n).max(0) as u64 * 800,
                        Some(Tag::Short(n)) => (*n).max(0) as u64 * 800,
                        _ => 0,
                    },
                    _ => 0,
                },
            };
            if burn == 0 { continue; }
            let fe = |units: u64| (units * 20).min(i32::MAX as u64) as u32;
            recipes.push(Recipe {
                category: Some(Category::Machine(index)),
                id: format!("{id}#{}", entry.key),
                inputs: vec![vec![Stack::one(i as u32)]],
                generator_fe: Some([fe(burn), fe(burn / 2), fe(burn * 2)]),
                book_id: -1,
                ..Recipe::default()
            });
        }
        if recipes.len() > start {
            let mut stations = vec![catalyst.to_string()];
            if catalyst != generator { stations.push(generator.to_string()); }
            machines.push(crate::plugins::MachineCategory {
                recipe_type: id.clone(), id, title: label.into(), stations, transfer_menu: None,
            });
        }
    }
}
