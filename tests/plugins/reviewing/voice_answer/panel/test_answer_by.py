"""Voice | Keyboard for the items of the card on screen, and its switch in the bottom bar (TODO 78)."""

from __future__ import annotations

import types

import pytest

from omnia.core.components.config import ConfigLoader, ConfigRepository
from omnia.core.components.config.note_types import OVERRIDES_KEY, NoteTypeSettings
from omnia.core.reviewer.bottom_bar import ButtonLook
from omnia.core.system import anki_compat
from omnia.plugins.reviewing.voice_answer.config import VoiceAnswerSettings
from omnia.plugins.reviewing.voice_answer.listening.card_reader import CardReader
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


class _Bridge:
    """The card on screen, at its ``reviews``-th review."""

    def __init__(self, reviews: int = 5) -> None:
        self.card = types.SimpleNamespace(id=7, reps=3)
        self.reviews = reviews
        self.counted = 0

    def tooltip(self, _text, _ms) -> None:
        pass

    def current_card(self):
        return self.card

    def card_reviews(self, _card) -> int:
        self.counted += 1
        return self.reviews


class _Cards:
    """What each card reads: ``settings``, and a word to move on only on :data:`_ITEMS`."""

    def __init__(self, settings) -> None:
        self._settings = settings

    def settings(self, _card):
        return self._settings

    def store(self, _card, values, write) -> None:
        """The feature's own settings changed: no note type has its own here."""
        write(dict(values))
        self._settings = self._settings.copy(update=dict(values))

    @staticmethod
    def moves_on_by_word(card) -> bool:
        return card == _ITEMS


def _of(
    asking=lambda: 1, bridge=None, **values
) -> tuple[AnswerBy, _Bar, _Config, list[str], list[str]]:
    """The switch as Voice Answer builds it from ``values``, with what it stores, says and
    tells; only the card :data:`_ITEMS` says a word to move on."""
    settings = VoiceAnswerSettings(**values)
    bar, config, said, changes = _Bar(), _Config(values), [], []
    bridge = bridge or _Bridge()
    bridge.tooltip = lambda text, _ms: said.append(text)
    ctx = types.SimpleNamespace(bar=bar, config=config)
    switch = AnswerBy.of(
        settings,
        [settings],
        ctx,
        "voice_answer",
        bridge=bridge,
        card=_Cards(settings),
        on_change=lambda: changes.append("changed"),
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
        switch, *_rest = _of(**self._TWO, done_answer_by="keyboard")

        assert switch.keyboard(2)

    def test_one_round_alone_stores_its_own_alone(self):
        switch, _bar, config, *_rest = _of(done_enabled=True)
        switch.flip()

        assert config.updates == [("voice_answer", {KEY: "keyboard"})]


class TestAuto:
    """Typed up to a review of the card, then said; a switch lasts for the review on screen."""

    @pytest.mark.parametrize(
        ("limit", "typed"),
        # At review 0 (still learning), 1, 2 and 3.
        [(0, [True, False, False, False]), (1, [True, True, False, False])],
    )
    def test_it_types_up_to_the_review_set(self, limit, typed):
        ways = [
            _of(
                bridge=_Bridge(review), done_answer_by="auto", done_typed_reviews=limit
            )[0].keyboard()
            for review in range(4)
        ]

        assert ways == typed

    def test_once_is_the_default(self):
        settings = VoiceAnswerSettings()

        assert (settings.done_typed_reviews, settings.done2_typed_reviews) == (1, 1)

    def test_each_round_has_its_own_number(self):
        switch, *_rest = _of(
            bridge=_Bridge(3),
            done_enabled=True,
            done2_enabled=True,
            done_answer_by="auto",
            done_typed_reviews=3,
        )

        assert switch.keyboard(1) and not switch.keyboard(2)

    def test_a_card_is_counted_once_a_review(self):
        bridge = _Bridge(1)
        switch, *_rest = _of(bridge=bridge, done_answer_by="auto")

        assert switch.keyboard() and switch.keyboard() and bridge.counted == 1
        bridge.card, bridge.reviews = types.SimpleNamespace(id=7, reps=4), 2
        assert not switch.keyboard() and bridge.counted == 2

    def test_a_switch_is_for_this_review_and_stored_nowhere(self):
        bridge = _Bridge(1)
        switch, bar, config, said, changes = _of(
            bridge=bridge, done_enabled=True, done_answer_by="auto"
        )
        switch.declare()
        _on_answer(switch, _ITEMS)
        assert bar.shown[-1][1].icon == "⌨"

        switch.flip()

        assert not switch.keyboard() and bar.shown[-1][1].icon == "🎙"
        assert config.updates == [] and changes == ["changed"]
        assert said == ["Items on the back: said now."]
        switch.flip()
        assert switch.keyboard()
        switch.flip()
        bridge.card = types.SimpleNamespace(id=8, reps=0)
        assert switch.keyboard()  # the next card is Auto's again

    def test_the_tip_says_auto_chose_it(self):
        switch, bar, *_rest = _of(done_enabled=True, done_answer_by="auto")
        switch.declare()
        _on_answer(switch, _ITEMS)

        assert bar.shown[-1][1].tip.endswith(
            "Auto chose it: a switch is for this card, this time."
        )

    def test_with_no_card_on_screen_it_is_said(self):
        bridge = _Bridge(0)
        bridge.card = None

        assert not _of(bridge=bridge, done_answer_by="auto")[0].keyboard()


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
    """The way is a note type's or a card's own (ADR-174), read and switched where it is stored."""

    _OWN = {
        "name": "Vocab",
        "values": {"done_enabled": True, "done_answer_by": "keyboard"},
        "cards": {"mean2word": {"values": {"done_enabled": True}}},
    }

    @staticmethod
    def _switch(config_dir, monkeypatch, note_type: int, template: str = ""):
        repo = ConfigRepository(ConfigLoader(config_dir))
        settings = repo.feature_settings("voice_answer")
        bridge = _Bridge()
        monkeypatch.setattr(anki_compat, "card_note_type_id", lambda _card: note_type)
        monkeypatch.setattr(anki_compat, "card_template_name", lambda _card: template)
        scoped = NoteTypeSettings(
            VoiceAnswerSettings, repo.raw_section("voice_answer"), base=settings
        )
        switch = AnswerBy.of(
            settings,
            scoped.every(),
            types.SimpleNamespace(bar=_Bar(), config=repo),
            "voice_answer",
            bridge=bridge,
            card=CardReader(settings, bridge, scoped),
            on_change=lambda: None,
        )
        return switch, repo

    @pytest.fixture
    def stored(self, config_dir):
        ConfigRepository(ConfigLoader(config_dir)).update_section(
            "voice_answer",
            {"done_answer_by": "voice", OVERRIDES_KEY: {"1": self._OWN}},
        )
        return config_dir

    def test_each_note_type_is_answered_its_own_way(self, stored, monkeypatch):
        assert self._switch(stored, monkeypatch, 1)[0].keyboard()
        assert not self._switch(stored, monkeypatch, 2)[0].keyboard()

    def test_a_switch_is_stored_where_the_card_reads_it(self, stored, monkeypatch):
        switch, repo = self._switch(stored, monkeypatch, 1)
        switch.flip()

        assert not switch.keyboard()
        section = repo.raw_section("voice_answer")
        assert section[OVERRIDES_KEY]["1"]["values"]["done_answer_by"] == "voice"
        assert section[OVERRIDES_KEY]["1"]["cards"] == self._OWN["cards"]
        assert not self._switch(stored, monkeypatch, 1)[0].keyboard()

    def test_a_cards_own_leaves_its_note_type(self, stored, monkeypatch):
        switch, repo = self._switch(stored, monkeypatch, 1, "mean2word")
        assert switch.keyboard()  # nothing of its own yet: its note type's
        switch.flip()

        own = repo.raw_section("voice_answer")[OVERRIDES_KEY]["1"]
        assert own["cards"]["mean2word"]["values"]["done_answer_by"] == "voice"
        assert own["values"]["done_answer_by"] == "keyboard"

    def test_a_note_type_with_nothing_stored_changes_the_features(
        self, stored, monkeypatch
    ):
        switch, repo = self._switch(stored, monkeypatch, 2)
        switch.flip()

        assert switch.keyboard()
        assert repo.raw_section("voice_answer")["done_answer_by"] == "keyboard"
        assert not (stored / "machine.toml").exists()

    def test_this_computers_former_choice_becomes_the_features(self, config_dir):
        """It was this computer's until ADR-174: moved once, at the start."""
        (config_dir / "machine.toml").write_text(
            '[voice_answer]\ndone_answer_by = "keyboard"\n', encoding="utf-8"
        )
        repo = ConfigRepository(ConfigLoader(config_dir))
        repo.release_machine_keys("voice_answer")

        assert repo.feature_settings("voice_answer").done_answer_by == "keyboard"
        assert repo.raw_section("voice_answer")["done_answer_by"] == "keyboard"
