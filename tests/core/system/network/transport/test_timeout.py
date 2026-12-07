"""``HttpClient.with_timeout``: one call bounded more tightly than the client, never looser."""

from __future__ import annotations

from omnia.core.system.network.transport import HttpClient, UrllibHttpClient


class TestWithTimeout:
    def test_a_shorter_bound_is_used_for_the_call(self):
        bounded = UrllibHttpClient(timeout=30).with_timeout(8.0)

        assert bounded._timeout == 8

    def test_a_longer_bound_never_extends_the_clients_own(self):
        client = UrllibHttpClient(timeout=15)

        assert client.with_timeout(60.0) is client

    def test_a_client_that_cannot_bound_a_call_answers_itself(self):
        # The base class's default, for a client that has no bound of its own to tighten.
        client = UrllibHttpClient()

        assert HttpClient.with_timeout(client, 8.0) is client
