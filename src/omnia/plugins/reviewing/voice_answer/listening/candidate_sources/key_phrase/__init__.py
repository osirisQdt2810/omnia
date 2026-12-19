"""Each key phrase the transcript missed, put where something like it was heard (``missed``:
:class:`KeyPhraseSource`).

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

from omnia.plugins.reviewing.voice_answer.listening.candidate_sources.key_phrase.missed import (
    KeyPhraseSource,
)

__all__ = ["KeyPhraseSource"]
