# SlicerROS2 demos

Two reproducible demos coupling 3D Slicer, ROS 2 Jazzy, and a
[3D Systems Touch](https://www.3dsystems.com/haptics) (Phantom Omni)
haptic device. Built on the
[guix-systole](https://github.com/SystoleOS/guix-systole) Guix channel
for bit-exact rebuilds; designed to drop into any GNU/Linux host that
can run [GNU Guix](https://guix.gnu.org/).

| Demo | What it does | Folder |
|---|---|---|
| **Touch** | Bare SlicerROS2 + Touch. Stylus pose published as TF; Slicer renders the Omni model tracking it. | [`demos/touch/`](demos/touch/) |
| **SOFA** | SlicerSOFA + SlicerROS2: deformable "jelly" organ in SOFA, coupled to the Touch stylus, with optional haptic force feedback. | [`demos/sofa/`](demos/sofa/) |

Both demos share a single Guix environment defined at the repo root.

<p align="center">
  <a href="doc/demo.mp4">
    <img src="doc/demo-poster.jpg" alt="SOFA demo with haptic feedback" width="720">
  </a>
  <br>
  <em>SOFA demo with haptic feedback — click for the
  <a href="doc/demo.mp4">47-second clip</a>.</em>
</p>

## Hardware

- A [3D Systems Touch](https://www.3dsystems.com/haptics) (formerly
  Phantom Omni / Geomagic Touch) connected via USB. The driver
  identifies it as USB vendor `2988`, product `0302`.
- A GPU. NVIDIA is auto-detected (uses the `nvda` package);
  Intel/AMD/Mesa works too.
- An x86_64 GNU/Linux host. Tested on Ubuntu 22.04+ and SystoleOS.

## Software prerequisites

The whole environment — Slicer, ROS 2 Jazzy, SlicerROS2, SlicerSOFA,
the OpenHaptics SDK + Touch driver — is provided by the
`guix-systole` channel. On
[SystoleOS](https://github.com/SystoleOS/guix-systole) everything is
already in place; on Ubuntu (or any other distro), follow the steps
below.

### 1. Install GNU Guix on Ubuntu

Guix runs alongside `apt`; nothing is overwritten or replaced.

```bash
# Run the official installer (adds the guix-daemon, /gnu/store, and
# /var/guix; creates the unprivileged build-user accounts).
cd /tmp
wget https://git.savannah.gnu.org/cgit/guix.git/plain/etc/guix-install.sh
chmod +x guix-install.sh
sudo ./guix-install.sh
```

After the script finishes:

```bash
# Get the latest Guix and locales (one-time, ~10 min on first run).
guix pull
guix install glibc-locales
echo 'export GUIX_LOCPATH="$HOME/.guix-profile/lib/locale"' >> ~/.bashrc
source ~/.bashrc
```

Full upstream instructions:
<https://guix.gnu.org/manual/en/html_node/Binary-Installation.html>.

### 2. Configure the `guix-systole` channel

Tell `guix pull` where to find the SystoleOS package definitions.

```bash
mkdir -p ~/.config/guix
cat > ~/.config/guix/channels.scm <<'EOF'
(cons* (channel
        (name 'nonguix)
        (url "https://gitlab.com/nonguix/nonguix")
        (branch "master")
        (introduction
          (make-channel-introduction
            "897c1a470da759236cc11798f4e0a5f7d4d59fbc"
            (openpgp-fingerprint
              "2A39 3FFF 68F4 EF7A 3D29  12AF 6F51 20A0 22FB B2D5"))))
       (channel
        (name 'guix-systole)
        (url "https://github.com/SystoleOS/guix-systole")
        (branch "main"))
       %default-channels)
EOF

guix pull
```

> **Tip — substitutes.** Without an authorised substitute server the
> first build pulls and compiles Slicer + SOFA + a large chunk of the
> ROS 2 stack from source, which can take hours. SystoleOS hosts a
> substitute server at <https://cache-cdn.guix.moe> — see the
> [guix-systole docs](https://github.com/SystoleOS/guix-systole) for
> the key fingerprint and `guix archive --authorize` invocation.

### 3. Install `direnv` (optional but recommended)

The repo ships an `.envrc` that activates the right Guix shell as
soon as you `cd` into it.

```bash
sudo apt install direnv
# Then hook direnv into your shell — see https://direnv.net/docs/hook.html
# Bash example: add `eval "$(direnv hook bash)"` to ~/.bashrc
```

### 4. Touch device permissions

The OpenHaptics driver included in `guix-systole` ships a udev rule at
`<store-path>/lib/udev/rules.d/91-3dsystems-touch.rules`. On SystoleOS
it's installed system-wide; on Ubuntu copy it once:

```bash
sudo tee /etc/udev/rules.d/91-3dsystems-touch.rules > /dev/null <<'EOF'
# 3D Systems Touch haptic device — grant rw to all users
SUBSYSTEM=="tty", ATTRS{idVendor}=="2988", ATTRS{idProduct}=="0302", MODE="0666"
EOF
sudo udevadm control --reload-rules && sudo udevadm trigger
```

Unplug and replug the Touch after this so the new rule takes effect.

## Quick start

```bash
git clone https://github.com/OUH-MESHLab/slicer-ros2-demos.git
cd slicer-ros2-demos

# Option A: direnv (recommended)
direnv allow                    # first time only; downloads/builds the env
./demos/touch/run.sh            # Demo 1
./demos/sofa/run.sh             # Demo 2

# With haptic force feedback
HAPTICS=1 ./demos/sofa/run.sh

# Option B: no direnv (uses guix time-machine against channels-lock.scm)
./demos/touch/run.sh --no-direnv
./demos/sofa/run.sh  --no-direnv
```

The first activation downloads/builds the environment (cached
afterwards). Subsequent launches are fast.

See each demo's README for hardware notes, controls, and
configuration:

- [`demos/touch/README.md`](demos/touch/README.md)
- [`demos/sofa/README.md`](demos/sofa/README.md)

## Troubleshooting

- **`touch-demo: command not found`** — `direnv allow` hasn't run, or
  the shell isn't direnv-hooked. Either fix that, or pass `--no-direnv`
  to the launcher.
- **`failed to initialize device "Default Device"`** — the Touch isn't
  visible. Check `lsusb` shows `ID 2988:0302`; confirm the udev rule is
  installed; unplug/replug; verify the device's blue LED is solid (not
  blinking).
- **Slicer opens but the robot doesn't appear** — switch to the
  **ROS2** module in Slicer and click **Add robot** manually. The
  Python `AddRobot` API isn't reliable from a startup script.
- **No haptic feedback in the SOFA demo** — make sure you launched
  with `HAPTICS=1`. Check that `haptic_bridge.py` is running
  (`pgrep -f haptic_bridge`) and that `/tmp/sofa_haptic_force` is
  being updated. Increase `HAPTIC_SCALE` if the force is too weak.
- **Black/glitched 3D viewport on NVIDIA** — the `.envrc` exports
  `LD_LIBRARY_PATH=/run/current-system/profile/lib` for the NVIDIA
  userspace driver. On non-Guix distros that path doesn't exist;
  point `LD_LIBRARY_PATH` at your distro's `libGLX_nvidia.so`
  instead (e.g. `/usr/lib/x86_64-linux-gnu/`).

## Reproducibility

The repo pins every channel commit, so a fresh checkout on a clean
machine produces bit-identical builds:

- **[`channels-lock.scm`](channels-lock.scm)** — pinned commits for
  `guix`, `nonguix`, `guix-xlibre`, `guix-systole`, `systole-artwork`.
- **[`manifest.scm`](manifest.scm)** — packages for NVIDIA systems
  (`ros-jazzy-touch`, `slicer-sofa`, `nvda`).
- **[`manifest-mesa.scm`](manifest-mesa.scm)** — same minus `nvda`.
- **[`.envrc`](.envrc)** — direnv integration; auto-detects NVIDIA vs
  Mesa and selects the right manifest.

Bump the `guix-systole` pin in `channels-lock.scm` to pick up newer
package definitions; rerun `direnv reload` (or `direnv allow`) to
re-evaluate.

## Credits

The SOFA-coupling code in [`demos/sofa/`](demos/sofa/) is derived from
[eleonore2001/SlicerSOFA-SlicerROS](https://github.com/eleonore2001/SlicerSOFA-SlicerROS)
by Eléonore Germond (see commit trailers).

## License

MIT
