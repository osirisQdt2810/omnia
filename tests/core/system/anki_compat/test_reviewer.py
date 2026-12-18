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


class TestEnterKeyChain:
    """Several features may decide what Enter does; Anki's own Enter is the end of the chain."""

    @staticmethod
    def _reviewer():
        from aqt.reviewer import Reviewer

        return Reviewer()

    def teardown_method(self):
        for owner in ("", "a", "b"):
            anki_compat.restore_reviewer_enter_key(owner)

    def test_one_handler_decides_and_may_call_anki(self):
        seen = []

        def handler(reviewer, original):
            seen.append(reviewer)
            original()

        anki_compat.wrap_reviewer_enter_key(handler)
        reviewer = self._reviewer()
        reviewer.onEnterKey()

        assert seen == [reviewer]
        assert reviewer.enter_calls == 1

    def test_the_first_added_is_asked_first_and_can_swallow_the_press(self):
        order = []

        def swallow(_reviewer, _original):
            order.append("a")

        def passes(_reviewer, original):
            order.append("b")
            original()

        anki_compat.wrap_reviewer_enter_key(passes, "b")
        anki_compat.wrap_reviewer_enter_key(swallow, "a")
        reviewer = self._reviewer()
        reviewer.onEnterKey()

        assert order == ["b", "a"]
        assert reviewer.enter_calls == 0

    def test_removing_one_owner_keeps_the_other_and_the_last_restores_anki(self):
        from aqt.reviewer import Reviewer

        original = Reviewer.onEnterKey
        calls = []
        anki_compat.wrap_reviewer_enter_key(lambda _r, o: (calls.append("a"), o()), "a")
        anki_compat.wrap_reviewer_enter_key(lambda _r, o: (calls.append("b"), o()), "b")
        anki_compat.restore_reviewer_enter_key("a")
        reviewer = self._reviewer()
        reviewer.onEnterKey()

        assert calls == ["b"]
        assert reviewer.enter_calls == 1
        anki_compat.restore_reviewer_enter_key("b")
        assert Reviewer.onEnterKey is original

    def test_restoring_an_owner_that_never_wrapped_is_harmless(self):
        from aqt.reviewer import Reviewer

        original = Reviewer.onEnterKey
        anki_compat.restore_reviewer_enter_key("nobody")

        assert Reviewer.onEnterKey is original
