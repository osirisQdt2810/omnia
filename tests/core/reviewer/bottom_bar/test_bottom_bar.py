"""``core/reviewer/bottom_bar``: the seam that keeps plugin buttons in Anki's bottom bar.

Against the stubbed ``aqt``: what is evaluated in which webview, which messages are routed, and
what is left after a teardown. The scripts themselves are tested in ``test_bar_js`` and
``test_popover_js``.
"""

from __future__ import annotations

import json
import types

import pytest

from omnia.core.reviewer.bottom_bar import (
    BAR_PLACEMENTS,
    BOTTOM_BAR,
    NAMESPACE,
    BarButton,
    BottomBar,
    ButtonLook,
)
from omnia.core.reviewer.bottom_bar.bar_page import BarPage
from omnia.core.reviewer.bottom_bar.popover import Popover
from omnia.core.reviewer.placement.corner import CORNERS
from omnia.core.reviewer.web_injector import WebInjector
from omnia.core.system import anki_compat

_VOICE = BarButton(order=10, click_op="toggle")
_STATUS = BarButton(order=20, panel=True)
_MIC = ButtonLook("🎤", tip="Answer by voice")
_SCALE = ButtonLook("⚖", "→ Good")


@pytest.fixture
def page(monkeypatch, gui_hooks):
    """A reviewer on screen: records what is evaluated in the bar and in the card webviews."""
    reviewer = types.SimpleNamespace(state="question")
    window = types.SimpleNamespace(state="review", reviewer=reviewer)
    space = types.SimpleNamespace(
        bar=[],
        card=[],
        reviewer=reviewer,
        window=window,
        hooks=gui_hooks,
        # Anki bridges the bottom webview with ReviewerBottomBar(reviewer).
        from_bar=types.SimpleNamespace(reviewer=reviewer),
    )
    monkeypatch.setattr(anki_compat, "main_window", lambda: window)
    monkeypatch.setattr(anki_compat, "reviewer_bottom_eval", space.bar.append)
    monkeypatch.setattr(anki_compat, "reviewer_eval", space.card.append)
    web = WebInjector()
    space.web = web
    space.seam = BottomBar(web)
    return space


def _plugins(js: list[str]) -> list[list[str]]:
    """The plugin order of every ``ensure`` statement among ``js``."""
    found = []
    for statement in js:
        if "window.omniaBar.ensure(" in statement:
            specs = json.loads(statement.rsplit("ensure(", 1)[1][: -len(");")])
            found.append([spec["plugin"] for spec in specs])
    return found


#: ``_send``'s default context: the live reviewer's bottom bar.
_FROM_BAR = object()


def _send(page, message: str, context=_FROM_BAR):
    """Fire the bridge hook as Anki does for a ``pycmd`` from ``context``."""
    return page.hooks.webview_did_receive_js_message.fire(
        (False, None), message, page.from_bar if context is _FROM_BAR else context
    )


class TestPlacements:
    def test_the_bar_comes_first_then_the_corners(self):
        assert BAR_PLACEMENTS.values == (BOTTOM_BAR, *CORNERS)
        assert BAR_PLACEMENTS.labels[BOTTOM_BAR].vi

    def test_an_unknown_value_reads_as_the_bar(self):
        assert BAR_PLACEMENTS.normalize("middle") == BOTTOM_BAR
        assert BAR_PLACEMENTS.normalize("top_left") == "top_left"


class TestRegistration:
    def test_buttons_are_drawn_in_their_declared_order(self, page):
        page.seam.add_button("grading_status", _STATUS)
        page.seam.add_button("voice_answer", _VOICE)
        page.seam.show("grading_status", _SCALE)
        page.seam.show("voice_answer", _MIC)

        assert [s["plugin"] for s in page.seam.specs()] == [
            "voice_answer",
            "grading_status",
        ]

    def test_a_button_is_drawn_from_its_first_look(self, page):
        page.seam.add_button("voice_answer", _VOICE)
        assert page.seam.specs() == [] and page.bar == []

        page.seam.show("voice_answer", _MIC)

        assert page.bar == [
            BarPage.upsert_js(_VOICE.spec("voice_answer", _MIC)),
        ]

    def test_no_look_takes_the_button_off_for_this_card(self, page):
        page.seam.add_button("grading_status", _STATUS)
        page.seam.show("grading_status", _SCALE)
        page.seam.show("grading_status", None)
        page.seam.show("grading_status", None)  # nothing left to drop

        assert page.bar[1:] == [BarPage.drop_js("grading_status")]
        assert page.seam.specs() == []

    def test_a_plugins_further_button_takes_its_own_place(self, page):
        check = BarButton(order=15, click_op="pron_toggle")
        page.seam.add_button("grading_status", _STATUS)
        page.seam.add_button("voice_answer", _VOICE)
        page.seam.add_button("voice_answer", check, name="pron")
        page.seam.show("grading_status", _SCALE)
        page.seam.show("voice_answer", _MIC)
        page.seam.show("voice_answer", ButtonLook("🗣", enabled=False), name="pron")

        specs = page.seam.specs()
        assert [s["plugin"] for s in specs] == [
            "voice_answer",
            "voice_answer.pron",
            "grading_status",
        ]
        assert specs[1]["click"] == "omnia:voice_answer:pron_toggle"

    def test_a_late_look_of_a_switched_off_plugin_is_dropped(self, page):
        page.seam.show("voice_answer", _MIC)
        assert page.bar == []

    def test_nothing_is_evaluated_outside_the_review_screen(self, page):
        # The bottom webview is shared with the deck browser and the overview.
        page.window.state = "overview"
        page.seam.add_button("voice_answer", _VOICE)
        page.seam.show("voice_answer", _MIC)
        page.seam.remove_button("voice_answer")
        assert (page.bar, page.card) == ([], [])


class TestRemoval:
    def test_removing_one_button_drops_it_and_closes_its_popover(self, page):
        page.seam.add_button("voice_answer", _VOICE)
        page.seam.add_button("grading_status", _STATUS)
        page.seam.remove_button("grading_status")

        assert page.bar == [BarPage.drop_js("grading_status")]
        assert page.card == [Popover.close_js("grading_status")]

    def test_removing_a_plugin_takes_every_one_of_its_buttons(self, page):
        page.seam.add_button("voice_answer", _VOICE)
        page.seam.add_button("voice_answer", _VOICE, name="pron")
        page.seam.add_button("grading_status", _STATUS)
        page.seam.remove_button("voice_answer")

        assert sorted(page.bar) == sorted(
            [BarPage.drop_js("voice_answer"), BarPage.drop_js("voice_answer.pron")]
        )
        assert [s for s in page.seam._buttons] == ["grading_status"]

    def test_the_last_button_takes_the_row_and_both_scripts_with_it(self, page):
        page.seam.add_button("voice_answer", _VOICE)
        page.seam.show("voice_answer", _MIC)
        page.seam.remove_button("voice_answer")
        page.seam.remove_button("voice_answer")  # idempotent

        assert page.bar[-1] == BarPage.remove_js()
        assert page.card == [Popover.remove_js()]
        assert page.seam.specs() == []


class TestShowHooks:
    def test_install_is_idempotent_and_uninstall_detaches_everything(self, page):
        page.seam.install()
        page.seam.install()
        assert page.hooks.reviewer_did_show_question.count() == 1
        assert page.hooks.reviewer_did_show_answer.count() == 1

        page.seam.uninstall()
        page.seam.uninstall()
        assert page.hooks.reviewer_did_show_question.count() == 0
        assert page.web._router.dispatch(f"omnia:{NAMESPACE}:close", page.from_bar) == (
            False,
            None,
        )

    def test_every_show_puts_the_row_back_if_anki_rebuilt_the_bar(self, page):
        page.seam.install()
        page.seam.add_button("grading_status", _STATUS)
        page.seam.add_button("voice_answer", _VOICE)
        page.seam.show("grading_status", _SCALE)
        page.seam.show("voice_answer", _MIC)

        page.hooks.reviewer_did_show_question.fire(object())
        page.hooks.reviewer_did_show_answer.fire(object())

        assert _plugins(page.bar) == [["voice_answer", "grading_status"]] * 2

    def test_the_next_card_closes_every_popover(self, page):
        page.seam.install()
        page.seam.add_button("grading_status", _STATUS)
        page.hooks.reviewer_did_show_question.fire(object())
        assert page.card == [Popover.close_js()]

    def test_with_no_button_the_hooks_touch_nothing(self, page):
        page.seam.install()
        page.hooks.reviewer_did_show_question.fire(object())
        page.hooks.reviewer_did_show_answer.fire(object())
        assert (page.bar, page.card) == ([], [])


class TestRouting:
    @pytest.fixture
    def routed(self, page):
        page.web.install()
        page.seam.install()
        page.seam.add_button("grading_status", _STATUS)
        page.seam.add_button("voice_answer", _VOICE)
        page.seam.show("grading_status", _SCALE)
        page.seam.show("voice_answer", _MIC)
        page.card.clear()
        yield page
        page.seam.uninstall()
        page.web.uninstall()

    def test_hovering_a_panel_button_opens_its_panel_and_leaving_closes_it(
        self, routed
    ):
        assert _send(routed, "omnia:bottom_bar:hover:grading_status:0.084") == (
            True,
            {"ok": True},
        )
        _send(routed, "omnia:bottom_bar:leave:grading_status")

        assert routed.card == [
            Popover.peek_js("grading_status", 0.084),
            Popover.unpeek_js("grading_status"),
        ]

    def test_a_click_on_a_panel_button_pins_it_and_esc_closes(self, routed):
        _send(routed, "omnia:bottom_bar:pin:grading_status:0.084")
        _send(routed, "omnia:bottom_bar:close")
        assert routed.card == [
            Popover.pin_js("grading_status", 0.084),
            Popover.close_js(),
        ]

    def test_hovering_a_button_without_a_panel_shows_its_tip_and_follows_it(
        self, routed
    ):
        _send(routed, "omnia:bottom_bar:hover:voice_answer:0.012")
        routed.seam.show(
            "voice_answer", ButtonLook("🎤", "Recording…", "Press to stop")
        )
        routed.seam.show("voice_answer", ButtonLook("🎤", "Transcribing…"))
        _send(routed, "omnia:bottom_bar:leave:voice_answer")

        assert routed.card == [
            Popover.tip_js("Answer by voice", 0.012),
            Popover.tip_js("Press to stop", 0.012),
            Popover.untip_js(),  # the new look has no tip
            Popover.untip_js(),
        ]

    def test_a_tip_is_not_followed_once_the_pointer_left(self, routed):
        _send(routed, "omnia:bottom_bar:hover:voice_answer:0.012")
        _send(routed, "omnia:bottom_bar:leave:voice_answer")
        routed.card.clear()
        routed.seam.show("voice_answer", ButtonLook("🎤", tip="Press to stop"))
        assert routed.card == []

    def test_a_click_reaches_the_plugins_own_handler_from_the_bar(self, routed):
        seen = []
        routed.web.add_handler(
            "voice_answer", "toggle", lambda data, context: seen.append(context)
        )
        _send(routed, "omnia:voice_answer:toggle")
        assert seen == [routed.from_bar]
        assert anki_compat.is_reviewer_bottom_bar(seen[0]) is True

    def test_only_the_live_reviewers_bar_is_heard(self, routed):
        others = [
            routed.reviewer,  # the card webview: its context is the reviewer itself
            types.SimpleNamespace(reviewer=object()),  # a bar of another reviewer
            None,
        ]
        for context in others:
            assert _send(
                routed, "omnia:bottom_bar:hover:grading_status:0.084", context
            ) == (True, {"ok": False})
        assert routed.card == []

    def test_a_malformed_or_unknown_button_message_is_refused(self, routed):
        for message in (
            "omnia:bottom_bar:hover",
            "omnia:bottom_bar:hover:auto_flip:0.1",
            "omnia:bottom_bar:pin:voice_answer:0.1",  # no panel to pin
        ):
            _send(routed, message)
        assert routed.card == []
