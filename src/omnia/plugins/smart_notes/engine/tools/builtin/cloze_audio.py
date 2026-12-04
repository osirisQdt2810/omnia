"""The ``cloze_audio`` tool: speak a sentence with the answer replaced by silence or a beep.

A listening-cloze card is a sentence you hear with a hole in it. Plain TTS cannot make one: it
speaks whatever text it is given, so pointing a TTS field at a sentence produces audio that
**reads the answer out loud**. This tool exists to close that hole, and its whole design follows
from one rule:

    **The answer is never spoken. Ever.**

Three consequences, each visible in the code below:

1. **This tool never DECLINES — it either masks or fails.** Other tools that cannot do their
   job return :class:`~omnia.plugins.smart_notes.engine.tools.base.NotApplicable`, which is a
   silent, expected fall-through. Here there is no such thing: every way of not producing
   raises :class:`~omnia.plugins.smart_notes.engine.tools.base.ToolError`, including the
   failure that happens before the tool even runs (params it cannot parse — see
   :meth:`ClozeAudioTool.parse_params`), so the trace always names what went wrong. There is
   deliberately no "safe decline" — not even for an empty source. The reasoning that there is
   "no answer to leak" when THIS tool's ``source_field`` holds nothing speakable is local and
   wrong: a later tool speaks the RULE's prompt refs, so a prompt of ``{{Sentence}} {{Hint}}``
   with an unspeakable ``Sentence`` (``&nbsp;``, ``<br>``, ``[sound:x.mp3]`` — all non-blank,
   so the dependency gate lets the field through) and the answer sitting in ``Hint`` leaks
   exactly as loudly.

   **What a failure does NOT do is stop the chain.** By project rule a chain runs in the
   configured order and every failure falls through to the next tool. So a field configured
   ``[cloze_audio, ai]`` whose ``cloze_audio`` fails WILL be spoken by ``ai`` — with the answer
   audible. That is the cost of the rule, and it is a configuration decision: put nothing after
   ``cloze_audio`` on a field whose answer must stay hidden. The tool's own guarantee is
   narrower and absolute — *it* never speaks the answer.
2. **What to hide is the UNION of two sources, not the first that matches.** A value carrying
   ``{{cN::…}}`` markers is masked at exactly those — Anki's own markup, written by hand or
   left by the ``cloze`` tool in one of its ``anki`` formats, saying outright what to hide. Every other value is masked at BOTH the
   runs the ``cloze`` tool already masked (``They s______ the crash.``) and the occurrences of
   the headword, located with
   :class:`~omnia.plugins.smart_notes.engine.tools.builtin.cloze.ClozeRewriter`, the same matcher that
   tool uses. Either source alone leaves the answer audible on a sentence the other covers: the
   text tool skips an occurrence a tag reads across, so its output can arrive half-masked with
   the other half intact; and its output no longer contains the headword, so the matcher alone
   finds nothing and the field fails — which on a ``[cloze_audio, ai]`` chain is rule 1 handing
   the sentence to a tool that reads it out whole. (Inflected forms are always matched — the
   option that used to make that configurable was removed, because missing an inflection here
   means speaking the answer.)
3. **The hidden word is measured, not estimated.** It is synthesized once and the mask is built
   to its exact frame count, so the gap lasts as long as the word would have — the invariant a
   listening cloze is built on. A guessed "~90 ms per character" gap desynchronises the
   sentence and still leaks the answer's length. What gets measured is the ANSWER, which on an
   already-masked run is not the text being replaced: ``"s______"`` is six underscores, whose
   spoken length is somewhere between nothing and six seconds depending on the voice. Those
   holes are measured against the headword instead, which is why a masked source needs
   ``word_field`` even though its own text holds no answer to find.

Splicing is 16-bit PCM surgery (:mod:`omnia.core.audio.wav`), which covers the WAV providers
(piper, viet-tts) with nothing to install. Cloud voices return MP3, which the stdlib cannot
open, so those go through the ``audio`` native runtime
(:class:`~omnia.core.audio.sidecar.AudioSidecar`) — and while that runtime is not installed the
field fails with an actionable message rather than falling through to a voice that would read
the answer.

Pure logic — no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

import re
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import TYPE_CHECKING, ClassVar, Optional

from pydantic import BaseModel, Field, ValidationError

from omnia.core.audio.sidecar import AudioSidecar
from omnia.core.audio.wav import WavClip, WavFormatError
from omnia.core.config.base import PersistedModel
from omnia.core.i18n import Text, t
from omnia.core.lang.text import CLOZE_RE, strip_markup
from omnia.core.providers.errors import ProviderError
from omnia.core.providers.tts.registry import tts_providers_with_ext
from omnia.plugins.smart_notes.engine.generators import GenerationResult, ResolvedVoice
from omnia.plugins.smart_notes.engine.tools.base import (
    Produced,
    Tool,
    ToolError,
    ToolOutcome,
)
from omnia.plugins.smart_notes.engine.tools.builtin.cloze import (
    ClozeRewriter,
    default_source_field,
    default_word_field,
    field_value,
)
from omnia.plugins.smart_notes.engine.tools.registry import register_tool

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping

    from omnia.plugins.smart_notes.engine.tools.base import ToolContext, ToolRequest

#: ``mode`` values: replace the answer with nothing, or with a tone.
MODE_SILENCE = "silence"
MODE_BEEP = "beep"

#: ``strategy`` values: pick the codec by the provider's format, or force one.
STRATEGY_AUTO = "auto"
STRATEGY_SEGMENTS = "segments"
STRATEGY_SIDECAR = "sidecar"

#: Length of the linear ramp applied at every splice join. Cutting speech at an arbitrary
#: sample leaves a step in the waveform, which plays back as a click.
_FADE_MS = 10.0
#: Fade on a short beep's edges (capped at a third of the beep): long enough to soften it.
_BLIP_FADE_MS = 40.0


def _voices_named(ext: str) -> str:
    """Return the TTS providers that return ``ext``, as a comma-separated list for a message.

    Derived from the registry rather than written out, because three user-facing messages name
    these lists and a hand-kept copy is stale the moment a provider is added or renamed — the
    first copy already said "viet-tts" for a provider registered as ``viettts``.
    """
    return ", ".join(tts_providers_with_ext(ext))


class ClozeAudioParams(PersistedModel):
    """The ``cloze_audio`` tool's per-field options.

    A :class:`~omnia.core.config.base.PersistedModel` for the same reason
    :class:`~omnia.plugins.smart_notes.engine.tools.builtin.cloze.ClozeParams` is (ADR-010): these live
    in the field row's persisted chain, which syncs to devices on other Omnia releases, and an
    option a newer release added must not turn this tool into an error attempt on an older one.
    """

    source_field: str = Field(
        "",
        title=Text("Source Field", "Field nguồn"),
        description=Text(
            "Field holding the sentence to speak. Blank = the field's first prompt "
            "reference, else the note type's base field.",
            "Field chứa câu cần đọc. Để trống = field đầu tiên mà prompt của field này "
            "tham chiếu, nếu không có thì là field gốc của note type.",
        ),
    )
    word_field: str = Field(
        "",
        title=Text("Word Field", "Field từ"),
        description=Text(
            "Field holding the word to hide, used only when the sentence carries no "
            "{{c1::…}} markers. Blank = the note type's base field.",
            "Field chứa từ cần ẩn, chỉ dùng khi câu không có dấu {{c1::…}}. Để trống = "
            "field gốc của note type.",
        ),
    )
    mode: str = Field(
        MODE_SILENCE,
        title=Text("Mode", "Chế độ"),
        description=Text(
            "Replace the hidden word with silence, or with a beep.",
            "Thay từ bị ẩn bằng khoảng lặng, hoặc bằng tiếng bíp.",
        ),
        # Not a Literal: an unrecognised value must stay loadable on an older release (ADR-010)
        # and simply falls back to silence, while the picker still renders a dropdown.
        enum=[MODE_SILENCE, MODE_BEEP],
        # Read by the params form, which would otherwise show the raw config tokens.
        enum_labels=[Text("silence", "khoảng lặng"), Text("beep", "tiếng bíp")],
    )
    beep_hz: int = Field(
        1000,
        title=Text("Beep Hz", "Tần số bíp (Hz)"),
        description=Text(
            "Beep frequency in Hz (mode = beep).",
            "Tần số tiếng bíp, tính bằng Hz (chế độ = bíp).",
        ),
    )
    beep_gain_db: float = Field(
        -3.0,
        title=Text("Beep Gain Db", "Độ lớn tiếng bíp (dB)"),
        description=Text(
            "Beep loudness relative to full scale, in dB (negative is quieter).",
            "Độ lớn tiếng bíp so với mức tối đa, tính bằng dB (số âm là nhỏ hơn).",
        ),
    )
    # A tone as long as the hidden word (0.5–1 s for most words) reads as an alarm, not a
    # placeholder. A short blip centred in the gap marks the hole and leaves the rest of it
    # silent, so the sentence keeps its rhythm. 0 keeps the old whole-gap tone, which is what
    # an older release does with this key anyway (it does not know it).
    beep_ms: float = Field(
        0.0,
        ge=0.0,
        title=Text("Beep Ms", "Độ dài tiếng bíp (ms)"),
        description=Text(
            "Beep length in milliseconds (mode = beep). 0 = the whole gap. A shorter beep is "
            "centred in the gap and the rest of it stays silent; e.g. 250 for a short, soft blip.",
            "Độ dài tiếng bíp, tính bằng mili giây (chế độ = bíp). 0 = cả khoảng trống. Tiếng "
            "bíp ngắn hơn sẽ nằm giữa khoảng trống, phần còn lại im lặng; ví dụ 250 cho một "
            "tiếng bíp ngắn, nhẹ.",
        ),
    )
    strategy: str = Field(
        STRATEGY_AUTO,
        title=Text("Strategy", "Cách cắt"),
        description=Text(
            "How to cut the audio: auto picks by the voice's format, segments is the "
            "built-in WAV splice, sidecar uses the installed audio codec.",
            "Cách cắt âm thanh: auto chọn theo định dạng của giọng, segments là cách ghép WAV "
            "có sẵn, sidecar dùng codec âm thanh đã cài.",
        ),
        enum=[STRATEGY_AUTO, STRATEGY_SEGMENTS, STRATEGY_SIDECAR],
    )


@dataclass(frozen=True)
class MaskedSpeech:
    """A sentence split into the parts that get spoken and the answers that must not be.

    ``segments`` always has exactly one more entry than ``hidden``: the runs of text before,
    between and after the hidden words (either end may be empty when the sentence starts or
    ends on one). Keeping them apart in ONE value object is what makes the leak impossible to
    reintroduce by accident — nothing downstream ever holds a string containing both.
    """

    segments: tuple[str, ...]
    hidden: tuple[str, ...]
    #: What each hole's LENGTH comes from, one per hidden entry. It is the hidden text itself
    #: on every path where that text is the answer — and it is not, on the masked path, where
    #: the hidden text is ``"s______"`` and synthesizing THAT would measure eight underscores
    #: instead of the word they stand for. Defaults to ``hidden``, so the paths that need no
    #: distinction never mention it.
    measures: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        """Enforce the alternating shape and default the measurements to the hidden text.

        Raises:
            ValueError: If ``segments`` is not exactly one longer than ``hidden``, or
                ``measures`` is given and does not match ``hidden`` one for one.
        """
        if len(self.segments) != len(self.hidden) + 1:
            raise ValueError(
                f"a masked sentence needs one more segment than hidden words, got "
                f"{len(self.segments)} and {len(self.hidden)}"
            )
        if not self.measures:
            object.__setattr__(self, "measures", self.hidden)
        elif len(self.measures) != len(self.hidden):
            raise ValueError(
                f"every hidden word needs exactly one measurement, got "
                f"{len(self.measures)} for {len(self.hidden)}"
            )

    @property
    def detection_text(self) -> str:
        """The spoken parts only, for language detection — deliberately NOT the whole sentence.

        Language detection sends this text to an LLM, and the tool's entire purpose is that the
        answer never leaves the note; the surrounding words identify the language perfectly
        well, so the hidden ones are simply never joined in.
        """
        return " ".join(segment for segment in self.segments if segment).strip()


#: A word the ``cloze`` tool has already masked: ANY word token carrying an underscore, such as
#: ``s______``, ``g___`` or the ``_p`` of ``"g___ _p"``. One underscore is enough on purpose —
#: requiring two missed the short tails of a multi-word headword and every three-letter word,
#: and a token with an underscore in it is not prose in the sentences this tool reads. The run
#: is bounded to word characters so the punctuation beside it keeps being spoken.
#:
#: A masked run is a hole whose answer is not in the text at all, which is what keeps a
#: "cloze field feeds cloze-audio field" chain working now that the text tool emits no
#: ``{{cN::…}}`` markers.
MASKED_RUN_RE = re.compile(r"[\w'’\-]*_[\w'’\-]*")


@dataclass(frozen=True)
class _Hole:
    """One stretch of a text that must not be spoken, and what its length comes from.

    ``measure`` is ``None`` when the hidden stretch IS the answer (the marker and word paths),
    and carries the headword when it is not (the masked path, where the text holds only
    ``"s______"``).
    """

    start: int
    end: int
    measure: Optional[str] = None


class ClozeMaskPlanner:
    """Works out which parts of a field value must not be spoken.

    Owns one decision. A value carrying ``{{cN::…}}`` markers is masked at exactly those — it
    is Anki's own markup, written by hand or left by an older note, and it says outright what
    to hide. Anything else is masked at the UNION of two sources: the runs the ``cloze`` tool
    has already masked, and the occurrences of the headword.

    The union is the whole point, and it used to be a priority order. Either source alone
    leaves the answer audible on a sentence the other one covers:

    * only the masked runs: ``ClozeRewriter`` discards an occurrence a tag reads across, so
      ``"He s______, and she sur<b>vived</b> too."`` comes out of the text tool half-masked and
      the surviving half gets spoken;
    * only the headword: a value the text tool has already masked does not contain the word
      any more, so nothing matches and the tool fails — which, on a ``[cloze_audio, ai]``
      chain, hands the field to a tool that reads the sentence out whole.

    Constructed per run from the word, so the (expensive) word-form derivation happens once.
    """

    def __init__(self, word: str) -> None:
        """Build a planner for ``word``.

        Args:
            word: The headword to hide (may be blank, in which case only ``{{cN::…}}`` markers
                can be masked — a masked run needs the word to measure its hole against).
        """
        self._word = word

    def plan(self, value: str) -> Optional[MaskedSpeech]:
        """Split ``value`` into spoken segments and hidden words, or None when nothing matched.

        Args:
            value: The RAW field value — markup and cloze markers included. Never pass a
                stripped copy: :func:`omnia.core.lang.text.strip_markup` unwraps a cloze to its
                answer, which destroys the very positions this needs.

        Returns:
            The split sentence, or ``None`` when there is nothing in it to hide (the caller
            turns that into a hard failure — see the module docstring).
        """
        marked = [
            _Hole(match.start(), match.end()) for match in CLOZE_RE.finditer(value)
        ]
        if marked:
            # MARKER PATH — offsets into the RAW value, because strip_markup unwraps a cloze to
            # its answer and would destroy the very positions this needs.
            return self._split(value, marked, spoken=self._spoken)
        if not self._word:
            return None
        # Both remaining sources are matched on the text that will actually be SPOKEN, where
        # markup has already vanished. That is what lets an occurrence a tag splits still be
        # hidden: the shared matcher deliberately DISCARDS a hit reading across a tag (right
        # for the text `cloze` tool, which must edit the original markup and would otherwise
        # wrap half a word), and here that would leave "She sur<b>vived</b>" unmasked and then
        # speak it, because strip_markup re-joins the pieces. This tool never edits markup, so
        # it can simply look at the stripped text, where the word is whole. See ADR-011.
        speech_probe = self._spoken(value)
        holes = _without_overlaps(
            self._masked_holes(speech_probe) + self._word_holes(speech_probe)
        )
        return self._split(
            speech_probe, holes, spoken=lambda fragment: fragment.strip()
        )

    def _masked_holes(self, text: str) -> list[_Hole]:
        """Holes the ``cloze`` tool already cut, measured against the headword.

        Neighbouring masked tokens separated only by whitespace become ONE hole — but never
        more of them than the headword has words. A two-word headword is masked as ``"g___
        _p"``, which is two tokens for ONE answer, and leaving them apart would cut two gaps of
        a whole phrase each. Merging without the limit has the mirror problem: ``"It was v___
        v___ good."`` is two separate answers, and one merged hole measured against ``"very"``
        runs half as long as the words it replaced, so the sentence resumes early.
        """
        words = max(1, len(self._word.split()))
        holes: list[_Hole] = []
        merged = 0
        for found in MASKED_RUN_RE.finditer(text):
            adjacent = bool(holes) and not text[holes[-1].end : found.start()].strip()
            if adjacent and merged < words:
                holes[-1] = _Hole(holes[-1].start, found.end(), self._word)
                merged += 1
            else:
                holes.append(_Hole(found.start(), found.end(), self._word))
                merged = 1
        return holes

    def _word_holes(self, text: str) -> list[_Hole]:
        """Holes at the headword's own occurrences, measured against what was matched."""
        return [
            _Hole(start, end)
            for start, end, _ in ClozeRewriter(self._word).occurrences(text)
        ]

    @staticmethod
    def _split(
        text: str,
        holes: list[_Hole],
        *,
        spoken: Callable[[str], str],
    ) -> Optional[MaskedSpeech]:
        """Cut ``text`` at ``holes`` into spoken segments, hidden answers and measurements."""
        segments: list[str] = []
        hidden: list[str] = []
        measures: list[str] = []
        cursor = 0
        for hole in holes:
            answer = spoken(text[hole.start : hole.end])
            if not answer:
                continue  # a degenerate "{{c1::}}" hides nothing; leave the text as it is
            segments.append(spoken(text[cursor : hole.start]))
            hidden.append(answer)
            measures.append(hole.measure or answer)
            cursor = hole.end
        if not hidden:
            return None
        segments.append(spoken(text[cursor:]))
        return MaskedSpeech(tuple(segments), tuple(hidden), tuple(measures))

    @staticmethod
    def _spoken(fragment: str) -> str:
        """Return one slice of the raw value as the words a voice would read from it."""
        return strip_markup(fragment, keep_line_breaks=False).strip()


def _without_overlaps(holes: list[_Hole]) -> list[_Hole]:
    """Order ``holes`` by position and drop any that starts inside the one before it.

    The two sources genuinely overlap — a masked run and a headword occurrence can cover the
    same stretch when a sentence carries both — and :meth:`ClozeMaskPlanner._split` walks a
    single cursor forward, so an overlap would cut a negative-length segment and scramble the
    sentence. Earlier wins, which is the masked run: it is the source that knows the answer is
    already gone.
    """
    ordered = sorted(holes, key=lambda hole: (hole.start, hole.end))
    kept: list[_Hole] = []
    for hole in ordered:
        if kept and hole.start < kept[-1].end:
            continue
        kept.append(hole)
    return kept


class SpeechCodec(ABC):
    """Turns a TTS provider's audio bytes into PCM, and the spliced PCM back into a file.

    The splice itself is format-agnostic, so this is the only thing that differs between a WAV
    voice and an MP3 one: one implementation is the stdlib, the other is the ``av`` sidecar.
    """

    #: Extension of the bytes :meth:`encode` returns (what the media file is named with).
    ext: ClassVar[str]

    @abstractmethod
    def decode(self, data: bytes) -> WavClip:
        """Return ``data`` as a 16-bit PCM clip.

        Raises:
            ToolError: If the bytes cannot be turned into PCM. It raises rather than declines because the
                alternative is a later tool speaking the answer.
        """

    @abstractmethod
    def encode(self, clip: WavClip) -> bytes:
        """Return ``clip`` as the bytes of a playable media file.

        Raises:
            ToolError: If the clip cannot be written.
        """


class WavCodec(SpeechCodec):
    """The zero-install codec: the provider already speaks 16-bit PCM (piper, viet-tts)."""

    ext: ClassVar[str] = "wav"

    def decode(self, data: bytes) -> WavClip:
        try:
            return WavClip.from_bytes(data)
        except WavFormatError as exc:
            raise ToolError(
                Text(
                    "cloze_audio cannot cut this voice's audio ({error}). Use a WAV voice "
                    "({wav}), or install the audio runtime in Tools → Omnia → AI → "
                    "Settings → Native runtimes to handle compressed voices.",
                    "cloze_audio không cắt được âm thanh của giọng này ({error}). Hãy dùng "
                    "một giọng WAV ({wav}), hoặc cài runtime âm thanh ở Tools → Omnia → AI → "
                    "Cài đặt → Runtime cục bộ để xử lý giọng nén.",
                ).format(error=exc, wav=_voices_named("wav"))
            ) from exc

    def encode(self, clip: WavClip) -> bytes:
        return clip.to_bytes()


class SidecarCodec(SpeechCodec):
    """The managed-runtime codec: PyAV decodes/encodes out of process (ADR-005).

    Required for every cloud voice, all of which return MP3. Until the runtime is installed the
    field FAILS with the install hint — it must never quietly become plain TTS.
    """

    ext: ClassVar[str] = "mp3"

    def __init__(self, sidecar: AudioSidecar) -> None:
        """Initialise the codec.

        Args:
            sidecar: The runtime wrapper to drive (the tool passes its context's).
        """
        self._sidecar = sidecar

    def decode(self, data: bytes) -> WavClip:
        wav = self._run(lambda: self._sidecar.decode(data), "decode")
        try:
            return WavClip.from_bytes(wav)
        except WavFormatError as exc:
            raise ToolError(
                Text(
                    "the audio runtime returned audio cloze_audio cannot cut ({error}).",
                    "runtime âm thanh trả về âm thanh mà cloze_audio không cắt được ({error}).",
                ).format(error=exc)
            ) from exc

    def encode(self, clip: WavClip) -> bytes:
        return self._run(lambda: self._sidecar.encode(clip.to_bytes()), "encode")

    @staticmethod
    def _run(call: Callable[[], bytes], what: str) -> bytes:
        """Run one sidecar call, turning any provider-level failure into a ``ToolError``."""
        try:
            return call()
        except ProviderError as exc:
            raise ToolError(
                Text(
                    "cloze_audio needs the audio runtime to {what} this voice's audio ({mp3} "
                    "return MP3, which Anki's Python cannot open): {error}",
                    "cloze_audio cần runtime âm thanh để {what} âm thanh của giọng này ({mp3} "
                    "trả về MP3, thứ mà Python của Anki không mở được): {error}",
                ).format(what=what, mp3=_voices_named("mp3"), error=exc)
            ) from exc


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


@register_tool("cloze_audio")
class ClozeAudioTool(Tool):
    """Speaks a sentence with the answer replaced by silence or a beep — never aloud.

    One class-level rule carries that guarantee, and it is absolute: **it never returns**
    :class:`~omnia.plugins.smart_notes.engine.tools.base.NotApplicable`. Declining hands the
    field to a tool that speaks whatever the RULE's prompt refs hold — not this tool's
    ``source_field`` — so no local check can prove a decline is harmless. Every inability to
    produce raises :class:`~omnia.plugins.smart_notes.engine.tools.base.ToolError` instead.

    What that guarantee does NOT cover is a LATER tool: a failure falls through like any other
    (see the module docstring), so a chain that puts another tts tool after this one will have
    that tool speak the answer. Configuring the chain is the user's call, not this class's.
    """

    name: ClassVar[str] = "cloze_audio"
    label: ClassVar[str] = Text("Cloze audio", "Cloze âm thanh")
    description: ClassVar[str] = Text(
        "Speak a sentence with the cloze answer replaced by silence or a beep. It fails "
        "rather than speak the answer — so put no other tts tool after it on this field.",
        "Đọc một câu với đáp án cloze được thay bằng khoảng lặng hoặc tiếng bíp. Thà báo lỗi "
        "chứ không đọc ra đáp án — nên đừng đặt công cụ tts nào khác sau nó trên field này.",
    )
    kinds: ClassVar[frozenset[str]] = frozenset({"tts"})
    # It calls TTS, never an LLM: the text is the note's own, so there is nothing to think up.
    deterministic: ClassVar[bool] = True
    # ...but it DOES synthesize, with the row's voice — it speaks the sentence and the word it
    # masks. Deterministic and provider-using at once, which is why they are two flags.
    uses_provider: ClassVar[bool] = True
    # `source_field` only, deliberately — NOT `word_field`, which `cloze` does require.
    #
    # A required param becomes a HARD prerequisite (`tool_referenced_fields` →
    # `rule_prerequisites`), and a blank hard prerequisite BLOCKS the field. `word_field` is
    # read on every path but the `{{cN::…}}` markers, so requiring it would block generation on
    # every marker note where it happens to be empty — and a blocked field is a worse report
    # than a failed one, because it never runs at all.
    #
    # Nothing is risked by leaving it optional: a blank or wrong `word_field` cannot make this
    # tool speak the answer. With no marker and no match, `plan` returns None and `run` raises
    # — a failed field, not a spoken one. `source_field` is different: it decides what is read
    # at all, so a wrong guess there is worth refusing in the picker.
    required_params: ClassVar[frozenset[str]] = frozenset({"source_field"})
    params_model: ClassVar[Optional[type[BaseModel]]] = ClozeAudioParams

    @classmethod
    def reads_prompt(cls, params: Mapping[str, object]) -> bool:
        """Only when ``source_field`` is blank, where the prompt is how the source is found.

        With the param set this tool speaks the field that param names — it uses a provider (it
        synthesizes) and never reads the prompt, which is exactly why "does it read the prompt?"
        cannot be answered with ``uses_provider``. A row like "Definition (cloze audio)" left
        with a stale prompt otherwise inherits a HARD edge onto whatever that prompt happens to
        mention, and blocks on every note where that field is empty.
        """
        return not str(params.get("source_field", "") or "").strip()

    @classmethod
    def referenced_fields(cls, params: Mapping[str, object]) -> list[str]:
        """Return the fields the params NAME, so they become real dependency edges.

        Only the explicitly configured names: the defaults resolve to the rule's own prompt
        refs (already prerequisites) or to the note type's base field (always present).
        """
        names = [
            str(params.get("source_field", "") or "").strip(),
            str(params.get("word_field", "") or "").strip(),
        ]
        return [name for name in names if name]

    @classmethod
    def availability(cls, ctx: ToolContext) -> str | None:
        """Name what a voice on THIS machine might still need — advice, never a gate.

        The tool is fully usable with nothing installed: any WAV voice splices with the stdlib,
        no codec runtime involved. Only an MP3 voice needs that runtime, and which voice a FIELD
        uses is a per-row setting this classmethod cannot see — so a global "no" would be wrong
        in both directions. The picker renders this next to the tool without disabling it (see
        :meth:`Tool.availability`).

        Piper is NOT the free case it once looked like: its weights are no longer packaged (they
        download on first use) and its native runtime is opt-in, so a piper WAV needs both. That
        is the provider's own error to raise at synthesis time, not a gate here.
        """
        if ctx.audio.is_installed():
            return None
        return t(
            "WAV voices ({wav}) work as-is; MP3 voices ({mp3}) need the audio runtime — "
            "install it in Tools → Omnia → AI → Settings → Native runtimes",
            "Giọng WAV ({wav}) dùng được ngay; giọng MP3 ({mp3}) cần runtime âm thanh — cài "
            "nó ở Tools → Omnia → AI → Cài đặt → Runtime cục bộ",
            wav=_voices_named("wav"),
            mp3=_voices_named("mp3"),
        )

    @classmethod
    def parse_params(cls, params: Mapping[str, object]) -> dict[str, object]:
        """Validate the stored params, raising rather than letting the default swallow it.

        The pipeline calls this INSIDE the attempt guard but BEFORE :meth:`run`, so the base
        implementation's "an unparsable params dict is one failed attempt, carry on" would walk
        straight past this tool's whole reason to exist: ``[cloze_audio, ai]`` with a
        ``beep_hz`` of ``"auto"`` — a value a newer release could give the key (ADR-010), or a
        hand-edited blob, or the picker's own ``Number("1e999")`` → ``Infinity`` → ``null`` —
        would fall through to ``ai``, which speaks the sentence with the answer in it.

        Raises:
            ToolError: If the params do not satisfy :class:`ClozeAudioParams`.
        """
        try:
            return super().parse_params(params)
        except ValidationError as exc:
            raise ToolError(
                Text(
                    "cloze_audio cannot read its own settings ({error}), so it cannot know "
                    "how to hide the answer, so it produced nothing. Fix the tool's options on "
                    "this field — and note that any tts tool AFTER it in the chain will now "
                    "speak this field.",
                    "cloze_audio không đọc được thiết lập của chính nó ({error}), nên không "
                    "biết cách ẩn đáp án, vì vậy nó không tạo ra gì. Hãy sửa tùy chọn của công "
                    "cụ trên field này — và lưu ý rằng mọi công cụ tts đặt SAU nó trong chuỗi "
                    "giờ sẽ đọc field này.",
                ).format(error=exc)
            ) from exc

    def run(self, request: ToolRequest, ctx: ToolContext) -> ToolOutcome:
        """Speak this rule's sentence with its answer masked, or fail the field.

        It never declines. EVERY failure — a source with nothing speakable in it, no cloze span
        and no word match, an unconfigured voice, audio that cannot be cut, the missing codec
        runtime — raises
        :class:`~omnia.plugins.smart_notes.engine.tools.base.ToolError` rather than declining,
        so the trace always names what went wrong. It does NOT stop the chain: by project rule
        a failure falls through to the next tool, so a tts tool ordered after this one will
        speak the field, answer included. This tool's guarantee is narrower and absolute —
        *it* never speaks the answer.

        Raises:
            ToolError: When the answer cannot be masked.
        """
        rule = request.rule
        params = request.params
        source_field = str(params.get("source_field", "") or "").strip() or (
            default_source_field(rule)
        )
        word_field = str(params.get("word_field", "") or "").strip() or (
            default_word_field(rule)
        )
        source = field_value(request.fields, source_field)
        if not strip_markup(source).strip():
            # NOT a decline. "There is no sentence here, so there is nothing to leak" reasons
            # about the wrong field: the next tool speaks the RULE's prompt refs, and a source
            # holding only "&nbsp;" while a Hint ref holds "The cat {{c1::sat}} down." is both
            # unspeakable HERE and a leak THERE.
            raise ToolError(
                Text(
                    "cloze_audio has nothing to speak in {field}, so it produced nothing. It "
                    "never speaks a field it cannot mask; a tts tool after it in the chain "
                    "would speak this field's other sources, answers included.",
                    "cloze_audio không có gì để đọc trong {field}, nên không tạo ra gì. Nó "
                    "không bao giờ đọc một field mà nó không ẩn được đáp án; một công cụ tts "
                    "sau nó trong chuỗi sẽ đọc các nguồn khác của field này, kể cả đáp án.",
                ).format(field=source_field or "the source field")
            )
        word = strip_markup(
            field_value(request.fields, word_field), keep_line_breaks=False
        ).strip()
        speech = ClozeMaskPlanner(word).plan(source)
        if speech is None:
            raise ToolError(
                Text(
                    "cloze_audio found nothing to hide in {field}: no {{{{c1::…}}}} marker, "
                    "no ______ run left by the cloze tool, and {word} does not occur in it. "
                    "It produced nothing rather than speak the sentence with the answer in "
                    "it; a tts tool after it in the chain would speak it.",
                    "cloze_audio không tìm thấy gì để ẩn trong {field}: không có dấu "
                    "{{{{c1::…}}}}, không có đoạn ______ do công cụ cloze để lại, và {word} "
                    "không có trong đó. Nó thà không tạo ra gì còn hơn đọc câu kèm đáp án; một "
                    "công cụ tts sau nó trong chuỗi sẽ đọc câu đó.",
                ).format(field=repr(source_field), word=repr(word))
                if word
                else Text(
                    "cloze_audio found nothing to hide in {field}: no {{{{c1::…}}}} marker, "
                    "no ______ run left by the cloze tool, and {word_field} is empty, so there "
                    "is no word to look for — set it, since even an already-masked run needs "
                    "the answer to measure its gap against. It produced nothing rather than "
                    "speak the sentence with the answer in it; a tts tool after it in the "
                    "chain would speak it.",
                    "cloze_audio không tìm thấy gì để ẩn trong {field}: không có dấu "
                    "{{{{c1::…}}}}, không có đoạn ______ do công cụ cloze để lại, và "
                    "{word_field} trống, nên không có từ nào để tìm — hãy đặt nó, vì ngay cả "
                    "đoạn đã được ẩn cũng cần đáp án để đo khoảng trống. Nó thà không tạo ra "
                    "gì còn hơn đọc câu kèm đáp án; một công cụ tts sau nó trong chuỗi sẽ "
                    "đọc câu đó.",
                ).format(
                    field=repr(source_field), word_field=word_field or "word_field"
                )
            )
        # PAST THIS LINE THERE IS AN ANSWER TO PROTECT, so every remaining failure RAISES —
        # including ones raised by code this tool merely calls (an unconfigured Auto-detect
        # voice, say, which is an ordinary ProviderError and would otherwise fall through to a
        # tool that speaks the sentence). Guarding the phase rather than each call is what makes
        # the guarantee hold for code added here later.
        try:
            return self._produce(speech, request, ctx)
        except ToolError:
            raise
        except Exception as exc:
            raise ToolError(
                Text(
                    "cloze_audio could not mask the answer in {field} ({error}), so it "
                    "produced nothing. A tts tool after it in the chain would speak this field.",
                    "cloze_audio không ẩn được đáp án trong {field} ({error}), nên không tạo ra "
                    "gì. Một công cụ tts sau nó trong chuỗi sẽ đọc field này.",
                ).format(field=repr(source_field), error=exc)
            ) from exc

    def _produce(
        self, speech: MaskedSpeech, request: ToolRequest, ctx: ToolContext
    ) -> ToolOutcome:
        """Resolve the voice, pick the codec, and build the masked clip."""
        params = request.params
        voice = ResolvedVoice.for_rule(
            ctx.providers, ctx.detector, request.rule, speech.detection_text
        )
        codec = self._codec(
            str(params.get("strategy", "") or ""), voice.audio_ext, ctx.audio
        )
        data = MaskedAudioBuilder(
            voice,
            codec,
            mode=str(params.get("mode", MODE_SILENCE) or MODE_SILENCE),
            beep_hz=int(params.get("beep_hz", 1000) or 1000),
            beep_gain_db=float(params.get("beep_gain_db", -3.0)),
            beep_ms=float(params.get("beep_ms", 0.0) or 0.0),
        ).build(speech)
        return Produced(GenerationResult("tts", data=data, ext=codec.ext))

    @staticmethod
    def _codec(strategy: str, audio_ext: str, audio: AudioSidecar) -> SpeechCodec:
        """Pick the codec for a voice that returns ``audio_ext``.

        ``auto`` (the default, and what an unrecognised value degrades to per ADR-010) uses the
        stdlib for a WAV voice and the sidecar for anything else; the explicit values let a user
        force one — ``segments`` to keep a run install-free, ``sidecar`` to route WAV through
        PyAV as well.

        Args:
            strategy: The field's ``strategy`` param.
            audio_ext: The format the resolved voice returns.
            audio: The context's codec runtime, handed to the sidecar codec.
        """
        if strategy == STRATEGY_SEGMENTS:
            return WavCodec()
        if strategy == STRATEGY_SIDECAR:
            return SidecarCodec(audio)
        return WavCodec() if audio_ext == WavCodec.ext else SidecarCodec(audio)
