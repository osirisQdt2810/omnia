"""Omnia's own item splitting: a list, else the first separator a field holds.

Pure: no ``aqt``/``anki`` imports.
"""

from omnia.plugins.reviewing.word_mastery.extraction.items.auto.separators import (
    AutoSplitter,
)

__all__ = ["AutoSplitter"]
