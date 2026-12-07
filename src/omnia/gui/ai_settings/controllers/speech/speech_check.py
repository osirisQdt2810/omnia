"""The playground's Pronunciation check: the take against the text the learner meant to say.

The Speech recognition playground has an **Expected text** box. Once a take is transcribed,
:class:`SpeechCheck` lines that text up against what the model heard (missing, extra and
substituted words, and a score), speaks a word or the whole text in the configured TTS voice
(🔊), runs "is it me or the model?" (a synthetic voice reading the text, heard by the same
model) and counts "Compare with"'s model as the re-check. It is the reviewer's check on another
page: the state, the verdicts and the panel's payload are
:mod:`omnia.core.intelligence.speech.pronunciation.check`'s, the panel ``gui/shell/kit/web/pronunciation-panel.js``.

Slow steps run off the Qt thread; a result for a take that was replaced meanwhile is dropped.
Diagnostic only, and nothing is written to the collection.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any, Optional

from omnia.core.components.logs import get_logger
from omnia.core.intelligence.providers.stt.base import DetailedTranscript, audio_mime
from omnia.core.intelligence.speech.pronunciation.check import (
    CheckReport,
    CheckState,
    CheckVoice,
    Heard,
)
from omnia.core.language.i18n import message_of, t

logger = get_logger("ai_settings")

#: The longest text taken from the page (a few paragraphs; the aligner cuts longer): the
#: Expected text, and what 🔊 reads, so "hear it" and the probe speak the same text.
MAX_EXPECTED = 4000
#: What the check is waiting for.
PROBING = "probe"


class SpeechCheck:
    """The check of the playground's take.

    Args:
        providers: Returns the provider hub (the TTS voice that reads a text).
        build_stt: ``(provider, model) -> STTProvider``, as the playground builds its engines.
        push: Sends a fresh panel payload to the page (``window.__sttCheck``).
        run_async: ``(op, on_success, on_failure, label)``, off the Qt thread.
        play_audio: Plays audio bytes of an extension.
    """

    def __init__(
        self,
        *,
        providers: Callable[[], Any],
        build_stt: Callable[[str, str], Any],
        push: Callable[[Optional[dict[str, Any]]], None],
        run_async: Callable[..., None],
        play_audio: Callable[[bytes, str], Any],
    ) -> None:
        self._providers = providers
        self._build_stt = build_stt
        self._push = push
        self._run_async = run_async
        self._play_audio = play_audio
        self._report = CheckReport()
        self._state = CheckState()
        self._voice = CheckVoice(providers)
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

    def expect(self, text: str) -> Optional[dict[str, Any]]:
        """The Expected text box changed: line every transcript up against it again."""
        self._state.expected = " ".join(str(text or "").split())[:MAX_EXPECTED]
        self._state.probe = None
        self._state.error = ""
        self._state.realign()
        return self.payload()

    def heard(self, transcript: DetailedTranscript, provider: str, model: str) -> None:
        """The take was transcribed by ``provider``/``model`` (the tab's default picker)."""
        state = self._state
        self._choice = (provider, model)
        state.model = transcript.model or model or provider
        state.take = Heard(transcript, None, state.model).against(state.expected)
        state.probe = state.stronger = None
        state.error = ""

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
