"""The AI settings dialog shell: what it hands the WebDialog, and how it is opened.

``WebDialog.__init__`` is replaced by a recorder — there is no Qt here to build a webview with —
so what is checked is exactly what the shell decides: the handler map, the page, the title.
"""

from __future__ import annotations

import sys
from pathlib import Path

# ``aqt_stubs`` lives in tests/gui; a module one folder down does not get that folder on
# sys.path from pytest, so it is added here rather than relying on collection order.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from aqt_stubs import install_gui_stubs

install_gui_stubs()

import omnia.gui.ai_settings.dialog as dialog_module  # noqa: E402
from omnia.gui.web_dialog import WebDialog  # noqa: E402


class _VoiceCache:
    def load(self) -> dict:
        return {}


def _build(monkeypatch, config_dir, **kwargs):
    from omnia.core.config.loader import ConfigLoader
    from omnia.core.config.repository import ConfigRepository

    seen: dict = {}

    def record(self, parent=None, **kw):
        seen.update(kw, parent=parent)

    monkeypatch.setattr(WebDialog, "__init__", record)
    monkeypatch.setattr(dialog_module, "default_manager", lambda: object())
    monkeypatch.setattr(dialog_module, "active_voice_cache", _VoiceCache)
    repo = ConfigRepository(ConfigLoader(config_dir))
    dialog_module.AiSettingsDialog(repo, "parent", **kwargs)
    return seen


class TestTheShell:
    def test_it_routes_both_controllers_ops(self, monkeypatch, config_dir):
        seen = _build(monkeypatch, config_dir)

        assert {"account_data", "account_keys", "set_native_runtime"} <= set(
            seen["handlers"]
        )
        assert len(seen["handlers"]) == 19

    def test_it_opens_on_the_tab_it_was_asked_for(self, monkeypatch, config_dir):
        seen = _build(monkeypatch, config_dir, tab="keys")

        assert 'window.__AI_TAB = "keys"' in seen["html"]

    def test_the_users_endpoints_reach_its_pickers(self, monkeypatch, config_dir):
        from omnia.core.config.loader import ConfigLoader
        from omnia.core.config.repository import ConfigRepository

        ConfigRepository(ConfigLoader(config_dir)).add_custom_provider("llm", "gpu")

        seen = _build(monkeypatch, config_dir)

        assert "custom:gpu" in seen["html"]

    def test_it_is_parented_and_titled(self, monkeypatch, config_dir):
        seen = _build(monkeypatch, config_dir)

        assert seen["parent"] == "parent"
        assert seen["title"] == "Omnia — AI settings"


class TestOpeningIt:
    def test_it_is_shown_modally_on_the_tab(self, monkeypatch):
        calls: list = []

        class _Dialog:
            def __init__(self, repo, parent=None, *, tab=""):
                calls.append((repo, parent, tab))

            def exec(self):
                calls.append("exec")

        monkeypatch.setattr(dialog_module, "AiSettingsDialog", _Dialog)

        dialog_module.open_ai_settings("repo", "parent", tab="runtimes")

        assert calls == [("repo", "parent", "runtimes"), "exec"]

    def test_the_shell_imports_no_feature(self):
        """It is reached from the settings page with every AI feature off, so opening it must
        not hang on a feature module; the controllers reach Smart Notes lazily, per op, behind
        a fallback (see AccountController._models_in_use)."""
        source = Path(dialog_module.__file__).read_text(encoding="utf-8")

        assert "omnia.plugins" not in source
