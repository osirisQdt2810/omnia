"""The Pronunciation check: what the model heard in the last take, and why (no ``aqt`` import).

After a spoken answer, the answer side offers a **Pronunciation check**: the 🗣 in Anki's bottom
bar and a shortcut, both available only while a take of the card on screen is kept (no button
in the card: it pushed the card's own content down). The panel
(:class:`~..panel.pronunciation_view.PronunciationView`) works on the take the answer was transcribed from, kept in the temp folder
(:class:`~omnia.core.intelligence.speech.pronunciation.TakeFile`) only when its transcription heard something; never
in the collection, never synced:

* **replay** the take;
* the take transcribed again by the grading model, **word by word**
  (:meth:`STTProvider.transcribe_detailed`), each word tinted by how sure the model was;
* the **expected answer** lined up against it (missing, extra and substituted words marked);
  for a typing card the ``{{type:}}`` field, else the model answer Voice Answer resolves;
* **re-check** the same take with a stronger model, chosen in the shared model picker (a cloud
  provider, or one of the learner's own endpoints and its model), starting on the learner's last
  pick there (before any, the model that transcribed the take)
  (:class:`~omnia.plugins.reviewing.voice_answer.feedback.recheck_choice.RecheckChoice`);
* **hear** a word, or the whole expected answer, in the configured TTS voice;
* **is it me or the model?**: the expected answer spoken by that voice and transcribed by the
  SAME model; :class:`~omnia.core.intelligence.speech.pronunciation.PronunciationJudge` turns the evidence into a
  verdict per mismatched word;
* in **Sounds** mode (ADR-101), the take heard by the chosen sounds model too, its sounds
  against the answer's (:class:`~omnia.core.intelligence.speech.pronunciation.modes.SoundsMode`);
  the voice's reading goes through it as well, as a check on the sounds model itself;
* **Fit to the answer** (:mod:`.fit`), on every result card: how well the take fits the answer
  (or each key phrase of a long one) next to what that model heard, weighed by the card's
  Scoring model; with none chosen, one line saying where to choose one. On the take's card, a
  level picker hears the take at each Bias recognition from the card's settings
  (:class:`~.fit.FitLevels`) and links to the guide's list of models (``open_guide``);
* **↺ Re-run on this audio**: the same take heard and weighed again from the start;
* **↻ Try again**: a new take recorded in the panel (:class:`~.fit.Retake`), heard and weighed
  as the first was, so listen → say → see the fit is one row. The card's answer and grade stay
  the first take's.

The card's own speech and Scoring models hear and weigh the take
(ADR-115, :class:`~.fit.CheckCard`).

What it listens to, the sounds model and whether the take is sent the card's recognition prompt
("Hint the expected answer") are the window's own picks (the shared
:class:`~omnia.core.intelligence.speech.pronunciation.check.CheckOptions`, drawn as the AI
settings playground draws them), remembered like the re-check model
(:class:`~omnia.plugins.reviewing.voice_answer.feedback.check_options.StoredCheckOptions`). The
take is heard through the check's :class:`~omnia.core.intelligence.speech.pronunciation.check.
TakeListener`: each part (the words, the sounds) is kept for as long as the take is, so going
back to a mode is instant; a new one is heard off the Qt thread while the panel says so at
once, and once Words is shown the chosen sounds model is asked ahead, so Sounds is quick too.
The Sounds section links to AI settings → 🔑 Keys, where a sounds model is downloaded.

What it shows is :class:`~omnia.core.intelligence.speech.pronunciation.check.CheckReport`'s, the same as the speech
playground in AI settings. While the panel is open, Auto Flip's answer timer is held, through the
capability it publishes (ADR-019), and released when the panel closes.

The take outlives its card by one question: when the next question is shown it is put aside,
and a question shown right after an Undo, of the card it belongs to, takes it back. Anything
else lets it go.

Diagnostic only: nothing here reaches a result, a grade or the ease pipeline. Every
transcription (take, re-check, probe) is sent the card's recognition prompt while the window's
hint is ticked. Each re-check's result is a card of its own, the newest first. Every slow step
runs off the Qt thread; each result carries the check it belongs to, so a late one never lands
on the next card.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from typing import Any, Optional

from omnia.core.components.logs import get_logger
from omnia.core.intelligence.providers.stt.provider import audio_mime
from omnia.core.intelligence.speech.pronunciation import TakeFile
from omnia.core.intelligence.speech.pronunciation.check import (
    CheckOptions,
    CheckReport,
    CheckState,
    CheckVoice,
    Heard,
    ListenRequest,
    SoundsPicker,
    TakeListener,
)
from omnia.core.intelligence.speech.pronunciation.modes import MODES, CheckModels
from omnia.core.language.i18n import Text, message_of, t, tr
from omnia.plugins.reviewing.voice_answer.config import VoiceAnswerSettings
from omnia.plugins.reviewing.voice_answer.feedback.check_options import (
    StoredCheckOptions,
)
from omnia.plugins.reviewing.voice_answer.feedback.fit import (
    CardLevels,
    CheckCard,
    FitAnswer,
    FitLevels,
    FitScoring,
    Retake,
)
from omnia.plugins.reviewing.voice_answer.feedback.recheck_choice import RecheckChoice
from omnia.plugins.reviewing.voice_answer.feedback.recheck_picker import RecheckPicker
from omnia.plugins.reviewing.voice_answer.panel.pronunciation_view import (
    PronunciationView,
)
from omnia.plugins.reviewing.voice_answer.reviewer.bridge import ReviewerBridge

logger = get_logger("voice_answer")

#: What the panel is waiting for, one at a time.
OPENING = "open"
RECHECKING = "recheck"
PROBING = "probe"
RETAKING = "retake"
#: How a failed re-check or probe is said: by its step, never as if the take had failed.
_STEP_FAILED = {
    RECHECKING: Text("Re-check failed: {error}", "Không kiểm tra lại được: {error}"),
    PROBING: Text(
        "Is it me or the model? failed: {error}",
        "Không chạy được Do tôi hay do model?: {error}",
    ),
}
#: ↺ Re-run on this audio's words: the button and its tooltip.
_RERUN = {
    "label": Text("↺ Re-run on this audio", "↺ Chạy lại trên bản ghi này"),
    "title": Text(
        "Hear and weigh this same take again from the start, with the models and settings as "
        "they are now. ↻ Try again records a new take instead.",
        "Nghe và so lại chính bản ghi này từ đầu, với model và cài đặt hiện tại. ↻ Thử lại thì "
        "ghi một bản mới.",
    ),
}


@dataclass
class _Check(CheckState):
    """The check of one take, on one card, as the reviewer shows it."""

    card_id: int = 0
    open: bool = False
    # Bring the panel into view on its next drawing (it was opened from the bar or a key).
    reveal: bool = False
    # What the re-check picker shows (``{provider, model}``), not who heard ``stronger``.
    selected: dict[str, str] = field(default_factory=dict)
    # What the graded take's hint said of it ("accepted by acoustic check"); None: nothing.
    note: Any = None
    voice: Optional[CheckVoice] = None
    # The take as each model heard it, kept for as long as the take is.
    listener: Optional[TakeListener] = None
    # The card's key phrases (Fit to the answer weighs each of a long answer's).
    key_phrases: tuple[str, ...] = ()
    # Each transcript of the take weighed against the answer, kept for as long as the take is.
    fit: Optional[FitScoring] = None
    # The take heard at each Bias recognition (the take's card's level picker).
    levels: Optional[FitLevels] = None


class PronunciationCheck:
    """Keeps the last take and runs the Pronunciation check panel for the card on screen.

    Args:
        settings: The plugin's settings (the window's last picks).
        bridge: The reviewer operations.
        providers: Returns the plugin's provider hub (its STT choice is the grading one).
        expected: The expected answer of a card, as plain text (``""``: none).
        play_file: Plays a file through Anki's player.
        play_audio: Plays audio bytes of an extension through Anki's player.
        take: Where the take is kept.
        on_available: Told whether the card on screen can be checked now (its answer is shown
            and its take is kept): the 🗣 in the bottom bar follows it.
        width: The side panel's width in pixels, as stored.
        remember_width: Stores a width the learner dragged the panel to.
        remember_choice: Stores the model the learner last re-checked with in the panel.
        remember_options: Stores the window's other picks (hint, listen to, sounds model).
        open_keys: Opens AI settings on 🔑 Keys (where a sounds model is downloaded).
        on_panel: Told whether the panel is open: True each time it is drawn open, False
            once when it closes (the answer side's "done" listening pauses meanwhile).
        cards: What the card's own settings say (its level, hints, speech and Scoring
            models; Voice Answer's ``CardReader``), or None: the shared speech model, no
            Scoring model and no level picker.
        open_guide: Opens the guide's list of the models that read a prompt and score.
        key_phrases: The key phrases of a card.
        recorder: Voice Answer's microphone, for ↻ Try again (None: no Try again).
        recording: Whether Voice Answer is recording or transcribing an answer now.
    """

    def __init__(
        self,
        settings: VoiceAnswerSettings,
        *,
        bridge: ReviewerBridge,
        providers: Callable[[], Any],
        expected: Callable[[Any], str],
        play_file: Callable[[str], None],
        play_audio: Callable[[bytes, str], Any],
        take: Optional[TakeFile] = None,
        on_available: Callable[[bool], None] = lambda _available: None,
        width: int = 420,
        remember_width: Callable[[int], None] = lambda _width: None,
        remember_choice: Callable[[RecheckChoice], None] = lambda _choice: None,
        remember_options: Callable[[CheckOptions], None] = lambda _options: None,
        open_keys: Callable[[], None] = lambda: None,
        on_panel: Callable[[bool], None] = lambda _open: None,
        cards: Callable[[], Optional[CardLevels]] = lambda: None,
        open_guide: Callable[[], None] = lambda: None,
        key_phrases: Callable[[Any], Sequence[str]] = lambda _card: (),
        recorder: Any = None,
        recording: Callable[[], bool] = lambda: False,
    ) -> None:
        self._settings = settings
        self._card = CheckCard(cards, providers, self._run_async)
        self._open_guide = open_guide
        self._key_phrases = key_phrases
        self._retake = (
            Retake(recorder, bridge.single_shot, recording)
            if recorder is not None
            else None
        )
        self._on_panel = on_panel
        self._options = StoredCheckOptions.read(settings)
        self._remember_options = remember_options
        self._open_keys = open_keys
        self._bridge = bridge
        self._providers = providers
        self._picker = RecheckPicker(
            settings, providers, remember_choice, self._card.pin_of(bridge.current_card)
        )
        self._sounds_picker = SoundsPicker(providers)
        self._expected = expected
        self._play_file = play_file
        self._play_audio = play_audio
        self._take = take or TakeFile("omnia-take-voice-")
        self._on_available = on_available
        self._width, self._remember_width = width, remember_width
        self._view = PronunciationView()
        self._report = CheckReport()
        self._check: Optional[_Check] = None
        # The answered card's check, put aside at the next question in case it is undone.
        self._shelved: Optional[_Check] = None
        self._undone = False

    # --- the take ---------------------------------------------------------------------
    def keep(
        self,
        card_id: int,
        audio: bytes,
        language: str,
        prompt: str = "",
        note: Any = None,
    ) -> None:
        """Keep a new take of ``card_id``: a recording whose transcription heard something,
        with its card's expected answer as a ``prompt`` (``""``: none), sent by the check while
        its hint is ticked, and what grading's hint said of it (``note``: "accepted by acoustic
        check"), shown in the panel.

        Only when the card has an answer to check it against: the check lines the take up
        with what was meant, and a card with none (a back that is only a picture, a note type
        nothing names an answer field for) would keep the learner's recording for nothing.
        """
        self.forget()
        if not self._expected(self._bridge.current_card()).strip():
            logger.info(
                "voice_answer: card %s has no answer to check a take against; not kept",
                card_id,
            )
            return
        try:
            self._take.keep(audio, ext="wav", owner=card_id)
        except OSError:
            # Only the check is lost: the answer itself goes on as recorded.
            logger.exception("voice_answer: could not keep the take for the check")
            return
        self._check = _Check(
            card_id=card_id,
            language=language,
            prompt=prompt,
            note=note,
            voice=CheckVoice(self._providers),
            listener=TakeListener(self._run_async),
            fit=self._card.fit(self._bridge.current_card(), audio),
        )
        logger.info(
            "voice_answer: kept the take of card %s for the Pronunciation check "
            "(%d bytes)",
            card_id,
            len(audio),
        )
        if self._on_screen(card_id) and self._bridge.side() == "answer":
            logger.info(
                "voice_answer: Pronunciation check available (card %s)", card_id
            )
            self._on_available(True)

    def on_question(self, card: Any) -> None:
        """A question is shown: the take is put aside, or taken back after an Undo.

        Only the card the take belongs to, shown right after an Undo, takes it back; anything
        else lets the previous one go.
        """
        undone, self._undone = self._undone, False
        older, self._shelved = self._shelved, None
        self._cancel_retake()
        if self._check is not None:
            # The card just left the screen: its take waits one question, for an Undo.
            self._release(self._check)
            self._shelved, self._check = self._check, None
        elif (
            undone
            and older is not None
            and older.card_id == _id(card)
            and self._take.holds(older.card_id)
        ):
            self._restore(older)
        if undone and self._check is None:
            logger.info(
                "voice_answer: no Pronunciation check to restore after Undo: no take of "
                "card %s is kept (none was, or a later recording replaced it)",
                _id(card),
            )
        if self._check is None and self._shelved is None:
            self._take.discard()
        self._on_available(False)
        self._bridge.eval(
            self._view.remove_js()
        )  # the side panel sits outside the card

    def undone(self) -> None:
        """Anki undid a step: the next question may be the answered card shown again."""
        self._undone = True

    def forget(self) -> None:
        """Delete the take and close the check (a new take, the review or the profile ends)."""
        self._cancel_retake()
        if self._check is not None:
            self._release(self._check)
        self._take.discard()
        self._check = self._shelved = None
        self._undone = False
        self._on_available(False)
        self._bridge.eval(self._view.remove_js())

    def answer_js(self, card: Any) -> str:
        """On a card answered by voice: the panel when it was open. The check opens from the
        bottom bar's 🗣 (no button on the card itself: it pushed the card's own content down).
        """
        check = self._check
        if check is None or not self._take.holds(_id(card)):
            self._on_available(False)
            return ""
        logger.info("voice_answer: Pronunciation check available (card %s)", _id(card))
        self._on_available(True)
        js = ""
        if check.open:
            self._hold(check)
            js += self._view.render_js(self._payload(check))
        return js

    # --- what the panel asks ----------------------------------------------------------
    def toggle(self) -> None:
        """The 🗣 in the bar, or its shortcut: open the panel and bring it into view, or close it."""
        check = self._live()
        if check is not None and check.open:
            self.close()
        else:
            self.open(reveal=True)

    def open(self, *, reveal: bool = False) -> None:
        """Open the panel; the first time, transcribe the take word by word.

        Args:
            reveal: Scroll the panel into view (it was opened from outside the card).
        """
        check = self._live()
        if check is None:
            self._bridge.tooltip(
                t(
                    "No recording of this card is kept: answer it by voice first.",
                    "Không còn bản ghi của thẻ này: hãy trả lời thẻ bằng giọng nói trước.",
                )
            )
            return
        if self._bridge.side() != "answer":
            self._bridge.tooltip(
                t(
                    "Show the answer first, then check your pronunciation.",
                    "Hãy hiện đáp án trước, rồi mới kiểm tra phát âm.",
                )
            )
            return
        check.open, check.reveal = True, reveal
        card = self._bridge.current_card()
        check.expected = self._expected(card)
        check.key_phrases = tuple(self._key_phrases(card))
        self._hold(check)
        if check.levels is None:
            check.levels = self._card.levels(card, self._take.audio, check.language)
        if check.take is None and not check.busy:
            self._listen_take(check)
        self._hear_level(check)
        self._render(check)

    def close(self) -> None:
        """Close the panel; the take stays for the 🗣 (a new one recording is dropped)."""
        check = self._check
        if check is not None and check.busy == RETAKING:
            self._cancel_retake()
            check.busy = check.status = ""
        if check is not None:
            self._release(check)
        self._bridge.eval(self._view.close_js())

    def resize(self, width: object) -> None:
        """The learner dragged the panel to ``width``: keep it (clamped, a change of 8 px+)."""
        try:
            wide = PronunciationView.clamp(int(float(str(width))))
        except (TypeError, ValueError, OverflowError):
            return
        if abs(wide - self._width) >= 8:
            self._width = wide
            self._remember_width(wide)

    def replay(self) -> None:
        """Play the take back."""
        if self._live() is not None:
            self._play_file(self._take.path)

    def say(self, text: str) -> None:
        """Speak ``text`` (a word, or the expected answer) in the configured TTS voice."""
        check = self._live()
        text = " ".join(str(text or "").split())[:1000]
        if check is None or not text:
            return

        def play(clip: tuple[bytes, str]) -> None:
            # A clip that arrives after the learner moved on is not played over the next card.
            if check is self._check:
                self._play_audio(*clip)

        self._bridge.run_in_background(
            lambda: self._clip(text, check), play, lambda exc: self._failed(check, exc)
        )

    def recheck(self, provider: str, model: str, mode: str = "") -> None:
        """Transcribe the take again with the picker's choice.

        Args:
            provider: A provider id from the picker (``""``: Voice Answer's own choice).
            model: Its model (``""``: its own default).
            mode: Where an endpoint runs it (``cpu``/``gpu``), named in the request's
                ``X-Omnia-Mode``; ``""``: the server's own choice.
        """
        check = self._live()
        if check is None or check.busy:
            return
        # The webview's pick, read as a stored one is (a mode Omnia does not know is the
        # server's own choice), so the panel never echoes back what it was sent.
        picked = RecheckChoice.of(provider, model, mode)
        if picked.provider:
            self._picker.picked(picked)
        else:
            picked = self._picker.stored_choice()
        provider, chosen, mode = picked.provider, picked.model, picked.mode
        check.selected = {"provider": provider, "model": chosen, "mode": mode}
        try:
            stt = self._providers().stt(provider=provider, model=chosen, mode=mode)
            pending = stt.pending_download()
        # Boundary: a provider that cannot be built is a line in the panel.
        except Exception as exc:
            self._failed(check, exc, RECHECKING)
            return
        chosen = chosen or stt.model
        # Read now, on the Qt thread: the take may be let go before the work starts.
        audio, mime = self._take.audio, self._take.mime
        self._start(
            check,
            RECHECKING,
            t(
                "Re-checking with {model}…",
                "Đang kiểm tra lại bằng {model}…",
                model=chosen,
            ),
            pending,
            lambda: self._hear(stt, audio, mime, check, chosen, self._prompt(check)),
            lambda heard: self._rechecked(check, heard),
        )

    def _rechecked(self, check: _Check, heard: Heard) -> None:
        """A re-check heard the take: its card goes on top, and its fit is weighed."""
        check.rechecked(heard)
        self._weigh(check, heard)

    @property
    def retaking(self) -> bool:
        """Whether ↻ Try again is recording a new take (the microphone is the panel's)."""
        return self._retake is not None and self._retake.recording

    def retake(self) -> None:
        """↻ Try again: record a new take in the panel, or stop the one recording.

        The new take replaces the kept one for the check only: it is heard as the window's
        picks say and weighed against the answer, its re-checks and probe start over. The
        card's answer and grade stay the first take's.
        """
        check, retake = self._live(), self._retake
        if check is None or retake is None or not check.open:
            return
        if retake.recording:
            retake.stop()
            return
        if check.busy:
            return
        check.error = ""
        if retake.start(
            lambda audio: self._retaken(check, audio),
            lambda error: self._retake_failed(check, error),
        ):
            check.busy = RETAKING
            check.status = t(
                "Recording… say it again, then press ■ Stop.",
                "Đang ghi âm… hãy nói lại, rồi nhấn ■ Dừng.",
            )
        self._render(check)

    def _retaken(self, check: _Check, audio: bytes) -> None:
        """The new take came: kept, then heard and weighed as the first was."""
        if check is not self._check:
            return
        check.busy = check.status = ""
        try:
            self._take.keep(audio, ext="wav", owner=check.card_id)
        except OSError:
            logger.exception("voice_answer: could not keep the new take for the check")
            self.forget()
            self._bridge.tooltip(
                t("The recording could not be saved.", "Không lưu được bản ghi âm.")
            )
            return
        logger.info(
            "voice_answer: a new take of card %s for the Pronunciation check (%d bytes)",
            check.card_id,
            len(audio),
        )
        check.note = None
        self._restart(check)

    def rerun(self) -> None:
        """↺ Re-run on this audio: the kept take heard and weighed again from the start, with
        the models and settings as they are now (its re-checks and probe start over)."""
        check = self._live()
        if check is None or not check.open or check.busy:
            return
        logger.info("voice_answer: re-running the check of card %s", check.card_id)
        self._restart(check)

    def _restart(self, check: _Check) -> None:
        """Hear the kept take afresh: its words, its fit and its level (the one picked stays),
        with no re-check or probe."""
        check.take = check.probe = check.stronger = None
        check.earlier = []
        check.error = ""
        card = self._bridge.current_card()
        audio = self._take.audio
        check.fit = self._card.fit(card, audio)
        picked = check.levels.selected if check.levels is not None else ""
        check.levels = self._card.levels(card, audio, check.language, picked)
        if check.listener is not None:
            check.listener.reset()
        self._listen_take(check)
        self._hear_level(check)

    def _retake_failed(self, check: _Check, error: str) -> None:
        if check is not self._check:
            return
        if check.busy == RETAKING:
            check.busy = check.status = ""
        check.error = error
        self._render(check)

    def _cancel_retake(self) -> None:
        if self._retake is not None:
            self._retake.cancel()

    def options(self, data: dict[str, Any]) -> None:
        """The learner changed a pick of the window (hint, listen to, sounds model).

        Remembered for the next panel and session. The panel shows the take as the new picks
        hear it: at once when it was heard that way before, else as soon as it is (meanwhile it
        says so). The controls wait while a re-check or a probe runs.
        """
        picked = self._options.picked(data)
        if picked == self._options:
            return
        self._options = picked
        self._remember_options(picked)
        check = self._live()
        if (
            check is None
            or not check.open
            or check.busy in (RECHECKING, PROBING, RETAKING)
        ):
            return
        check.probe = None
        self._listen_take(check)

    def open_keys(self) -> None:
        """The Sounds section's link: AI settings on 🔑 Keys, where a sounds model is
        downloaded."""
        self._open_keys()

    def open_guide(self) -> None:
        """Fit to the answer's "Which models?": the guide's list of the models that read a
        prompt and score."""
        self._open_guide()

    def fit_level(self, level: str) -> None:
        """The learner picked a level in Fit to the answer: the take is heard at it (once),
        and its fit shown."""
        check = self._live()
        if check is None or check.levels is None or not check.levels.pick(level):
            return
        self._hear_level(check)
        self._render(check)

    def list_models(self, request: dict[str, Any]) -> None:
        """A picker asks an endpoint for its models of a kind (answered by push)."""
        from omnia.core.intelligence.providers.hub.views import ModelListRequest

        ModelListRequest(self._providers().llm_settings, self._bridge.eval)(request)

    def probe(self) -> None:
        """Is it me or the model? A synthetic voice reads the answer to the same model."""
        check = self._live()
        if check is None or check.busy or not check.expected:
            return
        try:
            stt = self._card.speech(self._bridge.current_card())
            pending = stt.pending_download()
        # Boundary: as for a re-check.
        except Exception as exc:
            self._failed(check, exc, PROBING)
            return

        sounds = self._sounds_model() if self._options.hears_sounds else None

        def work() -> Heard:
            audio, ext = self._clip(check.expected, check)
            return self._listen(
                CheckModels(stt, sounds), audio, audio_mime(ext), check, check.model
            )

        self._start(
            check,
            PROBING,
            t(
                "Reading the expected answer aloud and transcribing it with {model}…",
                "Đang đọc to đáp án và chép lời lại bằng {model}…",
                model=check.model or stt.model,
            ),
            pending,
            work,
            lambda heard: setattr(check, "probe", heard),
        )

    # --- the slow steps ---------------------------------------------------------------
    def _listen_take(self, check: _Check) -> None:
        """Show the take as the window's picks hear it: at once from what is known, else
        heard off the Qt thread while the panel says so."""
        try:
            request = self._request(check)
        # Boundary: an unknown provider or a config that cannot build it is a message.
        except Exception as exc:
            self._failed(check, exc)
            return
        check.model = request.model
        listener = check.listener
        assert listener is not None  # every kept take's check has its listener
        # Said before asking: a part heard at once (inline) clears it again.
        check.busy, check.error = OPENING, ""
        check.status = (
            t(
                "Listening to your sounds with {model}…",
                "Đang nghe các âm của bạn bằng {model}…",
                model=self._options.sounds.model,
            )
            if listener.knows_words(request)
            else t(
                "Listening to your take again, word by word, with {model}…",
                "Đang nghe lại bản ghi của bạn, từng từ một, bằng {model}…",
                model=check.model or request.words_key[0],
            )
        )
        heard = listener.listen(
            request,
            lambda result: self._heard(check, result),
            lambda exc: self._failed(check, exc, OPENING),
        )
        if heard is not None:
            self._heard(check, heard)
        elif check.busy == OPENING:
            # Still on its way: the panel says so at once, the last mode's results gone.
            check.take = None
            self._render(check)

    def _request(self, check: _Check, mode: str = "") -> ListenRequest:
        """How the take is heard with the window's picks (``mode``: another one's, for a
        prefetch). Built on the Qt thread: the take may be let go before the work starts.
        """
        stt = self._card.speech(self._bridge.current_card())
        pending = stt.pending_download()
        mode = mode or self._options.listens_to
        sounds = self._options.sounds
        return ListenRequest(
            mode=mode,
            words=stt,
            words_key=(str(getattr(stt, "name", "")), str(stt.model or "")),
            audio=self._take.audio,
            mime=self._take.mime,
            language=check.language,
            expected=check.expected,
            model=stt.model,
            prompt=self._prompt(check),
            sounds=self._sounds_model() if MODES.create(mode).hears_sounds else None,
            sounds_key=(sounds.provider, sounds.model, sounds.mode),
            label=(
                t(
                    "Downloading {what} — first use only, then everything is offline…",
                    "Đang tải {what} — chỉ lần đầu, sau đó mọi thứ chạy không cần mạng…",
                    what=pending,
                )
                if pending
                else None
            ),
        )

    def _heard(self, check: _Check, heard: Heard) -> None:
        """The take as the picks hear it: shown, then the other mode asked ahead."""
        if check is not self._check:
            return
        check.take = heard
        check.model = heard.model or check.model
        if check.busy == OPENING:
            check.busy = check.status = ""
        self._render(check)
        if check.levels is None:
            # No level picker: the take's own card weighs what was heard here.
            self._weigh(check, heard)
        self._prefetch(check)

    def _weigh(self, check: _Check, heard: Heard) -> None:
        """Fit to the answer: what ``heard`` says, weighed off the Qt thread (once per
        transcript); the panel is drawn again when it comes."""
        if check.fit is None:
            return

        def came() -> None:
            if check is self._check:
                self._render(check)

        check.fit.weigh(self._fit_answer(check), heard.transcript.text, came)

    @staticmethod
    def _fit_answer(check: _Check) -> FitAnswer:
        return FitAnswer(check.expected, check.key_phrases, check.spoken_language)

    def _hear_level(self, check: _Check) -> None:
        """Hear the take at the picked level and weigh it, unless it was (off the Qt
        thread)."""
        if check.levels is None or not check.open:
            return

        def came() -> None:
            if check is self._check:
                self._render(check)

        self._card.hear(
            check.levels,
            check.fit,
            self._fit_answer(check),
            self._bridge.current_card(),
            came,
        )

    def _prefetch(self, check: _Check) -> None:
        """Words shown and a sounds model picked: ask it now, so Sounds is quick."""
        if self._options.hears_sounds or not self._options.sounds.chosen:
            return
        if check.listener is None or not check.open:
            return
        try:
            check.listener.prefetch(self._request(check, mode="sounds"))
        # Boundary: a prefetch that cannot be built is no reason to say anything.
        except Exception:
            logger.exception("voice_answer: could not ask the sounds model ahead")

    def _run_async(
        self,
        op: Callable[[], Any],
        on_success: Callable[[Any], None],
        on_failure: Callable[[Exception], None],
        label: Optional[str] = None,
    ) -> None:
        self._bridge.run_in_background(op, on_success, on_failure, label=label)

    def _sounds_model(self) -> Any:
        """The chosen sounds model's provider (None: none chosen, or one that cannot be built:
        the Sounds section then says why)."""
        sounds = self._options.sounds
        if not sounds.chosen:
            return None
        try:
            return self._providers().stt(
                provider=sounds.provider,
                model=sounds.model,
                mode=sounds.mode,
                sounds=True,
            )
        # Boundary: a choice that cannot be built is the same line as none chosen.
        except Exception:
            logger.exception("voice_answer: could not build the sounds model")
            return None

    def _listen(
        self, models: CheckModels, audio: bytes, mime: str, check: _Check, model: str
    ) -> Heard:
        """Hear ``audio`` the way the window's Listen to says (off the Qt thread)."""
        return MODES.create(self._options.listens_to).listen(
            models,
            audio,
            mime,
            language=check.language,
            expected=check.expected,
            model=model,
            prompt=self._prompt(check),
        )

    def _prompt(self, check: _Check) -> str:
        """The prompt the check sends for ``check``'s take (none while the hint is off)."""
        return self._options.prompt(check.prompt)

    def _start(
        self,
        check: _Check,
        busy: str,
        status: str,
        pending: str,
        work: Callable[[], Heard],
        store: Callable[[Heard], None],
    ) -> None:
        """Run ``work`` off the Qt thread; ``store`` its result if the check is still live."""
        check.busy, check.status, check.error = busy, status, ""
        label = (
            t(
                "Downloading {what} — first use only, then everything is offline…",
                "Đang tải {what} — chỉ lần đầu, sau đó mọi thứ chạy không cần mạng…",
                what=pending,
            )
            if pending
            else None
        )

        def done(result: Heard) -> None:
            if check is not self._check:
                return
            store(result)
            check.busy = check.status = ""
            self._render(check)

        self._bridge.run_in_background(
            work, done, lambda exc: self._failed(check, exc, busy), label=label
        )
        self._render(check)

    @staticmethod
    def _hear(
        stt: Any, audio: bytes, mime: str, check: _Check, model: str, prompt: str
    ) -> Heard:
        """Transcribe word by word and line the expected answer up (off the Qt thread)."""
        return Heard.listen(
            stt,
            audio,
            mime,
            language=check.language,
            expected=check.expected,
            model=model,
            prompt=prompt,
        )

    @staticmethod
    def _clip(text: str, check: _Check) -> tuple[bytes, str]:
        """``text`` in the configured voice for the answer's language (off the Qt thread)."""
        assert check.voice is not None  # every kept take's check has its voice
        return check.voice.clip(text, check.spoken_language)

    def _failed(self, check: _Check, exc: Exception, step: str = "") -> None:
        """Say why a step failed; only the step that set ``busy`` may clear it.

        A 🔊 (no step) fails beside a re-check that is still downloading: the re-check stays
        busy, so its buttons stay off and its result is not raced by a second one.
        """
        if check is not self._check:
            return
        logger.warning("voice_answer: pronunciation check step failed: %s", exc)
        if step and check.busy == step:
            check.busy = check.status = ""
        named = _STEP_FAILED.get(step)
        check.error = tr(named.format(error=exc)) if named else message_of(exc)
        if check.open:
            self._render(check)
        else:
            self._bridge.tooltip(check.error, 5000)

    # --- the panel --------------------------------------------------------------------
    def _render(self, check: _Check) -> None:
        if check.open and self._bridge.side() == "answer":
            self._bridge.eval(self._view.render_js(self._payload(check)))
            check.reveal = False

    def _payload(self, check: _Check) -> dict[str, Any]:
        """What the panel draws, every sentence in the interface language."""
        payload = self._report.payload(
            check, recheck=self._picker.payload(check.selected)
        )
        payload["hint_note"] = tr(check.note) if check.note else ""
        payload["reveal"] = check.reveal
        payload["drawer"] = self._view.drawer(self._width)
        payload["options"] = self._options.payload(
            self._sounds_picker.payload(self._options.sounds),
            locked=check.busy in (RECHECKING, PROBING, RETAKING),
        )
        payload["retake"] = self._retake.payload() if self._retake is not None else None
        payload["rerun"] = {
            "label": tr(_RERUN["label"]),
            "title": tr(_RERUN["title"]),
        }
        self._fits(check, payload)
        return payload

    def _fits(self, check: _Check, payload: dict[str, Any]) -> None:
        """Each result card's Fit to the answer, under what its model heard."""
        fit = check.fit
        if fit is None:
            return
        answer = self._fit_answer(check)
        take, heard = check.take, payload.get("heard")
        if take is not None and heard is not None:
            sounds = take.sounds.check if take.sounds is not None else None
            levels = check.levels
            if levels is None:
                heard["fit"] = fit.block(answer, take.transcript.text, sounds)
            else:
                # Each level shows only its own result: the Acoustic check's heard text is
                # weighed (its meters); any other level says what it heard, and a level that
                # lacks something only says what.
                text = levels.text() if levels.lacking is None and levels.weighs else ""
                block = fit.block(answer, text, sounds) if text else None
                heard["fit"] = {
                    **(block or fit.empty()),
                    "levels": levels.payload(check.expected),
                }
        for card, result in zip(payload["rechecks"], check.rechecks, strict=True):
            card["fit"] = fit.block(answer, result.transcript.text)

    # --- Auto Flip, the take's card -----------------------------------------------------
    def _hold(self, check: _Check) -> None:
        """The panel is open: Auto Flip does not grade the card while it is read, and nothing
        listens for "done"."""
        self._bridge.hold_auto_flip_answer(check.card_id)
        self._on_panel(True)

    def _release(self, check: _Check) -> None:
        """The panel closes: Auto Flip times the answer again."""
        if check.open:
            check.open = False
            self._bridge.release_auto_flip_answer(check.card_id)
            self._on_panel(False)

    def _restore(self, check: _Check) -> None:
        """Take back the check of a card shown again by an Undo (its panel closed)."""
        check.busy = check.status = check.error = ""
        self._check = check
        logger.info(
            "voice_answer: restored the Pronunciation check of card %s after Undo",
            check.card_id,
        )

    def _on_screen(self, card_id: int) -> bool:
        return _id(self._bridge.current_card()) == card_id

    def _live(self) -> Optional[_Check]:
        """The check of the card on screen, when its take is kept."""
        check = self._check
        card = self._bridge.current_card()
        if check is None or not self._take.holds(_id(card)):
            return None
        return check


def _id(card: Any) -> Optional[int]:
    card_id = getattr(card, "id", None)
    return int(card_id) if card_id is not None else None
