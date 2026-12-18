"""Each swap pair rendered on a few notes before it is saved (pure, renders faked)."""

from __future__ import annotations

from typing import Optional

from omnia.plugins.reviewing.word_mastery.rendering import RenderOutcome
from omnia.plugins.reviewing.word_mastery.stages.forms import AnswerForm
from omnia.plugins.reviewing.word_mastery.stages.plan import ShowPlan
from omnia.plugins.reviewing.word_mastery.stages.render_trial import (
    NOTES_PER_PAIR,
    RenderTrial,
)
from omnia.plugins.reviewing.word_mastery.stages.template_spec import (
    SwapPair,
    TemplateSpec,
)

_NOTES = [
    (
        i,
        {
            "Word": "resilient",
            "Definition": "able to recover",
            "Example": "She was resilient." if i % 2 else "",
            "Def audio": "[sound:d.mp3]",
            "Ex audio": "[sound:e.mp3]",
        },
    )
    for i in range(1, 7)
]
_FRONT = SwapPair("Definition", "Example")
_BACK = SwapPair("Def audio", "Ex audio")


def _spec(**values) -> TemplateSpec:
    pairs = {"front_swaps": (_FRONT,), "back_audio_swaps": (_BACK,)}
    return TemplateSpec("mean2word", answer_field="Word", **{**pairs, **values})


class _Renders:
    """Renders as a test says, and records each (note, plan)."""

    def __init__(self, outcome: Optional[RenderOutcome]) -> None:
        self.outcome = outcome
        self.asked: list[tuple[int, ShowPlan]] = []

    def __call__(self, nid: int, plan: ShowPlan) -> Optional[RenderOutcome]:
        self.asked.append((nid, plan))
        return self.outcome


def _codes(found) -> list[tuple[str, int, int]]:
    return [(w.code, dict(w.params)["count"], dict(w.params)["total"]) for w in found]


class TestWhatIsTried:
    def test_each_pair_on_the_notes_that_fill_its_target_at_the_type_level(self):
        renders = _Renders(RenderOutcome("She was _________.", "ok"))

        assert RenderTrial(renders).run(_spec(), _NOTES) == []

        fronts = [(n, p) for n, p in renders.asked if p.front_swap is not None]
        backs = [(n, p) for n, p in renders.asked if p.back_swap is not None]
        assert [n for n, _p in fronts] == [1, 3, 5]  # the notes filling Example
        assert len(backs) == 6
        assert all(p.form is AnswerForm.TYPE for _n, p in renders.asked)

    def test_at_most_a_few_notes_a_pair(self):
        notes = [(i, dict(_NOTES[0][1], Example="x")) for i in range(50)]
        renders = _Renders(RenderOutcome("x", "x"))
        RenderTrial(renders).run(_spec(back_audio_swaps=()), notes)
        assert len(renders.asked) == NOTES_PER_PAIR

    def test_a_note_with_no_card_of_the_template_is_not_counted(self):
        assert RenderTrial(_Renders(None)).run(_spec(), _NOTES) == []


class TestWhatItFinds:
    def test_a_broken_render(self):
        found = RenderTrial(_Renders(RenderOutcome(raised=True))).run(_spec(), _NOTES)
        assert _codes(found) == [("render_failed", 3, 3), ("back_render_failed", 6, 6)]
        assert all(w.blocks for w in found)

    def test_a_blank_front(self):
        found = RenderTrial(_Renders(RenderOutcome("[[type:Word]]", "ok"))).run(
            _spec(back_audio_swaps=()), _NOTES
        )
        assert _codes(found) == [("front_empty", 3, 3)] and found[0].blocks

    def test_the_answer_still_shown_is_a_warning_only_when_it_should_be_hidden(self):
        shown = _Renders(RenderOutcome("She was resilient.", "ok"))
        found = RenderTrial(shown).run(_spec(back_audio_swaps=()), _NOTES)
        assert _codes(found) == [("front_unmasked", 3, 3)] and not found[0].blocks
        unmasked = _spec(back_audio_swaps=(), swap_mask=False)
        assert RenderTrial(shown).run(unmasked, _NOTES) == []

    def test_each_finding_names_its_pair(self):
        found = RenderTrial(_Renders(RenderOutcome(raised=True))).run(_spec(), _NOTES)
        assert [dict(w.params)["field"] for w in found] == ["Example", "Ex audio"]
