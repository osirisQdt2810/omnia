"""``OutputProfile``: the speakers' profile now, told from what they were in their music one,
as each system shows it."""

from __future__ import annotations

from omnia.core.intelligence.speech.audio.headset import (
    CALL,
    ELSEWHERE,
    MUSIC,
    AudioEndpoint,
    OutputProfile,
    OutputState,
)

_MAC = "00-11-22-33-44-55:output"


def _mac(rate: float, uid: str = _MAC) -> OutputState:
    return OutputState(AudioEndpoint("", uid=uid), rate=rate)


def _qt(default: AudioEndpoint, *listed: AudioEndpoint) -> OutputState:
    every = (default, *listed)
    return OutputState(default, listed=frozenset(end.uid for end in every))


class TestMacOSBySampleRate:
    def _profile(self) -> OutputProfile:
        profile = OutputProfile()
        profile.remember(_mac(44_100.0))
        return profile

    def test_the_music_rate_is_music(self):
        assert self._profile().of(_mac(44_100.0)) == MUSIC

    def test_a_call_rate_is_call(self):
        profile = self._profile()

        assert [profile.of(_mac(rate)) for rate in (8_000, 16_000, 24_000)] == [
            CALL
        ] * 3

    def test_another_music_rate_or_another_device_is_elsewhere(self):
        profile = self._profile()

        assert profile.of(_mac(48_000.0)) == ELSEWHERE
        assert profile.of(_mac(44_100.0, "BuiltInSpeakerDevice")) == ELSEWHERE

    def test_a_call_rate_is_never_remembered_as_music(self):
        profile = OutputProfile()
        profile.remember(_mac(16_000.0))

        assert not profile.known
        assert profile.of(_mac(16_000.0)) is None


class TestWindowsByEndpoint:
    _STEREO = AudioEndpoint("Headphones (AeroPhones X2 Stereo)", uid="{stereo}")
    _HANDS_FREE = AudioEndpoint(
        "Headset (AeroPhones X2 Hands-Free AG Audio)", uid="{hands-free}"
    )
    _SPEAKERS = AudioEndpoint("Speakers (Realtek Audio)", uid="{speakers}")

    def _profile(self) -> OutputProfile:
        profile = OutputProfile()
        profile.remember(_qt(self._STEREO, self._HANDS_FREE, self._SPEAKERS))
        return profile

    def test_the_stereo_endpoint_as_default_is_music(self):
        assert self._profile().of(_qt(self._STEREO, self._SPEAKERS)) == MUSIC

    def test_the_hands_free_endpoint_as_default_is_call(self):
        state = _qt(self._HANDS_FREE, self._STEREO, self._SPEAKERS)

        assert self._profile().of(state) == CALL

    def test_the_stereo_endpoint_gone_from_the_list_is_call(self):
        assert self._profile().of(_qt(self._SPEAKERS)) == CALL

    def test_other_speakers_picked_with_the_headset_listed_are_elsewhere(self):
        state = _qt(self._SPEAKERS, self._STEREO, self._HANDS_FREE)

        assert self._profile().of(state) == ELSEWHERE


class TestLinuxByBluezSink:
    _A2DP = AudioEndpoint("AeroPhones X2", uid="bluez_sink.00_11_22_33_44_55.a2dp_sink")
    _HFP = AudioEndpoint(
        "AeroPhones X2", uid="bluez_sink.00_11_22_33_44_55.headset_head_unit"
    )

    def test_the_head_unit_sink_of_the_same_card_is_call(self):
        profile = OutputProfile()
        profile.remember(_qt(self._A2DP))

        assert profile.of(_qt(self._HFP)) == CALL
        assert profile.of(_qt(self._A2DP)) == MUSIC


class TestNothingToTell:
    def test_nothing_read_or_nothing_remembered_tells_nothing(self):
        profile = OutputProfile()

        assert profile.of(_mac(44_100.0)) is None
        profile.remember(_mac(44_100.0))
        assert profile.of(None) is None

    def test_nothing_read_keeps_what_was_remembered(self):
        profile = OutputProfile()
        profile.remember(_mac(44_100.0))
        profile.remember(None)

        assert profile.of(_mac(44_100.0)) == MUSIC
