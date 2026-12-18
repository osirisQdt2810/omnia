"""The Speech recognition playground: record or pick a take, transcribe it, compare two models.

The test area the other kinds have, for speech: one take (recorded with Anki's own recorder, as
Voice Answer records, or an audio file), transcribed word by word
(:meth:`STTProvider.transcribe_detailed`) by the provider and model the Speech recognition tab's
default picker shows, each word tinted by how sure the model was (a remote endpoint that gives
no word data: untinted). "Compare with" runs another choice, picked in the shared model picker
(a cloud provider, or one of the learner's own endpoints and its model), on the same take and
marks the words the two heard differently.

With an **Expected text** typed in, the take is also checked against it
(:class:`~.speech_check.SpeechCheck`): the reviewer's Pronunciation check, on this page.

The take lives in the temp folder (:class:`~omnia.core.intelligence.speech.pronunciation.TakeFile`) until the next
take or until the page is let go; nothing is written to the collection. Transcriptions run off
the Qt thread; their results come back through ``window.__sttResult``, recordings through
``window.__sttTake``. Only loaded inside Anki; every Anki-touching collaborator is injectable.
"""

from __future__ import annotations

import io
import json
import time
import wave
from collections.abc import Callable
from pathlib import Path
from typing import TYPE_CHECKING, Any, Optional

from omnia.core.components.logs import get_logger
from omnia.core.intelligence.providers.stt.contract import (
    AUDIO_EXTENSIONS,
    DetailedTranscript,
)
from omnia.core.intelligence.speech.audio.recorder import MicRecorder
from omnia.core.intelligence.speech.pronunciation import SpeechPayload, TakeFile
from omnia.core.language.i18n import Text, message_of, t, tr
from omnia.core.system import anki_compat
from omnia.gui.intelligence.settings.controllers.speech.speech_check import SpeechCheck

if TYPE_CHECKING:
    from omnia.core.intelligence.providers import ProviderHub
    from omnia.core.intelligence.providers.stt.contract import STTProvider
    from omnia.gui.intelligence.settings.context import AiSettingsContext

logger = get_logger("ai_settings")

#: The largest file the playground reads: the local server refuses bodies over 120 MB, and a
#: cloud API far less.
MAX_FILE_BYTES = 100 * 1024 * 1024
#: Which result a transcription fills: the take's, or the comparison beside it.
MAIN = "main"
COMPARE = "compare"
_AUDIO_FILTER = Text(
    "Audio (*.wav *.mp3 *.m4a *.ogg *.flac *.webm);;All files (*)",
    "Âm thanh (*.wav *.mp3 *.m4a *.ogg *.flac *.webm);;Mọi tệp (*)",
)


class SpeechTestController:
    """The ``stt_*`` ops of the AI settings page.

    Args:
        ctx: The shared AI settings context (its ``repo`` and ``eval_js``).
        recorder: Anki's recorder (``start()``, ``stop(on_done)``, ``recording``).
        take: Where the take is kept.
        build_stt: ``(provider, model) -> STTProvider``; the configured providers by default.
        run_async: ``(op, on_success, on_failure, label)``, off the Qt thread.
    """

    def __init__(
        self,
        ctx: AiSettingsContext,
        *,
        recorder: Any = None,
        take: Optional[TakeFile] = None,
        build_stt: Optional[Callable[[str, str], STTProvider]] = None,
        run_async: Optional[Callable[..., None]] = None,
    ) -> None:
        self._ctx = ctx
        self._recorder = recorder if recorder is not None else MicRecorder()
        self._take = take or TakeFile("omnia-take-stt-")
        self._build_stt = build_stt or self._configured_stt
        self._run_async = run_async or _run_in_background
        self._main: Optional[DetailedTranscript] = None
        self._check = SpeechCheck(
            providers=self._hub,
            build_stt=self._build_stt,
            push=self._push_check,
            run_async=self._run_async,
            play_audio=anki_compat.play_audio,
            take=lambda: (self._take.audio, self._take.mime),
        )
        # Bumped by every new take: a transcription of the previous one is dropped on arrival.
        self._generation = 0
        # Set once the page is let go: a recording Qt finishes writing afterwards is dropped,
        # never kept, and nothing is pushed to the webview being torn down.
        self._closed = False

    def ops(self) -> dict[str, Callable[..., Any]]:
        """The ``{op_name: handler}`` map this controller owns."""
        return {
            "stt_record": self.on_record,
            "stt_pick": self.on_pick,
            "stt_play": self.on_play,
            "stt_transcribe": self.on_transcribe,
            "stt_check": self.on_check,
            "stt_say": lambda data: self._check.say(str(data.get("text", ""))),
            "stt_probe": lambda _data: self._check.probe(),
            "stt_options": self.on_options,
        }

    def close(self) -> None:
        """The page is let go: stop a recording and delete the take, now and for good.

        Anki's recorder forgets it is recording the moment Stop is pressed, but writes the file
        a moment later: a take still being written arrives after this, and is dropped there.
        """
        self._closed = True
        self._generation += 1
        if self._recorder.recording:
            self._recorder.stop(lambda _data, _error: None)
        self._take.discard()
        self._main = None
        self._check.reset()

    # --- the take ---------------------------------------------------------------------
    def on_record(self, data: dict[str, Any]) -> dict[str, Any]:
        """``{"action": "start"}`` opens the microphone; ``"stop"`` keeps what was said.

        The recording reaches the page through ``window.__sttTake`` once Anki's recorder has
        written it.
        """
        if str(data.get("action")) == "stop":
            if not self._recorder.recording:
                return {"ok": False, "recording": False}
            self._recorder.stop(self._recorded)
            return {"ok": True, "recording": False}
        if self._recorder.recording:
            return {"ok": True, "recording": True}
        try:
            self._recorder.start()
        # Boundary: whatever the platform's recorder raises is a message for the page.
        except Exception as exc:
            logger.warning("ai_settings: could not start recording: %s", exc)
            return {
                "ok": False,
                "error": t(
                    "Could not open the microphone: {error}",
                    "Không mở được micro: {error}",
                    error=exc,
                ),
            }
        return {"ok": True, "recording": True}

    def _recorded(self, audio: bytes, error: str) -> None:
        if self._closed:
            return
        if error or not audio:
            self._push_take(
                {"error": error or t("Nothing was recorded.", "Không ghi âm được gì.")}
            )
            return
        seconds = _wav_seconds(audio)
        label = (
            t(
                "Your recording, {seconds} s",
                "Bản ghi của bạn, {seconds} giây",
                seconds=f"{seconds:.1f}",
            )
            if seconds is not None
            else t("Your recording", "Bản ghi của bạn")
        )
        self._push_take(self._keep(audio, "wav", label))

    def on_pick(self, _data: dict[str, Any]) -> dict[str, Any]:
        """Pick an audio file to transcribe instead of a recording."""
        path = anki_compat.pick_file(
            title=t("Choose an audio file", "Chọn một tệp âm thanh"),
            file_filter=_AUDIO_FILTER,
            parent=self._ctx.parent_widget(),
        )
        if not path:
            return {"ok": False}
        file = Path(path)
        try:
            # One byte past the cap is enough to know it is over, whatever the file does next.
            with file.open("rb") as handle:
                audio = handle.read(MAX_FILE_BYTES + 1)
        except OSError as exc:
            return {
                "ok": False,
                "error": t(
                    "Could not read the file: {error}",
                    "Không đọc được tệp: {error}",
                    error=exc,
                ),
            }
        if len(audio) > MAX_FILE_BYTES:
            return {
                "ok": False,
                "error": t(
                    "That file is over 100 MB; pick a shorter one.",
                    "Tệp này lớn hơn 100 MB; hãy chọn tệp ngắn hơn.",
                ),
            }
        ext = file.suffix.lstrip(".").lower()
        known = set(AUDIO_EXTENSIONS.values())
        return self._keep(audio, ext if ext in known else "wav", file.name)

    def _keep(self, audio: bytes, ext: str, label: str) -> dict[str, Any]:
        if self._closed:
            return {"ok": False}
        try:
            self._take.keep(audio, ext=ext)
        except OSError as exc:
            return {
                "ok": False,
                "error": t(
                    "Could not keep the take: {error}",
                    "Không giữ được bản ghi: {error}",
                    error=exc,
                ),
            }
        self._generation += 1
        self._main = None
        self._check.reset()
        return {"ok": True, "label": label}

    def on_play(self, _data: dict[str, Any]) -> dict[str, Any]:
        """Play the take back."""
        if not self._take.path:
            return {"ok": False}
        anki_compat.replay_audio_file(self._take.path)
        return {"ok": True}

    # --- transcription ----------------------------------------------------------------
    def on_transcribe(self, data: dict[str, Any]) -> dict[str, Any]:
        """Transcribe the take off the Qt thread; the result arrives at ``__sttResult``.

        ``{"slot": "main", "provider", "model"}`` transcribes with what the tab's default
        picker shows;
        ``{"slot": "compare", "provider", "model"}`` runs another choice on the same take,
        beside the main. Both pairs are the model picker's plain ids.
        ``expected`` (either slot) is the Expected text box: the result carries the
        Pronunciation check against it (``check``, None without one).
        """
        slot = COMPARE if data.get("slot") == COMPARE else MAIN
        if not self._take.audio:
            return {"ok": False, "error": tr(_NO_TAKE)}
        main = self._main
        if slot == COMPARE and main is None:
            return {"ok": False, "error": tr(_TRANSCRIBE_FIRST)}
        provider_name = str(data.get("provider", "") or "")
        model_name = str(data.get("model", ""))
        self._check.expect(str(data.get("expected", "")))
        try:
            stt = self._build_stt(provider_name, model_name)
            pending = stt.pending_download()
        # Boundary: an unknown provider or a config that cannot build it is a message.
        except Exception as exc:
            return {"ok": False, "error": message_of(exc)}
        audio, mime, generation = self._take.audio, self._take.mime, self._generation

        def work() -> dict[str, Any]:
            started = time.monotonic()
            detailed = stt.transcribe_detailed(audio, mime=mime)
            return self._result(slot, detailed, time.monotonic() - started, main)

        def done(result: dict[str, Any]) -> None:
            if generation != self._generation:
                return
            transcript = result.pop("_transcript")
            if slot == MAIN:
                self._main = transcript
                self._check.heard(transcript, provider_name, model_name)
            else:
                self._check.compared(transcript)
            result["check"] = self._check.payload()
            self._push_result(result)

        def failed(exc: Exception) -> None:
            if generation == self._generation:
                self._push_result(
                    {
                        "slot": slot,
                        "error": self._ctx.friendly(
                            exc, Text("Transcription failed", "Chép lời thất bại")
                        ),
                    }
                )

        label = (
            t(
                "Downloading {what} — first use only…",
                "Đang tải {what} — chỉ lần đầu…",
                what=pending,
            )
            if pending
            else t("Omnia: transcribing…", "Omnia: đang chép lời…")
        )
        self._run_async(work, done, failed, label)
        return {"ok": True, "downloading": bool(pending)}

    @staticmethod
    def _result(
        slot: str,
        detailed: DetailedTranscript,
        took: float,
        main: Optional[DetailedTranscript],
    ) -> dict[str, Any]:
        """The page's payload (built off the Qt thread: a comparison aligns every word)."""
        payload = SpeechPayload(detailed.language)
        result: dict[str, Any] = {
            "slot": slot,
            "ok": True,
            "model": detailed.model,
            # What "Compare with" offers first: "" (its own picker default) — there is no more
            # "next size up" (the local engine that had sizes moved into omnia-infer, §5.1).
            "stronger": "",
            "meta": payload.meta(detailed, took),
            "labels": payload.labels(),
            "legend": payload.legend(),
        }
        if slot == COMPARE and main is not None:
            result["main_words"], result["words"] = payload.compared(main, detailed)
        else:
            result["words"] = payload.words(detailed)
        result["_transcript"] = detailed
        return result

    def on_check(self, data: dict[str, Any]) -> dict[str, Any]:
        """The Expected text box changed: the check against it (None: nothing to check yet)."""
        return {"ok": True, "check": self._check.expect(str(data.get("expected", "")))}

    def on_options(self, data: dict[str, Any]) -> dict[str, Any]:
        """A pick of the check's own (Words or Sounds, the sounds model, the hint): the check
        as it hears the take now (a part still on its way is pushed to ``__sttCheck``).
        """
        return {"ok": True, "check": self._check.options(data)}

    def _configured_stt(self, provider: str, model: str) -> STTProvider:
        """The engine the picker shows, from this machine's settings (Omnia's default)."""
        return self._hub().stt(provider=provider, model=model)

    def _hub(self) -> ProviderHub:
        """This machine's providers (the speech engines, and the voice that reads a text)."""
        from omnia.core.intelligence.providers import ProviderHub

        return ProviderHub(config=self._ctx.repo)

    # --- pushes -----------------------------------------------------------------------
    def _push_take(self, payload: dict[str, Any]) -> None:
        self._ctx.eval_js(f"window.__sttTake({json.dumps(payload)});")

    def _push_result(self, payload: dict[str, Any]) -> None:
        self._ctx.eval_js(f"window.__sttResult({json.dumps(payload)});")

    def _push_check(self, payload: Optional[dict[str, Any]]) -> None:
        if not self._closed:
            self._ctx.eval_js(f"window.__sttCheck({json.dumps(payload)});")


_NO_TAKE = Text(
    "Record something or choose an audio file first.",
    "Hãy ghi âm hoặc chọn một tệp âm thanh trước.",
)
_TRANSCRIBE_FIRST = Text(
    "Transcribe the take first, then compare.",
    "Hãy chép lời bản ghi trước, rồi mới so sánh.",
)


def _wav_seconds(audio: bytes) -> Optional[float]:
    """The length of a WAV recording, or None when it is not one ``wave`` can read."""
    try:
        with wave.open(io.BytesIO(audio)) as clip:
            frames, rate = int(clip.getnframes()), float(clip.getframerate())
        return frames / rate
    except (wave.Error, EOFError, ZeroDivisionError):
        return None


def _run_in_background(
    op: Callable[[], Any],
    on_success: Callable[[Any], None],
    on_failure: Callable[[Exception], None],
    label: str,
) -> None:
    anki_compat.run_in_background(
        op,
        on_success=on_success,
        on_failure=on_failure,
        label=label,
        # A local model or a network call; never the collection.
        uses_collection=False,
    )
