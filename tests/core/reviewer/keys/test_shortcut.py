"""Two key sequences compared as Qt reads them."""

from __future__ import annotations

import pytest

from omnia.core.reviewer.keys import ReviewerShortcut, normalise_shortcut


class TestReviewerShortcut:
    @pytest.mark.parametrize(
        ("left", "right"),
        [("Ctrl+Shift+R", "shift+ctrl+r"), ("Ctrl++", "ctrl++"), ("F9", "f9")],
    )
    def test_normalised_sequences_compare_equal(self, left, right):
        assert normalise_shortcut(left) == normalise_shortcut(right)

    def test_qt_key_enums_in_ankis_list_never_match(self):
        assert not ReviewerShortcut("Ctrl+Shift+R").clashes_with([(16777220, None)])
