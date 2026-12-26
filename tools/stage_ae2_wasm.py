"""Stage a private AE2 preview.8 compatibility test on the signed c666da0 SDK.

The provider-only API keeps item and energy acquisition on the server.
It cannot publish separate read-only discovery callbacks on this Nightly.
The SDK, original checkout and Foundry package are never edited.
"""
import argparse
from pathlib import Path

from stage_ae2_preview import export_sources


def stage(source, dest):
    export_sources(source, dest, ("Cargo.lock", "README.md"))
    with (dest / "Cargo.toml").open("a", encoding="utf-8", newline="\n") as cargo:
        cargo.write('\n[package.metadata.horizon]\nsdk = "c666da0ce8ba97d5542e9d321d40f9df10455e29"\n')
    for name in ("Cargo.toml", "horizon-mod.toml", "Cargo.lock"):
        file = dest / name
        data = file.read_bytes()
        old = b'version = "0.8.6-preview.8"'
        if data.count(old) != 1:
            raise ValueError(f"Unexpected version in {name}")
        file.write_bytes(data.replace(old, b'version = "0.8.6-preview.8+foundry.6"'))

    def sub(name, start, end, new):
        file = dest / "src" / name
        text = file.read_text(encoding="utf-8")
        if text.count(start) != 1:
            raise ValueError(f"Unexpected provider registration in {name}")
        i = text.index(start)
        j = text.index(end, i) + len(end)
        file.write_text(text[:i] + new + text[j:], newline="\n", encoding="utf-8")

    sub('crystal_processing.rs','    registrar.block_capability_before_game(&ITEMS,','\n    });','''    struct ChargerItems(BlockKey, Recipes);
    impl BlockCapabilityProvider<dyn ResourceHandler<ItemResource>> for ChargerItems {
        fn provide(&self, host: &mut dyn ServerHost, at: BlockSide)
            -> Option<Box<dyn ResourceHandler<ItemResource>>> {
            if at.level.block(host, at.pos)? != self.0 { return None; }
            let entity = host.block_entity(at.level, at.pos)?;
            Some(Box::new(ChargerPort { entity, rules: self.1 }))
        }
    }
    registrar.provide_block_capability(ITEMS.name, &key, true,
        BlockProviderOf::ResourceHandlerItemResource(std::sync::Arc::new(ChargerItems(key, rules))));''')
    sub('crystal_processing.rs','        registrar.block_capability_before_game(&ENERGY,','\n        });','''        struct PowerFace(BlockKey, bool);
        impl BlockCapabilityProvider<dyn EnergyHandler> for PowerFace {
            fn provide(&self, host: &mut dyn ServerHost, at: BlockSide)
                -> Option<Box<dyn EnergyHandler>> {
                if at.level.block(host, at.pos)? != self.0 { return None; }
                let side = at.side?;
                let state = at.level.block_state(host, at.pos)?;
                let states = host.block_states();
                let facing = state.property(&states, "facing").ok().flatten().unwrap_or("up");
                if accepts_power(facing, self.1, side) { return None; }
                Some(Box::new(EmptyEnergyHandler))
            }
        }
        registrar.provide_block_capability(ENERGY.name, &key, true,
            BlockProviderOf::EnergyHandler(std::sync::Arc::new(PowerFace(key, id == CHARGER))));''')
    sub('inscriber.rs','    registrar.block_capability_before_game(&ITEMS,','\n    });','''    struct InscriberItems(BlockKey, Machine);
    impl BlockCapabilityProvider<dyn ResourceHandler<ItemResource>> for InscriberItems {
        fn provide(&self, host: &mut dyn ServerHost, at: BlockSide)
            -> Option<Box<dyn ResourceHandler<ItemResource>>> {
            if at.level.block(host, at.pos)? != self.0 { return None; }
            let entity = host.block_entity(at.level, at.pos)?;
            let machine = Machine(self.1.0.clone(), self.1.1);
            Some(Box::new(Automation { machine, side: at, entity }))
        }
    }
    registrar.provide_block_capability(ITEMS.name, &block, true,
        BlockProviderOf::ResourceHandlerItemResource(Arc::new(InscriberItems(block, Machine(rules, speed)))));''')
    with (dest / "NOTICE").open("a", encoding="utf-8", newline="\n") as f:
        f.write('\nLocal compatibility test for Horizon c666da0. Adapted API calls and direct server capability providers. Separate read-only discovery callbacks are unavailable.\n')


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    stage(args.source.resolve(), args.destination.resolve())
