// SPDX-License-Identifier: Apache-2.0
// The server snapshots the backing length for player slot offsets at open.
// Sparse NBT can omit every trailing empty slot until the next machine tick.
// Restore the declared width before that snapshot, preserving every stack.
fn machine_open(game: &mut Game<'_>, pos: (i32, i32, i32)) {
    use iron_furnaces_horizon::ui;
    if let Some(crate::containers::BlockEntity::Mod(e)) = game.world.block_entities.get_mut(&pos)
        && ui::owns(e.id())
    {
        let width = ui::container_width(e.id());
        if e.items.len() < width {
            e.items.resize(width, None);
        }
    }
}
