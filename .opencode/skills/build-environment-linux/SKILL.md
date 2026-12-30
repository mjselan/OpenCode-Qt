---
name: Build Environment - Linux
description: Set up and verify the Linux (GCC/Clang + Qt 6 + Ninja) build environment for <APP_NAME>, then configure, build, test, and run it with the CMake presets. Use for Linux build setup, QT_DIR problems, missing XCB/Wayland libraries, or a first Linux compile.
---

# Build Environment - Linux

<APP_NAME>, Qt 6 Widgets / C++20 / CMake presets. Repo root is the
directory containing `CMakeLists.txt` and `CMakePresets.json`; run every
command below from there. Source of truth: `CMakeLists.txt`,
`CMakePresets.json`, `.github/workflows/ci.yml` / `release.yml`, and
`Installer/Linux/linuxdeploy.sh`.

## Baseline you are building for

- **Ubuntu 24.04+ (glibc 2.39), x86_64.** Packaging enforces x86_64 and
  `linuxdeploy.sh` measures the staged tree's max `GLIBC_*` symbol
  requirement against 2.39. Rule: **build on the oldest Ubuntu you ship
  to** - a binary built on a newer release needs a newer glibc and will
  not start on 24.04 (the kernel version is irrelevant).
- Wayland and X11 sessions are both expected to work (bundled
  `qxcb`/`qwayland` plugins when packaging).

## Prerequisites

| Tool | Required |
|---|---|
| C++20 compiler | GCC 13+ or Clang 16+ |
| CMake | 3.21+ |
| Ninja | recommended (presets hard-code the Ninja generator) |
| Qt | 6.5+ (`Core Gui Widgets`; `Test` only when `BUILD_TESTING=ON`) |

Verify:

```bash
gcc --version        # or clang++ --version
cmake --version
ninja --version
qmake6 -query QT_INSTALL_PREFIX   # if Qt is on PATH
```

## Locate Qt without hard-coding `QT_DIR`

Use the tracked locator instead of baking in a versioned kit path:

```bash
python3 tools/find_env.py --write-cmake   # writes build/dev-env.cmake
cmake --preset debug                      # no QT_DIR needed afterwards
```

One-off probing: `python3 tools/find_env.py [--check|--json|--shell|--qt-dir]`;
unit tests: `python3 tests/test_find_env.py`. See
[`docs/qtenv.md`](../../../docs/qtenv.md) for probe order, validation,
`--write-cmake` behaviour, and environment overrides.
`Installer/Linux/linuxdeploy.sh` calls the locator automatically.

## Install dependencies

Minimal documented path (Ubuntu/Debian, builds and runs against the
distro Qt):

```bash
sudo apt update
sudo apt install qt6-base-dev cmake ninja-build
```

Full runtime library set - needed before packaging, and when running
against a standalone Qt (the bundled platform plugins need these
system libraries; Qt does not bundle them). This matches the list in
`.github/workflows/release.yml`:

```bash
sudo apt install patchelf \
  libxcb-cursor0 libxcb-icccm4 libxcb-image0 libxcb-keysyms1 \
  libxcb-randr0 libxcb-render0 libxcb-render-util0 libxcb-shape0 \
  libxcb-shm0 libxcb-sync1 libxcb-util1 libxcb-xfixes0 libxcb-xkb1 \
  libx11-6 libx11-xcb1 libxkbcommon0 libxkbcommon-x11-0 \
  libwayland-client0 libwayland-cursor0 libwayland-egl1 \
  libegl1 libgl1 libopengl0 libdrm2 \
  libfontconfig1 libfreetype6 libglib2.0-0t64 libdbus-1-3
```

Notes:

- `patchelf` is only required by `Installer/Linux/linuxdeploy.sh`,
  not for a plain build.
- The `libxcb-cursor0` family matters: Qt >= 6.5 prints
  `Could not load the Qt platform plugin "xcb" ... xcb-cursor0 ... is
  needed` when it is missing. The packaged launcher
  `Installer/Linux/<APP_BINARY>.sh` preflights these SONAMEs and prints
  the `apt install` fix.

## Configure, build, test, run

Presets (`CMakePresets.json`): generator Ninja,
`binaryDir = build/<preset>`, `CMAKE_PREFIX_PATH = $env{QT_DIR}`,
`CMAKE_BUILD_TYPE = $env{BUILD_TYPE}`. `debug` sets
`BUILD_TESTING=ON`; `release` sets it `OFF`.

With distro Qt (`qt6-base-dev`):

```bash
cmake --preset debug
cmake --build --preset debug
ctest --preset debug
./build/debug/<APP_BINARY>
```

With a standalone Qt installation (online installer):

```bash
QT_DIR=~/Qt/6.11.1/gcc_64 cmake --preset debug
cmake --build --preset debug
ctest --preset debug
./build/debug/<APP_BINARY>
```

Notes / gotchas:

- `QT_DIR` must point at the kit root (contains `lib/cmake/Qt6`).
  CMake finds Qt via `CMAKE_PREFIX_PATH=$env{QT_DIR}` from the preset,
  or via `Qt6_DIR` (which `jurplel/install-qt-action` sets in CI). If
  configure says "Qt6 not found", check both in the same shell.
- The starter `test_app` target sets `QT_QPA_PLATFORM=offscreen` via
  CTest so tests pass headless. Running the GUI needs a display
  (X11/Wayland) or `QT_QPA_PLATFORM=offscreen`.
- Non-MSVC builds use `-Wall -Wextra -Wpedantic`; C++20, extensions
  off. Do not invoke `moc`/`uic`/`rcc` manually -
  `qt_standard_project_setup()` enables AUTOMOC/AUTOUIC/AUTORCC.
- CI runs on `ubuntu-24.04` specifically because it is the oldest
  supported release and guards the glibc baseline.

## Troubleshooting

- `qt.qpa.plugin: Could not load the Qt platform plugin "xcb"` (or
  `"wayland"`) - a system library the platform plugin needs is
  missing on this machine; install the full `apt` list above.
  Confirm what is unresolved:
  `ldd build/debug/<APP_BINARY> | grep "not found"` and
  `ldd <QtKit>/plugins/platforms/libqxcb.so | grep "not found"`.
- Configure cannot find Ninja - `sudo apt install ninja-build`, or
  point `PATH` at Qt's bundled `Tools/Ninja`.
- Links against the wrong Qt - ensure `QT_DIR` is exported for the
  configure step and delete `build/<preset>/CMakeCache.txt` after
  changing it (or use a fresh build dir).
- Binary built here fails on an older Ubuntu with a `GLIBC_x.y not
  found` error - rebuild on Ubuntu 24.04 (see Baseline above).

## Not covered in the repo

- No bootstrap/devcontainer/Docker/VM recipe; the apt lines above are
  assembled from the README and the workflows, not from a script.
- No aarch64/ARM64 Linux build or packaging (packaging is x86_64-only
  by an explicit `uname -m` check in `linuxdeploy.sh`).
- No distro packaging (.deb/.rpm/AppImage/Flatpak manifests) - only
  CMake `install()` rules that distro packagers could use; see the
  packaging-linux skill.
- No documented Clang-specific, sanitizer (ASan/UBSan), ccache, or
  headless-VNC/Xvfb run setup; no minimum kernel documented
  (glibc is the real constraint).
- Fedora/RHEL/Arch package names are not given - only Ubuntu/Debian.
