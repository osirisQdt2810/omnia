"""Test support for the shared data table (``.omnia-table`` in ``gui/shell/kit/web/tokens.css``).

A page builds its table in a script, so a test runs the shipped render function in node and
reads the table back: :func:`page_function` cuts the function out of its page script,
:func:`run_node` runs a script and returns what it printed, and :class:`TableColumns` says, per
column, which classes its header and its cells wear.
"""

from __future__ import annotations

import re
import shutil
import subprocess
from html.parser import HTMLParser

import pytest


def page_function(source: str, name: str) -> str:
    """The top-level page function ``name``, cut out of its (two-space indented) page IIFE."""
    found = re.search(rf"  function {name}\(.*?\n  \}}", source, re.S)
    assert found, f"{name} moved"
    return found.group(0)


def run_node(script: str) -> str:
    """Run ``script`` in node and return its stdout; skips the test without node."""
    node = shutil.which("node")
    if node is None:
        pytest.skip("needs node")
    # On stdin, not `-e`: a page script outgrows Windows' 32k command line (WinError 206).
    done = subprocess.run(
        [node, "-"],
        input=script,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=60,
    )
    assert done.returncode == 0, done.stderr
    return done.stdout


class TableColumns(HTMLParser):
    """The first ``<table>`` of some HTML, read column by column.

    ``headers`` maps each header's text to its classes; ``cells`` holds, per column, the
    classes of every body cell in it.
    """

    def __init__(self, html: str) -> None:
        super().__init__()
        self._rows: list[list[tuple[str, set[str], str]]] = []
        self._open: tuple[str, set[str]] | None = None
        self._text = ""
        self._done = False
        self.feed(html)
        header, *body = self._rows
        assert all(tag == "th" for tag, _, _ in header), "the first row is the header"
        self.headers: dict[str, set[str]] = {text: cls for _, cls, text in header}
        self.cells: list[list[set[str]]] = [[] for _ in header]
        for row in body:
            assert len(row) == len(header), "a row has a cell per column"
            for index, (_, cls, _) in enumerate(row):
                self.cells[index].append(cls)

    def column(self, header: str) -> tuple[set[str], list[set[str]]]:
        """The classes of ``header`` and of every cell under it."""
        return self.headers[header], self.cells[list(self.headers).index(header)]

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if self._done:
            return
        if tag == "tr":
            self._rows.append([])
        elif tag in ("th", "td"):
            self._open = (tag, set((dict(attrs).get("class") or "").split()))
            self._text = ""

    def handle_endtag(self, tag: str) -> None:
        if tag == "table":
            self._done = True
        elif tag in ("th", "td") and self._open is not None:
            self._rows[-1].append((*self._open, self._text.strip()))
            self._open = None

    def handle_data(self, data: str) -> None:
        if self._open is not None:
            self._text += data
