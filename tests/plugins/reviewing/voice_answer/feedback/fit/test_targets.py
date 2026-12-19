"""``feedback/fit/targets``: what Fit to the answer weighs, and what the scores say (pure)."""

from __future__ import annotations

import math

from omnia.plugins.reviewing.voice_answer.feedback.fit import FitMeter, FitTargets


def _scores(targets: FitTargets, ratios: dict[str, float]) -> list[float]:
    """Log-probabilities giving each candidate containing a key of ``ratios`` that share of
    what was heard (the transcript itself first, at 0)."""
    scores = [0.0]
    for text in targets.texts[1:]:
        found = [r for key, r in ratios.items() if key.lower() in text.lower()]
        scores.append(math.log(found[0]) if found else math.log(0.01))
    return scores


class TestAWordAnswer:
    def test_heard_as_another_word_is_weighed_against_the_answer(self):
        targets = FitTargets("Pounds.", ["pounce"])
        assert targets.texts == ["Pounds.", "Pounce."]
        assert targets.needed
        (meter,) = targets.meters(_scores(targets, {"pounce": 0.63}))
        assert meter.target == "pounce" and meter.heard == "Pounds."
        assert round(meter.ratio, 2) == 0.63 and not meter.phrase

    def test_before_the_scores_come_the_meter_waits(self):
        (meter,) = FitTargets("Pounds.", ["pounce"]).meters()
        assert meter.ratio is None and meter.heard == "Pounds."

    def test_an_answer_heard_as_said_is_full_without_a_score(self):
        targets = FitTargets("Pounce.", ["pounce"])
        assert not targets.needed
        assert targets.meters() == (FitMeter("pounce", ratio=1.0),)
        assert targets.meters()[0].said

    def test_a_likelier_answer_is_capped_at_full(self):
        targets = FitTargets("Pounds.", ["pounce"])
        (meter,) = targets.meters(_scores(targets, {"pounce": 2.5}))
        assert meter.ratio == 1.0 and not meter.said

    def test_of_several_accepted_answers_the_best_fitting_is_the_meter(self):
        targets = FitTargets("Big.", ["large", "huge"])
        (meter,) = targets.meters(_scores(targets, {"large": 0.2, "huge": 0.7}))
        assert meter.target == "huge"

    def test_scores_that_do_not_match_the_candidates_read_as_none(self):
        (meter,) = FitTargets("Pounds.", ["pounce"]).meters([0.0])
        assert meter.ratio is None


class TestASentenceAnswer:
    ANSWER = ["I wake up at seven and have breakfast."]
    PHRASES = ("wake up", "have breakfast", "zebra crossing")

    def test_each_key_phrase_is_its_own_meter(self):
        targets = FitTargets(
            "I wake up at seven and eat breakfast.", self.ANSWER, self.PHRASES
        )
        meters = targets.meters(_scores(targets, {"have breakfast": 0.42}))
        said, weighed, absent = meters
        assert said == FitMeter("wake up", ratio=1.0, phrase=True)
        assert weighed.target == "have breakfast" and weighed.phrase
        assert weighed.heard == "eat breakfast." and round(weighed.ratio, 2) == 0.42
        # Nothing in the transcript is like "zebra crossing": not heard, never weighed.
        assert absent == FitMeter("zebra crossing", phrase=True)

    def test_every_phrase_said_needs_no_score(self):
        targets = FitTargets(
            "I wake up at seven and have breakfast.", self.ANSWER, self.PHRASES[:2]
        )
        assert not targets.needed
        assert [m.ratio for m in targets.meters()] == [1.0, 1.0]

    def test_a_phrase_not_heard_alone_needs_no_score(self):
        targets = FitTargets("I wake up at seven.", self.ANSWER, ("zebra crossing",))
        assert not targets.needed

    def test_without_key_phrases_the_whole_answer_is_one_meter(self):
        targets = FitTargets("I wake up at seven and eat breakfast.", self.ANSWER)
        (meter,) = targets.meters(_scores(targets, {"have breakfast": 0.3}))
        assert meter.target == self.ANSWER[0] and not meter.phrase
        assert round(meter.ratio, 2) == 0.3

    def test_without_key_phrases_each_aligned_stretch_is_a_meter_too(self):
        targets = FitTargets(
            "I wake up at seven, have breakfest.", self.ANSWER, language="en"
        )
        whole, stretch = targets.meters(
            _scores(targets, {"seven and have": 0.2, "seven, have breakfast.": 0.9})
        )
        assert whole.target == self.ANSWER[0] and not whole.phrase
        assert (stretch.target, stretch.heard) == ("breakfast", "breakfest.")
        assert stretch.phrase and round(stretch.ratio, 2) == 0.9
