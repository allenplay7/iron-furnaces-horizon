// SPDX-License-Identifier: LGPL-3.0-or-later
//! Stock is a view of a shared ME network. The server's terminal click handler
//! commits a withdrawal or deposit and sends the resulting player inventory.
use crate::terminal_view::{COLUMNS, ROWS};
use mod_api::*;

pub(crate) const STANDARD: &str = "ae2:stock_terminal";
pub(crate) const COMPACT: &str = "ae2:stock_terminal_compact";

pub(crate) fn id(compact: bool) -> &'static str {
    if compact { COMPACT } else { STANDARD }
}

pub(crate) fn register(registrar: &mut dyn Registrar) {
    registrar.menu_part(STANDARD, StockMenu(usize::from(ROWS)));
    registrar.menu_part(COMPACT, StockMenu(3));
}

struct StockMenu(usize);

#[mod_api::horizon_part]
impl MenuPart for StockMenu {
    fn menu_slot_pickup(&self, _: &dyn Host, event: &mut MenuSlotPickupEvent<'_>) {
        if event.container == MenuContainer::Main && event.slot < self.0 * COLUMNS {
            event.may_pickup = false;
        }
    }

    fn menu_slot_rules(&self, _: &dyn Host, event: &mut MenuSlotRulesEvent<'_>) {
        if event.container == MenuContainer::Main && event.slot < self.0 * COLUMNS {
            event.may_place = false;
        }
    }

    fn menu_screen(&self, _: &dyn ClientHost, _: &mut MenuScreenEvent<'_>) -> Option<Screen> {
        let height = 116.0 + self.0 as f32 * 18.0;
        let slots = (0..self.0 * COLUMNS).map(|i| {
            let x = 8.0 + (i % COLUMNS) as f32 * 18.0;
            let y = 18.0 + (i / COLUMNS) as f32 * 18.0;
            crate::screen_slot(Some([x, y]))
        });
        Some(Screen {
            width: 195.0,
            height,
            slots: slots.collect(),
            inventory_x: 8.0,
            inventory_y: height - 85.0,
            own_background: true,
            own_labels: true,
            recipe_book: None,
            recipe_book_toggle: None,
            ..Screen::default()
        })
    }
}
