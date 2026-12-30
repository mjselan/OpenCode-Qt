---
name: Packaging - macOS
description: Stage and verify the macOS installer for <APP_NAME> - macdeployqt bundle deployment, Info.plist metadata, and both the native drag-and-drop DMG (default) and the optional Qt Installer Framework DMG. Use when packaging, debugging, signing, or releasing the macOS .dmg, or building the universal Intel+Apple Silicon image.
---

# Packaging - macOS

Two steps, always in order, from the repo root: **deploy** the
`.app` bundle, then **make-installer** wraps it. Two installer
formats exist: native DMG (default, no IFW needed) and IFW DMG
(optional wizard). Sources: `Installer/MacOS/macdeploy.sh`,
`Installer/MacOS/make-installer.sh`, `Installer/MacOS/config/*`,
`Installer/MacOS/packages/<APP_BUNDLE_ID>/meta/*`. Build environment
first: skill `build-environment-macos`.

Outputs: native DMG `<APP_NAME>-<version>-macos.dmg`, IFW DMG
`<APP_NAME>-<version>-macos-offline.dmg`.

## Commands

```bash
./Installer/MacOS/macdeploy.sh       # build release preset + stage .app + macdeployqt
./Installer/MacOS/make-installer.sh  # native DMG (default)
# or: INSTALLER_FORMAT=ifw ./Installer/MacOS/make-installer.sh
# or: ./Installer/MacOS/make-installer.sh --ifw / --dmg / --format=auto
```

Universal (Intel + Apple Silicon):

```bash
<APP_ENV_PREFIX>_PRESET=macos-universal QT_DIR=/path/to/Qt/6.11.1/macos ./Installer/MacOS/macdeploy.sh
./Installer/MacOS/make-installer.sh
```

This is the CI/release configuration (`macos-15` runner, Qt 6.11.1
`clang_64`, artifact kept 1 day; the GitHub Release asset is the
permanent copy).

## Cross-platform rules that apply here too

See [`docs/packagingGeneral.md`](../../../docs/packagingGeneral.md):
one version source in `CMakeLists.txt` synced by
`Installer/sync-versions.cmake` (CI fails on `git diff --exit-code --
Installer` drift), shared `style.qss` / `controlscript.qs` (canonical
source `Installer/Windows/config/`, IFW format only), tag-driven
releases with `[skip ci]` caveat, and "bundle the runtime, not the OS".
Keep `Installer/MacOS/*.sh` committed with mode `100755`.

## Step 1 - `macdeploy.sh` (stage)

`set -Eeuo pipefail`; refuses to run off macOS. Tool discovery:
`QT_DIR` -> `qmake6`/`qmake -query` -> `tools/find_env.py` ->
`brew --prefix qt`; CMake via `PATH` or Qt's bundled Tools; Ninja via
`PATH` or Qt's bundled Tools; `macdeployqt6` via `$MACDEPLOYQT` ->
`$QT_DIR/bin` -> `PATH`. Overrides: `QT_DIR`, `MACDEPLOYQT`,
`<APP_ENV_PREFIX>_PRESET` (default `release`), `CODESIGN_IDENTITY`.
See [`docs/qtenv.md`](../../../docs/qtenv.md) for tool discovery.

1. Build `<APP_ENV_PREFIX>_PRESET` (target `<APP_BINARY>`).
2. Wipe and recreate
   `Installer/MacOS/packages/<APP_BUNDLE_ID>/data/`
   (gitignored; per-platform dir, never clobbers Win/Linux staging).
3. `ditto` the built `<APP_NAME>.app` into the data dir. If the app
   registers file types or document types, add them to the staged
   `Info.plist` with `/usr/libexec/PlistBuddy` *before* `macdeployqt`
   so an optional `-codesign` signs the final plist.
4. `macdeployqt6 <app> -always-overwrite`, plus
   `-codesign=$CODESIGN_IDENTITY` when `CODESIGN_IDENTITY` is set.
   Copies Qt frameworks/plugins into `Contents/Frameworks`.
5. Post-checks: executable still present, `QtCore.framework`
   bundled. A partial deployment fails here, not inside the DMG.

## Step 2 - `make-installer.sh` (wrap)

Pre-checks for **both** formats (each aborts packaging):

- `otool -L` on the app executable: dependency lines must not
  contain `$REPO_ROOT`, `/Users/`, `/opt/`, or `/usr/local/`
  (universal-binary slice headers are filtered out first).
- `plutil -lint Contents/Info.plist`.
- `codesign --verify --deep --strict` on the staged app - an
  unsigned/broken bundle dies here ("rerun macdeploy.sh"). Ad-hoc
  signing produced by `macdeployqt` is enough for local testing.

Formats (`INSTALLER_FORMAT=dmg|ifw|auto`, `--dmg`/`--ifw` flags;
`auto` picks IFW if `binarycreator` is found, else native):

- **Native DMG (default):** `ditto` app + `/Applications` symlink
  into a temp stage, `hdiutil create -volname "<APP_NAME>"
  -format UDZO`, then `hdiutil verify`. Output
  `Installer/MacOS/<APP_NAME>-<version>-macos.dmg`.
- **IFW DMG (optional):** `binarycreator` discovery via `IFW_BIN`
  (file or its `bin` dir) -> `PATH` -> sibling
  `Tools/QtInstallerFramework` of `$QT_DIR` / `~/Qt/Tools/...`,
  preferring `IFW_VERSION` (default 4.11). Runs with
  `--offline-only`, `--template <installerbase>` if present, and
  `--sign $IFW_SIGN_IDENTITY` if set. Output `...-macos-offline.dmg`,
  verified with `hdiutil verify`. This is an IFW wizard wrapped in a
  DMG, **not** an Apple `.pkg`; install target is
  `@ApplicationsDir@/<APP_NAME>` (`config.xml`, also
  `<WizardStyle>Mac</WizardStyle>`, shared `style.qss`/
  `controlscript.qs`). Without `IFW_SIGN_IDENTITY` the IFW wrapper
  app is unsigned.

Version for the filename: `<APP_ENV_PREFIX>_VERSION`, else parsed
from `CMakeLists.txt`, else `0.1.0` (script fallback - a wrong
fallback means the parse broke; check rather than accept).

IFW component script (`meta/installscript.qs`) is default operations
only - macOS has no Start Menu shortcut operation and no registry;
add document-type declarations in the `Info.plist` step if needed.

## Universal builds

`macos-universal` preset: `arm64;x86_64`, deployment target 13.0.
The Qt kit must be universal. An x86_64-only release build requires
Rosetta 2 on Apple Silicon. For other presets set
`CMAKE_OSX_DEPLOYMENT_TARGET` to your oldest supported macOS.

## Verify before tagging

1. Mount the DMG, drag to `/Applications` on a Mac with no Qt;
   launch from Finder (not from the build tree).
2. Exercise the app's main workflow and any registered file types
   cold and warm.
3. `otool -L` the installed executable - no build-machine paths.
4. IFW format only: install, then install again over the same
   target (control-script purge path), then uninstall via the
   maintenance tool.
5. Universal: confirm both slices (`lipo -info`) before release.

Manual re-attach to a release (maintainer only):
`gh release upload vX.Y.Z Installer/MacOS/<APP_NAME>-*.dmg --clobber`
(`brew install gh`, `gh auth login`).

## Not covered in the repo / known gaps

- **No automated Developer ID signing + notarization + stapling**
  workflow or CI secrets documented. Scripts accept
  `CODESIGN_IDENTITY`/`IFW_SIGN_IDENTITY` and public distribution
  needs Developer ID + notarization, but nothing in
  `.github/workflows/` performs it; local testing relies on ad-hoc
  signing. Unsigned apps will be Gatekeeper-blocked for downloaders.
- No Apple `.pkg`, no Mac App Store path, no Homebrew cask.
- No auto-update mechanism (offline-only IFW; native DMG has none).
- Overwrite behaviour for the *native* DMG (drag-over existing app)
  is undocumented/untested in the repo; the tested purge flow is
  IFW-only.
- No documented check that `codesign --verify` behaviour matches
  ad-hoc vs Developer ID expectations across macOS versions.
