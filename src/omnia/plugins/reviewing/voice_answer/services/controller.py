"""Record → transcribe → deliver, for the card on screen (no ``aqt`` import; see the bridge).

One toggle drives it, from the shortcut or the 🎤 button:

1. **idle → recording**: Anki's own recorder opens the microphone.
2. **recording → transcribing**: the recording is handed to the configured speech provider off
   the main thread. The first use of a local model downloads it, under a progress dialog that
   says so; every later call shows only the button's "Transcribing…".
3. **delivered**, one of two ways:

   * a card with a typing box, still on its question: the transcript is typed into the box and
     (by default) submitted exactly as Enter would — so Typing Accuracy measures it as typed;
   * any other card: the transcript is kept for the answer side, where it is published to the
     template (``window.omniaVoice`` + an ``omnia:voice`` event) and shown in a small panel
     with the key-phrase check, unless the template draws it itself.

An answer may be empty: a hands-free take (:mod:`.hands_free`, which extends this controller)
that heard nothing in time is delivered like any other, with "No answer" for a transcript. Esc
cancels any take.

Every timer and background result carries the TAKE it belongs to. Each recording is a new take,
and so is each new question (even the same card again after Again): a slow transcription never
lands on the card that replaced it, and the auto-stop or watchdog timer of an earlier take on
the same card never stops or fails the recording made after it.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field, replace
from typing import Any, Optional

from omnia.core.i18n import Text, message_of, t, tr
from omnia.core.logging import get_logger
from omnia.core.reviewer.voice_input import NUMBER, ORDER, Resolution, VoiceInput
from omnia.plugins.reviewing.voice_answer.config import VoiceAnswerSettings
from omnia.plugins.reviewing.voice_answer.domain.answer import ModelAnswer
from omnia.plugins.reviewing.voice_answer.domain.answer_source import (
    ModelAnswerResolver,
)
from omnia.plugins.reviewing.voice_answer.domain.check.checker import AnswerChecker
from omnia.plugins.reviewing.voice_answer.domain.check.coverage import CoverageReport
from omnia.plugins.reviewing.voice_answer.domain.spoken_typing import SpokenTyping
from omnia.plugins.reviewing.voice_answer.domain.transcript import TranscriptCleaner
from omnia.plugins.reviewing.voice_answer.integration.reviewer import ReviewerBridge
from omnia.plugins.reviewing.voice_answer.ui.record_button import (
    ButtonState,
    CardRecordButton,
    RecordButton,
)
from omnia.plugins.reviewing.voice_answer.ui.view import (
    DEFAULT_CORNER,
    ERROR,
    IDLE,
    NO_ANSWER,
    RECORDING,
    TRANSCRIBING,
    VoiceView,
)

logger = get_logger("voice_answer")

#: A recording left running is stopped and transcribed after this long: an interview answer
#: is a minute or two, and two minutes of 48 kHz stereo WAV (~23 MB) stays under the 25 MB
#: upload cap the cloud transcription APIs apply.
MAX_RECORDING_MS = 120_000
#: Qt's recorder writes its file ~0.5 s after stop, and on failure shows its own warning and
#: never calls back. Past this, the take is abandoned instead of saying "Transcribing…" for
#: ever.
STOP_WATCHDOG_MS = 10_000
MEANING_ENGLISH_ONLY = Text(
    "The meaning check reads English only, so it was skipped.",
    "Phần kiểm tra nghĩa chỉ đọc được tiếng Anh, nên đã được bỏ qua.",
)
#: What the panel says when a slower check fails, by tier.
_TIER_FAILED = {
    "meaning": Text(
        "The meaning check is unavailable: {error}",
        "Không kiểm tra nghĩa được: {error}",
    ),
    "feedback": Text(
        "AI feedback is unavailable: {error}", "Không lấy được nhận xét của AI: {error}"
    ),
}


@dataclass
class VoiceResult:
    """What one spoken answer produced, for the card it was spoken on.

    Attributes:
        card_id: The card.
        transcript: The cleaned transcript.
        confidence: The provider's confidence, when it reports one.
        typed: True once delivered into the typing box (Typing Accuracy owns the grade).
        language: The answer's language (its note type's, else the default one, else what
            the provider detected).
        answer: What the transcript is compared with (empty for a typed answer).
        report: The check's verdict so far (Tier 1, then extended), or None.
        notes: Lines for the panel about a tier that could not run (resolved in
            :meth:`payload`).
        pending: Tiers still running (``"meaning"``, ``"feedback"``).
    """

    card_id: int
    transcript: str
    confidence: Optional[float] = None
    typed: bool = False
    language: str = ""
    answer: ModelAnswer = field(default_factory=ModelAnswer)
    report: Optional[CoverageReport] = None
    notes: list[str] = field(default_factory=list)
    pending: set[str] = field(default_factory=set)

    @property
    def empty(self) -> bool:
        """Nothing was said: a hands-free take heard no answer in time."""
        return not self.transcript

    def payload(self) -> dict[str, Any]:
        """The ``window.omniaVoice`` object (keys are append-only, ADR-026)."""
        return {
            "card_id": self.card_id,
            "transcript": self.transcript,
            "confidence": self.confidence,
            "coverage": self.report.payload() if self.report is not None else None,
            "notes": [tr(note) for note in self.notes],
            "pending": sorted(self.pending),
        }


class VoiceController:
    """Owns the recording state and the results for the reviewer's current card.

    Args:
        settings: The plugin's settings snapshot.
        bridge: The reviewer operations (glue over ``anki_compat``).
        recorder: An object with ``start()``, ``stop(on_done(bytes, error))``, ``recording``.
        transcriber: Builds the configured STT provider (called per recording, so a settings
            change applies to the next answer).
        checker: The answer-check tiers.
        on_change: Called when what a grader would say about the card changed.
        button: Where the 🎤 button is drawn; by default a card corner, through the bridge.
        voice_input: The voice input seam (``ctx.voice``): a card whose question declared what
            answers it is answered by its own page. None: every card is answered here.
        on_take: Called with ``(card_id, audio, language)`` for every recording about to be
            transcribed: the Pronunciation check keeps it for replay and diagnosis.
    """

    def __init__(
        self,
        settings: VoiceAnswerSettings,
        *,
        bridge: ReviewerBridge,
        recorder: Any,
        transcriber: Callable[[], Any],
        checker: AnswerChecker,
        on_change: Callable[[], None] = lambda: None,
        button: Optional[RecordButton] = None,
        voice_input: Optional[VoiceInput] = None,
        on_take: Callable[[int, bytes, str], None] = lambda *_take: None,
    ) -> None:
        self._settings = settings
        self._answers = ModelAnswerResolver(settings)
        self._bridge = bridge
        self._recorder = recorder
        self._transcriber = transcriber
        self._checker = checker
        self._on_change = on_change
        self._button = button or CardRecordButton(
            bridge.eval, show=settings.show_button, corner=DEFAULT_CORNER
        )
        self._view = VoiceView()
        self._cleaner = TranscriptCleaner()
        self._phase = IDLE
        self._take = 0
        self._card_id: Optional[int] = None
        # The language the take is answered in, from the card's note type when it started.
        self._language = ""
        # True while the provider works on the recording (as opposed to waiting for the
        # recorder to write it), which is what tells the stop watchdog to stand down.
        self._busy = False
        self._results: dict[int, VoiceResult] = {}
        self._voice_input = voice_input
        self._on_take = on_take

    # --- what other parts of the plugin read ---------------------------------------------
    @property
    def phase(self) -> str:
        """``idle`` / ``recording`` / ``transcribing`` (and, hands-free, ``waiting`` /
        ``listening``)."""
        return self._phase

    def result_for(self, card: Any) -> Optional[VoiceResult]:
        """The latest spoken answer recorded for ``card`` since its question was shown."""
        return self._results.get(getattr(card, "id", None))  # type: ignore[arg-type]

    def model_answer(self, card: Any) -> ModelAnswer:
        """What a spoken answer to ``card`` is compared with (empty when it cannot be read)."""
        try:
            return self._answers.answer(self._bridge.card_view(card))
        # Boundary: a note that cannot be read still shows what was said.
        except Exception:
            logger.exception("voice_answer: could not read the note's answer fields")
            return ModelAnswer()

    def take_result(self, card: Any) -> Optional[VoiceResult]:
        """Remove and return ``card``'s result (the real answer consumes it)."""
        return self._results.pop(getattr(card, "id", None), None)  # type: ignore[arg-type]

    def question_js(self, _card: Any) -> str:
        """The button, idle, for a freshly shown question."""
        return self._button.draw(self._idle_state())

    def answer_js(self, card: Any) -> str:
        """The button, plus the result panel when this card was answered by voice."""
        js = self._button.draw(self._idle_state() if self._phase == IDLE else None)
        result = self.result_for(card)
        if result is not None and not result.typed:
            js += self._view.render_js(result.payload())
        return js

    # --- lifecycle hooks ------------------------------------------------------------------
    def on_question(self, _card: Any) -> None:
        """A question was shown: a new take, with nothing carried over."""
        self._abandon()
        if self._results:
            self._results.clear()
            self._on_change()

    def on_review_end(self) -> None:
        """Leaving the reviewer: stop listening and forget everything."""
        self._abandon()
        self._results.clear()

    # --- the toggle -----------------------------------------------------------------------
    def toggle(self) -> None:
        """Start recording, or stop and transcribe (the shortcut and the 🎤 button)."""
        if self._phase == RECORDING:
            self._stop()
        elif self._phase == TRANSCRIBING:
            self._bridge.tooltip(
                t(
                    "Still transcribing your last answer…",
                    "Vẫn đang chép lời câu trả lời trước của bạn…",
                )
            )
        else:
            self._start()

    def cancel(self) -> None:
        """Esc: drop the take in progress, whatever it is; nothing is answered."""
        if self._phase == IDLE:
            return
        self._abandon()
        self._push(
            IDLE,
            "",
            t(
                "Cancelled. Press {shortcut} to answer by voice.",
                "Đã hủy. Nhấn {shortcut} để trả lời bằng giọng nói.",
                shortcut=self._settings.shortcut,
            ),
        )

    def on_no_box(self) -> None:
        """The page had no typing box after all: show the typed result on the answer side."""
        card = self._bridge.current_card()
        result = self.result_for(card)
        if result is not None and result.typed:
            self._results.pop(result.card_id, None)
            self._deliver_display(
                card, result.transcript, result.confidence, result.language
            )

    def _start(self) -> None:
        card = self._bridge.current_card()
        if card is None:
            return
        try:
            self._recorder.start()
        # Boundary: whatever the platform's recorder raises (no device, no permission) is
        # something to tell the learner, not a crash.
        except Exception as exc:
            logger.warning("voice_answer: could not start recording: %s", exc)
            self._fail(
                t(
                    "Could not open the microphone: {error}",
                    "Không mở được micro: {error}",
                    error=exc,
                )
            )
            return
        self._take += 1
        self._phase = RECORDING
        self._card_id = int(card.id)
        self._language = self._language_of(card)
        take = self._take
        shortcut = self._settings.shortcut
        self._push(
            RECORDING,
            t("Recording…", "Đang ghi âm…"),
            t("Press {shortcut} to stop", "Nhấn {shortcut} để dừng", shortcut=shortcut),
        )
        if not self._settings.show_button:
            self._bridge.tooltip(
                t(
                    "Recording… press {shortcut} again to stop",
                    "Đang ghi âm… nhấn {shortcut} lần nữa để dừng",
                    shortcut=shortcut,
                ),
                3000,
            )
        self._bridge.single_shot(MAX_RECORDING_MS, lambda: self._auto_stop(take))

    def _auto_stop(self, take: int) -> None:
        if take == self._take and self._phase == RECORDING:
            self._stop()

    def _stop(self) -> None:
        self._phase = TRANSCRIBING
        take = self._take
        self._push(TRANSCRIBING, t("Transcribing…", "Đang chép lời…"))
        self._recorder.stop(lambda data, error: self._on_recorded(take, data, error))
        self._bridge.single_shot(STOP_WATCHDOG_MS, lambda: self._watchdog(take))

    def _watchdog(self, take: int) -> None:
        # Still waiting for the recorder itself (not for the provider): it failed silently.
        if take == self._take and self._phase == TRANSCRIBING and not self._busy:
            self._fail(
                t("The recording could not be saved.", "Không lưu được bản ghi âm.")
            )

    def _on_recorded(self, take: int, data: bytes, error: str) -> None:
        if take != self._take:
            return
        if error or not data:
            self._fail(error or t("Nothing was recorded.", "Không ghi âm được gì."))
            return
        if self._card_id is not None:
            self._on_take(self._card_id, data, self._language)
        try:
            provider = self._transcriber()
            pending = provider.pending_download()
        # Boundary: an unknown provider or a config that cannot build it is a message.
        except Exception as exc:
            self._fail(message_of(exc))
            return
        label = None
        if pending:
            # ``pending`` is a whole phrase in the current language ("the speech model … (~480
            # MB)"), so it fills one placeholder of one sentence rather than being glued on.
            label = t(
                "Downloading {what} — first use only, then everything is offline…",
                "Đang tải {what} — chỉ lần đầu, sau đó mọi thứ chạy không cần mạng…",
                what=pending,
            )
        self._busy = True
        language = self._language
        self._bridge.run_in_background(
            lambda: provider.transcribe(data, mime="audio/wav", language=language),
            lambda transcript: self._on_transcribed(take, transcript),
            lambda exc: self._on_transcribe_failed(take, exc),
            label=label,
        )

    def _on_transcribe_failed(self, take: int, exc: Exception) -> None:
        self._busy = False
        if take == self._take:
            logger.warning("voice_answer: transcription failed: %s", exc)
            self._fail(
                t(
                    "Transcription failed: {error}",
                    "Chép lời thất bại: {error}",
                    error=exc,
                )
            )

    def _on_transcribed(self, take: int, transcript: Any) -> None:
        self._busy = False
        if take != self._take:
            return
        card = self._bridge.current_card()
        if card is None or int(card.id) != self._card_id:
            self._reset()
            return
        text = self._cleaner.clean(getattr(transcript, "text", ""))
        if not text and not self._accepts_empty():
            self._fail(
                t(
                    "Nothing was heard — try again, a little closer to the microphone.",
                    "Không nghe thấy gì — hãy thử lại, nói gần micro hơn một chút.",
                )
            )
            return
        self._deliver(
            card,
            text,
            getattr(transcript, "confidence", None),
            str(getattr(transcript, "language", "") or ""),
        )

    def _accepts_empty(self) -> bool:
        """Whether a take with no words in it is an answer (hands-free) or a failure (here)."""
        return False

    def _deliver(
        self, card: Any, text: str, confidence: Optional[float], language: str
    ) -> None:
        """Hand the answer (``""``: none) to whatever asks the question.

        In order: the page, when it declared what answers its question (a choice, an order, a
        number: it picks, orders or types, and grades as a tap would); the typing box; else
        it is kept for the answer side.
        """
        self._phase = IDLE
        on_question = self._bridge.side() == "question"
        if on_question and self._voice_input is not None:
            resolution = self._voice_input.publish(
                int(card.id), text, language=self._language or language
            )
            if resolution is not None:
                self._answered_by_page(text, resolution)
                return
        if on_question and self._bridge.has_typing_box(card):
            self._results[int(card.id)] = VoiceResult(
                int(card.id), text, confidence, typed=True, language=language
            )
            if text:
                self._push(IDLE, "", t("Heard: {text}", "Đã nghe: {text}", text=text))
            else:
                self._push_no_answer()
            typed = SpokenTyping(self._language or language).text_for(
                text, self._bridge.typed_answer(card)
            )
            self._bridge.eval(
                self._view.fill_js(typed, self._settings.submit_after_transcribing)
            )
            return
        self._deliver_display(card, text, confidence, language)

    def _answered_by_page(self, text: str, resolution: Resolution) -> None:
        """The page took the answer: it picks, orders or types it, and grades it itself."""
        if not resolution.understood:
            self._not_understood(resolution.kind, text)
        elif text:
            self._push(
                IDLE, _short(text), t("Heard: {text}", "Đã nghe: {text}", text=text)
            )
        else:
            self._push_no_answer()

    def _not_understood(self, kind: str, text: str = "") -> None:
        """What was said answers nothing the card offers: say what was heard, and how to answer.

        What was heard is the evidence: "to" for a shouted "two" tells the learner to speak
        more softly, which "say it again" alone never would.
        """
        if kind == ORDER:
            hint = t(
                "Say every line's number, in order: for example “three, one, two”.",
                "Hãy nói số của mọi dòng, theo thứ tự: ví dụ “ba, một, hai”.",
            )
        elif kind == NUMBER:
            hint = t(
                "Didn't catch a value: say just the value, for example “forty-two”.",
                "Chưa nghe ra giá trị: hãy chỉ nói giá trị, ví dụ “bốn mươi hai”.",
            )
        else:
            hint = t(
                "Didn't catch which one: say its number, its letter or its words.",
                "Chưa nghe ra lựa chọn nào: hãy nói số, chữ cái hoặc nội dung của nó.",
            )
        if text:
            hint += " " + t("Heard: “{text}”.", "Đã nghe: “{text}”.", text=_short(text))
        self._push(ERROR, t("Say it again", "Nói lại"), hint)
        self._bridge.tooltip(hint, 4000)

    # --- the speaking-card path -----------------------------------------------------------
    def _deliver_display(
        self, card: Any, text: str, confidence: Optional[float], language: str = ""
    ) -> None:
        answer = self.model_answer(card)
        language = self._language_of(card) or language
        result = VoiceResult(
            int(card.id),
            text,
            confidence,
            answer=answer,
            report=self._checker.first(text, answer, language),
            language=language,
        )
        self._results[result.card_id] = result
        self._on_change()
        if text:
            self._push(
                IDLE, _short(text), t("Heard: {text}", "Đã nghe: {text}", text=text)
            )
            self._start_slow_tiers(card, result)
        else:
            # Nothing to check the meaning of, nor to ask the AI about.
            self._push_no_answer()
        if self._bridge.side() == "answer":
            self._bridge.eval(self._view.render_js(result.payload()))
        elif self._settings.submit_after_transcribing:
            self._bridge.show_answer()

    def _language_of(self, card: Any) -> str:
        """The language answers on ``card`` are given in (``""``: let the provider detect)."""
        return self._answers.language_for(self._bridge.note_type(card))

    def _start_slow_tiers(self, card: Any, result: VoiceResult) -> None:
        report = result.report
        if report is None:
            return
        take = self._take
        if self._settings.semantic_check and not self._checker.wants_meaning(
            result.language
        ):
            result.notes.append(MEANING_ENGLISH_ONLY)
        if self._checker.wants_meaning(result.language):
            result.pending.add("meaning")
            self._run_tier(
                take,
                "meaning",
                lambda: self._checker.meaning(report, result.transcript, result.answer),
            )
        if self._checker.wants_feedback:
            question = self._bridge.question_text(card)
            result.pending.add("feedback")
            self._run_tier(
                take,
                "feedback",
                lambda: self._checker.feedback(
                    report, result.transcript, result.answer, question
                ),
            )

    def _run_tier(
        self,
        take: int,
        tier: str,
        op: Callable[[], CoverageReport],
    ) -> None:
        card_id = self._card_id

        def merged(report: CoverageReport) -> None:
            result = self._live_result(take, card_id)
            if result is None or result.report is None:
                return
            result.pending.discard(tier)
            if tier == "meaning":
                result.report = replace(report, feedback=result.report.feedback)
            else:
                result.report = replace(result.report, feedback=report.feedback)
            self._refresh(result)

        def failed(exc: Exception) -> None:
            logger.warning("voice_answer: %s tier failed: %s", tier, exc)
            result = self._live_result(take, card_id)
            if result is None:
                return
            result.pending.discard(tier)
            result.notes.append(_TIER_FAILED[tier].format(error=exc))
            self._refresh(result)

        self._bridge.run_in_background(op, merged, failed)

    def _live_result(self, take: int, card_id: Optional[int]) -> Optional[VoiceResult]:
        if take != self._take or card_id is None:
            return None
        return self._results.get(card_id)

    def _refresh(self, result: VoiceResult) -> None:
        self._on_change()
        if self._bridge.side() == "answer":
            self._bridge.eval(self._view.render_js(result.payload()))

    # --- state helpers --------------------------------------------------------------------
    def _abandon(self) -> None:
        """End the take: stop a recording (discarding it) and ignore its late results."""
        if self._recorder.recording:
            self._recorder.stop(lambda _data, _error: None)
        self._take += 1
        self._reset()

    def _reset(self) -> None:
        self._phase = IDLE
        self._busy = False
        self._card_id = None

    def _fail(self, message: str) -> None:
        self._reset()
        self._push(ERROR, "", message)
        self._bridge.tooltip(message, 5000)

    def _push(self, phase: str, text: str, title: str = "") -> None:
        self._button.push(ButtonState(phase, text, title))

    def _idle_state(self) -> ButtonState:
        return ButtonState(
            IDLE,
            "",
            t(
                "Answer by voice ({shortcut})",
                "Trả lời bằng giọng nói ({shortcut})",
                shortcut=self._settings.shortcut,
            ),
        )

    def _push_no_answer(self) -> None:
        self._push(
            NO_ANSWER,
            t("No answer", "Không có câu trả lời"),
            t(
                "Nothing was heard, so the answer is empty. Press {shortcut} to answer again.",
                "Không nghe thấy gì, nên câu trả lời là trống. Nhấn {shortcut} để trả lời "
                "lại.",
                shortcut=self._settings.shortcut,
            ),
        )


def _short(text: str, limit: int = 48) -> str:
    """``text`` cut to ``limit`` characters with an ellipsis, for the button's label."""
    return text if len(text) <= limit else text[: limit - 1].rstrip() + "…"
