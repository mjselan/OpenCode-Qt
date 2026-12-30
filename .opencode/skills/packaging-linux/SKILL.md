---
name: Packaging - Linux
description: Stage and verify the Linux offline installer for <APP_NAME> - ldd/patchelf runtime bundling into a self-contained tree with qt.conf/RPATH, the launcher-wrapper preflight, and the Qt Installer Framework .run wrapper. Use when packaging, debugging, or releasing the Linux installer, or when the packaged app fails to start with platform-plugin errors.
---

# Packaging - Linux

Offline installer built with Qt Installer Framework 4.x (scripts
prefer 4.11, `binarycreator`) around a hand-assembled, self-contained
tree (there is no `linuxdeployqt` in Qt 6 for this). Two steps, always
in order, from the repo root: **deploy** (stage the tree) then
**make-installer** (wrap it). Sources: `Installer/Linux/linuxdeploy.sh`,
`Installer/Linux/make-installer.sh`, `Installer/Linux/<APP_BINARY>.sh`,
`Installer/Linux/<APP_BINARY>.desktop`, `config/*`, and
`packages/<APP_BUNDLE_ID>/meta/*`. Build environment first: skill
`build-environment-linux`.

Outputs: `<APP_NAME>-<version>-linux-offline.run`.

## Commands

```bash
./Installer/Linux/linuxdeploy.sh   # Qt auto-located by tools/find_env.py; QT_DIR=... only to override
./Installer/Linux/make-installer.sh
chmod +x Installer/Linux/<APP_NAME>-<version>-linux-offline.run
./Installer/Linux/<APP_NAME>-<version>-linux-offline.run
```

Run on **Ubuntu 24.04 x86_64** (oldest supported). `linuxdeploy.sh`
dies on non-Linux and on any arch but x86_64. Prerequisites beyond a
normal build: `patchelf` (`sudo apt install patchelf`), plus the full
XCB/Wayland runtime library list in the `build-environment-linux`
skill. Overrides: `QT_DIR`, `<APP_ENV_PREFIX>_PRESET` (default
`release`), and in make-installer `IFW_BIN`, `IFW_VERSION` (default
4.11), `<APP_ENV_PREFIX>_VERSION`. Tool discovery and cross-platform
packaging rules live in [`docs/qtenv.md`](../../../docs/qtenv.md) and
[`docs/packagingGeneral.md`](../../../docs/packagingGeneral.md): one
version source in `CMakeLists.txt`, synced metadata via
`Installer/sync-versions.cmake`, shared `style.qss` /
`controlscript.qs`, bundle the runtime not the OS, and tag-driven
`v*` releases.

## Step 1 - `linuxdeploy.sh` (stage)

`set -Eeuo pipefail`. Stages into
`Installer/Linux/packages/<APP_BUNDLE_ID>/data/` (gitignored, wiped
each run):

1. Build `<APP_ENV_PREFIX>_PRESET` (default `release`, target
   `<APP_BINARY>`).
2. Stage the binary as `<APP_BINARY>.bin` (`strip --strip-unneeded` if
   available) and the committed launcher wrapper `<APP_BINARY>.sh` as
   `<APP_BINARY>`. The wrapper keeps the `<APP_BINARY>` name so
   `.desktop` files and user habits are unaffected; it preflights
   system SONAMEs (below) then `exec`s the real binary - the check is
   advisory and never blocks launch.
3. Bundle shared libraries by `ldd` closure - first the binary, then
   repeated passes over staged `lib/` until closed, then a pass over
   every staged plugin, then one more closure pass. Only these are
   bundled: `libQt6*.so*`, `libicu*.so*`. Hard checks:
   `libQt6Core`, `libQt6Gui`, `libQt6Widgets`, and plugin-needed
   `libQt6XcbQpa`, `libQt6WaylandClient`, `libQt6OpenGL`,
   `libQt6Network`, `libQt6Svg` must all have been captured.
4. Copy Qt plugins (skipping `*.debug` and kiosk backends
   eglfs/linuxfb/vnc/vkkhrdisplay/minimalegl, plus `libqtiff`,
   `libqmng`, `libqpdf`): `platforms` (**only** `libqxcb.so`,
   `libqwayland.so`, `libqminimal.so`, `libqoffscreen.so`),
   `platformthemes`, `xcbglintegrations`,
   `wayland-graphics-integration-client`, `wayland-shell-integration`,
   `wayland-decoration-client`, `imageformats`, `iconengines`,
   `styles`, `networkinformation`, `tls`, `generic`,
   `platforminputcontexts`. `libqxcb.so` presence is asserted.
5. Relocatability: write `qt.conf` (`Prefix=.`, `Libraries=lib`,
   `Plugins=plugins`) and `patchelf` RPATHs -
   `$ORIGIN/lib` on the binary, `$ORIGIN` on staged libs,
   `$ORIGIN/../../lib` on plugins. No `LD_LIBRARY_PATH` needed.
6. Stage `<APP_BINARY>.png` + `<APP_BINARY>.desktop` (reference
   copies).
7. Self-containment audit: with `LD_LIBRARY_PATH=<staged>/lib`,
   every bundled Qt/ICU SONAME of the binary **and
   every staged plugin** must resolve; the binary must not resolve
   into the repo build tree. System libraries (`/lib`, `/usr/lib`:
   xcb, fontconfig, Mesa/GL, libssl...) are deliberately **not**
   bundled - Ubuntu 24.04 provides them.
8. glibc baseline measurement: max `GLIBC_*` across binary + libs
   via `objdump -T`, compared to 2.39 (Ubuntu 24.04). Newer =
   loud warning to build on 24.04 itself.

## Launcher wrapper (`<APP_BINARY>.sh`)

Before exec, checks the install tree is complete (binary, `qt.conf`,
`libqxcb.so`, `libQt6XcbQpa/WaylandClient/OpenGL/Network/Svg`) and
preflights the system SONAMEs the xcb/Wayland plugins need
(`libxcb-cursor.so.0`, `libxkbcommon*`, `libwayland-*`, `libEGL/GL`,
fontconfig, freetype, dbus, glib...) via `ldconfig -p`. Missing ones
print the exact `sudo apt install ...` line (same package list as
`release.yml`) instead of Qt's cryptic platform-plugin error, then
tries to start anyway. `<APP_ENV_PREFIX>_LDCONFIG` is overridable for
tests.

## Step 2 - `make-installer.sh` (wrap)

- Requires staged `<APP_BINARY>.bin`, launcher,
  `plugins/platforms/libqxcb.so`, `qt.conf`, `<APP_BINARY>.png`.
- Runs the version sync; `ldd` audit: no `not found`, no repo
  `build/`/`out/` paths in the binary's deps.
- **Smoke test:** launches the staged launcher with
  `QT_QPA_PLATFORM=offscreen` under `timeout 10s` and fails if
  output matches Qt platform-plugin / shared-library load errors
  (the starter app has no `--help`; still-running = Qt initialised
  fine). Skipped with a warning if `timeout` is absent.
- Finds `binarycreator`: `IFW_BIN` -> `PATH` -> sibling
  `Tools/QtInstallerFramework` of `$QT_DIR` / `~/Qt/Tools/...`
  (prefer `IFW_VERSION`, default 4.11).
- `binarycreator --offline-only [--template installerbase]
  <APP_NAME>-<version>-linux-offline.run`, then `chmod +x`.

`config/config.xml`: `TargetDir=@HomeDir@/<APP_NAME>` (no sudo
needed; `--root /opt/<APP_NAME>` for system-wide - see script
output), shared `style.qss`/`controlscript.qs`.
`meta/installscript.qs` (branched on `kernelType === "linux"`, since
`productType` is the distro id here): `chmod +x` on launcher and
binary (the bit can be lost in the archive), and
`CreateDesktopEntry` writing
`~/.local/share/applications/<APP_BINARY>.desktop` with
`Exec=@TargetDir@/<APP_BINARY> %F`,
`Icon=@TargetDir@/<APP_BINARY>.png`, `Categories=Development;Utility;`.
Add a `MimeType=` line if the app registers file types. All
transactional - uninstall removes the entry with the files. Note the
desktop entry points at the **installed** PNG, so no
hicolor/`gtk-update-icon-cache` step is needed; the committed
`<APP_BINARY>.desktop` in `Installer/Linux/` (with
`X-AppImage-Version=0.1.0`) is a reference copy.

## Troubleshooting (packaged app won't start)

`qt.qpa.plugin: Could not load the Qt platform plugin "xcb" ...
xcb-cursor0 ... is needed` (or `"wayland"`) = a *system* library is
missing on the target (intentionally not bundled), not a packaging
bug - install the apt list (wrapper prints it). Confirm on any
machine (empty output = good):

```bash
ldd ~/<APP_NAME>/plugins/platforms/libqxcb.so | grep "not found"
ldd ~/<APP_NAME>/<APP_BINARY>.bin | grep "not found"
```

"Incomplete installation" from the wrapper = partial copy / failed
install - reinstall, and rerun `linuxdeploy.sh` if it persists.
`GLIBC_x.y not found` at launch = binary built on too-new Ubuntu;
rebuild on 24.04.

## Verify before tagging

1. Clean Ubuntu 24.04 VM (no Qt): install (default `~/<APP_NAME>`
   and `--root /opt/...`), launch via launcher + desktop entry.
2. Exercise the app's main workflow and any registered file types
   via file manager (cold and warm start).
3. Install a second time over the first (purge prompt path), then
   uninstall - desktop entry and files gone.
4. Run the `ldd ... | grep "not found"` checks above on the target.
5. Confirm the glibc-baseline line from `linuxdeploy.sh` is <= 2.39.

## Not covered in the repo / known gaps

- **No distro packages** (.deb/.rpm), **no AppImage/Flatpak**
  manifests, and the starter `CMakeLists.txt` does not include CMake
  `install()` rules yet - add them if your project needs distro
  packaging. Only the IFW `.run` is produced/tested.
- x86_64 only - no aarch64 Linux build/packaging path.
- No `desktop-file-validate`, `lintian`, or metainfo/AppStream file;
  no scalable icon set (single 256x256 PNG; install it as
  `hicolor/256x256/apps/<APP_BINARY>.png` if you add CMake `install()`
  rules).
- No checksums/signature for the `.run`, no auto-update feed
  (`--offline-only`), no documented per-user vs system-wide
  (`--root`) install policy beyond the script's closing messages.
- No translation files are explicitly staged by `linuxdeploy.sh`.
