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
    def test_it_routes_every_controllers_ops(self, monkeypatch, config_dir):
        seen = _build(monkeypatch, config_dir)

        assert {
            "account_data",
            "account_keys",
            "set_native_runtime",
            "set_preset",
        } <= set(seen["handlers"])
        assert len(seen["handlers"]) == 22

    def test_it_bakes_the_speech_engines_into_the_catalog(
        self, monkeypatch, config_dir
    ):
        seen = _build(monkeypatch, config_dir)

        catalog = seen["html"].split("window.__SN_CATALOG = ", 1)[1]
        assert '"stt": {"providers": ["faster_whisper"' in catalog

    def test_it_bakes_the_per_feature_cards(self, monkeypatch, config_dir):
        import omnia.plugins  # noqa: F401  (registration side effect)

        seen = _build(monkeypatch, config_dir)

        assert 'window.__AI_PRESETS = {"features"' in seen["html"]
        assert '"phrase_check"' in seen["html"]

    def test_cards_it_cannot_read_are_left_for_the_page_to_ask(
        self, monkeypatch, config_dir
    ):
        from omnia.gui.ai_settings.controllers.presets import FeaturePresetController

        def boom(self, _data):
            raise RuntimeError("the collection is not open")

        monkeypatch.setattr(FeaturePresetController, "on_presets_data", boom)

        seen = _build(monkeypatch, config_dir)

        assert "window.__AI_PRESETS = null;" in seen["html"]

    def test_it_opens_on_the_tab_it_was_asked_for(self, monkeypatch, config_dir):
        seen = _build(monkeypatch, config_dir, tab="keys")

        assert 'window.__AI_TAB = "keys"' in seen["html"]

    def test_it_bakes_the_usage_tables(self, monkeypatch, config_dir):
        seen = _build(monkeypatch, config_dir)

        assert 'window.__AI_ACCOUNT = {"models"' in seen["html"]

    def test_tables_it_cannot_read_are_left_for_the_page_to_ask(
        self, monkeypatch, config_dir
    ):
        from omnia.gui.ai_settings.controllers.account import AccountController

        def boom(self, _data):
            raise RuntimeError("providers.toml is unreadable")

        monkeypatch.setattr(AccountController, "on_account_data", boom)

        seen = _build(monkeypatch, config_dir)

        assert "window.__AI_ACCOUNT = null;" in seen["html"]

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

    def test_every_feature_import_is_function_local(self):
        """The window opens with every AI feature off, so no module of it may import a feature
        at load time: each `omnia.plugins` import sits inside the function that needs it, behind
        that function's own error boundary. A `TYPE_CHECKING` block never runs, so it is allowed.
        """
        import ast

        package = Path(dialog_module.__file__).resolve().parent
        offenders: list[str] = []
        for path in sorted(package.rglob("*.py")):
            tree = ast.parse(path.read_text(encoding="utf-8"))
            offenders += _module_level_feature_imports(tree, path.relative_to(package))

        assert not offenders, offenders


def _module_level_feature_imports(tree, name) -> list[str]:
    """``omnia.plugins`` imports reachable at import time (not in a def, not TYPE_CHECKING)."""
    import ast

    found: list[str] = []

    def visit(node, guarded: bool) -> None:
        for child in ast.iter_child_nodes(node):
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)):
                continue
            is_tc = (
                isinstance(child, ast.If)
                and isinstance(child.test, ast.Name)
                and child.test.id == "TYPE_CHECKING"
            )
            if isinstance(child, ast.Import | ast.ImportFrom) and not guarded:
                modules = (
                    [child.module or ""]
                    if isinstance(child, ast.ImportFrom)
                    else [alias.name for alias in child.names]
                )
                found.extend(
                    f"{name}:{child.lineno} {m}"
                    for m in modules
                    if m.startswith("omnia.plugins")
                )
            visit(child, guarded or is_tc)

    visit(tree, False)
    return found
