# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Nicolas Vaughan <nicolasvaughan@proton.me>
# This file is part of py-wk. See the LICENSE file for details.

"""Pruebas de pyproject.toml: su versión y la de Python que pide son las del
programa (pywk/__init__.py y pywk/version.py), y uv.lock lo sigue."""

from __future__ import annotations

import sys
import tomllib
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from pywk import __version__  # noqa: E402
from pywk.version import MIN_PYTHON  # noqa: E402


def pyproject() -> dict:
    with open(ROOT / "pyproject.toml", "rb") as f:
        return tomllib.load(f)


class TestPyproject(unittest.TestCase):
    def test_version(self):
        # se sube a la vez que __version__
        self.assertEqual(pyproject()["project"]["version"], __version__)

    def test_requires_python(self):
        need = ".".join(map(str, MIN_PYTHON))
        self.assertEqual(pyproject()["project"]["requires-python"], f">={need}")

    def test_lock(self):
        # uv.lock names the project with the same version
        with open(ROOT / "uv.lock", "rb") as f:
            lock = tomllib.load(f)
        ours = [p for p in lock.get("package", []) if p.get("name") == "py-wk"]
        self.assertEqual(len(ours), 1)
        self.assertEqual(ours[0].get("version"), __version__)


if __name__ == "__main__":
    unittest.main()
