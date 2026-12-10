#!/bin/sh
# Launch the Warhawk recompilation built in quick mode.
#
#   ./run.sh            boot straight into the game
#   ./run.sh launcher   open the launcher (disc picker, video/controls settings)
#
# Any other arguments are passed through to the runtime untouched.
#
# The 24-bit FMV trailing-margin workaround is off by default in this build
# (runtime/src/gpu.c), so no environment variable is needed here.
cd "$(dirname "$0")" || exit 1

case "${1:-}" in
    launcher|--launcher)
        shift
        mode=--launcher
        ;;
    *)
        mode=--no-launcher
        ;;
esac

exec ./build/quick/Warhawk_-_The_Red_Mercury_Missions "$mode" \
    --game game.toml \
    --disc "disc/Warhawk - The Red Mercury Missions (USA).cue" \
    "$@"
