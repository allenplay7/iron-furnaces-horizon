// SPDX-License-Identifier: Apache-2.0
// The server snapshots the backing length for player slot offsets at open.
// Sparse NBT can omit every trailing empty slot until the next machine tick.
// Restore the declared width before that snapshot, preserving every stack.
fn machine_open(game: &mut Game<'_>, pos: (i32, i32, i32)) {
    use iron_furnaces_horizon::ui;
    use horizon_core::nbt::Tag;
    let unnamed = game.world.block_name(pos).is_none();
    if let Some(crate::containers::BlockEntity::Mod(e)) = game.world.block_entities.get_mut(&pos)
        && ui::owns(e.id())
    {
        let width = ui::container_width(e.id());
        if e.items.len() < width {
            e.items.resize(width, None);
        }
        // Modded placements retain the original item component in "components",
        // but the menu reads the separate container name. Resolve at open so
        // older placements also work, and never flatten a styled drop to text.
        if unnamed
            && e.id() != "ironfurnaces:heater"
            && let Some(Tag::Compound(components)) = e.nbt.get(&"components".into())
            && let Some(name) = components.get(&"minecraft:custom_name".into())
            && let Some(name) = horizon_client::block_entity_nbt::component(name)
        {
            game.world.set_block_name(pos, Some(name));
        }
    }
}
