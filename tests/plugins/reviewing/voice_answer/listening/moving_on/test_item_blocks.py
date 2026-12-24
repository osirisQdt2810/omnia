"""The note's item fields folded on the back while it asks for an item ("Hide"): when it
folds (pure), and its script in a page (node): each marked block of a listed field becomes a
"Show <field>" button until clicked or shown again, what else gives the field away is hidden with
it and has no button, each fold catches up with the page as the template left it (a block moved,
copied or redrawn), a template with no marked block is left alone."""

from __future__ import annotations

import json

from omnia.plugins.reviewing.voice_answer.config import VoiceAnswerSettings
from omnia.plugins.reviewing.voice_answer.listening.answer_side import DoneSetup
from omnia.plugins.reviewing.voice_answer.listening.moving_on.item_blocks import (
    ItemBlocks,
)


def _no_timer(_ms, _callback) -> None:
    """The clock that shows the blocks never runs out."""


def _done(hide=True, items=("fearless", "cowardly"), fields=("Synonyms", "Antonyms")):
    setup = DoneSetup.of(VoiceAnswerSettings(done_enabled=True, done_hide_items=hide))
    return setup.with_items(items, "en", lambda _text: None, fields)


class TestWhenItFolds:
    def test_off_by_default(self):
        assert VoiceAnswerSettings().done_hide_items is False
        assert DoneSetup.of(VoiceAnswerSettings(done_enabled=True)).hide is False

    def test_it_folds_the_fields_with_items_once_the_back_is_drawn(self):
        ran: list[str] = []
        ItemBlocks(ran.append, _no_timer).fold(_done())

        [js] = ran
        assert "_queueAction" in js  # after Anki has drawn the back
        labels = {"Synonyms": "Show Synonyms", "Antonyms": "Show Antonyms"}
        assert json.dumps({"labels": labels})[:-1] in js
        assert "[data-omnia-folded]" in js

    def test_nothing_without_the_tick_or_without_items(self):
        ran: list[str] = []
        blocks = ItemBlocks(ran.append, _no_timer)

        blocks.fold(_done(hide=False))
        blocks.fold(_done(items=()))
        blocks.unfold()

        assert ran == []

    def test_each_bar_of_the_items_step_folds_again(self):
        ran: list[str] = []
        blocks = ItemBlocks(ran.append, _no_timer)

        blocks.fold(_done())
        blocks.fold(_done())

        assert len(ran) == 2 and all("omnia-folded-css" in js for js in ran)

    def test_shown_again_once_and_only_after_a_fold(self):
        ran: list[str] = []
        blocks = ItemBlocks(ran.append, _no_timer)
        blocks.fold(_done())

        blocks.unfold()
        blocks.unfold()

        assert len(ran) == 2 and "omnia-folded-show" in ran[1]


class _Clocked:
    """Blocks whose timers the test fires; ``ran`` names each script run."""

    def __init__(self) -> None:
        self.timers: list = []
        self.scripts: list[str] = []
        self.blocks = ItemBlocks(
            self.scripts.append, lambda ms, callback: self.timers.append((ms, callback))
        )

    @property
    def ran(self) -> list[str]:
        return ["fold" if "omnia-folded-css" in js else "unfold" for js in self.scripts]


class TestTheyShowByThemselves:
    def test_three_seconds_after_the_first_bar_whatever_bars_follow(self):
        rig = _Clocked()
        rig.blocks.fold(_done())
        rig.blocks.fold(_done())  # a miss: the next bar does not start the clock again

        [(ms, time_up)] = rig.timers
        assert ms == 3000
        time_up()

        assert rig.ran == ["fold", "fold", "unfold"]

    def test_after_the_seconds_set_beside_the_tick(self):
        settings = VoiceAnswerSettings(
            done_enabled=True, done_hide_items=True, done_hide_seconds=8
        )
        rig = _Clocked()
        rig.blocks.fold(
            DoneSetup.of(settings).with_items(
                ("fearless",), "en", lambda _text: None, ("Synonyms",)
            )
        )

        assert [ms for ms, _ in rig.timers] == [8000]

    def test_then_the_next_bars_of_this_back_leave_them_shown(self):
        rig = _Clocked()
        rig.blocks.fold(_done())
        rig.timers[0][1]()

        rig.blocks.fold(_done())

        assert rig.ran == ["fold", "unfold"] and len(rig.timers) == 1

    def test_the_next_back_folds_afresh_and_an_old_clock_does_nothing_to_it(self):
        rig = _Clocked()
        rig.blocks.fold(_done())
        rig.blocks.unfold()  # moved on before the time was up
        rig.blocks.fold(_done())

        rig.timers[0][1]()
        assert rig.ran == ["fold", "unfold", "fold"]
        rig.timers[1][1]()

        assert rig.ran == ["fold", "unfold", "fold", "unfold"]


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
    ItemBlocks(ran.append, _no_timer).fold(_done(fields=fields))
    return ran[0]


def _unfold_js() -> str:
    ran: list[str] = []
    blocks = ItemBlocks(ran.append, _no_timer)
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

    def test_a_click_shows_that_field_alone(self, run_in_page):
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


#: The AnkiVocabulary word2mean back as its own script leaves it: the Synonyms box in the left
#: cell, its list turned into a table; the Antonyms box in the right cell.
_TEMPLATE = """
var qa = make(document.body, "div", {id: "qa"});
var grid = make(qa, "div", {class: "topGrid v3"});
var left = make(make(grid, "div", {class: "sideBlock leftBlock"}), "div", {class: "sideCell synCell"});
var centre = make(grid, "div", {class: "centerCol"});
var right = make(make(grid, "div", {class: "sideBlock rightBlock"}), "div", {class: "sideCell antCell"});
var syn = make(left, "div", {class: "therasus sideBox synSide synExplained", "data-omnia-field": "Synonyms"});
var list = make(syn, "ul", {});
make(list, "li", {}, "send (gửi): general word");
var ant = make(right, "div", {class: "therasus sideBox antSide", "data-omnia-field": "Antonyms"});
make(make(ant, "ul", {}), "li", {}, "receive (nhận): getting a signal");
// The template's own script: the list becomes a table, in the same box.
syn.removeChild(list);
make(syn, "table", {class: "synTable"});
function shown(field) {
  return qa.querySelectorAll("[data-omnia-field]").filter(function (n) {
    return n.getAttribute("data-omnia-field") === field && !n.hasAttribute("data-omnia-folded");
  }).length;
}
function buttons() {
  return qa.querySelectorAll(".omnia-folded-show").map(function (b) { return b.textContent; });
}
function before(node) {
  var kids = node.parentNode.children;
  return kids[kids.indexOf(node) - 1] || null;
}
"""


class TestTheTemplatesBlocks:
    def test_the_restructured_template_folds_both_boxes(self, run_in_page):
        (out,) = run_in_page(
            _TEMPLATE,
            _fold_js(),
            "out.push([shown('Synonyms'), shown('Antonyms'), buttons(),"
            " before(syn).className, before(ant).className]);",
        )

        assert out == [
            0,
            0,
            ["Show Synonyms", "Show Antonyms"],
            "omnia-folded-show",
            "omnia-folded-show",
        ]

    def test_a_box_moved_after_the_fold_keeps_its_button_beside_it(self, run_in_page):
        (out,) = run_in_page(
            _TEMPLATE,
            _fold_js(),
            "centre.appendChild(syn);",  # the template moves the Synonyms box
            _fold_js(),  # the items step's next bar
            "out.push([shown('Synonyms'), buttons().length,"
            " before(syn).className, left.children.length]);",
        )

        assert out == [0, 2, "omnia-folded-show", 0]

    def test_a_copy_of_a_box_folds_too(self, run_in_page):
        (out,) = run_in_page(
            _TEMPLATE,
            # Drawn by the template before the items step: a second Synonyms box below.
            "var copy = make(centre, 'div', {class: 'therasus sideBox synSide',"
            " 'data-omnia-field': 'Synonyms'});",
            _fold_js(),
            "out.push([shown('Synonyms'), buttons(), before(copy).className]);",
        )

        assert out == [
            0,
            ["Show Synonyms", "Show Synonyms", "Show Antonyms"],
            "omnia-folded-show",
        ]

    def test_a_click_shows_every_copy_of_that_field(self, run_in_page):
        (out,) = run_in_page(
            _TEMPLATE,
            "make(centre, 'div', {'data-omnia-field': 'Synonyms'});",
            _fold_js(),
            "fire(before(syn), 'click');",
            _fold_js(),
            "out.push([shown('Synonyms'), shown('Antonyms'), buttons()]);",
        )

        assert out == [2, 0, ["Show Antonyms"]]

    def test_a_box_redrawn_after_the_fold_folds_at_the_next_bar(self, run_in_page):
        (out,) = run_in_page(
            _TEMPLATE,
            _fold_js(),
            # The template redraws the Synonyms box: the old one (and its button's block) goes.
            "left.removeChild(syn);"
            " var redrawn = make(left, 'div', {class: 'therasus sideBox synSide',"
            " 'data-omnia-field': 'Synonyms'});",
            _fold_js(),
            "out.push([shown('Synonyms'), buttons(), before(redrawn).className,"
            " left.children.length]);",
        )

        assert out == [0, ["Show Synonyms", "Show Antonyms"], "omnia-folded-show", 2]

    def test_a_box_clicked_open_stays_open_at_the_next_bar(self, run_in_page):
        (out,) = run_in_page(
            _TEMPLATE,
            _fold_js(),
            "fire(before(syn), 'click');",
            _fold_js(),
            "out.push([shown('Synonyms'), shown('Antonyms'), buttons()]);",
        )

        assert out == [1, 0, ["Show Antonyms"]]

    def test_shown_again_every_box_is_back_and_no_button_is_left(self, run_in_page):
        (out,) = run_in_page(
            _TEMPLATE,
            _fold_js(),
            "fire(before(syn), 'click');",
            _unfold_js(),
            "out.push([shown('Synonyms'), shown('Antonyms'), buttons(),"
            " qa.querySelectorAll('[data-omnia-folded]').length]);",
        )

        assert out == [1, 1, [], 0]

    def test_a_click_is_forgotten_by_the_next_back(self, run_in_page):
        (out,) = run_in_page(
            _TEMPLATE,
            _fold_js(),
            "fire(before(syn), 'click');",
            _unfold_js(),
            _fold_js(),
            "out.push(buttons());",
        )

        assert out == ["Show Synonyms", "Show Antonyms"]


#: The template's wordweb line, too: the same words in two chips that follow their fields.
_FOLLOWERS = """
var synChip = make(centre, "span", {class: "wl", "data-omnia-field-also": "Synonyms"}, "send");
var antChip = make(centre, "span", {class: "wl", "data-omnia-field-also": "Antonyms"}, "receive");
var plain = make(centre, "span", {class: "wl", "data-omnia-field-also": "Example"}, "e.g.");
function hidden(nodes) {
  return nodes.map(function (n) { return n.hasAttribute("data-omnia-folded"); });
}
"""


class TestWhatFollowsAField:
    def test_it_is_hidden_with_the_block_and_has_no_button(self, run_in_page):
        (out,) = run_in_page(
            _TEMPLATE,
            _FOLLOWERS,
            _fold_js(),
            "out.push([hidden([synChip, antChip, plain]), buttons(),"
            " centre.children.length]);",
        )

        assert out == [
            [True, True, False],
            ["Show Synonyms", "Show Antonyms"],
            3,
        ]

    def test_the_click_shows_it_and_the_next_bar_leaves_it_shown(self, run_in_page):
        clicked, again = run_in_page(
            _TEMPLATE,
            _FOLLOWERS,
            _fold_js(),
            "fire(before(syn), 'click'); out.push(hidden([syn, synChip, ant, antChip]));",
            _fold_js(),
            "out.push(hidden([syn, synChip, ant, antChip]));",
        )

        assert clicked == again == [False, False, True, True]

    def test_one_redrawn_after_the_click_stays_shown(self, run_in_page):
        (out,) = run_in_page(
            _TEMPLATE,
            _FOLLOWERS,
            _fold_js(),
            "fire(before(syn), 'click'); centre.removeChild(synChip);"
            " synChip = make(centre, 'span', {'data-omnia-field-also': 'Synonyms'});",
            _fold_js(),
            "out.push(hidden([synChip]));",
        )

        assert out == [False]

    def test_unfold_shows_it(self, run_in_page):
        (out,) = run_in_page(
            _TEMPLATE,
            _FOLLOWERS,
            _fold_js(),
            _unfold_js(),
            "out.push(hidden([syn, synChip, ant, antChip]));",
        )

        assert out == [False] * 4

    def test_with_no_block_of_its_field_it_is_hidden_until_unfold(self, run_in_page):
        folded, back = run_in_page(
            _TEMPLATE,
            _FOLLOWERS,
            "left.removeChild(syn);",
            _fold_js(),
            "out.push([hidden([synChip]), buttons()]);",
            _unfold_js(),
            "out.push(hidden([synChip]));",
        )

        # The button stands before the follower: there is no block of its own to stand before.
        assert folded == [[True], ["Show Synonyms", "Show Antonyms"]]
        assert back == [False]
