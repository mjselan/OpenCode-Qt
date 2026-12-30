---
name: Packaging - Windows
description: Stage and verify the Windows offline installer for <APP_NAME> with windeployqt + Qt Installer Framework (binarycreator), including the MSVC CRT, Start Menu shortcuts, silent install, and upgrade-overwrite behaviour. Use when packaging, installing, upgrading, or debugging the Windows -windows-offline.exe installer.
---

# Packaging - Windows

Offline installer built with Qt Installer Framework 4.x (scripts
prefer 4.11) + `windeployqt`. Two steps, always in order, from the
repo root: **deploy** (stage a self-contained tree) then
**make-installer** (wrap it). Sources: `Installer/README.md`,
`Installer/Windows/windeploy.bat`, `Installer/Windows/make-installer.bat`,
`Installer/Windows/config/*`,
`Installer/Windows/packages/<APP_BUNDLE_ID>/meta/*`,
`tools/windows/devcmd.bat`. Build environment first: skill
`build-environment-windows`.

## Commands

```bat
tools\windows\devcmd.bat Installer\Windows\windeploy.bat
tools\windows\devcmd.bat Installer\Windows\make-installer.bat
```

Output: `Installer\Windows\<APP_NAME>-<version>-windows-offline.exe`,
where `<version>` is `$<APP_ENV_PREFIX>_VERSION` if set, else parsed
from `CMakeLists.txt` `project(VERSION ...)` (currently 0.1.0).

CI note: when run under GitHub Actions (`VSCMD_VER` set by
`ilammy/msvc-dev-cmd`) `windeploy.bat` calls `cmake` directly
instead of re-entering `devcmd.bat`. In `cmd` steps, scripts must be
invoked with `call` (`call Installer\Windows\windeploy.bat`) or
control never returns to the second script.

## Cross-platform rules that apply here too

See [`docs/packagingGeneral.md`](../../../docs/packagingGeneral.md) and
[`docs/qtenv.md`](../../../docs/qtenv.md): one version source in
`CMakeLists.txt` synced by `Installer/sync-versions.cmake` (CI fails
on `git diff --exit-code -- Installer` drift), shared `style.qss` /
`controlscript.qs` (canonical source
`Installer/Windows/config/`), tag-driven `v*` releases with
`[skip ci]` caveat, and "bundle the runtime, not the OS". Component
id is `<APP_BUNDLE_ID>` on every platform; the app's license text
(under `meta/`) is presented in the wizard for acceptance.

## Step 1 - `windeploy.bat` (stage)

Stages into `Installer\Windows\packages\<APP_BUNDLE_ID>\data`
(gitignored, wiped at the start of every run):

1. Configure + build the `release` preset
   (`<APP_ENV_PREFIX>_SKIP_BUILD=1` reuses `build\release`).
2. Copy `<APP_BINARY>.exe`; run `windeployqt6`/`windeployqt` from
   `%QT_DIR%\bin` with `--no-translations` (UI is English-only),
   `--no-system-d3d-compiler`, `--no-opengl-sw`. It stages
   `Qt6*.dll` + platform/style/imageformat plugins + `dxil.dll`/
   `dxcompiler.dll`. Any `vc_redist.x64.exe` it drops is deleted -
   the explicit CRT below supersedes it.
3. Copy MSVC CRT DLLs (`vcruntime140.dll`, `vcruntime140_1.dll`,
   `msvcp140.dll`) from the newest `Microsoft.VC145.CRT`/`VC143.CRT`
   under the VS redist root. Discovery order: `VC_REDIST_ROOT`
   override -> `%VCToolsRedistDir%` -> `vswhere` -> well-known VS
   18/2022/BuildTools paths; version dirs compared numerically
   (14.44 beats 14.9). No `vc_redist` bootstrapper is shipped.

Layout must stay: exe + DLLs at `data\` root and plugins in their Qt
subfolders. Failures that would produce a broken package abort the
script.

## Step 2 - `make-installer.bat` (wrap)

- Runs the version sync (above; skipped with a warning if `cmake`
  is not on `PATH`).
- Verifies the staged `<APP_BINARY>.exe` exists - if not, you
  skipped step 1.
- Finds `binarycreator.exe`: `IFW_BIN` override (file **or** its
  `bin` directory) -> sibling `Tools\QtInstallerFramework` of the
  Qt kit (preferring 4.11, else numerically newest) ->
  `C:\Qt\Tools\QtInstallerFramework` -> `PATH`. Default if unset:
  `C:\Qt\Tools\QtInstallerFramework\4.11\bin`.
- Runs `binarycreator --config config\config.xml --packages packages
  --offline-only <output>` and verifies the output exists.

`config/config.xml`: `TargetDir=@ApplicationsDir@/<APP_NAME>`
(default `C:\Program Files\<APP_NAME>`), `StartMenuDir`,
`AllowNonAsciiCharacters`/`AllowSpaceInPath=true`.

Environment overrides: `IFW_BIN`, `QT_DIR`,
`<APP_ENV_PREFIX>_VERSION`, plus `windeploy.bat`'s `QT_DIR`,
`VC_REDIST_ROOT`, `<APP_ENV_PREFIX>_SKIP_BUILD`.

## What the installer does at install time

`meta/installscript.qs` (`systemInfo.productType === "windows"`):

- Start Menu shortcuts: app and `maintenancetool.exe`
  ("Uninstall <APP_DISPLAY_NAME>"), icons from the exe. IFW operations
  are transactional, so uninstall removes them.
- Add `RegisterFileType` operations here if the app registers file
  types; keep the extension, MIME type, icon, and ProgId in one place.

Overwrite/upgrade (`config/controlscript.qs`, shared by all
platforms): on the target-directory page it detects an existing
install by `maintenancetool.exe` in the target dir, prompts, and on
Yes runs the old tool's `purge -c` then installs; on No it re-arms
IFW's directory-in-use protection. Testing "install twice into the
same directory" is the highest-value manual check.

## Install / uninstall / silent

```bat
:: GUI wizard (default target C:\Program Files\<APP_NAME>)
Installer\Windows\<APP_NAME>-<version>-windows-offline.exe

:: Silent / unattended
Installer\Windows\<APP_NAME>-<version>-windows-offline.exe install --default-answer --confirm-command TargetDir=C:/path/to/install

:: Uninstall: Start Menu entry, install dir, or Settings > Installed Apps
maintenancetool.exe
```

## Verify before tagging

1. Install on a clean machine/VM (no Qt installed) - must launch
   with no environment variables set.
2. Exercise the app's main workflow and any registered file types
   cold start and while already running.
3. Install a second time over the first (same target dir) - purge
   path, no stale files/registry keys.
4. Uninstall - shortcuts, associations, and files all gone.

## Not covered in the repo / known gaps

- **No Authenticode signing** (no cert, timestamping, or CI signing
  step), no MSIX/Store packaging, no checksums file for release
  assets, no auto-update feed - `--offline-only` by design.
- No post-deploy smoke launch in `windeploy.bat` (unlike Linux's
  offscreen `timeout` test and macOS's `otool`/`codesign` checks);
  a broken staged tree is only caught by trying it.
- Packaging docs do not document per-user vs per-machine install
  choice, downgrade behaviour, or enterprise deployment beyond the
  one silent-install line above.
- Third-party license notices for bundled Qt/ICU are not generated
  into the installer (only the app's own license text is presented).
