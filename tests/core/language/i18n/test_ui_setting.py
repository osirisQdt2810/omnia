"""The synced ``[ui] language`` setting (``core/language/i18n/ui_setting``)."""

from __future__ import annotations

import pytest

from omnia.core.language import i18n
from omnia.core.language.i18n import UiLanguage
from tests.conftest import REPO_ROOT


class _Repo:
    """The two config calls :class:`UiLanguage` makes, recorded."""

    def __init__(self, sections: dict | None = None, *, fail: bool = False) -> None:
        self.sections = sections or {}
        self.writes: list[tuple[str, dict]] = []
        self.fail = fail

    def raw_section(self, section: str) -> dict:
        return dict(self.sections.get(section, {}))

    def update_section(self, section: str, values: dict) -> None:
        if self.fail:
            raise OSError("disk full")
        self.writes.append((section, values))
        self.sections.setdefault(section, {}).update(values)


class TestUiLanguage:
    def test_a_stored_language_wins(self):
        repo = _Repo({"ui": {"language": "en"}, "guides": {"language": "vi"}})

        assert UiLanguage(repo, fallback=lambda: "vi_VN").get() == "en"

    @pytest.mark.parametrize(
        ("section", "key"),
        [
            ("guides", "language"),
            ("word_mastery", "help_language"),
            ("sample_library", "guide_language"),
        ],
    )
    def test_any_legacy_vietnamese_is_the_first_guess(self, section, key):
        assert UiLanguage(_Repo({section: {key: "vi"}})).get() == "vi"

    def test_then_ankis_language(self):
        assert UiLanguage(_Repo(), fallback=lambda: "vi_VN").get() == "vi"
        assert UiLanguage(_Repo(), fallback=lambda: "de_DE").get() == "en"
        assert UiLanguage(_Repo()).get() == "en"

    def test_a_fresh_install_seeded_from_the_template_still_falls_back(self, tmp_path):
        # A stored "en" in the shipped template would win over the legacy keys and Anki's
        # language for every file-backed install — the template leaves the key unset.

        from omnia.core.components.config.storage.loader import TomlConfigLoader

        templates = REPO_ROOT / "config"
        loader = TomlConfigLoader(tmp_path, template_dir=templates)

        class _Seeded:
            def raw_section(self, section):
                return dict(loader.load_merged().get(section) or {})

        assert UiLanguage(_Seeded(), fallback=lambda: "vi_VN").get() == "vi"
        assert UiLanguage(_Seeded(), fallback=lambda: "en_US").get() == "en"

    @pytest.mark.parametrize("junk", ["fr", "", None, 3, ["vi"]])
    def test_junk_stored_is_ignored(self, junk):
        assert UiLanguage(_Repo({"ui": {"language": junk}})).get() == "en"

    def test_set_writes_only_ui_language_and_only_when_it_changes(self):
        repo = _Repo(
            {"ui": {"language": "en"}, "word_mastery": {"help_language": "en"}}
        )
        store = UiLanguage(repo)

        store.set("en")
        store.set("vi")
        store.set("vi")

        assert repo.writes == [("ui", {"language": "vi"})]

    def test_set_refuses_an_unknown_language(self):
        repo = _Repo()
        with pytest.raises(ValueError):
            UiLanguage(repo).set("fr")
        assert repo.writes == []

    def test_choose_switches_even_when_the_write_fails(self):
        with pytest.raises(OSError):
            UiLanguage(_Repo(fail=True)).choose("vi")

        assert i18n.language() == "vi"


class TestLegacyKeysMatchTheirOwners:
    """ADR-027: :data:`UiLanguage.LEGACY` restates two plugins' keys as raw JSON."""

    def test_word_mastery_help_language(self):
        from omnia.plugins.reviewing.word_mastery.config import WordMasterySettings

        assert ("word_mastery", "help_language") in UiLanguage.LEGACY
        assert (
            WordMasterySettings.parse_obj({"help_language": "vi"}).help_language == "vi"
        )

    def test_sample_library_guide_language(self):
        from omnia.plugins.samples.sample_library.config import SampleLibrarySettings

        assert ("sample_library", "guide_language") in UiLanguage.LEGACY
        assert (
            SampleLibrarySettings.parse_obj({"guide_language": "vi"}).guide_language
            == "vi"
        )
