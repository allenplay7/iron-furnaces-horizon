# Review path for the offline dev.14 candidate

The comparison uses the public main commit `046c4acbcdfa1957318e24b6fe9a9f89258ebc26` and the local wall-test commit `cadb840242d899ecb39d306a46c8512fa37d28e5`. The follow-up changes here add power recovery, save preflight checks and Linux workflow routing. The player package is unchanged. All 20 linked pull requests were open drafts at the comparison. No remote merge, review or publication is implied.

## Review order

1. Start with the SDK, dependency graph, mixins, package identity and license notices. Use the [source checks](FOUNDRY-GATES14.md#standalone-source-workflow) and compare the standalone digest against the three native archives in the pack rebuild.
2. Review the recipe and inventory fixes in chronological order from #15 through #17, then the SDK change and Auto Split fixes in #19 and #20. Compare [the correction to sparse container handling](FOUNDRY-DEV5.md) and the current rendered inventory regression.
3. Review the [save upgrade and rollback](FOUNDRY-MIGRATION14.md) separately from the [Windows pack upgrade](FOUNDRY-WINDOWS14.md). The 0.3.2 bridge is a separate disposable server build.
4. Check partner behavior with the exact AE2 and JEI builds and compare #13, #18 and #21. Published WASM and local native tests cover different packages. See [the gameplay checks](FOUNDRY-GATES14.md).
5. Evaluate the accumulated changes against the current base in an isolated checkout. An ancestor can have later edits. A patch match is evidence of an equivalent historical diff, not proof of current runtime behavior. Recheck each draft before making decisions on GitHub. Avoid applying the entire stack a second time.

## Draft comparison

An ancestor is a head reachable from the local comparison commit. Patch match means every remaining non-merge commit on the draft side has an equivalent diff under `git cherry`. Separate means at least one unmatched patch remains. The latter needs individual review even where the candidate has newer behavior.

| Draft | Head | Relationship | Review focus |
| --- | --- | --- | --- |
| [#1](https://github.com/allenplay7/iron-furnaces-horizon/pull/1) | `ab64a4fab6` | Patch match | The December 20 SDK supersedes the original SDK selection. |
| [#2](https://github.com/allenplay7/iron-furnaces-horizon/pull/2) | `6e01ea0f35` | Patch match | Compare the current JEI adapter and actual 45 transfers against the early transfer implementation. |
| [#3](https://github.com/allenplay7/iron-furnaces-horizon/pull/3) | `a53bc0a4dd` | Patch match | Review the current side rules and machine timing under native AE2. |
| [#4](https://github.com/allenplay7/iron-furnaces-horizon/pull/4) | `114805b861` | Ancestor | Preserve retry and restart coverage. |
| [#5](https://github.com/allenplay7/iron-furnaces-horizon/pull/5) | `c29e05125b` | Ancestor | Use the new dedicated Ubuntu job on the review branch. |
| [#7](https://github.com/allenplay7/iron-furnaces-horizon/pull/7) | `1813809919` | Separate | Historical release documentation only. Keep the distinction between the catalog and this local build. |
| [#8](https://github.com/allenplay7/iron-furnaces-horizon/pull/8) | `7b4e8383f1` | Separate | The earlier loopback workflow targets an older SDK. Review the current rendered JEI transfer and peer checks separately. |
| [#9](https://github.com/allenplay7/iron-furnaces-horizon/pull/9) | `63c95a45f9` | Ancestor | The December 13 target remains necessary to read the old release. |
| [#10](https://github.com/allenplay7/iron-furnaces-horizon/pull/10) | `38d1069331` | Ancestor | The GUI atlas fix precedes recipe awards. |
| [#11](https://github.com/allenplay7/iron-furnaces-horizon/pull/11) | `cd967d449f` | Separate | The current migration harness supports direct old-to-dev.14 upgrades. This branch adapts the missing package and snapshot tests. |
| [#12](https://github.com/allenplay7/iron-furnaces-horizon/pull/12) | `c4d8b4a5ab` | Separate | Do not reuse an old publication workflow. Its package pin and release identity are historical. |
| [#13](https://github.com/allenplay7/iron-furnaces-horizon/pull/13) | `7f3a94cbaa` | Separate | The native generator recovery test adapts the old power scenario. Its channel demand is different from the historical WASM pair. |
| [#14](https://github.com/allenplay7/iron-furnaces-horizon/pull/14) | `c51679536f` | Separate | The first part precedes recipe awards. Compare the last two commits separately. See the dev.5 control review. |
| [#15](https://github.com/allenplay7/iron-furnaces-horizon/pull/15) | `fa95b7f1f3` | Ancestor | Review the initial recipe award implementation together with its subsequent timing and filtering corrections. |
| [#16](https://github.com/allenplay7/iron-furnaces-horizon/pull/16) | `b5ebe9c707` | Ancestor | Synchronous awards precede stale bank filtering. |
| [#17](https://github.com/allenplay7/iron-furnaces-horizon/pull/17) | `3bcad54ddd` | Ancestor | Keep stale recipe rejection and the current one-ingot regression. |
| [#18](https://github.com/allenplay7/iron-furnaces-horizon/pull/18) | `0eb722ebef` | Separate | The processing return harness has since acquired a native mode. Do not assume the older published WASM works on this SDK. |
| [#19](https://github.com/allenplay7/iron-furnaces-horizon/pull/19) | `9298fdc31a` | Ancestor | Retain the signed SDK selection. The release artifact digest belongs to dev.2. |
| [#20](https://github.com/allenplay7/iron-furnaces-horizon/pull/20) | `24323b7748` | Separate | The last two commits add inventory diagnostics. The diagnostic script is byte-identical. Inspect the current branch conditions and required results. |
| [#21](https://github.com/allenplay7/iron-furnaces-horizon/pull/21) | `32e8b464af` | Separate | The hosted WASM workflow is absent. The dev.14 native partner tests require different inputs and cannot establish WASM compatibility. |

## Outstanding release evidence

The local preview targets c666da0. The public listing checked during this audit still targets the older December 13 game. Confirm the actual package and Nightly in a clean registry installation after any future catalog update. Keep the older releases intact.

GitHub-hosted results must come from the current submitted commit. No GitHub results are established by local tests. Only the dev.14 review branch gains a push trigger for hosted Linux. The Windows runner allowlist is unchanged. The [tracker](https://github.com/allenplay7/iron-furnaces-horizon/issues/6) includes independent review, release and registry work. The gameplay evidence here uses offline test players and generated saves.
