"""The voice-activity client: says it is not served, refuses to send without a transport."""

from __future__ import annotations

import pytest

from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.intelligence.speech.listening.activity import VadClient


class TestTheClient:
    def test_without_a_transport_nothing_is_sent(self):
        with pytest.raises(ProviderError):
            VadClient("custom:box", "silero-vad").probabilities([b"\0\0"])

    def test_probabilities_are_kept_inside_zero_and_one(self):
        client = VadClient("custom:box", "m", transport=lambda *_args: [1.4, -0.2, 0.3])

        assert client.probabilities([b"", b"", b""]) == [1.0, 0.0, 0.3]
