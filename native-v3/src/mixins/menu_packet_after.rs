// SPDX-License-Identifier: Apache-2.0
// The signed SDK calls native_menu_slot_take only after the server has applied
// a real slot take and restored the LAN host. A refused click or hopper does
// not call it. Keep the existing tick-based XP bank settlement.
fn menu_packet_after(
    game: &mut Game<'_>,
    player: u128,
    menu: &str,
    pos: Option<[i32; 3]>,
    slot: i32,
    taken: &ItemStack,
) {
    use horizon_core::nbt::Tag;
    use mod_api::Host;
    if menu != "ironfurnaces:machine"
        || !(slot == 2 || (13..19).contains(&slot))
        || taken.count == 0
    {
        return;
    }
    let Some([x, y, z]) = pos else { return; };
    let pos = (x, y, z);
    let Some(crate::containers::BlockEntity::Mod(e)) =
        game.world.block_entities.get_mut(&pos)
    else {
        return;
    };
    if iron_furnaces_horizon::rules::Tier::from_block(e.id()).is_none() {
        return;
    }
    let count: i32 = [2, 13, 14, 15, 16, 17, 18]
        .into_iter()
        .filter_map(|i| e.items.get(i).and_then(Option::as_ref))
        .map(|s| s.count.min(i32::MAX as u32) as i32)
        .fold(0, i32::saturating_add);
    // The first confirmed take owns this bank. Further slot-take notifications
    // before the next block tick must not change the recipient or repay XP.
    if matches!(e.nbt.get(&"PendingExtraction".into()), Some(Tag::Int(n)) if *n > count) {
        return;
    }
    let player_id = player.to_string();
    e.nbt.insert("PendingExtraction".into(),
        Tag::Int(count.saturating_add(taken.count.min(i32::MAX as u32) as i32)));
    e.nbt.insert("FoundryRecipePlayer".into(),
        Tag::String(player_id.as_str().into()));
    let recipes: Vec<String> = match e.nbt.get(&"RecipesUsed".into()) {
        Some(Tag::Compound(used)) => used.iter()
            .filter_map(|(id, n)| match n {
                Tag::Int(n) if *n > 0 => Some(id.to_string_lossy()),
                _ => None,
            })
            .collect(),
        _ => Vec::new(),
    };
    game.world.modified.insert((x >> 4, z >> 4));
    let Some(recipient) = game.player(player) else { return; };
    let ids: Vec<_> = recipes.iter().map(String::as_str).collect();
    if !ids.is_empty() && recipient.award_recipes(game, &ids).is_none() {
        return;
    }
    // The recipe is already unlocked. Leave the pending count and recipe bank
    // intact for one XP payout, but do not unlock it again from the tick.
    if let Some(crate::containers::BlockEntity::Mod(e)) =
        game.world.block_entities.get_mut(&pos)
    {
        if matches!(e.nbt.get(&"FoundryRecipePlayer".into()),
            Some(Tag::String(s)) if s.to_string_lossy() == player_id)
        {
            e.nbt.remove(&"FoundryRecipePlayer".into());
            game.world.modified.insert((x >> 4, z >> 4));
        }
    }
}
