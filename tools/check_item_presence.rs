// SPDX-License-Identifier: Apache-2.0
//! Disposable observer for an isolated test world. Never bundle with Foundry.
use mod_api::*;
use std::sync::Mutex;

#[derive(Default)]
struct Mod {
    observation: Mutex<Option<u16>>,
}

#[mod_api::horizon_mod]
impl Hooks for Mod {
    fn block_changed(&self, level: &dyn LevelHost, event: &mut BlockChangedEvent) {
        // Sample only when the harness places its marker next to the target.
        if [event.pos.x, event.pos.y, event.pos.z] != [5, 200, 2]
            || level.state_block(event.new) != Some("minecraft:glass")
        {
            return;
        }
        let mut bits = 0;
        let faces = [
            None,
            Some(Direction::Down),
            Some(Direction::Up),
            Some(Direction::North),
            Some(Direction::South),
            Some(Direction::West),
            Some(Direction::East),
        ];
        for (index, side) in faces.into_iter().enumerate() {
            let value = match level.has_item_capability([4, 200, 2], side) {
                Some(false) => 0,
                Some(true) => 1,
                None => 2,
            };
            bits |= value << (2 * index);
        }
        *self.observation.lock().unwrap() = Some(bits);
    }

    fn server_tick(&self, host: &mut dyn ServerHost, event: &mut ServerTickEvent<'_>) {
        if matches!(event.phase, ServerTickPhase::ServerTickStart { .. }) {
            let sample = self.observation.lock().unwrap().take();
            if let Some(bits) = sample {
                host.commands().run_command(&format!(
                    "scoreboard players set observer if6_presence {bits}"
                ));
            }
        }
    }
}
