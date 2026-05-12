#!/bin/bash
# Launch the SlicerROS2 + 3D Systems Touch demo.
#
# Prerequisites:
#   - 3D Systems Touch (Phantom Omni) connected via USB
#   - `direnv allow` run once in this directory, OR pass --no-direnv
#     to use guix time-machine directly
#
# Usage:
#   ./run-demo.sh              # default, uses direnv environment
#   ./run-demo.sh --no-direnv  # uses guix time-machine
set -e

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"

if [ "$1" = "--no-direnv" ]; then
    shift
    NVDA_LIB=/run/current-system/profile/lib
    if [ -e "$NVDA_LIB/libGLX_nvidia.so" ]; then
        MANIFEST="$SCRIPT_DIR/manifest.scm"
    else
        MANIFEST="$SCRIPT_DIR/manifest-mesa.scm"
    fi
    exec guix time-machine -C "$SCRIPT_DIR/channels-lock.scm" \
         -- shell --manifest="$MANIFEST" \
         -- touch-demo "$@"
else
    # Assumes direnv has already activated the environment.
    exec touch-demo "$@"
fi
