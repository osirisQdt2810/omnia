"""``InferEmbedder``: ``/v1/embeddings``, HTTP mocked through ``Transport``."""

from __future__ import annotations

import pytest

from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.intelligence.providers.infer.client_factory import InferClientFactory
from omnia.core.intelligence.providers.infer.embedder import InferEmbedder
from tests.core.intelligence.providers.infer.fake_server import HEALTHY

_CONFIG = {
    "base_url": "http://127.0.0.1:8771/v1",
    "api_key": "tok",
    "model": "all-minilm-l6-v2",
    "mode": "cpu",
}


def _embedder(transport, config=None):
    return InferEmbedder(config or _CONFIG, InferClientFactory(transport=transport))


class TestEmbed:
    def test_vectors_come_back_in_order(self, fake_transport):
        answer = {
            "data": [
                {"index": 1, "embedding": [0.3, 0.4]},
                {"index": 0, "embedding": [0.1, 0.2]},
            ],
            "model": "all-minilm-l6-v2",
        }
        transport = fake_transport([(200, answer)])
        vectors = _embedder(transport).embed(["a", "b"])
        assert vectors == [[0.1, 0.2], [0.3, 0.4]]

    def test_a_missing_index_raises_rather_than_a_zero_vector(self, fake_transport):
        answer = {
            "data": [{"index": 0, "embedding": [0.1, 0.2]}],  # "b"'s vector never comes
            "model": "all-minilm-l6-v2",
        }
        transport = fake_transport([(200, answer)])

        with pytest.raises(ProviderError, match="fewer"):
            _embedder(transport).embed(["a", "b"])

    def test_no_model_chosen_raises_before_any_request(self, fake_transport):
        transport = fake_transport([])
        with pytest.raises(ProviderError, match="sentence-embedding"):
            _embedder(transport, {**_CONFIG, "model": ""}).embed(["a"])
        assert transport.calls == []

    def test_model_not_served_names_the_fix(self, fake_transport):
        body = {
            "error": {
                "message": "not served",
                "type": "model_not_served",
                "code": "model_not_served",
            }
        }
        transport = fake_transport([(404, body)])
        with pytest.raises(ProviderError, match="Keys"):
            _embedder(transport).embed(["a"])

    def test_any_other_failure_is_said_in_omnias_words(self, fake_transport):
        body = {
            "error": {
                "message": "onnx boom",
                "type": "engine_error",
                "code": "engine_error",
            }
        }
        transport = fake_transport([(502, body)])
        with pytest.raises(ProviderError) as raised:
            _embedder(transport).embed(["a"])
        assert "onnx" not in str(raised.value) and "log" in str(raised.value)
        assert raised.value.status_code == 502


class TestPendingDownload:
    def test_no_model_chosen_says_nothing(self, fake_transport):
        transport = fake_transport([])
        assert _embedder(transport, {**_CONFIG, "model": ""}).pending_download() == ""

    def test_missing_weights_report_their_size(self, fake_transport):
        listing = {
            "models": [
                {
                    "id": "all-minilm-l6-v2",
                    "kind": "embeddings",
                    "name": "MiniLM",
                    "licence": "Apache-2.0",
                    "size_mib": 90,
                    "modes": {
                        "cpu": {
                            "availability": "available",
                            "env": "prepared",
                            "weights": "absent",
                            "weights_mib": 90,
                        }
                    },
                }
            ],
            "disk": {"weights_mib": 0, "envs_mib": 0, "free_mib": 1000},
        }
        transport = fake_transport([HEALTHY, (200, listing)])
        assert _embedder(transport).pending_download() == "~90 MB"

    def test_present_weights_say_nothing(self, fake_transport):
        listing = {
            "models": [
                {
                    "id": "all-minilm-l6-v2",
                    "kind": "embeddings",
                    "name": "MiniLM",
                    "licence": "Apache-2.0",
                    "size_mib": 90,
                    "modes": {
                        "cpu": {
                            "availability": "available",
                            "env": "prepared",
                            "weights": "present",
                        }
                    },
                }
            ],
            "disk": {"weights_mib": 90, "envs_mib": 0, "free_mib": 1000},
        }
        transport = fake_transport([HEALTHY, (200, listing)])
        assert _embedder(transport).pending_download() == ""

    def test_an_older_server_is_never_asked_its_admin(self, fake_transport):
        transport = fake_transport([(200, {"ok": True, "version": "0.6.4"})])

        assert _embedder(transport).pending_download() == ""
        assert not any("/admin/" in call[1] for call in transport.calls)

    def test_an_unreachable_endpoint_says_nothing_rather_than_raising(
        self, fake_transport
    ):
        transport = fake_transport(
            [(502, {"error": {"message": "down", "type": "engine_error"}})]
        )
        assert _embedder(transport).pending_download() == ""
