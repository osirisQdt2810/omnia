"""The playground's Pronunciation check: the take against the text the learner meant to say.

The Speech recognition playground has an **Expected text** box. Once a take is transcribed,
:class:`SpeechCheck` lines that text up against what the model heard (missing, extra and
substituted words, and a score), speaks a word or the whole text in the configured TTS voice
(🔊), runs "is it me or the model?" (a synthetic voice reading the text, heard by the same
model) and counts "Compare with"'s model as the re-check. It is the reviewer's check on another
page: the state, the verdicts, the panel's payload and the window's own controls — **Listen
to** Words or Sounds, the **sounds model**, **Hint the expected answer** (the Expected text sent
as the take's prompt) and the link to 🔑 Keys where a sounds model is downloaded — are
:mod:`omnia.core.intelligence.speech.pronunciation.check`'s (``CheckOptions``,
``SoundsPicker``, ``TakeListener``), the panel ``gui/shell/kit/web/pronunciation-panel.js``.
Its picks last as long as AI settings is open; the hint starts off (the take was transcribed
without one).

Slow steps run off the Qt thread; a result for a take that was replaced meanwhile is dropped.
Each part of the take a model heard is kept for the take's life, so a switch back is instant.
Diagnostic only, and nothing is written to the collection.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any, Optional

from omnia.core.components.logs import get_logger
from omnia.core.intelligence.providers.stt.provider import (
    DetailedTranscript,
    audio_mime,
)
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
from omnia.core.language.i18n import message_of, t

logger = get_logger("ai_settings")

#: The longest text taken from the page (a few paragraphs; the aligner cuts longer): the
#: Expected text, and what 🔊 reads, so "hear it" and the probe speak the same text.
MAX_EXPECTED = 4000
#: The longest prompt the hint sends (Whisper's window takes about 450 characters).
MAX_PROMPT = 450
#: What the check is waiting for.
PROBING = "probe"
LISTENING = "open"


class SpeechCheck:
    """The check of the playground's take.

    Args:
        providers: Returns the provider hub (the TTS voice that reads a text).
        build_stt: ``(provider, model) -> STTProvider``, as the playground builds its engines.
        push: Sends a fresh panel payload to the page (``window.__sttCheck``).
        run_async: ``(op, on_success, on_failure, label)``, off the Qt thread.
        play_audio: Plays audio bytes of an extension.
        take: Returns the take, ``(audio, mime)`` (empty audio: none yet).
    """

    def __init__(
        self,
        *,
        providers: Callable[[], Any],
        build_stt: Callable[[str, str], Any],
        push: Callable[[Optional[dict[str, Any]]], None],
        run_async: Callable[..., None],
        play_audio: Callable[[bytes, str], Any],
        take: Callable[[], tuple[bytes, str]] = lambda: (b"", ""),
    ) -> None:
        self._providers = providers
        self._build_stt = build_stt
        self._push = push
        self._run_async = run_async
        self._play_audio = play_audio
        self._take = take
        self._report = CheckReport()
        self._state = CheckState()
        self._voice = CheckVoice(providers)
        self._options = CheckOptions(hint=False)
        self._sounds_picker = SoundsPicker(providers)
        self._listener = TakeListener(run_async)
        # Who heard the take, so the probe asks the same model.
        self._choice = ("", "")
        # Bumped by every new take: a late probe or clip of the previous one is dropped.
        self._generation = 0

    # --- what the playground tells it -------------------------------------------------
    def reset(self) -> None:
        """A new take (or the page let go): nothing heard yet; the expected text stays.

        The clips go too, as each reviewer check has its own voice: a page kept open for a
        whole session would otherwise hold every text it ever read aloud.
        """
        self._generation += 1
        self._state = CheckState(expected=self._state.expected)
        self._voice = CheckVoice(self._providers)
        self._listener.reset()

    def expect(self, text: str) -> Optional[dict[str, Any]]:
        """The Expected text box changed: line every transcript up against it again (heard
        again when the hint sends it, or the sounds are compared with it)."""
        self._state.expected = " ".join(str(text or "").split())[:MAX_EXPECTED]
        self._state.probe = None
        self._state.error = ""
        self._state.realign()
        if self._state.take is not None:
            self._look()
        return self.payload()

    def heard(self, transcript: DetailedTranscript, provider: str, model: str) -> None:
        """The take was transcribed by ``provider``/``model`` (the tab's default picker): the
        check's words, unless its picks ask for more (then heard off the Qt thread)."""
        state = self._state
        self._choice = (provider, model)
        state.model = transcript.model or model or provider
        self._listener.keep_words(
            (provider, model), "", Heard(transcript, None, state.model)
        )
        state.take = Heard(transcript, None, state.model).against(state.expected)
        state.probe = state.stronger = None
        state.error = ""
        self._look()

    def options(self, picks: dict[str, Any]) -> Optional[dict[str, Any]]:
        """A pick of the window (hint, listen to, sounds model): the take as it hears it now
        (at once when it was heard that way before)."""
        picked = self._options.picked(picks)
        if picked != self._options:
            self._options = picked
            if self._state.take is not None and self._state.busy != PROBING:
                self._look()
        return self.payload()

    def _look(self) -> None:
        """Show the take as the picks hear it: from what is known, else heard off the Qt
        thread (pushed once it is) while the panel says so."""
        state = self._state
        if not state.expected:
            return  # nothing to check: the panel is not drawn
        try:
            request = self._request()
        # Boundary: a provider that cannot be built is a line in the panel.
        except Exception as exc:
            state.error = message_of(exc)
            return
        generation = self._generation
        state.busy, state.error = LISTENING, ""
        state.status = t(
            "Listening to your take with {model}…",
            "Đang nghe bản ghi của bạn bằng {model}…",
            model=state.model,
        )

        def shown(heard: Heard) -> None:
            if generation == self._generation:
                self._show(heard)
                self._push(self.payload())

        heard = self._listener.listen(
            request, shown, lambda exc: self._failed(generation, exc)
        )
        if heard is not None:
            self._show(heard)

    def _show(self, heard: Heard) -> None:
        state = self._state
        state.take = heard
        if state.busy == LISTENING:
            state.busy = state.status = ""

    def _request(self) -> ListenRequest:
        """How the window's picks hear the take (built on the Qt thread)."""
        provider, model = self._choice
        audio, mime = self._take()
        sounds = self._options.sounds
        sounds_stt = (
            self._providers().stt(
                provider=sounds.provider,
                model=sounds.model,
                mode=sounds.mode,
                sounds=True,
            )
            if self._options.hears_sounds and sounds.chosen
            else None
        )
        return ListenRequest(
            mode=self._options.listens_to,
            words=self._build_stt(provider, model),
            words_key=(provider, model),
            audio=audio,
            mime=mime,
            language=self._state.language,
            expected=self._state.expected,
            model=self._state.model,
            prompt=self._options.prompt(self._state.expected[:MAX_PROMPT]),
            sounds=sounds_stt,
            sounds_key=(sounds.provider, sounds.model, sounds.mode),
        )

    def compared(self, transcript: DetailedTranscript) -> None:
        """ "Compare with" heard the same take: it is the check's re-check."""
        heard = Heard(transcript, None, transcript.model)
        self._state.stronger = heard.against(
            self._state.expected, self._state.spoken_language
        )

    def payload(self) -> Optional[dict[str, Any]]:
        """The panel, or None while there is no transcript or no expected text to check."""
        state = self._state
        if state.take is None or not state.expected:
            return None
        payload = self._report.payload(state, show_heard=False)
        # No card here: the note about a card's grade says nothing on this page.
        payload["labels"]["diagnostic"] = ""
        payload["options"] = self._options.payload(
            self._sounds_picker.payload(self._options.sounds),
            locked=state.busy == PROBING,
        )
        return payload

    # --- what the panel asks ----------------------------------------------------------
    def say(self, text: str) -> dict[str, Any]:
        """Speak ``text`` (a word, or the whole expected text) in the configured voice."""
        text = " ".join(str(text or "").split())[:MAX_EXPECTED]
        if not text:
            return {"ok": False}
        generation, language = self._generation, self._state.spoken_language

        def play(clip: tuple[bytes, str]) -> None:
            if generation == self._generation:
                self._play_audio(*clip)

        self._run_async(
            lambda: self._voice.clip(text, language),
            play,
            lambda exc: self._failed(generation, exc),
            t("Omnia: reading aloud…", "Omnia: đang đọc to…"),
        )
        return {"ok": True}

    def probe(self) -> dict[str, Any]:
        """Is it me or the model? The expected text, read by a synthetic voice, to that model."""
        state = self._state
        if state.take is None or not state.expected or state.busy:
            return {"ok": False}
        try:
            stt = self._build_stt(*self._choice)
        # Boundary: a provider that cannot be built is a line in the panel.
        except Exception as exc:
            self._failed(self._generation, exc)
            return {"ok": False}
        generation, expected = self._generation, state.expected
        language = state.spoken_language

        def work() -> Heard:
            audio, ext = self._voice.clip(expected, language)
            return Heard.listen(
                stt,
                audio,
                audio_mime(ext),
                language="",
                expected=expected,
                model=state.model,
            )

        def done(heard: Heard) -> None:
            if generation != self._generation:
                return
            state.probe = heard
            state.busy = state.status = ""
            self._push(self.payload())

        state.busy, state.error = PROBING, ""
        state.status = t(
            "Reading the expected text aloud and transcribing it with {model}…",
            "Đang đọc to câu mong đợi và chép lời lại bằng {model}…",
            model=state.model,
        )
        self._run_async(
            work,
            done,
            lambda exc: self._failed(generation, exc),
            t("Omnia: is it me or the model?…", "Omnia: do tôi hay do model?…"),
        )
        self._push(self.payload())
        return {"ok": True}

    def _failed(self, generation: int, exc: Exception) -> None:
        if generation != self._generation:
            return
        logger.warning("ai_settings: pronunciation check step failed: %s", exc)
        self._state.busy = self._state.status = ""
        self._state.error = message_of(exc)
        self._push(self.payload())
