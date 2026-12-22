"""Grading Status' Grading order page: its ops in Python, and its script in node (ADR-094)."""

from __future__ import annotations

import json
from typing import Any

import pytest

from tests.gui.aqt_stubs import install_gui_stubs

install_gui_stubs()

from omnia.core.reviewer.ease_pipeline import GraderSlot, GradeSource  # noqa: E402
from omnia.core.system import anki_compat  # noqa: E402
from omnia.gui.grading.settings.grading_status import page as page_module  # noqa: E402
from omnia.gui.grading.settings.grading_status.page import (  # noqa: E402
    GradingOrderPage,
)
from omnia.gui.shell.kit.assets import (  # noqa: E402
    choice_menu,
    read_asset,
    with_i18n,
    with_sender,
)
from omnia.gui.shell.kit.embedded import FrameHost  # noqa: E402

_SLOTS = (
    GraderSlot("auto_flip", 0, 0, False),
    GraderSlot(
        "answer_grading",
        100,
        100,
        True,
        measures=frozenset({GradeSource.TYPED, GradeSource.CHOICE}),
    ),
    GraderSlot(
        "voice_answer", 105, 105, True, measures=frozenset({GradeSource.SPOKEN})
    ),
    GraderSlot("overdue_guard", 200, 200, True, rule=True),
)
_NAMES = {
    "answer_grading": "Answer Grading",
    "voice_answer": "Voice Answer",
    "overdue_guard": "Overdue Guard",
    "auto_flip": "Auto Flip",
}


class _Repo:
    def __init__(self, section: dict) -> None:
        self.section = section

    def raw_section(self, _plugin_id: str) -> dict:
        return json.loads(json.dumps(self.section))


class _Writes:
    def __init__(self, repo: _Repo) -> None:
        self.repo = repo
        self.calls: list = []

    def __call__(self, values, before) -> dict:
        self.calls.append((dict(values), before))
        self.repo.section.update(values)
        return {}


@pytest.fixture
def page(monkeypatch):
    monkeypatch.setattr(
        anki_compat, "note_type_id_names", lambda: [(77, "Vocab"), (78, "Basic")]
    )
    templates = {"Vocab": ["mean2word", "word2mean"], "Basic": ["Card 1"]}
    monkeypatch.setattr(
        anki_compat, "note_type_template_names", lambda name: templates[name]
    )
    repo = _Repo({"grader_order": {"gone_feature": 7}})
    writes = _Writes(repo)
    host = FrameHost(
        eval_js=lambda _js: None, set_html=lambda _h: None, parent_widget=lambda: None
    )
    built = GradingOrderPage(
        repo, host, slots=lambda: _SLOTS, names=lambda: _NAMES, write=writes
    )
    built.writes = writes  # type: ignore[attr-defined]
    return built


class TestWhatItDraws:
    def test_the_graders_then_the_rule_and_what_each_measures(self, page):
        payload = page.payload("")

        assert [row["id"] for row in payload["rows"]] == [
            "answer_grading",
            "voice_answer",
            "overdue_guard",
        ]
        assert payload["rows"][0]["measures"] == "choices and quizzes, typed answers"
        assert payload["rows"][2]["rule"] is True
        assert payload["warnings"] == []
        assert payload["noteTypes"] == [
            {"id": "77", "name": "Vocab", "templates": ["mean2word", "word2mean"]},
            {"id": "78", "name": "Basic", "templates": ["Card 1"]},
        ]

    def test_a_note_type_without_its_own_reads_the_default(self, page):
        payload = page.payload("77")

        assert payload["own"] is False and payload["noteType"] == "77"
        assert payload["parent"] == "every note type"

    def test_a_card_type_without_its_own_uses_its_note_types(self, page):
        page.writes.repo.section["note_type_overrides"] = {
            "77": {"name": "Vocab", "values": {"grader_order": {"answer_grading": 110}}}
        }

        payload = page.payload("77", "mean2word")

        assert payload["own"] is False and payload["template"] == "mean2word"
        assert payload["parent"] == "Vocab"
        assert [r["id"] for r in payload["rows"]][:2] == [
            "voice_answer",
            "answer_grading",
        ]

    def test_a_card_types_own_order_wins_over_its_note_types(self, page):
        page.writes.repo.section["note_type_overrides"] = {
            "77": {"name": "Vocab", "values": {"grader_order": {"answer_grading": 110}}}
        }
        page.writes.repo.section["template_overrides"] = {
            "77": {"mean2word": {"answer_grading": 100, "voice_answer": 105}}
        }

        payload = page.payload("77", "mean2word")

        assert payload["own"] is True
        assert [r["id"] for r in payload["rows"]][:2] == [
            "answer_grading",
            "voice_answer",
        ]
        assert page.payload("77", "word2mean")["own"] is False


class TestASave:
    def test_a_new_default_order_keeps_what_it_does_not_draw(self, page):
        reply = page.save({"ids": ["voice_answer", "answer_grading", "overdue_guard"]})

        [(values, before)] = page.writes.calls
        assert values == {
            "grader_order": {
                "gone_feature": 7,
                "voice_answer": 100,
                "answer_grading": 105,
                "overdue_guard": 200,
            }
        }
        assert before is None  # its own key, remembered by the window
        assert reply["summary"] == "Grading order saved"

    def test_the_rule_first_is_saved_and_warned_of(self, page, monkeypatch):
        # The page draws what the pipeline says after the save: here, the rule first.
        moved = (_SLOTS[3], _SLOTS[1], _SLOTS[2])
        reply = page.save({"ids": ["overdue_guard", "answer_grading", "voice_answer"]})
        monkeypatch.setattr(page, "_slots", lambda: moved)

        assert page.writes.calls[0][0]["grader_order"]["overdue_guard"] == 100
        assert reply["warnings"] == []  # the stub pipeline did not move
        [warning] = page.payload("")["warnings"]
        assert warning.startswith("Overdue Guard runs before Answer Grading")

    def test_reset_writes_nothing_for_every_note_type(self, page):
        reply = page.save({"ids": []})

        assert page.writes.calls == [({"grader_order": {}}, None)]
        assert reply["summary"] == "Grading order reset"

    def test_a_note_types_own_order_goes_in_its_override_entry(self, page):
        page.save({"ids": ["voice_answer", "answer_grading"], "noteType": "77"})

        [(values, before)] = page.writes.calls
        assert values == {
            "note_type_overrides": {
                "77": {
                    "name": "Vocab",
                    "values": {
                        "grader_order": {"voice_answer": 100, "answer_grading": 105}
                    },
                }
            }
        }
        assert before == {"note_type_overrides": {}}
        assert page.payload("77")["own"] is True
        assert [r["id"] for r in page.payload("77")["rows"]][:2] == [
            "voice_answer",
            "answer_grading",
        ]

    def test_resetting_a_note_type_drops_only_its_order(self, page):
        page.writes.repo.section["note_type_overrides"] = {
            "77": {
                "name": "Vocab",
                "values": {"grader_order": {"voice_answer": 1}, "compact": True},
            }
        }

        page.save({"ids": [], "noteType": "77"})

        values = page.writes.calls[0][0]["note_type_overrides"]["77"]["values"]
        assert values == {"compact": True}

    def test_resetting_a_note_type_with_nothing_else_drops_its_entry(self, page):
        page.writes.repo.section["note_type_overrides"] = {
            "77": {"name": "Vocab", "values": {"grader_order": {"voice_answer": 1}}}
        }

        page.save({"ids": [], "noteType": "77"})

        assert page.writes.calls[0][0] == {"note_type_overrides": {}}

    def test_a_card_types_own_order_goes_in_the_template_map(self, page):
        page.writes.repo.section["template_overrides"] = {
            "77": {"word2mean": {"voice_answer": 1}}
        }

        page.save(
            {
                "ids": ["voice_answer", "answer_grading"],
                "noteType": "77",
                "template": "mean2word",
            }
        )

        [(values, before)] = page.writes.calls
        assert values == {
            "template_overrides": {
                "77": {
                    "word2mean": {"voice_answer": 1},
                    "mean2word": {"voice_answer": 100, "answer_grading": 105},
                }
            }
        }
        assert before is None
        assert page.payload("77", "mean2word")["own"] is True
        assert page.payload("77")["own"] is False  # the note type is untouched

    def test_resetting_a_card_type_clears_only_that_scope(self, page):
        page.writes.repo.section["template_overrides"] = {
            "77": {"mean2word": {"voice_answer": 1}},
            "78": {"Card 1": {"voice_answer": 1}},
        }

        page.save({"ids": [], "noteType": "77", "template": "mean2word"})

        assert page.writes.calls[0][0] == {
            "template_overrides": {"78": {"Card 1": {"voice_answer": 1}}}
        }

    def test_a_template_without_a_note_type_is_every_note_types_order(self, page):
        page.save({"ids": ["voice_answer"], "template": "mean2word"})

        assert "grader_order" in page.writes.calls[0][0]

    def test_a_failed_write_is_said(self, page):
        page._write = lambda values, before: {"error": "disk full"}

        assert page.save({"ids": ["voice_answer"]}) == {"error": "disk full"}


_HARNESS = """
make(document.body, "div", {id: "go-note-type"});
make(document.body, "div", {id: "go-inherit"});
make(document.body, "span", {id: "go-own"});
make(document.body, "button", {id: "go-customise"});
make(document.body, "div", {id: "go-warning"});
make(document.body, "ol", {id: "go-list"});
make(document.body, "button", {id: "go-reset"});
make(document.body, "span", {id: "go-msg"});
make(document.body, "div", {id: "go-copy"});
make(document.body, "div", {id: "go-copy-to"});
make(document.body, "div", {id: "go-replace"});
make(document.body, "span", {id: "go-replace-text"});
make(document.body, "button", {id: "go-replace-yes"});
make(document.body, "button", {id: "go-replace-no"});
window.__GO = %(payload)s;
const sent = [];
const told = [];
window.omniaHost = {
  saved: function (summary, note) { told.push(["saved", summary, note]); },
  refused: function (reason) { told.push(["refused", reason]); },
};
let replies = {order: window.__GO, order_set: {warnings: [], summary: "Grading order saved"}};
pycmd = function (msg, cb) {
  const env = JSON.parse(msg.slice("omnia:".length));
  sent.push([env.op, env.data]);
  if (cb) { cb(replies[env.op]); }
};
function $(id) { return document.getElementById(id); }
function items() { return $("go-list").children; }
"""


def _run(run_in_page, payload: dict[str, Any], *steps: str) -> list:
    harness = _HARNESS % {"payload": json.dumps(payload)}
    _css, menu = choice_menu()
    order = read_asset(page_module.__file__, "web", "order.js")
    script = with_i18n(with_sender(menu + "\n" + order))
    return run_in_page(harness, script, *steps)


@pytest.fixture
def payload(page) -> dict:
    return page.payload("")


class TestACopy:
    def test_a_note_types_own_order_is_copied_to_a_card_type(self, page):
        page.save({"ids": ["voice_answer", "answer_grading"], "noteType": "77"})

        answer = page.copy(
            {"noteType": "77", "to": {"noteType": "78", "template": "Card 1"}}
        )

        assert answer["copied"] == "Basic › Card 1"
        assert [r["id"] for r in page.payload("78", "Card 1")["rows"]][:2] == [
            "voice_answer",
            "answer_grading",
        ]
        assert page.payload("78", "Card 1")["own"] is True

    def test_a_target_with_its_own_is_asked_about_first(self, page):
        page.save({"ids": ["voice_answer", "answer_grading"], "noteType": "77"})
        page.save({"ids": ["answer_grading", "voice_answer"], "noteType": "78"})
        writes = len(page.writes.calls)

        asked = page.copy({"noteType": "77", "to": {"noteType": "78"}})
        assert asked == {"exists": "Basic"} and len(page.writes.calls) == writes

        page.copy({"noteType": "77", "to": {"noteType": "78"}, "replace": True})
        assert page.payload("78")["rows"][0]["id"] == "voice_answer"

    def test_a_copy_is_whole_and_replaces_the_targets_own(self, page):
        # What 77 stores for a grader switched off now goes with the copy; what 78 stored
        # for one is not kept beside it.
        entry = {"name": "Vocab", "values": {"grader_order": {"gone_feature": 3}}}
        stale = {"name": "Basic", "values": {"grader_order": {"other_gone": 9}}}
        page.writes.repo.section["note_type_overrides"] = {"77": entry, "78": stale}
        page.save({"ids": ["voice_answer", "answer_grading"], "noteType": "77"})

        page.copy({"noteType": "77", "to": {"noteType": "78"}, "replace": True})

        overrides = page.writes.repo.section["note_type_overrides"]
        copied = overrides["78"]["values"]["grader_order"]
        assert copied["gone_feature"] == 3 and "other_gone" not in copied
        assert [r["id"] for r in page.payload("78")["rows"]][:2] == [
            "voice_answer",
            "answer_grading",
        ]

    def test_nothing_of_its_own_or_no_target_is_refused(self, page):
        assert "error" in page.copy({"noteType": "77", "to": {"noteType": "78"}})
        assert "error" in page.copy({"noteType": "", "to": {"noteType": "78"}})
        page.save({"ids": ["voice_answer"], "noteType": "77"})
        assert "error" in page.copy({"noteType": "77", "to": {"noteType": "77"}})
        assert "error" in page.copy({"noteType": "77", "to": "78"})


class TestTheScript:
    def test_dragging_the_rule_first_sends_the_order_and_shows_the_warning(
        self, run_in_page, payload
    ):
        warned = dict(
            payload,
            warnings=["Overdue Guard runs before Answer Grading, Voice Answer: …"],
        )
        sent, told, shown = _run(
            run_in_page,
            payload,
            f"replies.order = {json.dumps(warned)};"
            "fire(items()[2], 'dragstart'); fire(items()[0], 'drop');"
            "out.push(sent); out.push(told);"
            "out.push([$('go-warning').hidden, $('go-warning').textContent]);",
        )

        assert sent[0] == [
            "order_set",
            {
                "ids": ["overdue_guard", "answer_grading", "voice_answer"],
                "noteType": "",
                "template": "",
            },
        ]
        assert told == [["saved", "Grading order saved", ""]]
        assert shown[0] is False and shown[1].startswith("Overdue Guard runs before")

    def test_the_arrows_move_a_row(self, run_in_page, payload):
        (sent,) = _run(
            run_in_page,
            payload,
            "fire(items()[0].querySelectorAll('button')[1], 'click'); out.push(sent);",
        )

        assert sent[0][1]["ids"] == ["voice_answer", "answer_grading", "overdue_guard"]

    def test_reset_sends_an_empty_order(self, run_in_page, payload):
        moved = dict(payload, rows=[dict(payload["rows"][0], moved=True)])
        (sent,) = _run(
            run_in_page, moved, "fire($('go-reset'), 'click'); out.push(sent);"
        )

        assert sent[0] == ["order_set", {"ids": [], "noteType": "", "template": ""}]

    def test_a_refused_save_is_said_to_the_window(self, run_in_page, payload):
        (told,) = _run(
            run_in_page,
            payload,
            "replies.order_set = {error: 'disk full'};"
            "fire(items()[0].querySelectorAll('button')[1], 'click'); out.push(told);",
        )

        assert told == [["refused", "disk full"]]

    def test_the_picker_lists_each_note_type_and_its_card_types(
        self, run_in_page, payload
    ):
        (names,) = _run(
            run_in_page,
            payload,
            "fire($('go-note-type').querySelector('.omnia-mm-button'), 'click');"
            "out.push(document.querySelectorAll('.omnia-mm-item').map(function (i) {"
            "  return [i.querySelector('.omnia-mm-name').textContent,"
            "    i.classList.contains('omnia-cm-indent')]; }));",
        )

        assert names == [
            ["Every note type", False],
            ["Vocab", False],
            ["Vocab › mean2word", True],
            ["Vocab › word2mean", True],
            ["Basic", False],
            ["Basic › Card 1", True],
        ]

    def test_picking_a_card_type_asks_for_its_order(self, run_in_page, payload):
        (sent,) = _run(
            run_in_page,
            payload,
            "fire($('go-note-type').querySelector('.omnia-mm-button'), 'click');"
            "fire(document.querySelectorAll('.omnia-mm-item')[2], 'click');"
            "out.push(sent);",
        )

        assert sent == [["order", {"noteType": "77", "template": "mean2word"}]]

    def test_an_inheriting_card_type_offers_to_customise_it(self, run_in_page, payload):
        scoped = dict(
            payload, noteType="77", template="mean2word", own=False, parent="Vocab"
        )
        shown, sent = _run(
            run_in_page,
            scoped,
            "out.push([$('go-own').textContent, $('go-customise').textContent,"
            "  $('go-customise').hidden, $('go-reset').disabled]);"
            "fire($('go-customise'), 'click'); out.push(sent);",
        )

        assert shown == [
            "Uses Vocab's order.",
            "Customise for this card type",
            False,
            True,
        ]
        assert sent[0] == [
            "order_set",
            {
                "ids": ["answer_grading", "voice_answer", "overdue_guard"],
                "noteType": "77",
                "template": "mean2word",
            },
        ]


class TestCopyInTheScript:
    def _own(self, payload) -> dict:
        return dict(payload, noteType="77", template="", own=True)

    def test_it_shows_for_a_scope_with_its_own_order_only(self, run_in_page, payload):
        own, inheriting, every = _run(
            run_in_page,
            self._own(payload),
            "out.push($('go-copy').hidden);",
            f"replies.order = {json.dumps(dict(payload, noteType='78', own=False))};"
            "window.gradingOrder.refresh(); out.push($('go-copy').hidden);",
            f"replies.order = {json.dumps(payload)};"
            "window.gradingOrder.refresh(); out.push($('go-copy').hidden);",
        )

        assert (own, inheriting, every) == (False, True, True)

    def test_it_offers_every_other_scope_and_asks_before_replacing(
        self, run_in_page, payload
    ):
        names, asked, sent = _run(
            run_in_page,
            self._own(payload),
            "fire($('go-copy-to').querySelector('.omnia-mm-button'), 'click');"
            "out.push(document.querySelectorAll('.omnia-mm-item').map(function (i) {"
            "  return i.querySelector('.omnia-mm-name').textContent; }));",
            "replies.order_copy = {exists: 'Basic'};"
            "fire(document.querySelectorAll('.omnia-mm-item')[2], 'click');"
            "out.push([$('go-replace').hidden, $('go-replace-text').textContent]);",
            "replies.order_copy = {copied: 'Basic', summary: 'copied'};"
            "fire($('go-replace-yes'), 'click');"
            "out.push(sent.filter(function (s) { return s[0] === 'order_copy'; })"
            ".map(function (s) { return [s[1].to.noteType, s[1].replace]; }));",
        )

        assert names == [
            "Vocab › mean2word",
            "Vocab › word2mean",
            "Basic",
            "Basic › Card 1",
        ]
        assert asked == [False, "Basic already has an order of its own. Replace it?"]
        assert sent == [["78", False], ["78", True]]


class TestTheDocument:
    def test_the_scope_picker_is_the_kits_styled_menu_not_a_native_select(self, page):
        html = page_module.build_order_html(page.payload(""), dark=True)

        assert "<select id" not in html
        assert "OmniaChoiceMenu" in html and ".omnia-mm-button" in html
        assert 'class="omnia-dark"' in html
