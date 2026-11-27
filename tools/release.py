#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Nicolas Vaughan <nicolasvaughan@proton.me>
# This file is part of py-wk. See the LICENSE file for details.
"""Publica una versión de py-wk en GitHub (con gh) y en Codeberg (con
tea): la etiqueta vVERSION (la versión de pywk/__init__.py), firmada, con el
zip, la AppImage, el .deb y el RPM firmado adjuntos (el RPM también va a
Copr), cada uno con su firma (FILE.asc), con SHA256SUMS y su firma, y con
la clave pública que los comprueba todos.

Todo se firma con la clave del proyecto (SIGNING_KEY de
packaging/build-rpm.sh), y cada firma se comprueba, con la clave pública que
se publica, antes de publicar nada.

    python3 tools/release.py [--redo] [--notes TEXT | --notes-file FILE]
                             [--no-build] [--no-appimage] [--no-deb]
                             [--no-rpm | --no-copr]
                             [--only github|codeberg] [--dry-run] [--yes]

En orden, y cada paso solo si hace falta:

1. comprueba que el repositorio está en main, sin nada pendiente de commit,
   que las herramientas están instaladas (gh, tea, gpg; salvo con --no-rpm,
   rpmbuild y copr-cli) y que la clave de firma está en el llavero de gpg
   de esta máquina;
2. hace el zip y la AppImage en build/release/ (tools/bundle-zip.py
   y tools/bundle-appimage.py), salvo con --no-build (entonces usa los que
   haya en build/release/); también el .deb en build/release/
   (packaging/build-deb.py), salvo con --no-deb; salvo con --no-rpm, también
   el RPM firmado en build/rpm/ (packaging/build-rpm.sh --sign, que comprueba
   su firma). Luego firma cada archivo (tools/sign_release.py:
   FILE.asc, build/release/SHA256SUMS y su .asc) y
   comprueba cada firma solo con la clave pública que se publica
   (packaging/RPM-GPG-KEY-py-wk). gpg pide la frase de contraseña;
3. pone en HEAD la etiqueta vVERSION, firmada con la misma clave (git tag --sign),
   y la comprueba (git tag --verify). Si la etiqueta ya está en otro
   commit, se detiene, salvo que --redo la mueva;
4. manda main y la etiqueta al remoto (origin, cuyas direcciones de push son
   GitHub y Codeberg; --redo manda la etiqueta con --force). Si cada forja
   tiene ya la etiqueta se le pregunta a cada dirección de push, porque puede
   que el remoto no tenga ninguna dirección de la que traer (fetch);
5. en cada forja, crea la versión de la etiqueta, o conserva la que haya,
   y le adjunta los archivos, que reemplazan a los del mismo nombre;
6. salvo con --no-rpm o --no-copr, manda el RPM fuente a Copr (copr-cli build, proyecto
   nivaca/py-wk). Copr lo construye para cada Fedora del proyecto y lo
   firma con su propia clave; cada construcción necesita una version-release
   mayor que la anterior, así que hay que haber subido la del spec
   (rpmdev-bumpspec, véase packaging/COPR.org);
7. salvo con --no-apt o --no-deb, añade el paquete de Debian al repositorio APT
   de estos programas, github.com/nivaca/apt, con su herramienta
   (../apt/tools/apt_repo.py: el índice, firmado y comprobado).

Antes de hacer nada, muestra las órdenes que va a correr y pregunta; con --yes
no pregunta, con --dry-run solo las muestra. Las notas de una versión nueva son
--notes, --notes-file o, si no, las que hace GitHub con los commits (en
Codeberg, ninguna); una versión que ya está conserva sus notas.

Los repositorios salen de las direcciones de push del remoto; tea usa el
login llamado codeberg, salvo que --tea-login diga otro.

Hecha la publicación, en dist/ quedan solo el RPM (que packaging/build-rpm.sh
copia allí y deja también en build/rpm/), el zip y el código fuente del
depósito (NOMBRE-VERSIÓN-source.tar.gz, de build/zenodo/), cada uno en lugar
de los de versiones anteriores; al final se borran build/release/ y
build/zenodo/, pues las forjas y Zenodo ya tienen lo demás (la AppImage, el
.deb, SHA256SUMS y todas las firmas).

El depósito para Zenodo se reúne en build/zenodo/ después de la etiqueta
(tools/zenodo.py collect: el árbol de la etiqueta, firmado, con SHA256SUMS y
la clave pública), y al final se sube a Zenodo y se publica (el token, de
$ZENODO_TOKEN o del llavero), salvo con --no-zenodo. Allí queda publicado,
con un DOI nuevo; con --zenodo-draft queda como borrador, para publicarlo a mano.
"""

import argparse
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
from pathlib import Path
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from pywk.version import NAME, VERSION  # noqa: E402

TAG = f"v{VERSION}"
# Lo que se publica se hace en build/release/, no en dist/: aquí, en dist/,
# solo se guardan el RPM, el zip y el .tar.gz del código, lo último de cada uno
OUT = os.path.join("build", "release")
ZIP = os.path.join(OUT, f"{NAME}-v.{VERSION}.zip")
SOURCE = os.path.join("build", "zenodo", f"{NAME}-{VERSION}-source.tar.gz")
# What dist/ keeps besides the RPM, the newest of each kind: (file, pattern of
# the older ones)
KEPT = ((ZIP, f"{NAME}-v.*.zip"), (SOURCE, f"{NAME}-*-source.tar.gz"))
APPIMAGE = os.path.join(OUT, f"{NAME}-v.{VERSION}-x86_64.AppImage")
#  El .deb que hace packaging/build-deb.py (su REVISION es la 1); su firma,
#  .deb.asc, la hace tools/sign_release.py con las de los demás archivos
DEB = os.path.join(OUT, f"{NAME}_{VERSION}-1_all.deb")
# La herramienta del repositorio APT de estos programas: el proyecto apt, junto a este (github.com/nivaca/apt)
APT_TOOL = Path(__file__).resolve().parent.parent.parent / "apt" / "tools" / "apt_repo.py"
BRANCH = "main"
#  Where tea runs: outside the repository, as tea reads the remote's fetch
#  address there (which origin may not have) even when --repo is given
TEA_CWD = tempfile.gettempdir()
FORGES = {"github": "github.com", "codeberg": "codeberg.org"}
SPEC = os.path.join("packaging", f"{NAME}.spec")
#  The public key published with every release (and the one every
#  signature is checked against)
PUBLIC_KEY = os.path.join("packaging", f"RPM-GPG-KEY-{NAME}")
SUMS = os.path.join(OUT, "SHA256SUMS")
COPR_PROJECT = NAME             # (of the copr-cli user, nivaca)


def zenodo_token() -> bool:
    """Whether tools/zenodo.py finds a Zenodo token, in $ZENODO_TOKEN or
    in the desktop keyring (secret-tool)."""
    tool = os.path.join(os.path.dirname(os.path.dirname(
        os.path.abspath(__file__))), "tools", "zenodo.py")
    done = subprocess.run([sys.executable, tool, "check-token"],
                          capture_output=True, check=False)
    return done.returncode == 0


def signing_key() -> str:
    """The project's signing key, as packaging/build-rpm.sh pins it."""
    with open(os.path.join(ROOT, "packaging", "build-rpm.sh"), encoding="utf-8") as f:
        m = re.search(r'SIGNING_KEY="\$\{SIGNING_KEY:-([0-9A-F]{40})\}"', f.read())
    return m.group(1) if m else ""


def rpm_nvr() -> str:
    """NAME-VERSION-RELEASE of the RPM that packaging/build-rpm.sh makes, as
    its spec says (py-wk-1.6-1.fc45); stops if the spec is not at VERSION."""
    try:
        nvr = subprocess.run(
            ["rpmspec", "-q", "--srpm", "--qf", "%{name}-%{version}-%{release}", SPEC],
            cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        sys.exit("release.py: rpmspec cannot read the spec (sudo dnf install rpm-build)")
    if not nvr.startswith(f"{NAME}-{VERSION}-"):
        sys.exit(f"release.py: {SPEC} is not at version {VERSION} "
                 f"(rpmdev-bumpspec -n {VERSION} -c '...' {SPEC})")
    return nvr


def rpm() -> str:
    return os.path.join("build", "rpm", "RPMS", "noarch", rpm_nvr() + ".noarch.rpm")


def srpm() -> str:
    return os.path.join("build", "rpm", "SRPMS", rpm_nvr() + ".src.rpm")


class Release:
    """The steps, run (or only shown) in order."""

    def __init__(self, args):
        self.args = args
        self.planned = []           # (description, command, folder)

    # ---- running -------------------------------------------------------- #
    def read(self, *command, check=True, cwd=ROOT) -> str:
        """The output of COMMAND (which only reads, so it runs even with
        --dry-run)."""
        out = subprocess.run(command, cwd=cwd, capture_output=True, text=True)
        if check and out.returncode != 0:
            sys.exit(f"release.py: {shlex.join(command)}: "
                     f"{(out.stderr or out.stdout).strip()}")
        return out.stdout.strip() if out.returncode == 0 else ""

    def plan(self, description: str, *command, cwd=ROOT):
        self.planned.append((description, list(command), cwd))

    def run_plan(self):
        if not self.planned:
            print("Nothing to do.")
            return
        print(f"Releasing {TAG}:")
        for description, command, cwd in self.planned:
            where = "" if cwd == ROOT else f"(in {cwd}) "
            print(f"\n  # {description}\n  {where}{shlex.join(command)}")
        print()
        if self.args.dry_run:
            return
        if not self.args.yes:
            answer = input("Run these commands? [y/N] ").strip().lower()
            if answer not in ("y", "yes", "s", "sí", "si"):
                sys.exit("Nothing done.")
        for description, command, cwd in self.planned:
            print(f"\n==> {description}", flush=True)
            if subprocess.run(command, cwd=cwd).returncode != 0:
                sys.exit(f"release.py: failed: {shlex.join(command)}\n"
                         "The steps before it were done; after fixing the cause, "
                         "run the script again (with --redo if the tag was "
                         "already moved).")
        print(f"\nReleased {TAG}.")

    # ---- checks --------------------------------------------------------- #
    def check(self):
        tools = ("git",) + tuple(t for t, f in (("gh", "github"), ("tea", "codeberg"))
                                 if f in self.forges)
        tools += ("gpg",)
        if self.args.rpm:
            tools += ("rpmbuild",) + (() if self.args.no_copr else ("copr-cli",))
        for tool in tools:
            if not shutil.which(tool):
                sys.exit(f"release.py: {tool} is not installed")
        #  Todo se firma, siempre: sin la clave no hay versión
        key = signing_key()
        if not key or subprocess.run(["gpg", "--batch", "--list-secret-keys", key],
                                     capture_output=True).returncode != 0:
            sys.exit(f"release.py: the signing key {key or '(none)'} is not in this "
                     "machine's gpg keyring; import it first (see packaging/COPR.org)")
        if not os.path.isfile(os.path.join(ROOT, PUBLIC_KEY)):
            sys.exit(f"release.py: there is no {PUBLIC_KEY}, the public key published "
                     "with the release")
        self.read("git", "rev-parse", "--git-dir")      # (stops if not a repository)
        branch = self.read("git", "rev-parse", "--abbrev-ref", "HEAD")
        if branch != BRANCH:
            sys.exit(f"release.py: on branch {branch}, not {BRANCH}")
        if self.read("git", "status", "--porcelain"):
            message = "there are changes not committed (see git status)"
            if not self.args.dry_run:
                sys.exit(f"release.py: {message}")
            print(f"release.py: (dry run) {message}", file=sys.stderr)

    def push_urls(self) -> list[str]:
        return self.read("git", "remote", "get-url", "--push", "--all",
                         self.args.remote).split("\n")

    def repos(self) -> dict:
        """{forge: (owner/name, push address)}, from the remote."""
        found = {}
        for url in self.push_urls():
            m = re.search(r"(github\.com|codeberg\.org)[:/]+([^/]+/[^/]+?)(?:\.git)?/?$", url)
            if m:
                found["github" if "github" in m[1] else "codeberg"] = (m[2], url)
        for forge in self.forges:
            if forge not in found:
                sys.exit(f"release.py: the remote {self.args.remote} does not push "
                         f"to {FORGES[forge]} (git remote -v)")
        return found

    # ---- steps ---------------------------------------------------------- #
    def build(self):
        if self.args.no_build:
            for f in self.files:
                if not os.path.isfile(os.path.join(ROOT, f)):
                    sys.exit(f"release.py: there is no {f} (leave out --no-build "
                             "to make it)")
            return
        #  (the tools want the folder made, when given --output)
        os.makedirs(os.path.join(ROOT, OUT), exist_ok=True)
        self.plan("Make the zip", sys.executable, "tools/bundle-zip.py", "--output", OUT)
        if APPIMAGE in self.files:
            self.plan("Make the AppImage", sys.executable, "tools/bundle-appimage.py",
                      "--output", OUT)
        if DEB in self.files:
            #  (sin --sign: su firma la hace sign(), con las de los demás)
            self.plan("Make the .deb", sys.executable, "packaging/build-deb.py")
        if self.args.rpm:
            self.plan("Make the signed RPM", "packaging/build-rpm.sh", "--sign")

    def sign(self):
        """Every file published signed (FILE.asc), with SHA256SUMS and its
        signature, and each signature checked with only the public key
        published."""
        signed = [f for f in self.files if f != PUBLIC_KEY]
        self.plan("Sign the files, and check each signature with the published key",
                  sys.executable, "tools/sign_release.py", "--key", signing_key(),
                  "--public", PUBLIC_KEY, "--sums", SUMS, *signed)
        self.files = (signed + [f"{f}.asc" for f in signed]
                      + [SUMS, f"{SUMS}.asc", PUBLIC_KEY])

    def tag(self, repos: dict):
        head = self.read("git", "rev-parse", "HEAD")
        tagged = self.read("git", "rev-parse", "--verify", "--quiet",
                           f"refs/tags/{TAG}^{{commit}}", check=False)
        if tagged == head:
            pass
        elif tagged and not self.args.redo:
            sys.exit(f"release.py: {TAG} is already the tag of {tagged[:7]}, not of "
                     f"HEAD ({head[:7]}); --redo moves it (and replaces the files "
                     "of the releases)")
        else:
            self.plan("Move the tag to HEAD, signed" if tagged else "Tag HEAD, signed",
                      "git", "tag", "--force", "--sign", "--local-user", signing_key(),
                      TAG, "--message", TAG)
            self.plan("Check the signature of the tag", "git", "tag", "--verify", TAG)
        self.plan(f"Push {BRANCH}", "git", "push", self.args.remote, BRANCH)
        #  With --redo the tag is always pushed with --force (to all the
        #  push addresses of the remote)
        if self.args.redo:
            self.plan("Push the tag (replacing it on the forges)", "git", "push",
                      "--force", self.args.remote, f"refs/tags/{TAG}")
            return
        #  Asked of each forge (the remote may have no address to fetch from)
        on_forges = []
        for forge in self.forges:
            url = repos[forge][1]
            out = self.read("git", "ls-remote", "--tags", url, f"refs/tags/{TAG}^{{}}",
                            check=False)
            there = out.split()[0] if out else ""
            if there and there != head:
                sys.exit(f"release.py: on {FORGES[forge]}, {TAG} is the tag of "
                         f"{there[:7]}; --redo moves it")
            on_forges.append(there == head)
        if not all(on_forges):
            self.plan("Push the tag", "git", "push", self.args.remote, f"refs/tags/{TAG}")

    def notes(self, github: bool) -> list[str]:
        if self.args.notes_file:
            return ["--notes-file" if github else "--note-file", self.args.notes_file]
        if self.args.notes:
            return ["--notes" if github else "--note", self.args.notes]
        return ["--generate-notes"] if github else []

    def github(self, repo: str):
        exists = subprocess.run(["gh", "release", "view", TAG, "--repo", repo],
                                cwd=ROOT, capture_output=True).returncode == 0
        if exists:
            self.plan("GitHub: attach the files to the release (replacing those there)",
                      "gh", "release", "upload", TAG, *self.files, "--clobber",
                      "--repo", repo)
        else:
            self.plan("GitHub: make the release", "gh", "release", "create", TAG,
                      *self.files, "--title", TAG, "--verify-tag", *self.notes(True),
                      "--repo", repo)

    def codeberg(self, repo: str):
        where = ["--repo", repo, "--login", self.args.tea_login]
        files = [os.path.join(ROOT, f) for f in self.files]   # (tea runs elsewhere)
        releases = self.tea_json("releases", "ls", "--limit", "50", *where)
        exists = any(TAG in (r.get("tagname"), r.get("tag")) for r in releases)
        if exists:
            names = {a.get("name") for a in self.tea_json("releases", "assets", "ls",
                                                          TAG, *where)}
            old = [os.path.basename(f) for f in self.files if os.path.basename(f) in names]
            if old:
                self.plan("Codeberg: remove the files of the same name (tea cannot "
                          "replace them)", "tea", "releases", "assets", "delete", TAG,
                          *old, "--confirm", *where, cwd=TEA_CWD)
            self.plan("Codeberg: attach the files to the release", "tea", "releases",
                      "assets", "create", TAG, *files, *where, cwd=TEA_CWD)
        else:
            assets = [a for f in files for a in ("--asset", f)]
            self.plan("Codeberg: make the release", "tea", "releases", "create",
                      "--tag", TAG, "--title", TAG, *self.notes(False), *assets, *where,
                      cwd=TEA_CWD)

    def copr(self):
        if self.args.no_build and not os.path.isfile(os.path.join(ROOT, srpm())):
            sys.exit(f"release.py: there is no {srpm()} (leave out --no-build to make it)")
        self.plan(f"Copr: build the RPM (project {COPR_PROJECT})", "copr-cli", "build",
                  COPR_PROJECT, srpm())

    def tea_json(self, *command) -> list[dict]:
        """The rows tea gives in JSON, with its keys made plain ("tag-_name" is
        tagname)."""
        result = subprocess.run(["tea", *command, "--output", "json"], cwd=TEA_CWD,
                                capture_output=True, text=True)
        if result.returncode != 0:
            error = (result.stderr or result.stdout).strip()
            if "couldn't be found" in error or "404" in error:
                repo = command[command.index("--repo") + 1]
                sys.exit(f"release.py: Codeberg has no repository {repo}, or the tea "
                         f"login {self.args.tea_login!r} cannot see it (make it on "
                         "codeberg.org first, or use --only github)")
            sys.exit(f"release.py: tea {shlex.join(command)}: {error}")
        out = result.stdout.strip()
        try:
            rows = json.loads(out or "[]")
        except ValueError:
            sys.exit(f"release.py: tea {' '.join(command)}: not JSON: {out[:200]}")
        return [{re.sub("[^a-z]", "", k.lower()): v for k, v in r.items()} for r in rows]

    # ---- all ------------------------------------------------------------ #
    def apt(self):
        """The Debian package added to the APT repository of these programs (github.com/nivaca/apt), by its own
        tool, which keeps only the newest version, signs the index and checks it before uploading."""
        if not APT_TOOL.is_file():
            sys.exit(f"release.py: {APT_TOOL} is not there (clone github.com/nivaca/apt beside this project, "
                     "or use --no-apt)")
        self.plan("APT: add the Debian package to github.com/nivaca/apt", sys.executable, str(APT_TOOL), "add", DEB)

    def zenodo_collect(self):
        """The deposit of the release for Zenodo, in build/zenodo/ (tools/zenodo.py): the tree of the tag, signed,
        with SHA256SUMS and the public key, each signature checked with only that key."""
        self.plan("Zenodo: collect the deposit in build/zenodo/", sys.executable, "tools/zenodo.py", "collect",
                  "--tag", TAG)

    def zenodo_upload(self):
        """Unless --no-zenodo, build/zenodo/ uploaded to Zenodo and published (with
        --zenodo-draft, only as a draft, published there by hand)."""
        if self.args.no_zenodo:
            return
        # (sin token se para aquí, antes de hacer nada, y no al final de la versión)
        if not zenodo_token() and not self.args.dry_run:
            sys.exit("release.py: the upload to Zenodo needs a token (see tools/zenodo.py check-token); "
                     "--no-zenodo leaves it out")
        publish = [] if self.args.zenodo_draft else ["--publish"]
        what = " as a draft (not published)" if self.args.zenodo_draft else " and publish it"
        self.plan("Zenodo: upload the deposit" + what, sys.executable, "tools/zenodo.py", "upload", *publish)

    def __call__(self):
        args = self.args
        self.forges = [args.only] if args.only else ["github", "codeberg"]
        self.files = [ZIP] + ([] if args.no_appimage else [APPIMAGE])
        if not args.no_deb:
            self.files += [DEB]
        args.rpm = not args.no_rpm      # (the signed RPM, always, unless --no-rpm)
        if args.rpm:
            self.files += [rpm()]
        self.files += [PUBLIC_KEY]
        self.check()
        repos = self.repos()
        self.build()
        self.sign()
        self.tag(repos)
        self.zenodo_collect()
        for forge in self.forges:
            getattr(self, forge)(repos[forge][0])
        if args.rpm and not args.no_copr:
            self.copr()
        if not args.no_deb and not args.no_apt:
            self.apt()
        self.zenodo_upload()
        self.clean_up()
        self.run_plan()

    def clean_up(self):
        """Once all is published: dist/ keeps the RPM (copied by build-rpm.sh),
        the zip and the source tarball, the newest of each; the rest of build/
        is deleted, as it is on the forges and on Zenodo."""
        self.plan("Keep the zip and the source tarball in dist/, in place of older ones",
                  sys.executable, "tools/release.py", "--keep-in-dist")
        self.plan("Delete what was published from build/ (only the RPM stays there)",
                  "rm", "-rf", OUT, os.path.join("build", "zenodo"))


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="tools/release.py",
        description=f"Publish {TAG} on GitHub and Codeberg, with the zip, the AppImage, "
                    "the .deb and the RPM (which goes to Copr too), all signed.")
    parser.add_argument("--redo", action="store_true",
                        help=f"move {TAG} to HEAD if it is on another commit (here and "
                             "on the forges), and replace the files of the releases")
    notes = parser.add_mutually_exclusive_group()
    notes.add_argument("--notes", metavar="TEXT", help="the notes of a new release")
    notes.add_argument("--notes-file", metavar="FILE",
                       help="the notes of a new release, from FILE")
    parser.add_argument("--no-build", action="store_true",
                        help="use the files in build/release/ (and build/rpm/), without making "
                             "them again")
    parser.add_argument("--no-appimage", action="store_true", help="without the AppImage")
    parser.add_argument("--no-deb", action="store_true",
                        help="without the .deb (packaging/build-deb.py)")
    parser.add_argument("--rpm", action="store_true",
                        help="(the signed RPM, and a Copr build of it, are made always "
                             "now: kept for older scripts)")
    parser.add_argument("--no-rpm", action="store_true",
                        help="without the RPM (nor its Copr build)")
    parser.add_argument("--no-copr", action="store_true",
                        help="do not send the RPM to Copr")
    parser.add_argument("--no-apt", action="store_true",
                        help="don't add the Debian package to the APT repository (github.com/nivaca/apt)")
    parser.add_argument("--only", choices=("github", "codeberg"),
                        help="publish on one forge only")
    parser.add_argument("--remote", default="origin",
                        help="the remote to push to (default: origin)")
    parser.add_argument("--tea-login", default="codeberg",
                        help="the login of tea for Codeberg (default: codeberg)")
    parser.add_argument("--no-zenodo", action="store_true",
                        help="don't upload build/zenodo/ to Zenodo (by default it is uploaded and "
                             "published, with the token in $ZENODO_TOKEN or the keyring)")
    parser.add_argument("--zenodo-draft", action="store_true",
                        help="upload it to Zenodo as a draft, not published")
    parser.add_argument("--zenodo", action="store_true",
                        help="(the upload to Zenodo is made always now, unless --no-zenodo: kept "
                             "for older scripts)")
    parser.add_argument("--keep-in-dist", action="store_true",
                        help="only copy the zip and the source tarball to dist/, in place of "
                             "older ones (the release does it at the end)")
    parser.add_argument("-n", "--dry-run", action="store_true", help="only show the commands")
    parser.add_argument("-y", "--yes", action="store_true",
                        help="do not ask before running them")
    args = parser.parse_args(argv)
    if args.notes_file:
        args.notes_file = os.path.abspath(args.notes_file)
    if args.keep_in_dist:
        sys.exit(keep_in_dist())
    Release(args)()


def keep_in_dist(root: str = ROOT) -> int:
    """Copies the zip and the source tarball to dist/, deleting their older
    versions there."""
    # Copias, no movimientos: la publicación borra build/release/ y
    # build/zenodo/ después, con todo lo demás.
    dist = Path(root) / "dist"
    dist.mkdir(exist_ok=True)
    for made, pattern in KEPT:
        source = Path(root) / made
        if not source.is_file():
            print(f"release.py: there is no {made}", file=sys.stderr)
            return 1
        for old in dist.glob(pattern):
            if old.name != source.name:
                old.unlink()
        shutil.copy2(source, dist / source.name)
        print(f"Kept {source.name} in dist/")
    return 0


if __name__ == "__main__":
    main()
