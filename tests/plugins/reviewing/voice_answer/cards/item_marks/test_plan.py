"""Which backs need other marks (:class:`MarkPlan`)."""

from __future__ import annotations

from omnia.core.components.config.note_types import NoteTypeSettings
from omnia.plugins.reviewing.voice_answer.cards.item_marks.plan import MarkPlan
from omnia.plugins.reviewing.voice_answer.config import VoiceAnswerSettings

_BACK = "<p>{{Syn}}</p><b class=hint>≈</b>"
_MARKED = (
    '<p data-omnia-field="Syn">{{Syn}}</p>'
    '<b data-omnia-field-also="Syn" class=hint>≈</b>'
)
_VALUES = {"done_items": [{"field": "Syn", "hide_with": ["b.hint"]}]}


def _plan(**entry) -> MarkPlan:
    section = {"note_type_overrides": {"7": {"name": "Vocab", **entry}}}
    return MarkPlan(NoteTypeSettings(VoiceAnswerSettings, section))


def test_a_listed_field_and_what_hides_with_it_are_marked_whatever_hide_says():
    plan = _plan(values=_VALUES)

    assert plan.changed("7", [("Card 1", "", _BACK)]) == {"Card 1": _MARKED}


def test_a_back_marked_already_needs_nothing():
    assert _plan(values=_VALUES).changed("7", [("Card 1", "", _MARKED)]) == {}


def test_another_choice_moves_the_marks():
    plan = _plan(values={"done_items": [{"field": "Syn"}]})

    [back] = plan.changed("7", [("Card 1", "", _MARKED)]).values()
    assert "field-also" not in back and 'data-omnia-field="Syn"' in back


def test_round_twos_fields_are_marked_as_well():
    values = {
        "done_items": [{"field": "Syn"}],
        "done2_items": [{"field": "Ant", "hide_with": ["b.hint"]}, {"field": "Syn"}],
        "done2_enabled": True,
    }
    back = "<p>{{Syn}}</p><i>{{Ant}}</i><b class=hint>≈</b>"

    [marked] = _plan(values=values).changed("7", [("Card 1", "", back)]).values()
    assert marked == (
        '<p data-omnia-field="Syn">{{Syn}}</p><i data-omnia-field="Ant">{{Ant}}</i>'
        '<b data-omnia-field-also="Ant" class=hint>≈</b>'
    )


def test_round_two_off_hides_nothing_more_with_a_field_of_round_one():
    values = {
        "done_items": [{"field": "Syn"}],
        "done2_items": [{"field": "Syn", "hide_with": ["b.hint"]}],
    }

    [marked] = _plan(values=values).changed("7", [("Card 1", "", _BACK)]).values()
    assert "field-also" not in marked


def test_a_card_off_or_with_no_field_listed_is_left_alone():
    templates = [("Card 1", "", _BACK)]

    assert _plan(values=_VALUES, enabled=False).changed("7", templates) == {}
    assert _plan(values={}).changed("7", templates) == {}
    assert _plan(values=_VALUES).changed("8", templates) == {}


def test_each_card_by_its_own_settings():
    plan = _plan(
        values=_VALUES, cards={"Card 2": {"values": {"done_items": []}}}, enabled=True
    )
    templates = [("Card 1", "", _BACK), ("Card 2", "", _BACK)]

    assert list(plan.changed("7", templates)) == ["Card 1"]
