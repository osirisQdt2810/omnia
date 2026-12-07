"""A sample's changelog: parsed from its manifest, and the entries newer than an install."""

from __future__ import annotations

import pytest

from omnia.core.language import i18n
from omnia.core.language.i18n import tr
from omnia.plugins.samples.sample_library.domain.catalog import (
    ChangeLog,
    ManifestError,
    SampleManifest,
)


def _log(*versions: str) -> ChangeLog:
    return ChangeLog.from_value(
        [{"version": v, "en": [f"in {v}"], "vi": [f"ở {v}"]} for v in versions]
    )


class TestReadingIt:
    def test_entries_are_kept_newest_first_whatever_their_order(self):
        log = _log("1.0.0", "1.2.0", "1.1.10", "1.1.2")

        assert [e.version for e in log.entries] == ["1.2.0", "1.1.10", "1.1.2", "1.0.0"]

    def test_each_bullet_is_an_english_vietnamese_pair(self):
        (entry,) = ChangeLog.from_value(
            [
                {
                    "version": "1.1.2",
                    "en": ["A pause.", "B"],
                    "vi": ["Một khoảng dừng.", "B vi"],
                }
            ]
        ).entries

        assert entry.notes == ("A pause.", "B")
        i18n.set_language("vi")
        assert [tr(n) for n in entry.notes] == ["Một khoảng dừng.", "B vi"]

    def test_a_bullet_without_vietnamese_reads_english(self):
        (entry,) = ChangeLog.from_value(
            [{"version": "1.0", "en": ["Only English."]}]
        ).entries

        i18n.set_language("vi")
        assert tr(entry.notes[0]) == "Only English."

    def test_none_is_an_empty_log(self):
        assert ChangeLog.from_value(None) == ChangeLog()

    @pytest.mark.parametrize(
        "value",
        [
            {"version": "1.0"},
            ["1.0"],
            [{"en": ["x"]}],
            [{"version": "one", "en": ["x"]}],
            [{"version": "1.0", "en": []}],
            [{"version": "1.0", "en": ["  "]}],
            [{"version": "1.0", "en": ["x"], "vi": "x"}],
            [{"version": "1.1", "en": ["x"]}, {"version": "1.1.0", "en": ["y"]}],
        ],
    )
    def test_a_malformed_log_is_refused(self, value):
        with pytest.raises(ManifestError):
            ChangeLog.from_value(value)


class TestWhatIsNewer:
    def test_only_versions_after_the_installed_one_newest_first(self):
        log = _log("1.0.0", "1.1.0", "1.1.1", "1.1.2")

        assert [e.version for e in log.newer_than("1.1.0")] == ["1.1.2", "1.1.1"]

    def test_the_installed_version_itself_is_not_new(self):
        assert _log("1.1.2").newer_than("1.1.2") == ()

    def test_versions_compare_as_numbers_and_trailing_zeros_are_equal(self):
        log = _log("1.10", "1.9")

        assert [e.version for e in log.newer_than("1.9.0")] == ["1.10"]
        assert log.get("1.10.0") is log.entries[0]

    def test_an_unreadable_installed_version_shows_every_entry(self):
        log = _log("1.0", "2.0")

        assert log.newer_than("garbled") == log.entries

    def test_a_version_with_no_entry_gets_none(self):
        assert _log("1.0").get("2.0") is None
        assert _log("1.0").get("garbled") is None


class TestInTheManifest:
    _BASE = {"id": "vocab", "title": "Vocab", "summary": "s", "version": "1.1.0"}

    def test_a_manifest_without_changes_has_an_empty_log(self):
        manifest = SampleManifest.from_dict(self._BASE, folder_name="vocab")

        assert manifest.changes == ChangeLog()

    def test_its_changes_are_read(self):
        manifest = SampleManifest.from_dict(
            {**self._BASE, "changes": [{"version": "1.1.0", "en": ["New."]}]},
            folder_name="vocab",
        )

        assert manifest.changes.get("1.1.0").notes == ("New.",)

    def test_a_malformed_one_refuses_the_manifest(self):
        with pytest.raises(ManifestError):
            SampleManifest.from_dict(
                {**self._BASE, "changes": "1.1.0: new"}, folder_name="vocab"
            )
