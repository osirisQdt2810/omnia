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
from omnia.gui.shell.kit.assets import read_asset, with_i18n, with_sender  # noqa: E402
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
            {"id": "77", "name": "Vocab"},
            {"id": "78", "name": "Basic"},
        ]

    def test_a_note_type_without_its_own_reads_the_default(self, page):
        payload = page.payload("77")

        assert payload["own"] is False and payload["noteType"] == "77"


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

    def test_a_failed_write_is_said(self, page):
        page._write = lambda values, before: {"error": "disk full"}

        assert page.save({"ids": ["voice_answer"]}) == {"error": "disk full"}


_HARNESS = """
make(document.body, "select", {id: "go-note-type"});
make(document.body, "span", {id: "go-own"});
make(document.body, "div", {id: "go-warning"});
make(document.body, "ol", {id: "go-list"});
make(document.body, "button", {id: "go-reset"});
make(document.body, "span", {id: "go-msg"});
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
    script = with_i18n(with_sender(read_asset(page_module.__file__, "web", "order.js")))
    return run_in_page(harness, script, *steps)


@pytest.fixture
def payload(page) -> dict:
    return page.payload("")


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

        assert sent[0] == ["order_set", {"ids": [], "noteType": ""}]

    def test_a_refused_save_is_said_to_the_window(self, run_in_page, payload):
        (told,) = _run(
            run_in_page,
            payload,
            "replies.order_set = {error: 'disk full'};"
            "fire(items()[0].querySelectorAll('button')[1], 'click'); out.push(told);",
        )

        assert told == [["refused", "disk full"]]

    def test_picking_a_note_type_asks_for_its_order(self, run_in_page, payload):
        (sent,) = _run(
            run_in_page,
            payload,
            "$('go-note-type').value = '77'; fire($('go-note-type'), 'change');"
            "out.push(sent);",
        )

        assert sent == [["order", {"noteType": "77"}]]
