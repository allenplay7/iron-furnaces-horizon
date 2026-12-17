// SPDX-License-Identifier: Apache-2.0
// Resolve successful guest extraction before the guest can disconnect.
// The block tick still consumes the XP bank exactly once.
fn menu_packet_after(value: (), game: &mut Game<'_>, conn: u32) -> () {
    use horizon_core::nbt::Tag;
    use mod_api::Host;
    let Some((pos, uuid)) = game.lan.as_ref().and_then(|host| {
        let guest = host.hub.guests.iter().find(|g| g.conn == conn)?;
        let menu = guest.menu.as_ref()?;
        let crate::lan::menu::Slots::Block(pos) = menu.slots else {
            return None;
        };
        Some((pos, guest.uuid))
    }) else {
        return value;
    };
    let player_id = uuid.to_string();
    let Some(crate::containers::BlockEntity::Mod(e)) =
        game.world.block_entities.get_mut(&pos)
    else {
        return value;
    };
    if !iron_furnaces_horizon::ui::owns(e.id())
        || !matches!(e.nbt.get(&"FoundryRecipePlayer".into()),
            Some(Tag::String(s)) if s.to_string_lossy() == player_id)
    {
        return value;
    }
    let Some(Tag::Int(pending)) = e.nbt.get(&"PendingExtraction".into()) else {
        return value;
    };
    let count: i32 = [2, 13, 14, 15, 16, 17, 18]
        .into_iter()
        .filter_map(|i| e.items.get(i).and_then(Option::as_ref))
        .map(|s| s.count.min(i32::MAX as u32) as i32)
        .sum();
    if *pending <= count {
        // A refused/empty click cannot authorize a subsequent hopper take.
        e.nbt.remove(&"PendingExtraction".into());
        e.nbt.remove(&"FoundryRecipePlayer".into());
        game.world.modified.insert((pos.0 >> 4, pos.2 >> 4));
        return value;
    }
    let recipes: Vec<String> = match e.nbt.get(&"RecipesUsed".into()) {
        Some(Tag::Compound(used)) => used.iter()
            .filter_map(|(id, n)| match n {
                Tag::Int(n) if *n > 0 => Some(id.to_string_lossy()),
                _ => None,
            })
            .collect(),
        _ => Vec::new(),
    };
    let Some(player) = game.player(uuid) else {
        // Keep the existing tick fallback if the engine cannot resolve the player.
        return value;
    };
    let ids: Vec<_> = recipes.iter().map(String::as_str).collect();
    if !ids.is_empty() && player.award_recipes(game, &ids).is_none() {
        return value;
    }
    // Leave the original count and RecipesUsed for the single XP payment.
    // Clear only the recipient, so a later tick cannot re-award the recipe.
    if let Some(crate::containers::BlockEntity::Mod(e)) =
        game.world.block_entities.get_mut(&pos)
    {
        if matches!(e.nbt.get(&"FoundryRecipePlayer".into()),
            Some(Tag::String(s)) if s.to_string_lossy() == player_id)
        {
            e.nbt.remove(&"FoundryRecipePlayer".into());
            game.world.modified.insert((pos.0 >> 4, pos.2 >> 4));
        }
    }
    value
}
