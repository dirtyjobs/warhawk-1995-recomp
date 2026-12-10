# Plan

| step | status |
|---|---|
| 0. disc copied | done - disc/ holds the cue + 11 tracks, source drive untouched |
| 0b. local model under Tessel | done - qwen4 desktop mode: 23.4 s load, 62-66 tok/s |
| 1. read psxrecomp docs | done - qwen4 child, 6 pages; BUILDING.md is the only Linux source |
| 2. build framework + OpenBIOS runtime | done - on Cybertron, psxrecomp HEAD e49a2b8, 5 local patches |
| 3. build a known-good title first | next |
| 4. open the Warhawk disc (SYSTEM.CNF -> SLUS id, sha256) | todo |
| 5. scaffold game project, first boot, read interpreter log | todo |
| 6. grind: overlays, GTE, GPU commands, CD audio, MDEC | todo |

## Step 2 result (2026-12-10)

Framework at `~/Projects/psxrecomp` on Cybertron, HEAD `e49a2b8`.

```sh
git clone https://github.com/RetroPortingToolKit/psxrecomp.git
git -C psxrecomp submodule update --init -- external/shared-cores
cmake -S recompiler -B recompiler/build -G Ninja -DCMAKE_BUILD_TYPE=Release
cmake --build recompiler/build
cmake -S runtime -B runtime/build -G Ninja -DCMAKE_BUILD_TYPE=Release \
      -DPSX_RECOMP_UI=OFF -DPSX_NETPLAY=OFF -DPSX_REWIND=OFF -DSDL_X11_XSCRNSAVER=OFF
tools/regen_bios.sh --runtime-build runtime/build --config bios/OpenBIOS.toml
cmake --build runtime/build --target psx-runtime
```

- Tools: `recompiler/build/psxrecomp-{bios,game,analyze,toml}`.
- OpenBIOS: 651 functions, 17 526 instructions, 3 990 dispatch entries; 4 functions skipped and
  named by the emitter (Phase-1a translator gaps).
- Runtime: `runtime/build/PSXRecomp`, a BIOS-only executable with `bios/openbios.bin` staged beside
  it. It loads OpenBIOS and reaches the renderer, then stops at `SDL_Init: No available video
  device` - expected when run over ssh without a display.
- `ctest` in `recompiler/build`: 164 of 207 pass. The 43 failures are upstream Python
  source-assertion tests (e.g. `mod_owned_display_controls` wants launcher frame interpolation off),
  not build breakage. Do not spend debugging time on them yet.

## Local patches to psxrecomp

`patches/psxrecomp-head-build-fixes.patch` - HEAD does not build clean on a fresh clone. Five files,
22 lines:

- `cmake/psx_sha256_file.cmake` - add the recomp-mod-core include dir; the header is
  `<recomp_mod/sha256.h>` and stand-alone test targets inherit nothing.
- `recompiler/CMakeLists.txt` - pull in recomp-mod-core and link `recomp-mod-core::hash` into
  `disc_identity_test`, whose undefined `rmod_sha256_*` symbols stop the default build.
- `runtime/tests/test_interp_load_delay.c`, `test_draw_distance_interp.c`,
  `test_ws_cull_edge_interp.c` - add the `psx_interpreted_instruction_check` link stub the sibling
  test `test_break_guest_vector_interp.c` already carries.

Re-apply after any psxrecomp update; drop each hunk once upstream carries it.

## Environment notes

- Cybertron is Nobara 44 (Fedora), not Debian; the docs' `apt` line does not apply. Neither Cybertron
  nor Box has passwordless sudo, so missing dev headers stay missing - SDL is built from the pinned
  release archive, and Vulkan builds as a software stub (no SDK/glslc).
- Build with `CMAKE_BUILD_PARALLEL_LEVEL=6` while qwen4 is loaded: peak 24 of 31 GB RAM, no OOM.
  A full -j16 build also finished with qwen4 up, but -j6 is the safe default.
- Box (4 cores, 15 GB, no compiler, no sudo) is not a usable build host - compiles stay on Cybertron.
- The runtime needs a display; a boot smoke test over ssh always stops at SDL_Init.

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
  both slow down. Sequence them. Compiles run at `-j6`; qwen4 stays loaded for delegation.
- **No fallback.** If `:8087` is down a child dies with a provider error; nothing quietly bills the
  paid model. Start qwen4 when needed, stop it after, and prove the stop (card back to ~0.7 GB).
