// SPDX-License-Identifier: Apache-2.0
//! Optional adapter to Hippeds JEI's public machine-category API.
use crate::rules::{RecipeMode, TIERS, Tier};
use jei_hzn::plugins::{MachineCategory, register_machine};

pub fn register() {
    let furnaces = std::iter::once(Tier::Iron)
        .chain(TIERS.into_iter().filter(|tier| *tier != Tier::Iron))
        .map(|tier| tier.block_id().to_owned())
        .collect::<Vec<_>>();
    for (mode, id, title, catalyst) in [
        (
            RecipeMode::Smelting,
            "smelting",
            "Iron Furnaces Smelting",
            None,
        ),
        (
            RecipeMode::Blasting,
            "blasting",
            "Iron Furnaces Blasting",
            Some("ironfurnaces:augment_blasting"),
        ),
        (
            RecipeMode::Smoking,
            "smoking",
            "Iron Furnaces Smoking",
            Some("ironfurnaces:augment_smoking"),
        ),
    ] {
        let stations = catalyst
            .map(str::to_owned)
            .into_iter()
            .chain(furnaces.iter().cloned())
            .collect();
        let _ = register_machine(MachineCategory {
            id: format!("ironfurnaces:{id}"),
            recipe_type: mode.recipe_type().into(),
            title: title.into(),
            stations,
            transfer_menu: Some("ironfurnaces:machine".into()),
        });
    }
}
