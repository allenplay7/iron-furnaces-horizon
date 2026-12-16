# Stopped-save test on December 17, 2026 (Brisbane)

[Gameplay receipt](migration-033-034.json) from test commit `44d004e0a6e91eddd6974caf81344942597efd21`. This was a local Linux x86-64 dedicated test under WSL2 (Ubuntu 22.04), with verified Windows preparation, Python 3.12, no client and no personal world. It covers the generated fixture only. Keep backups and use a copy. The 0.3.2 project-ID change, in-place player upgrades and saves from other ports remain unverified.

| Input | Old | New |
| --- | --- | --- |
| Public release | [0.3.3](https://github.com/allenplay7/iron-furnaces-horizon/releases/tag/foundry-v0.3.3) | [0.3.4](https://github.com/allenplay7/iron-furnaces-horizon/releases/tag/foundry-v0.3.4) |
| Source | a4f7f64fb1fb83bf5651259679ccc3cd2f361621 | 995647e75309a120018efa79efe939460aa51c56 |
| Signed Nightly | nightly-2026-11-22-f1bb66f | nightly-2026-12-13-7ec3f5b |
| Signed Linux launcher | 0.2.109 | 0.2.110 |
| Launcher archive SHA-256 | def1febd8f1a30f108d81ae321b9b687d4971150489cc9b4ab8fff4317d8b145 | 1d5b42bde5f8bf3618e179ef718f50a1eeea61144519d13cf8ce0e063750d0ab |
| Windows game archive SHA-256 | 479c3b70c2a7f2b83b86489d6686d6ce5a9dad7334ac3349eb383c6d637adfe5 | 9d02f11c2b515c435fe0e4b9a08ad449d747d49fa6e52550408fcf1fabd77ab2 |

## Reproduction notes

1. Check both release digests in the receipt. Keep each archive unchanged. Verify each version-bound Nightly signature, SDK signature and launcher signature using the release key and message format in the hosted gameplay workflow. Check the SDK and Nightly copies of sdk.json match. Keep the signed game and exact SDK indexes in separate directories in an isolated launcher mirror.
2. The historical Windows archive, signed sums and index were available in an old test cache. Reverify the original ZIP and extract it afresh. Compare the research locks with the respective source revisions. The canonical Minecraft 26.3 manifest, client and server pins agree. The sets of alternative manifests differ. Fetch the original inputs once and run each matching preparer separately with explicit --java-home using portable Temurin 25.0.5.1+2. The Windows JDK ZIP SHA-256 was 849d380ab0a64d9098e7d3a2de28beb73841c3b255c8284f019ccd8748c5eb5b.
3. In the isolated Linux launcher home, use the old prepared Windows installation as the base for the old signed Linux server slices. The current base used the signed Linux archive and its corresponding Windows-prepared resources. Each launcher checked readiness and built the Linux engine with native-build --server-output from its respective extracted mod. No Windows executable was used to run a Linux server. The newer launcher rejected the old development feature (E_NATIVE_FEATURES), so the old release used its original 0.2.109 launcher. No manifest was edited.
4. Run tools/test_foundry_save_migration.py with --old-engine, --new-engine, the two exports' respective --old-resources and --new-resources directories, --old-package, --new-package and a fresh --run-dir. Use --accept-eula only if accepted. The script verifies each native manifest and mod source digest, starts the old server, checks a same-version restart, hashes and copies only the stopped world, then loads that copy on the new engine. The original 25 files still matched after four new-version restarts.

The receipt records the two SDK pins, package digests, executable and manifest hashes, required resource hashes and observations. The server exports were built locally. No worlds, prepared resources, SDK binaries or account data are published.
