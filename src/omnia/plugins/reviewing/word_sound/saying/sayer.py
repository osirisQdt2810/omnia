"""Answers a card asking for a word's sound (:class:`WordSayer`).

The template asks::

    pycmd("omnia:" + JSON.stringify({plugin: "word_sound", op: "say",
                                     data: {text: "medley", lang: "en"}}), callback)

and the callback gets an object that always has ``file``:

* ``{"file": "_omnia_tts_medley.mp3"}``: the sound is there, play it;
* ``{"file": "", "making": true}``: it is being made. The page hears a
  ``omnia:word-sound`` event on ``window`` once it is, with ``detail`` ``{text, file}``:
  ``text`` exactly as the template sent it, ``file`` empty when it could not be made (the
  learner is told in a tooltip);
* ``{"file": ""}``: there is no sound for it.

Omnia never plays it: the template does, so whatever follows the card's audio hears of it.

Pure: no ``aqt``/``anki`` imports (the provider hub and the bridge are handed in).
"""

from __future__ import annotations

import json
from collections.abc import Callable
from pathlib import Path
from typing import Any, Optional

from omnia.core.intelligence.speech.word_sound import WordSounds
from omnia.core.language.i18n import t
from omnia.plugins.reviewing.word_sound.saying.request import SayRequest

#: The event the page hears once a missing sound is made, or cannot be.
MADE_EVENT = "omnia:word-sound"
#: How long the failure's tooltip stays up.
TOOLTIP_MS = 4000


class WordSayer:
    """Finds a word's sound for the card that asks, or makes it and tells that card.

    Args:
        providers: Returns the provider hub whose sound choice speaks.
        bridge: What it needs of Anki (:class:`~.bridge.CardBridge`).
    """

    def __init__(self, providers: Callable[[], Any], bridge: Any) -> None:
        self._sounds = WordSounds(providers, bridge)
        self._bridge = bridge

    def say(self, data: Any, context: Any = None) -> dict[str, Any]:
        """The ``say`` op's reply (main thread; see the module docstring). ``context`` is the
        screen that asks: the reviewer, a Browser preview or the card layout."""
        request = SayRequest.read(data)
        if request is None:
            return {"file": ""}
        found = self._sounds.find(request.text)
        if found is not None:
            return {"file": found.name}
        # Told before the reply (no voice can be chosen): the reply says it, not an event.
        early: list[Optional[Path]] = []
        replied = False

        def made(path: Optional[Path]) -> None:
            if path is None:
                self._say_failed(request.text)
            if replied:
                self._tell(request.raw, path, context)
            else:
                early.append(path)

        self._sounds.get(request.text, request.language, made)
        replied = True
        if early:
            return {"file": early[0].name if early[0] else ""}
        return {"file": "", "making": True}

    def _tell(self, raw: str, path: Optional[Path], context: Any) -> None:
        """The asking page's event: ``raw``'s sound is ``path``, or could not be made."""
        detail = json.dumps({"text": raw, "file": path.name if path else ""})
        event = json.dumps(MADE_EVENT)
        self._bridge.eval(
            f"window.dispatchEvent(new CustomEvent({event}, {{detail: {detail}}}));",
            context,
        )

    def _say_failed(self, text: str) -> None:
        self._bridge.tooltip(
            t(
                "Could not make the sound of “{text}”.",
                "Không tạo được âm thanh của “{text}”.",
                text=text,
            ),
            TOOLTIP_MS,
        )
