"""The Settings page: what it is built from, and that every control reaches a handler.

Pure — the builder imports nothing from ``aqt``, and the controllers are built over a tiny fake
context (they touch nothing until an op runs), so this runs headless.
"""

from __future__ import annotations

import json
import re
import types

import pytest

from omnia.gui.intelligence.settings.controllers import (
    AccountController,
    DefaultsController,
    EndpointController,
    ModelDownloadController,
    ModelLibraryController,
    ModelRemovalController,
    NativeRuntimeController,
    OmniaInferController,
    PictureTestController,
    SpeechTestController,
)
from omnia.gui.intelligence.settings.document import TABS, build_ai_settings_html


def _page(**kwargs) -> str:
    return build_ai_settings_html(dark=False, **kwargs)


def _page_js(html: str) -> str:
    """The page's main script only — the last inline ``<script>`` (the first two bake data)."""
    return html.rsplit("<script>", 1)[1].split("</script>", 1)[0]


def _baked_tab(html: str) -> str:
    match = re.search(r"window\.__AI_TAB = (.*?);</script>", html)
    assert match, "the opening tab is not baked into the page"
    return json.loads(match.group(1))


class TestTheOpeningTab:
    def test_it_opens_on_text_by_default(self):
        assert _baked_tab(_page()) == "text"

    @pytest.mark.parametrize("tab", TABS)
    def test_each_subtab_can_be_opened_directly(self, tab):
        assert _baked_tab(_page(tab=tab)) == tab

    def test_an_unknown_tab_opens_text_rather_than_nothing(self):
        """A link written by a newer build, or a typo, must not open an empty window."""
        assert _baked_tab(_page(tab="usage-and-keys")) == "text"

    def test_every_tab_has_a_button(self):
        html = _page()

        for tab in TABS:
            assert f'data-subtab="{tab}"' in html, tab

    def test_the_subtabs_are_the_ones_the_window_promises(self):
        html = _page()

        labels = re.findall(r'data-subtab="[a-z]+"[^>]*>([^<]+)</button>', html)
        assert labels == [
            "Text",
            "Image",
            "Sound",
            "Speech",
            "🔑 Keys",
            "Local models",
        ]


class TestAnotherPagePicksASubtab:
    def test_smart_notes_can_put_a_subtab_on_screen(self):
        # Its links to 🔑 Keys and Local models, when this page is drawn in its pane.
        js = _page_js(_page())

        assert "window.aiSettings = {showTab: showSubtab};" in js

    def test_drawn_in_its_pane_it_drops_its_own_header(self):
        assert ".omnia-embedded .sn-header { display: none; }" in _page()


class TestThePage:
    def test_both_palettes_render(self):
        assert 'class="omnia-light"' in _page()
        assert 'class="omnia-dark"' in build_ai_settings_html(dark=True)

    def test_the_catalog_is_baked_and_script_safe(self):
        html = _page(catalog={"llm_providers": ["</script><b>x"]})

        assert "</script><b>x" not in html
        assert "<\\/script><b>x" in html

    def test_without_a_catalog_the_shipped_one_is_baked(self):
        assert '"llm_providers"' in _page()

    def test_a_masked_key_box_wears_the_palette(self):
        # The Keys cards draw secrets as password inputs; left out of the input rule they are
        # white boxes in the dark palette.
        css = _page().split("<style>", 1)[1].split("</style>", 1)[0]

        assert 'input[type="password"]' in css

    def test_a_hidden_card_row_is_not_drawn(self):
        # The block under an omnia-infer's rows stays hidden until its server reports what it
        # can run, and so does each row's CPU | GPU. Both are `display:flex`, which beats the UA
        # `[hidden]` rule, unless their own rule says hidden means hidden.
        html = _page()

        assert 'block.className = "sn-key-serving";' in _page_js(html)
        assert re.search(r"\.sn-key-serving\[hidden\]\s*\{\s*display:\s*none;", html)
        assert re.search(r"\.sn-key-row-mode\[hidden\]\s*\{\s*display:\s*none;", html)
        assert re.search(r"\.sn-key-field\[hidden\]\s*\{\s*display:\s*none;", html)

    def test_it_speaks_its_own_envelope(self):
        # The router matches on the plugin name; a page posting "smart_notes" would be talking
        # to a window that is not there.
        js = _page_js(_page())

        assert 'omniaSend("ai_settings", op, data, cb)' in js
        assert '"smart_notes"' not in js

    def test_a_send_goes_through_the_shared_sender(self):
        """`pycmd` exists only once Anki's QWebChannel connects, after this script first runs;
        the window opens straight onto a tab that loads data, so a bare call would throw. The
        wait is the shared sender's (gui/shell/kit/web/bridge.js), prepended to the bundle.
        """
        js = _page_js(_page())
        sender = js[js.index("function omniaSend(") :]

        assert js.index("function omniaSend(") < js.index("function send(")
        assert 'typeof pycmd !== "function"' in sender and "setTimeout" in sender
        assert "console.warn(" in sender

    def test_the_credit_line_is_asked_once_and_only_by_a_pane_that_shows_it(self):
        """It is a network round trip; opening the window on Keys or Local models must not
        cost one, and switching between Text, Image and Sound must not repeat it."""
        js = _page_js(_page())

        # Asked when a kind pane first shows, and again only once a new default is saved.
        assert js.count('send("account_credit"') == 2
        again = js[js.index("function refreshAfterDefaultChange(") :]
        assert 'send("account_credit"' in again[: again.index("\n  }\n")]
        show = js[js.index("function showSubtab(") :]
        show = show[: show.index("\n  }\n")]
        branch = show[show.index("} else {") :]
        assert 'send("account_credit"' in branch, "only the kind panes ask for it"
        assert "if (!creditLoaded)" in branch and "creditLoaded = true" in branch

    def test_the_usage_tables_are_baked_so_the_first_paint_needs_no_bridge(self):
        html = _page(
            account={"models": {"text": [{"provider": "p", "model": "</script>"}]}}
        )

        assert 'window.__AI_ACCOUNT = {"models"' in html
        assert "<\\/script>" in html  # escaped: a model id cannot end the script
        assert "renderAccount(window.__AI_ACCOUNT)" in _page_js(html)

    def test_without_baked_tables_the_page_asks_for_them(self):
        html = _page()

        assert "window.__AI_ACCOUNT = null;" in html
        assert 'send("account_data", {}, renderAccount)' in _page_js(html)

    def test_no_feature_is_given_a_model_here(self):
        # Each feature chooses its own model in its own pane (its Model section).
        html = _page()

        assert 'data-subtab="features"' not in html
        assert "__AI_PRESETS" not in html
        assert "presets_data" not in _page_js(html)

    def test_the_script_parts_open_and_close_one_iife(self):
        from omnia.gui.intelligence.settings.document import _PAGE_JS_PARTS

        js = _page_js(_page())

        assert (
            _PAGE_JS_PARTS[0].startswith("01-") and _PAGE_JS_PARTS[-1] == "06-init.js"
        )
        assert js.rstrip().endswith("})();")

    def test_every_element_the_script_looks_up_is_in_the_markup(self):
        html = _page()
        js = _page_js(html)

        for element_id in set(re.findall(r'getElementById\("([^"]+)"\)', js)):
            assert f'id="{element_id}"' in html, element_id

    @pytest.mark.parametrize(
        "hook",
        [
            "__snCreditResult",
            "__snAccountTestResult",
            "__snVoicesRefreshed",
            "__snKeysCreditResult",
            "__snEndpointModels",
            "__snEndpointServer",
            "__snNativeRuntimeProgress",
            "__snNativeRuntimeDone",
            "__snEndpointCapabilities",
            "__snPictureText",
            "__sttTake",
            "__sttResult",
        ],
    )
    def test_every_push_hook_the_controllers_call_is_defined(self, hook):
        assert f"window.{hook} = function" in _page_js(_page())


def _fake_ctx() -> types.SimpleNamespace:
    return types.SimpleNamespace(eval_js=lambda js: None)


class TestTheModelRowsKeepToTheirCard:
    """At 920 px the old Models & mode selects overflowed the card on both sides; a model row's
    list now shrinks beside its CPU | GPU, which keeps its own width."""

    @staticmethod
    def _rule(css: str, selector: str) -> str:
        found = re.search(re.escape(selector) + r"\s*\{([^}]*)\}", css)
        assert found, selector
        return " ".join(found.group(1).split())

    def test_its_lines_start_at_the_left_and_its_selects_may_shrink(self):
        from tests.conftest import SRC_ROOT

        css = (SRC_ROOT / "omnia/gui/intelligence/settings/web/page.css").read_text(
            "utf-8"
        )

        assert "min-width: 0" in self._rule(css, ".sn-key-model")
        assert "flex: 0 0 auto" in self._rule(css, ".sn-key-row-mode")
        # The list and its CPU | GPU share one line (ADR-067).
        assert "nowrap" in self._rule(css, ".sn-key-model-row .sn-key-controls")


class TestAiSettingsOps:
    """The five controllers answer exactly what the page sends, and nothing else."""

    _EXPECTED_OPS = {
        "account_data",
        "account_credit",
        "account_test",
        "account_keys",
        "account_keys_credit",
        "list_endpoint_models",
        "endpoint_server_settings",
        "endpoint_stop_gpu",
        "add_endpoint",
        "remove_endpoint",
        "set_default_model",
        "set_auto_voice",
        "refresh_voices",
        "set_secrets",
        "browse_file",
        "open_url",
        "replay_audio",
        "native_runtimes",
        "set_native_runtime",
        "omnia_infer_status",
        "omnia_infer_action",
        "omnia_infer_copy",
        "omnia_infer_log",
        "endpoint_capabilities",
        "endpoint_install",
        "endpoint_job",
        "endpoint_job_cancel",
        "endpoint_models",
        "endpoint_remove_preview",
        "endpoint_remove",
        "model_library",
        "picture_text",
        "stt_record",
        "stt_pick",
        "stt_play",
        "stt_transcribe",
        "stt_check",
        "stt_say",
        "stt_probe",
        "stt_options",
    }

    @staticmethod
    def _ops() -> list[str]:
        ctx = _fake_ctx()
        keys: list[str] = []
        for controller in (
            AccountController(ctx),
            DefaultsController(ctx),
            EndpointController(ctx),
            NativeRuntimeController(ctx),
            OmniaInferController(ctx),
            ModelLibraryController(ctx),
            ModelDownloadController(ctx),
            ModelRemovalController(ctx, components=lambda: []),
            PictureTestController(ctx),
            SpeechTestController(ctx, recorder=object(), run_async=lambda *a: None),
        ):
            keys.extend(controller.ops())
        return keys

    def test_the_ten_controllers_cover_exactly_the_40_ops(self):
        keys = self._ops()

        assert len(keys) == len(set(keys)), "an op is registered by two controllers"
        assert set(keys) == self._EXPECTED_OPS
        assert len(keys) == 40

    def test_every_op_the_page_sends_has_a_handler(self):
        # WebDialog drops an unrouted op without a word, so a control whose op nothing
        # answers is clickable and inert. `sendEndpointServer` and `mlibSend` pass their op
        # through a parameter, so their literal call sites are read too.
        js = _page_js(_page())
        sent = set(re.findall(r'send\(\s*"([a-z_]+)"', js))
        sent |= set(re.findall(r'(?:sendEndpointServer|mlibSend)\(\s*"([a-z_]+)"', js))

        assert sent, "no literal op found in the page JS"
        assert sent <= set(self._ops()), sorted(sent - set(self._ops()))

    def test_every_handler_is_reachable_from_the_page(self):
        """A handler nothing sends is dead weight that reads as a feature."""
        js = _page_js(_page())
        sent = set(re.findall(r'send\(\s*"([a-z_]+)"', js))
        sent |= set(re.findall(r'(?:sendEndpointServer|mlibSend)\(\s*"([a-z_]+)"', js))

        assert set(self._ops()) <= sent, sorted(set(self._ops()) - sent)


class TestThePerFeatureTabIsGone:
    """Each feature chooses its model in its own pane now; nothing may still send a learner to
    the AI settings' Per feature tab, in a string a page shows or in a guide."""

    #: What only the removed tab ever was: its label in both languages, its id and its ops.
    _GONE = (
        "→ Per feature",
        "**Per feature**",
        "*Per feature",
        "Theo tính năng",
        'data-subtab="features"',
        "presets_data",
        "set_preset",
        "open_feature_guide",
    )

    @staticmethod
    def _sources():
        from tests.conftest import REPO_ROOT, SRC_ROOT

        suffixes = {".py", ".js", ".html", ".css", ".md"}
        roots = (SRC_ROOT / "omnia", REPO_ROOT / "docs" / "guidance")
        for root in roots:
            for path in root.rglob("*"):
                if path.suffix in suffixes and "vendor" not in path.parts:
                    yield path

    def test_no_source_or_guide_names_it(self):
        found = [
            f"{path.name}: {needle}"
            for path in self._sources()
            for needle in self._GONE
            if needle in path.read_text(encoding="utf-8")
        ]

        assert not found, found
