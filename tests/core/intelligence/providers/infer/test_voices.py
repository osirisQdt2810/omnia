"""``InferVoiceCatalog``: voices cached per (endpoint, model), with a curated fallback."""

from __future__ import annotations

from omnia.core.intelligence.providers.infer.client_factory import InferClientFactory
from omnia.core.intelligence.providers.infer.voices import InferVoiceCatalog
from omnia.core.intelligence.providers.tts.vendors.openai_compatible import (
    OpenAICompatibleTTS,
)

_CONFIG = {"base_url": "http://127.0.0.1:8771/v1", "api_key": "tok"}
_ANSWER = {
    "model": "kokoro-82m",
    "voices": [
        {"id": "af_heart", "language": "en", "gender": "Female", "name": "Heart"}
    ],
}


class TestCaching:
    def test_one_request_per_model_unless_refreshed(self, fake_transport):
        transport = fake_transport([(200, _ANSWER)])
        catalog = InferVoiceCatalog(InferClientFactory(transport=transport))

        first = catalog.voices(_CONFIG, "kokoro-82m")
        second = catalog.voices(_CONFIG, "kokoro-82m")

        assert first == second
        assert len(transport.calls) == 1

    def test_a_caller_changing_its_list_never_changes_the_kept_one(
        self, fake_transport
    ):
        transport = fake_transport([(200, _ANSWER)])
        catalog = InferVoiceCatalog(InferClientFactory(transport=transport))

        catalog.voices(_CONFIG, "kokoro-82m").clear()

        assert len(catalog.voices(_CONFIG, "kokoro-82m")) == 1
        assert len(transport.calls) == 1

    def test_refresh_asks_again(self, fake_transport):
        transport = fake_transport([(200, _ANSWER), (200, _ANSWER)])
        catalog = InferVoiceCatalog(InferClientFactory(transport=transport))

        catalog.voices(_CONFIG, "kokoro-82m")
        catalog.voices(_CONFIG, "kokoro-82m", refresh=True)

        assert len(transport.calls) == 2

    def test_a_non_omnia_infer_endpoint_falls_back_to_the_curated_seed(
        self, fake_transport
    ):
        transport = fake_transport(
            [(404, {"error": {"message": "no voices", "type": "not_found"}})]
        )
        catalog = InferVoiceCatalog(InferClientFactory(transport=transport))

        voices = catalog.voices(_CONFIG, "gpt-4o-mini-tts")

        assert voices == list(OpenAICompatibleTTS.CURATED_VOICES)

    def test_the_curated_seed_from_a_transient_failure_is_never_pinned(
        self, fake_transport
    ):
        # A momentarily unreachable endpoint must not pin the curated seed: the very next
        # ask (no `refresh`, no `forget`) tries the endpoint again and gets its real voices.
        transport = fake_transport(
            [
                (502, {"error": {"message": "down", "type": "engine_error"}}),
                (200, _ANSWER),
            ]
        )
        catalog = InferVoiceCatalog(InferClientFactory(transport=transport))

        first = catalog.voices(_CONFIG, "kokoro-82m")
        second = catalog.voices(_CONFIG, "kokoro-82m")

        assert first == list(OpenAICompatibleTTS.CURATED_VOICES)
        assert second != first
        assert len(transport.calls) == 2

    def test_forget_drops_everything_without_a_config(self, fake_transport):
        transport = fake_transport([(200, _ANSWER), (200, _ANSWER)])
        catalog = InferVoiceCatalog(InferClientFactory(transport=transport))

        catalog.voices(_CONFIG, "kokoro-82m")
        catalog.forget()
        catalog.voices(_CONFIG, "kokoro-82m")

        assert len(transport.calls) == 2

    def test_forget_one_endpoint_leaves_another(self, fake_transport):
        transport = fake_transport([(200, _ANSWER), (200, _ANSWER), (200, _ANSWER)])
        catalog = InferVoiceCatalog(InferClientFactory(transport=transport))
        other = {"base_url": "http://elsewhere:9/v1"}

        catalog.voices(_CONFIG, "kokoro-82m")
        catalog.voices(other, "kokoro-82m")
        catalog.forget(_CONFIG)
        catalog.voices(_CONFIG, "kokoro-82m")
        catalog.voices(other, "kokoro-82m")

        assert len(transport.calls) == 3


class TestEndpointVoices:
    def test_listed_under_the_endpoints_own_id(self, fake_transport):
        from omnia.core.intelligence.providers.infer.client_factory import (
            InferClientFactory,
        )
        from omnia.core.intelligence.providers.infer.voices import InferVoiceCatalog

        answer = {
            "model": "kokoro-82m",
            "voices": [{"id": "af_heart", "language": "en", "name": "Heart"}],
        }
        catalog = InferVoiceCatalog(
            InferClientFactory(transport=fake_transport([(200, answer)]), wake=False)
        )

        voices = catalog.endpoint_voices(
            "custom:my-mac", {"base_url": "http://h/v1", "model": "kokoro-82m"}
        )

        assert [(v.provider, v.voice, v.lang_code) for v in voices] == [
            ("custom:my-mac", "af_heart", "en")
        ]

    def test_an_empty_answer_is_never_pinned(self, fake_transport):
        from omnia.core.intelligence.providers.infer.client_factory import (
            InferClientFactory,
        )
        from omnia.core.intelligence.providers.infer.voices import InferVoiceCatalog

        transport = fake_transport(
            [
                (404, {"error": {"message": "down", "type": "not_found"}}),
                (
                    200,
                    {
                        "model": "kokoro-82m",
                        "voices": [
                            {"id": "af_heart", "language": "en", "name": "Heart"}
                        ],
                    },
                ),
            ]
        )
        catalog = InferVoiceCatalog(InferClientFactory(transport=transport, wake=False))
        config = {"base_url": "http://h/v1", "model": "kokoro-82m"}

        first = catalog.endpoint_voices("custom:my-mac", config)
        second = catalog.endpoint_voices("custom:my-mac", config)

        assert first == []
        assert [(v.provider, v.voice) for v in second] == [
            ("custom:my-mac", "af_heart")
        ]
        assert len(transport.calls) == 2

        catalog.voices(config, "kokoro-82m")  # cached by the 2nd call: no 3rd request

        assert len(transport.calls) == 2

    def test_a_card_with_no_sound_model_has_none(self, fake_transport):
        from omnia.core.intelligence.providers.infer.client_factory import (
            InferClientFactory,
        )
        from omnia.core.intelligence.providers.infer.voices import InferVoiceCatalog

        catalog = InferVoiceCatalog(InferClientFactory(transport=fake_transport([])))

        assert catalog.endpoint_voices("custom:x", {"base_url": "http://h/v1"}) == []
