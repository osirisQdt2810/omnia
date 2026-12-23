"""The note's item fields folded on the back while it waits for an item ("Hide them until
moved on"): when it folds (pure), and its script in a page (node): each marked block of a listed
field becomes a "Show <field>" button until clicked or shown again, a template with no marked
block is left alone."""

from __future__ import annotations

import json

from omnia.plugins.reviewing.voice_answer.config import VoiceAnswerSettings
from omnia.plugins.reviewing.voice_answer.listening.answer_side import DoneSetup
from omnia.plugins.reviewing.voice_answer.listening.moving_on.item_blocks import (
    ItemBlocks,
)


def _done(hide=True, items=("fearless", "cowardly"), fields=("Synonyms", "Antonyms")):
    setup = DoneSetup.of(VoiceAnswerSettings(done_enabled=True, done_hide_items=hide))
    return setup.with_items(items, "en", lambda _text: None, fields)


class TestWhenItFolds:
    def test_off_by_default(self):
        assert VoiceAnswerSettings().done_hide_items is False
        assert DoneSetup.of(VoiceAnswerSettings(done_enabled=True)).hide is False

    def test_it_folds_the_fields_with_items_once_the_back_is_drawn(self):
        ran: list[str] = []
        ItemBlocks(ran.append).fold(_done())

        [js] = ran
        assert "_queueAction" in js  # after Anki has drawn the back
        labels = {"Synonyms": "Show Synonyms", "Antonyms": "Show Antonyms"}
        assert json.dumps({"labels": labels})[:-1] in js
        assert "[data-omnia-folded]" in js

    def test_nothing_without_the_tick_or_without_items(self):
        ran: list[str] = []
        blocks = ItemBlocks(ran.append)

        blocks.fold(_done(hide=False))
        blocks.fold(_done(items=()))
        blocks.unfold()

        assert ran == []

    def test_shown_again_once_and_only_after_a_fold(self):
        ran: list[str] = []
        blocks = ItemBlocks(ran.append)
        blocks.fold(_done())

        blocks.unfold()
        blocks.unfold()

        assert len(ran) == 2 and "omnia-folded-show" in ran[1]


#: A back with the AnkiVocabulary sample's marked Synonyms and Antonyms blocks, an unmarked
#: Example, and the reviewer's queue absent (the snippet then runs at once).
_PAGE = """
var qa = make(document.body, "div", {id: "qa"});
var cell = make(qa, "div", {class: "synCell"});
var syn = make(cell, "div", {class: "therasus", "data-omnia-field": "Synonyms"});
var ant = make(qa, "div", {class: "therasus", "data-omnia-field": "Antonyms"});
var other = make(qa, "div", {class: "example", "data-omnia-field": "Example"});
function folded() {
  return qa.querySelectorAll("[data-omnia-folded]").map(function (n) {
    return n.getAttribute("data-omnia-field");
  });
}
function buttons() {
  return qa.querySelectorAll(".omnia-folded-show").map(function (b) {
    return b.textContent;
  });
}
"""


def _fold_js(fields=("Synonyms", "Antonyms")) -> str:
    ran: list[str] = []
    ItemBlocks(ran.append).fold(_done(fields=fields))
    return ran[0]


def _unfold_js() -> str:
    ran: list[str] = []
    blocks = ItemBlocks(ran.append)
    blocks.fold(_done())
    blocks.unfold()
    return ran[1]


class TestTheBlocksInAPage:
    def test_each_listed_block_folds_into_its_button(self, run_in_page):
        (out,) = run_in_page(
            _PAGE,
            _fold_js(),
            "out.push([folded(), buttons(), cell.children[0].className,"
            " !!document.getElementById('omnia-folded-css')]);",
        )

        assert out == [
            ["Synonyms", "Antonyms"],
            ["Show Synonyms", "Show Antonyms"],
            "omnia-folded-show",  # in the block's place, before it
            True,
        ]

    def test_a_click_shows_that_block_alone(self, run_in_page):
        (out,) = run_in_page(
            _PAGE,
            _fold_js(),
            "fire(qa.querySelectorAll('.omnia-folded-show')[0], 'click');"
            " out.push([folded(), buttons()]);",
        )

        assert out == [["Antonyms"], ["Show Antonyms"]]

    def test_folded_twice_draws_one_button_each(self, run_in_page):
        (out,) = run_in_page(
            _PAGE, _fold_js(), _fold_js(), "out.push(buttons().length);"
        )

        assert out == 2

    def test_shown_again_everything_is_back(self, run_in_page):
        (out,) = run_in_page(
            _PAGE, _fold_js(), _unfold_js(), "out.push([folded(), buttons()]);"
        )

        assert out == [[], []]

    def test_no_marked_block_hides_nothing(self, run_in_page):
        (out,) = run_in_page(
            "var qa = make(document.body, 'div', {id: 'qa'});"
            " make(qa, 'div', {class: 'therasus'});",
            _fold_js(),
            "out.push([qa.querySelectorAll('[data-omnia-folded]').length,"
            " qa.querySelectorAll('.omnia-folded-show').length]);",
        )

        assert out == [0, 0]
