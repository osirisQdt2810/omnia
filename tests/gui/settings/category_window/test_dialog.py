"""The window's ops: Save keeps every changed tab or none, Details and Close.

The dialog is exercised without Qt (there is none here to build it on): made with ``__new__``
over a stand-in manager and a real config repository, so what is written is read back from
the real files.
"""

from __future__ import annotations

import types

import pytest

from tests.gui.aqt_stubs import install_gui_stubs

install_gui_stubs()

from omnia.core.config import ConfigLoader, ConfigRepository  # noqa: E402
from omnia.gui.settings.category_window import dialog as window  # noqa: E402
from omnia.plugins.display_interval import DisplayIntervalPlugin  # noqa: E402
from omnia.plugins.grading_status import GradingStatusPlugin  # noqa: E402


@pytest.fixture
def repo(config_dir) -> ConfigRepository:
    return ConfigRepository(ConfigLoader(config_dir))


def _window(repo: ConfigRepository) -> window.CategorySettingsDialog:
    reloaded: list[str] = []
    dialog = window.CategorySettingsDialog.__new__(window.CategorySettingsDialog)
    dialog._manager = types.SimpleNamespace(
        config=repo,
        plugins=lambda: [GradingStatusPlugin(), DisplayIntervalPlugin()],
        reload=reloaded.append,
    )
    dialog._category = "Grading"
    dialog.reloaded = reloaded
    return dialog


class TestSave:
    def test_each_sent_tab_is_written_and_re_applied(self, repo):
        dialog = _window(repo)

        answer = dialog._on_save_sections(
            {
                "sections": {
                    "display_interval": {
                        "show_interval": True,
                        "text_color": "#123456",
                    },
                    "grading_status": {"compact": True},
                }
            }
        )

        assert answer == {}
        assert repo.feature_settings("display_interval").show_interval is True
        assert repo.feature_settings("display_interval").text_color == "#123456"
        assert repo.feature_settings("grading_status").compact is True
        assert sorted(dialog.reloaded) == ["display_interval", "grading_status"]

    def test_one_refused_tab_writes_none_of_them(self, repo):
        dialog = _window(repo)

        answer = dialog._on_save_sections(
            {
                "sections": {
                    "display_interval": {"show_interval": True},
                    "grading_status": {"compact": "not a switch"},
                }
            }
        )

        assert list(answer["errors"]) == ["grading_status"]
        assert answer["errors"]["grading_status"].startswith(
            "Grading Status: not saved"
        )
        assert repo.feature_settings("display_interval").show_interval is False
        assert dialog.reloaded == []

    def test_a_section_from_another_category_is_not_written(self, repo):
        dialog = _window(repo)
        before = repo.raw_section("typed_accuracy")

        answer = dialog._on_save_sections(
            {"sections": {"typed_accuracy": {"threshold": 0.1}}}
        )

        assert answer == {}
        assert dialog.reloaded == []
        assert repo.raw_section("typed_accuracy") == before

    def test_nothing_sent_writes_nothing(self, repo):
        dialog = _window(repo)

        assert dialog._on_save_sections({"sections": "nonsense"}) == {}
        assert dialog.reloaded == []


class TestTheOps:
    def test_every_op_the_page_sends_has_a_handler(self):
        page_ops = {"save-sections", "guide", "close"}

        assert set(window.HANDLERS) == page_ops
        for name in window.HANDLERS.values():
            assert callable(getattr(window.CategorySettingsDialog, name))

    def test_details_opens_only_a_tab_of_this_window(self, repo):
        dialog = _window(repo)
        shown: list[str] = []
        dialog._guides = types.SimpleNamespace(
            show=lambda plugin, _parent: shown.append(plugin.id)
        )

        dialog._on_guide({"id": "display_interval"})
        dialog._on_guide({"id": "typed_accuracy"})

        assert shown == ["display_interval"]
