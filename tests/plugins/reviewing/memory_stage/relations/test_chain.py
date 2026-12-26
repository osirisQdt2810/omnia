"""Which card of a note waits for which (pure)."""

from __future__ import annotations

from omnia.plugins.reviewing.memory_stage.asking.template_spec import TemplateSpec
from omnia.plugins.reviewing.memory_stage.relations.chain import UnlockChain


def _chain(**after: str) -> UnlockChain:
    return UnlockChain.of(
        {
            name: TemplateSpec(name, unlocks_after=prereq)
            for name, prereq in after.items()
        }
    )


class TestUnlockChain:
    def test_prerequisites_and_dependents(self):
        chain = _chain(word2mean="", mean2word="word2mean", wordweb="mean2word")

        assert chain.prerequisite("mean2word") == "word2mean"
        assert chain.prerequisite("word2mean") is None
        assert chain.dependents("word2mean") == {"mean2word"}
        assert chain.dependents("wordweb") == frozenset()
        assert chain.gated() == {"mean2word", "wordweb"}
        assert chain.cycle() is None

    def test_a_template_after_itself_is_left_out(self):
        assert _chain(a="a").gated() == frozenset()

    def test_a_cycle_is_found(self):
        loop = _chain(a="b", b="c", c="a", d="a").cycle()
        assert loop is not None and set(loop) == {"a", "b", "c"}


class TestASeries:
    """A template that waits for every one of a numbered series ("Question *")."""

    _CHAIN = _chain(**{"Whole": "Question *", "Question 1": "", "Question 12": ""})

    def test_it_waits_for_those_the_note_has(self):
        others = ["Question 1", "Question 12", "Question two", "Questions 3", "Mock"]

        assert self._CHAIN.waits_for("Whole", others) == ("Question 1", "Question 12")
        assert self._CHAIN.waits_for("Whole", ["Mock"]) == ()
        assert self._CHAIN.dependents("Question 12") == {"Whole"}
        assert self._CHAIN.dependents("Mock") == frozenset()

    def test_it_never_waits_for_itself(self):
        chain = _chain(**{"Question 9": "Question *"})

        assert chain.waits_for("Question 9", ["Question 1", "Question 9"]) == (
            "Question 1",
        )
        assert chain.cycle() is None

    def test_a_loop_through_one_of_the_series_is_found(self):
        loop = _chain(**{"Whole": "Question *", "Question 2": "Whole"}).cycle()

        assert loop is not None and set(loop) == {"Whole", "Question 2"}
        assert self._CHAIN.cycle() is None
