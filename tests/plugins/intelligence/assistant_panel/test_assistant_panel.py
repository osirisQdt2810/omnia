"""The panel's facility: its button, its keys, and nothing left when it stops."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from omnia.core.components.config.repository import ConfigRepository
from omnia.core.components.config.storage import TomlConfigLoader
from omnia.core.intelligence.assistant import AssistantSettings
from omnia.core.intelligence.assistant.answering.quick_asks import QuickAskBook
from omnia.core.reviewer.bottom_bar import BottomBar
from omnia.core.reviewer.ease_pipeline import EasePipeline
from omnia.core.reviewer.reading_pause import ReadingPause
from omnia.core.reviewer.web_injector import WebInjector
from omnia.core.system import anki_compat
from omnia.plugins.intelligence.assistant_panel import AssistantPanelFacility


@pytest.fixture
def rig(tmp_path, gui_hooks, monkeypatch):
    monkeypatch.setattr(anki_compat, "shortcut_already_taken", lambda _seq: [])
    monkeypatch.setattr(anki_compat, "reviewer_eval", lambda _js: None)
    monkeypatch.setattr(anki_compat, "reviewer_bottom_eval", lambda _js: None)
    web = WebInjector()
    ctx = SimpleNamespace(
        config=ConfigRepository(TomlConfigLoader(tmp_path)),
        web=web,
        bar=BottomBar(web),
        ease=EasePipeline(),
        reading=ReadingPause(),
        providers=SimpleNamespace(for_plugin=lambda consumer: f"for {consumer}"),
        paths=SimpleNamespace(user_files_dir=tmp_path / "user_files"),
    )
    facility = AssistantPanelFacility()
    facility.id = "assistant_panel"
    facility.on_enable(ctx)
    return SimpleNamespace(facility=facility, ctx=ctx, hooks=gui_hooks)


class TestTheButton:
    def test_it_comes_first_in_the_bar_with_its_key_in_its_tip(self, rig):
        rig.hooks.reviewer_did_show_question.fire(SimpleNamespace(id=1))

        [spec] = rig.ctx.bar.specs()
        assert spec["icon"] == "💬" and spec["order"] == 5
        assert spec["click"] == "omnia:assistant_panel:toggle"
        assert "Ask about this card (" in spec["name"]

    def test_switched_off_it_goes_at_the_next_card(self, rig):
        AssistantSettings(rig.ctx.config).set_card_button(False)

        rig.hooks.reviewer_did_show_question.fire(SimpleNamespace(id=1))

        assert rig.ctx.bar.specs() == []


class TestTheKeys:
    def test_the_panels_and_each_asks_own_are_bound(self, rig):
        QuickAskBook(rig.ctx.config).save(
            [
                {"id": "", "name": "a", "text": "a", "shortcut": "F9"},
                {"id": "", "name": "b", "text": "b"},
            ]
        )
        keys: list = []

        rig.hooks.state_shortcuts_will_change.fire("review", keys)
        assert [key for key, _action in keys] == ["Ctrl+Shift+E", "F9"]

        rig.facility.on_disable(rig.ctx)
        for _key, action in keys:
            action()  # the reviewer has not rebuilt its key list yet


class TestAnkisAutoAdvance:
    @pytest.fixture
    def advance(self, monkeypatch):
        calls: list[str] = []
        state = {"on": True}

        def pause():
            was, state["on"] = state["on"], False
            calls.append("pause")
            return was

        monkeypatch.setattr(anki_compat, "pause_auto_advance", pause)
        monkeypatch.setattr(
            anki_compat, "resume_auto_advance", lambda: calls.append("resume")
        )
        monkeypatch.setattr(
            anki_compat, "current_card", lambda: SimpleNamespace(id=701)
        )
        return SimpleNamespace(calls=calls, state=state)

    def test_it_waits_while_something_is_read_over_the_card(self, rig, advance):
        rig.ctx.reading.hold("assistant_panel", 701)
        rig.ctx.reading.release("assistant_panel")

        assert advance.calls == ["pause", "resume"]

    def test_it_is_not_started_when_it_was_off(self, rig, advance):
        advance.state["on"] = False

        rig.ctx.reading.hold("assistant_panel", 701)
        rig.ctx.reading.release("assistant_panel")

        assert advance.calls == ["pause"]


class TestStopping:
    def test_nothing_is_left(self, rig):
        rig.hooks.reviewer_did_show_question.fire(SimpleNamespace(id=1))

        rig.facility.on_disable(rig.ctx)

        assert rig.ctx.bar.specs() == [] and rig.ctx.web.collect_js("question") == ""
        assert rig.hooks.reviewer_did_show_question.count() == 0
        assert rig.hooks.state_shortcuts_will_change.count() == 0
