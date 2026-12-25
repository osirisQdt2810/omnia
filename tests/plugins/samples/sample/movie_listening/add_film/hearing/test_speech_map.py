from __future__ import annotations

from omnia.core.system.native_runtimes.audio_codec.film import SoundLevels
from omnia.plugins.samples.sample.movie_listening.add_film.hearing import SpeechMap
from tests.plugins.samples.sample.movie_listening.add_film.fakes import levels


class TestShare:
    def test_a_voice_stands_out_and_the_quiet_does_not(self):
        speech = SpeechMap(levels(20, [(5, 8)]))

        assert speech.share(5, 8) > 0.7
        assert speech.share(10, 15) == 0
        assert round(speech.length) == 20

    def test_talk_over_a_loud_street_still_stands_out(self):
        speech = SpeechMap(levels(20, [(5, 8)], loud=-18, quiet=-35))

        assert speech.share(5, 8) > 0.7
        assert speech.share(10, 15) == 0

    def test_digital_silence_holds_nothing(self):
        speech = SpeechMap(SoundLevels(0.02, (-90,) * 500, (-90,) * 500))

        assert speech.share(0, 10) == 0

    def test_past_the_end_there_is_nothing(self):
        assert SpeechMap(levels(2, [(0, 2)])).share(5, 6) == 0
        assert SpeechMap(SoundLevels()).share(0, 1) == 0
