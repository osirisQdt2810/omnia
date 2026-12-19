"""``LiveTranscription``: live only with the switch on, an endpoint's live model and the spoken
language among its live ones; an unknown model is asked in the background and taken whole this
time; the switch's payload says what it decides."""

from __future__ import annotations

from typing import Optional

from omnia.gui.shell.assistant.voice import LiveTranscription


class _Provider:
    def __init__(
        self, languages: Optional[tuple[str, ...]], model: str = "parakeet"
    ) -> None:
        self.model = model
        self._known = languages
        self.asked = 0

    def known_languages(self):
        return self._known

    def languages(self):
        self.asked += 1
        self._known = self._known or ("en",)
        return self._known


def _live(provider, *, on=True, language="en"):
    spawned: list = []
    choice = LiveTranscription(
        lambda: on,
        lambda: provider,
        language=lambda: language,
        spawn=lambda work, name: spawned.append(work),
    )
    return choice, spawned


def test_a_live_model_in_the_spoken_language_is_live():
    decision = _live(_Provider(("en",)))[0].decision()
    assert decision.live and decision.model == "parakeet" and decision.reason == ""


def test_the_switch_off_is_never_live():
    decision = _live(_Provider(("en",)), on=False)[0].decision()
    assert not decision.live and decision.reason == "live transcription is off"


def test_no_endpoint_is_never_live():
    decision = _live(None)[0].decision()
    assert not decision.live and "omnia-infer endpoint" in decision.reason


def test_an_unknown_model_is_asked_in_the_background_and_taken_whole_now():
    provider = _Provider(None)
    choice, spawned = _live(provider)

    decision = choice.decision()
    spawned.pop()()

    assert not decision.live and decision.reason.startswith("checking")
    assert provider.asked == 1 and choice.decision().live


def test_a_model_that_is_not_live_or_not_in_the_language_says_so():
    assert "does not transcribe live" in _live(_Provider(()))[0].decision().reason
    vietnamese = _live(_Provider(("en",)), language="vi")[0].decision()
    assert not vietnamese.live and "Vietnamese" in vietnamese.reason


def test_a_speech_choice_that_cannot_be_built_is_never_live():
    def broken():
        raise RuntimeError("no speech provider")

    choice = LiveTranscription(
        lambda: True, broken, language=lambda: "en", spawn=lambda work, name: work()
    )
    assert not choice.decision().live
    choice.refresh()  # logged, never raised


def test_the_payload_says_on_live_and_why():
    payload = _live(_Provider(("en",)))[0].payload()
    assert (payload["on"], payload["live"], payload["status"]) == (
        True,
        True,
        "Live with parakeet",
    )
    off = _live(_Provider(("en",)), on=False)[0].payload()
    assert off["on"] is False and off["status"] == "live transcription is off"
