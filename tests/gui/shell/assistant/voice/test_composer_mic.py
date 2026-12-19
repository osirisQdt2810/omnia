"""The composer's microphone: one spoken question → the box (STT only), live where it can be
(ADR-120): the press takes a live or a whole turn, the label says which and why, a tentative
text reaches the page, Esc ends a live turn and drops a whole one, and a live turn that cannot
hear the microphone live makes the next presses whole."""

from __future__ import annotations

from omnia.core.intelligence.speech.listening import TurnUpdate
from omnia.gui.shell.assistant import ComposerMic
from omnia.gui.shell.assistant.voice import LiveDecision


class _Turn:
    def __init__(self) -> None:
        self.phase = "idle"
        self.report = None
        self.presses = 0
        self.cancelled = 0
        self.stopped = 0

    def press(self, report):
        self.presses += 1
        self.report = report
        self.phase = "listening"
        report(TurnUpdate("listening"))

    def stop(self):
        self.stopped += 1

    def cancel(self):
        self.cancelled += 1


class _Live:
    language = "en"

    def __init__(self, decision: LiveDecision) -> None:
        self.decision_now = decision

    def decision(self) -> LiveDecision:
        return self.decision_now


def _mic(decision=None, **kwargs):
    pushed: list = []
    whole, live = _Turn(), _Turn()
    mic = ComposerMic(
        lambda: None,
        lambda m, p: pushed.append((m, p)),
        live=_Live(decision) if decision is not None else None,
        turn=whole,
        live_turn=live,
        **kwargs,
    )
    return mic, pushed, whole, live


class TestTheMic:
    def test_a_press_listens_and_says_so(self):
        mic, pushed, whole, _live = _mic()

        assert mic.press() == {"phase": "listening", "live": False}
        method, payload = pushed[0]
        assert method == "mic" and payload["phase"] == "listening"
        assert payload["label"].startswith("Listening") and not payload["live"]
        assert whole.presses == 1

    def test_the_transcript_reaches_the_page(self):
        mic, pushed, whole, _live = _mic()
        mic.press()

        whole.report(TurnUpdate("idle", text="what does auto flip do", done=True))

        assert (
            pushed[-1][1]["text"] == "what does auto flip do" and pushed[-1][1]["done"]
        )

    def test_a_second_press_goes_to_the_turn_in_progress(self):
        mic, _pushed, whole, live = _mic(LiveDecision(True, model="m"))
        mic.press()
        mic.press()
        assert (live.presses, whole.presses) == (2, 0)

    def test_cancel_drops_both_turns(self):
        mic, _pushed, whole, live = _mic()

        mic.cancel()

        assert (whole.cancelled, live.cancelled) == (1, 1)

    def test_no_recorder_is_a_message(self, monkeypatch):
        from omnia.core.intelligence.speech.listening import DictationPipeline

        def broken(*_a, **_k):
            raise OSError("no audio here")

        monkeypatch.setattr(DictationPipeline, "in_anki", broken)
        assert ComposerMic(lambda: None, lambda m, p: None).press() == {
            "error": "no audio here"
        }


class TestLive:
    def test_a_live_decision_takes_the_live_turn_and_says_so(self):
        mic, pushed, whole, live = _mic(LiveDecision(True, model="nemotron"))

        assert mic.press() == {"phase": "listening", "live": True}

        assert (live.presses, whole.presses) == (1, 0)
        assert pushed[0][1]["live"] and "live" in pushed[0][1]["label"]

    def test_a_tentative_text_reaches_the_page_as_tentative(self):
        mic, pushed, _whole, live = _mic(LiveDecision(True, model="m"))
        mic.press()

        live.report(TurnUpdate("recording", text="how does the", tentative=True))

        payload = pushed[-1][1]
        assert (payload["text"], payload["tentative"], payload["done"]) == (
            "how does the",
            True,
            False,
        )

    def test_a_question_not_taken_live_says_why(self):
        mic, pushed, whole, _live = _mic(
            LiveDecision(False, "m does not transcribe Vietnamese live")
        )
        mic.press()

        assert whole.presses == 1
        assert "does not transcribe Vietnamese live" in pushed[0][1]["label"]

    def test_esc_ends_a_live_turn_and_drops_a_whole_one(self):
        mic, _pushed, _whole, live = _mic(LiveDecision(True, model="m"))
        mic.press()
        mic.stop()
        assert (live.stopped, live.cancelled) == (1, 0)

        mic, _pushed, whole, _live = _mic(LiveDecision(False, "off"))
        mic.press()
        mic.stop()
        assert (whole.stopped, whole.cancelled) == (0, 1)

    def test_a_lost_live_input_makes_the_next_press_whole(self):
        mic, _pushed, whole, live = _mic(LiveDecision(True, model="m"))
        mic.press()
        live.report(
            TurnUpdate("idle", done=True, error="no live input", live_lost=True)
        )
        live.phase = "idle"

        mic.press()

        assert (live.presses, whole.presses) == (1, 1)
