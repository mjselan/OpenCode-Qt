#!/usr/bin/env python3
"""Unit tests for tools/find_env.py (fake kits; no Qt installation needed)."""

from __future__ import annotations

import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
import find_env  # noqa: E402


class VersionTests(unittest.TestCase):
    def test_parse_version(self):
        self.assertEqual(find_env.parse_version("6.11.1"), (6, 11, 1))
        self.assertEqual(find_env.parse_version("Qt 6.5"), (6, 5))
        self.assertEqual(find_env.parse_version("none"), ())

    def test_version_at_least(self):
        self.assertTrue(find_env.version_at_least((6, 5, 0), (6, 5)))
        self.assertTrue(find_env.version_at_least((6, 11, 1), (6, 5)))
        self.assertFalse(find_env.version_at_least((6, 4, 9), (6, 5)))
        self.assertFalse(find_env.version_at_least((), (6, 5)))

    def test_minimum_qt_version_from_cmake(self):
        with mock.patch.object(find_env, "REPO_ROOT", Path(tempfile.gettempdir())):
            self.assertEqual(find_env.minimum_qt_version(), (6, 5))
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "CMakeLists.txt").write_text(
                "find_package(Qt6 6.8 REQUIRED COMPONENTS Core Gui Widgets)\n",
                encoding="utf-8",
            )
            with mock.patch.object(find_env, "REPO_ROOT", Path(tmp)):
                self.assertEqual(find_env.minimum_qt_version(), (6, 8))


class KitValidationTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.addCleanup(self.tmp.cleanup)

    def make_kit(self, version: str = "6.11.1", with_config: bool = True) -> Path:
        prefix = self.root / "qt-kit"
        (prefix / "bin").mkdir(parents=True, exist_ok=True)
        qmake = prefix / "bin" / ("qmake6.exe" if os.name == "nt" else "qmake6")
        qmake.write_text("#!/bin/sh\n", encoding="utf-8")
        if with_config:
            config = prefix / "lib" / "cmake" / "Qt6" / "Qt6Config.cmake"
            config.parent.mkdir(parents=True, exist_ok=True)
            config.write_text("# Qt6\n", encoding="utf-8")
        props = {
            "QT_VERSION": version,
            "QMAKE_XSPEC": "win32-msvc" if os.name == "nt" else "linux-g++",
        }
        patcher = mock.patch.object(find_env, "run_qmake", return_value=props)
        patcher.start()
        self.addCleanup(patcher.stop)
        return prefix

    def test_reject_missing_config(self):
        prefix = self.make_kit(with_config=False)
        self.assertIsNone(find_env.validate_kit(prefix, (6, 5), False))

    def test_reject_too_old(self):
        prefix = self.make_kit("6.4.3")
        self.assertIsNone(find_env.validate_kit(prefix, (6, 5), False))

    def test_accept_valid_kit(self):
        prefix = self.make_kit()
        kit = find_env.validate_kit(prefix, (6, 5), False)
        self.assertIsNotNone(kit)
        self.assertEqual(kit["qt_version"], "6.11.1")
        self.assertGreater(kit["score"], 0)


class OutputTests(unittest.TestCase):
    def setUp(self):
        self.info = {
            "qt_dir": "/opt/qt/6.11.1/gcc_64",
            "qt_version": "6.11.1",
            "min_qt": "6.5",
            "kits": [
                {"qt_dir": "/opt/qt/6.11.1/gcc_64", "qt_version": "6.11.1",
                 "xspec": "linux-g++", "score": 30},
                {"qt_dir": "/opt/qt/6.8.3/gcc_64", "qt_version": "6.8.3",
                 "xspec": "linux-g++", "score": 30},
            ],
            "cmake": "/usr/bin/cmake",
            "ninja": "/usr/bin/ninja",
            "ifw": "/opt/Qt/Tools/QtInstallerFramework/4.11/bin/binarycreator",
            "ok": True,
        }

    def test_shell_exports(self):
        for style in ("bat", "powershell", "sh"):
            text = find_env.shell_exports(self.info, style)
            self.assertIn(self.info["qt_dir"], text)
            self.assertIn(self.info["ifw"], text)

    def test_write_cmake_selects_only_first_kit(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "dev-env.cmake"
            self.assertTrue(find_env.write_cmake(self.info, target))
            text = target.read_text(encoding="utf-8")
            self.assertIn('set(QT_DIR "/opt/qt/6.11.1/gcc_64"', text)
            self.assertIn('# set(QT_DIR "/opt/qt/6.8.3/gcc_64"', text)
            self.assertNotIn('\nset(QT_DIR "/opt/qt/6.8.3/gcc_64" CACHE', text)

    def test_cli_json_and_check(self):
        with mock.patch.object(find_env, "discover", return_value=self.info):
            out = io.StringIO()
            with mock.patch("sys.stdout", out):
                self.assertEqual(find_env.main(["--json"]), 0)
                self.assertEqual(find_env.main(["--check"]), 0)
                self.assertEqual(find_env.main(["--qt-dir"]), 0)
            self.assertIn("6.11.1", out.getvalue())
        missing = dict(self.info, ok=False)
        with mock.patch.object(find_env, "discover", return_value=missing):
            self.assertEqual(find_env.main(["--check"]), 2)


if __name__ == "__main__":
    unittest.main()
