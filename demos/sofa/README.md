# Demo 2 — SlicerSOFA + SlicerROS2 organ deformation

Real-time organ deformation with optional haptic force feedback,
combining [SlicerSOFA](https://github.com/Slicer/SlicerSOFA),
[SlicerROS2](https://github.com/rosmed/slicer_ros2_module), and the
[3D Systems Touch](https://www.3dsystems.com/haptics) haptic device
inside [3D Slicer](https://www.slicer.org/).

A SOFA FEM simulation of a deformable organ runs in Slicer's 3D view.
The Touch drives a robot model (via ROS 2 Jazzy) whose tip interacts
with the organ through a custom Python force field. Optional haptic
feedback sends reaction forces back to the device.

Inspired by [SlicerSOFA-SlicerROS](https://github.com/eleonore2001/SlicerSOFA-SlicerROS).

## Run

From the repo root (with `direnv allow` already done):

```bash
./demos/sofa/run.sh
```

Or from this folder: `./run.sh`. Pass `--no-direnv` to use
`guix time-machine` against `../../channels-lock.scm` instead.

Once Slicer opens:

1. Switch to the **ROS2** module
2. Click **Add robot** — the Omni Touch model appears and tracks the stylus
3. Move the stylus into the red organ to deform it

## Haptic force feedback

```bash
HAPTICS=1 ./demos/sofa/run.sh
```

Forces are sent to the Touch via the CRTK `/arm/servo_cf` topic. A
separate bridge process (`haptic_bridge.py`) reads forces computed by
the SOFA simulation and publishes them as `WrenchStamped`. The bridge
runs in its own process to avoid CycloneDDS domain conflicts between
`rclpy` and SlicerROS2's `rclcpp` context.

## Configuration

All settings via environment variables:

| Variable | Default | Description |
|---|---|---|
| `ORGAN_POS` | `0,200,50` | Organ centroid in Slicer world (mm), `x,y,z` |
| `ORGAN_MESH` | *(procedural)* | Path to a Gmsh `.msh` tetrahedral mesh |
| `HAPTICS` | `0` | Set to `1` to enable haptic force feedback |
| `HAPTIC_SCALE` | `0.03` | Force feedback intensity scaling |
| `TF_NODE` | `ros2:tf2lookup:wristTotip` | MRML node for the TF lookup |

Example:

```bash
ORGAN_POS=0,180,40 HAPTICS=1 HAPTIC_SCALE=0.05 ./demos/sofa/run.sh
```

## How it works

```
Touch USB ──> sensable_phantom (ROS 2)
                 │
                 ├── /arm/measured_js ──> joint_state_publisher
                 │                            │
                 │                            └── /joint_states ──> robot_state_publisher
                 │                                                      │
                 └── /arm/servo_cf <── haptic_bridge.py                 └── /tf ──> SlicerROS2
                                           ▲                                           │
                                           │                                           ▼
                              /tmp/sofa_haptic_force                          MRML Transform Nodes
                                           ▲                                           │
                                           │                                           ▼
                                    sofa_ros_demo.py ◄──────────────────── tip pose (TF lookup)
                                           │
                                           ▼
                                   SOFA FEM Simulation
                                           │
                                           ▼
                                  vtkMRMLModelNode (organ mesh)
```

### SOFA scene

- **Organ**: tetrahedral FEM mesh (procedural cuboid or user-provided
  `.msh`) with `EulerImplicitSolver`, Rayleigh damping, and nearly
  incompressible material (Poisson 0.49)
- **Interaction**: custom `TipRepulsionForceField` (Python, vectorized
  numpy) applies repulsive forces inside a sphere around the stylus
  tip with a Hermite smoothstep kernel
- **Visualization**: boundary triangles extracted from the tetrahedral
  topology and pushed to a `vtkMRMLModelNode` each frame

### Haptic feedback

Reaction forces are computed from the force field, transformed from
Slicer world frame to the tip frame (`R^T @ f_world`), and written to
a temp file. `haptic_bridge.py` reads the file at 50 Hz and publishes
`WrenchStamped` on `/arm/servo_cf`.

## Known limitations

- **Surface bumpiness**: collision is DOF-based (point-to-sphere), not
  surface-based (point-to-triangle). The tip can slip between vertices
  at the surface. Triangle-based distance computation would fix this.
- **Robot model loading**: must be done manually via the SlicerROS2
  module UI. The Python `AddRobot` API doesn't work reliably from
  startup scripts.
- **One inverted joint**: a sign mismatch between the
  `sensable_phantom` driver and the `sensable_omni_model` URDF causes
  one robot DOF to appear inverted.
