# Demo 1 — SlicerROS2 + 3D Systems Touch

Bare integration: the Touch stylus drives an Omni robot model rendered
inside 3D Slicer via SlicerROS2.

## Run

From the repo root (with `direnv allow` already done):

```bash
./demos/touch/run.sh
```

Or from this folder: `./run.sh`. Add `--no-direnv` to use
`guix time-machine` against `../../channels-lock.scm` instead of the
direnv-activated environment.

## What happens

`run.sh` execs the `touch-demo` binary installed by the
`ros-jazzy-touch` meta-package. It starts:

1. `ros2 run sensable_phantom sensable_phantom` — Touch USB driver
2. `robot_state_publisher` with the Omni URDF
3. `joint_state_publisher` consuming `/arm/measured_js`
4. `Slicer` with SlicerROS2 loaded

Then in Slicer:

1. Switch to the **ROS2** module
2. Click **Add robot** — the Omni model appears and tracks the stylus

Ctrl+C in the launching terminal stops all four processes.
