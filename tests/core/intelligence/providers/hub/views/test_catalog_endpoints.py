"""The learner's endpoints in the Sound pickers (§5.4): the same provider list as everywhere
else, each with the voices of the Sound model picked on its card."""

from __future__ import annotations

from omnia.core.intelligence.providers.hub.views.catalog import (
    TTS_PROVIDERS,
    catalog_payload,
)
from omnia.core.intelligence.providers.tts.contract import TTSVoice

_LOCAL = "custom:my-mac"


def _voice(voice: str, lang: str = "en") -> TTSVoice:
    return TTSVoice(_LOCAL, voice, lang, voice.title(), "Female", "kokoro-82m", lang)


class TestTheSoundProviders:
    def test_every_endpoint_is_offered_after_the_shipped_voices(self):
        payload = catalog_payload(custom_providers=[_LOCAL])

        assert payload["tts_providers"] == [*TTS_PROVIDERS, _LOCAL]

    def test_its_voices_are_listed_under_its_own_id(self):
        payload = catalog_payload(
            {_LOCAL: [_voice("af_heart")]}, custom_providers=[_LOCAL]
        )

        assert [v["voice"] for v in payload["voices"][_LOCAL]] == ["af_heart"]
        assert payload["voices"][_LOCAL][0]["model"] == "kokoro-82m"

    def test_auto_detect_offers_them_named_by_the_endpoints_label(self):
        payload = catalog_payload(
            {_LOCAL: [_voice("af_heart")]}, custom_providers=[_LOCAL]
        )

        options = payload["auto_voice_options"]["en"]

        mine = [o for o in options if o["value"] == f"{_LOCAL}:af_heart"]
        assert mine == [
            {"value": f"{_LOCAL}:af_heart", "label": "my-mac · Af_Heart · Female"}
        ]
