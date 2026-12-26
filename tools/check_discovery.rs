// SPDX-License-Identifier: Apache-2.0
//! Offline SDK guest codec check. No world, mod loader or partner mod required.
use mod_api::wire::{Reader, Writer, guest};
use mod_api::*;
use std::sync::Arc;

struct Probe;

impl BlockCapabilityDiscovery for Probe {
    fn offers(
        &self,
        _: &dyn LevelHost,
        _: [i32; 3],
        _: Option<Direction>,
        _: BlockState,
        _: Option<BlockEntityRef>,
    ) -> bool {
        false
    }
}

impl BlockCapabilityProvider<dyn EnergyHandler> for Probe {
    fn provide(&self, _: &mut dyn ServerHost, _: BlockSide) -> Option<Box<dyn EnergyHandler>> {
        None
    }
}

impl BlockCapabilityProvider<dyn ResourceHandler<ItemResource>> for Probe {
    fn provide(
        &self,
        _: &mut dyn ServerHost,
        _: BlockSide,
    ) -> Option<Box<dyn ResourceHandler<ItemResource>>> {
        None
    }
}

fn main() {
    let _scope = guest::resource_scope();
    // Exercise the final two parameters of discoverable_block_capability.
    // The acquisition provider must encode successfully for the check to be valid.
    let item = BlockProviderOf::ResourceHandlerItemResource(Arc::new(Probe));
    let energy = BlockProviderOf::EnergyHandler(Arc::new(Probe));
    let mut ok = true;
    for (kind, provider) in [("item", item), ("energy", energy)] {
        let mut writer = Writer::new();
        writer.put_owned(provider);
        assert_eq!(writer.error(), None, "{kind} acquisition control");
        let before = writer.bytes().len();
        assert!(before > 0);
        let discovery: Arc<dyn BlockCapabilityDiscovery> = Arc::new(Probe);
        writer.put_owned(discovery);
        let suffix = &writer.bytes()[before..];
        let id = Reader::new(suffix).take::<mod_api::wire::Id>();
        println!(
            "{kind}: provider={before} discovery={} error={:?} read={:?}",
            suffix.len(),
            writer.error(),
            id.as_ref().map(|_| "id")
        );
        ok &= writer.error().is_none() && suffix.len() == 8 && id.is_ok();
    }
    // Use the SDK's native test transport, never a running game. The test
    // block token belongs only to this fixture. No registry is modified.
    let block = mod_vocab::__private::parts_installation::block_key(0);
    let calls = std::rc::Rc::new(std::cell::RefCell::new(Vec::new()));
    let seen = calls.clone();
    guest::set_transport(Some(std::rc::Rc::new(move |_, bytes| {
        seen.borrow_mut().push(bytes.to_vec());
        Vec::new()
    })));
    let mut client = guest::Guest;
    let reg: &mut dyn Registrar = &mut client;
    reg.block_capability_before_game(&ITEMS, &block, |_, _, _, _, _, _| {});
    reg.block_capability_before_game(&ENERGY, &block, |_, _, _, _, _, _| {});
    guest::set_transport(None);
    let sent = calls.borrow();
    assert_eq!(sent.len(), 2);
    for (bytes, (name, tag)) in sent.iter().zip([("horizon:items", 0), ("horizon:energy", 1)]) {
        let mut input = Reader::new(bytes);
        let key = input.take::<String>().unwrap();
        assert_eq!(input.take::<u32>().unwrap(), 0);
        assert!(input.take::<bool>().unwrap());
        let variant = input.take::<u32>().unwrap();
        assert_eq!((key.as_str(), variant), (name, tag));
        input.take::<mod_api::wire::Id>().unwrap();
        let discovery = input.take::<mod_api::wire::Id>();
        println!(
            "dispatch {key} variant={variant} discovery={:?}",
            discovery.as_ref().map(|_| "id")
        );
        ok &= discovery.is_ok() && input.rest().is_empty();
    }
    if !ok {
        std::process::exit(1);
    }
}
