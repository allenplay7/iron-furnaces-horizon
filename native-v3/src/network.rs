// SPDX-License-Identifier: Apache-2.0
// Owner placement indexes retain their 0.2 save format; tickets use the new API.
use crate::{
    config,
    energy_rules::{self, GeneratorPresence, MachineMode},
    inventory,
    rules::Tier,
    state::*,
};
use mod_api::{
    BlockSide, Compound, Host, LevelRef, ModBlockEntityView, ServerHost, Tag, TicketController,
    TicketOwner,
};
use std::collections::{BTreeMap, BTreeSet};
use std::sync::OnceLock;
pub static RAINBOW: OnceLock<TicketController> = OnceLock::new();
pub static WIRELESS: OnceLock<TicketController> = OnceLock::new();
const INDEX: &str = "ironfurnaces:furnaces";
pub fn owner(nbt: &Compound) -> Option<u128> {
    let s = string(nbt, "Owner")?;
    if !s.contains('-') {
        if let Ok(n) = s.parse() {
            return Some(n);
        }
    }
    u128::from_str_radix(&s.replace('-', ""), 16).ok()
}
pub fn track(host: &mut dyn ServerHost, pos: [i32; 3], owner: u128) {
    let Some(player) = host.player(owner) else {
        return;
    };
    let Some(mut data) = player.persistent_data(host) else {
        return;
    };
    let entry = data
        .entry(INDEX.into())
        .or_insert_with(|| Tag::Compound(Compound::new()));
    let Tag::Compound(levels) = entry else {
        return;
    };
    let entry = levels
        .entry(host.dimension().into())
        .or_insert_with(|| Tag::IntArray(Vec::new()));
    let Tag::IntArray(positions) = entry else {
        return;
    };
    if positions.chunks_exact(3).any(|p| p == pos) {
        return;
    }
    positions.extend_from_slice(&pos);
    let _ = player.set_persistent_data(host, data);
}
fn positions(host: &dyn Host, dimension: &str, owner: u128) -> Vec<[i32; 3]> {
    let Some(player) = host.player(owner) else {
        return Vec::new();
    };
    let Some(data) = player.persistent_data(host) else {
        return Vec::new();
    };
    let Some(Tag::Compound(levels)) = data.get(&(INDEX).into()) else {
        return Vec::new();
    };
    let Some(Tag::IntArray(points)) = levels.get(&dimension.into()) else {
        return Vec::new();
    };
    points.chunks_exact(3).map(|p| [p[0], p[1], p[2]]).collect()
}
// Never load an unknown location just to validate the index. A saved
// furnace outside the simulation distance can still be needed on restart.
fn still_owned(host: &dyn Host, level: LevelRef, uuid: u128, pos: [i32; 3]) -> bool {
    if !level.is_loaded(host, pos) {
        return true;
    }
    let Some(block) = level.block(host, pos) else {
        return true;
    };
    if Tier::from_block(&block.id(host)).is_none() {
        return false;
    }
    // A block entity can be temporarily unavailable while its chunk loads.
    host.block_entity(level, pos)
        .and_then(|entity| entity.data(host))
        .is_none_or(|data| owner(&data) == Some(uuid))
}

fn prune(host: &mut dyn ServerHost, level: LevelRef, dimension: &str, uuid: u128) {
    let Some(player) = host.player(uuid) else {
        return;
    };
    let Some(mut data) = player.persistent_data(host) else {
        return;
    };
    let Some(Tag::Compound(levels)) = data.get_mut(&INDEX.into()) else {
        return;
    };
    let Some(Tag::IntArray(points)) = levels.get_mut(&dimension.into()) else {
        return;
    };
    // Keep the original order, other dimensions and unrelated player data.
    if !points.len().is_multiple_of(3) {
        return;
    }
    let mut write = 0;
    for read in (0..points.len()).step_by(3) {
        let pos = [points[read], points[read + 1], points[read + 2]];
        if still_owned(host, level, uuid, pos) {
            points[write..write + 3].copy_from_slice(&pos);
            write += 3;
        }
    }
    if write != points.len() {
        points.truncate(write);
        let _ = player.set_persistent_data(host, data);
    }
}

pub fn release(
    host: &mut dyn ServerHost,
    level: LevelRef,
    controller: TicketController,
    owner: TicketOwner,
) {
    for (who, pos, natural) in level
        .mod_forced_chunks(host, controller)
        .unwrap_or_default()
    {
        if who == owner {
            if let Some(chunk) = level.chunk_ref(host, pos) {
                chunk.set_mod_forced(host, controller, who, false, natural);
            }
        }
    }
}
pub fn wireless_load(
    host: &mut dyn ServerHost,
    level: LevelRef,
    consumer: [i32; 3],
    source: [i32; 3],
) {
    let Some(&controller) = WIRELESS.get() else {
        return;
    };
    let wanted = [source[0] >> 4, source[2] >> 4];
    let owner = TicketOwner::Block(consumer);
    for (who, pos, natural) in level
        .mod_forced_chunks(host, controller)
        .unwrap_or_default()
    {
        if who == owner && pos != wanted {
            if let Some(c) = level.chunk_ref(host, pos) {
                c.set_mod_forced(host, controller, who, false, natural);
            }
        }
    }
    if let Some(c) = level.chunk_ref(host, wanted) {
        c.set_mod_forced(host, controller, owner, true, false);
    }
}
pub fn ready(host: &mut dyn ServerHost, pos: [i32; 3], e: &ModBlockEntityView<'_>) -> bool {
    let Some(who) = owner(&e.nbt) else {
        return false;
    };
    let Some(level) = host.level(host.dimension()) else {
        return false;
    };
    let online = level
        .online_players(host)
        .unwrap_or_default()
        .iter()
        .any(|p| p.uuid() == who);
    if !online {
        return false;
    }
    track(host, pos, who);
    let now = level.game_time(host).unwrap_or(0);
    let mut count = 1;
    let mut generators = Vec::new();
    for point in positions(host, host.dimension(), who) {
        if let Some(&controller) = RAINBOW.get() {
            if let Some(c) = level.chunk_ref(host, [point[0] >> 4, point[2] >> 4]) {
                c.set_mod_forced(host, controller, TicketOwner::Entity(who), true, false);
            }
        }
        if point == pos {
            continue;
        }
        let Some((_, mut other)) = inventory::snapshot(
            host,
            BlockSide {
                level,
                pos: point,
                side: None,
            },
        ) else {
            continue;
        };
        let other = ModBlockEntityView::new(&mut other);
        if owner(&other.nbt) != Some(who) || mode(host, &other) != MachineMode::Generator {
            continue;
        }
        let Some(tier) = Tier::from_block(other.id()) else {
            continue;
        };
        if tier == Tier::Rainbow {
            count += 1;
        }
        let fresh = matches!(other.nbt.get(&("GeneratorLastTick").into()),Some(Tag::Long(t)) if *t>=now.saturating_sub(1));
        generators.push(GeneratorPresence {
            tier,
            running: fresh && number(&other.nbt, "GeneratorRemaining") > 0,
            energy: number(&other.nbt, "energy").max(0) as u32,
            capacity: config::energy_capacity(tier),
        });
    }
    energy_rules::rainbow_ready(online, count, &generators)
}
pub fn maintenance(host: &mut dyn ServerHost, level: LevelRef) {
    if let Some(&controller) = WIRELESS.get() {
        let now = level.game_time(host).unwrap_or(0);
        for (who, pos, natural) in level
            .mod_forced_chunks(host, controller)
            .unwrap_or_default()
        {
            let valid = if let TicketOwner::Block(point) = who {
                host.block_entity(level,point).and_then(|b|b.data(host))
                .is_some_and(|d|matches!(d.get(&("WirelessLoadTick").into()),Some(Tag::Long(t)) if *t>=now.saturating_sub(1)))
            } else {
                false
            };
            if !valid {
                if let Some(c) = level.chunk_ref(host, pos) {
                    c.set_mod_forced(host, controller, who, false, natural);
                }
            }
        }
    }
    if let Some(&controller) = RAINBOW.get() {
        let mut tickets = BTreeMap::<_, Vec<_>>::new();
        for (who, chunk, natural) in level.mod_forced_chunks(host, controller).unwrap_or_default() {
            tickets.entry(who).or_default().push((chunk, natural));
        }
        // Sweep online owners once a second, even without a Rainbow. This
        // also repairs saves made before removed furnaces were untracked.
        let sweep = level.game_time(host).is_some_and(|t| t % 20 == 0);
        if !sweep && tickets.is_empty() {
            return;
        }
        let Some(dimension) = level.dimension().id(host) else {
            return;
        };
        let online: BTreeSet<_> = level.online_players(host).unwrap_or_default()
            .into_iter().map(|player| player.uuid()).collect();
        if sweep {
            for &uuid in &online {
                prune(host, level, &dimension, uuid);
            }
        }
        for (who, held) in tickets {
            let mut wanted = BTreeSet::new();
            let mut active = false;
            if let TicketOwner::Entity(uuid) = who
                && online.contains(&uuid)
            {
                for p in positions(host, &dimension, uuid) {
                    wanted.insert([p[0] >> 4, p[2] >> 4]);
                    if !active && level.block(host, p)
                        .is_some_and(|block| block.id(host) == Tier::Rainbow.block_id())
                    {
                        active = inventory::snapshot(host, BlockSide { level, pos: p, side: None })
                            .is_some_and(|(_, mut e)| {
                                let e = ModBlockEntityView::new(&mut e);
                                owner(&e.nbt) == Some(uuid) && mode(host, &e) == MachineMode::Generator
                            });
                    }
                }
            }
            for (chunk, natural) in held {
                // One ticket covers every owned furnace in this chunk.
                if (!active || !wanted.contains(&chunk))
                    && let Some(c) = level.chunk_ref(host, chunk)
                {
                    c.set_mod_forced(host, controller, who, false, natural);
                }
            }
        }
    }
}
