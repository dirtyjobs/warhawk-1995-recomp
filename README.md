# Warhawk: The Red Mercury Missions — native Linux recompilation

<p align="center">
  <img src="assets/warhawk-cover-art.jpg" alt="Warhawk: The Red Mercury Missions" width="230">
</p>

A native Linux port of the 1995 PlayStation game *Warhawk: The Red Mercury Missions* (US,
`SCUS-94305`), made by static recompilation. The game's own code is translated to C at build time
and compiled, so it runs without an emulator.

**Status: playable.** Boots, plays its FMVs and menu, and runs a level with working CD audio. In
the tested runs, 99.99% of the guest instructions that executed were compiled native code. The
remaining 0.01% is one OpenBIOS exception-handler stub that the game patches in RAM at boot (retail
BIOS has the same patch), so it cannot be recompiled ahead of time and runs in the runtime's
interpreter by design. One level is verified; the rest of the game is not.

Not affiliated with the rights holders. No game files are included.

## Play

Download the AppImage from [Releases](https://github.com/dirtyjobs/warhawk-1995-recomp/releases):

```sh
chmod +x Warhawk_-_The_Red_Mercury_Missions-v0.1.2-linux-x86_64.AppImage
./Warhawk_-_The_Red_Mercury_Missions-v0.1.2-linux-x86_64.AppImage
```

The launcher asks for your disc: point it at the `.cue` from your own copy. Nothing else is needed —
no retail BIOS, no install step.

Runs on Ubuntu 22.04+, Debian 12+, Fedora 36+, Mint 21+ (glibc 2.35 or newer), using the system's
X11/OpenGL libraries.

The game pauses when the window loses focus and picks up where it left off.

Controllers are detected automatically — a Steam Controller works — and the launcher has a controls
page for mapping them. Without a pad, keyboard player 1 is: arrows for the d-pad, `X` cross, `S`
circle, `Z` square, `A` triangle, `Q`/`W` L1/R1, `E`/`R` L2/R2, `Return` start.

## Screenshots

<p align="center">
  <img src="assets/shot-menu.png" alt="Main menu" width="48%">
  <img src="assets/shot-gameplay.png" alt="Cockpit view over the desert" width="48%">
</p>
<p align="center">
  <img src="assets/shot-fmv.png" alt="Full-motion video scene" width="48%">
</p>

## What is and isn't included

The download contains the recompiled game code, the PS1 runtime and OpenBIOS.

It does not contain levels, textures, FMV or music — those are read from your disc. That is why you
need the game, and why no assets are in this repository.

## Known issues

- Only one level has been played. Later missions, save states and CD audio transitions between
  tracks are unverified.

## Building

Only needed to modify the project or reproduce the release.

A binary's minimum glibc version comes from the machine that built it, so build in an older distro.
Debian 12 (glibc 2.35) covers Ubuntu 22.04+, Debian 12+, Fedora 36+ and Mint 21+; building on a
current release produces a binary that runs only on that release.

```sh
git clone https://github.com/dirtyjobs/warhawk-1995-recomp.git
cd warhawk-1995-recomp
git submodule update --init --recursive
# your disc goes in disc/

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

The game translates to 175 C files, about six million lines, all inside `build/`. `./run.sh` plays a
build in place.

`psxrecomp/` is vendored from [dirtyjobs/psxrecomp](https://github.com/dirtyjobs/psxrecomp), branch
`warhawk/depth24-margin`, which carries five fixes over upstream (FMV crop, OpenBIOS-only
packaging, HD-texture exclusion, AppImage library bundling, pause on focus loss).
`patches/psxrecomp-warhawk-fixes.patch` is the same work as one diff against upstream
`RetroPortingToolKit/psxrecomp` at `e49a2b8`, if you would rather build against upstream.

## Licence

MIT for the project files — see `LICENSE`.

`psxrecomp/` is PolyForm Noncommercial 1.0.0, and `patches/` are diffs against it, so both are
noncommercial only. The game belongs to its rights holders.
