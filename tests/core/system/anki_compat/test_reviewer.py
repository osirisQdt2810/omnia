"""The reviewer shims: a value written into the custom data an answer saves, the Enter-key
chain, and the wrap of Anki's player."""

from __future__ import annotations

import json
import types

import pytest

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


class TestAudioPlayWrap:
    """Every list of clips Anki's player plays may be reshaped first; Anki's own comes back."""

    @pytest.fixture
    def player(self, monkeypatch):
        import aqt.sound

        played: list = []
        monkeypatch.setattr(
            aqt.sound.av_player, "play_tags", played.append, raising=False
        )
        yield aqt.sound.av_player, played
        for owner in ("", "a", "b"):
            anki_compat.restore_audio_play(owner)

    def test_every_play_goes_through_the_transform(self, player):
        av_player, played = player
        anki_compat.wrap_audio_play(lambda tags: ["silence", *tags])

        av_player.play_tags(["clip"])

        assert played == [["silence", "clip"]]

    def test_owners_chain_in_the_order_added_and_the_wrap_is_never_doubled(
        self, player
    ):
        av_player, played = player
        anki_compat.wrap_audio_play(lambda tags: [*tags, "a"], "a")
        wrapped = av_player.play_tags
        anki_compat.wrap_audio_play(lambda tags: [*tags, "b"], "b")

        av_player.play_tags(["clip"])

        assert av_player.play_tags is wrapped
        assert played == [["clip", "a", "b"]]

    def test_the_last_owner_gone_brings_back_ankis_own(self, player):
        av_player, played = player
        own = av_player.play_tags
        anki_compat.wrap_audio_play(lambda tags: [*tags, "a"], "a")
        anki_compat.wrap_audio_play(lambda tags: [*tags, "b"], "b")
        anki_compat.restore_audio_play("a")

        av_player.play_tags(["clip"])
        anki_compat.restore_audio_play("b")

        assert played == [["clip", "b"]]
        assert av_player.play_tags is own

    def test_a_wrap_another_add_on_put_over_it_is_left_in_place(self, player):
        av_player, played = player
        anki_compat.wrap_audio_play(lambda tags: ["silence", *tags])
        ours = av_player.play_tags

        def theirs(tags):
            ours(tags)

        av_player.play_tags = theirs
        anki_compat.restore_audio_play()
        av_player.play_tags(["clip"])

        # Theirs still runs, and ours under it passes the clips through unchanged.
        assert av_player.play_tags is theirs
        assert played == [["clip"]]

    def test_a_transform_that_fails_never_silences_anki(self, player):
        av_player, played = player

        def broken(_tags):
            raise RuntimeError("a bug")

        anki_compat.wrap_audio_play(broken, "a")
        anki_compat.wrap_audio_play(lambda tags: [*tags, "b"], "b")
        av_player.play_tags(["clip"])

        assert played == [["clip", "b"]]

    def test_restoring_an_owner_that_never_wrapped_is_harmless(self, player):
        av_player, _played = player
        own = av_player.play_tags

        anki_compat.restore_audio_play("nobody")

        assert av_player.play_tags is own


class TestDroppingAClip:
    """A clip taken out of Anki's player: out of its queue, or stopped while it plays."""

    @pytest.fixture
    def player(self, monkeypatch):
        import aqt.sound

        stopped: list = []
        current = types.SimpleNamespace(stop=lambda: stopped.append(True))
        monkeypatch.setattr(aqt.sound.av_player, "_enqueued", [], raising=False)
        monkeypatch.setattr(
            aqt.sound.av_player, "current_player", current, raising=False
        )
        return aqt.sound.av_player, stopped

    def test_a_queued_clip_leaves_the_queue_and_nothing_stops(self, player):
        av_player, stopped = player
        silence = object()
        av_player._enqueued = [silence, "verdict.mp3"]

        anki_compat.drop_audio(silence)

        assert av_player._enqueued == ["verdict.mp3"] and stopped == []

    def test_the_clip_playing_is_stopped_so_the_next_starts(self, player):
        av_player, stopped = player
        av_player._enqueued = ["verdict.mp3"]

        anki_compat.drop_audio(object(), playing=True)

        assert av_player._enqueued == ["verdict.mp3"] and stopped == [True]
