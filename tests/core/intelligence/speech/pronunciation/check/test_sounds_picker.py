"""``SoundsPicker``: the learner's endpoints, asked for their sounds models (fake hub)."""

from __future__ import annotations

from omnia.core.intelligence.speech.pronunciation.check import ModelPick, SoundsPicker


class _Hub:
    def __init__(self, endpoints=None, broken=False) -> None:
        self._endpoints, self._broken = endpoints or [], broken

    def endpoints(self):
        if self._broken:
            raise RuntimeError("no settings")
        return self._endpoints


class TestSoundsPicker:
    def test_it_offers_the_endpoints_for_sounds_models(self):
        picker = SoundsPicker(lambda: _Hub(["custom:infer"]))

        payload = picker.payload(ModelPick("custom:infer", "m", "cpu"))

        assert payload["sources"]["kind"] == "phonemes"
        assert [p["id"] for p in payload["sources"]["providers"]] == ["custom:infer"]
        assert payload["selected"] == {
            "provider": "custom:infer",
            "model": "m",
            "mode": "cpu",
        }
        assert payload["empty"] is False

    def test_no_endpoint_is_the_empty_state(self):
        assert SoundsPicker(lambda: _Hub()).payload(ModelPick())["empty"] is True

    def test_a_hub_that_cannot_say_leaves_it_empty(self):
        payload = SoundsPicker(lambda: _Hub(broken=True)).payload(ModelPick())

        assert payload["empty"] is True and payload["sources"]["providers"] == []
