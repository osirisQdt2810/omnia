"""The reviewer bridge's reading of a card, over ``anki_compat`` (Anki faked)."""

from __future__ import annotations

from omnia.core.system import anki_compat
from omnia.plugins.reviewing.voice_answer.reviewer.bridge import ReviewerBridge
from tests.plugins.reviewing.voice_answer.voice_fakes import FakeCard


class TestTheCardAsTheResolverReadsIt:
    def test_it_carries_the_note_type_templates_fields_and_number(self, monkeypatch):
        monkeypatch.setattr(
            anki_compat, "card_template_sources", lambda card: ("{{Back}}", "{{Front}}")
        )
        monkeypatch.setattr(anki_compat, "card_note_type_name", lambda card: "Basic")
        card = FakeCard(fields={"Front": "der Hund", "Back": "the dog"}, ord=1)

        view = ReviewerBridge().card_view(card)

        assert (view.note_type, view.front, view.back, view.ordinal) == (
            "Basic",
            "{{Back}}",
            "{{Front}}",
            1,
        )
        assert dict(view.fields) == {"Front": "der Hund", "Back": "the dog"}

    def test_a_note_type_it_cannot_read_is_blank(self, monkeypatch):
        def gone(card):
            raise KeyError("gone")

        monkeypatch.setattr(anki_compat, "card_template_sources", lambda card: ("", ""))
        monkeypatch.setattr(anki_compat, "card_note_type_name", gone)

        assert ReviewerBridge().card_view(FakeCard()).note_type == ""


class TestHoldingAutoFlip:
    """Through the capability Auto Flip publishes while it is on (ADR-019), never an import."""

    def test_the_question_is_held_when_auto_flip_is_on(self):
        from omnia.core.components import services

        held: list[int] = []
        services.provide(
            "auto_flip.runtime",
            type("R", (), {"hold_question": lambda _s, cid: held.append(cid)})(),
        )
        try:
            ReviewerBridge().hold_auto_flip(7)
        finally:
            services.revoke("auto_flip.runtime")

        assert held == [7]

    def test_nothing_happens_when_auto_flip_is_off(self):
        ReviewerBridge().hold_auto_flip(7)  # no service: no error

    def test_its_failure_does_not_cost_the_answer(self):
        from omnia.core.components import services

        def broken(_self, _cid):
            raise RuntimeError("timer gone")

        services.provide(
            "auto_flip.runtime", type("R", (), {"hold_question": broken})()
        )
        try:
            ReviewerBridge().hold_auto_flip(7)
        finally:
            services.revoke("auto_flip.runtime")

    def test_the_answer_is_held_and_released_through_the_same_capability(self):
        from omnia.core.components import services

        calls: list[tuple[str, int]] = []
        runtime = type(
            "R",
            (),
            {
                "hold_answer": lambda _s, cid: calls.append(("hold", cid)),
                "release_answer": lambda _s, cid: calls.append(("release", cid)),
            },
        )()
        services.provide("auto_flip.runtime", runtime)
        try:
            ReviewerBridge().hold_auto_flip_answer(7)
            ReviewerBridge().release_auto_flip_answer(7)
        finally:
            services.revoke("auto_flip.runtime")

        assert calls == [("hold", 7), ("release", 7)]

    def test_an_auto_flip_without_the_answer_hold_is_left_alone(self):
        from omnia.core.components import services

        services.provide(
            "auto_flip.runtime", type("R", (), {"hold_question": lambda _s, _c: None})()
        )
        try:
            ReviewerBridge().hold_auto_flip_answer(7)  # an older Auto Flip: no error
        finally:
            services.revoke("auto_flip.runtime")


class TestAnsweringAsEnterDoes:
    """A "done" answers through the reviewer's own answer, at its default ease."""

    class _Reviewer:
        def __init__(self, default=None) -> None:
            self.answered: list[int] = []
            if default is not None:
                self._defaultEase = lambda: default

        def _answerCard(self, ease: int) -> None:
            self.answered.append(ease)

    def _answer(self, monkeypatch, reviewer) -> list[int]:
        import types

        monkeypatch.setattr(
            anki_compat, "main_window", lambda: types.SimpleNamespace(reviewer=reviewer)
        )
        ReviewerBridge().answer_default()
        return reviewer.answered

    def test_the_reviewers_default_ease(self, monkeypatch):
        assert self._answer(monkeypatch, self._Reviewer(default=2)) == [2]

    def test_good_when_the_reviewer_cannot_say(self, monkeypatch):
        assert self._answer(monkeypatch, self._Reviewer()) == [3]
