# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Nicolas Vaughan <nicolasvaughan@proton.me>
# This file is part of py-wk. See the LICENSE file for details.
"""A minimal DOM, enough to walk Wiktionary's Parsoid HTML."""

from __future__ import annotations

from html.parser import HTMLParser

VOID_TAGS = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link",
             "meta", "source", "track", "wbr"}
HEADINGS = ("h2", "h3", "h4", "h5", "h6")
# Etiquetas de los nodos que arma Client.entry (no son de HTML): la entrada
# entera, y cada página de la palabra con otros acentos
ENTRY_TAG = "#entry"
VARIANT_TAG = "#variant"

#  Caracteres de control que una página no debe traer: los C0 (menos el
#  tabulador y los saltos de línea), DEL y los C1.  Llegarían tal cual a la
#  terminal (ESC abre secuencias que la mueven, U+009B también en algunas),
#  o fingirían un enlace OSC 8 en la ventana y en la TUI
_CONTROLS = dict.fromkeys(c for c in (*range(0x20), *range(0x7F, 0xA0))
                          if c not in (0x09, 0x0A, 0x0D))


def strip_controls(s: str) -> str:
    """S without control characters (but tab, newline and carriage
    return)."""
    return s.translate(_CONTROLS)


class Node:
    __slots__ = ("tag", "attrs", "children", "parent")

    def __init__(self, tag, attrs=None, parent=None):
        self.tag = tag
        self.attrs = attrs or {}
        self.children: list = []  # Node or str
        self.parent = parent

    @property
    def classes(self) -> set[str]:
        return set(self.attrs.get("class", "").split())

    def iter(self):
        """All descendant elements, depth first."""
        for c in self.children:
            if isinstance(c, Node):
                yield c
                yield from c.iter()

    def find(self, pred):
        return next((n for n in self.iter() if pred(n)), None)

    def text(self) -> str:
        return "".join(c if isinstance(c, str) else c.text() for c in self.children)

    def subsections(self) -> list["Node"]:
        return [c for c in self.children if isinstance(c, Node) and c.tag == "section"]


def _attrs(attrs) -> dict[str, str]:
    """Los atributos de una etiqueta, sin caracteres de control (los href y
    los title pasan a la terminal y al navegador)."""
    return {k: strip_controls(v or "") for k, v in attrs}


class _Builder(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root = Node("#root")
        self.stack = [self.root]

    def handle_starttag(self, tag, attrs):
        node = Node(tag, _attrs(attrs), self.stack[-1])
        self.stack[-1].children.append(node)
        if tag not in VOID_TAGS:
            self.stack.append(node)

    def handle_startendtag(self, tag, attrs):
        node = Node(tag, _attrs(attrs), self.stack[-1])
        self.stack[-1].children.append(node)

    def handle_endtag(self, tag):
        for i in range(len(self.stack) - 1, 0, -1):
            if self.stack[i].tag == tag:
                del self.stack[i:]
                return

    def handle_data(self, data):
        # (the entities are already decoded here, so &#x9b; is caught too)
        self.stack[-1].children.append(strip_controls(data))


def parse_html(src: str) -> Node:
    b = _Builder()
    b.feed(src)
    b.close()
    return b.root


def heading_of(section: Node) -> Node | None:
    for c in section.children:
        if isinstance(c, Node) and c.tag in HEADINGS:
            return c
    return None
