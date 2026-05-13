#!/usr/bin/env bash
# Demo 1: bare SlicerROS2 + 3D Systems Touch.
#
# Starts the Touch USB driver, robot_state_publisher,
# joint_state_publisher, and Slicer with SlicerROS2 loaded. The
# touch-demo binary is installed by ros-jazzy-touch; this wrapper
# just provides the --no-direnv path.
#
# Prerequisites:
#   - 3D Systems Touch (Phantom Omni) connected via USB
#   - `direnv allow` run once at the repo root, OR pass --no-direnv
#
# Usage:
#   ./run.sh              # uses the direnv-activated environment
#   ./run.sh --no-direnv  # uses guix time-machine against ../../channels-lock.scm
set -e

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_DIR="$(cd "$SCRIPT_DIR/../.." && pwd)"

if [ "$1" = "--no-direnv" ]; then
    shift
    NVDA_LIB=/run/current-system/profile/lib
    if [ -e "$NVDA_LIB/libGLX_nvidia.so" ]; then
        MANIFEST="$REPO_DIR/manifest.scm"
    else
        MANIFEST="$REPO_DIR/manifest-mesa.scm"
    fi
    exec guix time-machine -C "$REPO_DIR/channels-lock.scm" \
         -- shell --manifest="$MANIFEST" \
         -- touch-demo "$@"
else
    exec touch-demo "$@"
fi
