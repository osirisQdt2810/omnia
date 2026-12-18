"""The reviewer shims: a value written into the custom data an answer saves."""

from __future__ import annotations

import json
import types

from omnia.core.system import anki_compat


def _reviewer(current: str = "", good: str = "") -> types.SimpleNamespace:
    states = types.SimpleNamespace(
        current=types.SimpleNamespace(custom_data=current),
        again=types.SimpleNamespace(custom_data=""),
        hard=types.SimpleNamespace(custom_data=""),
        good=types.SimpleNamespace(custom_data=good),
        easy=types.SimpleNamespace(custom_data=""),
    )
    return types.SimpleNamespace(_v3=types.SimpleNamespace(states=states))


class TestStageAnswerCustomData:
    def test_the_chosen_states_data_keeps_the_cards_other_keys(self):
        reviewer = _reviewer(current='{"omwl":"x"}')
        assert anki_compat.stage_answer_custom_data(reviewer, 3, "omwv", "a2j")
        states = reviewer._v3.states
        assert json.loads(states.good.custom_data) == {"omwl": "x", "omwv": "a2j"}
        assert states.again.custom_data == ""

    def test_a_deck_scripts_own_state_data_is_kept(self):
        reviewer = _reviewer(current='{"a":1}', good='{"b":2}')
        anki_compat.stage_answer_custom_data(reviewer, 3, "omwv", "a1k")
        assert json.loads(reviewer._v3.states.good.custom_data) == {
            "b": 2,
            "omwv": "a1k",
        }

    def test_too_big_or_no_states_changes_nothing(self):
        reviewer = _reviewer(current=json.dumps({"x": "y" * 90}))
        assert not anki_compat.stage_answer_custom_data(reviewer, 1, "omwv", "a1j")
        assert reviewer._v3.states.again.custom_data == ""
        assert not anki_compat.stage_answer_custom_data(
            types.SimpleNamespace(), 1, "k", "v"
        )
