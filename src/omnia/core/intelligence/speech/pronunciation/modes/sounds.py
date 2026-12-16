"""Sounds mode: the words, and the sounds a phoneme model heard (pure, ADR-101).

Pure: no ``aqt``/``anki``. The take is heard word by word as in Words mode, then by the chosen
sounds model, which is sent the expected answer as its reference (it never hears with it) and
never a prompt. The sounds are compared with the answer's (:class:`SoundComparison`). A missing
sounds model, or one that fails, is a line in the Sounds section; the words still show.
"""

from __future__ import annotations

import dataclasses

from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.intelligence.speech.pronunciation.check.report import Heard, HeardSounds
from omnia.core.intelligence.speech.pronunciation.modes.contract import (
    CheckModels,
    PronunciationMode,
)
from omnia.core.intelligence.speech.pronunciation.modes.registry import register_mode
from omnia.core.intelligence.speech.pronunciation.modes.words import WordsMode
from omnia.core.intelligence.speech.pronunciation.phonemes import SoundComparison
from omnia.core.language.i18n import Text, message_of, tr

#: No sounds model is chosen.
NO_SOUNDS_MODEL = Text(
    "Choose a Sounds model above to hear your sounds, or download one in AI settings → Keys.",
    "Hãy chọn một model nghe âm ở trên để nghe các âm của bạn, hoặc tải một model trong Cài "
    "đặt AI → Key.",
)


@register_mode
class SoundsMode(PronunciationMode):
    id = "sounds"
    label = Text("Sounds", "Âm")
    help = Text(
        "The words, and the sounds a sounds model heard against the answer's (/ɜː/ heard as "
        "/oʊ/).",
        "Các từ, và các âm một model nghe âm nghe được so với âm của đáp án (/ɜː/ nghe thành "
        "/oʊ/).",
    )
    hears_sounds = True

    def __init__(self, comparison: SoundComparison | None = None) -> None:
        self._comparison = comparison or SoundComparison()

    def listen(
        self,
        models: CheckModels,
        audio: bytes,
        mime: str,
        *,
        language: str,
        expected: str,
        model: str = "",
        prompt: str = "",
    ) -> Heard:
        heard = WordsMode().listen(
            models,
            audio,
            mime,
            language=language,
            expected=expected,
            model=model,
            prompt=prompt,
        )
        return dataclasses.replace(
            heard,
            sounds=self.hear_sounds(
                models.sounds, audio, mime, language=language, expected=expected
            ),
        )

    def hear_sounds(
        self, stt: object, audio: bytes, mime: str, *, language: str, expected: str
    ) -> HeardSounds:
        """What the sounds model heard (or why it could not)."""
        if stt is None:
            return HeardSounds(error=tr(NO_SOUNDS_MODEL))
        try:
            transcript = stt.transcribe_phonemes(  # type: ignore[attr-defined]
                audio, mime=mime, language=language, reference=expected
            )
        except ProviderError as exc:
            return HeardSounds(model=getattr(stt, "model", ""), error=message_of(exc))
        check = self._comparison.compare(transcript) if transcript.reference else None
        return HeardSounds(
            transcript, check, transcript.model or getattr(stt, "model", "")
        )
