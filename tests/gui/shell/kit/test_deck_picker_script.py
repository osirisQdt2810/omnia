"""The deck picker (gui/shell/kit/web/deck-picker.js), run in node on the fake DOM.

The collection's decks in a choice menu, never a text box; a stored deck the collection lacks
kept and said; a blank entry only where the field means something by none; Add deck… asks for a
name, checks it, and hands a full deck to the page to create (a leaf name is kept as typed).
"""

from __future__ import annotations

from omnia.gui.shell.kit.assets import deck_picker, popup_layer, with_i18n

_PAGE = """
const changes = [];
const created = [];
function build(options) {
  const base = {decks: ['Default', 'Prep::Learn'], label: 'Deck',
    onChange: function (value) { changes.push(value); }};
  Object.keys(options || {}).forEach(function (key) { base[key] = options[key]; });
  const picker = omniaDeckPicker(base);
  document.body.appendChild(picker.element);
  return picker;
}
function names() {
  return document.querySelectorAll('.omnia-mm-item').map(function (i) {
    return i.querySelector('.omnia-mm-name').textContent; });
}
function open(picker) { fire(picker.element.querySelector('.omnia-mm-button'), 'click'); }
function pickNamed(name) {
  const item = document.querySelectorAll('.omnia-mm-item').filter(function (i) {
    return i.querySelector('.omnia-mm-name').textContent === name; })[0];
  fire(item, 'click');
}
function addNamed(picker, name) {
  open(picker); pickNamed('Add deck…');
  const box = picker.element.querySelector('.omnia-dp-input');
  box.value = name;
  fire(picker.element.querySelector('.omnia-dp-confirm'), 'click');
}
"""


def _run(run_in_page, *steps: str) -> list:
    return run_in_page(
        with_i18n(popup_layer() + "\n" + deck_picker()[1]), _PAGE, *steps
    )


class TestWhatItOffers:
    def test_the_decks_then_add_deck_and_no_text_box(self, run_in_page):
        offered, boxes = _run(
            run_in_page,
            "const p = build({value: 'Default'}); open(p);"
            "out.push(names(), p.element.querySelectorAll('input').filter(function (i) {"
            " return !i.parentNode.hidden; }).length);",
        )

        assert offered == ["Default", "Prep::Learn", "Add deck…"]
        assert boxes == 0

    def test_a_stored_deck_the_collection_lacks_is_kept_and_said(self, run_in_page):
        offered, value, note = _run(
            run_in_page,
            "const p = build({value: 'Gone'}); open(p);"
            "out.push(names(), p.value(),"
            " p.element.querySelector('.omnia-dp-note').textContent);",
        )

        assert offered[0] == "Gone"
        assert value == "Gone"
        assert note == "Not in this collection: kept as it is."

    def test_a_blank_label_offers_none_first(self, run_in_page):
        (offered,) = _run(
            run_in_page,
            "const p = build({value: '', blankLabel: '(none)'}); open(p);"
            "out.push(names());",
        )

        assert offered[0] == "(none)"

    def test_picking_a_deck_tells_the_page(self, run_in_page):
        value, told = _run(
            run_in_page,
            "const p = build({value: 'Default'}); open(p); pickNamed('Prep::Learn');"
            "out.push(p.value(), changes);",
        )

        assert value == "Prep::Learn"
        assert told == ["Prep::Learn"]


class TestAddDeck:
    def test_a_full_deck_is_created_by_the_page_then_picked(self, run_in_page):
        asked, value, offered = _run(
            run_in_page,
            "const p = build({value: 'Default', onCreate: function (name, done) {"
            " created.push(name); done('', name.replace(' :: ', '::')); }});"
            "addNamed(p, 'Reading :: Fixes');"
            "open(p); out.push(created, p.value(), names());",
        )

        assert asked == ["Reading::Fixes"]
        assert value == "Reading::Fixes"
        assert "Reading::Fixes" in offered

    def test_a_refusal_is_said_and_nothing_changes(self, run_in_page):
        value, error, told = _run(
            run_in_page,
            "const p = build({value: 'Default', onCreate: function (name, done) {"
            " done('disk full'); }});"
            "addNamed(p, 'New');"
            "out.push(p.value(), p.element.querySelector('.omnia-dp-error').textContent,"
            " changes);",
        )

        assert (value, error, told) == ("Default", "disk full", [])

    def test_a_leaf_name_is_kept_without_asking_the_page(self, run_in_page):
        value, error = _run(
            run_in_page,
            "const p = build({value: '1 Learn', leaf: true, decks: ['1 Learn']});"
            "addNamed(p, '2 Practice');"
            "out.push(p.value(), p.element.querySelector('.omnia-dp-error').hidden);",
        )

        assert value == "2 Practice"
        assert error is True

    def test_a_leaf_name_may_not_hold_a_parent(self, run_in_page):
        value, error = _run(
            run_in_page,
            "const p = build({value: '1 Learn', leaf: true, decks: ['1 Learn']});"
            "addNamed(p, 'A::B');"
            "out.push(p.value(), p.element.querySelector('.omnia-dp-error').textContent);",
        )

        assert value == "1 Learn"
        assert error == "A sub-deck's own name, without ::."

    def test_an_empty_part_is_refused(self, run_in_page):
        (error,) = _run(
            run_in_page,
            "const p = build({value: 'Default', onCreate: function () {"
            " throw new Error('must not ask'); }});"
            "addNamed(p, 'A::');"
            "out.push(p.element.querySelector('.omnia-dp-error').textContent);",
        )

        assert error == "Every part of the name needs words."
