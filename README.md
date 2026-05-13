# SlicerROS2 demos

Two reproducible demos built on
[SystoleOS](https://github.com/SystoleOS/guix-systole) / the
`guix-systole` channel, sharing a single pinned environment.

| Demo | What it does | Folder |
|---|---|---|
| **Touch** | Bare SlicerROS2 driving a [3D Systems Touch](https://www.3dsystems.com/haptics) (Phantom Omni). The stylus pose is published as TF; Slicer renders the Omni model tracking it. | [`demos/touch/`](demos/touch/) |
| **SOFA** | SlicerSOFA + SlicerROS2 integration: a deformable "jelly" organ in SOFA, coupled to the Touch stylus with optional haptic force feedback. | [`demos/sofa/`](demos/sofa/) |

Both demos share `channels-lock.scm`, `manifest.scm`, and `.envrc` at
the repo root.

## Prerequisites

- **Hardware**: 3D Systems Touch (Phantom Omni) connected via USB
- **OS**: [SystoleOS](https://github.com/SystoleOS/guix-systole) or
  GNU Guix with the `guix-systole` channel configured
- **GPU**: NVIDIA (auto-detected, uses the `nvda` package) or Mesa
  (Intel/AMD, auto-detected). The `.envrc` picks the right manifest.

## Quick start

```bash
direnv allow                  # one-time, activates the shared env
./demos/touch/run.sh          # Demo 1
./demos/sofa/run.sh           # Demo 2 (set HAPTICS=1 to enable force feedback)
```

Without direnv:

```bash
./demos/touch/run.sh --no-direnv
./demos/sofa/run.sh  --no-direnv
```

See each demo's README for hardware notes and configuration details.

## Reproducibility

- **`channels-lock.scm`** — pinned channel commits (guix, nonguix,
  guix-xlibre, guix-systole, systole-artwork) for bit-exact rebuilds.
- **`manifest.scm`** — `ros-jazzy-touch` + `slicer-sofa` + `nvda`
  (NVIDIA systems).
- **`manifest-mesa.scm`** — same, without `nvda`.
- **`.envrc`** — direnv integration that activates the shared guix
  shell automatically and exports the ROS 2 / NVIDIA env.

Bump the `guix-systole` commit in `channels-lock.scm` to pick up newer
package definitions.

## License

MIT
