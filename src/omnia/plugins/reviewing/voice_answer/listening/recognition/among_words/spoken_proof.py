"""Whether anybody said what a prompted take wrote (:class:`SpokenProof`, pure).

The danger of a prompt that holds the answer: over a breath or a chair the speech model can write
the prompt's words back, the answer among them, and silence would be a right answer. So a
transcript that names an answer is believed only when the take holds speech:

* by sounds, the phoneme model says which sounds it recognised. None: nobody spoke. Sounds close
  to the transcript's own (:class:`~..acoustic.sound_gate.SoundGate`): it was said;
* else (other sounds, or no phoneme model), the take is heard once more **without** the prompt.
  Nothing written, or only a sign-off ("Thank you."): nobody spoke. Any words: somebody did, and
  the prompted transcript stays; which word it was is not judged here. With fewer than
  :data:`MIN_SOUNDS` sounds, a knock or a breath the model may also write a word for, only the
  same words written untold count.

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

from typing import Optional

from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.intelligence.providers.infer.hearing.score_sheet import ScoreSheet
from omnia.core.intelligence.providers.stt.provider import STTProvider
from omnia.core.reviewer.voice_input.spoken.position import is_sign_off
from omnia.plugins.reviewing.voice_answer.listening.candidate_sources import fold
from omnia.plugins.reviewing.voice_answer.listening.recognition.acoustic.sound_gate import (
    SoundGate,
)
from omnia.plugins.reviewing.voice_answer.listening.recognition.aids import SheetScoring
from omnia.plugins.reviewing.voice_answer.listening.recognition.hint import logger

#: Fewer recognised sounds than this, unlike the transcript's, may be a knock or a breath.
MIN_SOUNDS = 3


class SpokenProof:
    """Tells a take somebody spoke in from one the prompt filled in.

    Args:
        sheet: The phoneme model's score sheet (None: the card does not score by sounds, or no
            such model is chosen).
    """

    def __init__(self, sheet: Optional[SheetScoring] = None) -> None:
        self._sheet = sheet
        self._gate = SoundGate()

    def holds(
        self, written: str, stt: STTProvider, audio: bytes, language: str = ""
    ) -> bool:
        """Whether somebody spoke in ``audio``, which ``stt`` wrote as ``written`` with a
        prompt. Blocking: off the Qt thread."""
        scored = self._scored(written, audio, language)
        said = self._recognised(scored)
        if said is None:
            untold = stt.transcribe(audio, mime="audio/wav", language=language).text
            few = scored is not None and len(scored.heard) < MIN_SOUNDS
            said = (
                fold(untold) == fold(written)
                if few
                else bool(untold.strip()) and not is_sign_off(untold)
            )
        if not said:
            logger.info(
                "voice_answer: nobody said %r, which its prompt holds: no words",
                written,
            )
        return said

    def _recognised(self, scored: Optional[ScoreSheet]) -> Optional[bool]:
        """What the recognised sounds alone say (None: they do not settle it)."""
        if scored is None:
            return None
        if not scored.heard:
            return False
        own = scored.phonemes[0] if scored.phonemes else ()
        return True if self._gate.fits(own, scored.heard) else None

    def _scored(
        self, written: str, audio: bytes, language: str
    ) -> Optional[ScoreSheet]:
        """The phoneme model's answer (None: there is none to ask, or it gave none)."""
        if self._sheet is None:
            return None
        try:
            scored = self._sheet(audio, [written], language)
        except ProviderError as exc:
            logger.warning("voice_answer: the take's sounds were not read: %s", exc)
            return None
        return scored if scored.by_sounds else None
