# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Nicolas Vaughan <nicolasvaughan@proton.me>
# This file is part of py-wk. See the LICENSE file for details.
"""La firma de los archivos de una versión (tools/sign_release.py): cada archivo y SHA256SUMS firmados, y cada
firma comprobada con solo la clave pública publicada; un archivo cambiado, o otra clave, no se comprueban. Con
una clave hecha aquí, en un GNUPGHOME de la prueba: nunca la del usuario."""

from __future__ import annotations

import contextlib
import hashlib
import io
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import sign_release  # noqa: E402

GPG_ENV = {"PATH": "/usr/bin:/bin"}


def make_key(home: Path, name: str) -> tuple[str, Path]:
    """A key without a passphrase in HOME: its fingerprint, and its public key exported."""
    home.mkdir(mode=0o700)
    env = {"GNUPGHOME": str(home), "PATH": "/usr/bin:/bin"}
    subprocess.run(["gpg", "--batch", "--passphrase", "", "--quick-gen-key", f"{name} <{name}@example.org>",
                    "ed25519", "sign", "never"], env=env, check=True, capture_output=True)
    out = subprocess.run(["gpg", "--batch", "--with-colons", "--list-secret-keys"], env=env, check=True,
                         capture_output=True, text=True).stdout
    fpr = next(line.split(":")[9] for line in out.splitlines() if line.startswith("fpr"))
    public = home.parent / f"{name}.asc"
    public.write_bytes(subprocess.run(["gpg", "--batch", "--armor", "--export", fpr], env=env, check=True,
                                      capture_output=True).stdout)
    return fpr, public


def kill_agent(home: Path) -> None:
    # el gpg-agent de la prueba no debe quedar corriendo
    subprocess.run(["gpgconf", "--kill", "all"], env={**GPG_ENV, "GNUPGHOME": str(home)},
                   capture_output=True)


@unittest.skipIf(not shutil.which("gpg") or sys.platform == "win32", "needs gpg")
class SignReleaseTest(unittest.TestCase):

    def setUp(self):
        # Bajo /tmp: el socket de gpg-agent no cabe en una ruta larga
        self.tmp = Path(tempfile.mkdtemp(prefix="pywk-sign-", dir="/tmp"))
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        home = self.tmp / "gnupg"
        self.fpr, self.public = make_key(home, "release")
        self.addCleanup(kill_agent, home)
        # GNUPGHOME of the test, never the real one
        old = os.environ.get("GNUPGHOME")
        os.environ["GNUPGHOME"] = str(home)
        self.addCleanup(lambda: os.environ.pop("GNUPGHOME") if old is None
                        else os.environ.__setitem__("GNUPGHOME", old))

    def test_every_file_signed_and_checked(self):
        files = []
        for name, data in (("app.whl", b"wheel"), ("app.zip", b"zip"), ("app.rpm", b"rpm")):
            (self.tmp / name).write_bytes(data)
            files.append(self.tmp / name)
        sums = self.tmp / "SHA256SUMS"
        self.assertEqual(sign_release.main(["--key", self.fpr, "--public", str(self.public),
                                            "--sums", str(sums), *map(str, files)]), 0)
        self.assertEqual(sums.read_text(), "".join(
            f"{hashlib.sha256(f.read_bytes()).hexdigest()}  {f.name}\n" for f in files))
        for f in files + [sums]:
            self.assertTrue(f.with_name(f.name + ".asc").read_text()
                            .startswith("-----BEGIN PGP SIGNATURE-----"))
        self.assertEqual(sign_release.verify(files + [sums], self.public), [])
        # (a file changed after it was signed: its signature is bad)
        files[0].write_bytes(b"wheel, changed")
        (bad,) = sign_release.verify(files, self.public)
        self.assertTrue(bad.startswith("app.whl:"))

    def test_another_key_does_not_check(self):
        """The key published must be the one that signed: with another, nothing verifies,
        and the release stops."""
        _other_fpr, other = make_key(self.tmp / "other-home", "other")
        self.addCleanup(kill_agent, self.tmp / "other-home")
        (self.tmp / "app.zip").write_bytes(b"zip")
        args = ["--key", self.fpr, "--public", str(other), "--sums", str(self.tmp / "SHA256SUMS"),
                str(self.tmp / "app.zip")]
        self.assertEqual(sign_release.main(args), 1)

    def test_missing_files_are_said(self):
        err = io.StringIO()
        # lo que dice va a stderr
        with contextlib.redirect_stderr(err):
            status = sign_release.main(["--key", self.fpr, "--public", str(self.public),
                                        "--sums", str(self.tmp / "S"),
                                        str(self.tmp / "nothing.zip")])
        self.assertEqual(status, 1)
        self.assertIn("missing", err.getvalue())


if __name__ == "__main__":
    unittest.main()
