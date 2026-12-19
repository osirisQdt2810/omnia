"""``OmniaHttpTransport``: adapts ``HttpClient`` to the client's ``Transport`` protocol."""

from __future__ import annotations

import json

import pytest

from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.intelligence.providers.infer.transport import OmniaHttpTransport
from tests.conftest import FakeHttpClient


class TestSuccess:
    def test_get_returns_status_200_and_the_body(self):
        http = FakeHttpClient(data=b'{"ok": true}')
        transport = OmniaHttpTransport(http)

        response = transport.request(
            "GET", "http://x/admin/machine", headers={}, body=None, timeout=1
        )

        assert response.status == 200 and json.loads(response.body) == {"ok": True}
        assert http.calls[0][0] == "get_bytes"

    def test_post_json_sends_the_decoded_payload(self):
        http = FakeHttpClient(data=b'{"id": "j1"}')
        transport = OmniaHttpTransport(http)
        body = json.dumps({"modes": ["gpu"]}).encode("utf-8")

        transport.request(
            "POST",
            "http://x/admin/models/m/prepare",
            headers={"Content-Type": "application/json"},
            body=body,
            timeout=1,
        )

        assert http.calls[0] == (
            "post_json_for_bytes",
            "http://x/admin/models/m/prepare",
            {"modes": ["gpu"]},
            {"Content-Type": "application/json"},
        )

    def test_put_round_trips_through_json(self):
        http = FakeHttpClient(json={"id": "j1", "state": "running"})
        transport = OmniaHttpTransport(http)
        body = json.dumps({"load": True}).encode("utf-8")

        response = transport.request(
            "PUT",
            "http://x/admin/selection",
            headers={"Content-Type": "application/json"},
            body=body,
            timeout=1,
        )

        assert json.loads(response.body) == {"id": "j1", "state": "running"}

    def test_delete_round_trips_through_json(self):
        http = FakeHttpClient(json={"id": "j1", "state": "cancelled"})
        transport = OmniaHttpTransport(http)

        response = transport.request(
            "DELETE", "http://x/admin/jobs/j1", headers={}, body=None, timeout=1
        )

        assert json.loads(response.body)["state"] == "cancelled"

    def test_a_multipart_post_is_sent_as_encoded(self):
        http = FakeHttpClient(data=b'{"scores": []}')
        transport = OmniaHttpTransport(http)

        response = transport.request(
            "POST",
            "http://x/v1/audio/score",
            headers={"Content-Type": "multipart/form-data; boundary=x", "X-K": "v"},
            body=b"--x--",
            timeout=1,
        )

        assert response.status == 200 and json.loads(response.body) == {"scores": []}
        name, url, content_type, headers = http.calls[0]
        assert (name, url, content_type) == (
            "post_bytes",
            "http://x/v1/audio/score",
            "multipart/form-data; boundary=x",
        )
        assert headers == {"X-K": "v"}

    def test_a_non_json_put_is_refused_cleanly(self):
        http = FakeHttpClient()
        transport = OmniaHttpTransport(http)
        with pytest.raises(ProviderError):
            transport.request(
                "PUT",
                "http://x/v1/x",
                headers={"Content-Type": "text/plain"},
                body=b"...",
                timeout=1,
            )


class TestErrors:
    def test_an_http_error_becomes_a_transport_response_the_client_can_decode(self):
        error_json = json.dumps(
            {
                "error": {
                    "message": "not prepared",
                    "type": "model_not_prepared",
                    "model": "m",
                }
            }
        )
        http = FakeHttpClient(
            responder=lambda *a: (_ for _ in ()).throw(
                ProviderError(
                    "HTTP 409 from http://x: (cut)",
                    status_code=409,
                    body=error_json.encode(),
                )
            )
        )
        transport = OmniaHttpTransport(http)

        response = transport.request(
            "GET", "http://x/admin/models", headers={}, body=None, timeout=1
        )

        assert response.status == 409
        decoded = json.loads(response.body)
        assert decoded["error"]["type"] == "model_not_prepared"

    def test_a_long_body_is_decoded_whole_never_from_the_messages_text(self):
        # The HTTP client's message keeps 500 characters; the code sits after a long message.
        body = json.dumps(
            {"error": {"message": "x" * 900, "type": "forbidden", "code": "forbidden"}}
        ).encode()
        http = FakeHttpClient(
            responder=lambda *a: (_ for _ in ()).throw(
                ProviderError(
                    f"HTTP 403 from http://x: {body[:500].decode()}",
                    status_code=403,
                    body=body,
                )
            )
        )

        response = OmniaHttpTransport(http).request(
            "GET", "http://x/admin/models", headers={}, body=None, timeout=1
        )

        assert json.loads(response.body)["error"]["code"] == "forbidden"

    def test_a_status_with_no_body_kept_is_a_generic_engine_error(self):
        http = FakeHttpClient(
            responder=lambda *a: (_ for _ in ()).throw(
                ProviderError('HTTP 409 from http://x: {"error": {}}', status_code=409)
            )
        )

        response = OmniaHttpTransport(http).request(
            "GET", "http://x/admin/models", headers={}, body=None, timeout=1
        )

        assert json.loads(response.body)["error"]["code"] == "engine_error"

    def test_a_network_failure_with_no_status_is_reraised(self):
        http = FakeHttpClient(
            responder=lambda *a: (_ for _ in ()).throw(
                ProviderError("Network error calling http://x: timed out")
            )
        )
        transport = OmniaHttpTransport(http)
        with pytest.raises(ProviderError):
            transport.request(
                "GET", "http://x/health", headers={}, body=None, timeout=1
            )


class TestTheCallsTimeout:
    def test_the_clients_bound_for_the_call_is_the_one_used(self):
        class _Recording(FakeHttpClient):
            def with_timeout(self, seconds):
                self.calls.append(("with_timeout", seconds))
                return self

        http = _Recording(data=b'{"status": "ok"}')

        OmniaHttpTransport(http).request(
            "GET", "http://x/health", headers={}, body=None, timeout=8.0
        )

        assert http.calls[0] == ("with_timeout", 8.0)
