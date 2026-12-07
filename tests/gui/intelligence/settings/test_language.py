"""The Settings window speaks Omnia's language: its page, its payloads, its errors.

Every word the page shows is either in the static template (``data-vi``), in the bundle
(``t()``), or handed over by Python already resolved — this pins the Python half, and that an
open window redraws itself when the language is switched.
"""

from __future__ import annotations

import contextlib

from tests.gui.aqt_stubs import install_gui_stubs

install_gui_stubs()

import omnia.gui.intelligence.settings.dialog as dialog_module  # noqa: E402
import omnia.gui.intelligence.settings.page as page_module  # noqa: E402
from omnia.core.intelligence.providers.errors import ProviderError  # noqa: E402
from omnia.core.language import i18n  # noqa: E402
from omnia.core.language.i18n import Text  # noqa: E402
from omnia.gui.shell.kit.web_dialog import WebDialog  # noqa: E402


class _VoiceCache:
    def load(self) -> dict:
        return {}


class _NotInstalled:
    """A runtime that is not installed."""

    def is_installed(self) -> bool:
        return False


def _dialog(monkeypatch, config_dir):
    from omnia.core.components.config.repository import ConfigRepository
    from omnia.core.components.config.storage.loader import ConfigLoader

    monkeypatch.setattr(WebDialog, "__init__", lambda self, parent=None, **kw: None)
    monkeypatch.setattr(page_module, "default_manager", lambda: object())
    monkeypatch.setattr(page_module, "active_voice_cache", _VoiceCache)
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

        assert drawn["title"] == "Omnia — Cài đặt"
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
        from omnia.core.components.config.models import LLMSettings
        from omnia.core.intelligence.providers.hub.views.accounts import key_cards

        i18n.set_language("vi")
        cards = {card["id"]: card for card in key_cards(LLMSettings())}

        vertex = cards["gemini_vertex"]
        assert vertex["note"].startswith("Dùng bao nhiêu trả bấy nhiêu.")
        assert [f["label"] for f in vertex["fields"]][1] == "Vùng (location)"
        assert cards["openrouter"]["console"][0] == "Credit OpenRouter"
        # Plain strings, so the page payload is the Vietnamese and not the English it carries.
        assert type(vertex["note"]) is str

    def test_credit_notes_speak_vietnamese(self):
        from omnia.core.intelligence.providers.hub.views.accounts import credit_note

        i18n.set_language("vi")

        assert credit_note("openai").startswith("OpenAI không cho API key")
        assert "Nhà cung cấp này" in credit_note("someone_else")

    def test_the_auto_detect_languages_are_named_in_vietnamese(self):
        from omnia.core.intelligence.providers.hub.views.catalog import catalog_payload

        i18n.set_language("vi")
        catalog = catalog_payload()

        names = {lang["code"]: lang["label"] for lang in catalog["languages"]}
        assert names["ja"] == "Tiếng Nhật"
        assert any(
            "(giọng tự động)" in option["label"]
            for option in catalog["auto_voice_options"]["ja"]
        )

    def test_the_language_names_stay_english_for_everything_else(self):
        from omnia.core.intelligence.providers.tts import LANGUAGES

        i18n.set_language("vi")

        assert {lang["code"]: lang["label"] for lang in LANGUAGES}["ja"] == "Japanese"

    def test_native_runtimes_speak_vietnamese(self):
        from omnia.gui.intelligence.settings.document import native_runtimes_payload

        i18n.set_language("vi")
        sections = native_runtimes_payload(lambda _name: _NotInstalled())["sections"]

        titles = {group["section"]: group["title"] for group in sections}
        labels = [rt["label"] for group in sections for rt in group["runtimes"]]
        assert titles.get("audio") == "Âm thanh"
        assert "Bộ mã hóa âm thanh (giọng MP3, PyAV)" in labels


class TestErrorsReachThePageInVietnamese:
    def test_a_paired_provider_error_is_shown_in_vietnamese(self):
        from omnia.gui.intelligence.settings.context import AiSettingsContext

        ctx = AiSettingsContext.__new__(AiSettingsContext)
        exc = ProviderError(Text("The key is wrong.", "Key bị sai."))

        i18n.set_language("vi")

        assert (
            ctx.friendly(exc, Text("Test failed", "Chạy thử thất bại"))
            == "Chạy thử thất bại: Key bị sai."
        )

    def test_an_install_failure_is_worded_in_vietnamese(self):
        from omnia.gui.intelligence.settings.document import _INSTALL, _native_error

        i18n.set_language("vi")

        assert (
            _native_error(
                ProviderError(Text("No Python.", "Không có Python.")), _INSTALL
            )
            == "Không cài được: Không có Python."
        )

    def test_an_uninstall_failure_is_worded_in_vietnamese(self):
        from omnia.gui.intelligence.settings.document import _UNINSTALL, _native_error

        i18n.set_language("vi")

        assert (
            _native_error(OSError("denied"), _UNINSTALL) == "Không gỡ được — xem log."
        )


class TestCoreErrorsCarryTheirVietnamese:
    """Errors raised in core log English and read in Vietnamese at a window (message_of)."""

    def test_a_runtime_that_is_not_installed_names_the_vietnamese_path(self, tmp_path):
        from omnia.core.language.i18n import message_of
        from omnia.core.system.native_runtimes.audio_codec.transcoder import SPEC
        from omnia.core.system.native_runtimes.venvs import VenvManager

        manager = VenvManager(tmp_path)
        # Raised while Omnia speaks Vietnamese: the runtime's label is filled in as it reads
        # then (``Text.format`` puts one value in both halves).
        i18n.set_language("vi")
        try:
            manager.require_installed(SPEC)
        except ProviderError as exc:
            error = exc

        assert "Settings → Native runtimes" in str(error)
        assert message_of(error) == (
            "Bộ mã hóa âm thanh (giọng MP3, PyAV) chưa được cài — hãy bật nó "
            "trong Tools → Omnia → AI → Cài đặt → Runtime cục bộ."
        )

    def test_install_progress_is_reported_in_the_language_and_logged_in_english(
        self, tmp_path, monkeypatch
    ):
        from omnia.core.system.native_runtimes import venvs as native_runtime
        from omnia.core.system.native_runtimes.audio_codec.transcoder import SPEC

        # The explicit interpreter, so no host's PATH is probed (a CI image's may list one that
        # does not run).
        manager = native_runtime.VenvManager(tmp_path, host_python="python3")
        monkeypatch.setattr(manager._runner, "run", lambda *_a, **_k: 1)
        logged: list[str] = []
        monkeypatch.setattr(
            native_runtime.manager._logger,
            "info",
            lambda fmt, *a: logged.append(fmt % a),
        )
        said: list[str] = []

        i18n.set_language("vi")
        with contextlib.suppress(ProviderError):  # the venv step is made to fail
            manager.ensure_installed(SPEC, on_progress=said.append)

        assert said[0].startswith("đang tạo môi trường runtime tại ")
        assert "creating runtime environment at " in logged[0]

    def test_a_missing_endpoint_is_said_in_vietnamese(self, config_dir):
        from omnia.core.components.config.repository import ConfigRepository
        from omnia.core.components.config.storage.loader import ConfigLoader
        from omnia.core.language.i18n import message_of

        repo = ConfigRepository(ConfigLoader(config_dir))
        try:
            repo.add_custom_provider("llm", " ")
        except ValueError as exc:
            error = exc

        i18n.set_language("vi")
        assert message_of(error) == "Hãy đặt tên cho endpoint."

    def test_a_job_summary_is_worded_in_the_language(self):
        from omnia.core.system.concurrency.progress import JobProgress

        progress = JobProgress(
            done=2, total=5, label=Text("Filling", "Đang điền"), active=True
        )

        assert progress.summary() == "Filling 2 of 5"
        i18n.set_language("vi")
        assert progress.summary() == "Đang điền 2/5"
