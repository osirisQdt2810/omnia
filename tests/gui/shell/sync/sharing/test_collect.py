"""What Sync offers of this machine's settings: ``gui/shell/sync/sharing/collect``'s config summary."""

from __future__ import annotations

import omnia.plugins  # noqa: F401 - registers every plugin, as the add-on does
from omnia.gui.shell.sync.sharing import collect
from tests.plugins.samples.sample_library.library_fakes import FakeRepo


class TestTheConfigSummary:
    def test_a_sample_features_section_is_offered_with_the_library(self):
        # Conversation View is no longer a plugin (ADR-040); its section is the Sample
        # Library's to offer, or Sync would silently stop carrying it.
        repo = FakeRepo(
            {
                "thread_view": {"note_types": {"Basic": {"enabled": True}}},
                "auto_flip": {"delay_question_seconds": 4},
            }
        )

        assert collect._config_summary(repo).features == ("auto_flip", "thread_view")

    def test_an_empty_or_absent_section_is_not_offered(self):
        repo = FakeRepo({"thread_view": {}, "sample_library": {}})

        assert collect._config_summary(repo).features == ()
