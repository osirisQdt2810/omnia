"""This computer's Voice | Keyboard for the items, and its switch in the bottom bar (TODO 78)."""

from __future__ import annotations

import types

from omnia.core.reviewer.bottom_bar import ButtonLook
from omnia.plugins.reviewing.voice_answer.config import VoiceAnswerSettings
from omnia.plugins.reviewing.voice_answer.panel.answer_by import (
    CLICK_OP,
    KEY,
    NAME,
    ORDER,
    AnswerBy,
)


class _Bar:
    def __init__(self) -> None:
        self.added: list[tuple] = []
        self.shown: list[tuple[str, ButtonLook, str]] = []

    def add_button(self, plugin_id, button, name=""):
        self.added.append((plugin_id, button, name))

    def show(self, plugin_id, look, name=""):
        self.shown.append((plugin_id, look, name))


class _Config:
    def __init__(self) -> None:
        self.updates: list[tuple[str, dict]] = []

    def update_section(self, section, values):
        self.updates.append((section, values))


#: A card whose back says a word to move on, and one whose back does not.
_ITEMS, _PLAIN = "items", "plain"


def _of(**values) -> tuple[AnswerBy, _Bar, _Config, list[str], list[str]]:
    """The switch as Voice Answer builds it from ``values``, with what it stores, says and
    tells; only the card :data:`_ITEMS` says a word to move on."""
    settings = VoiceAnswerSettings(**values)
    bar, config, said, changes = _Bar(), _Config(), [], []
    ctx = types.SimpleNamespace(bar=bar, config=config)
    switch = AnswerBy.of(
        settings,
        [settings],
        ctx,
        "voice_answer",
        tell=said.append,
        on_change=lambda: changes.append("changed"),
        used_on=lambda card: card == _ITEMS,
    )
    return switch, bar, config, said, changes


class TestTheWay:
    def test_voice_unless_keyboard_is_stored(self):
        assert not AnswerBy().keyboard
        assert AnswerBy("keyboard").keyboard
        assert not AnswerBy("telepathy").keyboard

    def test_a_switch_is_stored_said_and_acted_on(self):
        switch, _bar, config, said, changes = _of(done_enabled=True)

        switch.flip()

        assert switch.keyboard
        assert config.updates == [("voice_answer", {KEY: "keyboard"})]
        assert said == ["The items are typed now."] and changes == ["changed"]

    def test_switching_back(self):
        switch, _bar, config, said, _changes = _of(
            done_enabled=True, done_answer_by="keyboard"
        )

        switch.flip()

        assert not switch.keyboard and config.updates[-1][1] == {KEY: "voice"}
        assert said == ["The items are said now."]


class TestTheButton:
    def test_it_sits_right_after_the_microphone(self):
        switch, bar, *_rest = _of(done_enabled=True)

        switch.declare()

        ((plugin, button, name),) = bar.added
        assert (plugin, name, button.order, button.click_op) == (
            "voice_answer",
            NAME,
            ORDER,
            CLICK_OP,
        )
        assert 10 < ORDER < 15  # between the 🎤 and the 🗣 (ADR-038)

    def test_it_shows_the_way_in_use_and_how_to_switch(self):
        switch, bar, *_rest = _of(done_enabled=True)
        switch.declare()
        _on_answer(switch, _ITEMS)

        _plugin, look, _name = bar.shown[-1]
        assert look.icon == "🎙"
        assert look.tip == (
            "Items on the back: said (🎙). Click or press Ctrl+Shift+V to type them "
            "instead."
        )

        switch.flip()

        _plugin, look, _name = bar.shown[-1]
        assert look.icon == "⌨"
        assert look.tip == (
            "Items on the back: typed (⌨). Click or press Ctrl+Shift+V to say them "
            "instead."
        )

    def test_voice_is_the_default_and_read_as_stored(self):
        assert VoiceAnswerSettings().done_answer_by == "voice"
        for stored, icon in (("voice", "🎙"), ("keyboard", "⌨")):
            switch, bar, *_rest = _of(done_enabled=True, done_answer_by=stored)
            switch.declare()
            _on_answer(switch, _ITEMS)

            assert bar.shown[-1][1].icon == icon


def _on_answer(switch: AnswerBy, card) -> None:
    dict(switch.hooks())["reviewer_did_show_answer"](card)


def _on_question(switch: AnswerBy) -> None:
    dict(switch.hooks())["reviewer_did_show_question"](_ITEMS)


class TestWhereTheButtonShows:
    """Only on the back of a card that says a word to move on; its key works everywhere."""

    def test_not_drawn_before_a_back_shows(self):
        switch, bar, *_rest = _of(done_enabled=True)

        switch.declare()

        assert bar.added and bar.shown == []

    def test_hidden_on_the_question_side(self):
        switch, bar, *_rest = _of(done_enabled=True)
        switch.declare()
        _on_answer(switch, _ITEMS)

        _on_question(switch)

        assert bar.shown[-1][1] is None

    def test_shown_on_a_back_with_items(self):
        switch, bar, *_rest = _of(done_enabled=True)
        switch.declare()
        _on_question(switch)

        _on_answer(switch, _ITEMS)

        assert bar.shown[-1][1] is not None

    def test_hidden_on_a_back_without_items(self):
        switch, bar, *_rest = _of(done_enabled=True)
        switch.declare()

        _on_answer(switch, _PLAIN)

        assert bar.shown[-1][1] is None

    def test_the_key_switches_on_the_question_side_and_draws_nothing(self):
        switch, bar, config, *_rest = _of(done_enabled=True)
        switch.declare()
        _on_question(switch)

        switch.flip()

        assert switch.keyboard and config.updates == [
            ("voice_answer", {KEY: "keyboard"})
        ]
        assert all(look is None for _plugin, look, _name in bar.shown)
        _on_answer(switch, _ITEMS)
        assert bar.shown[-1][1].icon == "⌨"

    def test_none_while_nothing_says_a_word_to_move_on(self):
        switch, bar, *_rest = _of()

        switch.declare()

        assert bar.added == [] and switch.shortcut == ""

    def test_none_without_the_microphone_button_but_its_key_is_bound(self):
        switch, bar, *_rest = _of(done_enabled=True, show_button=False)

        switch.declare()

        assert bar.added == [] and switch.shortcut == "Ctrl+Shift+V"
