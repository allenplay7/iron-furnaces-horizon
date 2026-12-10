// SPDX-License-Identifier: Apache-2.0
//! Optional processing-time API for native storage/crafting networks.
//! Items still move through Horizon's standard transactional ITEMS capability.
use crate::{
    config,
    energy_rules::MachineMode,
    inventory,
    rules::Tier,
    state::{efficiency, maximum, mode, number, recipe_mode, same, string},
};
use mod_api::{BlockSide, Host, ItemStack, LevelRef, ModBlockEntityView};

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct ProcessingTime {
    pub ticks_per_batch: u32,
    pub inputs_per_lane_per_batch: u32,
    pub parallel_lanes: u32,
    /// Ideal unloaded-machine latency. Does not include existing unrelated
    /// work, fuel/power availability, or an output destination's backpressure.
    pub nominal_ticks: u64,
    /// Paid ticks already in the most advanced matching input lane, if any.
    pub progress_ticks: u32,
}

/// Estimates one processing pattern's timing from the live machine and its
/// current recipe table. The stack count is not the pattern size; pass that
/// separately in `count`. Return None for generators, heaters, unloaded
/// blocks, or inputs the installed augment cannot process.
pub fn processing_time(
    host: &dyn Host,
    level: LevelRef,
    pos: [i32; 3],
    input: &ItemStack,
    count: u32,
) -> Option<ProcessingTime> {
    if count == 0 {
        return None;
    }
    let at = BlockSide {
        level,
        pos,
        side: None,
    };
    let (_, mut saved) = inventory::snapshot(host, at)?;
    let machine = ModBlockEntityView::new(&mut saved);
    let tier = Tier::from_block(machine.id())?;
    let machine_mode = mode(host, &machine);
    if machine_mode == MachineMode::Generator {
        return None;
    }
    let recipes = host.recipes_of_type(recipe_mode(host, &machine).recipe_type());
    let recipe = recipes.iter().find(|r| {
        r.ingredients.len() == 1 && r.results.len() == 1 && r.ingredients[0].test(host, input)
    })?;
    let result = &recipe.results[0];
    let batch = config::batch_limit(tier)
        .min(maximum(host, input))
        .min(maximum(host, result) / result.count());
    if batch == 0 {
        return None;
    }
    let ticks = config::cook_ticks(
        tier,
        recipe.cooking_time.unwrap_or(200),
        efficiency(host, &machine),
    );
    let (parallel_lanes, progress) = match machine_mode {
        MachineMode::Furnace => (
            1,
            progress_for(&machine, 0, "Recipe", "CookTime", input, &recipe.id),
        ),
        MachineMode::Factory => {
            let lanes = config::active_factory_lanes(tier);
            let parallel = if number(&machine.nbt, "AutoSplit") != 0 {
                lanes.len() as u32
            } else {
                1
            };
            let progress = lanes
                .map(|i| {
                    progress_for(
                        &machine,
                        i + 7,
                        &format!("Lane{i}Recipe"),
                        &format!("LaneProgress{i}"),
                        input,
                        &recipe.id,
                    )
                })
                .max()
                .unwrap_or(0);
            (parallel, progress)
        }
        MachineMode::Generator => return None,
    };
    Some(ProcessingTime {
        ticks_per_batch: ticks,
        inputs_per_lane_per_batch: batch,
        parallel_lanes,
        nominal_ticks: nominal_ticks(count, batch, parallel_lanes, ticks),
        progress_ticks: progress.min(ticks),
    })
}

fn progress_for(
    entity: &ModBlockEntityView<'_>,
    slot: usize,
    recipe_key: &str,
    progress_key: &str,
    input: &ItemStack,
    recipe_id: &str,
) -> u32 {
    if entity.items[slot]
        .as_ref()
        .is_some_and(|stack| same(stack, input))
        && string(&entity.nbt, recipe_key).as_deref() == Some(recipe_id)
    {
        number(&entity.nbt, progress_key).max(0) as u32
    } else {
        0
    }
}

fn nominal_ticks(count: u32, per_lane: u32, lanes: u32, ticks: u32) -> u64 {
    u64::from(count).div_ceil(u64::from(per_lane) * u64::from(lanes)) * u64::from(ticks)
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn nominal_time_rounds_up_parallel_batches_without_overflowing() {
        assert_eq!(nominal_ticks(1, 1, 1, 160), 160);
        assert_eq!(nominal_ticks(65, 64, 1, 20), 40);
        assert_eq!(nominal_ticks(13, 1, 6, 80), 240);
        assert_eq!(
            nominal_ticks(u32::MAX, 1, 1, u32::MAX),
            u64::from(u32::MAX).pow(2)
        );
    }
}
