# Agent skills: build environment & packaging

Project skills for **<APP_NAME>** live in [`.opencode/skills/`](../.opencode/skills/)
(OpenCode project scope) - one `SKILL.md` per skill, discovered by
directory name. They are distilled from the repo (`README.md`,
`CMakeLists.txt`, `CMakePresets.json`, `docs/packagingGeneral.md`,
`Installer/**`, `tools/windows/**`, `.github/workflows/**`) at
`project(VERSION)` 0.1.0; re-check those sources if they drift.

| Skill ID | File | Use when |
|---|---|---|
| `build-environment-windows` | `.opencode/skills/build-environment-windows/SKILL.md` | Windows MSVC + Qt + Ninja setup, `devcmd.bat`, `QT_DIR`/`VS_DIR` |
| `build-environment-linux` | `.opencode/skills/build-environment-linux/SKILL.md` | Linux GCC/Clang + Qt + Ninja setup, glibc baseline, XCB/Wayland system libs |
| `build-environment-macos` | `.opencode/skills/build-environment-macos/SKILL.md` | macOS Xcode/Homebrew setup, `.app` bundle, `macos-universal` preset |
| `packaging-windows` | `.opencode/skills/packaging-windows/SKILL.md` | `windeploy.bat` + `make-installer.bat`, `-windows-offline.exe`, CRT staging, silent install |
| `packaging-linux` | `.opencode/skills/packaging-linux/SKILL.md` | `linuxdeploy.sh` + `make-installer.sh`, ldd/patchelf bundling, `-linux-offline.run`, launcher preflight |
| `packaging-macos` | `.opencode/skills/packaging-macos/SKILL.md` | `macdeploy.sh` + `make-installer.sh`, native vs IFW DMG, `Info.plist` metadata, signing hooks |

Tool discovery without hard-coded version paths is centralised in
[`tools/find_env.py`](../tools/find_env.py); see
[`qtenv.md`](qtenv.md) for probe order, `--write-cmake`, environment
overrides, and unit tests. `tools/windows/devcmd.bat`,
`Installer/Linux/linuxdeploy.sh`, and `Installer/MacOS/macdeploy.sh`
call it automatically.

Each skill stands alone (prerequisites, environment overrides, commands,
staging/wrapping steps, troubleshooting, per-platform gaps). Shared
rules - single version source in `CMakeLists.txt` synced by
`Installer/sync-versions.cmake`, tag-driven `v*` releases, shared
`style.qss`/`controlscript.qs`, deploy-then-wrap split, bundle-the-
runtime-not-the-OS - are restated briefly in each packaging skill; the
full rationale stays in [`packagingGeneral.md`](packagingGeneral.md).
Update the matching platform skill when installer scripts, output
filenames, or metadata change.

## Suggested topics not covered

Not in the repo today, and therefore only flagged (not documented as
fact) in the skills above. Ordered roughly by value:

### Packaging

1. **Code signing & notarization automation.** macOS scripts accept
   `CODESIGN_IDENTITY` / `IFW_SIGN_IDENTITY` but no workflow, secrets
   handling, `notarytool`/`stapler` steps, or Gatekeeper testing exist.
   Windows has no Authenticode signing at all. Largest gap: an unsigned
   macOS DMG is Gatekeeper-blocked for downloaders.
2. **Alternative Linux formats:** .deb/.rpm specs, AppImage and
   Flatpak manifests. The starter `CMakeLists.txt` does not include
   CMake `install()` rules yet; add them if your project needs distro
   packaging. Also missing: `desktop-file-validate` / `lintian` /
   AppStream metainfo, and a full hicolor icon set (if only a single PNG
   is shipped).
3. **Other store/package channels:** MSIX or Microsoft Store,
   Apple `.pkg` / Mac App Store, Homebrew cask - none mentioned.
4. **Release integrity & updates:** SHA-256 checksum files for
   assets, build provenance/SBOM, an IFW update feed / auto-update
   channel (installers are `--offline-only`), downgrade policy.
5. **Third-party license bundle** in the installer (e.g. Qt LGPL and
   ICU notices) alongside <APP_NAME>'s own license text.
6. **Automated install/upgrade/uninstall tests.** Docs require
   manual install-over-self and cold/warm launch checks per platform;
   nothing is scripted (Windows staging has no smoke launch, unlike
   Linux's offscreen `timeout` test and macOS's
   `otool`/`codesign`/`plutil` pre-checks). Record per-format what
   was actually verified, per `packagingGeneral.md`'s own rule.

### Build environment

7. **Reproducible toolchain pins.** No lockfile/devcontainer/VM
   image; local defaults differ from CI pins, and compiler/CMake/Ninja
   versions are ranges or machine paths. `tools/find_env.py` solves
   *discovery* (finding whichever installed tools satisfy the
   minimums), but pinning *which* versions a release was built with
   (and a per-platform bootstrap script beyond Windows' `devcmd.bat`)
   remains open.
8. **Architecture & OS matrix gaps:** Linux aarch64 and Windows
   ARM64 are unsupported (Linux packaging hard-fails non-x86_64);
   no minimum Windows version; no minimum macOS for non-universal
   builds (universal preset pins 13.0); non-Ubuntu distro package
   names absent.
9. **Developer-experience setup:** IDE/debugger configuration (Qt
   Creator, VS Code, CLion, Visual Studio), sanitizers
   (ASan/UBSan), ccache/sccache, `clang-format`/`clang-tidy`,
   WSL2-on-Windows builds, headless GUI run/capture (Xvfb) beyond
   `ctest`'s offscreen mode.
10. **`aqtinstall` as a documented local Qt installer** for all
    three OSes (today it appears only in CI snippets, and only for
    the IFW tool on Windows/Linux).

### Doc sync rule

- When updating `<APP_NAME>` (`CMakeLists.txt` Qt modules such
  as `Core Gui Widgets` + `Test`, installer output filenames, or
  `Info.plist`/desktop entries), update the matching
  `.opencode/skills/*/SKILL.md` and this index in the same change.
  If `README.md` and a packaging skill ever disagree, the scripts win.
