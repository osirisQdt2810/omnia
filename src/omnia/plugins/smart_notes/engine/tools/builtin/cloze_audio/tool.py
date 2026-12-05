"""The cloze_audio tool itself (:class:`ClozeAudioTool`): params in, a masked clip out, or a failure.

See the package docstring for the rule it is built on: the answer is never spoken.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, ClassVar, Optional

from pydantic import BaseModel, ValidationError

from omnia.core.audio.sidecar import AudioSidecar
from omnia.core.i18n import Text, t
from omnia.core.lang.text import strip_markup
from omnia.plugins.smart_notes.engine.generators import GenerationResult, ResolvedVoice
from omnia.plugins.smart_notes.engine.tools.base import (
    Produced,
    Tool,
    ToolError,
    ToolOutcome,
)
from omnia.plugins.smart_notes.engine.tools.builtin.cloze import (
    default_source_field,
    default_word_field,
    field_value,
)
from omnia.plugins.smart_notes.engine.tools.builtin.cloze_audio.audio_builder import (
    MaskedAudioBuilder,
)
from omnia.plugins.smart_notes.engine.tools.builtin.cloze_audio.codecs import (
    SidecarCodec,
    SpeechCodec,
    WavCodec,
)
from omnia.plugins.smart_notes.engine.tools.builtin.cloze_audio.masking import (
    ClozeMaskPlanner,
    MaskedSpeech,
)
from omnia.plugins.smart_notes.engine.tools.builtin.cloze_audio.params import (
    MODE_SILENCE,
    STRATEGY_SEGMENTS,
    STRATEGY_SIDECAR,
    ClozeAudioParams,
    voices_named,
)
from omnia.plugins.smart_notes.engine.tools.registry import register_tool

if TYPE_CHECKING:
    from collections.abc import Mapping

    from omnia.plugins.smart_notes.engine.tools.base import ToolContext, ToolRequest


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
            wav=voices_named("wav"),
            mp3=voices_named("mp3"),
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
