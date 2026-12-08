"""``InferEmbedder``: ``/v1/embeddings``, HTTP mocked through ``Transport``."""

from __future__ import annotations

import pytest

from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.intelligence.providers.infer.client_factory import InferClientFactory
from omnia.core.intelligence.providers.infer.embedder import InferEmbedder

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

    @pytest.mark.parametrize("code", ["model_not_installed", "unknown_model"])
    def test_a_model_not_installed_names_the_fix(self, fake_transport, code):
        body = {"error": {"message": "not installed", "type": code, "code": code}}
        transport = fake_transport([(404, body)])
        with pytest.raises(ProviderError) as raised:
            _embedder(transport).embed(["a"])

        assert str(raised.value) == (
            "This endpoint has not installed all-minilm-l6-v2: install it in AI settings "
            "→ 🔑 Keys."
        )

    def test_its_mode_goes_in_the_header_never_the_model(self, fake_transport):
        import json

        answer = {"data": [{"index": 0, "embedding": [0.1]}], "model": "x"}
        transport = fake_transport([(200, answer)])

        _embedder(transport, {**_CONFIG, "mode": "gpu"}).embed(["a"])

        assert transport.headers[0]["X-Omnia-Mode"] == "gpu"
        assert json.loads(transport.calls[0][2])["model"] == "all-minilm-l6-v2"

    def test_no_mode_sends_no_header(self, fake_transport):
        answer = {"data": [{"index": 0, "embedding": [0.1]}], "model": "x"}
        transport = fake_transport([(200, answer)])

        _embedder(transport, {**_CONFIG, "mode": ""}).embed(["a"])

        assert "X-Omnia-Mode" not in transport.headers[0]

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
    def test_a_request_never_downloads_so_nothing_is_pending(self, fake_transport):
        # omnia-infer 0.8 refuses a model that is not installed: nothing downloads on use.
        transport = fake_transport([])

        assert _embedder(transport).pending_download() == ""
        assert transport.calls == []
