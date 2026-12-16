"""Where the Pronunciation check window's own picks are remembered: Voice Answer's settings
(pure).

The picks themselves (Words or Sounds, the sounds model, **Hint the expected answer**) are the
shared :class:`~omnia.core.intelligence.speech.pronunciation.check.CheckOptions`, drawn by the
shared panel exactly as the AI settings playground draws them. Voice Answer keeps them with its
settings, off the form (``check_hint``, ``check_listens_to``, ``sounds_provider`` /
``sounds_model`` / ``sounds_mode``), like the re-check model, so the window starts on them next
time; its hint sends the card's recognition prompt
(:class:`~..listening.recognition.hint.RecognitionHint`).

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

from typing import Any

from omnia.core.intelligence.speech.pronunciation.check import CheckOptions, ModelPick


class StoredCheckOptions:
    """Reads and writes the window's picks as Voice Answer's settings keys."""

    @staticmethod
    def read(settings: Any) -> CheckOptions:
        """The picks as Voice Answer's settings remember them."""
        return CheckOptions.of(
            settings.check_hint,
            settings.check_listens_to,
            ModelPick.of(
                settings.sounds_provider, settings.sounds_model, settings.sounds_mode
            ),
        )

    @staticmethod
    def values(options: CheckOptions) -> dict[str, Any]:
        """The settings keys ``options`` are stored under."""
        return {
            "check_hint": options.hint,
            "check_listens_to": options.listens_to,
            "sounds_provider": options.sounds.provider,
            "sounds_model": options.sounds.model,
            "sounds_mode": options.sounds.mode,
        }
