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
