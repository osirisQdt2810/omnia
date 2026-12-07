"""The masked clip built: the sentence spoken around a gap measured to the hidden word (:class:`MaskedAudioBuilder`)."""

from __future__ import annotations

from typing import TYPE_CHECKING

from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.intelligence.speech.audio.wav import WavClip
from omnia.core.language.i18n import Text
from omnia.plugins.intelligence.smart_notes.engine.generators import ResolvedVoice
from omnia.plugins.intelligence.smart_notes.engine.tools.base import (
    ToolError,
)
from omnia.plugins.intelligence.smart_notes.toolbox.cloze_audio.masking import (
    MaskedSpeech,
)
from omnia.plugins.intelligence.smart_notes.toolbox.cloze_audio.params import (
    MODE_BEEP,
    MODE_SILENCE,
)
from omnia.plugins.intelligence.smart_notes.toolbox.cloze_audio.speech_codecs import (
    SpeechCodec,
)

if TYPE_CHECKING:

    pass


#: Length of the linear ramp applied at every splice join. Cutting speech at an arbitrary
#: sample leaves a step in the waveform, which plays back as a click.
_FADE_MS = 10.0


#: Fade on a short beep's edges (capped at a third of the beep): long enough to soften it.
_BLIP_FADE_MS = 40.0


class MaskedAudioBuilder:
    """Synthesizes a masked sentence: speak each segment, hide each answer, splice the lot.

    Holds the resolved voice and the mask options for one field's run. Every piece of audio it
    joins comes from the SAME resolved voice, and it verifies that claim against each returned
    header rather than trusting it — a mismatch in channels, sample width or rate would splice
    chipmunk speech into the card.
    """

    def __init__(
        self,
        voice: ResolvedVoice,
        codec: SpeechCodec,
        *,
        mode: str = MODE_SILENCE,
        beep_hz: int = 1000,
        beep_gain_db: float = -3.0,
        beep_ms: float = 0.0,
    ) -> None:
        """Initialise the builder.

        Args:
            voice: The resolved provider/voice every segment is synthesized with.
            codec: How the provider's bytes become PCM and back.
            mode: :data:`MODE_BEEP` to replace the answer with a tone; anything else is silence.
            beep_hz: Beep frequency.
            beep_gain_db: Beep attenuation in dB relative to full scale.
            beep_ms: Beep length; 0 (or longer than the gap) fills the whole gap, anything
                shorter is centred in the gap with silence either side.
        """
        self._voice = voice
        self._codec = codec
        self._mode = mode
        self._beep_hz = beep_hz
        self._beep_gain_db = beep_gain_db
        self._beep_ms = beep_ms

    def build(self, speech: MaskedSpeech) -> bytes:
        """Return the masked sentence as a playable media file.

        Args:
            speech: The split sentence to voice.

        Returns:
            The bytes of a file in the codec's format.

        Raises:
            ToolError: If a segment cannot be synthesized, the pieces disagree about
                their stream parameters, or nothing at all could be produced.
        """
        pieces: list[WavClip] = []
        for index, segment in enumerate(speech.segments):
            if self._speakable(segment):
                pieces.append(self._speak(segment).fade_edges(_FADE_MS))
            if index < len(speech.hidden):
                # Measure the answer by synthesizing it, then throw the audio away and keep
                # only its length: the gap must last exactly as long as the word would have.
                # ``measures`` — not ``hidden`` — because on the masked path the hidden text is
                # "s______" and its length is the length of six underscores, not of a word.
                pieces.append(self._mask(self._speak(speech.measures[index])))
        if not pieces:
            raise ToolError(
                Text(
                    "cloze_audio produced no audio for this sentence (the voice returned "
                    "nothing).",
                    "cloze_audio không tạo được âm thanh cho câu này (giọng không trả về gì).",
                )
            )
        self._verify_params(pieces)
        return self._codec.encode(WavClip.concat(pieces))

    @staticmethod
    def _speakable(segment: str) -> bool:
        """Whether ``segment`` holds anything a voice can say: a letter or digit, any script.

        The run after a hidden LAST word is often only its punctuation ("." "?!" ")"), and
        Edge answers such text with no audio at all — which used to fail the whole field.
        It carries no sound, so it is skipped rather than sent.
        """
        return any(char.isalnum() for char in segment)

    def _speak(self, text: str) -> WavClip:
        """Synthesize one fragment and decode it to PCM."""
        try:
            data = self._voice.synthesize(text)
        except ProviderError as exc:
            # Raised, never a silent decline: this tool does not hand a cloze field on quietly.
            raise ToolError(
                Text(
                    "cloze_audio could not synthesize a part: {error}",
                    "cloze_audio không đọc được một đoạn: {error}",
                ).format(error=exc)
            ) from exc
        return self._codec.decode(data)

    def _mask(self, measured: WavClip) -> WavClip:
        """Return the replacement for one hidden word: same length, no words in it."""
        total = measured.duration_ms
        if self._mode != MODE_BEEP:
            return WavClip.silence(total, like=measured)
        if not 0 < self._beep_ms < total:
            return WavClip.sine_beep(
                total, self._beep_hz, like=measured, gain_db=self._beep_gain_db
            ).fade_edges(_FADE_MS)
        # A short blip: a longer fade than the splice joins get, so its edges are soft.
        blip = WavClip.sine_beep(
            self._beep_ms, self._beep_hz, like=measured, gain_db=self._beep_gain_db
        ).fade_edges(min(_BLIP_FADE_MS, self._beep_ms / 3))
        before = (total - self._beep_ms) / 2
        return WavClip.concat(
            [
                WavClip.silence(before, like=measured),
                blip,
                WavClip.silence(total - self._beep_ms - before, like=measured),
            ]
        )

    @staticmethod
    def _verify_params(pieces: list[WavClip]) -> None:
        """Fail loudly when the pieces do not share ``(channels, width, rate)``.

        :meth:`WavClip.concat` refuses a mismatch too, but only as "clip 3 has parameters …",
        which says nothing about the voice that caused it. Checking here names the real problem
        — one provider answered two calls in two formats — so the user can pin a voice.

        Raises:
            ToolError: On the first piece whose parameters differ from the first one's.
        """
        head = pieces[0].params
        for piece in pieces[1:]:
            if piece.params != head:
                raise ToolError(
                    Text(
                        "cloze_audio got audio in two different formats from one voice "
                        "({first} and {second}), which cannot be spliced.",
                        "cloze_audio nhận âm thanh ở hai định dạng khác nhau từ cùng một "
                        "giọng ({first} và {second}), nên không ghép được.",
                    ).format(first=head, second=piece.params)
                )
