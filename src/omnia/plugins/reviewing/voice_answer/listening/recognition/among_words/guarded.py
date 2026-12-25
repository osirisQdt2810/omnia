"""A prompt that names the answer, never believed over silence (:class:`GuardedCheck`, pure).

What Word list on the front and on the back share: the prompt is sent, then a transcript that
names an answer is kept only when somebody spoke (:class:`~.spoken_proof.SpokenProof`), and a
take heard again without the prompt, because the transcript was the list written back or too
weak, is no answer when all it holds is a sign-off ("Thank you."). A take nobody spoke in comes
back with no words: an answer that was not given, never a right one.

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

from dataclasses import replace

from omnia.core.intelligence.providers.stt.provider import STTProvider
from omnia.core.reviewer.voice_input.spoken.position import is_sign_off
from omnia.plugins.reviewing.voice_answer.listening.candidate_sources import HeardTake
from omnia.plugins.reviewing.voice_answer.listening.recognition.acoustic import (
    AcousticCheck,
)
from omnia.plugins.reviewing.voice_answer.listening.recognition.among_words.spoken_proof import (
    SpokenProof,
)
from omnia.plugins.reviewing.voice_answer.listening.recognition.hint import Hearing


class GuardedCheck(AcousticCheck):
    """An Acoustic check whose take is heard with a prompt that names the answer."""

    def weighed(
        self, hearing: Hearing, stt: STTProvider, audio: bytes, *, language: str = ""
    ) -> Hearing:
        if hearing.prompt and not self._spoken(hearing, stt, audio, language):
            return replace(hearing, transcript=replace(hearing.transcript, text=""))
        return self.checked(hearing, stt, audio, language)

    def checked(
        self, hearing: Hearing, stt: STTProvider, audio: bytes, language: str
    ) -> Hearing:
        """``hearing``, a take the guard let through, after the Acoustic check."""
        return super().weighed(hearing, stt, audio, language=language)

    def _spoken(
        self, hearing: Hearing, stt: STTProvider, audio: bytes, language: str
    ) -> bool:
        """Whether somebody spoke, as far as the check that follows would not find out."""
        text = hearing.transcript.text
        if not hearing.told:
            # Heard again untold: by sounds the check itself knows a sign-off nobody said.
            return self.card.by_sounds or not is_sign_off(text)
        take = HeardTake(text)
        if not any(take.says(answer) for answer in self.card.answers):
            return True
        sheet = self.aids.sheet if self.card.by_sounds else None
        spoken = language or self.card.language
        return SpokenProof(sheet).holds(text, stt, audio, spoken)
