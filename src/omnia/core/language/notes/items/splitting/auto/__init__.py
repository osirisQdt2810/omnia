"""Omnia's own item splitting: a list, else the first separator a field holds.

Pure: no ``aqt``/``anki`` imports.
"""

from omnia.core.language.notes.items.splitting.auto.separators import (
    AutoSplitter,
)

__all__ = ["AutoSplitter"]
