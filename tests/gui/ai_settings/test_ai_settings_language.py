"""The AI settings window speaks Omnia's language: its page, its payloads, its errors.

Every word the page shows is either in the static template (``data-vi``), in the bundle
(``t()``), or handed over by Python already resolved — this pins the Python half, and that an
open window redraws itself when the language is switched.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from aqt_stubs import install_gui_stubs

install_gui_stubs()

import omnia.gui.ai_settings.dialog as dialog_module  # noqa: E402
from omnia.core import i18n  # noqa: E402
from omnia.core.i18n import Text  # noqa: E402
from omnia.core.providers.errors import ProviderError  # noqa: E402
from omnia.gui.web_dialog import WebDialog  # noqa: E402


class _VoiceCache:
    def load(self) -> dict:
        return {}


class _Manager:
    def is_installed(self, _spec) -> bool:
        return False


def _dialog(monkeypatch, config_dir):
    from omnia.core.config.loader import ConfigLoader
    from omnia.core.config.repository import ConfigRepository

    monkeypatch.setattr(WebDialog, "__init__", lambda self, parent=None, **kw: None)
    monkeypatch.setattr(dialog_module, "default_manager", lambda: object())
    monkeypatch.setattr(dialog_module, "active_voice_cache", _VoiceCache)
    panel = dialog_module.AiSettingsDialog(
        ConfigRepository(ConfigLoader(config_dir)), tab="keys"
    )
    drawn: dict = {}
    monkeypatch.setattr(
        panel, "setWindowTitle", lambda title: drawn.update(title=title), raising=False
    )
    monkeypatch.setattr(panel, "set_html", lambda html: drawn.update(html=html))
    return panel, drawn


class TestAnOpenWindowFollowsTheSwitch:
    def test_relanguage_redraws_the_page_and_the_title(self, monkeypatch, config_dir):
        panel, drawn = _dialog(monkeypatch, config_dir)

        i18n.set_language("vi")
        panel.relanguage()

        assert drawn["title"] == "Omnia — Cài đặt AI"
        assert 'window.__OMNIA_LANG = "vi"' in drawn["html"]
        # Still on the subtab it was opened on.
        assert 'window.__AI_TAB = "keys"' in drawn["html"]

    def test_the_static_template_carries_its_vietnamese(self, monkeypatch, config_dir):
        panel, drawn = _dialog(monkeypatch, config_dir)

        panel.relanguage()

        for vi in ("Văn bản", "Âm thanh", "Runtime cục bộ", "Chạy thử"):
            assert f'data-vi="{vi}"' in drawn["html"]


class TestPayloadsAreResolved:
    def test_key_cards_speak_vietnamese(self):
        from omnia.core.config.models import LLMSettings
        from omnia.core.providers.accounts import key_cards

        i18n.set_language("vi")
        cards = {card["id"]: card for card in key_cards(LLMSettings())}

        vertex = cards["gemini_vertex"]
        assert vertex["note"].startswith("Dùng bao nhiêu trả bấy nhiêu.")
        assert [f["label"] for f in vertex["fields"]][1] == "Vùng (location)"
        assert cards["openrouter"]["console"][0] == "Credit OpenRouter"
        # Plain strings, so the page payload is the Vietnamese and not the English it carries.
        assert type(vertex["note"]) is str

    def test_credit_notes_speak_vietnamese(self):
        from omnia.core.providers.accounts import credit_note

        i18n.set_language("vi")

        assert credit_note("openai").startswith("OpenAI không cho API key")
        assert "Nhà cung cấp này" in credit_note("someone_else")

    def test_the_auto_detect_languages_are_named_in_vietnamese(self):
        from omnia.core.providers.catalog import catalog_payload

        i18n.set_language("vi")
        catalog = catalog_payload()

        names = {lang["code"]: lang["label"] for lang in catalog["languages"]}
        assert names["ja"] == "Tiếng Nhật"
        assert any(
            "(giọng tự động)" in option["label"]
            for option in catalog["auto_voice_options"]["ja"]
        )

    def test_the_language_names_stay_english_for_everything_else(self):
        from omnia.core.providers.tts import LANGUAGES

        i18n.set_language("vi")

        assert {lang["code"]: lang["label"] for lang in LANGUAGES}["ja"] == "Japanese"

    def test_native_runtimes_speak_vietnamese(self):
        from omnia.gui.ai_settings.html import native_runtimes_payload

        i18n.set_language("vi")
        sections = native_runtimes_payload(_Manager())["sections"]

        titles = {group["section"]: group["title"] for group in sections}
        labels = [rt["label"] for group in sections for rt in group["runtimes"]]
        assert titles.get("audio") == "Âm thanh"
        assert "Kokoro (giọng Anh neural, chạy trên máy)" in labels


class TestErrorsReachThePageInVietnamese:
    def test_a_paired_provider_error_is_shown_in_vietnamese(self):
        from omnia.gui.ai_settings.context import AiSettingsContext

        ctx = AiSettingsContext.__new__(AiSettingsContext)
        exc = ProviderError(Text("The key is wrong.", "Key bị sai."))

        i18n.set_language("vi")

        assert (
            ctx.friendly(exc, Text("Test failed", "Chạy thử thất bại"))
            == "Chạy thử thất bại: Key bị sai."
        )

    def test_an_install_failure_is_worded_in_vietnamese(self):
        from omnia.gui.ai_settings.html import _native_error

        i18n.set_language("vi")

        assert (
            _native_error(ProviderError(Text("No Python.", "Không có Python.")))
            == "Cài không được: Không có Python."
        )
