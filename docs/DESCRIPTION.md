How py-wk was made
==================

*[Leer en español](DESCRIPCIÓN_es.md)*

py-wk is a small program for reading the English Wiktionary
(<https://en.wiktionary.org>) without a web browser.  You give it a word or
an expression in any language, and it shows the whole Wiktionary entry,
cleanly formatted, in the terminal or in a desktop window.  Nicolas Vaughan
made it in 2026.  It was called *py-wkt* at first and *py-wtk* up to 1.15;
the current version is 1.22.  Here I explain how it was made, in twelve
stages.

It is meant for people who look up words often: students and teachers
of languages (Latin, Greek, Spanish, English ...), translators,
philologists, and anyone who wants the information in Wiktionary without
the clutter and the slowness of the web page.  py-wk is free software,
under the GNU General Public License, version 3 or later.  The content
of the entries comes from Wiktionary and its contributors, under the
CC BY-SA 4.0 licence; py-wk only displays it, and it is not an official
project of Wiktionary or of the Wikimedia Foundation.  The program uses
Python and its standard library (under the Python Software Foundation
License), with Tcl/Tk and ncurses (under permissive licences); the
AppImage also carries the libraries of its own Python.  `docs/LICENSES.md`
lists all of them, and the tools that make py-wk, with their licences.

Nicolas Vaughan is Associate Professor of Literature at the School of Arts
and Humanities of the Universidad de los Andes, Bogotá, Colombia.

1. From HTML to text
--------------------

Wiktionary gives each page in HTML through its REST API
(`/api/rest_v1/page/html/...`).  py-wk downloads that HTML and converts
it to text by itself, with the standard library only: `urllib` for the
download, `html.parser` for reading the page into a small tree
(`dom.py`), and `textwrap` for the lines.  The page is then cut into its
languages and their sections (`entry.py`): etymology, pronunciation,
definitions with examples and dated quotations, usage notes, inflection
tables, synonyms, derived and related terms, descendants, translations,
references and further reading.

The inflection tables (declensions and conjugations) are kept aligned,
with the width that each character actually takes in the terminal
(`text.py`).  The big entries, like *house*, keep their translations in a
separate page (`house/translations`); py-wk downloads that page too and
puts the translations back in their place.

A Wiktionary page usually has many languages.  py-wk shows all of
them by default, but the user can choose only some (`-l la`, or
`-l la,es,it`), put some first, show only some sections
(`-o etymology`), hide others, or ask for a brief view with only the
definitions.

2. Three programs, one renderer
-------------------------------

py-wk comes in three forms: a command line (`py-wk`), a full-screen
terminal interface (`py-wk-tui`, with `curses`), and a desktop window
(`py-wk-gui`, with Tk, from the standard library).  All three turn an
entry into text with the same code (`render.py`), so an entry looks the
same, and contains the same things, in all of them.  The command line
can also give the entry as structured JSON (`--json`), for other
programs, and it has an interactive mode (`-i`) that asks for one word
after another.

The two full-screen programs add what is needed for reading long
entries: a table of contents by language and section, find in the page,
a history with Back and Forward, and reload.  The window has a light and
a dark look (`gui_theme.py`), adjustable fonts (`gui_fonts.py`), and
suggestions while you type; a double click on any word looks it up.  If
a word does not exist, similar words are proposed, and the titles of the
pages can be searched.

3. Settings and cache
---------------------

The three programs share one settings file, `config.toml`, in the usual
settings folder of each system (`~/.config/py-wk/` in Linux).  It can
be edited from the command line (`--set`, `--unset`), from a settings
screen in the terminal interface, from a settings window in the GUI, or
by hand.  `settings.py` says, in one place, what each setting is, its
type and its default value.  The programs write to the file only the
settings that you change, over the file as it is at that moment, so if
the window and the terminal interface are open at the same time, one
does not undo the changes of the other.

The versions called *py-wkt*, and later *py-wtk*, kept their settings
in other folders, first in a `settings.ini` and then in a `config.toml`.
py-wk reads them once, moves them to the new folder and renames the old
file `*.old` (see stage 7).

The downloaded pages are kept compressed in the cache folder of the
system for one day (`general.cache_days`), so looking up the same word
again is instant and puts no load on Wiktionary's servers.  When
Wiktionary answers "Too Many Requests" (or is busy for a moment), the
program waits (as long as the answer asks, if it says) and tries again
by itself.

4. Links
--------

In 1.2 the links of an entry started to work in all three programs.  A
link to another entry opens it in the program; the other links
(Wikipedia, the appendices of Wiktionary, other dictionaries) open in
the web browser.  Links to pages that do not exist yet, footnotes and
edit links are not clickable.

In the window the links have the link colour and get underlined
under the mouse, and dragging over one selects the text without opening
it.  In the terminal interface they are blue, a click opens them, and
the key `L` lists the links on the screen, to open one with the
keyboard.  In the command line they are terminal hyperlinks (OSC 8),
which most modern terminals and `less` make clickable; they are written
only along with colours, so `--json`, `--no-color` and the output to other
programs do not change.

Two corrections came later.  In 1.5, a link to another entry opens it
at the top, with all the languages of the filter: before, it jumped to
the language of the link, and the filter seemed to have changed.
In 1.6, a long entry opened in a pager other than `less` (for example
`PAGER=most`) showed its links as stray characters such as `^[]8;;`.
Only `less` can show these links, so with any other pager the entry is
now shown without them, keeping its colours.

5. Distribution
---------------

py-wk needs Python 3.15 or later and nothing else, so it can be used from a
zip or a clone of the repository, with three small launchers to link into
the `PATH`.  For Linux there is also an AppImage, which carries its own
Python: download, make it executable, run.  Since 1.7 there is an RPM for
Fedora as well, on Copr and, signed, with the releases: it uses the Python
and Tk of the system, and puts the three programs in the `PATH` and the
applications menu.  The AppImage's Tk is older (8.6) and ignores the scaling
that the desktop gives to X11 programs (`Xft.dpi`), so on a scaled
high-resolution display its window came out very small; since 1.7 the window
reads that scaling itself.  The RPM's Tk (9) reads it, but it leaves the
sizes of the fonts to fontconfig, and on one of my laptops, at 200%, a rule
in my own fontconfig settings fixed its DPI at 96: the window and its
controls were scaled, and the text in them was not.  Since 1.14 the window
starts fontconfig with the usual configuration plus one rule that sets the
DPI of the desktop, and keeps its size in pixels at 96 DPI, like the
contents pane.  1.10 also came as a Flatpak, for any Linux (its runtime's
Python has no Tk, so Tcl/Tk and Python's `_tkinter` were built into it),
which was dropped afterwards.  A small module, `version.py`, is read before
the rest of the program, and it stays readable by old versions of Python, so
a Python that is too old gets a clear message instead of an error.

`py-wk-install.py` adds the programs, with their icon, to the
applications menu in Linux, the Start menu in Windows or
`~/Applications` in macOS, writing only to the user's folders, so
no administrator rights are needed.  `--only-gui` adds only the window,
and `--uninstall` removes the entries and the icons that the installer
made, and nothing else.

The scripts in `tools/` make the zip and the AppImage, publish the
releases on GitHub and Codeberg (with the RPM, which `packaging/`
builds, and which goes to Copr too), take the screenshots of the
README, and make all the icons again from one SVG (since 1.8 the
bracketed `pW`, drawn with shapes rather than a font, on a teal tile).
The zip and the AppImage carry the commit they were made from, which
`--version` and *About* show.

6. One place for what is shared
-------------------------------

At first each program had its own copy of several things: the history
of Back and Forward, the handling of the links, the messages, the disk
cache, the common options.  In 1.4 they moved into one module,
`common.py`, so the three programs say the same thing in the same way
("2 pages, 192.7 KB" everywhere, the same message for a language that
the page does not have, the same message for a network error).  The
entries are shown exactly as before.

The package `pywk/` now has 16 modules, organised in layers:
downloading and cache (`api.py`), HTML parsing (`dom.py`), text and
colours (`text.py`), languages and sections (`entry.py`), rendering to
text or JSON (`render.py`), settings (`config.py`, `settings.py`), what
the three programs share (`common.py`), and one module for each
interface (`cli.py`, `tui.py`, `gui.py`, with `gui_theme.py` and
`gui_fonts.py`).  In total, around 5,200 lines of Python.

7. A new name
-------------

The program was first called *py-wkt*, and in 1.4 *py-wtk*, for
"Wiktionary toolkit".  The two names differed only in the order of two
letters, and the folder of my own clone kept the first one, so I mixed
them up myself: in the end there were a `~/.config/py-wkt` and a
`~/.config/py-wtk`, and it was not obvious which one the program used.
In 1.16 it became *py-wk*, which cannot be confused with either.

The new name reaches everything: the commands, the package `pywk/`, the
installer, the RPM, the settings and cache folders, the variable
`PY_WK_CONFIG`, the repositories on Codeberg and GitHub (renamed, so the
old addresses lead to the new ones) and the KRunner runner, now
*krunner-py-wk*.  Nobody should have to do anything by hand.  The
settings move by themselves, those of py-wtk before those of py-wkt; the
old variables are still read; the installer removes the menu entries and
icons it had added under the old names; and the RPM package declares
that it replaces py-wtk, so `dnf` changes one for the other.  Copr cannot
rename a project, so the RPM goes to a new one, `nivaca/py-wk`.  The
release notes and the changelog keep, for each version, the name it had.

8. A package for Debian and Ubuntu
----------------------------------

The RPM served Fedora, and the AppImage everyone else, but on Debian and
Ubuntu the natural thing is a `.deb`, so since 1.17 the releases have one
as well.  I build everything on Fedora, where there is no `dpkg-deb`, and
I did not want a tool more for one file.  A `.deb` is a simple thing: an
`ar` archive with a version line and two compressed tar files, one with
the control data and one with the files to install.  So
`packaging/build-deb.py` writes it with the standard library only
(`tarfile`, and a few lines for `ar`), from the same files that git knows
and that the RPM takes.  It installs the same as the RPM: the launchers
and `pywk/` in `/usr/share/py-wk`, links to them in `/usr/bin`, the menu
entries, the icons and the documents, plus the `copyright` file and the
compressed changelog that Debian expects.  The modules are compiled when
the package is installed, and the compiled files are removed with it.
All the files take the time of the commit, so one commit always gives
the same package.

Debian has no signature inside the package, as the RPM has, so the
`.deb` goes with a detached one (`.deb.asc`), made by the same key.
`tools/release.py` builds and attaches both to every release, unless it
is given `--no-deb`.

The one real problem is Python.  The package depends on `python3 (>=
3.15)`, the version py-wk needs, and today neither Debian (not even its
unstable branch, which has 3.14) nor Ubuntu has it, so `apt` refuses to
install it there.  I preferred an honest dependency to a package that
installs and then stops with a message; until those systems have Python
3.15, the AppImage is the way to use py-wk on them.

9. Every release signed
-----------------------

The RPM and the `.deb` were signed, but the RPM only when the release was
asked for it, and the zip, the AppImage and the tag went out with nothing
to show where they came from.  Now the RPM is always made, and a release
signs everything with the same key: a detached signature for each file
(the `.deb` too, so its signature is made in the same place as the
others), a list of their SHA-256 sums with its own signature, and the
tag, signed by git.  The public key goes with every release, not only
with the RPM.  A signature nobody checks proves little, so
`tools/sign_release.py` checks each one before publishing, the way a user
would, in a keyring of its own that holds only the public key published
with the files; the build of the RPM already did the same for the RPM.
A file changed after signing, or a published key that is not the one
that signed, stops the release.  These were the first automated tests of
py-wk, and they sign with a key made for them, in a folder of their own,
never with mine.

10. Copr first, and GitHub only
-------------------------------

A release used to go out in two places, GitHub and Codeberg, and the Copr
build came almost at the end, so that a build which failed there left a tag
and a release already published.  Now the source RPM goes to Copr first, and
the script waits for it: only if Fedora builds it, and its tests pass there,
does the tag go on and the rest follow.  The releases are now on GitHub
only: the repository on Codeberg is no longer kept up to date, and the
release script lost its Codeberg steps.  Two more places get each release
now.  The `.deb` goes to the APT repository of my programs, with an index
signed by the same key, so that Debian and Ubuntu can update py-wk with the
rest of the system.  And `tools/zenodo.py` deposits the tree of the tag on
Zenodo, signed, with its own DOI for each version.  The files of a release
are made in `build/release/`, and `dist/` keeps only the newest RPM, zip and
source tarball.

11. Words without their accents
-------------------------------

I often type a Spanish word without its accents, out of haste or
because the keyboard is an English one, and Wiktionary keeps each
spelling on a page of its own: *apostrofo* is the Italian word, and the
Spanish one is on *apóstrofo*.  The program showed only the first.  Since
1.20 it also brings the pages of the same word with other accents or
diacritics, in both directions.  I did not want an extra request for
every word, so the list comes from the page itself: Wiktionary puts a
"See also" line at the top of most entries (the `{{also}}` template),
and the words in it that differ only in their accents are the ones
fetched; whether they do is decided by taking the accents away
(Unicode NFD without the combining marks), keeping capitals as they
are, so *Corazon* is not a variant of *corazon*.  A word with no page
at all, like *murcielago*, has no such line; for it the program asks the
full-text search of Wiktionary, which ignores accents (the prefix search
of the suggestions does not).  The languages of the other pages follow
those of the word, each with its own spelling beside the name of the
language, and the filter of languages applies to them as to the rest.
The cached pages are not changed: the entry is a new tree that holds
them.  A setting, `general.accent_variants`, turns it off.

In the same version the folder became a uv project, as other programs of
mine are: `pyproject.toml` and `uv.lock`, to run and test py-wk from the
source with `uv run`, though it is still installed only from its
packages and needs nothing outside the standard library.  The tests now
run at once, each file in a process of its own (`tools/test.py`), and
the release script runs them first in the environment of `uv.lock`.

12. A security audit
--------------------

At the end of 2026 I audited the whole program, as I had done with my
other projects, together with its runner for KRunner: where data comes
in that I do not control, and what it can reach.  For py-wk that is
mostly the pages of Wiktionary, which anyone may edit.  The program
printed the text of a page as it came, so a control character in it went
straight to the terminal: an ESC, or the single character U+009B that
some terminals read the same way, could move the cursor, clear the
screen or change the title of the window, and in the window and the TUI
a hyperlink sequence written in the text was taken for a real link.  I
did not try whether Wiktionary lets such characters into a page; it was
enough that nothing stopped them here.  Since then the parser drops the
control characters (all but the tab and the line breaks) from the text
and the attributes of every page, and from the titles the search gives,
and a URL with one of them is not made a link.  The pages I had in the
cache came out the same, byte for byte, before and after.

The other finding was in how the AppImage is made.  It took the newest
Python of python-appimage and the `continuous` build of appimagetool,
which also downloaded the AppImage runtime by itself, and none of them
was checked: whoever could change those files upstream could have put
their code into a release that I then sign.  Now the three are fixed
files, each with its SHA-256, checked when downloaded and every time
they are taken from the cache, as py-pdftools already did; the Python
is the same 3.15.1 the last releases had, whose sum agrees with the one
GitHub gives for it.

The rest held: the connection is always HTTPS to Wiktionary, the disk
cache names its files by a hash of the title, the pager and the editor
are the user's own settings, and the release tools check every signature
with only the published key.

Testing
-------

The program was tested with Python 3.15, the oldest it supports, in Linux.
`tools/screenshots.py` runs the three programs as a user does (the window in
light and dark mode), with settings and a cache of their own, and the
screenshots of the README come from it; they were checked by eye, and in 1.6
they were taken again.  The `.deb` was checked in a Debian container
(unstable): `dpkg` reads and installs it (forcing the Python dependency),
the links in `/usr/bin` lead to the launchers, the modules are compiled, the
launcher gives its message about the old Python, and the package is removed
without leaving anything; lintian finds only minor warnings (no manual
pages, for instance).  There are 38 automated tests, all with unittest, run
in parallel by `tools/test.py` (in the uv environment:
`uv run tools/test.py`).  Three check that `pyproject.toml` and `uv.lock`
have the version and the Python of the program.  Three are for the signing
of a release: every file and `SHA256SUMS` are signed and verify with only
the published key, a file changed after it was signed does not, nor does a
signature checked with another key, and a missing file is reported.  Four
check that no control character of a page reaches the terminal or makes a
link, and four that the AppImage build takes only files whose SHA-256 it
expects (a changed file in the cache is downloaded again, a wrong one stops
the build).  Twenty-two check `tools/zenodo.py` against a fake Zenodo that
runs in the test: the deposit, its signatures, the metadata, and the upload
as a new version.  Two check that `dist/` keeps only the newest zip and
source tarball.  They use a key made in the test, never the author's.  The
lookup of accent variants was checked by hand against Wiktionary, in the
three programs: *apostrofo* (with a page and a "See also" line),
*murcielago* (without a page) and *apóstrofo* (the other direction), with
the setting on and off.  The repository has 99 files, about 14,400 lines of
text; the package `pywk/` has about 5,700 lines of Python.

For installation and full usage instructions, see the
[README](../README.md); the changes of each version are in
[NOTES.md](NOTES.md).
