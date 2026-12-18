"""The Speech recognition playground's controller: the take, transcription, comparison.

Anki's recorder, the provider and the background runner are fakes; the take is written under
``tmp_path``. What the page receives is read back from the pushed scripts.
"""

from __future__ import annotations

import io
import json
import types
import wave

import pytest

from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.intelligence.providers.stt.provider import DetailedTranscript, TimedWord
from omnia.core.intelligence.speech.pronunciation import TakeFile
from omnia.gui.intelligence.settings.controllers.speech.speech_test import (
    SpeechTestController,
)


def _wav(seconds: float = 0.5, rate: int = 16000) -> bytes:
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as clip:
        clip.setnchannels(1)
        clip.setsampwidth(2)
        clip.setframerate(rate)
        clip.writeframes(b"\x00\x00" * int(seconds * rate))
    return buffer.getvalue()


class _Recorder:
    def __init__(self, audio: bytes = b"", error: str = "", fail: bool = False) -> None:
        self.recording = False
        self._audio, self._error, self._fail = audio, error, fail

    def start(self) -> None:
        if self._fail:
            raise OSError("no input device")
        self.recording = True

    def stop(self, on_done) -> None:
        self.recording = False
        on_done(self._audio, self._error)


class _Stt:
    def __init__(self, transcript: DetailedTranscript, pending: str = "") -> None:
        self.transcript, self.pending, self.calls = transcript, pending, []

    def pending_download(self) -> str:
        return self.pending

    def transcribe_detailed(self, audio, *, mime="audio/wav", language=""):
        self.calls.append((audio, mime))
        return self.transcript


def _heard(model: str, *words: str) -> DetailedTranscript:
    return DetailedTranscript(
        " ".join(words),
        tuple(TimedWord(w, probability=0.9 if w != "taught" else 0.3) for w in words),
        language="en",
        model=model,
    )


class _Page:
    """The controller's collaborators, and what it pushed to the page."""

    def __init__(self, tmp_path, recorder=None, stts=None) -> None:
        self.pushed: list[tuple[str, dict]] = []
        self.built: list[tuple[str, str]] = []
        self.jobs: list = []
        self.stts = stts or {}
        ctx = types.SimpleNamespace(
            eval_js=self._eval,
            parent_widget=lambda: None,
            friendly=lambda exc, prefix: f"{prefix}: {exc}",
        )
        self.take = TakeFile("omnia-take-test-", tmp_path)
        self.controller = SpeechTestController(
            ctx,
            recorder=recorder or _Recorder(_wav()),
            take=self.take,
            build_stt=self._build,
            run_async=lambda op, ok, failed, label: self.jobs.append((op, ok, failed)),
        )

    def _eval(self, js: str) -> None:
        hook, _, rest = js.partition("(")
        self.pushed.append(
            (hook.removeprefix("window."), json.loads(rest[: -len(");")]))
        )

    def _build(self, provider: str, model: str):
        self.built.append((provider, model))
        found = self.stts.get(model)
        if isinstance(found, Exception):
            raise found
        return found

    def finish(self) -> None:
        """Run the queued background jobs, as Anki would, and their callbacks."""
        jobs, self.jobs = self.jobs, []
        for op, ok, failed in jobs:
            try:
                ok(op())
            except ProviderError as exc:
                failed(exc)


class TestTheTake:
    def test_recording_starts_then_stop_keeps_the_take(self, tmp_path):
        page = _Page(tmp_path)
        assert page.controller.on_record({"action": "start"}) == {
            "ok": True,
            "recording": True,
        }

        assert page.controller.on_record({"action": "stop"})["ok"] is True

        hook, payload = page.pushed[-1]
        assert hook == "__sttTake"
        assert payload == {"ok": True, "label": "Your recording, 0.5 s"}
        assert page.take.audio.startswith(b"RIFF")

    def test_a_microphone_that_will_not_open_is_a_message(self, tmp_path):
        page = _Page(tmp_path, recorder=_Recorder(fail=True))
        reply = page.controller.on_record({"action": "start"})
        assert reply["ok"] is False and "no input device" in reply["error"]

    def test_nothing_recorded_is_said(self, tmp_path):
        page = _Page(tmp_path, recorder=_Recorder(b"", "too short"))
        page.controller.on_record({"action": "start"})
        page.controller.on_record({"action": "stop"})
        assert page.pushed[-1] == ("__sttTake", {"error": "too short"})

    def test_a_picked_file_is_the_take(self, tmp_path, monkeypatch):
        from omnia.core.system import anki_compat

        song = tmp_path / "hello.mp3"
        song.write_bytes(b"ID3data")
        monkeypatch.setattr(anki_compat, "pick_file", lambda **_k: str(song))
        page = _Page(tmp_path)

        assert page.controller.on_pick({}) == {"ok": True, "label": "hello.mp3"}
        assert (page.take.audio, page.take.mime) == (b"ID3data", "audio/mpeg")

    def test_cancelling_the_picker_keeps_what_was_there(self, tmp_path, monkeypatch):
        from omnia.core.system import anki_compat

        monkeypatch.setattr(anki_compat, "pick_file", lambda **_k: "")
        assert _Page(tmp_path).controller.on_pick({}) == {"ok": False}

    def test_a_take_written_after_the_page_closed_is_dropped(self, tmp_path):
        class Late(_Recorder):
            """Anki's recorder: Stop forgets at once, the file arrives a moment later."""

            def stop(self, on_done) -> None:
                self.recording = False
                self.late = on_done

        recorder = Late(_wav())
        page = _Page(tmp_path, recorder=recorder)
        page.controller.on_record({"action": "start"})
        page.controller.on_record({"action": "stop"})
        page.controller.close()

        recorder.late(_wav(), "")

        assert page.take.path == ""
        assert list(tmp_path.glob("omnia-take-test-*")) == []
        assert page.pushed == []

    def test_a_file_over_the_cap_is_refused(self, tmp_path, monkeypatch):
        from omnia.core.system import anki_compat
        from omnia.gui.intelligence.settings.controllers.speech import speech_test

        big = tmp_path / "long.wav"
        big.write_bytes(b"x" * 11)
        monkeypatch.setattr(speech_test, "MAX_FILE_BYTES", 10)
        monkeypatch.setattr(anki_compat, "pick_file", lambda **_k: str(big))
        reply = _Page(tmp_path).controller.on_pick({})
        assert reply["ok"] is False and "100 MB" in reply["error"]

    def test_close_stops_recording_and_deletes_the_take(self, tmp_path):
        page = _Page(tmp_path)
        page.controller.on_record({"action": "start"})
        page.controller.on_record({"action": "stop"})
        page.controller.on_record({"action": "start"})
        page.controller.close()
        assert page.take.path == ""
        assert list(tmp_path.glob("omnia-take-test-*")) == []


class TestTranscription:
    def _recorded(self, tmp_path, **stts) -> _Page:
        page = _Page(tmp_path, stts=stts)
        page.controller.on_record({"action": "start"})
        page.controller.on_record({"action": "stop"})
        return page

    def test_nothing_to_transcribe_is_said(self, tmp_path):
        reply = _Page(tmp_path).controller.on_transcribe({"slot": "main"})
        assert reply["ok"] is False and "Record something" in reply["error"]

    def test_the_picker_engine_transcribes_the_take_off_the_thread(self, tmp_path):
        stt = _Stt(_heard("small.en", "I", "taught", "so"))
        page = self._recorded(tmp_path, **{"small.en": stt})

        reply = page.controller.on_transcribe(
            {"slot": "main", "provider": "faster_whisper", "model": "small.en"}
        )
        assert reply == {"ok": True, "downloading": False}
        assert stt.calls == [], "the work runs off the Qt thread"
        page.finish()

        assert page.built == [("faster_whisper", "small.en")]
        hook, result = page.pushed[-1]
        assert hook == "__sttResult"
        assert result["slot"] == "main" and result["model"] == "small.en"
        assert [(w["text"], w["band"]) for w in result["words"]] == [
            ("I", "sure"),
            ("taught", "doubtful"),
            ("so", "sure"),
        ]
        # No more "next size up" (the local engine's size ladder moved into omnia-infer, §5.1).
        assert result["stronger"] == ""
        assert "model small.en" in result["meta"]
        assert "_transcript" not in result

    def test_a_first_use_says_it_downloads(self, tmp_path):
        stt = _Stt(_heard("medium.en", "x"), pending="the speech model medium.en")
        page = self._recorded(tmp_path, **{"medium.en": stt})
        reply = page.controller.on_transcribe({"slot": "main", "model": "medium.en"})
        assert reply["downloading"] is True

    def test_compare_runs_another_engine_and_marks_the_differences(self, tmp_path):
        page = self._recorded(
            tmp_path,
            **{
                "small.en": _Stt(_heard("small.en", "I", "taught", "so")),
                "medium.en": _Stt(_heard("medium.en", "I", "thought", "so")),
            },
        )
        page.controller.on_transcribe(
            {"slot": "main", "provider": "openai", "model": "small.en"}
        )
        page.finish()

        page.controller.on_transcribe(
            {"slot": "compare", "provider": "groq", "model": "medium.en"}
        )
        page.finish()

        assert page.built[-1] == ("groq", "medium.en")
        _hook, result = page.pushed[-1]
        assert result["slot"] == "compare"
        assert [w["diff"] for w in result["main_words"]] == [False, True, False]
        assert [w["diff"] for w in result["words"]] == [False, True, False]

    def test_compare_needs_a_main_result_first(self, tmp_path):
        page = self._recorded(tmp_path)
        reply = page.controller.on_transcribe({"slot": "compare", "model": "base.en"})
        assert "Transcribe the take first" in reply["error"]

    def test_a_result_for_an_earlier_take_is_dropped(self, tmp_path):
        page = self._recorded(tmp_path, **{"small.en": _Stt(_heard("small.en", "x"))})
        page.controller.on_transcribe({"slot": "main", "model": "small.en"})
        page.controller.on_record({"action": "start"})
        page.controller.on_record({"action": "stop"})
        pushed = len(page.pushed)

        page.finish()

        assert len(page.pushed) == pushed

    def test_a_provider_failure_reaches_the_page(self, tmp_path):
        class Failing(_Stt):
            def transcribe_detailed(self, audio, *, mime="audio/wav", language=""):
                raise ProviderError("runtime not installed")

        page = self._recorded(tmp_path, **{"small.en": Failing(_heard("x"))})
        page.controller.on_transcribe({"slot": "main", "model": "small.en"})
        page.finish()
        assert page.pushed[-1] == (
            "__sttResult",
            {"slot": "main", "error": "Transcription failed: runtime not installed"},
        )

    @pytest.mark.parametrize("model", ["huge"])
    def test_a_provider_that_cannot_be_built_is_a_message(self, tmp_path, model):
        page = self._recorded(tmp_path, **{model: ProviderError("Unknown provider")})
        reply = page.controller.on_transcribe({"slot": "main", "model": model})
        assert reply == {"ok": False, "error": "Unknown provider"}


class TestThePronunciationCheck:
    """The Expected text box: each result carries the check against it."""

    def test_a_transcription_with_an_expected_text_carries_the_check(self, tmp_path):
        page = _Page(
            tmp_path, stts={"small.en": _Stt(_heard("small.en", "I", "taught", "so"))}
        )
        page.controller._keep(_wav(), "wav", "take")
        page.controller.on_transcribe(
            {
                "slot": "main",
                "provider": "",
                "model": "small.en",
                "expected": "I thought so",
            }
        )
        page.finish()
        hook, result = page.pushed[-1]
        assert hook == "__sttResult"
        assert result["check"]["expected"]["score"] == ("✗ 2 of 3 words heard right")
        assert "_transcript" not in result

    def test_without_an_expected_text_there_is_no_check(self, tmp_path):
        page = _Page(tmp_path, stts={"small.en": _Stt(_heard("small.en", "hi"))})
        page.controller._keep(_wav(), "wav", "take")
        page.controller.on_transcribe({"slot": "main", "model": "small.en"})
        page.finish()
        assert page.pushed[-1][1]["check"] is None

    def test_editing_the_text_rechecks_the_last_take(self, tmp_path):
        page = _Page(
            tmp_path, stts={"small.en": _Stt(_heard("small.en", "I", "taught", "so"))}
        )
        page.controller._keep(_wav(), "wav", "take")
        page.controller.on_transcribe({"slot": "main", "model": "small.en"})
        page.finish()
        reply = page.controller.on_check({"expected": "I taught so"})
        assert reply["check"]["expected"]["score"] == ("✓ All 3 words heard right")

    def test_its_ops_are_routed(self, tmp_path):
        ops = _Page(tmp_path).controller.ops()
        assert {"stt_check", "stt_say", "stt_probe"} <= set(ops)
