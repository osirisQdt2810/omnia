"""Level 2's live preview: one note's items per target, as a round would ask them (:class:`ItemPreview`).

Pure but for playing a clip (``anki_compat``, through :class:`ItemSpeech`). The settings page
shows a note of the note type, the first that fills a target: for each target of the card
template, the items its rules read, each item's answer part and its sound (its clip from the
Sound field, a spoken copy, or none). 🔊 plays an item's sound; ↻ picks another note at random.
"""

from __future__ import annotations

import random
from collections.abc import Mapping, Sequence
from typing import Any, Optional

from omnia.plugins.reviewing.word_mastery.extraction import ItemReader
from omnia.plugins.reviewing.word_mastery.extraction.sound.speech import ItemSpeech
from omnia.plugins.reviewing.word_mastery.stages.levels.level_two import LevelTwoSpec

#: What an item's sound is: its own clip, a spoken copy, or nothing.
CLIP = "clip"
SPOKEN = "tts"
NONE = "none"


class ItemPreview:
    """One note's Level-2 items, and their sounds played.

    Args:
        reader: Reads a target's items (the learner's Python rules included).
        speech: Speaks an item with no clip (None: nothing is spoken here).
    """

    def __init__(self, reader: ItemReader, speech: Optional[ItemSpeech] = None) -> None:
        self._reader = reader
        self._speech = speech

    def note(
        self,
        spec: LevelTwoSpec,
        notes: Sequence[tuple[int, Mapping[str, str]]],
        avoid: int = 0,
    ) -> dict[str, Any]:
        """The first note filling a target; with ``avoid``, another one at random.

        Returns:
            ``{"note": id or 0, "targets": [{"id", "label", "field", "count", "sound",
            "items": [{"text", "answer", "clip", "sound"}]}]}``: ``sound`` is :data:`CLIP`,
            :data:`SPOKEN` or :data:`NONE`, and a target's ``sound`` whether any item has one.
        """
        filled = [(nid, f) for nid, f in notes if self._targets(spec, f, any_only=True)]
        choices = [n for n in filled if n[0] != avoid] or filled
        if not choices:
            return {"note": 0, "targets": self._targets(spec, {})}
        nid, fields = random.choice(choices) if avoid else choices[0]
        return {"note": nid, "targets": self._targets(spec, fields)}

    def _targets(
        self, spec: LevelTwoSpec, fields: Mapping[str, str], *, any_only: bool = False
    ) -> list[dict[str, Any]]:
        out = []
        for target in spec.targets:
            items = self._reader.of_note(
                fields,
                target.field,
                target.items,
                target.answer_part,
                target.sound_field,
            )
            if any_only and items:
                return [{}]
            rows = [
                {
                    "text": item.text,
                    "answer": item.answer,
                    "clip": item.clip,
                    "sound": (
                        CLIP
                        if item.clip
                        else (SPOKEN if target.no_clip.speaks else NONE)
                    ),
                }
                for item in items
            ]
            out.append(
                {
                    "id": target.id,
                    "label": target.label,
                    "field": target.field,
                    "count": len(rows),
                    "sound": any(row["sound"] != NONE for row in rows),
                    "items": rows,
                }
            )
        return [] if any_only else out

    def play(self, clip: str = "", text: str = "") -> dict[str, Any]:
        """Play ``clip`` from the media folder, else ``text`` spoken (made first, once)."""
        if self._speech is None:
            return {"ok": False}
        if clip:
            self._speech.play(clip)
            return {"ok": True}
        if text:
            cached = self._speech.cached(text)
            if cached:
                self._speech.play(cached)
            else:
                self._speech.prepare(text, self._speech.play)
            return {"ok": True}
        return {"ok": False}
