# Plan

| step | status |
|---|---|
| 0. disc copied | done - disc/ holds the cue + 11 tracks, source drive untouched |
| 0b. local model under Tessel | done - qwen4 desktop mode: 23.4 s load, 62-66 tok/s |
| 1. read psxrecomp docs | done - qwen4 child, 6 pages; BUILDING.md is the only Linux source |
| 2. build framework + OpenBIOS runtime | done - on Cybertron, psxrecomp HEAD e49a2b8, 5 local patches |
| 3. build a known-good title first | skipped - no second disc on the box; the boot below is the validation instead |
| 4. open the Warhawk disc (SYSTEM.CNF -> SLUS id, sha256) | done - SCUS-94305 |
| 5. scaffold game project, first boot, read interpreter log | done - boots into the game, 99.977% native |
| 6. grind: overlays, GTE, GPU commands, CD audio, MDEC | in progress - a level plays, CD audio works |

## Disc identity (step 4)

- `SYSTEM.CNF`: `BOOT = cdrom:SCUS_943.05;1`, `TCB = 4`, `EVENT = 16`, `STACK = 801FFFF0`
- Boot EXE `SCUS_943.05` at LBA 24, 645 120 bytes; serial `SCUS-94305`; 11 tracks, MODE2/2352 data track
- `text 0x9D000`, `load 0x800F18B8`, `entry 0x80107784`, stack `0x801FFFF0`
- sha256 track 01 `aab2ceb4aacbf7f05d57ca2148c95e8106eea5a1ecfa3a016aaa7f40a42a7975`
- sha256 cue `bc2791225beb6f88af4c68a2c55797a2f6dd8c604bc3e1921a08c4afb3974c12`
- Root: 10 level archives `RM*.44D`, `WHLEVEL1`, `WHLEVEL2`, `CREDITS` (TIM + STR video), `BLANK.44D`
- `tools/inspect_disc.py` (this repo) prints the ISO tree, SYSTEM.CNF and the track hashes

## Step 5 result - generation and first boot (2026-12-10)

Scaffolded with the framework's own entry, into this repo:

```sh
python3 psxrecomp/tools/title.py add --project-root . --disc "disc/<disc>.cue" --jobs 6
python3 psxrecomp/tools/title.py build --project-root . --mode quick \
  --disc "disc/<disc>.cue" --jobs 4 \
  --cmake-arg=-DSDL_X11_XSCRNSAVER=OFF --cmake-arg=-DPSX_REWIND=OFF --cmake-arg=-DPSX_NETPLAY=OFF
```

- `game.toml` + `seeds/ghidra_funcs.txt` (1 384 seeds) written by `probe_disc.py`, no warnings.
- Generation: 175 shards, 6 023 071 lines of C, 2 399 dispatch entries, code-range manifest.
- Build: 1 120 ninja steps in quick mode, binary `build/quick/Warhawk_-_The_Red_Mercury_Missions`.
- Boot: BIOS phase ends at `game_entry` frame 177, OpenGL 3.3 context on the 2070 SUPER, 1504 host
  presents in ~36 s, 1680 VBlank telemetry rows, CD reads live (last LBA 3869), XA audio active.
- Guest: **636 934 687 native (99.977%) vs 147 420 interpreted (0.023%)**. The interpreter share is
  the whole of step 6's first lead.

### Two traps worth keeping

- Use ONE framework root. The project vendors `psxrecomp/` as a submodule; driving the build from a
  separate standalone checkout mixes emitter caches and configure fails with a source-mismatch. Run
  `psxrecomp/tools/title.py` from the project.
- The title build needs the same three switches as the framework runtime build
  (`SDL_X11_XSCRNSAVER=OFF`, `PSX_REWIND=OFF`, `PSX_NETPLAY=OFF`): this host lacks the XScreenSaver
  headers and neither `retcomm-rbengine` nor `recomp-net` is initialised.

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

Applied to the standalone framework tree only; the vendored `psxrecomp/` submodule is unpatched and
builds fine because the title build does not compile the test targets. Re-apply after any framework
update; drop each hunk once upstream carries it.

## Environment notes

- Cybertron is Nobara 44 (Fedora), not Debian; the docs' `apt` line does not apply. Missing dev
  headers are the whole story on this host; install with
  `sudo dnf install -y alsa-lib-devel pipewire-devel pulseaudio-libs-devel libXScrnSaver-devel`.
- **Silent game = silent SDL, not a broken recompilation.** Without those headers the bundled SDL3
  builds with only `SDL_AUDIO_DRIVER_DUMMY`/`DISK`, and the runtime plays nothing while printing no
  error at all. With them the stream appears on the sound server and `[audiodiag] fill` rises to
  ~100-130 ms. Check `grep SDL_AUDIO_DRIVER build/quick/_deps/sdl3-build/**/SDL_build_config.h`
  before blaming the game.
- `libXScrnSaver-devel` also makes `-DSDL_X11_XSCRNSAVER=OFF` unnecessary; the current build passes
  without it.
- Vulkan still builds as a software stub (no `vulkan-loader-devel`/`glslc`), unrelated to sound.
- Build with `CMAKE_BUILD_PARALLEL_LEVEL=4..6` while qwen4 is loaded: peak 25 of 31 GB RAM, no OOM.
  A full -j16 build also finished with qwen4 up, but 4-6 is the safe default.
- Box (4 cores, 15 GB, no compiler, no sudo) is not a usable build host - compiles stay on Cybertron.
- No Xvfb on Cybertron; the runtime refuses to start without a real display, so a boot test needs
  `DISPLAY=:0` (opens a window on the desktop) - `SDL_VIDEODRIVER=dummy` ends at `start refused
  (video_init)`.

## 24-bit FMV black bar on the right (fixed 2026-12-10)

Symptom: 23 px of black on the right during 24-bit FMV only (menu/gameplay clean).
Measured on a presented frame: 960x720 window, content 0..936 (937 px). Not scaling -
`video_info` reports `display_w=320`, `drawable_w=960`, exactly 3x.

Cause: `gpu_depth24_stage_scanout()` black-fills the trailing RGB columns that
`gpu_depth24_rgb_limit()` believes no CPU->VRAM upload covered. That margin exists for
Mortal Kombat's crawl (~8 px of stale VRAM), and Warhawk trips the same 8 px. The
columns are not stale: the guest VRAM frame is full width (320 columns of content,
no discontinuity at column 312), so the margin cropped real picture.

Fix: the margin now defaults **off** in this build (13 lines in `runtime/src/gpu.c`); set
`PSX_D24_TRAILING_MARGIN=1` to restore the historic behaviour for a title that needs it, so the
MotK case is still one env var away. Saved as `patches/psxrecomp-depth24-trailing-margin.patch` and
applied in the vendored submodule. Verified: presented frame 0..959, 0 px strip, launching the
binary directly with no environment variable. `run.sh` takes `launcher` as its first argument for
the disc picker, otherwise boots straight in.

## Pause on focus loss (2026-12-10)

Covering or unfocusing the window broke the audio up: with vsync gating presents, the frame loop
stalled while the sink drained, inserting repeated multi-second silences (measured: 2 underruns and
a 3.0 s gap in a 16 s occlusion). Turning vsync off fixed it by fixing the pacer, but tearing is a
worse answer than pausing.

The runtime already had a vetted pause path - `psx_host_pause_push` / `psx_host_pause_pop` in
`host_overlay.c`, used by the debug server, serviced by `host_pause_loop` which freezes the guest at
a vblank present and pauses audio. Focus loss now pushes it, focus gain pops it.

**The bug worth remembering:** the first attempt paused but never resumed. `host_pause_loop` runs its
own `SDL_PollEvent` pump while the guest is paused, so it consumed the focus-gained event before
`drain_host_events` could see it. The resume handler has to live in *both* pumps. Verified after the
fix: 20 s focused + 8 s paused + 15 s focused = 2149 frames, exactly 35 s of guest time, 0 underruns.

Shipped as v0.1.2; v0.1.1 deleted. v0.1.2 scanned 2026-12-10 17:47 UTC: 1/64, the same single generic heuristic as before (unsigned,
never-seen binary - not a signature). Page:
https://www.virustotal.com/gui/file/a42d3a0a819865a81f621c5bc71904d02c2cff4c65467d38677f90d6f614511b
Do not rebuild in response; a new hash restarts the scan from zero.

## Portability: the glibc floor (2026-12-10)

The first public AppImage (v0.1.0) required **GLIBC_2.43**: it was built on Fedora 44, so it only
ran on Fedora 44. VirusTotal's sandbox proved it by failing to execute the file at all
(`GLIBC_2.43 not found` in libc.so.6). Anyone on Ubuntu or Debian would have hit the same wall.

Fix: build inside `docker.io/library/debian:12` (gcc 12.2, cmake 3.25, python 3.11, glibc 2.36).
The resulting binary needs **GLIBC_2.35**, which covers Ubuntu 22.04+, Debian 12+, Fedora 36+,
Mint 21+.

- Container needs `libxtst-dev` and `libxkbcommon-x11-dev` in addition to the obvious dev headers;
  without them SDL's configure dies on the XTEST check (`Couldn't find dependency package for
  XTEST`), a dependency that only exists on Fedora because the host already had it.
- Packaging must run under `xvfb-run -a` inside the container (the PGO training boot opens a hidden
  window and still needs a display).
- Verified by running the packaged AppImage **inside the Debian 12 container** with software GL
  (Mesa llvmpipe): reaches `bios phase: end=game_entry frame=178`.
- The AppImage passes a relative `--disc` through its install directory, so an absolute path is
  needed when testing from outside the repo.

v0.1.2 carries this build (the focus-pause work came after it, same container); v0.1.0 and v0.1.1 were
deleted (release + tag) rather than left as traps.

**Lesson:** a native build fixes the binary's minimum glibc to the host's. That single fact decides
whether a release is usable by anyone else, and it is invisible on the machine you built it on.

## Release packaging (2026-12-10)

**Status: shipped and verified end to end.** The `v0.1.0` AppImage was run from the packaged file on
the player's own desktop: launcher opens, disc picker takes the cue, a level plays with CD audio, the
FMV has no black bar, and alt-tabbing does not break the audio.

`package_title_release.sh --channel public` now produces a working 13 MB AppImage, but it took four
framework-level fixes, all in the fork:

1. `PSX_PACKAGE_BIOS_STEMS` - the packager hardcoded `OpenBIOS;SCPH1001` and refused any title
   without a retail dump.
2. `psx.enhancement.hd-textures` added to `PUBLIC_FORBIDDEN_MODS` - the public audit rejects
   asset-replacement packs.
3. Build with `-DCMAKE_DISABLE_FIND_PACKAGE_OpenSSL=ON` (in `packaging/release.toml`) - OpenSSL is
   optional for the portable SHA-256, and linuxdeploy was bundling `libcrypto`.
4. `package_appimage.sh` no longer ships linuxdeploy's bundled libraries at all.

**The trap worth remembering:** the AppImage segfaulted with no output while the very same binary
ran fine from the build tree. The core said SIGSEGV inside `_dl_init` at a fixed offset - first in
the bundled `libcrypto.so.3`, then in `libXau.so.6` after removing OpenSSL. Same offset in different
libraries means the bundled set itself is bad, not any one dependency. Removing every bundled library
made it boot, so the AppImage now uses system desktop libraries. Always run the packaged artifact,
not just the build tree: packaging can break what builds.

## Step 6 progress - gameplay (2026-12-10)

First real play session, release build, closed normally (`exit_origin: sdl_window_close`):

- 10 250 frames, **99.991% native**, 369 144 interpreted.
- `interp_unsupported.midblock_count = 0` - no unimplemented instruction caused a fallback.
- `autocompile_degraded = 0`, no disc warning, no start refusal, no crash.
- CD audio plays (XA streaming confirmed in telemetry: 1 821 frames, 2 251 distinct LBAs);
  no visual or audio artifacts reported by the player.

What this establishes: levels load and play through the guest's own CD/overlay code - the
`RM*.44D` archives do **not** need AOT sharding to run, only to be fast. The overlay toolchain is a
performance/long-term path, not a prerequisite.

Still open for step 6: full playthrough coverage (a level is not the game), the 0.37M interpreted
instructions per session are untriaged (no PCs recorded), and "correct-looking" is not "identical" -
accuracy needs reference comparison, which no counter can do.

## Known constraints

- 11-track disc: data track plus CD audio, runtime must fake Red Book playback.
- psxrecomp bundles OpenBIOS, so no retail BIOS dump is needed.
- 1995 SingleTrac binary: expect early-toolchain quirks and heavy GTE/3D use.
- **The menu music / engine drone loops by design.** Confirmed against a reference recording of
  the retail game - not a stuck buffer. Do not chase it.
- Real audio defect, still open: hitting Start stalls the disc load, the 180 ms ring drains, and a
  `underrun ... silence=170.7 ms` gap is inserted. Raising the audio buffer absorbs it.
- **Occluded/unfocused window = audio breakup, and vsync is the lever.** With `[video] vsync = "on"`
  the frame loop is gated on presents (`present cadence: driver vsync`), so when another window
  covers it the loop stalls, the SPU stops producing, and the ring drains: measured 2 underruns with
  a 3.0 s inserted silence in a 16 s occlusion (the user's own session hit 20). With
  `vsync = "off"` the pacer becomes `wall-clock` and the same test gives 0 underruns. Tradeoff is
  possible tearing. This build's `settings.toml` is set to `off`.
- `pw-record --target <sink>.monitor` on Cybertron records bit-zero even with a known tone playing,
  so monitor capture is useless here for audio evidence. Use the runtime's own PCM tap
  (`audio_trace_pcm`, `AUDIO_TAP_HOST`) if audio needs to be measured objectively.

## Delegation split (agreed 2026-12-10)

qwen4 (local, `:8087`) takes the bulk documents and logs; judgment and debugging stay with the
parent session. Children get explicit context: they know nothing of the conversation that spawned them.

| task | who | volume |
|---|---|---|
| read psxrecomp docs, return the exact command sequence | qwen4 child | done, 6 min / 6 calls |
| build framework + BIOS runtime | parent | done |
| build a known-good title | parent | skipped, see step 3 |
| log triage - normalise thousands of interpreter lines, group by failure class | qwen4 child | next |
| skim generated C (~150k lines per game) | qwen4 child | 1 call, if it earns it |
| design calls, config edits, GTE/GPU debugging, anything with a real failure | parent | - |

### Two limits

- **Contention, not load.** qwen4 holds ~20 GB of system RAM and pins 10 of 16 cores. Never run a
  child while `ninja` is compiling - both slow down. Sequence them. Compiles run at `-j4..6`.
- **No fallback.** If `:8087` is down a child dies with a provider error; nothing quietly bills the
  paid model. Start qwen4 when needed, stop it after, and prove the stop (card back to ~0.7 GB).
