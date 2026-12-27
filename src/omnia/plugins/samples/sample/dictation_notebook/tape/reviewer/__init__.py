"""Tape & Notebook in the reviewer.

- ``words_asked``: :class:`WordsAsked`, whether a card asks every word by now (pure).
- ``settings_link``: :class:`SettingsLink`, the page's ``settings`` op.
"""

from __future__ import annotations

from omnia.plugins.samples.sample.dictation_notebook.tape.reviewer.settings_link import (
    SettingsLink,
)
from omnia.plugins.samples.sample.dictation_notebook.tape.reviewer.words_asked import (
    WordsAsked,
)

__all__ = ["SettingsLink", "WordsAsked"]
