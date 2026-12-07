"""The row's buttons for an install older than this Omnia's pin (``allowed_while_stale``)."""

from __future__ import annotations

import pytest

from omnia.core.system.native_runtimes.omnia_infer.control.row_state import (
    allowed_while_stale,
)

_ALL = frozenset({"restart", "new_key", "update", "stop", "show_log", "uninstall"})


@pytest.mark.parametrize(
    ("stale", "failed_update", "expected"),
    [
        # Stale: Update stays, Restart and New key go.
        (True, False, {"update", "stop", "show_log", "uninstall"}),
        (True, True, {"update", "stop", "show_log", "uninstall"}),
        # A failed update the marker no longer calls stale: everything stays, Update too.
        (False, True, set(_ALL)),
        # Current: there is nothing to update.
        (False, False, {"restart", "new_key", "stop", "show_log", "uninstall"}),
    ],
)
def test_allowed_while_stale(stale, failed_update, expected):
    assert (
        allowed_while_stale(_ALL, stale=stale, failed_update=failed_update) == expected
    )
