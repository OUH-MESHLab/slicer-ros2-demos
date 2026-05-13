#!/usr/bin/env bash
# Demo 2: SlicerSOFA + SlicerROS2 organ-deformation demo with haptic
# force feedback.
#
# Loads a deformable "jelly" organ in SOFA (FEM tetrahedral mesh) and
# couples it to the Touch stylus via SlicerROS2 TF lookup. Optional
# haptic reaction force on /arm/servo_cf.
#
# Prerequisites:
#   - 3D Systems Touch (Phantom Omni) connected via USB
#   - `direnv allow` run once at the repo root, OR pass --no-direnv
#
# Usage:
#   ./run.sh                        # default, direnv-activated env
#   ./run.sh --no-direnv            # uses guix time-machine
#   HAPTICS=1 ./run.sh              # enable haptic force feedback
#   ORGAN_POS=0,150,30 ./run.sh     # custom organ position
set -e

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_DIR="$(cd "$SCRIPT_DIR/../.." && pwd)"
DEMO_SCRIPT="$SCRIPT_DIR/sofa_ros_demo.py"
HAPTIC_BRIDGE="$SCRIPT_DIR/haptic_bridge.py"
export HAPTICS="${HAPTICS:-0}"

if [ ! -f "$DEMO_SCRIPT" ]; then
    echo "error: sofa_ros_demo.py not found in $SCRIPT_DIR"
    exit 1
fi

# NVIDIA GL setup — must happen inside the guix shell, not before
# guix time-machine (LD_LIBRARY_PATH breaks Guile's libguile lookup).
run_inner() {
    NVDA_LIB=/run/current-system/profile/lib
    if [ -e "$NVDA_LIB/libGLX_nvidia.so" ]; then
        export LD_LIBRARY_PATH="$NVDA_LIB:$LD_LIBRARY_PATH"
        export __GLX_VENDOR_LIBRARY_NAME=nvidia
    fi
    export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp
    export CYCLONEDDS_URI='<CycloneDDS><Domain><General><Interfaces><NetworkInterface name="lo"/></Interfaces></General><Discovery><ParticipantIndex>auto</ParticipantIndex></Discovery></Domain></CycloneDDS>'

    P=${GUIX_ENVIRONMENT:-$(dirname $(dirname $(which ros2)))}
    JSON=$P/share/sawSensablePhantom/sawSensablePhantomDefaultDevice.json
    URDF=$P/share/sensable_omni_model/omni.urdf

    cleanup() { kill $SP $RSP $JSP $HB 2>/dev/null || true; }
    trap cleanup EXIT

    echo "=== Touch node ==="
    ros2 run sensable_phantom sensable_phantom -j "$JSON" "$@" &
    SP=$!; sleep 8

    echo "=== robot_state_publisher ==="
    ros2 run robot_state_publisher robot_state_publisher \
        --ros-args -p robot_description:="$(cat "$URDF")" &
    RSP=$!

    echo "=== joint_state_publisher ==="
    "$P/bin/joint_state_publisher" \
        --ros-args -p "source_list:=['/arm/measured_js']" &
    JSP=$!; sleep 3

    HB=""
    if [ "$HAPTICS" = "1" ] && [ -f "$HAPTIC_BRIDGE" ]; then
        echo "=== Haptic bridge ==="
        python3 "$HAPTIC_BRIDGE" &
        HB=$!; sleep 1
    fi

    echo "=== Slicer + SOFA + ROS2 ==="
    exec Slicer --python-script "$DEMO_SCRIPT"
}

export -f run_inner
export DEMO_SCRIPT HAPTIC_BRIDGE HAPTICS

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
         -- bash -c 'run_inner "$@"' -- "$@"
else
    run_inner "$@"
fi
