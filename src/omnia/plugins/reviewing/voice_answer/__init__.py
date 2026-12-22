"""Voice Answer: say the answer instead of typing it.

A shortcut (default Ctrl+Shift+R) or the 🎤 button (in Anki's bottom bar after Edit, through
``ctx.bar``) records with Anki's own recorder; the recording is transcribed off the main thread by
a speech-to-text provider (``core/intelligence/providers/stt`` — a cloud model or one of the
learner's own endpoints, chosen once); then:

* **a typing card** (``{{type:…}}``): the transcript goes into the answer box and the card is
  answered as Enter would — Answer Grading measures it exactly as if it had been typed, and
  Voice Answer checks the same take against the card's key phrases;
* **a speaking card**: the answer side shows what was said next to the model answer, with a
  check of the key phrases it covered (:mod:`.matching.coverage`, offline), optionally a
  meaning check (:mod:`.matching.semantic`, the hub's sentence-vectors model) and AI feedback
  (:mod:`.matching.llm_feedback`, the Smart Notes LLM).

Every per-card setting (its fields, the recording, the checks, the grading, the spoken score) may
differ per note type and per card of it (Note types / cards; ADR-090, ADR-098; card > note type >
global), and a note type or card switched off there is not answered (it keeps its settings).

In **Auto mode** (hands-free) nothing is pressed: on the note types it applies to, the
question's own audio is waited for (the signals Auto Flip waits on, and the shared HTML5 media
watcher), the microphone is opened, and the turn ends after a pause; nothing said in time is an
empty answer. Auto Flip's question timer is held meanwhile, through the capability it publishes
(ADR-019).

On the **answer side** the card moves on by voice (:mod:`.listening.answer_side`, ADR-106): by
itself after a right answer, once the answer is said again after a wrong one, or on "done", as
the card's switches say: exactly as Enter, so a measured spoken grade still replaces Good by
the grading order. Never a grade, a result or a kept take; it waits for the back's own audio,
and pauses while the Pronunciation check is open.

After a spoken answer, the answer side offers a **Pronunciation check**
(:mod:`.feedback.pronunciation`): the take replayed, heard word by word with the model's
confidence, lined up against the expected answer, re-checked by a bigger model, and the "is it
me or the model?" probe. Its button sits in the card under what was heard; the 🗣 in the bottom
bar (Voice Answer's second bar button) and a shortcut open it from anywhere. Diagnostic only: it
never touches a grade. Both hear the take with a prompt naming the expected answer (on by
default: :mod:`.listening.recognition`; the check's own "Hint the expected answer" in its
window).

Grading stays the learner's unless they switch on "Grade spoken answers": then the spoken score
(:mod:`.matching.score`: key-phrase correctness × speed × (1 − hesitation) × (1 −
self-correction)) is a MEASURED ease (ADR-023, ADR-095) on every card it heard an
answer on, described for Grading Status (ADR-028) with its breakdown; the grading order decides
against Answer Grading (ADR-094).

The template contract (ADR-026): on the answer side ``window.omniaVoice`` holds the result and
an ``omnia:voice`` event (cancelable) carries it; a template that draws it itself calls
``preventDefault()`` and Omnia's panel is not drawn. Its keys are append-only.

It follows one take: :mod:`.listening` (the record → transcribe → deliver controller, its
hands-free turns, whose voice activity detector and turn listener are the speech input seam's,
``core/intelligence/speech/listening``, the question-audio gate, the transcript typed into the
card, and in ``listening.recognition`` the prompt the speech model is sent), :mod:`.matching`
(pure: the model answer, the three check tiers and the pluggable answer-matching strategies, the
coverage grade), :mod:`.feedback` (what the learner is told about the take, the pronunciation
check, and the spoken practice it lends another feature while on), ``listening.lent`` (one answer
at a time heard for a feature that asks a card's question itself: the core ``SpokenAnswers`` seam's
provider, ADR-124), :mod:`.panel` (the card scripts and the 🎤 button), :mod:`.reviewer` (the
reviewer bridge over ``anki_compat``, the record key), :mod:`.config` (the settings model;
:mod:`.cards` one card's), ``gui/reviewing/voice_answer/web`` (the script and stylesheet). This
module is the plugin and nothing else; ``MicRecorder`` and ``LiveMicInput`` are bound here because
tests replace them on this module.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import replace
from typing import Any, Optional, cast

from omnia.core.components import services
from omnia.core.components.config.fields import ConfigField
from omnia.core.components.config.note_types import (
    NoteTypeOverrides,
    NoteTypeSettings,
)
from omnia.core.components.logs import get_logger
from omnia.core.intelligence.providers.presets import AIChoice, AINeed
from omnia.core.intelligence.speech.audio.live_input import LiveMicInput
from omnia.core.intelligence.speech.audio.recorder import MicRecorder
from omnia.core.intelligence.speech.listening import TurnListener
from omnia.core.language import i18n
from omnia.core.language.i18n import Text, tr
from omnia.core.plugin import FeaturePlugin, FeatureTarget, PluginContext
from omnia.core.registry import register
from omnia.core.reviewer.answer_events import QuestionAskers
from omnia.core.reviewer.bottom_bar import BarButton
from omnia.core.reviewer.ease_pipeline import (
    AdjustedScore,
    EasePipeline,
    GraderStatus,
    GradeSource,
)
from omnia.core.reviewer.media_watch import MEDIA_BUSY, MEDIA_IDLE, MediaWatch
from omnia.core.reviewer.web_injector import WebAsset
from omnia.core.system import anki_compat
from omnia.plugins.reviewing.voice_answer.cards.scoring_form import ScoringFormNotes
from omnia.plugins.reviewing.voice_answer.config import VoiceAnswerSettings
from omnia.plugins.reviewing.voice_answer.feedback.check_options import (
    StoredCheckOptions,
)
from omnia.plugins.reviewing.voice_answer.feedback.practice import (
    CAPABILITY as PRACTICE,
)
from omnia.plugins.reviewing.voice_answer.feedback.practice import (
    SpokenPractice,
)
from omnia.plugins.reviewing.voice_answer.feedback.pronunciation import (
    PronunciationCheck,
)
from omnia.plugins.reviewing.voice_answer.feedback.verdict import (
    VerdictAnnouncer,
    VerdictClips,
)
from omnia.plugins.reviewing.voice_answer.listening.answer_side.listener import (
    BackListener,
)
from omnia.plugins.reviewing.voice_answer.listening.answer_side.plan import BackPlan
from omnia.plugins.reviewing.voice_answer.listening.audio_gate import (
    QuestionAudioGate,
)
from omnia.plugins.reviewing.voice_answer.listening.hands_free import (
    HandsFreeController,
)
from omnia.plugins.reviewing.voice_answer.listening.lent import LentAnswers
from omnia.plugins.reviewing.voice_answer.listening.recognition import (
    HintAids,
    HintAvailability,
)
from omnia.plugins.reviewing.voice_answer.listening.recognition.fields import (
    WHICH_MODELS_ANCHOR,
)
from omnia.plugins.reviewing.voice_answer.matching.answer_source import (
    AUTO,
    ModelAnswerResolver,
)
from omnia.plugins.reviewing.voice_answer.matching.checker import AnswerChecker
from omnia.plugins.reviewing.voice_answer.matching.grading import CoverageGrader
from omnia.plugins.reviewing.voice_answer.panel import (
    DEFAULT_CORNER,
    BarRecordButton,
    CardRecordButton,
    CheckBarButton,
    PronunciationView,
    RecordButton,
    VoiceView,
)
from omnia.plugins.reviewing.voice_answer.panel.pronunciation_view import (
    CSS as PRONUNCIATION_CSS,
)
from omnia.plugins.reviewing.voice_answer.panel.view import CSS, IDLE
from omnia.plugins.reviewing.voice_answer.reviewer.bridge import ReviewerBridge
from omnia.plugins.reviewing.voice_answer.reviewer.keys import (
    ReviewerKey,
    ReviewerKeys,
)
from omnia.plugins.reviewing.voice_answer.reviewer.microphone import MicrophoneChoice

logger = get_logger("voice_answer")

#: Its place in the grading order (ADR-094), after Answer Grading (100) and before Overdue Guard
#: (200), which weighs the grade by its source; the learner may move it in Grading Status.
_PRIORITY = 105
#: Settings kept on the model but never offered on the form: the speech settings from before
#: presets (read as the first speech-to-text choice, :meth:`VoiceAnswerPlugin.legacy_ai_choices`),
#: the switch Bias recognition replaced (read as its level),
#: and the Pronunciation check's own picks: its
#: width (set by dragging it), its last re-check model, its hint, what it listens to and its
#: sounds model (each made in its window; a check-only setting lives there, never here).
_OFF_FORM_FIELDS = (
    "speech_provider",
    "local_model",
    "bias_recognition",
    "check_panel_width",
    "check_provider",
    "check_model",
    "check_mode",
    "check_hint",
    "check_listens_to",
    "sounds_provider",
    "sounds_mode",
    "sounds_model",
)
#: What the Assistant is told of a note type's or a card's own settings: picked, never typed.
_DESCRIBED = (
    "answer_fields",
    "key_phrases_field",
    "stem",
    "language",
    "mode",
    "hint_strength",
    "grade_from_coverage",
)
#: Its place in the bottom bar: first after Edit, before Grading Status' ⚖ (20) (ADR-038).
_BAR_ORDER = 10
#: Its line on the settings overview (``status_summary``).
_SUMMARY_RECORD = Text("Record with {keys}", "Ghi âm bằng {keys}")
_SUMMARY_NO_RECORD = Text("No record shortcut", "Chưa có phím ghi âm")
_SUMMARY_GRADES = Text("grades what you said", "chấm những gì bạn nói")
_SUMMARY_HANDS_FREE = Text("hands-free", "rảnh tay")


@register("voice_answer")
class VoiceAnswerPlugin(FeaturePlugin):
    """Answers a card by voice: transcribed into the typing box, or checked on the back."""

    name = "Voice Answer"
    description = Text(
        "Say your answer instead of typing it: it is transcribed into the typing box, or "
        "shown on the back with the key phrases you covered.",
        "Nói câu trả lời thay vì gõ: lời bạn được chép vào ô gõ đáp án, hoặc hiện ở mặt sau "
        "cùng các cụm từ khóa bạn đã nói tới.",
    )
    group = "Reviewing"
    tooltip = Text(
        "**What it is**\n"
        "- Answer a card out loud. Press Ctrl+Shift+R (or the 🎤 button after Edit, in "
        "Anki's bottom bar), speak, press again.\n"
        "- Speech is recognised by the speech-recognition model you pick: a cloud one "
        "(OpenAI, Groq) or one of your own endpoints, such as omnia-infer on this "
        "computer.\n"
        "\n"
        "**What it does on your cards**\n"
        "- A card with a typing box: your words go into the box and the card is answered, "
        "so Answer Grading grades it as if you had typed.\n"
        "- A speaking card: the back shows what you said, and which key phrases you "
        "covered ✓ or missed ✗.\n"
        "- Optional: a meaning check that counts paraphrases, and AI feedback with one "
        "tip.\n"
        "- Your own key press grades the card, unless you turn on Grade spoken answers: "
        "then your key phrases (or, without them, how closely you said a short answer) set "
        "the grade, on any card.\n"
        "\n"
        "**Example**\n"
        "- Key phrases “pay off || in the long run”. You say “it will pay off over "
        "time”: pay off ✓, in the long run ✗ (✓ with the meaning check on).\n"
        "\n"
        "**Tips**\n"
        "- Set a note type's or one card's own fields and settings with Note types / cards, "
        "beside Guide: for example the Key phrases field, or switch off (its On/Off icon) "
        "the cards you do not answer aloud.\n"
        "- Pick a speech-recognition model once: AI → Settings → Speech (a "
        "cloud key or your own endpoint in 🔑 Keys), or this pane's Model.\n"
        "- Meaning check: pick its Sentence embedding model under its switch.\n"
        "- Mode → Auto (hands-free): it listens by itself once the question's audio ends, "
        "and stops when you pause. No headphones needed.\n"
        "- On a quiz card, say the option's number, letter or words, or the order (“three, "
        "one, two”): it is picked or tapped as if by hand.\n"
        "- In Manual mode Auto Flip's timer keeps running while you speak: pause it with "
        "Ctrl+J or give it a longer delay. In Auto mode it waits for your answer.",
        "**Đây là gì**\n"
        "- Trả lời thẻ bằng giọng nói. Nhấn Ctrl+Shift+R (hoặc nút 🎤 sau nút Edit, ở thanh "
        "dưới cùng của Anki), nói, rồi nhấn lại.\n"
        "- Giọng nói được nhận dạng bằng model nhận dạng giọng nói bạn chọn: model trên "
        "mạng (OpenAI, Groq) hoặc một endpoint của riêng bạn, như omnia-infer trên máy tính "
        "này.\n"
        "\n"
        "**Tác dụng trên thẻ của bạn**\n"
        "- Thẻ có ô gõ đáp án: lời bạn được điền vào ô và thẻ được trả lời, nên Answer "
        "Grading chấm nó như thể bạn đã gõ.\n"
        "- Thẻ nói: mặt sau hiện những gì bạn đã nói, và cụm từ khóa nào bạn đã nói tới ✓ "
        "hay bỏ sót ✗.\n"
        "- Tùy chọn: kiểm tra nghĩa để tính cả cách nói khác, và nhận xét từ AI kèm một "
        "mẹo.\n"
        "- Nút bạn nhấn chấm điểm thẻ, trừ khi bạn bật Chấm câu trả lời nói: khi đó các cụm từ "
        "khóa (hoặc, nếu không có, mức bạn nói khớp một đáp án ngắn) quyết định điểm, ở mọi "
        "thẻ.\n"
        "\n"
        "**Ví dụ**\n"
        "- Cụm từ khóa “pay off || in the long run”. Bạn nói “it will pay off over time”: "
        "pay off ✓, in the long run ✗ (✓ khi bật kiểm tra nghĩa).\n"
        "\n"
        "**Mẹo**\n"
        "- Đặt field và cài đặt riêng của một note type hoặc một thẻ bằng Note type / thẻ, "
        "cạnh Hướng dẫn: ví dụ Field cụm từ khóa, hoặc tắt (biểu tượng Bật/Tắt) những thẻ bạn "
        "không trả lời thành tiếng.\n"
        "- Chọn model nhận dạng giọng nói một lần: AI → Cài đặt → Giọng nói (một "
        "key trên mạng hoặc endpoint của bạn trong 🔑 Key), hoặc mục Model của trang này.\n"
        "- Kiểm tra nghĩa: chọn model nhúng câu (sentence embedding) dưới công tắc của nó.\n"
        "- Chế độ → Tự động (rảnh tay): tự nghe khi audio của câu hỏi phát xong, và dừng "
        "khi bạn ngừng nói. Không cần tai nghe.\n"
        "- Ở thẻ kiểm tra, hãy nói số, chữ cái hoặc nội dung của lựa chọn, hoặc thứ tự (“ba, "
        "một, hai”): nó được chọn hoặc bấm như khi làm bằng tay.\n"
        "- Ở chế độ Thủ công, đồng hồ của Auto Flip vẫn chạy khi bạn nói: tạm dừng nó bằng "
        "Ctrl+J hoặc cho nó khoảng chờ dài hơn. Ở chế độ Tự động nó chờ bạn trả lời.",
    )
    usage = Text(
        "Pick a speech-recognition model in AI → Settings → Speech, then press "
        "Ctrl+Shift+R, speak, and press it again.",
        "Chọn model nhận dạng giọng nói trong AI → Cài đặt → Giọng nói, rồi nhấn "
        "Ctrl+Shift+R, nói, và nhấn lần nữa.",
    )
    guide = "voice-answer"
    order = 45
    config_model = VoiceAnswerSettings
    former_scope_switch = "answer_by_voice"  # its old per-scope on/off setting
    # Chosen on its form beside what uses each (ADR-034): speech first in Recognition;
    # text and sentence embedding as the dependent rows of the switches that use them.
    ai_needs = (
        AINeed(
            "stt",
            Text(
                "Turns your spoken answer into text.",
                "Chuyển câu trả lời bạn nói thành chữ.",
            ),
            before="hint_strength",
        ),
        AINeed(
            "text",
            Text("Writes the AI feedback.", "Viết nhận xét của AI."),
            requires="llm_feedback",
        ),
        AINeed(
            "embeddings",
            Text("Checks your answer by meaning.", "Kiểm tra câu trả lời theo nghĩa."),
            requires="semantic_check",
        ),
    )

    def __init__(self) -> None:
        self._controller: Optional[HandsFreeController] = None
        self._done: Optional[BackListener] = None
        # The spoken verdict, while any note type or card says it.
        self._verdict: Optional[VerdictAnnouncer] = None
        self._check: Optional[PronunciationCheck] = None
        self._practice: Optional[SpokenPractice] = None
        # One answer at a time lent to a feature that asks a card itself (ADR-124).
        self._lent: Optional[LentAnswers] = None
        self._settings = VoiceAnswerSettings()
        self._bridge = ReviewerBridge()
        self._scoped = NoteTypeSettings(VoiceAnswerSettings, {})
        # Whether any note type or card grades from what was said (the transformer is on).
        self._grading = False
        # The ease pipeline while enabled: it adjusts a spoken score for the showing.
        self._ease: Optional[EasePipeline] = None
        # Who asks a card's question itself (a card claimed there is not graded here).
        self._askers: Optional[QuestionAskers] = None
        self._keys = ReviewerKeys()
        self._gate = QuestionAudioGate()
        self._hooks: list[tuple[str, Callable[..., Any]]] = []
        # This computer's microphone, read at each recording and listen.
        self._microphone = MicrophoneChoice(self._bridge, self.id, self.guide)

    @classmethod
    def legacy_ai_choices(
        cls, section: Mapping[str, Any], active: Mapping[str, str]
    ) -> dict[str, AIChoice]:
        """Its ``speech_provider`` / ``local_model`` from before presets, as the stt choice.

        The same table every recording used to apply: the provider set here, else this
        machine's; the local size only when that provider is the local engine. Nothing set — or
        only a size the machine's own cloud provider would never use — is no choice at all.
        """
        provider = str(section.get("speech_provider") or "").strip()
        resolved = provider or str(active.get("stt", ""))
        size = str(section.get("local_model") or "").strip()
        # "faster_whisper" (deleted, §5.1): the local engine's stored name, kept here as a
        # literal since nothing imports the constant anymore (ADR-010: still a valid pin).
        model = size if resolved == "faster_whisper" else ""
        if not provider and not model:
            return {}
        return {"stt": AIChoice(resolved, model)}

    def config_schema(self, repo: Any = None) -> list[ConfigField]:
        """The declared fields, without the older ones the form no longer offers; Hint
        strength's levels the chosen models cannot use greyed with why, and the Scoring method
        in use named (read from ``repo``)."""
        fields = self._form_fields(repo)
        if repo is None:
            return fields
        notes = ScoringFormNotes.read(lambda: repo.raw_section(self.id))
        return notes.apply(self._greyed(fields, HintAvailability.read(repo, self.id)))

    def scope_schema(self, repo: Any, values: Mapping[str, Any]) -> list[ConfigField]:
        """A note type's or card's form: Bias recognition's levels greyed by its own speech model
        when it has one (``values``, ADR-115), else by Voice Answer's; its Scoring method
        named."""
        notes = ScoringFormNotes.read(lambda: values)
        own = HintAvailability.read(repo, self.id, notes.speech_choice())
        return notes.apply(self._greyed(self._form_fields(repo), own))

    def _form_fields(self, repo: Any) -> list[ConfigField]:
        """The declared fields, without the older ones the form no longer offers."""
        return [
            field
            for field in super().config_schema(repo)
            if field.key not in _OFF_FORM_FIELDS
        ]

    @staticmethod
    def _greyed(
        fields: list[ConfigField], availability: HintAvailability
    ) -> list[ConfigField]:
        """``fields`` with Bias recognition's levels ``availability`` rules out greyed with why."""
        reasons = availability.reasons()
        return [
            (
                replace(
                    field, choice_unavailable={k: tr(v) for k, v in reasons.items()}
                )
                if field.key == "hint_strength" and reasons
                else field
            )
            for field in fields
        ]

    def describe_target(self, repo: Any, target: FeatureTarget) -> str:
        """For the Assistant: the note type's own settings and its cards', or that it has none.

        Read from the override map (Note types / cards), matched by the name each scope was
        saved under; only picked values (fields, switches, the language) are repeated.
        """
        if not target.note_type:
            return ""
        overrides = NoteTypeOverrides.of_section(repo.raw_section(self.id))
        scopes = [e for e in overrides.entries() if e.name == target.note_type]
        if not scopes:
            return "no settings of its own for this note type (the global ones apply)"
        parts = []
        for scope in scopes:
            values = ", ".join(
                f"{key}={str(scope.values[key])[:60]}"
                for key in _DESCRIBED
                if key in scope.values
            )
            where = f"card {scope.card}" if scope.card else "the note type"
            where += " (off)" if scope.enabled is False else ""
            parts.append(f"{where}: {values}" if values else where)
        return "its own settings for " + "; ".join(parts)

    def status_summary(
        self,
        values: Mapping[str, Any],
        *,
        describe_shortcut: Callable[[str], str] = str,
    ) -> str:
        """``"Record with ⇧⌘R · grades from what you said"``, on the settings overview."""
        settings = VoiceAnswerSettings.parse_obj(values)
        keys = settings.shortcut
        parts = [
            (
                _SUMMARY_RECORD.format(keys=describe_shortcut(keys))
                if keys
                else _SUMMARY_NO_RECORD
            )
        ]
        if settings.mode == AUTO:
            parts.append(_SUMMARY_HANDS_FREE)
        if settings.grade_from_coverage:
            parts.append(_SUMMARY_GRADES)
        return i18n.join(" · ", parts)

    def on_enable(self, ctx: PluginContext) -> None:
        settings = cast(VoiceAnswerSettings, ctx.settings)
        self._settings = settings
        self._scoped = NoteTypeSettings.of(ctx, VoiceAnswerSettings)
        every = self._scoped.every()
        self._grading = any(scope.grade_from_coverage for scope in every)
        self._ease = ctx.ease
        self._askers = ctx.answers.askers
        self._keys = ReviewerKeys()
        self._gate = QuestionAudioGate()
        # The 🗣 in the bar opens the check from anywhere; dimmed until there is a take. It
        # sits beside the 🎤, so it is in the bar only while the 🎤 is.
        check_button = CheckBarButton(ctx.bar, self.id, settings.check_shortcut)
        if settings.show_button:
            check_button.declare()
        # One microphone, one recorder, one 🎤: the question's take, the answer's "done" and the
        # check's ↻ Try again never run at once. Each opens this computer's chosen microphone
        # ("Microphone").
        self._microphone = MicrophoneChoice(
            self._bridge,
            self.id,
            self.guide,
            settings.microphone,
            getattr(ctx, "config", None),
        )
        recorder = MicRecorder(device=lambda: self._microphone.name)
        hint_aids = HintAids.of(lambda: ctx.providers, settings)
        self._check = PronunciationCheck(
            settings,
            bridge=self._bridge,
            providers=lambda: ctx.providers,
            expected=self._expected_answer,
            play_file=anki_compat.replay_audio_file,
            play_audio=anki_compat.play_audio,
            on_available=check_button.show,
            width=settings.check_panel_width,
            remember_width=lambda w: ctx.config.update_section(
                self.id, {"check_panel_width": w}
            ),
            remember_choice=lambda c: ctx.config.update_section(self.id, c.to_values()),
            remember_options=lambda o: ctx.config.update_section(
                self.id, StoredCheckOptions.values(o)
            ),
            open_keys=lambda: self._open_keys(ctx),
            open_guide=self._open_models_guide,
            on_panel=self._on_check_panel,
            # The card's own settings (its level, hints, speech and Scoring models).
            cards=lambda: self._controller.card if self._controller else None,
            key_phrases=self._key_phrases,
            recorder=recorder,
            recording=self._recording,
        )
        listener = TurnListener(
            LiveMicInput(device=lambda: self._microphone.name),
            post=self._bridge.run_on_main,
        )
        button = self._record_button(ctx, settings)
        checker = AnswerChecker(
            settings,
            embedder=ctx.providers.embedder,
            llm=lambda: ctx.providers.llm(),
            embedding_model=lambda: ctx.providers.embedding_model(),
        )
        self._controller = controller = HandsFreeController(
            settings,
            bridge=self._bridge,
            recorder=recorder,
            # Resolved per recording rather than once at enable: Voice Answer's choice and this
            # machine's [stt] are read fresh, so a change applies to the next answer; pinned to
            # a note type's or card's own speech model when it has one (ADR-115).
            transcriber=lambda **pin: ctx.providers.stt(**pin),
            checker=checker,
            on_change=(
                ctx.ease.announce_status_change if self._grading else lambda: None
            ),
            button=button,
            listener=listener,
            gate=self._gate,
            on_silent_mic=self._microphone.silent,
            voice_input=ctx.voice,
            on_take=self._check.keep,
            scoped=self._scoped,
            accepted=ctx.answers.accepted,
            hint_aids=hint_aids,
        )
        # The verdict's clips: said as the answer shows, and between tries of saying it again.
        speaks = any(s.say_verdict or s.say_again_when_wrong for s in every)
        clips = VerdictClips.bundled(ctx.paths.user_files_dir) if speaks else None
        self._done = BackListener(
            settings,
            bridge=self._bridge,
            card=controller.card,
            recorder=recorder,
            listener=listener,
            gate=self._gate,
            transcriber=lambda **pin: ctx.providers.stt(**pin),
            button=button,
            busy=lambda: controller.phase != IDLE,
            checker=checker,
            result_for=controller.result_for,
            clips=clips,
            user_files=ctx.paths.user_files_dir,
        )
        # Another feature's spoken practice (Conversation View's whole interview) borrows the
        # same microphone, speech model and key-phrase check while Voice Answer is on: the
        # speech model of the card on screen, as its own take would be heard (ADR-115).
        self._practice = SpokenPractice.of(
            settings,
            recorder=recorder,
            listener=listener,
            transcriber=lambda **pin: ctx.providers.stt(**pin),
            check=checker.first,
            before=controller.cancel,
            model=CoverageGrader.from_settings(settings).model(),
            pin=lambda: controller.card.speech_pin(self._bridge.current_card()),
        )
        services.provide(PRACTICE, self._practice)
        # A feature that asks a card's question itself (AnkiVocabulary's wordweb, a blank at a
        # time) hears each answer through the core seam, as the card's own settings say
        # (ADR-124).
        self._lent = LentAnswers(
            reader=controller.card,
            scoped=self._scoped,
            bridge=self._bridge,
            recorder=recorder,
            listener=listener,
            transcriber=lambda **pin: ctx.providers.stt(**pin),
            checker=checker,
            clips=clips,
            before=self._drop_own_takes,
        )
        self._lent.publish()
        # Any note type or card that listens hands-free (its own mode, or the global one) on
        # the question, and any whose back may move on by itself.
        hands_free = any(ModelAnswerResolver(scope).hands_free for scope in every)
        hands_free_done = any(BackPlan.of(scope).watches_back for scope in every)
        # The card's own template audio is watched only on a side that can listen hands-free.
        watch = MediaWatch.script(self.id)
        ctx.web.add_asset(
            self.id,
            WebAsset(
                css=CSS + PRONUNCIATION_CSS,
                question_js=watch if hands_free else "",
                answer_js=watch if hands_free_done else "",
            ),
        )
        ctx.web.add_dynamic(
            self.id, on_question=self._controller.question_js, on_answer=self._answer_js
        )
        ctx.web.add_handler(self.id, "toggle", self._on_toggle)
        ctx.web.add_handler(self.id, "no_box", self._on_no_box)
        ctx.web.add_handler(self.id, "cancel", self._on_cancel)
        ctx.web.add_handler(self.id, "interact", self._on_interact)
        for op, handler in self._check_ops().items():
            ctx.web.add_handler(self.id, op, handler)
        if self._grading:
            ctx.ease.add_transformer(
                self.id,
                self._transform,
                _PRIORITY,
                measures=frozenset({GradeSource.SPOKEN}),
                describer=self._status,
            )
        self._hooks = []
        if clips is not None and any(scope.say_verdict for scope in every):
            # First, so the audio gate below already sees the verdict clip (TODO 42).
            self._verdict = verdict = VerdictAnnouncer.for_settings(
                controller.result_for,
                controller.card.settings,
                clips,
                anki_compat.sound_tag,
                anki_compat.replace_audio_queue,
                anki_compat.reviewer_eval,
            )
            self._hooks += verdict.hooks()  # TODO 42/44/45, see VerdictAnnouncer.hooks
        self._hooks += [
            ("reviewer_did_show_question", self._on_question),
            ("reviewer_did_show_answer", self._on_answer),
            ("reviewer_will_end", self._on_review_end),
            ("state_shortcuts_will_change", self._on_shortcuts),
            ("state_did_undo", self._on_undo),
            # A key press or Auto Flip answered first: a "done" in progress is dropped.
            ("reviewer_did_answer_card", self._on_answered),
        ]
        if hands_free or hands_free_done:
            ctx.web.add_handler(self.id, MEDIA_BUSY, self._gate.media_busy)
            ctx.web.add_handler(self.id, MEDIA_IDLE, self._gate.media_idle)
            # Before ``reviewer_did_show_question``: the gate knows the question's sounds by
            # the time the controller asks whether they have ended.
            self._hooks += [
                ("reviewer_will_play_question_sounds", self._gate.question_sounds),
                # The FINAL list for the side (TODO 45), after every plugin's own hook.
                ("av_player_will_play_tags", self._gate.on_will_play_tags),
                ("av_player_will_play", self._gate.clip_started),
                ("av_player_did_end_playing", self._gate.clip_ended),
            ]
        if hands_free_done:
            self._hooks.append(
                ("reviewer_will_play_answer_sounds", self._gate.answer_sounds)
            )
        for hook, callback in self._hooks:
            anki_compat.subscribe_hook(hook, callback)

    def _record_button(
        self, ctx: PluginContext, settings: VoiceAnswerSettings
    ) -> RecordButton:
        """The 🎤 button: in Anki's bottom bar after Edit; hidden (``show_button`` off), the
        card's hidden button, which only carries the take's state."""
        if settings.show_button:
            ctx.bar.add_button(self.id, BarButton(order=_BAR_ORDER, click_op="toggle"))
            return BarRecordButton(ctx.bar, self.id)
        return CardRecordButton(self._bridge.eval, show=False, corner=DEFAULT_CORNER)

    def on_disable(self, ctx: PluginContext) -> None:
        if self._practice is not None:
            self._practice.cancel()
            if services.lookup(PRACTICE) is self._practice:
                services.revoke(PRACTICE)
        self._practice = None
        if self._lent is not None:
            self._lent.cancel()
            self._lent.withdraw()
        self._lent = None
        ctx.web.remove(self.id)
        ctx.bar.remove_button(self.id)
        ctx.ease.remove_transformer(self.id)
        self._ease = None
        self._askers = None
        if self._verdict is not None:
            self._verdict.reset()  # nothing held by a verdict outlives the feature
        self._verdict = None
        for hook, callback in self._hooks:
            anki_compat.unsubscribe_hook(hook, callback)
        self._hooks = []
        if self._done is not None:
            self._done.cancel()
        self._done = None
        if self._controller is not None:
            self._controller.on_review_end()
        self._controller = None
        if self._check is not None:
            # The take is the learner's voice: it goes with the feature (and the profile).
            self._check.forget()
        self._check = None
        # The button lives on <body>, outside the card's HTML, so the next render would not
        # take it away; a feature switched off mid-review must leave nothing on screen.
        anki_compat.reviewer_eval(VoiceView.remove_js() + PronunciationView.remove_js())

    # --- reviewer hooks ---------------------------------------------------------------
    def _on_question(self, card: Any) -> None:
        if self._done is not None:
            self._done.cancel()
        if self._check is not None:
            self._check.on_question(card)
        if self._controller is not None:
            self._controller.on_question(card)

    def _on_answer(self, card: Any) -> None:
        if self._controller is not None:
            self._controller.on_answer_shown()
        if self._done is not None:
            self._done.on_answer(card)

    def _drop_own_takes(self) -> None:
        """A lent answer takes the microphone: the question's and the back's takes stop."""
        if self._done is not None:
            self._done.cancel()
        if self._controller is not None:
            self._controller.cancel()

    def _on_answered(self, *_args: Any) -> None:
        """The card was answered (a key, Auto Flip, or a "done"): its "done" take is over."""
        if self._done is not None:
            self._done.cancel()

    def _on_check_panel(self, is_open: bool) -> None:
        """The Pronunciation check's panel opened or closed: "done" pauses, or listens again."""
        if self._done is None:
            return
        if is_open:
            self._done.pause()
        else:
            self._done.resume()

    def _on_undo(self, _changes: Any) -> None:
        """Anki undid a step: the answered card may come back, and its check with it."""
        if self._check is not None:
            self._check.undone()

    def _on_review_end(self) -> None:
        if self._lent is not None:
            self._lent.cancel()
        if self._done is not None:
            self._done.cancel()
        if self._check is not None:
            self._check.forget()
        if self._controller is not None:
            self._controller.on_review_end()

    def _answer_js(self, card: Any) -> str:
        """The answer side: the result panel, the Pronunciation check's button, and the hold
        on the template's own audio while the verdict is said."""
        if self._controller is None:
            return ""
        check = self._check.answer_js(card) if self._check is not None else ""
        hold = self._verdict.answer_js(card) if self._verdict is not None else ""
        return self._controller.answer_js(card) + check + hold

    def _expected_answer(self, card: Any) -> str:
        """What the check lines a take up against: the typing box's field, or the answer."""
        return self._controller.card.expected(card) if self._controller else ""

    def _key_phrases(self, card: Any) -> tuple[str, ...]:
        """The key phrases the check weighs a long answer's fit by."""
        if self._controller is None or card is None:
            return ()
        return tuple(self._controller.card.model_answer(card).key_phrases)

    def _recording(self) -> bool:
        """Whether an answer is being recorded or transcribed (the check's ↻ Try again
        waits), or "done" is listened for."""
        controller, done = self._controller, self._done
        return (controller is not None and controller.phase != IDLE) or (
            done is not None and done.phase != IDLE
        )

    def _on_shortcuts(self, state: str, shortcuts: list[Any]) -> None:
        """Add the record and check keys to the reviewer's, unless something holds them."""
        if state != "review" or self._controller is None:
            return
        self._keys.bind(
            [
                ReviewerKey(self._settings.shortcut, self._on_shortcut, "🎤"),
                ReviewerKey(
                    self._settings.check_shortcut, self._on_check_shortcut, "🗣"
                ),
            ],
            shortcuts,
        )

    # Both bound through the plugin, not the controller or the check: the reviewer keeps its
    # key list until the next state change, so a key bound to either would outlive a disable.
    def _on_shortcut(self) -> None:
        self._press()

    def _press(self) -> str:
        """The record shortcut or the 🎤: the check's ↻ Try again while it records (stopped),
        a "done" take on a back that listens for one, else the question's take. Returns the
        phase of whichever acted (``idle`` with neither).
        """
        if self._check is not None and self._check.retaking:
            # The microphone is the check's ↻ Try again's: the key stops that take.
            self._check.retake()
            return IDLE
        if self._done is not None and self._done.claims():
            self._done.toggle()
            return self._done.phase
        if self._controller is not None:
            self._controller.toggle()
            return self._controller.phase
        return IDLE

    def _on_check_shortcut(self) -> None:
        if self._check is not None:
            self._check.toggle()

    # --- pycmd ------------------------------------------------------------------------
    def _on_toggle(self, _data: dict[str, Any], context: Any) -> dict[str, Any]:
        """The 🎤 button. Only from the reviewer on screen or its bottom bar (not a preview)."""
        if self._controller is None or not self._from_reviewer(context):
            # Not shown: the button ignores the reply.
            return {"ok": False, "error": "not from the reviewer"}  # i18n: keep
        return {"ok": True, "phase": self._press()}

    def _on_no_box(self, _data: dict[str, Any], context: Any) -> dict[str, Any]:
        if self._controller is None or not self._from_reviewer(context):
            return {"ok": False}
        self._controller.on_no_box()
        return {"ok": True}

    def _on_cancel(self, _data: dict[str, Any], context: Any) -> dict[str, Any]:
        """Esc in the card: drop the take in progress (nothing when none is)."""
        if self._controller is None or not self._from_reviewer(context):
            return {"ok": False}
        if self._done is not None:
            self._done.cancel()
        self._controller.cancel()
        return {"ok": True}

    def _on_interact(self, _data: dict[str, Any], context: Any) -> dict[str, Any]:
        """A press or a key in the card: a hands-free take gives way to it."""
        if self._controller is None or not self._from_reviewer(context):
            return {"ok": False}
        self._controller.take_over()
        return {"ok": True}

    # --- pycmd: the Pronunciation check (diagnostic only; never a grade) --------------
    def _check_ops(self) -> dict[str, Callable[[dict[str, Any], Any], dict[str, Any]]]:
        """The panel's ops, each acting only from the reviewer on screen."""

        def guarded(act: Callable[[PronunciationCheck, dict[str, Any]], None]) -> Any:
            def handler(data: dict[str, Any], context: Any) -> dict[str, Any]:
                if self._check is None or not self._from_reviewer(context):
                    return {"ok": False}
                act(self._check, data if isinstance(data, dict) else {})
                return {"ok": True}

            return handler

        return {
            "pron_open": guarded(lambda check, _data: check.open()),
            # The 🗣 in the bottom bar: opens (and brings into view) or closes the panel.
            "pron_toggle": guarded(lambda check, _data: check.toggle()),
            "pron_close": guarded(lambda check, _data: check.close()),
            "pron_width": guarded(lambda check, data: check.resize(data.get("width"))),
            "pron_play": guarded(lambda check, _data: check.replay()),
            "pron_say": guarded(
                lambda check, data: check.say(str(data.get("text", "")))
            ),
            "pron_recheck": guarded(
                lambda check, data: check.recheck(
                    *(str(data.get(key, "")) for key in ("provider", "model", "mode"))
                )
            ),
            "pron_probe": guarded(lambda check, _data: check.probe()),
            # ↻ Try again: a new take recorded in the panel (press again to stop).
            "pron_retake": guarded(lambda check, _data: check.retake()),
            # The window's own picks: hint, listen to, sounds model.
            "pron_options": guarded(lambda check, data: check.options(data)),
            "pron_models": guarded(lambda check, data: check.list_models(data)),
            # The Sounds section's link: AI settings on 🔑 Keys.
            "pron_keys": guarded(lambda check, _data: check.open_keys()),
            # ↺ Re-run on this audio: the same take heard and weighed again.
            "pron_rerun": guarded(lambda check, _data: check.rerun()),
            # Fit to the answer's level picker, and its "Which models?" link.
            "pron_fit_level": guarded(
                lambda check, data: check.fit_level(str(data.get("level", "")))
            ),
            "pron_guide": guarded(lambda check, _data: check.open_guide()),
        }

    def _open_keys(self, ctx: PluginContext) -> None:
        """AI settings on 🔑 Keys, where a sounds model is downloaded. Deferred by a 0 ms
        timer: a webview dialog opened from inside a bridge callback never composites.
        """
        from omnia.gui.intelligence.settings.dialog import open_ai_settings

        self._bridge.single_shot(
            0,
            lambda: open_ai_settings(ctx.config, anki_compat.main_window(), tab="keys"),
        )

    def _open_models_guide(self) -> None:
        """The guide's list of the models that read a prompt and score, in a guide window.
        Deferred by a 0 ms timer, as :meth:`_open_keys` is."""
        from omnia.gui.shell.guides.dialog import open_guide_link

        def show() -> None:
            open_guide_link(
                f"{self.guide}/README.md",
                f"README.md#{WHICH_MODELS_ANCHOR}",
                anki_compat.main_window(),
            )

        self._bridge.single_shot(0, show)

    def field_action(self, key: str, value: Any, parent: Any = None) -> None:
        """The button under Microphone: its level check, on the microphone on screen."""
        if key == "microphone":
            self._microphone.check_level(value, parent)

    @staticmethod
    def _from_reviewer(context: Any) -> bool:
        reviewer = getattr(anki_compat.main_window(), "reviewer", None)
        return context is reviewer or anki_compat.is_reviewer_bottom_bar(context)

    # --- ease pipeline (only while "Grade spoken answers" is on) ------------------------
    def _transform(self, card: Any, _ease: int, *, apply: bool = True) -> Any:
        """The key-phrase grade, measured (the real answer consumes it; a preview peeks).

        On any card it runs on ("off here" is never graded) and heard an answer on, a typing box
        included: Answer Grading measures the box as well, and the grading order decides which
        counts (ADR-095). Its score takes the adjustments declared for a spoken answer (ADR-112).
        """
        if (controller := self._controller) is None or not self._grading:
            return None
        if self._asked_elsewhere(card) or not controller.card.runs_on(card):
            return None
        result = controller.take_result(card) if apply else controller.result_for(card)
        # ``grades`` is ``CardReader.grades`` taken with the answer: something to grade by
        # (a card not answered by voice has nothing) and the card's "Grade spoken answers".
        # Without either, no grade.
        if result is None or not result.grades:
            return None
        # The spoken score reads the report, everything heard and how soon, by the card's
        # own bands and knobs.
        return self._marks(card).measure(
            result.report,
            empty=result.empty,
            spoken=result.spoken(),
            adjust=self._adjust(card),
        )

    def _status(self, card: Any) -> Optional[GraderStatus]:
        """Describer: waiting for an answer, measured, or "off here" (switched off)."""
        if (controller := self._controller) is None or not self._grading:
            return None
        if self._asked_elsewhere(card):
            return None
        if not controller.card.runs_on(card):
            return GraderStatus.off_here(self.id, self.name, CoverageGrader.label())
        marks = self._marks(card)
        result = controller.result_for(card)
        answer = (
            result.answer if result is not None else controller.card.model_answer(card)
        )
        # The same rule as the grade itself (``_transform``): something to grade by, and the
        # card's own "Grade spoken answers".
        if not controller.card.grades(card, answer):
            return None
        if result is None:
            return marks.status(self.id, self.name, None)
        # As ``_transform``: the same inputs, so the status says what the grade will be.
        return marks.measured_status(
            self.id,
            self.name,
            result.report,
            empty=result.empty,
            spoken=result.spoken(),
            adjust=self._adjust(card),
        )

    def _asked_elsewhere(self, card: Any) -> bool:
        """Another feature asks ``card``'s question itself, and grades it: not graded here."""
        return self._askers is not None and self._askers.asker_of(card) is not None

    def _adjust(self, card: Any) -> Callable[[float], AdjustedScore]:
        """The ease pipeline's ``adjust`` for ``card``'s spoken answer."""
        ease = self._ease
        if ease is None:
            return AdjustedScore.unchanged
        return lambda score: ease.adjust(card, GradeSource.SPOKEN, score)

    def _marks(self, card: Any) -> CoverageGrader:
        """The grader of the settings ``card`` reads (its bands and score knobs), built once
        per scope."""
        return self._scoped.derived(card, CoverageGrader.from_settings)
