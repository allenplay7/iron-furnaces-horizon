// SPDX-License-Identifier: Apache-2.0
// The generic hub path reports a real, post-settlement slot take.
fn menu_packet_after(
    game: &mut Game<'_>,
    player: u128,
    menu: &str,
    pos: Option<[i32; 3]>,
    slot: i32,
    taken: &ItemStack,
) {
    if menu != "ironfurnaces:machine"
        || !(slot == 2 || (13..19).contains(&slot))
        || taken.count == 0
    {
        return;
    }
    let Some([x, y, z]) = pos else { return; };
    crate::game::ironfurnaces_compat::confirmed_slot_take(game, player, (x, y, z), taken.count);
}
