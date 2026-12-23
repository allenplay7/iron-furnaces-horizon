// SPDX-License-Identifier: Apache-2.0
// This callback runs after lock and permission checks and excludes spectators.
// The menu is already attached. Keep the selected page while a peer is using it.
fn machine_page(game: &mut Game<'_>, conn: u32, pos: (i32, i32, i32), open: bool) {
    use horizon_core::nbt::Tag;
    use iron_furnaces_horizon::ui;
    if !open {
        return;
    }
    let Some(crate::containers::BlockEntity::Mod(e)) = game.world.block_entities.get(&pos) else {
        return;
    };
    if e.id() == "ironfurnaces:heater" || !ui::owns(e.id()) {
        return;
    }
    const TAB: usize = 22 + 10;
    let key = "AugmentTab".into();
    if !matches!(e.nbt.get(&key), Some(Tag::Int(n)) if *n != 0)
        && e.data.get(TAB).copied().unwrap_or(0) == 0
    {
        return;
    }
    if game.count_mod_container_openers(pos) != 1 {
        return;
    }
    let Some(crate::containers::BlockEntity::Mod(e)) = game.world.block_entities.get_mut(&pos) else {
        return;
    };
    // A full NBT reload here discards the live factory/generator data until
    // the next tick. Keep the data and replace only the selected page.
    e.nbt.insert(key, Tag::Int(0));
    if let Some(tab) = e.data.get_mut(TAB) {
        *tab = 0;
    }
    let hidden = ui::hidden(e.id(), &e.data, e.items.len());
    if let Some(host) = game.lan.as_mut() {
        host.hub.hide_menu_slots(conn, hidden);
    }
}
