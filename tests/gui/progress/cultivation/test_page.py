"""Cultivation's page, drawn in its pane: the card pushed in, its ops, and letting go.

Its *How it counts* tab sets every setting Cultivation declares (the start day, the suspended
cards), each saved to its own key: they had lost their controls when the feature moved into its
pane.
"""

from __future__ import annotations

import re
from datetime import date

import pytest

from tests.gui.aqt_stubs import install_gui_stubs

install_gui_stubs()

from omnia.gui.progress.cultivation import page as html_module  # noqa: E402
from omnia.gui.progress.cultivation.page import CultivationPage  # noqa: E402
from omnia.gui.shell.kit.assets import read_asset  # noqa: E402
from omnia.gui.shell.kit.embedded import FrameHost  # noqa: E402
from omnia.plugins.progress.cultivation import CultivationPlugin  # noqa: E402
from omnia.plugins.progress.cultivation.config import CultivationSettings  # noqa: E402


class _Plugin:
    """The plugin as the page uses it: listeners, refreshes, starting over, its settings."""

    def __init__(self) -> None:
        self.listeners: list = []
        self.calls: list = []
        self.settings = CultivationSettings(
            start_date="2026-11-01", include_suspended=True
        )

    def config_schema(self) -> list:
        return CultivationPlugin().config_schema()

    def count_from(self, day: date) -> None:
        self.calls.append(("count from", day))

    def count_suspended(self, include: bool) -> None:
        self.calls.append(("count suspended", include))

    def add_listener(self, listener) -> None:
        self.listeners.append(listener)

    def remove_listener(self, listener) -> None:
        self.listeners.remove(listener)

    def refresh_anki(self) -> None:
        self.calls.append("anki")

    def start_over(self) -> None:
        self.calls.append("start over")


@pytest.fixture
def setup():
    pushed: list[str] = []
    plugin = _Plugin()
    host = FrameHost(
        eval_js=pushed.append, set_html=lambda html: None, parent_widget=lambda: None
    )
    return CultivationPage(plugin, host), plugin, pushed


class TestThePage:
    def test_a_card_the_plugin_computes_is_pushed_into_the_page(self, setup):
        _page, plugin, pushed = setup

        plugin.listeners[0]("anki", {"level": 3})

        assert pushed == [
            'window.cultivation && window.cultivation.update("anki", {"level": 3})'
        ]

    def test_refresh_recomputes_the_card(self, setup):
        page, plugin, _ = setup

        assert page.ops()["refresh"]({}) is True
        assert plugin.calls == ["anki"]

    def test_it_answers_its_ops(self, setup):
        page, _plugin, _ = setup

        assert set(page.ops()) == {
            "refresh",
            "start_over",
            "start_date",
            "include_suspended",
        }

    def test_start_over_redraws_the_card(self, setup):
        page, plugin, _ = setup

        page.ops()["start_over"]({})

        assert plugin.calls == ["start over", "anki"]

    def test_closing_it_stops_the_plugin_telling_it(self, setup):
        page, plugin, _ = setup

        page.close()

        assert plugin.listeners == []


class TestItsSettings:
    """The start day and the suspended cards: a control each, saved to its own key."""

    def test_every_setting_cultivation_declares_has_a_control(self, setup):
        page, _plugin, _ = setup
        declared = {field.key for field in CultivationPlugin().config_schema()}

        drawn = {field["key"] for field in page.settings_payload()["fields"]}

        assert declared == {"start_date", "include_suspended"}
        assert drawn == declared == set(CultivationPage.CONTROLS)

    def test_each_is_baked_with_its_control_its_words_and_its_value(self, setup):
        page, _plugin, _ = setup

        payload = page.settings_payload()

        assert payload["today"] == date.today().isoformat()
        start, suspended = payload["fields"]
        assert (start["key"], start["control"], start["value"]) == (
            "start_date",
            "date",
            "2026-11-01",
        )
        assert start["label"] == "Count words reviewed since" and start["help"]
        assert (suspended["control"], suspended["value"]) == ("switch", True)
        assert suspended["label"] == "Count suspended and buried cards"

    def test_a_day_picked_is_counted_from_and_the_card_redrawn(self, setup):
        page, plugin, _ = setup

        answer = page.ops()["start_date"]({"value": "2026-10-15"})

        assert answer == {"saved": True, "value": "2026-10-15"}
        assert plugin.calls == [("count from", date(2026, 10, 15)), "anki"]

    @pytest.mark.parametrize("value", ["", "15/10/2026", None, "2999-01-01"])
    def test_a_day_that_is_not_one_or_has_not_come_is_refused(self, setup, value):
        page, plugin, _ = setup

        answer = page.ops()["start_date"]({"value": value})

        assert answer["error"] and plugin.calls == []

    @pytest.mark.parametrize("include", [False, True])
    def test_the_suspended_cards_switch_is_saved_and_the_card_redrawn(
        self, setup, include
    ):
        page, plugin, _ = setup

        answer = page.ops()["include_suspended"]({"value": include})

        assert answer == {"saved": True, "value": include}
        assert plugin.calls == [("count suspended", include), "anki"]


class TestItsSheet:
    def test_every_rule_body_has_its_selector(self):
        """A body left without its selector ends in a ``}`` that opens nothing, and the rule
        after it is dropped with it (the vocabulary card's warnings lost their style).
        """
        css = re.sub(
            r"/\*.*?\*/",
            "",
            read_asset(html_module.__file__, "web", "page.css"),
            flags=re.S,
        )
        depth = 0
        for brace in re.findall(r"[{}]", css):
            depth += 1 if brace == "{" else -1
            assert depth >= 0, "a } closes no rule"

        assert depth == 0


class TestSwitchedOff:
    """Off, the page still sets Cultivation up: its settings go to its config section."""

    @pytest.fixture
    def off(self):
        writes: list = []
        stored = CultivationSettings(start_date="2026-10-01", include_suspended=False)
        repo = type(
            "Repo",
            (),
            {
                "feature_settings": lambda self, _id: stored,
                "update_section": lambda self, section, values: writes.append(
                    (section, values)
                ),
            },
        )()
        pushed: list[str] = []
        plugin = _Plugin()
        host = FrameHost(
            eval_js=pushed.append,
            set_html=lambda html: None,
            parent_widget=lambda: None,
        )
        page = CultivationPage(plugin, host, repo=repo, running=False)
        return page, plugin, writes, pushed

    def test_it_shows_what_is_stored_and_says_it_is_off(self, off):
        page, _plugin, _writes, _pushed = off

        payload = page.settings_payload()

        assert payload["running"] is False
        assert [f["value"] for f in payload["fields"]] == ["2026-10-01", False]

    def test_a_setting_is_written_to_its_config_and_nothing_is_counted(self, off):
        page, plugin, writes, pushed = off

        page.ops()["start_date"]({"value": "2026-09-01"})
        page.ops()["include_suspended"]({"value": True})

        assert writes == [
            ("cultivation", {"start_date": "2026-09-01"}),
            ("cultivation", {"include_suspended": True}),
        ]
        assert plugin.calls == []  # the plugin, off, is never asked to count
        assert all('"off": true' in js for js in pushed)

    def test_refresh_says_it_is_off_and_start_over_is_refused(self, off):
        page, plugin, _writes, pushed = off

        page.ops()["refresh"]({})

        assert pushed[-1].endswith('{"domain": "anki", "off": true})')
        assert page.ops()["start_over"]({}) is False and plugin.calls == []
