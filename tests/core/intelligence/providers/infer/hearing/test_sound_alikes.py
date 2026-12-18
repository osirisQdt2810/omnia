"""``InferSoundAlikes``: ``GET /v1/audio/neighbours`` over the learner's endpoints, in order."""

from __future__ import annotations

import pytest

from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.intelligence.providers.infer.client_factory import InferClientFactory
from omnia.core.intelligence.providers.infer.hearing import InferSoundAlikes

_HOME = {"base_url": "http://home.example/v1", "api_key": "k"}
_BOX = {"base_url": "http://box.example/v1", "api_key": "k"}


@pytest.fixture(autouse=True)
def _fresh():
    InferSoundAlikes.forget()
    yield
    InferSoundAlikes.forget()


def _lookup(transport, configs=(_HOME,)) -> InferSoundAlikes:
    return InferSoundAlikes(list(configs), InferClientFactory(transport=transport))


def test_a_word_s_neighbours_are_asked_once_and_kept(fake_transport):
    transport = fake_transport(
        [
            (
                200,
                {
                    "word": "pounce",
                    "language": "en",
                    "neighbours": ["pounds", "bounce", "pounced"],
                },
            )
        ]
    )
    lookup = _lookup(transport)

    assert lookup.neighbours("Pounce", 3) == ["pounds", "bounce", "pounced"]
    assert lookup.neighbours("pounce", 2) == ["pounds", "bounce"]
    assert len(transport.calls) == 1
    assert transport.calls[0][1] == (
        "http://home.example/v1/audio/neighbours?word=pounce&limit=3&language=en"
    )


def test_an_endpoint_that_cannot_answer_hands_on_to_the_next(fake_transport):
    transport = fake_transport(
        [
            (404, {"detail": "Not Found"}),
            (200, {"word": "surf", "neighbours": ["serve"]}),
        ]
    )

    assert _lookup(transport, (_BOX, _HOME)).neighbours("surf", 1) == ["serve"]
    assert [url.split("/v1")[0] for _m, url, _b in transport.calls] == [
        "http://box.example",
        "http://home.example",
    ]


def test_no_endpoint_answering_is_said(fake_transport):
    with pytest.raises(ProviderError, match=r"1\.3 or newer"):
        _lookup(fake_transport([(404, {"detail": "Not Found"})])).neighbours("surf")
    with pytest.raises(ProviderError):
        _lookup(fake_transport([]), ()).neighbours("surf")
