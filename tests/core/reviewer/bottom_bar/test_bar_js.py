"""The bottom bar's script (``bottom_bar/web/bar.js``), run in node over a page shaped like Anki's.

The page is ``Reviewer._bottomHTML``'s table: Edit in the left cell, ``#middle`` for Show Answer
and the answer buttons, More in the right cell. The statements are the real ones
(:class:`~omnia.core.reviewer.bottom_bar.bar_page.BarPage`) built from real specs.
"""

from __future__ import annotations

from omnia.core.reviewer.bottom_bar import BarButton, ButtonLook
from omnia.core.reviewer.bottom_bar.bar_page import _LIB_JS, BarPage

_VOICE = BarButton(order=10, click_op="toggle")
_STATUS = BarButton(order=20, panel=True)

#: Anki's bottom bar, as ``_bottomHTML`` builds it.
_ANKI_BAR = """
var outer = make(document.body, "center", {id: "outer"});
var table = make(outer, "table", {id: "innertable"});
var tr = make(table, "tr");
var leftCell = make(tr, "td", {class: "stat", align: "start"});
var edit = make(leftCell, "button", {onclick: "pycmd('edit');"}, "Edit");
var middle = make(tr, "td", {id: "middle"});
// Far to the right: the row has all the room it wants unless a test says otherwise.
make(middle, "button", {id: "ansbut"}, "Show Answer")._left = 600;
var rightCell = make(tr, "td", {class: "stat"});
make(rightCell, "button", {onclick: "pycmd('more');"}, "More");
function row() { return document.getElementById("omnia-bar"); }
function button(plugin) { return row().querySelector('[data-plugin="' + plugin + '"]'); }
function snap(label) {
  var r = row();
  out.push({
    label: label,
    present: !!r,
    afterEdit: !!r && edit.nextSibling === r,
    buttons: r ? r.children.map(function (b) {
      return {plugin: b.getAttribute("data-plugin"), cls: b.className,
        icon: b.querySelector(".omnia-bar__icon").textContent,
        label: b.querySelector(".omnia-bar__label").textContent,
        name: b.getAttribute("aria-label"), popup: b.getAttribute("aria-haspopup")};
    }) : [],
    middle: middle.children.length,
    styles: document.querySelectorAll("#omnia-bar-style").length,
    keys: docListeners.filter(function (l) { return l.type === "keydown"; }).length,
    resize: windowListeners.length,
    watching: observers.length,
    lib: !!window.omniaBar,
    calls: calls.slice(),
  });
}
"""


def _voice(label: str = "", state: str = "idle", tip: str = "Answer by voice") -> str:
    look = ButtonLook("🎤", label, tip, state)
    return BarPage.upsert_js(_VOICE.spec("voice_answer", look))


def _status(label: str = "→ Good by Typing Accuracy") -> str:
    return BarPage.upsert_js(_STATUS.spec("grading_status", ButtonLook("⚖", label)))


def _snap(label: str) -> str:
    return f'snap("{label}");'


class TestTheRow:
    def test_it_goes_right_after_edit_and_leaves_the_middle_alone(self, run_in_page):
        (state,) = run_in_page(_ANKI_BAR, _voice(), _snap("drawn"))
        assert (state["present"], state["afterEdit"], state["middle"]) == (
            True,
            True,
            1,
        )
        assert [b["plugin"] for b in state["buttons"]] == ["voice_answer"]

    def test_the_order_is_the_declared_one_whichever_comes_first(self, run_in_page):
        status_first, voice_first = run_in_page(
            _ANKI_BAR,
            _status(),
            _voice(),
            _snap("status first"),
            BarPage.remove_js(),
            _voice(),
            _status(),
            _snap("voice first"),
        )
        for state in (status_first, voice_first):
            assert [b["plugin"] for b in state["buttons"]] == [
                "voice_answer",
                "grading_status",
            ]

    def test_a_redraw_updates_the_same_button(self, run_in_page):
        idle, recording = run_in_page(
            _ANKI_BAR,
            _voice(),
            _snap("idle"),
            _voice("Recording…", "recording", "Press Ctrl+Shift+R to stop"),
            _snap("recording"),
        )
        assert idle["buttons"] == [
            {
                "plugin": "voice_answer",
                "cls": "omnia-bar__btn omnia-bar__btn--idle",
                "icon": "🎤",
                "label": "",
                "name": "Answer by voice",
                "popup": None,
            }
        ]
        assert len(recording["buttons"]) == 1
        assert recording["buttons"][0]["cls"].endswith("omnia-bar__btn--recording")
        assert recording["buttons"][0]["label"] == "Recording…"
        assert recording["buttons"][0]["name"] == "Press Ctrl+Shift+R to stop"

    def test_a_panel_button_says_it_opens_one(self, run_in_page):
        (state,) = run_in_page(_ANKI_BAR, _status(), _snap("drawn"))
        assert state["buttons"][0]["popup"] == "dialog"
        assert state["buttons"][0]["label"] == "→ Good by Typing Accuracy"

    def test_the_library_is_defined_once_however_often_it_is_sent(self, run_in_page):
        (state,) = run_in_page(_ANKI_BAR, _voice(), _voice(), _status(), _snap("x"))
        assert (state["styles"], state["keys"]) == (1, 1)

    def test_a_label_is_text_never_markup(self, run_in_page):
        (state,) = run_in_page(_ANKI_BAR, _status("<b>Hard</b>"), _snap("x"))
        assert state["buttons"][0]["label"] == "<b>Hard</b>"
        code = "\n".join(
            line for line in _LIB_JS.splitlines() if not line.strip().startswith("//")
        )
        assert "innerHTML" not in code

    def test_without_an_edit_button_it_follows_the_left_cells_first_button(
        self, run_in_page
    ):
        (state,) = run_in_page(
            _ANKI_BAR,
            'edit.removeAttribute("onclick");',
            _voice(),
            _snap("x"),
        )
        assert state["afterEdit"] is True


class TestRebuiltBar:
    """Anki builds the bar's page once per review session: the row must come back."""

    def test_ensure_draws_every_button_when_the_row_is_gone(self, run_in_page):
        specs = [
            _VOICE.spec("voice_answer", ButtonLook("🎤")),
            _STATUS.spec("grading_status", ButtonLook("⚖")),
        ]
        (state,) = run_in_page(
            _ANKI_BAR,
            # A fresh page: neither the library nor the row.
            BarPage.ensure_js(specs),
            _snap("rebuilt"),
        )
        assert state["afterEdit"] is True
        assert [b["plugin"] for b in state["buttons"]] == [
            "voice_answer",
            "grading_status",
        ]

    def test_ensure_leaves_a_row_that_is_there_alone(self, run_in_page):
        (state,) = run_in_page(
            _ANKI_BAR,
            _voice("Recording…", "recording"),
            BarPage.ensure_js([_VOICE.spec("voice_answer", ButtonLook("🎤"))]),
            _snap("kept"),
        )
        assert state["buttons"][0]["label"] == "Recording…"


class TestTakingItOff:
    def test_the_row_goes_with_its_last_button(self, run_in_page):
        one_left, none_left = run_in_page(
            _ANKI_BAR,
            _voice(),
            _status(),
            BarPage.drop_js("voice_answer"),
            _snap("one left"),
            BarPage.drop_js("grading_status"),
            _snap("none left"),
        )
        assert [b["plugin"] for b in one_left["buttons"]] == ["grading_status"]
        assert none_left["present"] is False

    def test_remove_leaves_no_row_style_listener_or_library(self, run_in_page):
        drawn, gone = run_in_page(
            _ANKI_BAR, _voice(), _snap("drawn"), BarPage.remove_js(), _snap("gone")
        )
        assert (drawn["keys"], drawn["resize"], drawn["watching"]) == (1, 1, 1)
        assert (gone["present"], gone["styles"], gone["lib"]) == (False, 0, False)
        assert (gone["keys"], gone["resize"], gone["watching"]) == (0, 0, 0)

    def test_drop_and_remove_are_harmless_on_a_page_without_the_bar(self, run_in_page):
        (state,) = run_in_page(
            _ANKI_BAR, BarPage.drop_js("voice_answer"), BarPage.remove_js(), _snap("x")
        )
        assert state["present"] is False


class TestWhatItSends:
    def test_a_click_sends_the_plugins_op_and_a_panel_button_pins(self, run_in_page):
        (state,) = run_in_page(
            _ANKI_BAR,
            _voice(),
            _status(),
            'button("grading_status")._left = 120;',
            'fire(button("voice_answer"), "click");',
            'fire(button("grading_status"), "click");',
            _snap("clicked"),
        )
        assert state["calls"] == [
            "omnia:voice_answer:toggle",
            "omnia:bottom_bar:pin:grading_status:0.1200",
        ]

    def test_a_disabled_button_says_so_and_a_click_sends_nothing(self, run_in_page):
        check = BarButton(order=15, click_op="pron_toggle")
        off = BarPage.upsert_js(
            check.spec(
                "voice_answer.pron",
                ButtonLook("🗣", tip="Answer by voice first", enabled=False),
            )
        )
        on = BarPage.upsert_js(check.spec("voice_answer.pron", ButtonLook("🗣")))
        (state,) = run_in_page(
            _ANKI_BAR,
            _voice(),
            off,
            'var pron = button("voice_answer.pron");',
            'var dimmed = pron.getAttribute("aria-disabled");',
            'fire(pron, "click");',
            on,
            'fire(pron, "click");',
            'out.push({dimmed: dimmed, now: pron.getAttribute("aria-disabled"),'
            ' order: row().children.map(function (b) { return b.getAttribute("data-plugin"); }),'
            " calls: calls.slice()});",
        )
        assert state == {
            "dimmed": "true",
            "now": "false",
            "order": ["voice_answer", "voice_answer.pron"],
            "calls": ["omnia:voice_answer:pron_toggle"],
        }

    def test_hovering_says_where_the_button_is_as_a_share_of_the_bar(self, run_in_page):
        (state,) = run_in_page(
            _ANKI_BAR,
            _voice(),
            'button("voice_answer")._left = 84.4;',
            'fire(button("voice_answer"), "mouseenter");',
            'fire(button("voice_answer"), "mouseleave");',
            _snap("hovered"),
        )
        assert state["calls"] == [
            "omnia:bottom_bar:hover:voice_answer:0.0844",
            "omnia:bottom_bar:leave:voice_answer",
        ]

    def test_escape_closes_a_pinned_panel_and_is_silent_otherwise(self, run_in_page):
        nothing_open, pinned, again = run_in_page(
            _ANKI_BAR,
            _status(),
            'fire(document.body, "keydown", {key: "Escape"});',
            _snap("nothing pinned"),
            'fire(button("grading_status"), "click");',
            'fire(document.body, "keydown", {key: "a"});',
            'fire(document.body, "keydown", {key: "Escape"});',
            _snap("pinned"),
            'fire(document.body, "keydown", {key: "Escape"});',
            _snap("already closed"),
        )
        assert nothing_open["calls"] == []
        assert pinned["calls"][-1] == "omnia:bottom_bar:close"
        assert again["calls"] == pinned["calls"]


#: A small layout for the row (the fake page lays nothing out): a button is ``full`` wide with
#: its label and ``icon`` wide when the row shows icons only, nothing when left out; the row is
#: as wide as its buttons, 6px after each, and starts at ``ROW_LEFT``, right after Edit.
_LAYOUT = """
var ROW_LEFT = 104;
var SIZES = {voice_answer: {full: 40, icon: 30}, grading_status: {full: 200, icon: 30}};
var rectOf = Node.prototype.getBoundingClientRect;
Node.prototype.getBoundingClientRect = function () {
  var plugin = this.getAttribute("data-plugin");
  if (plugin && this.parentNode) {
    var cramped = this.parentNode.classList.contains("omnia-bar--cramped");
    var w = this.classList.contains("omnia-bar__btn--left-out") ? 0
      : cramped ? SIZES[plugin].icon : SIZES[plugin].full;
    return {left: 0, top: 0, width: w, right: w};
  }
  if (this.id === "omnia-bar") {
    var total = 0;
    this.children.forEach(function (b) { var w = b.getBoundingClientRect().width; if (w) { total += w + 6; } });
    return {left: ROW_LEFT, top: 0, width: total, right: ROW_LEFT + total};
  }
  return rectOf.call(this);
};
var ansbut = document.getElementById("ansbut");
edit._height = 23;
function fitted(label) {
  var r = row();
  out.push({label: label, cap: r.style.maxWidth, cramped: r.classList.contains("omnia-bar--cramped"),
    shown: r.children.filter(function (b) { return !b.classList.contains("omnia-bar__btn--left-out"); })
      .map(function (b) { return b.getAttribute("data-plugin"); }),
    minWidths: r.children.map(function (b) { return b.style.minWidth || null; }),
    heights: r.children.map(function (b) { return b.style.height; })});
}
"""


def _fit(run_in_page, first_middle_left: int) -> dict:
    """The row fitted before a first middle button at ``first_middle_left`` (row at 104)."""
    (state,) = run_in_page(
        _ANKI_BAR,
        _LAYOUT,
        f"ansbut._left = {first_middle_left};",
        _voice(),
        _status(),
        'fitted("x");',
    )
    return state


class TestFittingTheRoom:
    """The row never reaches Anki's first middle button (Show Answer, or Again)."""

    def test_with_room_for_everything_it_is_only_capped(self, run_in_page):
        state = _fit(run_in_page, 400)  # room 288 for 252
        assert (state["cap"], state["cramped"]) == ("288px", False)
        assert state["shown"] == ["voice_answer", "grading_status"]
        assert state["minWidths"] == [None, None]

    def test_a_long_label_is_cut_but_no_icon_is(self, run_in_page):
        state = _fit(run_in_page, 300)  # room 188: icons (72) and 64 of label fit
        assert (state["cap"], state["cramped"]) == ("188px", False)
        assert state["minWidths"] == ["30px", "30px"]

    def test_with_less_room_only_the_icons_stay(self, run_in_page):
        state = _fit(run_in_page, 220)  # room 108 < 72 + 64
        assert (state["cap"], state["cramped"]) == ("108px", True)
        assert state["shown"] == ["voice_answer", "grading_status"]

    def test_with_less_still_the_last_buttons_are_left_out_whole(self, run_in_page):
        state = _fit(run_in_page, 160)  # room 48: one icon
        assert (state["cramped"], state["shown"]) == (True, ["voice_answer"])

    def test_with_no_room_nothing_is_shown(self, run_in_page):
        state = _fit(run_in_page, 110)
        assert (state["cap"], state["shown"]) == ("0px", [])

    def test_every_button_takes_edits_height(self, run_in_page):
        assert _fit(run_in_page, 400)["heights"] == ["23px", "23px"]

    def test_it_refits_when_anki_swaps_the_middle_cell_and_on_resize(self, run_in_page):
        wide, swapped, resized = run_in_page(
            _ANKI_BAR,
            _LAYOUT,
            "ansbut._left = 400;",
            _voice(),
            _status(),
            'fitted("wide");',
            # Anki replaces #middle (showAnswer): Again where Show Answer was, further left.
            "ansbut._left = 160; mutated(middle);",
            'fitted("answer buttons");',
            "ansbut._left = 400; fireWindow('resize');",
            'fitted("resized");',
        )
        assert wide["shown"] == ["voice_answer", "grading_status"]
        assert swapped["shown"] == ["voice_answer"]
        assert resized["shown"] == wide["shown"]
        assert resized["cramped"] is False
