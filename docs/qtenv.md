# Qt6 Build Environment

The tracked `tools/windows/devcmd.bat` wrapper sets up the MSVC + Qt 6 +
Ninja environment automatically (overrides: `QT_DIR`, `VS_DIR`, `VC_ARCH`,
`NINJA_DIR`). To locate Qt once per machine without exporting `QT_DIR`:

```bat
python tools\find_env.py --write-cmake
cmake --preset debug
```

`python tools/find_env.py` (or `python3` on Linux/macOS) probes
env/PATH/well-known roots version-agnostically and validates each kit
against the minimum in `CMakeLists.txt` (Qt 6.5+, CMake 3.21+).
`tools\windows\devcmd.bat`, `Installer/Linux/linuxdeploy.sh`, and
`Installer/MacOS/macdeploy.sh` call it automatically; an explicitly set
`QT_DIR` takes precedence. The `--write-cmake` mode writes
`build/dev-env.cmake` (gitignored) listing every suitable kit best-first
with only the selected block uncommented; re-pick a kit by moving the `#`
comments. The top-level `CMakeLists.txt` includes it before
`find_package(Qt6)`, which is why `cmake -C build/dev-env.cmake --preset
...` alone does not work (the preset's `CMAKE_PREFIX_PATH=$env{QT_DIR}`
overrides the `-C` file). Unit tests: `tests/test_find_env.py`.

## Manual equivalent

Set `QT_DIR` to your Qt 6 MSVC kit root (the directory containing
`bin\qmake6.exe`), prepend `%QT_DIR%\bin` and the Qt-bundled Ninja directory
to `PATH`, and initialize the MSVC x64 environment via `vcvarsall.bat x64`.
Then:

```bat
cmake --preset debug
cmake --build --preset debug
ctest --preset debug
```

## Project settings

- C++20, CMake 3.21+, Ninja generator (`CMakePresets.json`).
- Qt6 modules: Core, Gui, Widgets (Test only when `BUILD_TESTING=ON`).
- `qt_standard_project_setup()` enables AUTOMOC/AUTOUIC/AUTORCC.
- The starter `test_app` test runs with `QT_QPA_PLATFORM=offscreen` via
  CTest, so `ctest --preset debug` works headless.
