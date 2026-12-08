"""``ModeHeader``: a request names its mode in ``X-Omnia-Mode``, never in its body."""

from __future__ import annotations

import pytest

from omnia.core.intelligence.providers.endpoints import ModeHeader


class TestTheHeader:
    @pytest.mark.parametrize("mode", ["cpu", "gpu"])
    def test_a_mode_is_named_in_the_vendored_clients_header(self, mode):
        from omnia.core.intelligence.providers.infer.contract import MODE_HEADER

        assert ModeHeader.of(mode) == {MODE_HEADER: mode}
        assert MODE_HEADER == "X-Omnia-Mode"

    @pytest.mark.parametrize("mode", ["", "tpu", "GPU", "cpu@gpu"])
    def test_no_mode_or_one_omnia_does_not_know_sends_none(self, mode):
        assert ModeHeader.of(mode) == {}
