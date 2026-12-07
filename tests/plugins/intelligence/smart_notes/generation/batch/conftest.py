"""Fixtures shared by the batch tests."""

from __future__ import annotations

import pytest


@pytest.fixture(autouse=True)
def _no_write_backs_leak_between_tests():
    """Clear the module-level set of unfinished write-backs around every test.

    It is global on purpose — what has to find a waiting write-back is the profile closing,
    which knows nothing about which batch is running. The cost is that a test leaving one
    deferred (an open reviewer that never closes) hands it to the next test, where
    `flush_pending_writes()` runs it against whatever fake is patched in by then and writes its
    notes a second time. That is a test artefact, not a product one, but it fails loudly and
    confusingly, so it is cut here.
    """
    from omnia.plugins.intelligence.smart_notes.generation.batch.write_back import (
        _PENDING_WRITES,
    )

    _PENDING_WRITES.clear()
    yield
    _PENDING_WRITES.clear()
