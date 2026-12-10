#!/bin/sh
# Launch the Warhawk recompilation built in quick mode.
# --no-launcher boots straight into the game; drop it to get the disc picker.
# Pass-through args are appended to the runtime command line.
cd "$(dirname "$0")" || exit 1
exec ./build/quick/Warhawk_-_The_Red_Mercury_Missions \
    --no-launcher \
    --game game.toml \
    --disc "disc/Warhawk - The Red Mercury Missions (USA).cue" \
    "$@"
