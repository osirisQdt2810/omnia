"""The Sample Library speaks Omnia's interface language; a status keeps its English identity."""

from __future__ import annotations

from omnia.core.language import i18n
from omnia.core.language.i18n import Text, tr
from omnia.plugins.samples.sample_library.services.ledger import SampleStatus


class TestStatusBadges:
    def test_every_status_has_a_paired_label(self):
        for status in SampleStatus:
            label = status.label
            assert isinstance(label, Text) and label.vi, status
            # The value stays the English identity the badge used to show.
            assert label == status.value

    def test_a_badge_and_its_explanation_follow_the_language(self):
        i18n.set_language("vi")
        assert tr(SampleStatus.INSTALLED.label) == "Đã cài"
        assert "Đánh dấu đã cài" in tr(SampleStatus.IN_COLLECTION.explanation)
        assert tr(SampleStatus.INSTALLED.explanation) == ""
