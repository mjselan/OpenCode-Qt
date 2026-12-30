#!/usr/bin/env python3
"""Locate a usable Qt 6 kit, CMake, Ninja, and Qt Installer Framework.

Standard-library only and version-agnostic: explicit environment variables and
`qmake` on PATH are checked first, then well-known install roots are globbed
and each candidate kit is validated (qmake, Qt6Config.cmake, Qt >= the minimum
in CMakeLists.txt, host ABI fit). Nothing about the result is hard-coded to a
particular Qt version or machine path.

Usage:
    python tools/find_env.py [--check|--json|--qt-dir|--verbose]
    python tools/find_env.py --shell [bat|powershell|sh]
    python tools/find_env.py --write-cmake
"""

from __future__ import annotations

import argparse
import glob
import json
import os
import platform
import re
import shutil
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_MIN_QT = (6, 5)


def log(message: str, verbose: bool) -> None:
    if verbose:
        print(message, file=sys.stderr)


def parse_version(text: str) -> tuple[int, ...]:
    parts = re.findall(r"\d+", text)
    return tuple(int(p) for p in parts[:3]) if parts else ()


def minimum_qt_version() -> tuple[int, ...]:
    """Read the Qt 6 minimum from the top-level find_package(Qt6 ...) call."""
    cmake = REPO_ROOT / "CMakeLists.txt"
    if cmake.is_file():
        text = cmake.read_text(encoding="utf-8", errors="replace")
        match = re.search(
            r"find_package\s*\(\s*Qt6\s+([0-9]+(?:\.[0-9]+)*)", text
        )
        if match:
            return parse_version(match.group(1))
    return DEFAULT_MIN_QT


def version_at_least(found: tuple[int, ...], minimum: tuple[int, ...]) -> bool:
    n = max(len(found), len(minimum))
    return tuple(found + (0,) * (n - len(found))) >= tuple(
        minimum + (0,) * (n - len(minimum))
    )


def env_paths(name: str) -> list[str]:
    raw = os.environ.get(name, "")
    return [p for p in raw.split(os.pathsep) if p]


def qmake_candidates(prefix: Path) -> list[Path]:
    bin_dir = prefix / "bin"
    names = ("qmake6.exe", "qmake.exe", "qmake6", "qmake")
    return [bin_dir / name for name in names]


def find_qmake_in_prefix(prefix: Path) -> Path | None:
    for candidate in qmake_candidates(prefix):
        if candidate.is_file():
            return candidate
    return None


def run_qmake(qmake: Path) -> dict[str, str]:
    try:
        result = subprocess.run(
            [str(qmake), "-query"],
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return {}
    if result.returncode != 0:
        return {}
    return {
        line.split(":", 1)[0].strip(): line.split(":", 1)[1].strip()
        for line in result.stdout.splitlines()
        if ":" in line
    }


def qt6_config_dirs(prefix: Path) -> list[Path]:
    return [
        prefix / "lib" / "cmake" / "Qt6",
        prefix / "lib" / "x86_64-linux-gnu" / "cmake" / "Qt6",
        prefix / "lib" / "aarch64-linux-gnu" / "cmake" / "Qt6",
        prefix / "lib" / "arm64-linux-gnu" / "cmake" / "Qt6",
    ]


def has_qt6_config(prefix: Path) -> bool:
    return any(
        (d / "Qt6Config.cmake").is_file() for d in qt6_config_dirs(prefix)
    )


def abi_score(prefix: Path, qmake: Path, props: dict[str, str]) -> int:
    """Prefer the compiler ABI matching this host/toolchain."""
    system = platform.system()
    spec = props.get("QMAKE_XSPEC", "")
    name = str(prefix).lower()
    if system == "Windows":
        if "msvc" in spec.lower() or "msvc" in name:
            return 30
        if "win32-g++" in spec.lower() or "mingw" in name:
            return 10
        return 0
    if system == "Darwin":
        if "macx-clang" in spec.lower() or "clang" in name:
            return 30
        return 10
    if "linux-g++" in spec.lower() or "gcc" in name or "linux_gcc" in name:
        return 30
    if "clang" in spec.lower():
        return 20
    return 10


def candidate_prefixes() -> list[Path]:
    """Return candidate kit roots, explicit environment first, best-effort."""
    seen: set[Path] = set()
    out: list[Path] = []

    def add(path: str | Path | None) -> None:
        if not path:
            return
        p = Path(os.path.expandvars(str(path))).expanduser()
        try:
            p = p.resolve()
        except OSError:
            return
        if p not in seen and p.is_dir():
            seen.add(p)
            out.append(p)

    for var in ("QT_DIR", "Qt6_DIR"):
        add(os.environ.get(var))
    for entry in env_paths("CMAKE_PREFIX_PATH"):
        add(entry)
    for entry in env_paths("PATH"):
        candidate = Path(os.path.expandvars(entry)).expanduser()
        if find_qmake_in_prefix(candidate):
            add(candidate)

    for tool in ("qmake6", "qmake"):
        found = shutil.which(tool)
        if found:
            add(Path(found).parent.parent)

    system = platform.system()
    home = Path.home()
    if system == "Windows":
        roots = [
            os.environ.get("ProgramFiles", r"C:\Program Files"),
            os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)"),
            os.environ.get("LOCALAPPDATA", str(home / "AppData" / "Local")),
        ]
        for root in roots:
            for qt_root in (Path(root) / "Qt",):
                for pattern in ("*", "*/*"):
                    for match in glob.glob(str(qt_root / pattern)):
                        add(match)
        for drive in ("C:", "D:", "E:"):
            for pattern in (
                f"{drive}\\Qt\\*\\*",
                f"{drive}\\Qt\\*",
                f"{drive}\\Qt",
            ):
                for match in glob.glob(pattern):
                    add(match)
        add(home / "Qt")
    elif system == "Darwin":
        for pattern in (str(home / "Qt" / "*" / "*"), str(home / "Qt" / "*")):
            for match in glob.glob(pattern):
                add(match)
        for root in ("/opt/homebrew/opt/qt", "/usr/local/opt/qt",
                     "/opt/qt", "/Library/Qt"):
            add(root)
    else:
        for pattern in (str(home / "Qt" / "*" / "*"), str(home / "Qt" / "*")):
            for match in glob.glob(pattern):
                add(match)
        for root in ("/usr/lib/qt6", "/usr/lib/x86_64-linux-gnu/qt6",
                     "/usr/lib/aarch64-linux-gnu/qt6", "/opt/qt6"):
            add(root)
    return out


def validate_kit(prefix: Path, minimum: tuple[int, ...], verbose: bool) -> dict | None:
    qmake = find_qmake_in_prefix(prefix)
    if not qmake:
        log(f"  reject {prefix}: no qmake", verbose)
        return None
    if not has_qt6_config(prefix):
        log(f"  reject {prefix}: no Qt6Config.cmake", verbose)
        return None
    props = run_qmake(qmake)
    version = parse_version(props.get("QT_VERSION", ""))
    if not version:
        # Distro qmake sometimes omits QT_VERSION; read Qt6ConfigVersion.cmake.
        for d in qt6_config_dirs(prefix):
            ver_file = d / "Qt6ConfigVersion.cmake"
            if ver_file.is_file():
                text = ver_file.read_text(encoding="utf-8", errors="replace")
                m = re.search(r'PACKAGE_VERSION\s+"?([0-9.]+)', text)
                if m:
                    version = parse_version(m.group(1))
                    break
    if not version or not version_at_least(version, minimum):
        log(f"  reject {prefix}: Qt {version or 'unknown'} < {minimum}", verbose)
        return None
    score = abi_score(prefix, qmake, props)
    log(f"  accept {prefix}: Qt {'.'.join(map(str, version))}, score {score}", verbose)
    return {
        "qt_dir": str(prefix),
        "qt_version": ".".join(map(str, version)),
        "qmake": str(qmake),
        "score": score,
        "xspec": props.get("QMAKE_XSPEC", ""),
    }


def find_kits(minimum: tuple[int, ...], verbose: bool) -> list[dict]:
    kits: dict[str, dict] = {}
    for prefix in candidate_prefixes():
        kit = validate_kit(prefix, minimum, verbose)
        if kit:
            kits[kit["qt_dir"]] = kit
    return sorted(
        kits.values(),
        key=lambda k: (k["score"], parse_version(k["qt_version"])),
        reverse=True,
    )


def find_program(names: tuple[str, ...], extra_dirs: list[Path]) -> str | None:
    for name in names:
        found = shutil.which(name)
        if found:
            return found
    for directory in extra_dirs:
        for name in names:
            candidate = directory / name
            if candidate.is_file() and os.access(candidate, os.X_OK):
                return str(candidate)
    return None


def tool_search_dirs(qt_dir: str | None) -> list[Path]:
    dirs: list[Path] = []
    if qt_dir:
        qt = Path(qt_dir)
        dirs += [
            qt / "bin",
            qt.parent.parent / "Tools" / "Ninja",
            qt.parent / "Tools" / "Ninja",
            qt / "Tools" / "Ninja",
            qt.parent.parent / "Tools" / "CMake_64" / "bin",
            qt.parent / "Tools" / "CMake_64" / "bin",
            qt.parent.parent / "Tools" / "CMake" / "CMake.app" / "Contents" / "bin",
        ]
    if platform.system() == "Windows":
        for root in (
            os.environ.get("ProgramFiles", r"C:\Program Files"),
            os.environ.get("LOCALAPPDATA", str(Path.home() / "AppData" / "Local")),
        ):
            dirs += [
                Path(root) / "Qt" / "Tools" / "Ninja",
                Path(root) / "Qt" / "Tools" / "CMake_64" / "bin",
            ]
    return [d for d in dirs if d.is_dir()]


def find_binarycreator(qt_dir: str | None) -> str | None:
    roots: list[Path] = []
    if qt_dir:
        qt = Path(qt_dir)
        roots += [
            qt.parent.parent / "Tools" / "QtInstallerFramework",
            qt.parent / "Tools" / "QtInstallerFramework",
            qt / "Tools" / "QtInstallerFramework",
        ]
    if platform.system() == "Windows":
        roots += [
            Path(os.environ.get("ProgramFiles", r"C:\Program Files"))
            / "Qt" / "Tools" / "QtInstallerFramework",
            Path(os.environ.get("LOCALAPPDATA", str(Path.home() / "AppData" / "Local")))
            / "Qt" / "Tools" / "QtInstallerFramework",
        ]
    else:
        roots.append(Path.home() / "Qt" / "Tools" / "QtInstallerFramework")
    exe = "binarycreator.exe" if platform.system() == "Windows" else "binarycreator"
    for root in roots:
        if not root.is_dir():
            continue
        matches = sorted(
            root.glob(f"*/bin/{exe}"),
            key=lambda p: (parse_version(p.parent.parent.name), str(p)),
            reverse=True,
        )
        if matches:
            return str(matches[0])
    return shutil.which("binarycreator")


def discover(verbose: bool = False) -> dict:
    minimum = minimum_qt_version()
    kits = find_kits(minimum, verbose)
    qt = kits[0] if kits else None
    qt_dir = os.environ.get("QT_DIR") or (qt["qt_dir"] if qt else None)
    search_dirs = tool_search_dirs(qt_dir)
    cmake = find_program(("cmake.exe", "cmake"), search_dirs)
    ninja = find_program(("ninja.exe", "ninja"), search_dirs)
    return {
        "qt_dir": qt["qt_dir"] if qt else None,
        "qt_version": qt["qt_version"] if qt else None,
        "min_qt": ".".join(map(str, minimum)),
        "kits": kits,
        "cmake": cmake,
        "ninja": ninja,
        "ifw": find_binarycreator(qt_dir),
        "ok": bool(qt and cmake and ninja),
    }


def shell_exports(info: dict, style: str) -> str:
    paths: list[str] = []
    if info["qt_dir"]:
        paths.append(str(Path(info["qt_dir"]) / "bin"))
    for tool_key in ("cmake", "ninja"):
        if info[tool_key]:
            parent = str(Path(info[tool_key]).parent)
            if parent not in paths:
                paths.append(parent)
    if style == "bat":
        lines = []
        if info["qt_dir"]:
            lines.append(f'set "QT_DIR={info["qt_dir"]}"')
            lines.append(f'set "CMAKE_PREFIX_PATH={info["qt_dir"]}"')
        lines.append('set "PATH=' + ";".join(paths + ["%PATH%"]) + '"')
        if info["ifw"]:
            lines.append(f'set "IFW_BIN={info["ifw"]}"')
        return "\n".join(lines)
    if style == "powershell":
        lines = []
        if info["qt_dir"]:
            lines.append(f'$env:QT_DIR = "{info["qt_dir"]}"')
            lines.append(f'$env:CMAKE_PREFIX_PATH = "{info["qt_dir"]}"')
        lines.append('$env:PATH = "' + ";".join(paths) + ';$env:PATH"')
        if info["ifw"]:
            lines.append(f'$env:IFW_BIN = "{info["ifw"]}"')
        return "\n".join(lines)
    lines = []
    if info["qt_dir"]:
        lines.append(f'export QT_DIR="{info["qt_dir"]}"')
        lines.append(f'export CMAKE_PREFIX_PATH="{info["qt_dir"]}"')
    lines.append('export PATH="' + ":".join(paths + ["$PATH"]) + '"')
    if info["ifw"]:
        lines.append(f'export IFW_BIN="{info["ifw"]}"')
    return "\n".join(lines)


def write_cmake(info: dict, target: Path) -> bool:
    kits = info["kits"]
    if not kits:
        return False
    lines = [
        "# Generated by tools/find_env.py --write-cmake; do not commit.",
        "# Re-pick a kit by moving the '#' comments between blocks, then",
        "# reconfigure. Deleting this file opts out (QT_DIR / PATH are used).",
        "# Note: cmake -C build/dev-env.cmake --preset ... does NOT work here;",
        "# the preset's CMAKE_PREFIX_PATH=$env{QT_DIR} would override a -C file.",
        "# IFW_BIN / binarycreator:",
        f"#   {info['ifw'] or 'not found'}",
        "",
    ]
    for index, kit in enumerate(kits):
        prefix = "" if index == 0 else "# "
        cmake_path = str(kit["qt_dir"]).replace("\\", "/")
        lines.append(f"{prefix}# Qt {kit['qt_version']} ({kit['xspec'] or 'abi unknown'})")
        lines.append(f'{prefix}set(QT_DIR "{cmake_path}" CACHE PATH "Qt 6 kit" FORCE)')
        lines.append(f'{prefix}set(CMAKE_PREFIX_PATH "{cmake_path}")')
        lines.append("")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("\n".join(lines), encoding="utf-8")
    return True


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--check", action="store_true",
                       help="exit 2 unless Qt, CMake, and Ninja are found")
    group.add_argument("--json", action="store_true",
                       help="print discovery results as JSON")
    group.add_argument("--qt-dir", action="store_true",
                       help="print only the selected Qt prefix")
    group.add_argument("--shell", nargs="?", const="sh",
                       choices=("bat", "powershell", "sh"),
                       help="print shell export commands")
    group.add_argument("--write-cmake", action="store_true",
                       help="write build/dev-env.cmake with all suitable kits")
    parser.add_argument("--verbose", action="store_true",
                        help="log rejected and accepted kits to stderr")
    args = parser.parse_args(argv)

    info = discover(args.verbose)

    if args.check:
        if not info["ok"]:
            log("Qt, CMake, or Ninja is missing", args.verbose)
            return 2
        return 0
    if args.json:
        print(json.dumps(info, indent=2))
        return 0 if info["qt_dir"] else 1
    if args.qt_dir:
        if not info["qt_dir"]:
            return 1
        print(info["qt_dir"])
        return 0
    if args.shell:
        print(shell_exports(info, args.shell))
        return 0 if info["qt_dir"] else 1
    if args.write_cmake:
        target = REPO_ROOT / "build" / "dev-env.cmake"
        if not write_cmake(info, target):
            print("No suitable Qt 6 kit found; build/dev-env.cmake not written",
                  file=sys.stderr)
            return 1
        print(f"Wrote {target} (Qt {info['qt_version']})")
        return 0

    print(f"Qt:      {info['qt_dir'] or 'NOT FOUND'}"
          + (f" ({info['qt_version']}, min {info['min_qt']})" if info["qt_version"] else ""))
    print(f"CMake:   {info['cmake'] or 'NOT FOUND'}")
    print(f"Ninja:   {info['ninja'] or 'NOT FOUND'}")
    print(f"IFW:     {info['ifw'] or 'NOT FOUND'}")
    print(f"Kits:    {len(info['kits'])} suitable")
    return 0 if info["qt_dir"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
