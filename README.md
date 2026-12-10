# Warhawk: The Red Mercury Missions — native Linux recompilation

**Status: playable.** Boots, plays its FMVs and menu, and runs a level with working CD audio —
about 99.99% of guest instructions execute as compiled C, the rest fall back to the interpreter.
Verified on one level of the US release; a full playthrough has not been done, and nothing has been
compared frame-by-frame against original hardware.

Not affiliated with the rights holders. No game data is included or required beyond your own disc.

## Download

Linux players can grab the packaged build from
[Releases](https://github.com/dirtyjobs/warhawk-1995-recomp/releases): a 16 MB AppImage with the
launcher, OpenBIOS and the diagnostics bundling. It needs your own cue/bin and nothing else — no
retail BIOS.

## What this is

A per-game project for the 1995 PS1 title *Warhawk: The Red Mercury Missions* (US,
`SCUS-94305`), built on **psxrecomp**, a static recompiler that translates the game's MIPS
code into C at build time and links it against a reimplemented PS1 runtime. No existing
decomp or recompilation project covers this game, so it starts from the recompiler itself.

The BIOS side uses OpenBIOS, which ships with the framework — no retail BIOS dump needed.

`PLAN.md` is the running record: what is done, what was measured, what is still open, and
the traps already hit. Read it before changing anything.

## What is not in this repository

No game data. No disc images, no BIOS, no extracted assets, no generated C. `disc/` and
`build/` are gitignored, and every build expects your own copy of the disc.

## Requirements

- A Linux host with gcc/g++ (C++20), cmake 3.20+, ninja, python 3.11+, pkg-config, OpenGL headers.
  Validated on Fedora 44 with gcc 16.2 and cmake 4.3, against an RTX 2070 SUPER.
- On Fedora, the audio and X11 dev headers SDL needs:

  ```sh
  sudo dnf install -y alsa-lib-devel pipewire-devel pulseaudio-libs-devel libXScrnSaver-devel
  ```

  Without them SDL builds with dummy audio only and the game is silently mute, with no error.
- Your own rip of the disc: the 11-track US cue/bin (`WARHAWK - THE RED MERCURY MISSIONS (USA)`),
  in `disc/`.

## Build

```sh
git clone git@github.com:dirtyjobs/warhawk-1995-recomp.git
cd warhawk-1995-recomp
git submodule update --init --recursive

# local framework fixes, until they land upstream
git -C psxrecomp apply ../patches/psxrecomp-head-build-fixes.patch
git -C psxrecomp apply ../patches/psxrecomp-depth24-trailing-margin.patch

python3 psxrecomp/tools/title.py build --project-root . --mode quick \
  --disc "disc/Warhawk - The Red Mercury Missions (USA).cue" --jobs 4 \
  --cmake-arg=-DPSX_REWIND=OFF --cmake-arg=-DPSX_NETPLAY=OFF
```

The first build takes a while: the game translates to 175 C files, about six million lines,
all of it inside `build/` and never committed. `--mode quick` is the fast iteration build;
`--mode release` gives the optimized one you play at speed, but it additionally wants a retail
SCPH1001 BIOS image by default. With OpenBIOS only, declare that backend list explicitly:

```sh
python3 psxrecomp/tools/title.py build --project-root . --mode release \
  --disc "disc/Warhawk - The Red Mercury Missions (USA).cue" --jobs 8 \
  --cmake-arg="-DPSXRECOMP_BIOS_STEMS=OpenBIOS" \
  --cmake-arg=-DPSX_REWIND=OFF --cmake-arg=-DPSX_NETPLAY=OFF
```

`run.sh` prefers `build/release` and falls back to `build/quick`.

If you drive the framework from a second checkout instead of the submodule, emitter caches
collide and configure fails with a source-mismatch. One framework root only.

## Run

```sh
./run.sh            # straight into the game
./run.sh launcher   # launcher: disc picker, video and control settings
```

Keyboard, player 1 (rebindable in `build/quick/keybinds.ini` or the launcher):

| | | | |
|---|---|---|---|
| Arrows — d-pad | `X` — cross | `S` — circle | `Z` — square |
| `A` — triangle | `Q`/`W` — L1/R1 | `E`/`R` — L2/R2 | `Return` — start |

## Local framework patches

Both live in `patches/` and must be re-applied after any `psxrecomp` update:

- `psxrecomp-head-build-fixes.patch` — HEAD does not build clean on a fresh clone: a missing
  shared-core include, a missing link for one test target, and a stub three interp tests lack.
- `psxrecomp-depth24-trailing-margin.patch` — stops the runtime blanking the last 8 columns of
  24-bit FMV frames, which cropped a black bar down the right side of every cutscene.

## Known issues

- Only one level has been played. Save states, later missions, the level the disc's `RM*.44D`
  archives feed, and CD audio transitions between tracks are unverified.
- Pressing Start stalls the disc load and drains the 180 ms audio ring, inserting about 170 ms
  of silence. Cosmetic; raising the audio buffer covers it.
- With vsync on, covering or unfocusing the window stalls the frame loop and the audio breaks
  up. Set `vsync = "off"` in the launcher (or `settings.toml`) — that build setting is local and
  not in the repo. Expect possible tearing instead.
- `--mode quick` is a debug-speed build. Use `--mode release` to judge performance.

## Licence

MIT for everything in this repository that I wrote — scripts, notes, project files. See `LICENSE`;
take it, fork it, ship it.

Two things MIT cannot cover:

- `psxrecomp/` is vendored under the **PolyForm Noncommercial License 1.0.0**, and `patches/` are
  diffs against that source, so they carry the same restriction: noncommercial use only. Read
  `psxrecomp/LICENSE` before building anything commercial on top of this.
- The game is not mine and is not included. You need your own disc; the recompiled code is a
  derivative of the original and its rights holders' terms still apply.

## Layout

| path | what |
|---|---|
| `disc/` | your disc image (gitignored) |
| `seeds/` | function seeds taken from the boot executable |
| `patches/` | local framework fixes, must be re-applied on update |
| `tools/` | disc inspector and project-page generator |
| `psxrecomp/`, `recomp-ui/` | framework submodules |
| `build/` | generated C and binaries (gitignored) |
