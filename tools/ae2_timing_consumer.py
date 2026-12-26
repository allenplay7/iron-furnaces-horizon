# SPDX-License-Identifier: LGPL-3.0-or-later
"""Optional test-only consumer of Foundry timing in AE2's send_processing."""
from pathlib import Path


def add_timing_consumer(dest: Path, version="0.3.5-dev.5"):
    manifest = dest / "horizon-mod.toml"
    with manifest.open("a", encoding="utf-8", newline="\n") as f:
        f.write(f'\n[dependencies]\nironfurnaces_foundry = "={version}"\n')
    source = dest / "src/autocrafting.rs"
    data = source.read_bytes()
    newline = b"\r\n" if b"\r\n" in data else b"\n"
    before = b"        for side in Direction::ALL {" + newline + b"            let target = neighbor(provider, side);"
    after = b"""        let mut sides = Direction::ALL;
        // QA consumer. Keep non-Foundry positions and equal-time ties stable.
        // Never skip the network's original capability/transaction checks.
        let mut inputs = pattern.input.iter();
        if let (Some((key, count)), None) = (inputs.next(), inputs.next()) {
            let stack = stack_for_key(host, key, 1)?;
            let mut candidates = Vec::new();
            for (index, &side) in sides.iter().enumerate() {
                let target = neighbor(provider, side);
                if let Some(time) = ironfurnaces_foundry::automation::processing_time(
                    host, level, target, &stack, u32::try_from(count).ok()?,
                ) {
                    candidates.push((index, side, time.nominal_ticks));
                }
            }
            if candidates.len() > 1 {
                let mut ordered = candidates.clone();
                ordered.sort_by_key(|entry| entry.2);
                for ((index, _, _), (_, side, _)) in candidates.into_iter().zip(ordered) {
                    sides[index] = side;
                }
            }
        }
        for side in sides {
            let target = neighbor(provider, side);""".replace(b"\n", newline)
    if data.count(before) != 1:
        raise ValueError("Unexpected processing dispatch implementation")
    source.write_bytes(data.replace(before, after))
