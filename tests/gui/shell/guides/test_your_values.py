"""The learner's settings as a guide page in the settings window reads them (:class:`YourValues`)."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Optional

import pytest
from pydantic import BaseModel

from omnia.core.language.guides import GuideCatalog
from omnia.gui.shell.guides.tabs import GuideTabs
from omnia.gui.shell.guides.your_values import YourValues


class _Settings(BaseModel):
    unlock_stability_days: float = 21.0
    label: str = "x"


class _FakeRepo:
    """The config repository's ``feature_settings``, over one component's stored section."""

    def __init__(self, stored: Optional[dict[str, Any]], *, broken: bool = False):
        self._stored = stored
        self._broken = broken
        self.asked: list[str] = []

    def feature_settings(self, plugin_id: str) -> Optional[BaseModel]:
        self.asked.append(plugin_id)
        if self._broken:
            raise ValueError("unparseable section")
        if plugin_id != "word_mastery" or self._stored is None:
            return None
        return _Settings.parse_obj(self._stored)


class TestYourValues:
    def test_reads_the_models_default_and_the_stored_value(self):
        repo = _FakeRepo({"unlock_stability_days": 14})

        assert YourValues(repo)("word_mastery", "unlock_stability_days") == (21.0, 14.0)
        assert repo.asked == ["word_mastery"]

    def test_a_component_is_read_once_for_every_setting_of_it_a_page_quotes(self):
        repo = _FakeRepo({"unlock_stability_days": 14})
        yours = YourValues(repo)

        yours("word_mastery", "unlock_stability_days")
        yours("word_mastery", "label")

        assert repo.asked == ["word_mastery"]

    def test_an_unknown_field_or_component_reads_nothing(self):
        repo = _FakeRepo({})

        assert YourValues(repo)("word_mastery", "nope") is None
        assert YourValues(repo)("other", "unlock_stability_days") is None

    def test_an_unreadable_section_reads_nothing(self):
        repo = _FakeRepo({}, broken=True)

        assert YourValues(repo)("word_mastery", "unlock_stability_days") is None


_EN = (
    "# Memory Stages\n\n## How to use\n\n"
    "Unlocks at **Unlock relations: word stability at least** (21 days by default)"
    "<!-- setting: word_mastery.unlock_stability_days -->.\n"
)
_VI = (
    "# Memory Stages\n\n## Cách dùng\n\n"
    "Mở khóa ở **Mở khóa thẻ quan hệ: stability của từ tối thiểu** (mặc định 21 ngày)"
    "<!-- setting: word_mastery.unlock_stability_days -->.\n"
)


@pytest.fixture
def catalog(tmp_path: Path) -> GuideCatalog:
    folder = tmp_path / "memory-stages"
    folder.mkdir()
    (folder / "README.md").write_text(_EN, encoding="utf-8")
    (folder / "README.vi.md").write_text(_VI, encoding="utf-8")
    return GuideCatalog(tmp_path)


def _html(catalog: GuideCatalog, language: str, **kwargs: Any) -> str:
    tabs = GuideTabs(catalog, catalog.for_plugin("memory-stages"), dark=False, **kwargs)
    return tabs.payload(language)["tabs"][0]["html"]


class TestAGuideReadsYourValue:
    @pytest.mark.parametrize(
        ("language", "note"),
        [("en", "(yours: 14 days)"), ("vi", "(của bạn: 14 ngày)")],
    )
    def test_a_changed_setting_shows_beside_its_default(self, catalog, language, note):
        repo = _FakeRepo({"unlock_stability_days": 14})

        html = _html(catalog, language, yours=YourValues(repo))

        assert f") {note}." in html
        assert "setting:" not in html

    def test_the_default_shows_nothing_more(self, catalog):
        repo = _FakeRepo({})

        assert _html(catalog, "en", yours=YourValues(repo)) == _html(catalog, "en")

    def test_without_your_settings_only_the_default_shows(self, catalog):
        html = _html(catalog, "en")

        assert "(21 days by default)." in html
        assert "yours" not in html
