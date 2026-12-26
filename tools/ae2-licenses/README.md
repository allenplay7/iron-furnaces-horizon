# Optional AE2 testing adapter

The source changes in [ae2-preview8.patch](../ae2-preview8.patch) apply to
[gtlux34/ae2-horizon preview.8](https://github.com/gtlux34/ae2-horizon/tree/94a3b27debcfff2460dd68ed9f307c0c34e22d79).
They adapt the Rust source to Horizon c666da0 on December 22, 2026. The patch
is provided under LGPL-3.0-or-later, with the upstream notice and license texts
in this directory. It changes API bindings and UI slot representation in a
separate test build. The partner's artwork is obtained from that checkout only.
The optional [timing consumer](../ae2_timing_consumer.py) adds a dependency
on Foundry in a second local test variant. It changes the search order for
processing targets on December 22, 2026 under the same LGPL-3.0-or-later
terms. The Foundry package contains no adapter code or partner artwork.
