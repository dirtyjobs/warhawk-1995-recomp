# Plan

| step | status |
|---|---|
| 0. disc copied | done - disc/ holds the cue + 11 tracks, source drive untouched |
| 0b. local model under Tessel | done - qwen4 desktop mode: 23.4 s load, 62-66 tok/s |
| 1. read psxrecomp docs | next |
| 2. build framework + OpenBIOS runtime | todo |
| 3. build a known-good title first | todo |
| 4. open the Warhawk disc (SYSTEM.CNF -> SLUS id, sha256) | todo |
| 5. scaffold game project, first boot, read interpreter log | todo |
| 6. grind: overlays, GTE, GPU commands, CD audio, MDEC | todo |

## Known constraints

- 11-track disc: data track plus CD audio, runtime must fake Red Book playback.
- psxrecomp bundles OpenBIOS, so no retail BIOS dump is needed.
- 1995 SingleTrac binary: expect early-toolchain quirks and heavy GTE/3D use.

## Delegation split (agreed 2026-12-10)

qwen4 (local, `:8087`) takes the bulk documents and logs; judgment and debugging stay with the
parent session. Children get explicit context: they know nothing of the conversation that spawned them.

| task | who | volume |
|---|---|---|
| read psxrecomp docs, return the exact command sequence | qwen4 child | 1 call, ~30k in, ~2k out |
| build framework + BIOS runtime | parent | iterative, compiler output |
| build a known-good title | parent | same |
| log triage - normalise thousands of interpreter lines, group by failure class | qwen4 child | 1-2 calls, the bulk of its work |
| skim generated C (~150k lines per game) | qwen4 child | 1 call, if it earns it |
| design calls, config edits, GTE/GPU debugging, anything with a real failure | parent | - |

Total: 3-6 child calls across the whole first phase, each a few minutes. Not a distributed workload.

### Two limits

- **Contention, not load.** qwen4 pins 10 of 16 cores. Never run a child while `ninja` is compiling -
  both slow down. Sequence them.
- **No fallback.** If `:8087` is down a child dies with a provider error; nothing quietly bills the
  paid model. Start qwen4 when needed, stop it after, and prove the stop (card back to ~0.7 GB).
