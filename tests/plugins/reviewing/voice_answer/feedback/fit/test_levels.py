"""``feedback/fit/levels``: the same take heard at each Bias recognition, once, from the card's
settings; a level that lacks something names it and is not heard."""

from __future__ import annotations

from omnia.core.intelligence.providers.stt.provider import Transcript
from omnia.plugins.reviewing.voice_answer.feedback.fit import FitLevels
from omnia.plugins.reviewing.voice_answer.listening.recognition import (
    HINTS,
    STRENGTHS,
    Acceptance,
    Hearing,
    HintAids,
    HintCard,
)
from omnia.plugins.reviewing.voice_answer.matching.sounds import DEFAULT_RULE
from tests.plugins.reviewing.voice_answer.feedback.fit.test_scoring import _Async


class _Stt:
    """A speech model that hears "Pounds." unless told the answer."""

    model = "whisper-base"

    def __init__(self) -> None:
        self.prompts: list[str] = []
        self.calls = 0
        self._prompt = ""

    def with_prompt(self, prompt):
        """A copy told ``prompt``, sharing this one's log (as a provider's copy is)."""
        self.prompts.append(prompt)
        told = _Stt()
        told.prompts, told._prompt, told._of = self.prompts, prompt, self
        return told

    def transcribe(self, audio, *, mime="audio/wav", language=""):
        owner = getattr(self, "_of", self)
        owner.calls += 1
        return Transcript("Pounce." if self._prompt else "Pounds.", 0.9, "en")


class _Cards:
    def __init__(self, level="full", scorer=None, context="") -> None:
        self._level = level
        self._aids = HintAids(scorer=scorer)
        self._card = HintCard(expected="pounce", language="en", context=context)

    def level(self, card):
        return self._level

    def hint(self, card, strength=None):
        return HINTS.build(strength or self._level, self._card, self._aids)

    def speech_pin(self, card):
        return {}

    def aids(self, card):
        return self._aids

    def scoring_method(self, card):
        return "words"

    def sound_rule(self, card):
        return DEFAULT_RULE


def _levels(cards=None, selected="", run=None) -> FitLevels:
    return FitLevels.read(
        cards or _Cards(),
        object(),
        "whisper-base",
        selected=selected,
        run_async=run or _Async(),
        audio=b"RIFF-take",
        language="en",
    )


class TestReading:
    def test_it_starts_on_the_card_s_own_level(self):
        assert _levels(_Cards("light")).selected == "light"

    def test_a_picked_level_is_kept(self):
        assert _levels(_Cards("light"), selected="off").selected == "off"

    def test_each_level_that_lacks_something_names_it(self):
        payload = _levels(_Cards("off")).payload()
        lacking = {row["id"]: row["missing"] for row in payload["levels"]}
        assert [row["id"] for row in payload["levels"]] == list(STRENGTHS)
        assert lacking["off"] == "" and lacking["full"] == ""
        assert lacking["acoustic"].startswith("Missing: a Scoring model.")
        assert lacking["light"].startswith("Missing: Context fields.")
        assert lacking["lead_in"].startswith("Missing: Lead-in fields.")
        assert lacking["sound_alikes"].startswith("Missing: omnia-infer.")
        assert payload["warning"].startswith("Prompts and scoring work only with some")
        assert payload["link"] == "Which models? →"


class TestHearing:
    def test_a_level_is_heard_once_with_the_card_s_hint(self):
        stt, done = _Stt(), []
        levels = _levels()
        for _ in range(2):
            levels.hear(
                lambda: _Cards().hint(None, "full"), lambda: stt, lambda: done.append(1)
            )
        assert (stt.calls, stt.prompts, done) == (1, ["pounce."], [1])
        assert levels.text() == "Pounce."
        assert levels.payload()["heard"] == "Heard at Full: “Pounce.”"

    def test_a_lacking_level_is_not_heard_and_says_why(self):
        stt = _Stt()
        levels = _levels(_Cards("light"))
        levels.hear(lambda: _Cards().hint(None, "light"), lambda: stt, lambda: None)
        assert stt.calls == 0
        payload = levels.payload()
        assert payload["missing"].startswith("Missing: Context fields.")
        assert payload["status"] == "" and payload["heard"] == ""

    def test_picking_another_level_hears_it_and_the_first_stays_known(self):
        stt = _Stt()
        levels = _levels()
        levels.hear(lambda: _Cards().hint(None, "full"), lambda: stt, lambda: None)
        assert levels.pick("off")
        levels.hear(lambda: _Cards().hint(None, "off"), lambda: stt, lambda: None)
        assert levels.text() == "Pounds."
        levels.pick("full")
        assert levels.text() == "Pounce." and stt.calls == 2

    def test_an_unknown_level_is_not_picked(self):
        levels = _levels()
        assert not levels.pick("louder") and levels.selected == "full"

    def test_on_its_way_it_says_so(self):
        run = _Async()
        run.defer = True
        levels = _levels(run=run)
        levels.hear(lambda: _Cards().hint(None, "full"), lambda: _Stt(), lambda: None)
        assert levels.payload()["status"] == "Hearing your take at Full…"

    def test_a_failure_is_its_line(self):
        def broken():
            raise RuntimeError("server down")

        levels = _levels()
        levels.hear(lambda: _Cards().hint(None, "full"), broken, lambda: None)
        assert levels.payload()["error"] == (
            "Could not hear the take at Full: server down"
        )

    def test_word_list_is_weighed_like_the_acoustic_check_and_has_no_chips(self):
        levels = _levels(_Cards("word_list", scorer=lambda a, c, lang: [0.0]))
        cards = _Cards("word_list", scorer=lambda a, c, lang: [0.0])
        levels.hear(lambda: cards.hint(None), _Stt, lambda: None)

        assert levels.weighs and levels.text() == "Pounce."
        assert levels.payload("pounce")["words"] == []

    def test_an_accepted_answer_is_weighed_as_it_was_heard(self):
        class _Accepting:
            strength = "acoustic"

            def transcribe(self, stt, audio, *, language=""):
                return Hearing(
                    Transcript("Pounce.", 0.9, "en"),
                    acceptance=Acceptance("Pounds.", 0.63),
                )

        levels = _levels(_Cards("acoustic", scorer=lambda a, c, lang: [0.0]))
        levels.hear(lambda: _Accepting(), lambda: _Stt(), lambda: None)
        assert levels.text() == "Pounds."
