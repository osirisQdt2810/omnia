"""The panel's script: every word from Python, its width in bounds, its style its own."""

from __future__ import annotations

import json

from omnia.core.language import i18n
from omnia.plugins.intelligence.assistant_panel.page.view import (
    CSS,
    LABELS,
    PanelView,
)


class TestPanelView:
    def test_it_opens_with_its_words_and_its_width_in_bounds(self):
        ran: list[str] = []

        i18n.set_language("vi")
        PanelView(ran.append, lambda: 5000).open({"asks": []})

        assert json.dumps(LABELS["title"].vi) in ran[0]
        assert '"width": 900' in ran[0] and "function omniaSideDrawer" in ran[0]

    def test_a_push_reaches_only_a_panel_on_the_page(self):
        ran: list[str] = []

        PanelView(ran.append, lambda: 380).call("chunk", {"text": "x"})

        assert ran == [
            "window.omniaAssistantPanel && "
            'window.omniaAssistantPanel.chunk({"text": "x"});'
        ]

    def test_it_wears_omnias_tokens_in_both_themes(self):
        assert "#omnia-ask-drawer {" in CSS and ".nightMode #omnia-ask-drawer" in CSS
