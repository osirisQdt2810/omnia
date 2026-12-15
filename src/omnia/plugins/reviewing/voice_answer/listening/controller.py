"""Record → transcribe → deliver, for the card on screen (no ``aqt`` import; see the bridge).

One toggle drives it, from the shortcut or the 🎤 button:

1. **idle → recording**: Anki's own recorder opens the microphone.
2. **recording → transcribing**: the recording is handed to the configured speech provider off
   the main thread, told the card's expected answer unless "Bias recognition toward the expected
   answer" is off (:class:`~.recognition.hint.RecognitionHint`). The first use of a local model
   downloads it, under a progress dialog that says so; later ones show only "Transcribing…".
3. **delivered**, one of two ways:

   * a card with a typing box, still on its question: the transcript is typed into the box and
     (by default) submitted exactly as Enter would — so Answer Grading measures it as typed —
     and it is checked against the box's answer and the card's key phrases too, so Voice
     Answer measures it as well (the grading order decides which counts, ADR-095);
   * any other card: the transcript is kept for the answer side, where it is published to the
     template (``window.omniaVoice`` + an ``omnia:voice`` event) and shown in a small panel
     with the key-phrase check, unless the template draws it itself.

Only a card Voice Answer runs on is recorded (:meth:`VoiceController.runs_on`): on a note type
with its own entry, the ticked cards.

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
from dataclasses import replace
from typing import Any, Optional

from omnia.core.components.logs import get_logger
from omnia.core.language.i18n import message_of, shortcut_label, t
from omnia.core.reviewer.voice_input import Resolution, VoiceInput
from omnia.plugins.reviewing.voice_answer.config import VoiceAnswerSettings
from omnia.plugins.reviewing.voice_answer.feedback.take import TakeFeedback
from omnia.plugins.reviewing.voice_answer.feedback.tiers import CheckTiers
from omnia.plugins.reviewing.voice_answer.listening.recognition.hint import (
    RecognitionHint,
)
from omnia.plugins.reviewing.voice_answer.listening.spoken_typing import (
    SpokenTyping,
    TranscriptCleaner,
)
from omnia.plugins.reviewing.voice_answer.listening.voice_result import VoiceResult
from omnia.plugins.reviewing.voice_answer.matching.answer_source import (
    ModelAnswerResolver,
)
from omnia.plugins.reviewing.voice_answer.matching.checker import AnswerChecker
from omnia.plugins.reviewing.voice_answer.matching.reference import ModelAnswer
from omnia.plugins.reviewing.voice_answer.panel.record_button import (
    ButtonState,
    CardRecordButton,
    RecordButton,
)
from omnia.plugins.reviewing.voice_answer.panel.view import (
    DEFAULT_CORNER,
    IDLE,
    RECORDING,
    TRANSCRIBING,
    VoiceView,
)
from omnia.plugins.reviewing.voice_answer.reviewer.bridge import ReviewerBridge

logger = get_logger("voice_answer")

#: A recording left running is stopped and transcribed after this long: an interview answer
#: is a minute or two, and two minutes of 48 kHz stereo WAV (~23 MB) stays under the 25 MB
#: upload cap the cloud transcription APIs apply.
MAX_RECORDING_MS = 120_000
#: Qt's recorder writes its file ~0.5 s after stop, and on failure shows its own warning and
#: never calls back. Past this, the take is abandoned instead of saying "Transcribing…" for
#: ever.
STOP_WATCHDOG_MS = 10_000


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
        on_take: Called with ``(card_id, audio, language, prompt)`` for every recording whose
            transcription heard something (``prompt``: the one the check is to send,
            :meth:`RecognitionHint.check_prompt`), before it is delivered: the Pronunciation check keeps it for diagnosis. A take that failed or heard nothing is not
            handed on, in Manual and Auto mode alike.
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
        on_take: Callable[[int, bytes, str, str], None] = lambda *_take: None,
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
        self._feedback = TakeFeedback(settings, self._button, bridge)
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
        # What was heard on a card its own page answered (a choice, an order), for its back.
        self._page_heard: dict[int, str] = {}
        # The recording being transcribed and the prompt it was sent, handed to ``on_take``.
        self._recording = b""
        self._prompt = ""
        self._voice_input = voice_input
        self._on_take = on_take
        self._tiers = CheckTiers(
            settings,
            checker,
            bridge,
            live_result=self._live_result,
            refresh=self._refresh,
        )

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

    def expected_answer(self, card: Any) -> str:
        """The answer ``card`` expects as text: its typing box's field, or the model answer."""
        if card is None:
            return ""
        if self._bridge.has_typing_box(card):
            return self._bridge.typed_answer(card)
        return self.model_answer(card).text

    def recognition_hint(self, card: Any) -> RecognitionHint:
        """What the speech model is told before it hears an answer to ``card``, by the
        Recognition settings (empty when the note cannot be read)."""
        if card is None:
            return RecognitionHint()
        try:
            return RecognitionHint.for_card(
                self._settings,
                self.expected_answer(card),
                self._bridge.note_fields(card),
                self._language_of(card),
            )
        # Boundary: a note that cannot be read is transcribed without a hint.
        except Exception:
            logger.exception("voice_answer: could not read the note for the hint")
            return RecognitionHint()

    def runs_on(self, card: Any) -> bool:
        """Whether Voice Answer answers ``card`` (a ticked card, or any on an unset note type)."""
        return self._answers.runs_on(
            self._bridge.note_type(card), self._bridge.template_name(card)
        )

    def take_result(self, card: Any) -> Optional[VoiceResult]:
        """Remove and return ``card``'s result (the real answer consumes it)."""
        return self._results.pop(getattr(card, "id", None), None)  # type: ignore[arg-type]

    def question_js(self, _card: Any) -> str:
        """The button, idle, for a freshly shown question."""
        return self._button.draw(self._idle_state())

    def answer_js(self, card: Any) -> str:
        """The button, plus the result panel when this card was answered by voice.

        A card its own page answered by voice gets one line saying what was heard instead.
        """
        js = self._button.draw(self._idle_state() if self._phase == IDLE else None)
        result = self.result_for(card)
        heard = self._page_heard.get(int(getattr(card, "id", 0) or 0), "")
        if result is not None and not result.typed:
            js += self._view.render_js(result.payload())
        elif result is None and heard:
            js += self._view.heard_js(heard)
        return js

    # --- lifecycle hooks ------------------------------------------------------------------
    def on_question(self, _card: Any) -> None:
        """A question was shown: a new take, with nothing carried over."""
        self._abandon()
        self._page_heard.clear()
        if self._results:
            self._results.clear()
            self._on_change()

    def on_review_end(self) -> None:
        """Leaving the reviewer: stop listening and forget everything."""
        self._abandon()
        self._results.clear()
        self._page_heard.clear()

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
                shortcut=shortcut_label(self._settings.shortcut),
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
        if not self.runs_on(card):
            self._bridge.tooltip(
                t(
                    "Voice Answer is not set up for this card: tick it under Voice Answer → "
                    "Fields per note type.",
                    "Voice Answer chưa được thiết lập cho thẻ này: hãy tick nó trong Voice "
                    "Answer → Field theo từng note type.",
                )
            )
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
        shortcut = shortcut_label(self._settings.shortcut)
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
        self._recording = data
        hint = self._take_hint()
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
        logger.info("voice_answer: recognition prompt: %s", hint.summary)
        self._busy = True
        language = self._language
        self._bridge.run_in_background(
            lambda: hint.transcribe(provider, data, language=language),
            lambda heard: self._on_heard(take, heard[0], hint.check_prompt(heard[1])),
            lambda exc: self._on_transcribe_failed(take, exc),
            label=label,
        )

    def _on_heard(self, take: int, transcript: Any, prompt: str) -> None:
        """The transcript, and the prompt the check is to hear its take with."""
        if take == self._take:
            self._prompt = prompt
        self._on_transcribed(take, transcript)

    def _take_hint(self) -> RecognitionHint:
        """The hint for the card the take was recorded on (none once another is shown)."""
        card = self._bridge.current_card()
        if card is None or int(card.id) != self._card_id:
            return RecognitionHint()
        return self.recognition_hint(card)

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
        if text:
            # Only a take that heard something is worth checking; an empty one is an answer
            # (hands-free) but nothing to diagnose.
            self._on_take(int(card.id), self._recording, self._language, self._prompt)
        self._recording, self._prompt = b"", ""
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
                self._answered_by_page(int(card.id), text, resolution)
                return
        if on_question and self._bridge.has_typing_box(card):
            self._deliver_typed(card, text, confidence, language)
            return
        self._deliver_display(card, text, confidence, language)

    def _deliver_typed(
        self, card: Any, text: str, confidence: Optional[float], language: str
    ) -> None:
        """Type the answer into the box, and check it against the box's own answer.

        Answer Grading measures what lands in the box; Voice Answer keeps its own check of the
        same take (the card's key phrases), so either can grade and the order decides. No
        panel is drawn for it, so only the meaning tier (which can change the grade) runs.
        """
        answer = self._box_answer(card)
        checked_in = self._language_of(card) or language
        result = VoiceResult(
            int(card.id),
            text,
            confidence,
            typed=True,
            language=checked_in,
            answer=answer,
            report=self._checker.first(text, answer, checked_in),
        )
        self._results[result.card_id] = result
        self._on_change()
        if text:
            self._push(IDLE, "", t("Heard: {text}", "Đã nghe: {text}", text=text))
            self._tiers.start(card, result, self._take, self._card_id, feedback=False)
        else:
            self._feedback.no_answer()
        typed = SpokenTyping(
            self._language or language, tidy=self._settings.ignore_speech_case
        ).text_for(text, self._bridge.typed_answer(card))
        self._bridge.eval(
            self._view.fill_js(typed, self._settings.submit_after_transcribing)
        )

    def _box_answer(self, card: Any) -> ModelAnswer:
        """What a take typed into the box is checked against: the box's expected text, with
        the card's key phrases and stemming (at a Memory Stages choice the hidden box expects
        the correct option; the key phrases are still the card's own field)."""
        return replace(self.model_answer(card), text=self._bridge.typed_answer(card))

    def _answered_by_page(
        self, card_id: int, text: str, resolution: Resolution
    ) -> None:
        """The page took the answer: it picks, orders or types it, and grades it itself.

        What was heard is kept for the back, where one line says it (the Pronunciation
        check's button sits under it).
        """
        if text:
            self._page_heard[card_id] = text
        if not resolution.understood:
            self._not_understood(resolution.kind, text)
        elif text:
            self._feedback.heard(text)
        else:
            self._feedback.no_answer()

    def _not_understood(self, kind: str, text: str = "") -> None:
        """What was said answers nothing the card offers (a hook: hands-free listens again)."""
        self._feedback.not_understood(kind, text)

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
            self._feedback.heard(text)
            self._tiers.start(card, result, self._take, self._card_id)
        else:
            # Nothing to check the meaning of, nor to ask the AI about.
            self._feedback.no_answer()
        if self._bridge.side() == "answer":
            self._bridge.eval(self._view.render_js(result.payload()))
        elif self._settings.submit_after_transcribing:
            self._bridge.show_answer()

    def _language_of(self, card: Any) -> str:
        """The language answers on ``card`` are given in (``""``: let the provider detect)."""
        return self._answers.language_for(
            self._bridge.note_type(card), self._bridge.template_name(card)
        )

    def _live_result(self, take: int, card_id: Optional[int]) -> Optional[VoiceResult]:
        if take != self._take or card_id is None:
            return None
        return self._results.get(card_id)

    def _refresh(self, result: VoiceResult) -> None:
        self._on_change()
        # A typed take has no panel: the box's own comparison is what its back shows.
        if self._bridge.side() == "answer" and not result.typed:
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
        self._recording = b""
        self._prompt = ""

    def _fail(self, message: str) -> None:
        # The take is not kept for the Pronunciation check: there is nothing to diagnose.
        logger.info("voice_answer: the take failed, nothing kept: %s", message)
        self._reset()
        self._feedback.failed(message)

    def _push(self, phase: str, text: str, title: str = "") -> None:
        self._feedback.push(phase, text, title)

    def _idle_state(self) -> ButtonState:
        return self._feedback.idle_state()
