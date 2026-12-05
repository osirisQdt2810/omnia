"""The Pronunciation check: what the model heard in the last take, and why (no ``aqt`` import).

After a spoken answer, the answer side offers a **Pronunciation check** button. The panel it
opens works on the take the answer was transcribed from, kept in the temp folder
(:class:`~omnia.core.pronunciation.TakeFile`) until the next question, the end of the review or
the profile closing; never in the collection, never synced:

* **replay** the take;
* the take transcribed again by the grading model, **word by word**
  (:meth:`STTProvider.transcribe_detailed`), each word tinted by how sure the model was;
* the **expected answer** lined up against it (missing, extra and substituted words marked);
  for a typing card the ``{{type:}}`` field, else the model answer Voice Answer resolves;
* **re-check** the same take with a stronger model, chosen in the shared two-source picker:
  Builtin (a size the local engine runs) or Remote (an endpoint and its model), starting on the
  model chosen in Voice Answer's settings
  (:class:`~omnia.plugins.reviewing.voice_answer.domain.RecheckChoice`);
* **hear** a word, or the whole expected answer, in the configured TTS voice;
* **is it me or the model?**: the expected answer spoken by that voice and transcribed by the
  SAME model; :class:`~omnia.core.pronunciation.PronunciationJudge` turns the evidence into a
  verdict per mismatched word.

Diagnostic only. The grading transcription is never biased with the expected answer (no prompt,
no hotwords), and nothing here reaches a result, a grade or the ease pipeline. Every slow step
runs off the Qt thread; each result carries the check it belongs to, so a late one never lands
on the next card.
"""

from __future__ import annotations

import contextlib
import threading
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any, Optional

from omnia.core.i18n import message_of, t
from omnia.core.logging import get_logger
from omnia.core.pronunciation import (
    Alignment,
    PronunciationJudge,
    SpeechPayload,
    TakeFile,
)
from omnia.core.providers.errors import ProviderError
from omnia.core.providers.stt import (
    CLOUD_STT_MODELS,
    LOCAL_STT_MODELS,
    LOCAL_STT_PROVIDER,
    STT_REGISTRY,
)
from omnia.core.providers.stt.base import DetailedTranscript, audio_mime
from omnia.core.providers.views import ModelSources
from omnia.core.runtime.speech.sidecar import local_model_size_mb
from omnia.plugins.reviewing.voice_answer.config import VoiceAnswerSettings
from omnia.plugins.reviewing.voice_answer.domain.recheck_choice import RecheckChoice
from omnia.plugins.reviewing.voice_answer.integration.reviewer import ReviewerBridge
from omnia.plugins.reviewing.voice_answer.ui.pronunciation_view import PronunciationView

logger = get_logger("voice_answer")

#: What the panel is waiting for, one at a time.
OPENING = "open"
RECHECKING = "recheck"
PROBING = "probe"


@dataclass
class _Heard:
    """A transcript of something, the expected answer lined up against it, and who heard it.

    The model travels with its result: the panel names a transcript by the model that made it,
    never by whatever is picked in the re-check list at the time.
    """

    transcript: DetailedTranscript
    alignment: Optional[Alignment]
    model: str = ""


@dataclass
class _Check:
    """The check of one take, on one card."""

    card_id: int
    language: str
    expected: str = ""
    open: bool = False
    busy: str = ""
    status: str = ""
    error: str = ""
    model: str = ""
    take: Optional[_Heard] = None
    probe: Optional[_Heard] = None
    stronger: Optional[_Heard] = None
    # What the re-check picker shows (``{provider, model}``), not who heard ``stronger``.
    selected: dict[str, str] = field(default_factory=dict)
    # Synthesised clips by text, for this check only (a word heard twice is synthesised once).
    clips: dict[str, tuple[bytes, str]] = field(default_factory=dict)


class PronunciationCheck:
    """Keeps the last take and runs the Pronunciation check panel for the card on screen.

    Args:
        settings: The plugin's settings (the re-check model).
        bridge: The reviewer operations.
        providers: Returns the plugin's provider hub (its STT choice is the grading one).
        expected: The expected answer of a card, as plain text (``""``: none).
        play_file: Plays a file through Anki's player.
        play_audio: Plays audio bytes of an extension through Anki's player.
        cached: Whether a local model size is downloaded already.
        take: Where the take is kept.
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
        cached: Callable[[str], bool],
        take: Optional[TakeFile] = None,
    ) -> None:
        self._settings = settings
        self._bridge = bridge
        self._providers = providers
        self._expected = expected
        self._play_file = play_file
        self._play_audio = play_audio
        self._cached = cached
        self._take = take or TakeFile("omnia-take-voice-")
        self._view = PronunciationView()
        self._judge = PronunciationJudge()
        self._check: Optional[_Check] = None
        # Guards each check's clips: a clip is synthesised on a background thread.
        self._clips_lock = threading.Lock()

    # --- the take ---------------------------------------------------------------------
    def keep(self, card_id: int, audio: bytes, language: str) -> None:
        """Keep a new take of ``card_id`` (the recording a transcription was made from)."""
        self.forget()
        try:
            self._take.keep(audio, ext="wav", owner=card_id)
        except OSError:
            # Only the check is lost: the answer itself goes on as recorded.
            logger.exception("voice_answer: could not keep the take for the check")
            return
        self._check = _Check(card_id, language)
        card = self._bridge.current_card()
        if self._bridge.side() == "answer" and _id(card) == card_id:
            self._bridge.eval(self._view.button_js())

    def forget(self) -> None:
        """Delete the take and close the check (a new question, the review or profile ends)."""
        self._take.discard()
        self._check = None

    def answer_js(self, card: Any) -> str:
        """On a card answered by voice: the button, and the panel when it was open."""
        check = self._check
        if check is None or not self._take.holds(_id(card)):
            return ""
        js = self._view.button_js()
        if check.open:
            js += self._view.render_js(self._payload(check))
        return js

    # --- what the panel asks ----------------------------------------------------------
    def open(self) -> None:
        """Open the panel; the first time, transcribe the take word by word."""
        check = self._live()
        if check is None:
            self._bridge.tooltip(
                t(
                    "No recording of this card is kept: answer it by voice first.",
                    "Không còn bản ghi của thẻ này: hãy trả lời thẻ bằng giọng nói trước.",
                )
            )
            return
        check.open = True
        check.expected = self._expected(self._bridge.current_card())
        if check.take is None and not check.busy:
            self._transcribe_take(check)
        self._render(check)

    def close(self) -> None:
        """Close the panel; the take stays for the button."""
        if self._check is not None:
            self._check.open = False
        self._bridge.eval(self._view.close_js())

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

    def recheck(self, provider: str, model: str) -> None:
        """Transcribe the take again with the picker's choice: Builtin or Remote.

        Args:
            provider: A provider id from the picker (``""``: the local engine).
            model: Its model: a local size, or what a remote endpoint names (``""``: its own
                default). A local "size" this build does not have is not guessed at: the
                choice in the settings is used instead.
        """
        check = self._live()
        if check is None or check.busy:
            return
        provider = str(provider or "").strip() or LOCAL_STT_PROVIDER
        if provider == LOCAL_STT_PROVIDER and model not in LOCAL_STT_MODELS:
            stored = self._stored_choice()
            provider, chosen = stored.provider, stored.model
        else:
            chosen = str(model or "").strip()[:200]
        check.selected = {"provider": provider, "model": chosen}
        try:
            stt = self._providers().stt(provider=provider, model=chosen)
            pending = stt.pending_download()
        # Boundary: a provider that cannot be built is a line in the panel.
        except Exception as exc:
            self._failed(check, exc)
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
            lambda: self._hear(stt, audio, mime, check, chosen),
            lambda heard: setattr(check, "stronger", heard),
        )

    def list_models(self, request: dict[str, Any]) -> None:
        """The re-check picker asks an endpoint for its speech models (answered by push)."""
        from omnia.core.providers.views import ModelListRequest

        ModelListRequest(self._providers().llm_settings, self._bridge.eval)(request)

    def probe(self) -> None:
        """Is it me or the model? A synthetic voice reads the answer to the same model."""
        check = self._live()
        if check is None or check.busy or not check.expected:
            return
        try:
            stt = self._providers().stt()
            pending = stt.pending_download()
        # Boundary: as for a re-check.
        except Exception as exc:
            self._failed(check, exc)
            return

        def work() -> _Heard:
            audio, ext = self._clip(check.expected, check)
            return self._hear(stt, audio, audio_mime(ext), check, check.model)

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
    def _transcribe_take(self, check: _Check) -> None:
        try:
            stt = self._providers().stt()
            pending = stt.pending_download()
        # Boundary: an unknown provider or a config that cannot build it is a message.
        except Exception as exc:
            self._failed(check, exc)
            return
        check.model = stt.model

        def heard(result: _Heard) -> None:
            check.take = result
            check.model = result.model or check.model

        audio, mime = self._take.audio, self._take.mime
        self._start(
            check,
            OPENING,
            t(
                "Listening to your take again, word by word, with {model}…",
                "Đang nghe lại bản ghi của bạn, từng từ một, bằng {model}…",
                model=check.model or stt.name,
            ),
            pending,
            lambda: self._hear(stt, audio, mime, check, check.model),
            heard,
        )

    def _start(
        self,
        check: _Check,
        busy: str,
        status: str,
        pending: str,
        work: Callable[[], _Heard],
        store: Callable[[_Heard], None],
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

        def done(result: _Heard) -> None:
            if check is not self._check:
                return
            store(result)
            check.busy = check.status = ""
            self._render(check)

        self._bridge.run_in_background(
            work, done, lambda exc: self._failed(check, exc, busy), label=label
        )
        self._render(check)

    def _hear(
        self, stt: Any, audio: bytes, mime: str, check: _Check, model: str
    ) -> _Heard:
        """Transcribe word by word and line the expected answer up (off the Qt thread).

        Args:
            model: The model asked for, named on the result when the reply names none.
        """
        transcript = stt.transcribe_detailed(audio, mime=mime, language=check.language)
        alignment = (
            SpeechPayload(check.language or transcript.language).align(
                check.expected, transcript
            )
            if check.expected
            else None
        )
        return _Heard(transcript, alignment, transcript.model or model)

    def _clip(self, text: str, check: _Check) -> tuple[bytes, str]:
        """``text`` in the configured voice for the answer's language (off the Qt thread)."""
        with self._clips_lock:
            if text in check.clips:
                return check.clips[text]
        hub = self._providers()
        language = check.language or (
            check.take.transcript.language if check.take else ""
        )
        provider, voice = "", ""
        # No Auto-detect voice for the language: the default voice speaks it.
        with contextlib.suppress(ProviderError):
            provider, voice = hub.resolve_auto_voice(language)
        tts = hub.tts(provider=provider)
        clip = (
            tts.synthesize(text, lang=language or None, voice=voice or None),
            tts.audio_ext,
        )
        with self._clips_lock:
            check.clips[text] = clip
        return clip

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
        check.error = message_of(exc)
        if check.open:
            self._render(check)
        else:
            self._bridge.tooltip(check.error, 5000)

    # --- the panel --------------------------------------------------------------------
    def _render(self, check: _Check) -> None:
        if check.open and self._bridge.side() == "answer":
            self._bridge.eval(self._view.render_js(self._payload(check)))

    def _payload(self, check: _Check) -> dict[str, Any]:
        """What the panel draws, every sentence in the interface language."""
        take = check.take
        language = check.language or (take.transcript.language if take else "")
        words = SpeechPayload(language)
        payload: dict[str, Any] = {
            "labels": words.labels(),
            "legend": words.legend(),
            "busy": check.busy,
            "status": check.status,
            "error": check.error,
            "can_probe": bool(check.expected),
            "expected": {"text": check.expected} if check.expected else None,
            "heard": None,
            "verdicts": [],
            "recheck": self._recheck_payload(check, words),
            "probe": None,
        }
        if take is None:
            return payload
        payload["heard"] = {
            "title": t(
                "What {model} heard:", "Những gì {model} nghe được:", model=check.model
            ),
            "words": words.words(take.transcript),
            "meta": _confidence_line(take.transcript),
        }
        expected = payload["expected"]
        if take.alignment is not None and expected is not None:
            expected["rows"] = words.alignment(take.alignment)
            expected["score"] = t(
                "{matched} of {total} expected words heard as expected",
                "{matched} trên {total} từ của đáp án được nghe đúng",
                matched=take.alignment.matched,
                total=take.alignment.expected_count,
            )
            stronger = check.stronger.alignment if check.stronger else None
            probe = check.probe.alignment if check.probe else None
            payload["verdicts"] = [
                {
                    "kind": verdict.kind,
                    "word": verdict.expected,
                    "line": verdict.sentence(
                        check.model, check.stronger.model if check.stronger else ""
                    ),
                }
                for verdict in self._judge.verdicts(take.alignment, probe, stronger)
            ]
        if check.probe is not None:
            payload["probe"] = {"words": words.words(check.probe.transcript)}
        return payload

    def _recheck_payload(self, check: _Check, words: SpeechPayload) -> dict[str, Any]:
        sources = ModelSources(
            STT_REGISTRY,
            self._endpoints(),
            size_mb=local_model_size_mb,
            cached=self._cached,
            endpoint_models=self._served_speech,
            kind="stt",
            remote_models=lambda name: CLOUD_STT_MODELS.get(name, ()),
        )
        selected = check.selected
        if not selected:
            stored = self._stored_choice()
            selected = {"provider": stored.provider, "model": stored.model}
        recheck: dict[str, Any] = {
            "sources": sources.payload(),
            "labels": sources.labels(),
            "selected": selected,
            "words": None,
        }
        heard = check.stronger
        if heard is not None:
            recheck.update(
                title=t(
                    "What {model} heard:",
                    "Những gì {model} nghe được:",
                    model=heard.model,
                ),
                words=words.words(heard.transcript),
                rows=words.alignment(heard.alignment) if heard.alignment else None,
                meta=_confidence_line(heard.transcript),
            )
        return recheck

    def _endpoints(self) -> list[str]:
        """The user's own endpoints, offered as Remote (none when the hub cannot say)."""
        try:
            return list(self._providers().endpoints())
        # Boundary: the picker still offers the builtin sizes and the cloud providers.
        except Exception:
            logger.exception(
                "voice_answer: could not list the endpoints for the re-check"
            )
            return []

    def _served_speech(self, endpoint: str) -> list[str]:
        """The speech model an endpoint serves (chosen on its card), offered under it."""
        try:
            return list(self._providers().endpoint_models(endpoint, "stt"))
        # Boundary: without it the endpoint takes a typed model, as before.
        except Exception:
            logger.exception("voice_answer: could not read an endpoint's speech model")
            return []

    def _stored_choice(self) -> RecheckChoice:
        """The re-check model chosen in the settings, made explicit (``RecheckChoice``)."""
        settings = self._settings
        return RecheckChoice.stored(
            settings.recheck_provider, settings.recheck_model, self._providers()
        )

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


def _confidence_line(transcript: DetailedTranscript) -> str:
    """``"Model confidence 87% · 3.2 s of audio"``, or ``""`` when neither is known."""
    parts = []
    if transcript.confidence is not None:
        parts.append(
            t(
                "Model confidence {percent}%",
                "Độ tin cậy của model {percent}%",
                percent=round(transcript.confidence * 100),
            )
        )
    if transcript.duration is not None:
        parts.append(
            t(
                "{seconds} s of audio",
                "{seconds} giây âm thanh",
                seconds=f"{transcript.duration:.1f}",
            )
        )
    return " · ".join(parts)
