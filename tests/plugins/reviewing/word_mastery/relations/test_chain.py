"""Which card of a note waits for which (pure)."""

from __future__ import annotations

from omnia.plugins.reviewing.word_mastery.relations.chain import UnlockChain
from omnia.plugins.reviewing.word_mastery.stages.template_spec import TemplateSpec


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
