# Warhawk: The Red Mercury Missions — native Linux recompilation

**Status: playable.** Boots, plays its FMVs and menu, and runs a level with working CD audio —
about 99.99% of guest instructions execute as compiled C, the rest fall back to the interpreter.
Verified on one level of the US release; a full playthrough has not been done, and nothing has been
compared frame-by-frame against original hardware.

Not affiliated with the rights holders. No game data is included or required beyond your own disc.

## Play it

Download the AppImage from [Releases](https://github.com/dirtyjobs/warhawk-1995-recomp/releases),
then:

```sh
chmod +x Warhawk_-_The_Red_Mercury_Missions-v0.1.0-linux-x86_64.AppImage
./Warhawk_-_The_Red_Mercury_Missions-v0.1.0-linux-x86_64.AppImage
```

The launcher opens and asks for your disc — point it at the `.cue` from your own rip of the US
release. Nothing else is needed: no retail BIOS, no install step.

It uses your system's standard desktop libraries (X11, OpenGL, the font stack) rather than bundling
its own; any normal desktop Linux has them.

## What this is

A per-game project for the 1995 PS1 title *Warhawk: The Red Mercury Missions* (US, `SCUS-94305`),
built on **psxrecomp**, a static recompiler that translates the game's MIPS code into C at build
time and links it against a reimplemented PS1 runtime. No existing decomp or recompilation project
covers this game, so it starts from the recompiler itself.

What ships in the download is that translated code plus the runtime and OpenBIOS. Levels, textures,
video and music are **not** included — they are read from your disc at runtime. That is why you
still need the game.

`PLAN.md` is the running record: what is done, what was measured, what is still open, and the traps
already hit. Read it before changing anything.

## What is not in this repository

No game data. No disc images, no BIOS, no extracted assets, no generated C. `disc/`, `build/` and
`dist/` are gitignored, and every build expects your own copy of the disc.

## Building from source

**Optional.** Players do not need any of this — download the AppImage above. This is here so the
release can be reproduced, and so the build isn't a mystery to whoever picks the project up next.

**Use the container.** A binary's minimum glibc is fixed by whatever the build host ships, so a
native build on a new distro produces something almost nobody can run. Built on Fedora 44 the
game needed glibc 2.43 — i.e. only Fedora 44. Built in Debian 12 it needs **2.35**, which runs on
Ubuntu 22.04+, Debian 12+, Fedora 36+ and Mint 21+.

```sh
git clone git@github.com:dirtyjobs/warhawk-1995-recomp.git
cd warhawk-1995-recomp
git submodule update --init --recursive

# put your disc here: disc/Warhawk - The Red Mercury Missions (USA).cue (+ track bins)

podman run -dit --name psxbuild -v "$PWD":/work:z docker.io/library/debian:12 sleep infinity
podman exec psxbuild bash -c "apt-get update && apt-get install -y build-essential cmake \
  ninja-build pkg-config python3 libgl1-mesa-dev libx11-dev libxext-dev libxrandr-dev \
  libxi-dev libxcursor-dev libxfixes-dev libxss-dev libxtst-dev libxinerama-dev \
  libxkbcommon-x11-dev libasound2-dev libpulse-dev libpipewire-0.3-dev libwayland-dev \
  libdecor-0-dev libdrm-dev libgbm-dev libharfbuzz-dev libfreetype-dev libfontconfig1-dev \
  zlib1g-dev libssl-dev libbz2-dev xvfb curl"

podman exec psxbuild bash -c 'cd /work && python3 psxrecomp/tools/title.py build \
  --project-root . --mode release \
  --disc "disc/Warhawk - The Red Mercury Missions (USA).cue" --jobs 12 \
  --cmake-arg=-DPSX_REWIND=OFF --cmake-arg=-DPSX_NETPLAY=OFF'
```

The game translates to 175 C files, about six million lines, all inside `build/` and never
committed. `--mode quick` builds much faster at debug speed for iteration; `--mode release` is the
one to play.

**Native build** is faster and fine for development, but the resulting binary only runs on machines
at least as new as the build host. It needs gcc/g++ (C++20), cmake 3.20+, ninja, python 3.11+,
pkg-config and OpenGL headers; on Fedora also:

```sh
sudo dnf install -y alsa-lib-devel pipewire-devel pulseaudio-libs-devel libXScrnSaver-devel
```

Without those SDL builds with dummy audio only and the game is silently mute, with no error at all.

**Packaging.** `psxrecomp/tools/package_title_release.sh --channel public` produces the AppImage in
`dist/`. Its PGO training boot opens a hidden window but still needs a display, so on a headless
host run it as `xvfb-run -a` (that's how the release above was made — inside the container). See
`PLAN.md` for the full sequence and the framework changes packaging required.

One framework root only: building from a second checkout beside the submodule makes emitter caches
collide, and configure fails with a source-mismatch.

## Run from a build

```sh
./run.sh            # straight into the game
./run.sh launcher   # launcher: disc picker, video and control settings
```

`run.sh` prefers `build/release` and falls back to `build/quick`.

Keyboard, player 1 (rebindable in the launcher, or `keybinds.ini` in the build directory):

| | | | |
|---|---|---|---|
| Arrows — d-pad | `X` — cross | `S` — circle | `Z` — square |
| `A` — triangle | `Q`/`W` — L1/R1 | `E`/`R` — L2/R2 | `Return` — start |

## The framework is a fork

`psxrecomp/` points at [dirtyjobs/psxrecomp](https://github.com/dirtyjobs/psxrecomp), branch
`warhawk/depth24-margin`. Upstream cannot build a public release without a retail BIOS dump, and its
24-bit FMV path crops a black bar into this game, so the fork carries three small commits:

1. default the depth24 trailing RGB margin off (the FMV bar);
2. read the packaging backend list from `PSX_PACKAGE_BIOS_STEMS` (OpenBIOS-only releases);
3. keep the HD-texture mod out of public packages (asset replacement);
4. don't bundle linuxdeploy's host libraries in the AppImage — the bundled set segfaulted on load.

`patches/` keeps the same changes as plain diffs, for building against upstream instead.

## Known issues

- Only one level has been played. Save states, later missions and CD audio transitions between
  tracks are unverified.
- Pressing Start stalls the disc load and drains the 180 ms audio ring, inserting about 170 ms of
  silence. Cosmetic; raising the audio buffer covers it.
- With vsync on, covering or unfocusing the window stalls the frame loop and the audio breaks up.
  Set `vsync = "off"` in the launcher — that setting is local and not in the repo. Expect possible
  tearing instead.
- `--mode quick` is a debug-speed build. Judge performance on a release build.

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
| `patches/` | framework fixes as diffs, for building against upstream |
| `packaging/` | release contract and desktop entry |
| `tools/` | disc inspector and project-page generator |
| `psxrecomp/`, `recomp-ui/` | framework submodules (framework from the fork) |
| `build/` | generated C and binaries (gitignored) |
| `dist/` | packaged AppImage (gitignored) |
