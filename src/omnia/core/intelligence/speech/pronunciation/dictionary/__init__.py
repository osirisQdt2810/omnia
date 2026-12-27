"""How an English word is said, looked up offline: :class:`PronouncingDictionary` (pure).

Modules:

- ``lookup``: The dictionary, read from the packed file beside it.
- ``notation``: One of its pronunciations as a learner's dictionary prints it.

The file is the CMU Pronouncing Dictionary (its licence is beside it) in broad IPA, one character
per sound with the stress marked, packed by ``python -m scripts.dev.pronunciations``.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

from omnia.core.intelligence.speech.pronunciation.dictionary.lookup import (
    PronouncingDictionary,
)

__all__ = ["PronouncingDictionary"]
