"""Voice Answer: say the answer instead of typing it.

A shortcut (default Ctrl+Shift+R) or the 🎤 button (in Anki's bottom bar after Edit by default,
through ``ctx.bar``; or a corner of the card) records with Anki's own recorder; the
recording is transcribed off the main thread by a speech-to-text provider (``core/intelligence/providers/
stt`` — a cloud model or one of the learner's own endpoints, chosen once); then:

* **a typing card** (``{{type:…}}``): the transcript goes into the answer box and the card is
  answered as Enter would — Typing Accuracy grades it exactly as if it had been typed;
* **a speaking card**: the answer side shows what was said next to the model answer, with a
  check of the key phrases it covered (:mod:`.matching.coverage`, offline), optionally a
  meaning check (:mod:`.matching.semantic`, the hub's sentence-vectors model) and AI feedback
  (:mod:`.matching.llm_feedback`, the Smart Notes LLM).

In **Auto mode** (hands-free) nothing is pressed: on the note types it applies to, the
question's own audio is waited for (the signals Auto Flip waits on, and the shared HTML5 media
watcher), the microphone is opened, and the turn ends after a pause; nothing said in time is an
empty answer. Auto Flip's question timer is held meanwhile, through the capability it publishes
(ADR-019).

After a spoken answer, the answer side offers a **Pronunciation check**
(:mod:`.feedback.pronunciation`): the take replayed, heard word by word with the model's
confidence, lined up against the expected answer, re-checked by a bigger model, and the "is it
me or the model?" probe. Its button sits in the card under what was heard; the 🗣 in the bottom
bar (Voice Answer's second bar button) and a shortcut open it from anywhere. Diagnostic only: it
never touches a grade, and the grading transcription is never biased with the expected answer.

Grading stays the learner's unless they switch on "grade speaking cards from coverage": then
the key-phrase score is a MEASURED ease in the shared pipeline (ADR-023), with a describer so
Grading Status can say why (ADR-028). An empty answer is graded Again there. It does not route through Word Mastery's template-score
message: that seam belongs to another plugin, is only listened to while that plugin is on, and
grades a quiz (any miss is Hard, slow is Hard) — a spoken answer's coverage needs its own marks.

The template contract (ADR-026): on the answer side ``window.omniaVoice`` holds the result and
an ``omnia:voice`` event (cancelable) carries it; a template that draws it itself calls
``preventDefault()`` and Omnia's panel is not drawn. Its keys are append-only.

It follows one take: :mod:`.listening` (the record → transcribe → deliver controller, its
hands-free turns, whose voice activity detector and turn listener are the speech input seam's,
``core/intelligence/speech/listening``, the question-audio gate, the transcript typed into the
card), :mod:`.matching` (pure: the model answer and the three check tiers, the coverage grade),
:mod:`.feedback` (what the learner is told about the take, and the pronunciation check),
:mod:`.panel` (the card scripts and the 🎤 button), :mod:`.reviewer` (the reviewer bridge over
``anki_compat``, the record key), :mod:`.config` (the settings model),
``gui/reviewing/voice_answer/web`` (the script and stylesheet). This module is the plugin and nothing
else; ``MicRecorder`` and ``LiveMicInput`` are bound here because tests replace them on this
module.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import Any, Optional, cast

from omnia.core.components.config.fields import ConfigField
from omnia.core.components.config.note_types import NoteTypeSettings
from omnia.core.components.logs import get_logger
from omnia.core.intelligence.providers.presets import AIChoice, AINeed
from omnia.core.intelligence.speech.audio.live_input import LiveMicInput
from omnia.core.intelligence.speech.audio.recorder import MicRecorder
from omnia.core.intelligence.speech.listening import TurnListener
from omnia.core.language import i18n
from omnia.core.language.i18n import Text, tr
from omnia.core.plugin import FeaturePlugin, PluginContext
from omnia.core.registry import register
from omnia.core.reviewer.bottom_bar import BAR_PLACEMENTS, BarButton
from omnia.core.reviewer.ease_pipeline import GraderStatus, MeasuredEase
from omnia.core.reviewer.media_watch import MEDIA_BUSY, MEDIA_IDLE, MediaWatch
from omnia.core.reviewer.placement.corner import CORNERS
from omnia.core.reviewer.web_injector import WebAsset
from omnia.core.system import anki_compat
from omnia.plugins.reviewing.voice_answer.config import VoiceAnswerSettings
from omnia.plugins.reviewing.voice_answer.feedback.pronunciation import (
    PronunciationCheck,
)
from omnia.plugins.reviewing.voice_answer.feedback.recheck_choice import RecheckChoice
from omnia.plugins.reviewing.voice_answer.listening.audio_gate import (
    QuestionAudioGate,
)
from omnia.plugins.reviewing.voice_answer.listening.hands_free import (
    HandsFreeController,
)
from omnia.plugins.reviewing.voice_answer.matching.answer_source import (
    AUTO,
    ModelAnswerResolver,
)
from omnia.plugins.reviewing.voice_answer.matching.checker import AnswerChecker
from omnia.plugins.reviewing.voice_answer.matching.grading import (
    EASE_AGAIN,
    CoverageGrader,
)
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
from omnia.plugins.reviewing.voice_answer.panel.view import CSS
from omnia.plugins.reviewing.voice_answer.reviewer.bridge import ReviewerBridge
from omnia.plugins.reviewing.voice_answer.reviewer.keys import (
    ReviewerKey,
    ReviewerKeys,
)

logger = get_logger("voice_answer")

#: After typed_accuracy (100), which grades the typing cards; before word_mastery (110), which
#: yields its self-marked cue to this grade, and overdue_guard (200), which weighs its score.
_PRIORITY = 105
#: Settings kept on the model but never offered on the form: the speech settings from before
#: presets (read as the first speech-to-text choice, :meth:`VoiceAnswerPlugin.legacy_ai_choices`)
#: and the answer fields every note type shared before each had its own (read when stored).
_LEGACY_FIELDS = (
    "speech_provider",
    "local_model",
    "answer_fields",
    "key_phrases_field",
)
#: Its place in the bottom bar: first after Edit, before Grading Status' ⚖ (20) (ADR-038).
_BAR_ORDER = 10
#: Its line on the settings overview (``status_summary``).
_SUMMARY_RECORD = Text("Record with {keys}", "Ghi âm bằng {keys}")
_SUMMARY_NO_RECORD = Text("No record shortcut", "Chưa có phím ghi âm")
_SUMMARY_GRADES = Text("grades from what you said", "chấm theo những gì bạn nói")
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
        "so Typing Accuracy grades it as if you had typed.\n"
        "- A speaking card: the back shows what you said, and which key phrases you "
        "covered ✓ or missed ✗.\n"
        "- Optional: a meaning check that counts paraphrases, and AI feedback with one "
        "tip.\n"
        "- Your own key press grades a speaking card, unless you turn on grading from "
        "coverage.\n"
        "\n"
        "**Example**\n"
        "- Key phrases “pay off || in the long run”. You say “it will pay off over "
        "time”: pay off ✓, in the long run ✗ (✓ with the meaning check on).\n"
        "\n"
        "**Tips**\n"
        "- Pick a speech-recognition model once: AI → Settings → Speech (a "
        "cloud key or your own endpoint in 🔑 Keys), or this pane's Model.\n"
        "- Meaning check: pick its Sentence embedding model under its switch.\n"
        "- Mode → Auto (hands-free): it listens by itself once the question's audio ends, "
        "and stops when you pause. Use headphones.\n"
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
        "- Thẻ có ô gõ đáp án: lời bạn được điền vào ô và thẻ được trả lời, nên Typing "
        "Accuracy chấm nó như thể bạn đã gõ.\n"
        "- Thẻ nói: mặt sau hiện những gì bạn đã nói, và cụm từ khóa nào bạn đã nói tới ✓ "
        "hay bỏ sót ✗.\n"
        "- Tùy chọn: kiểm tra nghĩa để tính cả cách nói khác, và nhận xét từ AI kèm một "
        "mẹo.\n"
        "- Nút bạn nhấn chấm điểm thẻ nói, trừ khi bạn bật chấm điểm theo độ bao phủ.\n"
        "\n"
        "**Ví dụ**\n"
        "- Cụm từ khóa “pay off || in the long run”. Bạn nói “it will pay off over time”: "
        "pay off ✓, in the long run ✗ (✓ khi bật kiểm tra nghĩa).\n"
        "\n"
        "**Mẹo**\n"
        "- Chọn model nhận dạng giọng nói một lần: AI → Cài đặt → Giọng nói (một "
        "key trên mạng hoặc endpoint của bạn trong 🔑 Key), hoặc mục Model của trang này.\n"
        "- Kiểm tra nghĩa: chọn model nhúng câu (sentence embedding) dưới công tắc của nó.\n"
        "- Chế độ → Tự động (rảnh tay): tự nghe khi audio của câu hỏi phát xong, và dừng "
        "khi bạn ngừng nói. Hãy dùng tai nghe.\n"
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
    # Chosen on its form beside what uses each (ADR-034): speech under the record shortcut;
    # text and sentence embedding as the dependent rows of the switches that use them.
    ai_needs = (
        AINeed(
            "stt",
            Text(
                "Turns your spoken answer into text.",
                "Chuyển câu trả lời bạn nói thành chữ.",
            ),
            after="shortcut",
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
        self._adjust: Callable[[Any, float], float] = lambda _card, score: score
        self._check: Optional[PronunciationCheck] = None
        self._settings = VoiceAnswerSettings()
        self._bridge = ReviewerBridge()
        self._per_type = NoteTypeSettings(VoiceAnswerSettings, {})
        self._keys = ReviewerKeys()
        self._gate = QuestionAudioGate()
        self._hooks: list[tuple[str, Callable[..., Any]]] = []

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
        """The declared fields, without the older ones the form no longer offers."""
        return [
            field
            for field in super().config_schema(repo)
            if field.key not in _LEGACY_FIELDS
        ]

    def form_values(
        self, values: dict[str, Any], providers: Any = None
    ) -> dict[str, Any]:
        """The stored values, with the re-check choice made explicit (``RecheckChoice``).

        A section naming no provider (an older build's) shows Voice Answer's own speech
        choice instead, its mode included, saved when the learner saves the form.
        """
        provider = str(values.get("recheck_provider", "") or "")
        model = str(values.get("recheck_model", "") or "")
        mode = str(values.get("recheck_mode", "") or "")
        choice = (
            RecheckChoice.stored(provider, model, providers, mode)
            if providers is not None
            else RecheckChoice.of(provider, model, mode)
        )
        return {**values, **choice.to_values()}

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
        self._per_type = NoteTypeSettings.of(ctx, VoiceAnswerSettings)
        self._keys = ReviewerKeys()
        grading = any(s.grade_from_coverage for s in self._per_type.every())
        self._gate = QuestionAudioGate()
        # The 🗣 in the bar opens the check from anywhere; dimmed until there is a take. It
        # sits beside the 🎤, so it is in the bar only while the 🎤 is.
        check_button = CheckBarButton(ctx.bar, self.id, settings.check_shortcut)
        if settings.record_in_bar:
            check_button.declare()
        self._check = PronunciationCheck(
            settings,
            bridge=self._bridge,
            providers=lambda: ctx.providers,
            expected=self._expected_answer,
            play_file=anki_compat.replay_audio_file,
            play_audio=anki_compat.play_audio,
            on_available=check_button.show,
        )
        self._adjust = ctx.ease.adjust_score  # weighed by others first (ADR-092)
        self._controller = HandsFreeController(
            settings,
            bridge=self._bridge,
            recorder=MicRecorder(),
            # Resolved per recording rather than once at enable: Voice Answer's choice and this
            # machine's [stt] are read fresh, so a change applies to the next answer.
            transcriber=lambda: ctx.providers.stt(),
            checker=AnswerChecker(
                settings,
                embedder=ctx.providers.embedder,
                llm=lambda: ctx.providers.llm(),
            ),
            on_change=ctx.ease.announce_status_change if grading else lambda: None,
            button=self._record_button(ctx, settings),
            listener=TurnListener(LiveMicInput(), post=self._bridge.run_on_main),
            gate=self._gate,
            voice_input=ctx.voice,
            on_take=self._check.keep,
        )
        hands_free = ModelAnswerResolver(settings).hands_free_anywhere()
        # The card's own template audio is watched only where a card can listen hands-free.
        question_js = MediaWatch.script(self.id) if hands_free else ""
        ctx.web.add_asset(
            self.id,
            WebAsset(css=CSS + PRONUNCIATION_CSS, question_js=question_js),
        )
        ctx.web.add_dynamic(
            self.id,
            on_question=self._controller.question_js,
            on_answer=self._answer_js,
        )
        ctx.web.add_handler(self.id, "toggle", self._on_toggle)
        ctx.web.add_handler(self.id, "no_box", self._on_no_box)
        ctx.web.add_handler(self.id, "cancel", self._on_cancel)
        ctx.web.add_handler(self.id, "interact", self._on_interact)
        for op, handler in self._check_ops().items():
            ctx.web.add_handler(self.id, op, handler)
        if grading:
            ctx.ease.add_transformer(self.id, self._transform, priority=_PRIORITY)
            ctx.ease.add_describer(self.id, self._status, priority=_PRIORITY)
        self._hooks = [
            ("reviewer_did_show_question", self._on_question),
            ("reviewer_did_show_answer", self._on_answer),
            ("reviewer_will_end", self._on_review_end),
            ("state_shortcuts_will_change", self._on_shortcuts),
            ("state_did_undo", self._on_undo),
        ]
        if hands_free:
            ctx.web.add_handler(self.id, MEDIA_BUSY, self._gate.media_busy)
            ctx.web.add_handler(self.id, MEDIA_IDLE, self._gate.media_idle)
            # Before ``reviewer_did_show_question``: the gate knows the question's sounds by
            # the time the controller asks whether they have ended.
            self._hooks += [
                ("reviewer_will_play_question_sounds", self._gate.question_sounds),
                ("av_player_will_play", self._gate.clip_started),
                ("av_player_did_end_playing", self._gate.clip_ended),
            ]
        for hook, callback in self._hooks:
            anki_compat.subscribe_hook(hook, callback)

    def _record_button(
        self, ctx: PluginContext, settings: VoiceAnswerSettings
    ) -> RecordButton:
        """The 🎤 button where ``position`` puts it: declared in the bar, or in a card corner.

        Hidden (``show_button`` off), it stays the card's hidden button wherever it was set.
        """
        if settings.record_in_bar:
            ctx.bar.add_button(self.id, BarButton(order=_BAR_ORDER, click_op="toggle"))
            return BarRecordButton(ctx.bar, self.id)
        position = BAR_PLACEMENTS.normalize(settings.position)
        corner = position if position in CORNERS else DEFAULT_CORNER
        return CardRecordButton(
            self._bridge.eval, show=settings.show_button, corner=corner
        )

    def on_disable(self, ctx: PluginContext) -> None:
        ctx.web.remove(self.id)
        ctx.bar.remove_button(self.id)
        ctx.ease.remove_transformer(self.id)
        ctx.ease.remove_describer(self.id)
        for hook, callback in self._hooks:
            anki_compat.unsubscribe_hook(hook, callback)
        self._hooks = []
        if self._controller is not None:
            self._controller.on_review_end()
        self._controller, self._adjust = None, lambda _card, score: score
        if self._check is not None:
            # The take is the learner's voice: it goes with the feature (and the profile).
            self._check.forget()
        self._check = None
        # The button lives on <body>, outside the card's HTML, so the next render would not
        # take it away; a feature switched off mid-review must leave nothing on screen.
        anki_compat.reviewer_eval(VoiceView.remove_js() + PronunciationView.remove_js())

    # --- reviewer hooks ---------------------------------------------------------------
    def _on_question(self, card: Any) -> None:
        if self._check is not None:
            self._check.on_question(card)
        if self._controller is not None:
            self._controller.on_question(card)

    def _on_answer(self, _card: Any) -> None:
        if self._controller is not None:
            self._controller.on_answer_shown()

    def _on_undo(self, _changes: Any) -> None:
        """Anki undid a step: the answered card may come back, and its check with it."""
        if self._check is not None:
            self._check.undone()

    def _on_review_end(self) -> None:
        if self._check is not None:
            self._check.forget()
        if self._controller is not None:
            self._controller.on_review_end()

    def _answer_js(self, card: Any) -> str:
        """The answer side: the result panel, then the Pronunciation check's button."""
        if self._controller is None:
            return ""
        check = self._check.answer_js(card) if self._check is not None else ""
        return self._controller.answer_js(card) + check

    def _expected_answer(self, card: Any) -> str:
        """What the check lines a take up against: the typing box's field, or the answer."""
        if card is None or self._controller is None:
            return ""
        if self._bridge.has_typing_box(card):
            return self._bridge.typed_answer(card)
        return self._controller.model_answer(card).text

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
        if self._controller is not None:
            self._controller.toggle()

    def _on_check_shortcut(self) -> None:
        if self._check is not None:
            self._check.toggle()

    # --- pycmd ------------------------------------------------------------------------
    def _on_toggle(self, _data: dict[str, Any], context: Any) -> dict[str, Any]:
        """The 🎤 button. Only from the reviewer on screen or its bottom bar (not a preview)."""
        if self._controller is None or not self._from_reviewer(context):
            # Not shown: the button ignores the reply.
            return {"ok": False, "error": "not from the reviewer"}  # i18n: keep
        self._controller.toggle()
        return {"ok": True, "phase": self._controller.phase}

    def _on_no_box(self, _data: dict[str, Any], context: Any) -> dict[str, Any]:
        if self._controller is None or not self._from_reviewer(context):
            return {"ok": False}
        self._controller.on_no_box()
        return {"ok": True}

    def _on_cancel(self, _data: dict[str, Any], context: Any) -> dict[str, Any]:
        """Esc in the card: drop the take in progress (nothing when none is)."""
        if self._controller is None or not self._from_reviewer(context):
            return {"ok": False}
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
            "pron_models": guarded(lambda check, data: check.list_models(data)),
        }

    @staticmethod
    def _from_reviewer(context: Any) -> bool:
        reviewer = getattr(anki_compat.main_window(), "reviewer", None)
        return context is reviewer or anki_compat.is_reviewer_bottom_bar(context)

    # --- ease pipeline (only while "grade speaking cards from coverage" is on) ---------
    def _transform(self, card: Any, _ease: int, *, apply: bool = True) -> Any:
        """The coverage grade, measured (the real answer consumes it; a preview peeks)."""
        marks = self._per_type.derived(card, CoverageGrader.if_enabled)
        if (controller := self._controller) is None or marks is None:
            return None
        result = controller.take_result(card) if apply else controller.result_for(card)
        # A typing card is Typing Accuracy's to grade, even when the answer was spoken on its
        # answer side (a re-record there is shown, not typed into the already-compared box).
        if result is None or result.typed or self._bridge.has_typing_box(card):
            return None
        if result.empty:
            # Nothing was said: whatever the note lists, the card was not answered.
            return MeasuredEase(EASE_AGAIN, 0.0)
        if result.report is None or (score := result.report.grade_score) is None:
            return None
        score = self._adjust(card, score)
        return MeasuredEase(marks.ease_for(score), score)

    def _status(self, card: Any) -> Optional[GraderStatus]:
        """Describer: speaking cards whose note lists key phrases (the only thing graded)."""
        marks = self._per_type.derived(card, CoverageGrader.if_enabled)
        controller = self._controller
        if controller is None or marks is None or self._bridge.has_typing_box(card):
            return None
        result = controller.result_for(card)
        if result is not None and not result.typed and result.empty:
            return marks.empty_status(self.id, self.name)
        if result is not None and not result.typed:
            # Only key-phrase coverage grades: a report without it (no key phrases, or a
            # language the check cannot split into words) grades nothing.
            if result.report is None or result.report.grade_score is None:
                return None
            score = self._adjust(card, result.report.grade_score)
            return marks.status(self.id, self.name, result.report, score)
        if not controller.model_answer(card).key_phrases:
            return None
        return marks.status(self.id, self.name, None)
