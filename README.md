# SlicerROS2 + 3D Systems Touch Demo

Runs 3D Slicer with the [SlicerROS2](https://github.com/rosmed/slicer_ros2_module)
module and a live ROS 2 Jazzy stack driving a
[3D Systems Touch](https://www.3dsystems.com/haptics) (Phantom Omni)
haptic device. The Touch's stylus pose is published as TF and visualised
as a robot model inside Slicer's 3D view.

## Prerequisites

- **Hardware**: 3D Systems Touch (Phantom Omni) connected via USB
- **OS**: [SystoleOS](https://github.com/SystoleOS/guix-systole) or
  GNU Guix with the `guix-systole` channel configured
- **GPU**: NVIDIA (auto-detected, uses `nvda` package) or Mesa
  (Intel/AMD, auto-detected). The launcher and `.envrc` pick the
  correct manifest automatically.

## Quick start

```bash
git clone <repo-url> slicer-ros2-touch-demo
cd slicer-ros2-touch-demo

# Option A: using direnv (recommended)
direnv allow
./run-demo.sh

# Option B: without direnv (uses guix time-machine)
./run-demo.sh --no-direnv
```

Once Slicer opens:

1. Switch to the **ROS2** module
2. Click **Add robot** — the Omni Touch model appears and tracks the stylus

## What `touch-demo` does

`touch-demo` is a launcher script installed by the `ros-jazzy-touch`
package. It starts, in order:

1. `ros2 run sensable_phantom sensable_phantom` — Touch USB driver
2. `robot_state_publisher` with the Omni URDF
3. `joint_state_publisher` consuming `/arm/measured_js`
4. `Slicer` with SlicerROS2 loaded

Ctrl+C stops all four.

## Reproducibility

This repository is fully reproducible via GNU Guix:

- **`channels-lock.scm`** — pinned channel commits (guix, nonguix,
  guix-xlibre, guix-systole) for bit-exact rebuilds
- **`manifest.scm`** — package list for NVIDIA systems (`ros-jazzy-touch`, `nvda`)
- **`manifest-mesa.scm`** — package list for non-NVIDIA systems (no `nvda`)
- **`.envrc`** — direnv integration that activates the guix shell
  environment automatically

Bump the `guix-systole` commit in `channels-lock.scm` to pick up newer
package definitions.

## License

MIT
