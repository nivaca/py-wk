# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Nicolas Vaughan <nicolasvaughan@proton.me>
# This file is part of py-wk. See the LICENSE file for details.

"""Pruebas de las descargas de tools/bundle-appimage.py: cada archivo se
comprueba por su SHA-256, al bajarlo y también en la caché, y lo que no
coincide se borra sin usarse."""

import hashlib
import importlib.util
import os
import tempfile
import unittest
from pathlib import Path

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load_bundle():
    spec = importlib.util.spec_from_file_location(
        "bundle_appimage", os.path.join(ROOT, "tools", "bundle-appimage.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class DownloadTest(unittest.TestCase):

    def setUp(self):
        self.bundle = load_bundle()
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        # (a file:// URL: nothing leaves this computer)
        self.source = Path(self.tmp.name, "upstream.AppImage")
        self.source.write_bytes(b"the real tool")
        self.url = self.source.as_uri()
        self.good = hashlib.sha256(b"the real tool").hexdigest()
        self.target = os.path.join(self.tmp.name, "cache.AppImage")

    def test_right_sum_is_kept(self):
        path = self.bundle.download(self.url, self.target, self.good, "update")
        self.assertEqual(Path(path).read_bytes(), b"the real tool")
        self.assertTrue(os.stat(path).st_mode & 0o100)

    def test_wrong_sum_stops_and_leaves_nothing(self):
        with self.assertRaisesRegex(OSError, "SHA-256"):
            self.bundle.download(self.url, self.target, "0" * 64, "update")
        self.assertEqual(os.listdir(self.tmp.name), ["upstream.AppImage"])

    def test_changed_cache_is_downloaded_again(self):
        Path(self.target).write_bytes(b"something else")
        self.bundle.download(self.url, self.target, self.good, "update")
        self.assertEqual(Path(self.target).read_bytes(), b"the real tool")

    def test_pins_are_fixed(self):
        # (no "continuous" release, and a sum for each file)
        b = self.bundle
        for url in (b.PYTHON_URL, b.APPIMAGETOOL, b.RUNTIME):
            self.assertTrue(url.startswith("https://github.com/"), url)
            self.assertNotIn("continuous", url)
        for digest in (b.PYTHON_SHA256, b.APPIMAGETOOL_SHA256, b.RUNTIME_SHA256):
            self.assertRegex(digest, "^[0-9a-f]{64}$")


if __name__ == "__main__":
    unittest.main()
