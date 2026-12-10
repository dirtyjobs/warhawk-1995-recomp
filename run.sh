#!/bin/sh
# Launch the Warhawk recompilation.
#
#   ./run.sh            boot straight into the game
#   ./run.sh launcher   open the launcher (disc picker, video/controls settings)
#
# Other arguments are passed through to the runtime untouched.
#
# Prefers build/release (optimized); falls back to build/quick when that is
# all that exists. The 24-bit FMV trailing-margin workaround is off by default
# in this build (runtime/src/gpu.c), so no environment variable is needed.
cd "$(dirname "$0")" || exit 1

NAME=Warhawk_-_The_Red_Mercury_Missions
if [ -x "./build/release/$NAME" ]; then
    BIN=./build/release/$NAME
elif [ -x "./build/quick/$NAME" ]; then
    BIN=./build/quick/$NAME
else
    echo "no build found: run the title.py build step first (see README)" >&2
    exit 1
fi

case "${1:-}" in
    launcher|--launcher)
        shift
        mode=--launcher
        ;;
    *)
        mode=--no-launcher
        ;;
esac

exec "$BIN" "$mode" \
    --game game.toml \
    --disc "disc/Warhawk - The Red Mercury Missions (USA).cue" \
    "$@"
