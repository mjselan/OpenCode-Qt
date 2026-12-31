# OpenCode-Qt Agent Instructions

## Project Placeholders

Replace these when starting a project:

- `JsonEditor` - project and display target name
- `jsoneditor` - executable / binary target name
- `com.mjselan.jsoneditor` - macOS bundle identifier and installer component id
- Qt minimum version: 6.5
- C++ standard: C++20

## Build Commands

Linux / macOS:

```bash
python3 tools/find_env.py --write-cmake
cmake --preset debug
```

Windows (from `tools\windows\devcmd.bat`, or run the command through it):

```bat
tools\windows\devcmd.bat cmake --preset debug
```

## Skills

Platform build and packaging skills live in `.opencode/skills/`.
Index and conventions: `docs/skills.md`.

Before you write or change C++/Qt code, read docs/CONVENTIONS.md.

## Signatures

1. Check Qt 6 APIs with the `qt-docs` MCP server before you write code.
2. Check project symbols with `clangd` (via the `lsp` tool or `clangd-mcp-server`) before you call them.
3. Fix `clangd` errors after each file change.

## Commits

Do not tag a commit that contains `[skip ci]` or `[ci skip]`.
