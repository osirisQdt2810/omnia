"""This computer's Voice | Keyboard for the items, and its switch in the bottom bar (TODO 78)."""

from __future__ import annotations

import types

try:
    import tomllib  # noqa: TID251 - guarded below for Python 3.10
except ModuleNotFoundError:  # pragma: no cover - Python 3.10
    import tomli as tomllib  # type: ignore[no-redef]

from omnia.core.components.config import ConfigLoader, ConfigRepository
from omnia.core.reviewer.bottom_bar import ButtonLook
from omnia.plugins.reviewing.voice_answer.config import VoiceAnswerSettings
from omnia.plugins.reviewing.voice_answer.panel.answer_by import (
    CLICK_OP,
    KEY,
    KEY_2,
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
    def __init__(self, stored: dict) -> None:
        self.stored = stored
        self.updates: list[tuple[str, dict]] = []

    def raw_section(self, _section):
        return self.stored

    def update_section(self, section, values):
        self.updates.append((section, values))


#: A card whose back says a word to move on, and one whose back does not.
_ITEMS, _PLAIN = "items", "plain"


def _of(
    asking=lambda: 1, **values
) -> tuple[AnswerBy, _Bar, _Config, list[str], list[str]]:
    """The switch as Voice Answer builds it from ``values``, with what it stores, says and
    tells; only the card :data:`_ITEMS` says a word to move on."""
    settings = VoiceAnswerSettings(**values)
    bar, config, said, changes = _Bar(), _Config(values), [], []
    ctx = types.SimpleNamespace(bar=bar, config=config)
    switch = AnswerBy.of(
        settings,
        [settings],
        ctx,
        "voice_answer",
        tell=said.append,
        on_change=lambda: changes.append("changed"),
        used_on=lambda card: card == _ITEMS,
        asking=asking,
    )
    return switch, bar, config, said, changes


class TestTheWay:
    def test_voice_unless_keyboard_is_stored(self):
        assert not AnswerBy().keyboard()
        assert AnswerBy("keyboard").keyboard()
        assert not AnswerBy("telepathy").keyboard()

    def test_a_switch_is_stored_said_and_acted_on(self):
        switch, _bar, config, said, changes = _of(done_enabled=True)

        switch.flip()

        assert switch.keyboard()
        assert config.updates == [("voice_answer", {KEY: "keyboard"})]
        assert said == ["Items on the back: typed now."] and changes == ["changed"]

    def test_switching_back(self):
        switch, _bar, config, said, _changes = _of(
            done_enabled=True, done_answer_by="keyboard"
        )

        switch.flip()

        assert not switch.keyboard() and config.updates[-1][1] == {KEY: "voice"}
        assert said == ["Items on the back: said now."]


class TestTwoRounds:
    """Round 2 is said or typed whatever round 1 is; the button is about the round asked."""

    _TWO = {"done_enabled": True, "done2_enabled": True}

    def test_each_has_its_own(self):
        switch, *_rest = _of(
            **self._TWO, done_answer_by="keyboard", done2_answer_by="voice"
        )

        assert switch.keyboard(1) and not switch.keyboard(2)

    def test_a_switch_is_the_round_asked_and_leaves_the_other(self):
        asked = [2]
        switch, bar, config, said, _changes = _of(lambda: asked[0], **self._TWO)
        switch.declare()
        _on_answer(switch, _ITEMS)

        switch.flip()

        assert switch.keyboard(2) and not switch.keyboard(1)
        assert config.updates == [("voice_answer", {KEY: "voice", KEY_2: "keyboard"})]
        assert said == ["Items of round 2: typed now."]
        assert bar.shown[-1][1].icon == "⌨"

        asked[0] = 1
        switch.asks()
        assert bar.shown[-1][1].icon == "🎙"
        assert bar.shown[-1][1].tip.startswith("Items of round 1: said")

    def test_until_it_is_chosen_round_two_is_as_round_one(self):
        """An update never opens the microphone of who typed both rounds until now."""
        switch, _bar, config, *_rest = _of(**self._TWO, done_answer_by="keyboard")

        assert switch.keyboard(2)
        assert config.updates == [("voice_answer", {KEY_2: "keyboard"})]

    def test_one_round_alone_stores_its_own_alone(self):
        switch, _bar, config, *_rest = _of(done_enabled=True)
        switch.flip()

        assert config.updates == [("voice_answer", {KEY: "keyboard"})]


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

        assert switch.keyboard() and config.updates == [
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


class TestWithTheRealConfig:
    """The way read from the config as Voice Answer reads it, and a switch stored at once:
    ``machine.toml`` over a stale copy in the synced section (the learner's report, TODO 78).
    """

    @staticmethod
    def _switch(config_dir):
        repo = ConfigRepository(ConfigLoader(config_dir))
        settings = repo.feature_settings("voice_answer")
        bar = _Bar()
        ctx = types.SimpleNamespace(bar=bar, config=repo)
        switch = AnswerBy.of(
            settings,
            [settings],
            ctx,
            "voice_answer",
            tell=lambda _text: None,
            on_change=lambda: None,
            used_on=lambda card: card == _ITEMS,
        )
        switch.declare()
        return switch, bar

    def test_the_icon_and_tip_read_machine_toml(self, config_dir):
        (config_dir / "features.toml").write_text(
            '[voice_answer]\ndone_enabled = true\ndone_answer_by = "keyboard"\n',
            encoding="utf-8",
        )
        (config_dir / "machine.toml").write_text(
            '[voice_answer]\ndone_answer_by = "voice"\n', encoding="utf-8"
        )
        switch, bar = self._switch(config_dir)
        _on_answer(switch, _ITEMS)

        look = bar.shown[-1][1]
        assert not switch.keyboard() and look.icon == "🎙"
        assert look.tip.startswith("Items on the back: said (🎙).")

    def test_a_switch_is_in_machine_toml_at_once_and_read_back(self, config_dir):
        (config_dir / "features.toml").write_text(
            "[voice_answer]\ndone_enabled = true\n", encoding="utf-8"
        )
        switch, _bar = self._switch(config_dir)

        switch.flip()

        machine = tomllib.loads((config_dir / "machine.toml").read_text("utf-8"))
        assert machine["voice_answer"]["done_answer_by"] == "keyboard"
        again, bar = self._switch(config_dir)
        _on_answer(again, _ITEMS)
        assert again.keyboard() and bar.shown[-1][1].icon == "⌨"
