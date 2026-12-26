"""Fakes for Voice Answer's collaborators: the reviewer bridge, the recorder, a provider, and
hands-free's listener, audio gate and live microphone."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Optional

from omnia.core.components.config.note_types import OVERRIDES_KEY, NoteTypeSettings
from omnia.core.intelligence.providers.stt import Transcript
from omnia.core.intelligence.providers.stt.provider import (
    DetailedTranscript,
    STTProvider,
)
from omnia.plugins.reviewing.voice_answer.config import VoiceAnswerSettings
from omnia.plugins.reviewing.voice_answer.matching.answer_source import CardView

#: The wait between the card's audio ending and listening, as the default settings set it.
SETTLE_MS = round(VoiceAnswerSettings().listen_after_seconds * 1000)
#: The id of the note type every fake card is of ("Interview"), and its first card's name.
NOTE_TYPE_ID = 1001
CARD_1 = "Card 1"


def scoped_section(
    note_type: Optional[dict[str, Any]] = None,
    cards: Optional[dict[str, dict[str, Any]]] = None,
    *,
    switches: Optional[dict[str, bool]] = None,
    **section: Any,
) -> dict[str, Any]:
    """A stored Voice Answer section whose "Interview" note type (and some of its cards) has
    settings of its own, as the Note types / cards button stores them; ``switches`` stores a
    scope's on/off switch (``""``: the note type, else a card), the scope stored with no
    values of its own when ``note_type`` or ``cards`` does not give it any."""
    entry: dict[str, Any] = {"name": "Interview"}
    if note_type is not None:
        entry["values"] = note_type
    if cards:
        entry["cards"] = {name: {"values": values} for name, values in cards.items()}
    for scope, on in (switches or {}).items():
        if scope:
            stored = entry.setdefault("cards", {}).setdefault(scope, {"values": {}})
        else:
            stored = entry
            entry.setdefault("values", {})
        stored["enabled"] = on
    return {**section, OVERRIDES_KEY: {str(NOTE_TYPE_ID): entry}}


def scoped(section: dict[str, Any]) -> NoteTypeSettings[VoiceAnswerSettings]:
    """The settings each note type and card reads, from a stored ``section``."""
    return NoteTypeSettings(VoiceAnswerSettings, section)


#: A Basic card's templates: the back shows Back, which the front does not (the detected answer).
BASIC_FRONT = "{{Front}}"
BASIC_BACK = "{{FrontSide}}<hr id=answer>{{Back}}"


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
        front: str = BASIC_FRONT,
        back: str = BASIC_BACK,
        ord: int = 0,
        template: str = CARD_1,
        note_type_id: int = NOTE_TYPE_ID,
    ) -> None:
        self.id = cid
        self.ord = ord
        self.template_name = template
        self.note_type_id = note_type_id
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

    # Read by ``NoteTypeSettings.scope_of`` (through ``anki_compat``), as on a real card.
    def note_type(self):
        return {"id": self.note_type_id, "name": "Interview"}

    def template(self):
        return {"name": self.template_name}


class FakeBridge:
    """Records every reviewer effect; background work runs inline unless ``defer`` is set."""

    def __init__(self, card: Any = None, *, side: str = "question", box=False) -> None:
        self.card = card if card is not None else FakeCard()
        self.side_value = side
        self.box = box
        self.evals: list[str] = []
        self.tooltips: list[str] = []
        self.answers_shown = 0
        # Each answer given as Enter / Space would (``answer_default``).
        self.default_answers = 0
        # Each audio file played through Anki's player (``play_file``).
        self.played: list[str] = []
        # Each stop of Anki's player (``stop_audio``).
        self.stops = 0
        # The collection's media folder (None: no collection), and the names written there.
        self.media: Optional[Path] = None
        self.written: list[str] = []
        self.labels: list[Optional[str]] = []
        self.timers: list[tuple[int, Any]] = []
        self.defer = False
        self.deferred: list[tuple[Any, Any, Any]] = []
        self.holds: list[int] = []
        self.answer_holds: list[tuple[str, int]] = []
        self.note_type_name = "Interview"
        self.template = "Card 1"
        self.expected_typed = ""
        # Whether the reviewer's typing keys are held for the items' typing bar.
        self.typing_keys_held = False
        # Each comparison of a typed item asked of Anki: (expected, typed).
        self.compared: list[tuple[str, str]] = []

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

    def answer_default(self) -> None:
        self.default_answers += 1

    def tooltip(self, text: str, period_ms=None) -> None:
        self.tooltips.append(text)

    def play_file(self, path: str) -> None:
        self.played.append(path)

    def hold_typing_keys(self, held: bool) -> None:
        self.typing_keys_held = held

    def compare_typed(self, expected: str, typed: str) -> str:
        self.compared.append((expected, typed))
        return f"<code id=typeans>{typed}<br><span id=typearrow>&darr;</span><br>{expected}</code>"

    def stop_audio(self) -> None:
        self.stops += 1

    def media_dir(self) -> Path:
        if self.media is None:
            raise AttributeError("no collection")
        return self.media

    def write_media(self, name: str, data: bytes) -> str:
        (self.media_dir() / name).write_bytes(data)
        self.written.append(name)
        return name

    def run_in_background(self, op, on_success, on_failure, label=None) -> None:
        self.labels.append(label)
        if self.defer:
            self.deferred.append((op, on_success, on_failure))
            return
        _run(op, on_success, on_failure)

    def single_shot(self, milliseconds: int, callback) -> None:
        self.timers.append((milliseconds, callback))

    def run_on_main(self, callback) -> None:
        callback()

    def hold_auto_flip(self, card_id: int) -> None:
        self.holds.append(card_id)

    def hold_auto_flip_answer(self, card_id: int) -> None:
        self.answer_holds.append(("hold", card_id))

    def release_auto_flip_answer(self, card_id: int) -> None:
        self.answer_holds.append(("release", card_id))

    def has_typing_box(self, card) -> bool:
        return self.box

    def typed_answer(self, card) -> str:
        return self.expected_typed

    def note_type(self, card) -> str:
        return self.note_type_name

    def template_name(self, card) -> str:
        return self.template

    def note_fields(self, card) -> dict[str, str]:
        return dict(card.note().items())

    def card_view(self, card) -> CardView:
        return CardView(
            note_type=self.note_type(card),
            front=card.front,
            back=card.back,
            fields=self.note_fields(card),
            ordinal=card.ord,
            template=self.template_name(card),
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

    def fire_all_timers(self) -> None:
        """Every timer set so far, in the order it was set (later ones wait for a next call)."""
        pending, self.timers = self.timers, []
        for _ms, callback in pending:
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

    def __init__(
        self,
        audio: bytes = b"RIFF-audio",
        error: str = "",
        device: Any = None,
        on_close: Any = None,
    ) -> None:
        self.audio = audio
        self.error = error
        self.device = device
        # Told when a recording stops, as the real recorder's microphone closes.
        self.on_close = on_close or (lambda: None)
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
        if self.recording:
            self.on_close()
        self.recording = False
        if self.hold:
            self.held.append(on_done)
        else:
            on_done(self.audio, self.error)


class FakeSTT:
    name = "faster_whisper"
    model = "small.en"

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
        # Every prompt it was asked to send (``with_prompt``), in order.
        self.prompts: list[str] = []

    def with_prompt(self, prompt: str):
        self.prompts.append(prompt)
        return self

    def pending_download(self) -> str:
        return self.pending

    def transcribe(self, audio: bytes, *, mime="audio/wav", language=""):
        self.calls.append((audio, {"mime": mime, "language": language}))
        if self.error is not None:
            raise self.error
        return Transcript(self.text, 0.9, language or self.detected)


class PromptedStt(STTProvider):
    """Hears ``plain`` without a prompt and ``prompted`` with one; records each prompt."""

    name = "fake"

    def __init__(self, plain: Transcript, prompted: Transcript, prompt: str = ""):
        self.plain, self.prompted, self.prompt = plain, prompted, prompt
        self.heard: list[str] = []

    def with_prompt(self, prompt: str) -> STTProvider:
        twin = PromptedStt(self.plain, self.prompted, prompt)
        twin.heard = self.heard
        return twin

    def transcribe(self, audio, *, mime="audio/wav", language=""):
        self.heard.append(self.prompt)
        return self.prompted if self.prompt else self.plain


class FakeListener:
    """The turn listener: ``emit`` plays what the detector would post on the main thread."""

    def __init__(self) -> None:
        self.peak_db = -30.0
        self.starts = 0
        self.stops = 0
        self.listening = False
        self.heard_ms = 0
        self.fail_start: Optional[Exception] = None
        self.endpointing: Any = None
        self._on_event: Any = None
        self._on_error: Any = None
        self._on_meter: Any = None
        #: Where each chunk goes (an armed interim pass's), or None.
        self.on_audio: Any = None

    def start(
        self, endpointing, on_event, on_error, on_meter=None, on_audio=None
    ) -> None:
        if self.fail_start is not None:
            raise self.fail_start
        self.starts += 1
        self.listening = True
        self.endpointing = endpointing
        self._on_event, self._on_error = on_event, on_error
        self._on_meter = on_meter
        self.on_audio = on_audio

    @property
    def received_ms(self) -> int:
        return self.heard_ms

    def stop(self) -> None:
        if self.listening:
            self.stops += 1
        self.listening = False

    def emit(self, kind: str, at_ms: int = 0, reason: str = "") -> None:
        from omnia.core.intelligence.speech.listening.turn import TurnEvent

        self.heard_ms = max(self.heard_ms, at_ms)
        self._on_event(TurnEvent(kind, at_ms, reason))

    def ready(self, at_ms: int = 0) -> None:
        """The microphone sends sound and the room is measured (nothing while closed)."""
        if self.listening:
            self.emit("ready", at_ms)

    def fail(self, error: Exception) -> None:
        self._on_error(error)

    def meter(self, reading: Any) -> None:
        """Post a meter reading, as the worker does every ``METER_MS``."""
        self._on_meter(reading)

    def summary(self) -> dict:
        return {"heard_ms": self.heard_ms, "peak_db": self.peak_db}


class FakeGate:
    """The side-audio gate: a test says when the card's own audio starts and ends; the clip the
    back named just before (``own_clip``) is Omnia's, not the card's."""

    def __init__(self, *, quiet: bool = True) -> None:
        self.quiet = quiet
        self._claimed = self._own = False
        self._subscribers: list[tuple[Any, Any]] = []

    def subscribe(self, on_quiet, on_busy) -> None:
        self._subscribers.append((on_quiet, on_busy))

    @property
    def card_quiet(self) -> bool:
        return self.quiet or self._own

    def own_clip(self, path: str) -> None:
        self._claimed = True

    def audio_starts(self) -> None:
        self.quiet = False
        self._own, self._claimed = self._claimed, False
        for _on_quiet, on_busy in self._subscribers:
            on_busy()

    def audio_ends(self) -> None:
        self.quiet = True
        self._own = False
        for on_quiet, _on_busy in self._subscribers:
            on_quiet()


class FakeLiveInput:
    """The live microphone: ``send`` delivers a chunk as Qt's ``readyRead`` would."""

    def __init__(self, pcm: Any = None) -> None:
        from omnia.core.intelligence.speech.audio.pcm_format import PcmFormat

        self.pcm = pcm or PcmFormat(16000, 1)
        self.active = False
        self.starts = 0
        self.stops = 0
        self.fail_start: Optional[Exception] = None
        #: The opened microphone's name, as the live input reports it.
        self.device_name = ""
        self._on_chunk: Any = None
        self._on_stopped: Any = None

    def start(self, on_chunk, on_stopped=lambda _why: None):
        if self.fail_start is not None:
            raise self.fail_start
        self.starts += 1
        self.active = True
        self._on_chunk = on_chunk
        self._on_stopped = on_stopped
        return self.pcm

    def stop(self) -> None:
        if self.active:
            self.stops += 1
        self.active = False

    def send(self, chunk: bytes) -> None:
        self._on_chunk(chunk)

    def stop_with(self, error: str) -> None:
        """Qt stopped the stream on its own with ``error`` (a headset switching profile)."""
        self.active = False
        self._on_stopped(error)


class FakeVoiceInput:
    """The voice input seam: ``expect`` a kind for card 7, and see what was published."""

    def __init__(self) -> None:
        self.published: list[tuple[int, str, str]] = []
        self.latencies: list[Any] = []
        self._expected: dict[int, Any] = {}

    def expect(self, card_id: int, expectation) -> None:
        self._expected[card_id] = expectation

    def expected(self, card_id: int):
        return self._expected.get(card_id)

    def publish(self, card_id: int, text: str, *, language: str = "", latency_s=None):
        self.published.append((card_id, text, language))
        self.latencies.append(latency_s)
        expectation = self._expected.get(card_id)
        return expectation.resolve(text, language) if expectation else None

    def transcribe_detailed(self, audio: bytes, *, mime="audio/wav", language=""):
        """The STTProvider default: the transcript, split into words."""
        return DetailedTranscript.from_transcript(
            self.transcribe(audio, mime=mime, language=language), self.model
        )
