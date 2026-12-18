fn menu_packet(game: &mut Game<'_>, conn: u32, packet: &S) {
    crate::game::ironfurnaces_compat::clear_recipe_click();
    let S::ContainerClick(click) = packet else {
        return;
    };
    let Some(host) = game.lan.as_mut() else {
        return;
    };
    let Some(gi) = host.hub.guests.iter().position(|g| g.conn == conn) else {
        return;
    };
    let key = host.hub.guests.update(gi, |guest| {
        if guest.spectator() || guest.dead {
            return None;
        }
        let menu = guest
            .menu
            .as_mut()
            .filter(|m| click.container != 0 && m.window == click.container)?;
        let crate::lan::menu::Slots::Block(pos) = menu.slots else {
            return None;
        };
        let Some(crate::containers::BlockEntity::Mod(e)) = game.world.block_entities.get(&pos)
        else {
            return None;
        };
        if !iron_furnaces_horizon::ui::owns(e.id()) {
            return None;
        }
        menu.hidden = iron_furnaces_horizon::ui::hidden(e.id(), &e.data, e.items.len());
        crate::game::ironfurnaces_compat::capture_recipe_click(
            pos, guest.uuid, click.container, i32::from(click.slot),
            i32::from(click.input), i32::from(click.button), e,
        );
        Some(())
    });
    if key.is_some() {
        if let Some(menus) = host.menus.get_mut(&conn) {
            *menus.crafting.machine = None;
        }
    }
}
