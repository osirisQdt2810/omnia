"""``InferPageReader``: ``POST /v1/ocr``, HTTP mocked through ``Transport``."""

from __future__ import annotations

import pytest

from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.intelligence.providers.infer.client_factory import InferClientFactory
from omnia.core.intelligence.providers.infer.ocr import InferPageReader
from omnia.core.intelligence.providers.infer.ocr.page_reader import (
    LANGUAGE_NOT_READ,
    NO_MODEL,
    TOO_OLD,
    UNREADABLE,
)

_CONFIG = {
    "base_url": "http://127.0.0.1:8771/v1",
    "api_key": "tok",
    "model": "pp-ocrv6-small",
    "mode": "cpu",
}
_PAGE = {
    "object": "ocr.page",
    "model": "pp-ocrv6-small",
    "reader": "apple_vision",
    "language": "en",
    "page": 0,
    "pages": 1,
    "width": 640,
    "height": 480,
    "text": "A line.\n\nAnother.",
    "blocks": [
        {
            "bbox": [1, 2, 30, 12],
            "confidence": 0.9,
            "lines": [
                {
                    "text": "A line.",
                    "bbox": [1, 2, 30, 12],
                    "confidence": 0.9,
                    "words": [{"text": "A", "bbox": [1, 2, 5, 12], "confidence": 0.9}],
                }
            ],
        }
    ],
}


def _reader(transport, config=None) -> InferPageReader:
    return InferPageReader(config or _CONFIG, InferClientFactory(transport=transport))


def _refused(status: int, code: str, message: str = "x") -> tuple[int, dict]:
    return status, {"error": {"message": message, "type": code, "code": code}}


class TestRead:
    def test_the_page_comes_back_with_its_text_and_layout(self, fake_transport):
        page = _reader(fake_transport([(200, _PAGE)])).read(b"\x89PNG")

        assert page.text == "A line.\n\nAnother."
        line = page.blocks[0].lines[0]
        assert (line.text, tuple(line.bbox), line.words[0].text) == (
            "A line.",
            (1, 2, 30, 12),
            "A",
        )

    def test_the_file_the_model_and_the_page_go_in_one_form(self, fake_transport):
        transport = fake_transport([(200, _PAGE)])

        _reader(transport).read(b"%PDF-bytes", language="vi", page=2, dpi=300)

        method, url, body = transport.calls[0]
        assert (method, url) == ("POST", "http://127.0.0.1:8771/v1/ocr")
        assert b"%PDF-bytes" in body
        for name, value in (
            ("model", "pp-ocrv6-small"),
            ("language", "vi"),
            ("page", "2"),
            ("dpi", "300"),
        ):
            assert f'name="{name}"\r\n\r\n{value}\r\n'.encode() in body
        assert transport.headers[0]["X-Omnia-Mode"] == "cpu"
        assert transport.headers[0]["Authorization"] == "Bearer tok"

    def test_no_model_raises_before_any_request(self, fake_transport):
        transport = fake_transport([])

        with pytest.raises(ProviderError) as raised:
            _reader(transport, {**_CONFIG, "model": ""}).read(b"x")

        assert str(raised.value) == str(NO_MODEL) and transport.calls == []

    @pytest.mark.parametrize(
        ("answer", "said"),
        [
            (_refused(404, "not_found"), TOO_OLD),
            (
                _refused(400, "bad_request", "language 'vi' is not read by m here"),
                LANGUAGE_NOT_READ,
            ),
            (
                _refused(400, "bad_request", "not an image this worker reads"),
                UNREADABLE,
            ),
        ],
    )
    def test_a_refusal_is_said_in_omnias_words(self, fake_transport, answer, said):
        with pytest.raises(ProviderError) as raised:
            _reader(fake_transport([answer])).read(b"x")

        assert str(raised.value) == str(said)
        assert raised.value.status_code == answer[0]

    @pytest.mark.parametrize("code", ["model_not_installed", "unknown_model"])
    def test_a_model_not_installed_names_the_fix(self, fake_transport, code):
        with pytest.raises(ProviderError, match="has not installed pp-ocrv6-small"):
            _reader(fake_transport([_refused(404, code)])).read(b"x")

    def test_any_other_failure_hides_the_engine(self, fake_transport):
        with pytest.raises(ProviderError) as raised:
            _reader(fake_transport([_refused(502, "engine_error", "onnx boom")])).read(
                b"x"
            )

        assert "onnx" not in str(raised.value) and raised.value.status_code == 502
