"""The speech endpoints' catalogs, read once off the Qt thread as Voice Answer turns on, so a
By-words take is scored by default from its first take (TODO 71)."""

from __future__ import annotations

from typing import Optional

from omnia.core.intelligence.providers.presets import AIChoice
from omnia.plugins.reviewing.voice_answer.config import VoiceAnswerSettings
from omnia.plugins.reviewing.voice_answer.listening.recognition import (
    HintAids,
    SpeechCatalogs,
)
from tests.plugins.reviewing.voice_answer.voice_fakes import FakeBridge


class _Hub:
    """Voice Answer's own speech model is on ``own``; each catalog read is recorded."""

    def __init__(self, own: str = "custom:home", *, fails: bool = False) -> None:
        self.own = own
        self.fails = fails
        self.read: list[str] = []

    def preset_choice(self, kind: str) -> AIChoice:
        return AIChoice(self.own, "whisper-base") if kind == "stt" else AIChoice()

    def read_catalog(self, provider: str) -> None:
        if self.fails:
            raise OSError("the network is down")
        self.read.append(provider)


def _aids(hub: _Hub) -> HintAids:
    return HintAids(preset_speech=lambda: hub.preset_choice("stt"))


def _read(hub, *scopes: VoiceAnswerSettings, bridge: Optional[FakeBridge] = None):
    bridge = bridge or FakeBridge()
    SpeechCatalogs(lambda: hub, bridge).read(_aids(hub), scopes)
    return bridge


class TestReadingTheCatalogs:
    def test_each_endpoint_heard_with_is_read_once_in_the_background(self):
        hub = _Hub()
        bridge = FakeBridge()
        bridge.defer = True
        own = VoiceAnswerSettings(
            own_speech_provider="custom:box", own_speech_model="whisper-small"
        )

        _read(hub, VoiceAnswerSettings(), own, VoiceAnswerSettings(), bridge=bridge)
        assert hub.read == []  # nothing on the Qt thread

        bridge.run_deferred()
        assert hub.read == ["custom:box", "custom:home"]

    def test_a_scope_with_its_own_scoring_model_or_by_sounds_is_not_read(self):
        hub = _Hub()
        scored = VoiceAnswerSettings(
            scoring_provider="custom:box", scoring_model="whisper-base"
        )
        by_sounds = VoiceAnswerSettings(scoring_method="sounds")

        bridge = _read(hub, scored, by_sounds)

        assert hub.read == [] and bridge.deferred == []

    def test_no_speech_endpoint_known_reads_nothing(self):
        hub = _Hub(own="")

        _read(hub, VoiceAnswerSettings())

        assert hub.read == []

    def test_a_hub_that_cannot_read_catalogs_reads_nothing(self):
        bridge = FakeBridge()

        SpeechCatalogs(lambda: object(), bridge).read(
            HintAids(), [VoiceAnswerSettings()]
        )

        assert bridge.labels == []

    def test_a_failed_read_is_only_logged(self, caplog):
        hub = _Hub(fails=True)

        with caplog.at_level("INFO"):
            _read(hub, VoiceAnswerSettings())  # no raise

        assert any("were not read" in r.getMessage() for r in caplog.records)
