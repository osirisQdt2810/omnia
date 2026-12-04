"""Fakes for Voice Answer's collaborators: the reviewer bridge, the recorder, a provider."""

from __future__ import annotations

from typing import Any, Optional

from omnia.core.providers.stt import Transcript
from omnia.plugins.voice_answer.domain.answer_source import CardView


class FakeNote:
    def __init__(self, fields: dict[str, str]) -> None:
        self._fields = fields

    def items(self):
        return list(self._fields.items())


class FakeCard:
    def __init__(
        self,
        cid: int = 7,
        fields: Optional[dict[str, str]] = None,
        *,
        front: str = "",
        back: str = "",
        ord: int = 0,
    ) -> None:
        self.id = cid
        self.ord = ord
        self.front = front
        self.back = back
        self._note = FakeNote(
            fields
            if fields is not None
            else {
                "Front": "Why train staff?",
                "Back": "Training pays off in the long run.",
                "KeyPhrases": "pay off || in the long run",
            }
        )

    def note(self):
        return self._note


class FakeBridge:
    """Records every reviewer effect; background work runs inline unless ``defer`` is set."""

    def __init__(self, card: Any = None, *, side: str = "question", box=False) -> None:
        self.card = card if card is not None else FakeCard()
        self.side_value = side
        self.box = box
        self.evals: list[str] = []
        self.tooltips: list[str] = []
        self.answers_shown = 0
        self.labels: list[Optional[str]] = []
        self.timers: list[tuple[int, Any]] = []
        self.defer = False
        self.deferred: list[tuple[Any, Any, Any]] = []

    # --- the ReviewerBridge surface ---
    def current_card(self):
        return self.card

    def side(self):
        return self.side_value

    def eval(self, js: str) -> None:
        self.evals.append(js)

    def show_answer(self) -> None:
        self.answers_shown += 1
        self.side_value = "answer"

    def tooltip(self, text: str, period_ms=None) -> None:
        self.tooltips.append(text)

    def run_in_background(self, op, on_success, on_failure, label=None) -> None:
        self.labels.append(label)
        if self.defer:
            self.deferred.append((op, on_success, on_failure))
            return
        _run(op, on_success, on_failure)

    def single_shot(self, milliseconds: int, callback) -> None:
        self.timers.append((milliseconds, callback))

    def has_typing_box(self, card) -> bool:
        return self.box

    def note_type(self, card) -> str:
        return "Interview"

    def note_fields(self, card) -> dict[str, str]:
        return dict(card.note().items())

    def card_view(self, card) -> CardView:
        return CardView(
            note_type=self.note_type(card),
            front=card.front,
            back=card.back,
            fields=self.note_fields(card),
            ordinal=card.ord,
        )

    def question_text(self, card) -> str:
        return "Why train staff?"

    # --- helpers for tests ---
    def run_deferred(self) -> None:
        pending, self.deferred = self.deferred, []
        for op, on_success, on_failure in pending:
            _run(op, on_success, on_failure)

    def fire_timers(self, milliseconds: int) -> None:
        for ms, callback in list(self.timers):
            if ms == milliseconds:
                callback()


def _run(op, on_success, on_failure) -> None:
    try:
        result = op()
    except Exception as exc:
        on_failure(exc)
        return
    on_success(result)


class FakeRecorder:
    """``stop`` answers at once with ``audio``/``error`` unless ``hold`` keeps the callback."""

    def __init__(self, audio: bytes = b"RIFF-audio", error: str = "") -> None:
        self.audio = audio
        self.error = error
        self.recording = False
        self.fail_start: Optional[Exception] = None
        self.hold = False
        self.held: list[Any] = []
        self.starts = 0
        self.stops = 0

    def start(self) -> None:
        if self.fail_start is not None:
            raise self.fail_start
        self.starts += 1
        self.recording = True

    def stop(self, on_done) -> None:
        self.stops += 1
        self.recording = False
        if self.hold:
            self.held.append(on_done)
        else:
            on_done(self.audio, self.error)


class FakeSTT:
    def __init__(
        self,
        text: str = "It will pay off.",
        *,
        pending: str = "",
        error=None,
        language: str = "",
    ) -> None:
        self.text = text
        self.detected = language
        self.pending = pending
        self.error = error
        self.calls: list[tuple[bytes, dict]] = []

    def pending_download(self) -> str:
        return self.pending

    def transcribe(self, audio: bytes, *, mime="audio/wav", language=""):
        self.calls.append((audio, {"mime": mime, "language": language}))
        if self.error is not None:
            raise self.error
        return Transcript(self.text, 0.9, language or self.detected)
