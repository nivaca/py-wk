#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Nicolas Vaughan <nicolasvaughan@proton.me>
# This file is part of py-wk. See the LICENSE file for details.
"""Hace una AppImage del programa, para Linux: python3 tools/bundle-appimage.py

La AppImage es build/release/py-wk-v.VERSION-x86_64.AppImage (la versión
de pywk/__init__.py; build/release se crea en la carpeta del programa si hace
falta, y --output da otra carpeta). Lleva un Python propio, con Tk y curses
(un Python reubicable del proyecto python-appimage,
https://github.com/niess/python-appimage), y el programa tal como bundle-zip.py
lo pone en el zip, de modo que corre en cualquier Linux de los últimos diez
años, más o menos, sin instalar nada.

Abre la ventana (py-wk-gui); un primer argumento elige otro de los
programas:

    py-wk.AppImage [gui|cli|tui] ...

y lo mismo hace el nombre con que se la llama, si es un enlace llamado py-wk,
py-wk-tui o py-wk-gui. "help" los enumera. La configuración y la caché son
las de siempre del usuario (~/.config/py-wk, ~/.cache/py-wk), como con el
zip.

Lo que necesita se descarga la primera vez y se guarda en la carpeta de caché
del usuario (~/.cache/py-wk-build): el Python, appimagetool
(https://github.com/AppImage/appimagetool) y el runtime que este pone al
principio de la AppImage (https://github.com/AppImage/type2-runtime). Son
tres archivos fijos, cada uno con su SHA-256, que se comprueba siempre,
también en la caché: si upstream los cambia, la AppImage no se hace.
--python y --appimagetool dan otros en su lugar.
"""

import os
import sys

#  (the program's folder, above tools/)
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from pywk.version import check_python  # noqa: E402

check_python()          # (before the modules that need it)

import argparse  # noqa: E402
import glob  # noqa: E402
import hashlib  # noqa: E402
import importlib.util  # noqa: E402
import re  # noqa: E402
import shutil  # noqa: E402
import stat  # noqa: E402
import subprocess  # noqa: E402
import tempfile  # noqa: E402
import urllib.request  # noqa: E402

from pywk.version import COMMIT_FILE, NAME, VERSION  # noqa: E402

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # (above tools/)
#  Where the AppImage goes, unless --output says otherwise (not dist/, which
#  keeps only the RPM)
DIST = os.path.join(HERE, "build", "release")
APP_ID = NAME                   # (also the window's class, gui.WM_CLASS)
ARCH = "x86_64"

#  The Python put in the AppImage: one file of python-appimage, for
#  manylinux2014 (the older the manylinux, the older the systems it runs
#  on), with its SHA-256.  Its release, python3.15, is made again with each
#  new Python, and the file may change or go: the sum stops the build then.
#  To move to another, change the name and the sum together.
PYTHON_APPIMAGE = f"python3.15.1-cp315-cp315-manylinux2014_{ARCH}.AppImage"
PYTHON_SHA256 = "b994dc553831118c42f6c9d5a95ed7894259520c710fbac951c8f2065dde0e96"
PYTHON_URL = "https://github.com/niess/python-appimage/releases/download/" \
    f"python3.15/{PYTHON_APPIMAGE}"
#  appimagetool: una versión numerada (no "continuous", que cambia), con su
#  SHA-256
APPIMAGETOOL_VERSION = "1.9.1"
APPIMAGETOOL_SHA256 = "ed4ce84f0d9caff66f50bcca6ff6f35aae54ce8135408b3fa33abfc3cb384eb0"
APPIMAGETOOL = "https://github.com/AppImage/appimagetool/releases/download/" \
    f"{APPIMAGETOOL_VERSION}/appimagetool-{ARCH}.AppImage"
#  El runtime de la AppImage: appimagetool bajaría el de "continuous" sin
#  comprobarlo; este va fechado y con su suma
RUNTIME_VERSION = "20251108"
RUNTIME_SHA256 = "2fca8b443c92510f1483a883f60061ad09b46b978b2631c807cd873a47ec260d"
RUNTIME = "https://github.com/AppImage/type2-runtime/releases/download/" \
    f"{RUNTIME_VERSION}/runtime-{ARCH}"

#  The icons, as the user made them: the hicolor theme, and the one for the
#  AppImage itself (appimagetool wants a PNG for .DirIcon, as file managers do)
HICOLOR = os.path.join(HERE, "icons", "linux", "hicolor")
ICON = os.path.join(HICOLOR, "256x256", "apps", APP_ID + ".png")

#  The terminals whose descriptions go in the AppImage.  Its Python has the
#  ncurses 5 of manylinux, which cannot read the descriptions that newer
#  systems (Fedora, Debian 12...) compile in the format of ncurses 6.1 for
#  every terminal with 256 colours, and then curses does not start.  So the
#  AppImage carries them in the old format, made from those of the system
#  that builds it (those it does not know are left out).
TERMINALS = (
    "xterm", "xterm-color", "xterm-256color", "xterm-direct", "xterm-kitty",
    "screen", "screen-256color", "tmux", "tmux-256color", "linux", "vt100", "vt220",
    "rxvt", "rxvt-unicode", "rxvt-unicode-256color", "konsole", "konsole-256color",
    "gnome", "gnome-256color", "vte", "vte-256color", "putty", "putty-256color",
    "alacritty", "foot", "foot-direct", "wezterm", "st", "st-256color", "dumb",
    "ansi", "cygwin", "ms-terminal", "contour", "ghostty",
)
#  (the biggest number the old format holds)
SHORT_MAX = 32767

#  The programs: (command, launcher)
COMMANDS = (("gui", "py-wk-gui"),
            ("cli", "py-wk"),
            ("tui", "py-wk-tui"))

DESKTOP = f"""[Desktop Entry]
Type=Application
Name={NAME}
GenericName=Dictionary
Comment=The English Wiktionary on your desktop
Comment[es]=El Wiktionary en inglés en tu escritorio
Keywords=dictionary;Wiktionary;etymology;translation;
Categories=Office;Dictionary;Education;
Icon={APP_ID}
Exec={APP_ID} %U
Terminal=false
StartupNotify=true
StartupWMClass={APP_ID}
"""

#  %(python)s: the interpreter, relative to the AppDir
APPRUN = r"""#!/bin/bash
#  Starts py-wk in the AppImage (made by bundle-appimage.py).
HERE="$(dirname "$(readlink -f -- "$0")")"
export APPDIR="${APPDIR:-$HERE}"
PROGRAM="$APPDIR/opt/py-wk"
SELF="${ARGV0:-$0}"

#  The Tcl/Tk, terminal descriptions and certificates of the Python of the
#  AppImage
for d in "$APPDIR"/usr/share/tcltk/tcl8* "$APPDIR"/usr/share/tcltk/tcl9*; do
    [ -d "$d" ] && export TCL_LIBRARY="$d"
done
for d in "$APPDIR"/usr/share/tcltk/tk8* "$APPDIR"/usr/share/tcltk/tk9*; do
    [ -d "$d" ] && export TK_LIBRARY="$d" TKPATH="$d"
done
[ -d "$APPDIR/usr/share/terminfo" ] && \
    export TERMINFO_DIRS="${TERMINFO_DIRS:+$TERMINFO_DIRS:}$APPDIR/usr/share/terminfo:/usr/share/terminfo:/lib/terminfo:/etc/terminfo"
for f in "$APPDIR"/opt/python*/lib/python*/site-packages/certifi/cacert.pem; do
    [ -f "$f" ] && export SSL_CERT_FILE="${SSL_CERT_FILE:-$f}"
done
#  (the AppImage cannot be written to)
export PYTHONDONTWRITEBYTECODE=1

usage() {
    echo "Usage: ${SELF##*/} [COMMAND] [ARGUMENTS ...]"
    echo
    echo "Commands (gui if none is given):"
%(usage)s
    echo
    echo "\"${SELF##*/} COMMAND --help\" tells what each one takes."
}

program() {
    case "$1" in
%(cases)s
        *) return 1 ;;
    esac
}

#  A link named after a program runs it; otherwise the first argument says
#  which, or the window
name="$(basename -- "$SELF")"
if script="$(program "$name")"; then
    :
elif [ "$1" = help ] || [ "$1" = --help ] || [ "$1" = -h ]; then
    usage
    exit 0
elif script="$(program "$1")"; then
    shift
else
    script=py-wk-gui
fi
exec "$APPDIR/%(python)s" "$PROGRAM/$script" "$@"
"""


def name() -> str:
    """The name of the AppImage: py-wk-v.1.0-x86_64.AppImage."""
    return f"{NAME}-v.{VERSION}-{ARCH}.AppImage"


def bundle_zip():
    """The module bundle-zip.py, whose list of files is used."""
    spec = importlib.util.spec_from_file_location(
        "bundle_zip", os.path.join(os.path.dirname(os.path.abspath(__file__)), "bundle-zip.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def files() -> list[str]:
    """The files of the program in the AppImage, relative to its folder:
    those of the zip, without the icons of other systems."""
    return [f for f in bundle_zip().files()
            if not f.startswith(os.path.join("icons", "")) or
            f.startswith(os.path.join("icons", "linux", ""))]


def cache_dir() -> str:
    """Where the downloads are kept."""
    base = os.environ.get("XDG_CACHE_HOME") or \
        os.path.join(os.path.expanduser("~"), ".cache")
    path = os.path.join(base, f"{NAME}-build")
    os.makedirs(path, exist_ok=True)
    return path


def sha256(path: str) -> str:
    """The SHA-256 of the file PATH, in hex."""
    digest = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def download(url: str, path: str, expected: str, update: str) -> str:
    """URL in PATH, checked by its SHA-256 (EXPECTED) each time, also when it
    is in the cache already; UPDATE says how to change the pin.  Returns
    PATH."""
    # Lo guardado en la caché se comprueba también: si no es lo esperado,
    # se borra y se baja de nuevo
    if os.path.isfile(path) and sha256(path) != expected:
        print(f"{os.path.basename(path)} in the cache is not the file expected: "
              "downloading it again.", file=sys.stderr)
        os.remove(path)
    if not os.path.isfile(path):
        print(f"Downloading {url} ...", file=sys.stderr)
        tmp = path + ".tmp"
        try:
            with urllib.request.urlopen(url, timeout=120) as r, open(tmp, "wb") as f:
                shutil.copyfileobj(r, f)
        except OSError as e:
            if os.path.exists(tmp):
                os.remove(tmp)
            raise OSError(f"{url}: {getattr(e, 'reason', e)}; if the file is no longer "
                          f"there, {update}") from None
        found = sha256(tmp)
        if found != expected:
            os.remove(tmp)
            raise OSError(f"{os.path.basename(path)}: its SHA-256 is {found}, not "
                          f"{expected}: it was deleted. If it was made again upstream, "
                          f"{update}")
        os.replace(tmp, path)
    os.chmod(path, os.stat(path).st_mode | stat.S_IXUSR)
    return path


def python_appimage() -> str:
    """The Python AppImage pinned in PYTHON_APPIMAGE (downloaded once, checked
    every time)."""
    return download(PYTHON_URL, os.path.join(cache_dir(), PYTHON_APPIMAGE), PYTHON_SHA256,
                    "choose a file of https://github.com/niess/python-appimage/releases, "
                    "check it, and put its name and SHA-256 in PYTHON_APPIMAGE and "
                    "PYTHON_SHA256 (tools/bundle-appimage.py)")


def appimagetool_appimage() -> str:
    """appimagetool, the version pinned in APPIMAGETOOL_VERSION."""
    return download(APPIMAGETOOL, os.path.join(
        cache_dir(), f"appimagetool-{APPIMAGETOOL_VERSION}-{ARCH}.AppImage"),
        APPIMAGETOOL_SHA256,
        "choose a release of https://github.com/AppImage/appimagetool/releases, check "
        "it, and put its number and SHA-256 in APPIMAGETOOL_VERSION and "
        "APPIMAGETOOL_SHA256 (tools/bundle-appimage.py)")


def runtime() -> str:
    """The AppImage runtime, the release pinned in RUNTIME_VERSION."""
    return download(RUNTIME, os.path.join(cache_dir(), f"runtime-{RUNTIME_VERSION}-{ARCH}"),
                    RUNTIME_SHA256,
                    "choose a release of https://github.com/AppImage/type2-runtime/releases, "
                    "check it, and put its tag and SHA-256 in RUNTIME_VERSION and "
                    "RUNTIME_SHA256 (tools/bundle-appimage.py)")


def extract(appimage: str, folder: str) -> str:
    """Extracts APPIMAGE into FOLDER; returns its AppDir."""
    subprocess.run([os.path.abspath(appimage), "--appimage-extract"],
                   cwd=folder, check=True, stdout=subprocess.DEVNULL)
    return os.path.join(folder, "squashfs-root")


def make_appdir(appdir: str, commit: str | None):
    """Turns the AppDir of the Python into that of py-wk."""
    pythons = sorted(glob.glob(os.path.join(appdir, "opt", "python3*", "bin", "python3.*")))
    pythons = [p for p in pythons if not p.endswith("-config")]
    if not pythons:
        raise OSError(f"there is no Python in {appdir}")
    python = os.path.relpath(pythons[0], appdir)
    #  Out with what makes it the Python's AppImage
    for pattern in ("AppRun", "*.desktop", "*.png", "*.svg", ".DirIcon",
                    "usr/share/applications", "usr/share/metainfo"):
        for path in glob.glob(os.path.join(appdir, pattern)):
            if os.path.isdir(path) and not os.path.islink(path):
                shutil.rmtree(path)
            else:
                os.remove(path)
    #  The program
    program = os.path.join(appdir, "opt", APP_ID)
    for f in files():
        target = os.path.join(program, f)
        os.makedirs(os.path.dirname(target), exist_ok=True)
        shutil.copy2(os.path.join(HERE, f), target)
    if commit:
        with open(os.path.join(program, COMMIT_FILE), "w", encoding="ascii") as f:
            f.write(commit + "\n")
    #  How to start it, its menu entry and its icons
    width = max(len(c) for c, _ in COMMANDS)
    usage = "\n".join(f'    echo "  {c.ljust(width)}  {p}"' for c, p in COMMANDS)
    cases = "\n".join(f"        {c}|{p}) echo {p} ;;" for c, p in COMMANDS)
    apprun = os.path.join(appdir, "AppRun")
    with open(apprun, "w", encoding="utf-8", newline="\n") as f:
        f.write(APPRUN % {"usage": usage, "cases": cases, "python": python})
    os.chmod(apprun, 0o755)
    with open(os.path.join(appdir, APP_ID + ".desktop"), "w",
              encoding="utf-8", newline="\n") as f:
        f.write(DESKTOP)
    shutil.copy2(ICON, os.path.join(appdir, APP_ID + ".png"))
    os.symlink(APP_ID + ".png", os.path.join(appdir, ".DirIcon"))
    shutil.copytree(HICOLOR, os.path.join(appdir, "usr", "share", "icons", "hicolor"),
                    dirs_exist_ok=True)
    terminfo(os.path.join(appdir, "usr", "share", "terminfo"))


def short_numbers(source: str) -> str:
    """SOURCE (a description, as infocmp gives it) with its numbers above
    SHORT_MAX made SHORT_MAX (pairs#0x10000 of 256 colours, say), so that tic
    writes it in the old format."""
    def cap(m):
        number = m.group(2)
        value = int(number, 16) if number[:2].lower() == "0x" else int(number)
        return m.group(1) + (str(SHORT_MAX) if value > SHORT_MAX else number)
    return re.sub(r"(\b[\w.]+#)(0x[0-9a-fA-F]+|\d+)\b", cap, source)


def terminfo(folder: str):
    """Writes into FOLDER the descriptions of TERMINALS, in the format of
    ncurses 5, as the AppRun looks for them there first."""
    if not (shutil.which("infocmp") and shutil.which("tic")):
        print("Warning: without infocmp and tic (ncurses), the AppImage has no "
              "terminal descriptions, and py-wk-tui may not start in it",
              file=sys.stderr)
        return
    os.makedirs(folder, exist_ok=True)
    done = []
    for term in TERMINALS:
        source = subprocess.run(["infocmp", "-x", "-1", term], capture_output=True,
                                text=True)
        if source.returncode != 0:
            continue
        made = subprocess.run(["tic", "-x", "-o", folder, "-"],
                              input=short_numbers(source.stdout),
                              capture_output=True, text=True)
        if made.returncode == 0:
            done.append(term)
        else:
            print(f"Warning: tic {term}: {made.stderr.strip()}", file=sys.stderr)
    print(f"Terminal descriptions: {len(done)} of {len(TERMINALS)}", file=sys.stderr)


def open_to_all(appdir: str):
    """Lets everyone read the AppDir: folders 0755, files 0644, or 0755 if
    they can be run.  (Folders of the Python come out 0700, and whoever runs
    the AppImage could not read them.)"""
    def fix(path, mode):
        if not os.path.islink(path):
            os.chmod(path, mode)
    fix(appdir, 0o755)
    for folder, dirs, names in os.walk(appdir):
        for d in dirs:
            fix(os.path.join(folder, d), 0o755)
        for n in names:
            path = os.path.join(folder, n)
            if not os.path.islink(path):
                runs = os.stat(path).st_mode & stat.S_IXUSR
                fix(path, 0o755 if runs else 0o644)


def bundle(output: str, python: str | None = None, appimagetool: str | None = None) -> str:
    """Writes the AppImage into OUTPUT; returns its path."""
    if not os.path.isfile(ICON):
        raise OSError(f"there is no icon {ICON}")
    python = python or python_appimage()
    appimagetool = appimagetool or appimagetool_appimage()
    start = runtime()
    path = os.path.join(output, name())
    with tempfile.TemporaryDirectory() as tmp:
        appdir = extract(python, tmp)
        make_appdir(appdir, bundle_zip().built_from())
        open_to_all(appdir)
        #  (without FUSE, as in a container, the tool runs extracted)
        env = dict(os.environ, ARCH=ARCH, APPIMAGE_EXTRACT_AND_RUN="1")
        # (el runtime fijado: sin él, appimagetool lo baja de la red sin
        # comprobar nada)
        subprocess.run([os.path.abspath(appimagetool), "--no-appstream",
                        "--runtime-file", start, appdir, path + ".tmp"],
                       check=True, env=env)
    os.replace(path + ".tmp", path)
    return path


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="tools/bundle-appimage.py",
        description=f"Make an AppImage of the program, for Linux: {name()}, "
                    "with a Python of its own.")
    parser.add_argument("-o", "--output", metavar="FOLDER", default=None,
                        help="the folder to write it in (default: build/release, in the "
                             "program's folder)")
    parser.add_argument("--python", metavar="APPIMAGE",
                        help=f"the Python AppImage to use (default: {PYTHON_APPIMAGE}, "
                             "downloaded and checked by its SHA-256)")
    parser.add_argument("--appimagetool", metavar="APPIMAGE",
                        help=f"the appimagetool to use (default: version "
                             f"{APPIMAGETOOL_VERSION}, downloaded and checked)")
    args = parser.parse_args(argv)
    if not sys.platform.startswith("linux"):
        sys.exit("bundle-appimage.py: AppImages are made on Linux")
    if args.output is None:
        args.output = DIST
        os.makedirs(DIST, exist_ok=True)
    elif not os.path.isdir(args.output):
        sys.exit(f"bundle-appimage.py: there is no folder {args.output}")
    try:
        path = bundle(args.output, args.python, args.appimagetool)
    except (OSError, subprocess.CalledProcessError, ValueError, KeyError) as e:
        sys.exit(f"bundle-appimage.py: {e}")
    print(f"Wrote {path} ({os.path.getsize(path) / 1e6:.1f} MB).")


if __name__ == "__main__":
    main()
