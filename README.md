# OpenCode-Qt

A reusable Qt 6 / C++20 project template with build-environment and packaging
skills, cross-platform installer scripts, CMake presets, and OpenCode V2
configuration.

## 1. Copy into a new Qt 6 project

1. Copy the contents of this repository (excluding `.git/`) into your new
   project root, then run `git init` if you want a fresh history.
2. Replace every placeholder listed in the table below across files **and**
   file/directory names that contain a placeholder (for example
   `Installer/Linux/<APP_BINARY>.sh`, `Installer/Linux/<APP_BINARY>.desktop`,
   `Installer/Linux/<APP_BINARY>.png`, and
   `Installer/*/packages/<APP_BUNDLE_ID>/`).
3. `src/main.cpp` and `tests/test_app.cpp` already exist as minimal stubs.
   Replace them with your application code as needed.
4. Create a 256x256 PNG icon at `Installer/Linux/<APP_BINARY>.png` before
   you run `Installer/Linux/linuxdeploy.sh`.
5. Keep `docs/CONVENTIONS.md` and update the platform skills when your
   build/packaging options change.

> **Note:** CI fails on the unedited `OpenCode-Qt` template because
> `<APP_NAME>` and `<APP_BINARY>` contain `<` and `>` characters, which are
> invalid in CMake project/executable names. Use `[skip ci]` in commit
> messages for commits to `OpenCode-Qt` itself.

| Placeholder | Replace with |
|---|---|
| `<APP_NAME>` | Project/executable target name, e.g. `MyApp` |
| `<APP_BINARY>` | Binary/launcher name, e.g. `myapp` |
| `<APP_BUNDLE_ID>` | macOS bundle identifier and installer component id, e.g. `com.example.myapp` |
| `<APP_DISPLAY_NAME>` | Human-readable application name, e.g. `My App` |
| `<APP_ENV_PREFIX>_` | Environment-variable prefix, e.g. `MYAPP_` |
| `<GITHUB_OWNER>` | GitHub user/org for releases and links |
| `<COPYRIGHT_OWNER>` | Copyright holder and installer publisher |

## 2. First-time build

```bash
python3 tools/find_env.py --write-cmake
cmake --preset debug
cmake --build --preset debug
ctest --preset debug
```

On Windows, run commands through the wrapper:

```bat
python tools\find_env.py --write-cmake
tools\windows\devcmd.bat cmake --preset debug
```

See `docs/qtenv.md` for tool discovery details and `docs/skills.md` for the
platform build and packaging skill index.

## 3. Enable `clangd` on OpenCode V2

OpenCode V2 does not run language servers by itself. Choose one of these:

### Recommended: `opencode-v2-lsp-support` (fewer tokens)

1. Clone the plugin into `.opencode/plugins/`:

   ```bash
   git clone https://github.com/christensenjairus/opencode-v2-lsp-support \
     .opencode/plugins/opencode-v2-lsp-support
   ```

   Or add its absolute path to `plugins` in your global
   `~/.config/opencode/opencode.json` so the plugin stays machine-local.
2. Install its dependencies inside that folder:

   ```bash
   cd .opencode/plugins/opencode-v2-lsp-support
   npm ci --ignore-scripts
   ```
3. Make sure `clangd` is on `PATH`. The project `.clangd` and `lsp.clangd`
   block in `opencode.json` point at `build/debug` compile commands.

### Alternative: `clangd-mcp-server`

If you prefer MCP over a plugin, add `clangd-mcp-server` under
`mcp.servers` in `opencode.json`. This adds more tool descriptions to
every prompt, so it uses more tokens than the plugin.

## 4. `opencode.json` cross-platform note

Keep machine-specific paths (such as a Windows `clangd.exe` path or a
cloned plugin path) in your global `~/.config/opencode/opencode.json`, not
in the repository's `opencode.json`. That keeps the tracked configuration
portable across machines.
