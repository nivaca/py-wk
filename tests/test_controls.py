# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Nicolas Vaughan <nicolasvaughan@proton.me>
# This file is part of py-wk. See the LICENSE file for details.

"""Pruebas de los caracteres de control de una página: no llegan a la
terminal (ESC, los C1), no fingen enlaces OSC 8 en la ventana ni en la TUI,
y no entran en las URL de los enlaces."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from pywk.api import link_url  # noqa: E402
from pywk import dom  # noqa: E402
from pywk.dom import parse_html  # noqa: E402
from pywk.entry import language_sections  # noqa: E402
from pywk.render import Style, render_entry  # noqa: E402
from pywk.text import styled_segments  # noqa: E402

#  A page with an ESC sequence (retitles the terminal), an SGR code, a C1
#  CSI (U+009B), a forged OSC 8 link and the same as character references
PAGE = ('<html><body><section><h2 id="Latin">Latin</h2><section><h3>Noun</h3>'
        '<p><b>rosa</b></p><ol><li>a rose \x1b]0;PWNED\x07 \x1b[31mred\x1b[0m '
        '\u009b31mX \x1b]8;;https://evil.example\x1b\\here\x1b]8;;\x1b\\ '
        '&#x1b;[2J &#x9b;'
        '<a href="https://evil.example/\u009bx" title="t\x1bx">lnk</a></li>'
        '</ol></section></section></body></html>')

#  What may not reach the terminal from the page itself
BAD = set(map(chr, (*range(0x09), 0x0B, 0x0C, *range(0x0E, 0x20), *range(0x7F, 0xA0))))


def own_codes(line: str) -> str:
    """LINE sin los códigos que pone el propio programa (SGR y OSC 8)."""
    return "".join(text for text, _, _ in styled_segments(line))


class ControlsTest(unittest.TestCase):

    def test_strip_controls(self):
        self.assertEqual(dom.strip_controls("a\x1bb\u009bc\x7fd\te\nf\rg"), "abcd\te\nf\rg")
        # (non-ASCII letters and RTL marks stay)
        self.assertEqual(dom.strip_controls("apóstrofo ‏שלום"), "apóstrofo ‏שלום")

    def test_parsed_text_and_attributes(self):
        root = parse_html(PAGE)
        self.assertFalse(BAD & set(root.text()))
        for node in root.iter():
            for value in node.attrs.values():
                self.assertFalse(BAD & set(value), value)

    def test_rendered_for_the_terminal(self):
        root = parse_html(PAGE)
        rendered = render_entry("rosa", language_sections(root), Style(True, links=True), 80)
        for line in rendered.lines:
            self.assertFalse(BAD & set(own_codes(line)), repr(line))
            # the only links are those of <a> (no forged OSC 8)
            urls = {url for _, _, url in styled_segments(line) if url}
            self.assertNotIn("https://evil.example", urls)

    def test_link_url_refuses_c1(self):
        self.assertIsNone(link_url("https://evil.example/\u009bx"))
        self.assertIsNone(link_url("https://evil.example/\x1bx"))
        self.assertEqual(link_url("https://en.wikipedia.org/wiki/Rosa"),
                         "https://en.wikipedia.org/wiki/Rosa")


if __name__ == "__main__":
    unittest.main()
