---
name: Build Environment - macOS
description: Set up and verify the macOS (Apple Clang/Xcode + Qt 6 + Ninja) build environment for JsonEditor, then configure, build, test, and run the .app bundle with the CMake presets, including the universal Intel+Apple Silicon preset. Use for macOS build setup, QT_DIR/Homebrew problems, or a first Mac compile.
---

# Build Environment - macOS

JsonEditor, Qt 6 Widgets / C++20 / CMake presets. Repo root is the
directory containing `CMakeLists.txt` and `CMakePresets.json`; run every
command below from there. Source of truth: `CMakeLists.txt`
(`APPLE` bundle block), `CMakePresets.json` (`macos-universal`),
`.github/workflows/ci.yml` (macOS job), `Installer/MacOS/macdeploy.sh`.

## Prerequisites

| Tool | Required |
|---|---|
| Compiler | Apple Clang 15+ / Xcode 15+ |
| CMake | 3.21+ |
| Ninja | recommended (presets hard-code the Ninja generator) |
| Qt | 6.5+ (`Core Gui Widgets`; `Test` only when `BUILD_TESTING=ON`); tested with 6.11.1, kit `clang_64` |

Verify:

```bash
xcodebuild -version   # or clang++ --version
cmake --version
ninja --version
qmake6 -query QT_INSTALL_PREFIX   # if Qt is on PATH
```

Homebrew path:

```bash
brew install qt cmake ninja
```

Or use a standalone Qt installation (online installer, kit `clang_64`).

## Locate Qt without hard-coding `QT_DIR`

Use the tracked locator instead of baking in a versioned kit path or
`$(brew --prefix qt)`:

```bash
python3 tools/find_env.py --write-cmake   # writes build/dev-env.cmake
cmake --preset debug                      # no QT_DIR needed afterwards
```

One-off probing: `python3 tools/find_env.py [--check|--json|--shell|--qt-dir]`;
unit tests: `python3 tests/test_find_env.py`. See
[`docs/qtenv.md`](../../../docs/qtenv.md) for probe order, validation,
`--write-cmake` behaviour, and overrides.
`Installer/MacOS/macdeploy.sh` calls the locator automatically.

## Configure, build, test, run

Presets (`CMakePresets.json`): generator Ninja,
`binaryDir = build/<preset>`, `CMAKE_PREFIX_PATH = $env{QT_DIR}`,
`CMAKE_BUILD_TYPE = $env{BUILD_TYPE}`. `debug` sets
`BUILD_TESTING=ON`; `release` sets it `OFF`.

```bash
QT_DIR="$(brew --prefix qt)" cmake --preset debug
cmake --build --preset debug
ctest --preset debug
./build/debug/JsonEditor.app/Contents/MacOS/JsonEditor
```

With a standalone Qt kit, set `QT_DIR` to that kit instead of the
Homebrew prefix. Notes:

- **The build product is a real app bundle, not a bare executable.**
  `CMakeLists.txt` sets `MACOSX_BUNDLE TRUE`,
  `OUTPUT_NAME "JsonEditor"`, and bundle id `com.mjselan.jsoneditor`.
  `macdeployqt` and the Installer Framework expect
  `Contents/MacOS/...` layout and reject a bare binary, so never strip
  the bundle properties.
- Run the app from inside the bundle as above; opening the `.app` with
  `open build/debug/JsonEditor.app` also works.
- The starter `test_app` target sets `QT_QPA_PLATFORM=offscreen` via
  CTest, so tests pass headless. CI macOS runs on `macos-15` (arm64)
  with Qt 6.11.1 (`clang_64`) installed via
  `jurplel/install-qt-action`, then exports `QT_DIR` from
  `qmake6 -query QT_INSTALL_PREFIX`.
- Non-MSVC builds use `-Wall -Wextra -Wpedantic`; C++20, extensions
  off. Do not invoke `moc`/`uic`/`rcc` manually -
  `qt_standard_project_setup()` enables AUTOMOC/AUTOUIC/AUTORCC.
- The build-tree app keeps Qt's normal runtime search path so it runs
  un-deployed; only the staged copy in packaging gets its paths rewritten
  to bundled frameworks (packaging-macos skill).
- Add an app icon via CMake/`macdeployqt` if the project needs one.

## Universal (Intel + Apple Silicon) build

Preset `macos-universal`: Release, `BUILD_TESTING=OFF`,
`CMAKE_OSX_ARCHITECTURES=arm64;x86_64`,
`CMAKE_OSX_DEPLOYMENT_TARGET=13.0`.

```bash
QT_DIR=/path/to/Qt/6.11.1/macos cmake --preset macos-universal
cmake --build --preset macos-universal
./build/macos-universal/JsonEditor.app/Contents/MacOS/JsonEditor
```

Constraints:

- The Qt kit used must itself contain both architectures.
- A host-only (`release`) build follows the host arch; an x86_64-only
  build needs Rosetta 2 on Apple Silicon.
- macOS 13.0 is the deployment floor for this preset. For another
  preset, set `CMAKE_OSX_DEPLOYMENT_TARGET` to the oldest macOS you
  intend to support.

## Tool discovery

`Installer/MacOS/macdeploy.sh` resolves Qt via `$QT_DIR`, `qmake6`/
`qmake -query`, then `tools/find_env.py`, then `brew --prefix qt`; see
`docs/qtenv.md`. For a plain build you only need `QT_DIR` exported in
the same shell (the preset uses `CMAKE_PREFIX_PATH=$env{QT_DIR}`); if
configure cannot find Qt, clear `build/<preset>/CMakeCache.txt` after
changing it.

## Troubleshooting

- Configure: "Qt6 not found" - `QT_DIR` unset/wrong in this shell, or
  stale `CMakeCache.txt`. Re-export and reconfigure.
- Build produces no `.app` - the bundle properties are under `if(APPLE)`
  in `CMakeLists.txt`; check you configured the preset, not a hand-rolled
  `-B build` without the bundle target properties taking effect.
- App launches but cannot find Qt when moved - that is the expected
  build-tree behaviour; run it in place, or deploy it (packaging
  skill) so frameworks are bundled.
- Universal build links the wrong arch - confirm the Qt kit is
  universal; a single-arch kit cannot produce a universal app.

## Not covered in the repo

- `xcode-select --install` / Xcode licence acceptance is not documented
  in detail (standard macOS prerequisite; CI runners come pre-provisioned).
- No minimum macOS version for non-universal builds (only the
  universal preset pins 13.0), and no documented Intel-only or
  Apple-Silicon-only standalone preset.
- No Homebrew formula/cask for the app itself, no Mac App Store path.
- No code-signing identity setup for development builds (ad-hoc
  signing from `macdeployqt` is what the packaging scripts assume;
  Developer ID + notarization for public distribution is mentioned in
  the packaging docs but not automated - see packaging-macos).
- No `aqtinstall` local-install instructions for macOS (CI uses
  `jurplel/install-qt-action`).
