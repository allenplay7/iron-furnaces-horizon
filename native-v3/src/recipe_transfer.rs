// SPDX-License-Identifier: Apache-2.0
//! Server-authoritative JEI transfer. Only input moves, and only from the player's inventory.
use crate::{
    config,
    energy_rules::MachineMode,
    inventory::{self, MachineItems},
    rules::{RecipeMode, Tier},
    state::{mode, recipe_mode, same},
};
use mod_api::{
    BlockSide, HostTransaction, ItemPlace, ItemResource, ItemStack, MenuTransferEvent,
    ModBlockEntityView, RecipeTransferResult, RecipeTransferResult::*, ResourceHandler, ServerHost,
};

pub fn transfer(host: &mut dyn ServerHost, e: &MenuTransferEvent<'_>) -> RecipeTransferResult {
    let Some((level, pos)) = host.level(host.dimension()).zip(e.pos) else {
        return NotIntoMenu;
    };
    let at = BlockSide {
        level,
        pos,
        side: None,
    };
    let Some((_, mut saved)) = inventory::snapshot(host, at) else {
        return NotIntoMenu;
    };
    let machine = ModBlockEntityView::new(&mut saved);
    let Some(tier) = Tier::from_block(machine.id()) else {
        return NotIntoMenu;
    };
    let slots: Vec<_> = match mode(host, &machine) {
        MachineMode::Furnace => vec![0],
        MachineMode::Factory => config::active_factory_lanes(tier).map(|i| i + 7).collect(),
        MachineMode::Generator => return NotIntoMenu,
    };
    let cooking = recipe_mode(host, &machine);
    let Some(recipe_id) = recipe_id(e.recipe, cooking) else {
        return NotIntoMenu;
    };
    let recipes = host.recipes_of_type(cooking.recipe_type());
    if !recipes
        .iter()
        .any(|r| r.id == recipe_id && r.ingredients.len() == 1 && r.results.len() == 1)
    {
        return NotIntoMenu;
    }
    let matches = |host: &dyn mod_api::Host, stack: &ItemStack| {
        recipes
            .iter()
            .find(|r| {
                r.ingredients.len() == 1
                    && r.results.len() == 1
                    && r.ingredients[0].test(host, stack)
            })
            .is_some_and(|r| r.id == recipe_id)
    };
    let inventory: Vec<_> = (0..36)
        .filter_map(|slot| {
            let place = ItemPlace::PlayerSlot {
                player: e.player,
                slot,
            };
            place
                .stack(host)
                .filter(|s| matches(host, s))
                .map(|s| (place, s))
        })
        .collect();

    // Prefer an already compatible lane. An occupied incompatible lane is never cleared.
    let mut room_for_recipe = false;
    let mut already_present = false;
    for slot in slots
        .iter()
        .filter(|&&i| machine.items[i].is_some())
        .chain(slots.iter().filter(|&&i| machine.items[i].is_none()))
        .copied()
    {
        let current = machine.items[slot].as_ref();
        if current.is_some_and(|s| !matches(host, s)) {
            continue;
        }
        room_for_recipe = true;
        already_present |= current.is_some();
        if !e.max && already_present {
            return Moves;
        }
        let seed = current.or_else(|| inventory.first().map(|(_, s)| s));
        let Some(seed) = seed else { continue };
        let room = inventory::limit(host, slot, seed).saturating_sub(current.map_or(0, ItemStack::count));
        let mut left = if e.max { room } else { room.min(1) };
        let mut plan = Vec::new();
        for (place, stack) in &inventory {
            if left != 0 && same(seed, stack) {
                let n = left.min(stack.count());
                left -= n;
                plan.push((place, n));
            }
        }
        if plan.is_empty() {
            continue;
        }
        if e.dry_run {
            return Moves;
        }
        let target = MachineItems(at);
        let resource = ItemResource::of(seed);
        return host
            .transaction(|host, tx| {
                let mut total = 0;
                for (place, n) in plan {
                    if place.extract(host, tx, &resource, n) != n {
                        return Err(());
                    }
                    total += n;
                }
                if target.insert(host, tx, slot, &resource, total) != total {
                    return Err(());
                }
                Ok(())
            })
            .map_or(NoRoom, |_| Moves);
    }
    if already_present {
        Moves
    } else if room_for_recipe {
        Missing
    } else {
        NoRoom
    }
}

// JEI gives each category its own index key even when it shares a vanilla
// recipe. Do not let a foreign category or the wrong augment reuse that key.
fn recipe_id(request: &str, mode: RecipeMode) -> Option<&str> {
    let Some((category, id)) = request.split_once('#') else {
        return Some(request);
    };
    let expected = match mode {
        RecipeMode::Smelting => "ironfurnaces:smelting",
        RecipeMode::Blasting => "ironfurnaces:blasting",
        RecipeMode::Smoking => "ironfurnaces:smoking",
    };
    (category == expected && !id.is_empty() && !id.contains('#')).then_some(id)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn accepts_real_jei_machine_keys_only_for_the_installed_augment() {
        let id = "minecraft:iron_ingot_from_blasting_iron_ore";
        assert_eq!(recipe_id(id, RecipeMode::Blasting), Some(id));
        let from_jei = format!("ironfurnaces:blasting#{id}");
        assert_eq!(recipe_id(&from_jei, RecipeMode::Blasting), Some(id));
        assert_eq!(recipe_id(&from_jei, RecipeMode::Smelting), None);
        assert_eq!(
            recipe_id("other:oven#minecraft:iron_ingot", RecipeMode::Smelting),
            None
        );
        assert_eq!(
            recipe_id("ironfurnaces:smelting#", RecipeMode::Smelting),
            None
        );
    }
}
