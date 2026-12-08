"""The AI settings page keeps its subtab across a language switch (``window.omniaPlace``).

The settings window draws the page anew in the other language and hands it back what it said
before (gui/shell/settings 06-embed). Here the shipped page script is run whole on the shared
fake DOM (``tests/fake_dom.js``): once in one language to read its place, then built in the
other and handed that place.

Switching a subtab itself discards nothing (a default picked and not saved stays picked), so
it is not held back by the unsaved-changes guard; that is pinned here too.
"""

from __future__ import annotations

import json

import pytest

from omnia.core.language import i18n
from omnia.gui.intelligence.settings.document import build_ai_settings_html
from tests.gui.intelligence.settings.test_default_save_bar import _DEFAULTS, _PAGE

_CATALOG = {
    "llm_providers": ["gemini", "openai"],
    "image_providers": ["gemini", "openai"],
    "tts_providers": ["edge_tts"],
    "text_models": {"gemini": ["gemini-2.5-flash"], "openai": ["gpt-4o-mini"]},
    "image_models": {},
    "voices": {},
}

#: The Models list as Python pushes it while omnia-infer runs: two kinds, none listed yet.
_MODELS = {
    "page": "running",
    "headline": "",
    "filters": {
        "kinds": [{"id": "llm", "label": "Text"}, {"id": "tts", "label": "Sound"}],
        "kind": "llm",
    },
    "groups": [],
}

#: JS: every element made carries a dataset, as a browser's does; the subtab on screen.
_ACTIVE = (
    "const _withData = document.createElement;"
    "document.createElement = function (tag) {"
    " const node = _withData(tag); node.dataset = {}; return node; };"
    "function active() { return document.querySelectorAll('.sn-subtab')"
    ".filter(function (b) { return b.classList.contains('sn-subtab-active'); })"
    ".map(function (b) { return b.dataset.subtab; }); }"
)


def _script(lang: str) -> str:
    """The page's whole script, built in ``lang`` (the window's pane opens it on Text)."""
    i18n.set_language(lang)
    account = {"models": {"text": [], "image": [], "sound": []}, "defaults": _DEFAULTS}
    page = build_ai_settings_html(dark=False, catalog=_CATALOG, tab="", account=account)
    scripts = page.split("<script>")[1:]
    return "\n".join(chunk.split("</script>", 1)[0] for chunk in scripts)


def _run(run_in_page, lang: str, *checks: str) -> list:
    return run_in_page(_PAGE, _ACTIVE, _script(lang), *checks)


@pytest.mark.parametrize(("lang", "other"), [("en", "vi"), ("vi", "en")])
class TestTheSubtabSurvivesALanguageSwitch:
    @pytest.mark.parametrize("subtab", ["image", "sound", "stt", "keys", "runtimes"])
    def test_the_page_drawn_anew_opens_on_it(self, run_in_page, lang, other, subtab):
        (place,) = _run(
            run_in_page,
            lang,
            f"tab({json.dumps(subtab)}); out.push(window.omniaPlace());",
        )
        # What the settings window carries is what JSON carries.
        handed = json.loads(json.dumps(place))

        (shown,) = _run(
            run_in_page,
            other,
            f"window.omniaRestorePlace({json.dumps(handed)}); out.push(active());",
        )

        assert place["tab"] == subtab
        assert shown == [subtab]

    def test_models_reopens_on_the_kind_picked(self, run_in_page, lang, other):
        (place,) = _run(
            run_in_page,
            lang,
            "tab('runtimes');"
            f"window.__snModelLibrary({json.dumps(_MODELS)});"
            "fire(document.getElementById('sn-model-library').querySelectorAll("
            "'.sn-mlib-kind').filter(function (b) { return b.dataset.kind === 'tts'; })[0],"
            " 'click');"
            "out.push(window.omniaPlace());",
        )

        (state,) = _run(
            run_in_page,
            other,
            f"window.omniaRestorePlace({json.dumps(place)});"
            "const asked = sent('model_library');"
            "out.push({shown: active(), kind: asked[asked.length - 1].data.kind});",
        )

        assert place["tab"] == "runtimes" and place["kind"] == "tts"
        assert state == {"shown": ["runtimes"], "kind": "tts"}

    def test_the_size_shown_on_each_family_card_comes_back(
        self, run_in_page, lang, other
    ):
        handed = {
            "tab": "runtimes",
            "kind": "stt",
            "sizes": {"whisper": "whisper-small"},
        }

        (place,) = _run(
            run_in_page,
            other,
            f"window.omniaRestorePlace({json.dumps(handed)}); out.push(window.omniaPlace());",
        )

        assert place == handed


class TestAPlaceItCannotUse:
    def test_an_unknown_subtab_leaves_it_where_it_opened(self, run_in_page):
        (shown,) = _run(
            run_in_page,
            "en",
            "window.omniaRestorePlace({tab: 'gone'}); out.push(active());",
        )

        assert shown == ["text"]


class TestSwitchingASubtabKeepsEdits:
    def test_a_default_picked_on_text_is_still_picked_after_keys(self, run_in_page):
        (state,) = _run(
            run_in_page,
            "en",
            "pick(0, 'openai'); tab('keys'); tab('text');"
            "out.push({unsaved: window.omniaUnsaved(), bar: !!bar(),"
            " provider: selects()[0].querySelectorAll('option')"
            ".filter(function (o) { return o.selected; }).map(function (o) { return o.value; })});",
        )

        assert state == {"unsaved": True, "bar": True, "provider": ["openai"]}
