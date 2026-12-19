"""The ⓘ after a setting's name (gui/shell/kit/web/info-marker.js), run in node on the fake DOM.

A focusable button read as "About “<name>”" owning a tooltip; hover or focus shows it, a click
keeps it until a second click, Esc or a click elsewhere; one open at a time; it opens over the
page (its row raised, nothing moved); ``code`` drawn as code. A static page's titled rows give
their explanation to an ⓘ instead of a pointer-only title.
"""

from __future__ import annotations

import json

from omnia.gui.shell.kit.assets import info_marker, read_asset

_PAGE = """
Node.prototype.focus = function () { document.activeElement = this; };
let pageSaw = 0;
document.addEventListener("keydown", function () { pageSaw += 1; });
function row(name, text) {
  const node = make(document.body, "div", {class: "omnia-field"});
  const label = make(node, "div", {class: "omnia-field-label"});
  make(label, "span", {class: "omnia-field-name"}, name);
  const marker = omniaInfoMarker(name, text);
  label.appendChild(marker);
  // Its explanation is drawn on first opening: hover it once so the tests can read it.
  fire(marker, "mouseenter"); fire(marker, "mouseleave");
  return {row: node, marker: marker, button: marker.querySelector(".omnia-im-btn"),
          pop: marker.querySelector(".omnia-im-pop")};
}
function shown(m) { return !m.pop.hidden; }
"""


def _run(run_in_page, *steps: str) -> list:
    import omnia.gui.shell.kit.assets as assets

    return run_in_page(
        read_asset(assets.__file__, "web", "i18n.js"),
        _PAGE,
        info_marker()[1],
        *steps,
    )


class TestTheMarker:
    def test_it_is_a_named_button_owning_a_hidden_tooltip(self, run_in_page):
        (state,) = _run(
            run_in_page,
            "const m = row('Question shown for', 'Then it flips.\\n\\nUse ``0`` to flip at once.');"
            "out.push({glyph: m.button.textContent, type: m.button.type,"
            " label: m.button.getAttribute('aria-label'),"
            " controls: m.button.getAttribute('aria-controls') === m.pop.id,"
            " role: m.pop.getAttribute('role'), hidden: m.pop.hidden,"
            " expanded: m.button.getAttribute('aria-expanded'),"
            " paragraphs: m.pop.querySelectorAll('.omnia-im-para').length,"
            " code: m.pop.querySelector('code').textContent});",
        )
        assert state == {
            "glyph": "ⓘ",
            "type": "button",
            "label": "About “Question shown for”",
            "controls": True,
            "role": "tooltip",
            "hidden": True,
            "expanded": "false",
            "paragraphs": 2,
            "code": "0",
        }

    def test_hover_shows_it_and_leaving_hides_it(self, run_in_page):
        (state,) = _run(
            run_in_page,
            "const m = row('Ratio', 'Measured against the interval.');"
            "fire(m.marker, 'mouseenter'); const over = shown(m);"
            "const described = m.button.getAttribute('aria-describedby') === m.pop.id;"
            "const raised = m.row.classList.contains('omnia-raised-info');"
            "fire(m.marker, 'mouseleave');"
            "out.push({over: over, described: described, raised: raised, after: shown(m),"
            " lowered: !m.row.classList.contains('omnia-raised-info')});",
        )
        assert state == {
            "over": True,
            "described": True,
            "raised": True,
            "after": False,
            "lowered": True,
        }

    def test_leaving_it_keeps_the_row_raised_for_a_dropdown_still_open(
        self, run_in_page
    ):
        # The row's dropdown raised it first; the ⓘ closing must not drop that list under
        # the rows after it.
        (state,) = _run(
            run_in_page,
            "const m = row('Ratio', 'Measured against the interval.');"
            "m.row.classList.add('omnia-raised');"
            "fire(m.marker, 'mouseenter'); fire(m.marker, 'mouseleave');"
            "out.push({closed: !shown(m),"
            " dropdown: m.row.classList.contains('omnia-raised')});",
        )
        assert state == {"closed": True, "dropdown": True}

    def test_focus_shows_it_and_esc_closes_it_without_reaching_the_page(
        self, run_in_page
    ):
        (state,) = _run(
            run_in_page,
            "const m = row('Ratio', 'Measured against the interval.');"
            "fire(m.button, 'focus'); const focused = shown(m);"
            "fire(m.button, 'keydown', {key: 'Escape'});"
            "const afterEsc = shown(m); const seen = pageSaw;"
            "fire(m.button, 'keydown', {key: 'Escape'});"  # closed: Esc is the page's again
            "out.push({focused: focused, afterEsc: afterEsc, pageBefore: seen,"
            " pageAfter: pageSaw, expanded: m.button.getAttribute('aria-expanded')});",
        )
        assert state == {
            "focused": True,
            "afterEsc": False,
            "pageBefore": 0,
            "pageAfter": 1,
            "expanded": "false",
        }

    def test_a_click_keeps_it_open_until_a_second_click(self, run_in_page):
        (state,) = _run(
            run_in_page,
            "const m = row('Ratio', 'Measured against the interval.');"
            "fire(m.marker, 'mouseenter'); fire(m.button, 'click');"
            "fire(m.marker, 'mouseleave'); const pinned = shown(m);"
            "fire(m.button, 'click');"
            "out.push({pinned: pinned, closed: !shown(m)});",
        )
        assert state == {"pinned": True, "closed": True}

    def test_a_click_elsewhere_closes_a_pinned_one(self, run_in_page):
        (state,) = _run(
            run_in_page,
            "const m = row('Ratio', 'Measured against the interval.');"
            "fire(m.button, 'click'); const pinned = shown(m);"
            "fire(m.pop, 'mousedown'); const inside = shown(m);"
            "fire(document.body, 'mousedown');"
            "out.push({pinned: pinned, inside: inside, outside: shown(m)});",
        )
        assert state == {"pinned": True, "inside": True, "outside": False}

    def test_pinned_after_hover_a_click_elsewhere_still_closes_it(self, run_in_page):
        # The path a pointer takes: it hovers (opening it), then clicks to keep it.
        (state,) = _run(
            run_in_page,
            "const m = row('Ratio', 'Measured against the interval.');"
            "fire(m.marker, 'mouseenter'); fire(m.button, 'click');"
            "fire(m.marker, 'mouseleave'); const kept = shown(m);"
            "fire(document.body, 'mousedown');"
            "out.push({kept: kept, closed: !shown(m),"
            " lowered: !m.row.classList.contains('omnia-raised-info')});",
        )
        assert state == {"kept": True, "closed": True, "lowered": True}

    def test_pinned_after_focus_it_survives_the_blur_until_a_click_elsewhere(
        self, run_in_page
    ):
        # A real click focuses the button before it clicks it.
        (state,) = _run(
            run_in_page,
            "const m = row('Ratio', 'Measured against the interval.');"
            "fire(m.button, 'focus'); fire(m.button, 'click'); fire(m.button, 'blur');"
            "const kept = shown(m);"
            "fire(document.body, 'mousedown');"
            "out.push({kept: kept, closed: !shown(m)});",
        )
        assert state == {"kept": True, "closed": True}

    def test_esc_anywhere_closes_a_pinned_one_that_lost_the_focus(self, run_in_page):
        (state,) = _run(
            run_in_page,
            "const m = row('Ratio', 'Measured against the interval.');"
            "fire(m.button, 'focus'); fire(m.button, 'click'); fire(m.button, 'blur');"
            "fire(document.body, 'keydown', {key: 'Escape'});"
            "out.push({closed: !shown(m), page: pageSaw});",
        )
        assert state == {"closed": True, "page": 0}

    def test_only_one_is_open_at_a_time(self, run_in_page):
        (state,) = _run(
            run_in_page,
            "const a = row('A', 'First.'); const b = row('B', 'Second.');"
            "fire(a.button, 'click'); fire(b.button, 'click');"
            "out.push({a: shown(a), b: shown(b)});",
        )
        assert state == {"a": False, "b": True}

    def test_a_click_does_not_reach_a_label_it_sits_in(self, run_in_page):
        (state,) = _run(
            run_in_page,
            "const label = make(document.body, 'label', {});"
            "let toggled = 0; label.addEventListener('click', function () { toggled += 1; });"
            "const marker = omniaInfoMarker('Opt', 'What it does.');"
            "label.appendChild(marker);"
            "fire(marker.querySelector('.omnia-im-btn'), 'click');"
            "out.push({toggled: toggled,"
            " open: !marker.querySelector('.omnia-im-pop').hidden});",
        )
        assert state == {"toggled": 0, "open": True}


class TestWhereItOpens:
    """Inside a scrolling pane (Smart Notes' Options tab) it is never cut off at the pane's edge."""

    _PANE = """
Node.prototype.nodeType = 1;
function rect(node, r) { node.getBoundingClientRect = function () { return r; }; }
window.innerWidth = 1000; window.innerHeight = 800;
const pane = make(document.body, "div", {class: "pane"});
window.getComputedStyle = function (node) {
  const scrolls = node === pane;
  return {overflowY: scrolls ? "auto" : "visible", overflowX: scrolls ? "auto" : "visible"};
};
rect(pane, {left: 0, top: 100, right: 600, bottom: 400, width: 600, height: 300});
function inPane(name, text, markTop, popHeight) {
  const marker = omniaInfoMarker(name, text);
  pane.appendChild(marker);
  rect(marker, {left: 20, top: markTop, right: 34, bottom: markTop + 15, width: 14, height: 15});
  const pop = marker.querySelector(".omnia-im-pop");
  const top = markTop + 21;
  rect(pop, {left: 12, top: top, right: 372, bottom: top + popHeight, width: 360,
             height: popHeight});
  return {marker: marker, pop: pop};
}
"""

    def test_near_the_panes_foot_it_opens_above_within_the_room_there(
        self, run_in_page
    ):
        (state,) = _run(
            run_in_page,
            self._PANE,
            "const m = inPane('Overwrite', 'A long explanation.', 300, 200);"
            "fire(m.marker.querySelector('.omnia-im-btn'), 'click');"
            "out.push({up: m.pop.classList.contains('omnia-im-pop-up'),"
            " max: m.pop.style.maxHeight});",
        )
        # 186 px above the marker inside the pane (300 - 100 - gap - edge), 71 below.
        assert state == {"up": True, "max": "186px"}

    def test_with_room_below_it_opens_below_whole(self, run_in_page):
        (state,) = _run(
            run_in_page,
            self._PANE,
            "const m = inPane('Short', 'A short one.', 120, 90);"
            "fire(m.marker.querySelector('.omnia-im-btn'), 'click');"
            "out.push({up: m.pop.classList.contains('omnia-im-pop-up'),"
            " max: m.pop.style.maxHeight || ''});",
        )
        assert state == {"up": False, "max": ""}


class TestAMarkerItsFormDropped:
    def test_esc_after_its_row_is_redrawn_away_is_the_pages_again(self, run_in_page):
        # Hovered, then its form redrawn (a key saved in Keys): mouseleave never comes.
        (state,) = _run(
            run_in_page,
            "const m = row('Base URL', 'The address of the server.');"
            "fire(m.marker, 'mouseenter');"
            "document.body.removeChild(m.row);"
            "fire(document.body, 'keydown', {key: 'Escape'});"
            "const first = pageSaw;"
            "fire(document.body, 'keydown', {key: 'Escape'});"
            "out.push({first: first, second: pageSaw});",
        )
        assert state == {"first": 1, "second": 2}


class TestAStaticPagesTitledRows:
    def test_each_titled_row_gives_its_title_to_an_marker_after_its_name(
        self, run_in_page
    ):
        (state,) = _run(
            run_in_page,
            "const modal = make(document.body, 'div', {id: 'opts'});"
            "const r = make(modal, 'label', {class: 'sn-opt-row', title: 'ON: it fills.'});"
            "make(r, 'input', {type: 'checkbox'});"
            "const words = make(r, 'span', {});"
            "make(words, 'b', {}, 'Pre-generate at review');"
            "const plain = make(modal, 'label', {class: 'sn-opt-row'});"
            "make(plain, 'b', {}, 'No title');"
            "omniaInfoFromTitles(modal, '.sn-opt-row[title]');"
            "const marker = words.querySelector('.omnia-im');"
            "fire(marker, 'mouseenter');"
            "out.push({title: r.getAttribute('title'),"
            " after: words.children[1] === marker,"
            " label: marker.querySelector('.omnia-im-btn').getAttribute('aria-label'),"
            " text: marker.querySelector('.omnia-im-pop').textContent,"
            " plain: plain.querySelectorAll('.omnia-im').length});",
        )
        assert state == {
            "title": None,
            "after": True,
            "label": "About “Pre-generate at review”",
            "text": "ON: it fills.",
            "plain": 0,
        }


class TestThePagesThatUseIt:
    def test_smart_notes_turns_its_option_titles_into_markers(self):
        import omnia.gui.intelligence.smart_notes.document as html_module

        init = read_asset(html_module.__file__, "web", "07-init.js")
        handlers = read_asset(html_module.__file__, "web", "05-handlers.js")

        assert 'omniaInfoFromTitles(optionsModal, ".sn-opt-row[title]")' in init
        # The Integrations tab, which drew its own rows, is the Clippers page now.
        assert "integrationsList" not in handlers

    def test_every_page_that_names_settings_carries_the_marker(self):
        from omnia.gui.intelligence.settings.document import page_script as ai_script
        from omnia.gui.intelligence.smart_notes.document import page_script as sn_script
        from omnia.gui.shell.settings.document import page_script as settings_script

        for script in (settings_script(), ai_script(), sn_script()):
            assert "function omniaInfoMarker(" in script

    def test_the_pages_that_draw_their_own_settings_carry_it_too(self):
        from tests.gui.aqt_stubs import install_gui_stubs

        install_gui_stubs()  # Note Maintenance's package imports its Qt panel
        import omnia.gui.editing.note_maintenance.page as nm_page
        from omnia.gui.progress.cultivation.page import build_cultivation_html

        cultivation = build_cultivation_html(dark=False, settings={"fields": []})
        maintenance = nm_page.build_note_maintenance_html({}, dark=False)

        for page in (cultivation, maintenance):
            assert "function omniaInfoMarker(" in page
            assert ".omnia-im-pop" in page


class TestASectionedExplanation:
    """TODO 38: a setting's help in titled sections is drawn as bold titles over bullets."""

    _TEXT = (
        "What it is\n• The pause before it flips.\nWhat it's for\n• Time to read.\n"
        "Example\n• ``3`` s.\n• 0 flips at once."
    )

    def test_each_section_is_a_title_over_its_bullets(self, run_in_page):
        (drawn,) = _run(
            run_in_page,
            f"const m = row('Question shown for', {json.dumps(self._TEXT)});"
            "out.push({titles: m.pop.querySelectorAll('.omnia-im-title')"
            ".map(function (t) { return t.textContent; }),"
            " lists: m.pop.querySelectorAll('.omnia-im-list').map(function (l) {"
            "   return l.children.map(function (li) { return li.textContent; }); }),"
            " code: m.pop.querySelector('code').textContent,"
            " paragraphs: m.pop.querySelectorAll('.omnia-im-para').length});",
        )
        assert drawn == {
            "titles": ["What it is", "What it's for", "Example"],
            "lists": [
                ["The pause before it flips."],
                ["Time to read."],
                ["3 s.", "0 flips at once."],
            ],
            "code": "3",
            "paragraphs": 0,
        }

    def test_vietnamese_titles_are_known_too(self, run_in_page):
        (titles,) = _run(
            run_in_page,
            "const m = row('Câu hỏi', 'Là gì\\n• Một.\\nĐể làm gì\\n• Hai.\\nLưu ý\\n• Ba.');"
            "out.push(m.pop.querySelectorAll('.omnia-im-title')"
            ".map(function (t) { return t.textContent; }));",
        )
        assert titles == ["Là gì", "Để làm gì", "Lưu ý"]

    def test_a_text_that_is_not_sectioned_stays_paragraphs(self, run_in_page):
        (drawn,) = _run(
            run_in_page,
            "const m = row('Name', 'Then it flips.\\n• Off: it waits.');"
            "out.push({titles: m.pop.querySelectorAll('.omnia-im-title').length,"
            " paragraphs: m.pop.querySelectorAll('.omnia-im-para').length});",
        )
        assert drawn == {"titles": 0, "paragraphs": 1}

    def test_it_is_drawn_only_when_first_opened(self, run_in_page):
        (counts,) = _run(
            run_in_page,
            f"const m = omniaInfoMarker('Question shown for', {json.dumps(self._TEXT)});"
            "document.body.appendChild(m);"
            "const pop = m.querySelector('.omnia-im-pop');"
            "const before = pop.querySelectorAll('.omnia-im-title').length;"
            "fire(m, 'mouseenter'); fire(m, 'mouseleave'); fire(m, 'mouseenter');"
            "out.push([before, pop.querySelectorAll('.omnia-im-title').length]);",
        )
        assert counts == [
            0,
            3,
        ]  # a form's many markers stay light; drawn once, not twice

    def test_the_titles_are_bold_and_a_little_larger_never_uppercase(self):
        import omnia.gui.shell.kit.assets as assets

        css = read_asset(assets.__file__, "web", "info-marker.css")
        rule = css.split(".omnia-im-title {", 1)[1].split("}", 1)[0]
        assert "font-weight: 650" in rule and "font-size: 1.08em" in rule
        assert "uppercase" not in rule
