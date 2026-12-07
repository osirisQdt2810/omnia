"""The ``cloze_audio`` tool: speak a sentence with the answer replaced by silence or a beep.

A listening-cloze card is a sentence you hear with a hole in it. Plain TTS cannot make one: it
speaks whatever text it is given, so pointing a TTS field at a sentence produces audio that
**reads the answer out loud**. This tool exists to close that hole, and its whole design follows
from one rule:

    **The answer is never spoken. Ever.**

Three consequences, each visible in this package:

1. **This tool never DECLINES — it either masks or fails.** Other tools that cannot do their
   job return :class:`~omnia.plugins.intelligence.smart_notes.engine.tools.base.NotApplicable`, which is a
   silent, expected fall-through. Here there is no such thing: every way of not producing
   raises :class:`~omnia.plugins.intelligence.smart_notes.engine.tools.base.ToolError`, including the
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
   :class:`~omnia.plugins.intelligence.smart_notes.toolbox.cloze.ClozeRewriter`, the same matcher
   that tool uses. Either source alone leaves the answer audible on a sentence the other covers:
   the text tool skips an occurrence a tag reads across, so its output can arrive half-masked with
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

Splicing is 16-bit PCM surgery (:mod:`omnia.core.intelligence.speech.audio.wav`), which covers the WAV providers
(piper, viet-tts) with nothing to install. Cloud voices return MP3, which the stdlib cannot
open, so those go through the ``audio`` native runtime
(:class:`~omnia.core.system.native_runtimes.audio_codec.transcoder.AudioCodecRuntime`) — and while that runtime is not installed the
field fails with an actionable message rather than falling through to a voice that would read
the answer.

Pure logic — no ``aqt``/``anki`` imports.

- tool: :class:`ClozeAudioTool`, registered as cloze_audio.
- params: :class:`ClozeAudioParams` and the mask modes and splicing strategies.
- masking: :class:`ClozeMaskPlanner` and the :class:`MaskedSpeech` it plans.
- audio_builder: :class:`MaskedAudioBuilder`, the clip spliced around a measured gap.
- speech_codecs: :class:`SpeechCodec` and its WAV and audio-runtime implementations.

Modules:

- ``audio_builder``: The masked clip built: the sentence spoken around a gap measured to the
  hidden word (:class:`MaskedAudioBuilder`).
- ``speech_codecs``: How spoken audio is opened and saved for splicing: WAV in-process, anything else
  via the audio runtime.
- ``masking``: What to hide in a sentence, and what to speak around it
  (:class:`ClozeMaskPlanner`).
- ``params``: What a cloze_audio step is configured with (:class:`ClozeAudioParams`), and its
  choices.
- ``tool``: The cloze_audio tool itself (:class:`ClozeAudioTool`): params in, a masked clip out,
  or a failure.
"""

from omnia.plugins.intelligence.smart_notes.toolbox.cloze_audio.audio_builder import (
    MaskedAudioBuilder,
)
from omnia.plugins.intelligence.smart_notes.toolbox.cloze_audio.masking import (
    MASKED_RUN_RE,
    ClozeMaskPlanner,
    MaskedSpeech,
)
from omnia.plugins.intelligence.smart_notes.toolbox.cloze_audio.params import (
    MODE_BEEP,
    MODE_SILENCE,
    STRATEGY_AUTO,
    STRATEGY_SEGMENTS,
    STRATEGY_SIDECAR,
    ClozeAudioParams,
)
from omnia.plugins.intelligence.smart_notes.toolbox.cloze_audio.speech_codecs import (
    SidecarCodec,
    SpeechCodec,
    WavCodec,
)
from omnia.plugins.intelligence.smart_notes.toolbox.cloze_audio.tool import (
    ClozeAudioTool,
)

__all__ = [
    "MASKED_RUN_RE",
    "MODE_BEEP",
    "MODE_SILENCE",
    "STRATEGY_AUTO",
    "STRATEGY_SEGMENTS",
    "STRATEGY_SIDECAR",
    "ClozeAudioParams",
    "ClozeAudioTool",
    "ClozeMaskPlanner",
    "MaskedAudioBuilder",
    "MaskedSpeech",
    "SidecarCodec",
    "SpeechCodec",
    "WavCodec",
]
