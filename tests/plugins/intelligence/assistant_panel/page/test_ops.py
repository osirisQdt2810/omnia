"""The page's ops: only from the reviewer, and each asks for no more than it may."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from omnia.plugins.intelligence.assistant_panel.page import PanelOps
from tests.plugins.intelligence.assistant_panel.asking.panel_fakes import (
    FakeSurface,
    answer,
)

_REVIEWER = object()


@pytest.fixture
def rig():
    calls: list = []
    note = [601]
    talk = SimpleNamespace(
        ask=lambda *args: calls.append(("ask", *args)) or {"request": 1},
        send=lambda *args: calls.append(("send", *args)) or {"request": 2},
        reply=lambda turn: answer("**Hi**") if turn == 0 else None,
        note_to_save=lambda: note[0],
        cites=lambda path, section: (path, section) == ("auto-flip/README.md", 1),
        focus=lambda inside: calls.append(("focus", inside)),
        **{
            name: (lambda name=name: calls.append((name,)))
            for name in ("toggle", "close", "stop", "press_mic")
        },
    )
    surface = FakeSurface()
    writer = SimpleNamespace(
        save=lambda *args: calls.append(("save", *args[:4])) or args[4]("")
    )
    windows = SimpleNamespace(
        guide=lambda *args: calls.append(("guide", *args)),
        settings=lambda ai: calls.append(("settings", ai)),
    )
    settings = SimpleNamespace(set_panel_width=lambda w: calls.append(("width", w)))
    ops = PanelOps(
        talk,
        settings,
        writer=writer,
        view=surface,
        from_reviewer=lambda context: context is _REVIEWER,
        windows=windows,
    ).handlers()
    return SimpleNamespace(ops=ops, calls=calls, note=note, surface=surface)


class TestOps:
    def test_a_preview_reaches_nothing(self, rig):
        for op in rig.ops:
            assert rig.ops[op]({}, object()) == {"ok": False}
        assert rig.calls == []

    def test_questions_reach_the_conversation(self, rig):
        data = {"id": "a", "text": "why?", "selection": "x", "again": True}

        assert rig.ops["ask"](data, _REVIEWER) == {"request": 1}
        assert rig.ops["send"](data, _REVIEWER) == {"request": 2}
        assert rig.calls == [("ask", "a", "x", True), ("send", "why?", "x", True)]

    def test_the_width_is_kept_inside_its_bounds(self, rig):
        rig.ops["width"]({"width": 5000}, _REVIEWER)
        rig.ops["width"]({"width": "x"}, _REVIEWER)

        assert rig.calls == [("width", 900), ("width", 300)]

    def test_an_answer_is_saved_and_said(self, rig):
        data = {"turn": 0, "field": "Notes", "mode": "append"}

        assert rig.ops["save"](data, _REVIEWER) == {"ok": True}

        assert rig.calls == [
            ("save", 601, "Notes", "<p><strong>Hi</strong></p>", False)
        ]
        assert rig.surface.calls == [
            ("status", {"text": "Saved to Notes.", "error": False})
        ]
        assert "error" in rig.ops["save"]({**data, "turn": 7}, _REVIEWER)
        rig.note[0] = 0
        assert "error" in rig.ops["save"](data, _REVIEWER) and len(rig.calls) == 1

    def test_only_a_cited_guide_opens(self, rig):
        ref = {"path": "auto-flip/README.md", "section": 1}

        rig.ops["source"]({"ref": ref}, _REVIEWER)
        rig.ops["source"]({"ref": {**ref, "section": 2}}, _REVIEWER)

        assert rig.calls == [("guide", "auto-flip/README.md", 1)]
