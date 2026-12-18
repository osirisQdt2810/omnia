"""The composer's microphone: one spoken question → the box (STT only)."""

from __future__ import annotations

from omnia.core.intelligence.speech.listening import TurnUpdate
from omnia.gui.shell.assistant import ComposerMic


class _Turn:
    def __init__(self) -> None:
        self.phase = "idle"
        self.report = None
        self.cancelled = 0

    def press(self, report):
        self.report = report
        self.phase = "listening"
        report(TurnUpdate("listening"))

    def cancel(self):
        self.cancelled += 1


class TestTheMic:
    def test_a_press_listens_and_says_so(self):
        pushed: list = []
        turn = _Turn()
        mic = ComposerMic(lambda: None, lambda m, p: pushed.append((m, p)), turn=turn)

        assert mic.press() == {"phase": "listening"}
        method, payload = pushed[0]
        assert method == "mic" and payload["phase"] == "listening"
        assert payload["label"].startswith("Listening")

    def test_the_transcript_reaches_the_page(self):
        pushed: list = []
        turn = _Turn()
        mic = ComposerMic(lambda: None, lambda m, p: pushed.append(p), turn=turn)
        mic.press()

        turn.report(TurnUpdate("idle", text="what does auto flip do", done=True))

        assert pushed[-1]["text"] == "what does auto flip do" and pushed[-1]["done"]

    def test_cancel_drops_the_turn(self):
        turn = _Turn()
        mic = ComposerMic(lambda: None, lambda m, p: None, turn=turn)

        mic.cancel()

        assert turn.cancelled == 1

    def test_no_recorder_is_a_message(self, monkeypatch):
        from omnia.core.intelligence.speech.listening import DictationPipeline

        def broken(*_a, **_k):
            raise OSError("no audio here")

        monkeypatch.setattr(DictationPipeline, "in_anki", broken)

        assert ComposerMic(lambda: None, lambda m, p: None).press() == {
            "error": "no audio here"
        }
