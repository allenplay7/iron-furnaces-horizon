// SPDX-License-Identifier: Apache-2.0
// The machine-menu path has applied its container and player slot changes
// by this synchronous call, even when provenance observation is disabled.
fn machine_click_after(game: &mut Game<'_>, packet: &play::ContainerClick) {
    crate::game::ironfurnaces_compat::finish_recipe_click(
        game, packet.container, i32::from(packet.slot), i32::from(packet.input), i32::from(packet.button),
    );
}
