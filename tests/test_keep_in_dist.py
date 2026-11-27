"""Pruebas de tools/release.py --keep-in-dist: dist/ guarda el zip y el
.tar.gz del código más recientes, en lugar de los viejos, junto al RPM."""

import importlib.util
import os
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load_release():
    spec = importlib.util.spec_from_file_location(
        "release", os.path.join(ROOT, "tools", "release.py"))
    release = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(release)
    return release


class KeepInDistTest(unittest.TestCase):

    def test_newest_replace_older(self):
        """dist/ keeps the newest zip and source tarball; the RPM stays."""
        release = load_release()
        with tempfile.TemporaryDirectory() as tmp:
            for made, _ in release.KEPT:
                os.makedirs(os.path.join(tmp, os.path.dirname(made)), exist_ok=True)
                with open(os.path.join(tmp, made), "w") as f:
                    f.write("new")
            dist = os.path.join(tmp, "dist")
            os.mkdir(dist)
            for name in ("py-wk-v.0.1.zip", "py-wk-0.1-source.tar.gz",
                         "py-wk-0.1-1.fc45.noarch.rpm"):
                with open(os.path.join(dist, name), "w") as f:
                    f.write("old")
            self.assertEqual(release.keep_in_dist(tmp), 0)
            self.assertEqual(sorted(os.listdir(dist)), sorted(
                ["py-wk-0.1-1.fc45.noarch.rpm"]
                + [os.path.basename(made) for made, _ in release.KEPT]))

    def test_missing_file(self):
        """Without the files to copy it fails."""
        release = load_release()
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(release.keep_in_dist(tmp), 1)


if __name__ == "__main__":
    unittest.main()
