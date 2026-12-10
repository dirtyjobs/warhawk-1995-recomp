#!/bin/sh
# Launch the Warhawk recompilation built in quick mode.
# --no-launcher boots straight into the game; drop it to get the disc picker.
# PSX_D24_TRAILING_MARGIN=0 stops the runtime blanking the last 8 columns of
# 24-bit FMV frames (that margin is a Mortal Kombat crawl workaround; here it
# cropped real picture into a black bar on the right). See PLAN.md.
# Pass-through args are appended to the runtime command line.
cd "$(dirname "$0")" || exit 1
PSX_D24_TRAILING_MARGIN=0 exec ./build/quick/Warhawk_-_The_Red_Mercury_Missions \
    --no-launcher \
    --game game.toml \
    --disc "disc/Warhawk - The Red Mercury Missions (USA).cue" \
    "$@"
