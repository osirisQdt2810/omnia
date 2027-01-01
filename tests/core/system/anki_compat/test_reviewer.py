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


class TestCardWebEval:
    """An answer to a card's ``pycmd`` goes to the page it came from."""

    class _Web:
        def __init__(self, deleted: bool = False) -> None:
            self.ran: list[str] = []
            self._deleted = deleted

        def eval(self, js: str) -> None:
            if self._deleted:
                raise RuntimeError("wrapped C/C++ object has been deleted")
            self.ran.append(js)

    @pytest.fixture
    def reviewing(self, monkeypatch) -> _Web:
        web = self._Web()
        window = types.SimpleNamespace(reviewer=types.SimpleNamespace(web=web))
        monkeypatch.setattr(anki_compat, "main_window", lambda: window)
        return web

    @pytest.mark.parametrize("name", ["web", "_web", "preview_web"])
    def test_the_page_that_asked_is_told(self, reviewing, name):
        page = self._Web()

        anki_compat.card_web_eval(types.SimpleNamespace(**{name: page}), "x()")

        assert page.ran == ["x()"] and reviewing.ran == []

    def test_once_it_is_gone_the_reviewer_is_told(self, reviewing):
        closed = types.SimpleNamespace(_web=None)
        deleted = types.SimpleNamespace(preview_web=self._Web(deleted=True))

        for context in (closed, deleted, None):
            anki_compat.card_web_eval(context, "x()")

        assert reviewing.ran == ["x()"] * 3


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


class _Shortcut:
    """A ``QShortcut`` of Anki's reviewer list: its key (portable text) and whether it is on;
    ``gone`` raises as one Qt deleted with an earlier key list does."""

    def __init__(self, key: str) -> None:
        self._key = key
        self.enabled = True
        self.gone = False

    def key(self) -> types.SimpleNamespace:
        return types.SimpleNamespace(toString=lambda: self._key)

    def isEnabled(self) -> bool:
        self._check()
        return self.enabled

    def setEnabled(self, on: bool) -> None:
        self._check()
        self.enabled = on

    def _check(self) -> None:
        if self.gone:
            raise RuntimeError("wrapped C/C++ object has been deleted")


class TestTheTypingKeysHeldForABoxInTheCard:
    """While a text box Omnia draws in the card has the keyboard, Anki's reviewer keys that
    type a character are off, so the box gets them; Omnia's own Ctrl/Alt keys stay on.
    """

    @pytest.fixture
    def keys(self, monkeypatch):
        keys = {
            name: _Shortcut(name)
            for name in ("Space", "Return", "1", "4", "E", "Shift+A", "F5")
        }
        keys.update({name: _Shortcut(name) for name in ("Ctrl+Shift+V", "Alt+1")})
        window = types.SimpleNamespace(stateShortcuts=list(keys.values()))
        monkeypatch.setattr(anki_compat, "main_window", lambda: window)
        yield keys
        anki_compat.hold_reviewer_typing_keys(False)

    def test_space_enter_digits_and_letters_go_off(self, keys):
        anki_compat.hold_reviewer_typing_keys(True)

        off = {name for name, key in keys.items() if not key.enabled}
        assert off == {"Space", "Return", "1", "4", "E", "Shift+A", "F5"}

    def test_keys_with_ctrl_or_alt_stay_on(self, keys):
        anki_compat.hold_reviewer_typing_keys(True)

        assert keys["Ctrl+Shift+V"].enabled and keys["Alt+1"].enabled

    def test_letting_go_switches_back_on_exactly_those(self, keys):
        keys["4"].enabled = False  # off by another hand: stays off
        anki_compat.hold_reviewer_typing_keys(True)

        anki_compat.hold_reviewer_typing_keys(False)

        assert {name for name, key in keys.items() if not key.enabled} == {"4"}

    def test_holding_twice_and_letting_go_twice_are_harmless(self, keys):
        anki_compat.hold_reviewer_typing_keys(True)
        anki_compat.hold_reviewer_typing_keys(True)
        anki_compat.hold_reviewer_typing_keys(False)
        anki_compat.hold_reviewer_typing_keys(False)

        assert all(key.enabled for key in keys.values())

    def test_the_keys_come_back_when_no_owner_holds_them(self, keys):
        anki_compat.hold_reviewer_typing_keys(True, "a")
        anki_compat.hold_reviewer_typing_keys(True, "b")

        anki_compat.hold_reviewer_typing_keys(False, "a")
        assert not keys["Space"].enabled
        anki_compat.hold_reviewer_typing_keys(False, "a")
        assert not keys["Space"].enabled

        anki_compat.hold_reviewer_typing_keys(False, "b")
        assert all(key.enabled for key in keys.values())

    def test_a_key_list_rebuilt_meanwhile_is_skipped(self, keys):
        anki_compat.hold_reviewer_typing_keys(True)
        keys["Space"].gone = True

        anki_compat.hold_reviewer_typing_keys(False)

        assert keys["Return"].enabled

    def test_which_keys_type_a_character(self):
        assert anki_compat.types_a_character("Space")
        assert anki_compat.types_a_character("Shift+V")
        assert not anki_compat.types_a_character("Ctrl+Shift+V")
        assert not anki_compat.types_a_character("Meta+R")
        assert not anki_compat.types_a_character("")


class TestTheLettersOffDuringAReview:
    """The window's letters and signs, its own and the review's, go off together and come back."""

    @pytest.fixture
    def keys(self, monkeypatch):
        own = [_Shortcut(name) for name in ("A", "B", "Shift+T", "Ctrl+:")]
        state = [
            _Shortcut(name)
            for name in (
                "E",
                "-",
                "Space",
                "Return",
                "1",
                "F5",
                "Shift+V",
                "J",
                "Ctrl+1",
            )
        ]
        action = types.SimpleNamespace(setEnabled=lambda _on: None)  # a QAction
        window = types.SimpleNamespace(
            stateShortcuts=state,
            children=lambda: [*own, *state, action],
            pm=types.SimpleNamespace(
                get_answer_key=lambda ease: {1: "1", 3: "j"}.get(ease)
            ),
        )
        monkeypatch.setattr(anki_compat, "main_window", lambda: window)
        yield {key.key().toString(): key for key in [*own, *state]}
        anki_compat.hold_reviewer_typing_keys(False)
        anki_compat.turn_off_letter_shortcuts(False)

    @staticmethod
    def _off(keys) -> set[str]:
        return {name for name, key in keys.items() if not key.enabled}

    _LETTERS = frozenset({"A", "B", "Shift+T", "E", "-", "Shift+V"})

    def test_letters_and_signs_but_not_what_grades_or_moves_on(self, keys):
        anki_compat.turn_off_letter_shortcuts(True)
        anki_compat.turn_off_letter_shortcuts(True)
        assert self._off(keys) == self._LETTERS

        anki_compat.turn_off_letter_shortcuts(False)
        assert self._off(keys) == set()

    def test_a_letter_of_another_add_on_stays_on(self, keys, monkeypatch):
        """ "j" grades, "V" and "-" are Anki's; "E" is here only an add-on's."""
        window = anki_compat.main_window()
        window.reviewer = types.SimpleNamespace(
            _shortcutKeys=lambda: [("-", None), ("Shift+v", None), (16777220, None)]
        )

        anki_compat.turn_off_letter_shortcuts(True)

        assert self._off(keys) == self._LETTERS - {"E"}

    def test_an_anki_that_does_not_list_its_keys_keeps_none_on(self, keys):
        def broken():
            raise TypeError("another signature")

        anki_compat.main_window().reviewer = types.SimpleNamespace(_shortcutKeys=broken)

        anki_compat.turn_off_letter_shortcuts(True)

        assert self._off(keys) == self._LETTERS

    def test_a_box_letting_go_of_its_keys_leaves_them_off(self, keys):
        anki_compat.turn_off_letter_shortcuts(True)
        anki_compat.hold_reviewer_typing_keys(True)
        assert "Space" in self._off(keys)

        anki_compat.hold_reviewer_typing_keys(False)
        assert self._off(keys) == self._LETTERS

    def test_a_key_anki_deleted_is_skipped(self, keys):
        anki_compat.turn_off_letter_shortcuts(True)
        keys["E"].gone = True

        anki_compat.turn_off_letter_shortcuts(False)
        assert keys["A"].enabled


class TestTheComparisonOfATypedAnswer:
    def test_it_is_ankis_own(self, monkeypatch):
        col = types.SimpleNamespace(compare_answer=lambda want, got: f"{got}→{want}")
        window = types.SimpleNamespace(col=col)
        monkeypatch.setattr(anki_compat, "main_window", lambda: window)

        assert anki_compat.compare_typed_answer("brave", "brav") == "brav→brave"

    def test_nothing_without_a_collection(self, monkeypatch):
        monkeypatch.setattr(anki_compat, "main_window", types.SimpleNamespace)

        assert anki_compat.compare_typed_answer("brave", "brav") == ""


class TestAnkisAutoAdvance:
    def _reviewer(self, monkeypatch, on: bool):
        calls: list[str] = []
        reviewer = types.SimpleNamespace(
            card=object(),
            auto_advance_enabled=on,
            _clear_auto_advance_timers=lambda: calls.append("clear"),
            auto_advance_if_enabled=lambda: calls.append("start"),
        )
        window = types.SimpleNamespace(reviewer=reviewer)
        monkeypatch.setattr(anki_compat, "main_window", lambda: window)
        return reviewer, calls

    def test_it_stops_and_starts_again(self, monkeypatch):
        reviewer, calls = self._reviewer(monkeypatch, True)

        assert anki_compat.pause_auto_advance() and not reviewer.auto_advance_enabled
        anki_compat.resume_auto_advance()

        assert reviewer.auto_advance_enabled and calls == ["clear", "start"]

    def test_off_or_missing_there_is_nothing_to_pause(self, monkeypatch):
        calls = self._reviewer(monkeypatch, False)[1]
        assert not anki_compat.pause_auto_advance() and calls == []

        monkeypatch.setattr(anki_compat, "main_window", lambda: None)
        assert not anki_compat.pause_auto_advance()
        anki_compat.resume_auto_advance()
