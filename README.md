# Warhawk: The Red Mercury Missions - native Linux attempt

Status: pre-alpha. Nothing runs natively yet.

## What this is

Notes, scripts and per-game configuration for running the 1995 PS1 title
*Warhawk: The Red Mercury Missions* through **psxrecomp**, a static recompiler
that translates the game MIPS code into C at build time and links it against a
reimplemented PS1 runtime.

No existing decomp or recomp project covers this game, so this starts from the
recompiler rather than from a finished port.

## What is not here

No game data. No disc images, BIOS dumps or extracted assets. `disc/` is
gitignored and the build expects your own copy of the disc.

## Build

Toolchain: gcc/g++ (C++20), cmake 3.20+, ninja, python3, pkg-config, libgl.
Validated on Fedora 44, gcc 16.2, cmake 4.3, RTX 2070 SUPER.
