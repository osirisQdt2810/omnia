from __future__ import annotations

import io
import wave

import pytest

from omnia.core.intelligence.speech.recordings import (
    SpeechMap,
    WavFile,
)
from omnia.core.system.native_runtimes.audio_codec.film import FilmCancelledError
from omnia.plugins.samples.sample.movie_listening.add_film.hearing import (
    FilmTranscriber,
)
from tests.plugins.samples.sample.movie_listening.add_film.fakes import (
    ScriptedEar,
    levels,
    said,
    untimed,
    write_wav,
)

TALK = [(5, 7), (30, 32)]


@pytest.fixture
def sound(tmp_path):
    return WavFile(write_wav(tmp_path / "film.wav", 40)), SpeechMap(levels(40, TALK))


class TestWavFile:
    def test_a_stretch_is_a_wav_of_its_own(self, sound):
        with wave.open(io.BytesIO(sound[0].between(3, 5.5))) as piece:
            assert piece.getnframes() == 2.5 * 16_000

    def test_past_the_end_it_is_empty(self, sound):
        with wave.open(io.BytesIO(sound[0].between(100, 101))) as piece:
            assert piece.getnframes() == 0


class TestHear:
    def test_words_are_put_back_in_the_sounds_time(self, sound):
        ear = ScriptedEar(lambda n, _l: said(["Hello there.", "Come on."][n]))
        done = []

        heard = FilmTranscriber(ear).hear(*sound, lambda *at: done.append(at))

        assert heard.timed and [one.text for one in heard.lines] == [
            "Hello there.",
            "Come on.",
        ]
        assert heard.lines[1].start == pytest.approx(29.75, abs=0.1)
        assert done == [(1, 2), (2, 2)]
        assert ear.languages == ["en", "en"]

    def test_a_model_with_no_word_times_gives_each_piece_its_own(self, sound):
        ear = ScriptedEar(lambda _n, _l: untimed("Hello there."))

        heard = FilmTranscriber(ear).hear(*sound)

        assert not heard.timed
        assert [(round(one.start), round(one.end)) for one in heard.lines] == TALK
        assert not any(one.timed for one in heard.lines)

    def test_nothing_heard_is_no_line(self, sound):
        heard = FilmTranscriber(ScriptedEar(lambda _n, _l: untimed(""))).hear(*sound)

        assert heard.lines == ()

    def test_it_stops_between_two_pieces(self, sound):
        ear = ScriptedEar(lambda _n, _l: said("Hello."))

        def check():
            if ear.languages:
                raise FilmCancelledError

        with pytest.raises(FilmCancelledError):
            FilmTranscriber(ear, check=check).hear(*sound)

        assert len(ear.languages) == 1
