"""The notebook's page: the decks, the player, the lines that differ."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from tests.gui.shell.kit.maker.shown import BROWSER

from omnia.gui.samples.sample.dictation_notebook.add_tapes.decks import (  # isort: skip
    DeckContent,
    DeckForm,
)
from omnia.gui.samples.sample.dictation_notebook.add_tapes.doubts import (  # isort: skip
    DoubtSheet,
)
from omnia.gui.samples.sample.dictation_notebook.add_tapes.look import (  # isort: skip
    notebook,
)
from omnia.gui.shell.kit.assets import with_i18n, with_sender  # isort: skip
from omnia.gui.shell.kit.maker.document import maker_script  # isort: skip
from omnia.plugins.samples.sample.dictation_notebook.add_tapes.making.draft import (  # isort: skip
    DraftLine,
    TapeDraft,
    TapesDraft,
)
from tests.plugins.samples.sample.dictation_notebook.add_tapes.fakes import (  # isort: skip
    old_tape,
)


@pytest.fixture
def page(run_in_page):
    script = with_i18n(with_sender(maker_script(notebook().js)))
    return lambda state, *steps: run_in_page(
        BROWSER,
        script,
        f"const state = {json.dumps(state)}; omniaMaker.show(state);",
        *steps,
    )


def _choose(*decks: str, **more) -> dict:
    form = DeckForm(
        decks or ["English", "English::Set 9", "Spanish"], "English", installed=True
    )
    form.content = DeckContent([old_tape(1)], 2, "Dictation Notebook::English")
    said = {"step": "choose", "say": "", "codec": "", "codec_said": "", "who": "Hears."}
    return {**said, **form.payload(codec=True), **more}


def _review(*heard: str) -> dict:
    lines = [
        DraftLine("AB"[n], "Too.", start=n, heard=said) for n, said in enumerate(heard)
    ]
    draft = TapesDraft(Path(), [TapeDraft(old_tape(1), tuple(lines))])
    return {"step": "review", "say": "", **DoubtSheet(draft).payload()}


class TestTheDecks:
    def test_a_deck_is_chosen_and_one_in_another_is_set_in(self, page):
        assert page(
            _choose(),
            "out.push(words('.deck-row'), $$('.deck-row')[1].getAttribute('style'));"
            "$$('.deck-row')[1].click(); $$('.deck-row')[1].click();"
            "out.push(sent(), $$('.deck-row')[1].getAttribute('aria-selected'));",
        ) == [
            ["English", "Set 9", "Spanish"],
            "--in:1",
            [["deck", {"name": "English::Set 9"}]],
            "true",
        ]

    def test_the_arrows_go_from_deck_to_deck(self, page):
        assert page(
            _choose(),
            "const list = $('.decks'); ['ArrowUp', 'End', 'Home', 'x'].forEach((key) =>"
            " fire(list, 'keydown', {key: key})); out.push(sent().map((said) => said[1].name));",
        ) == [["Spanish", "English"]]

    def test_many_decks_are_found_by_name(self, page):
        decks = [f"Deck {n}" for n in range(9)] + ["English", "Alone::At home"]
        assert page(
            _choose(*decks),
            "out.push($('.search').hidden); $('.search').value = 'HOME';"
            "fire($('.search'), 'input'); out.push(words('.deck-row'));"
            "$('.search').value = 'zzz'; fire($('.search'), 'input');"
            "out.push(words('.deck-row').length, !!$('.none'));",
        ) == [False, ["Alone › At home"], 0, True]
        assert page(_choose(), "out.push($('.search').hidden);") == [True]

    def test_the_player_says_how_many_and_the_foot_where(self, page):
        assert page(
            _choose(),
            "out.push(words('.cell b'), words('.mk-foot-said b')); $('.mk-go').click();"
            "out.push(sent());",
        ) == [["1", "2"], ["Dictation Notebook::English"], [["make", {}]]]

    def test_the_codec_is_offered(self, page):
        assert page(
            _choose(codec="needed", codec_said="Needs it.", ready=False),
            "$('.sticky .mk-other').click(); out.push(sent(), $('.mk-go').disabled);",
        ) == [[["install", {}]], True]


class TestTheLines:
    def test_what_differs_stands_out_on_both_sides(self, page):
        assert page(
            _review("Two.", ""),
            "out.push(words('.both s'), words('.both mark'), words('.letter'));",
        ) == [["Too."], ["Two."], ["A"]]

    def test_ticks_and_their_count(self, page):
        assert page(
            _review("Two.", "To."),
            "out.push(words('.mk-foot-said')); const tick = $('.take input');"
            "tick.checked = false; fire(tick, 'change'); $('.all').children[1].click();"
            "out.push(sent()); omniaMaker.tell('ticks', {taken: [1]});"
            "out.push(words('.mk-foot-said'), $$('.taken').length);",
        ) == [
            ["2 of 2 lines corrected"],
            [["tick", {"number": 0, "on": False}], ["tick_all", {"on": False}]],
            ["1 of 2 lines corrected"],
            1,
        ]

    def test_a_line_is_played_and_the_reels_turn_as_long(self, page):
        assert page(
            _review("Two.", "To."),
            "$$('.hear')[1].click(); $('.key').click(); out.push(sent());"
            "omniaMaker.tell('playing', {number: 1, seconds: 2});"
            "const turns = () => $('.player').classList.contains('playing');"
            "out.push(turns(), window.waits.ms); window.waits.run(); out.push(turns());",
        ) == [[["play", {"number": 1}], ["play", {"number": 1}]], True, 2000, False]

    def test_with_nothing_to_correct_the_tapes_are_listed(self, page):
        assert page(
            _review(""),
            "out.push(words('.tape-ready b'), $('.all').hidden, !!$('.key'));",
        ) == [["Set 9 Test 02: 1"], True, False]
