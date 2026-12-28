"""The film script: its own logic, then a real, generated film.

PyAV only lives in the managed venv, so what needs it is marked ``integration`` and skips where
``av`` is absent; ``pip install av`` runs it. The film is a tone that starts at two seconds over a
plain picture, written here."""

from __future__ import annotations

import json
import math
from array import array
from pathlib import Path
from types import SimpleNamespace

import pytest

from omnia.core.system.native_runtimes.audio_codec.film import cli

RATE = 48_000


@pytest.fixture(scope="module")
def film(tmp_path_factory) -> Path:
    av = pytest.importorskip("av")
    path = tmp_path_factory.mktemp("film") / "tone.mkv"
    with av.open(str(path), "w") as output:
        video = output.add_stream("libvpx", rate=10)
        video.codec_context.width, video.codec_context.height = 320, 180
        video.codec_context.pix_fmt = "yuv420p"
        audio = output.add_stream("libopus", rate=RATE, layout="mono")
        for number in range(60):
            frame = av.VideoFrame(320, 180, "yuv420p")
            for plane in frame.planes:
                plane.update(bytes([number * 4]) * plane.buffer_size)
            frame.pts = number
            output.mux(video.encode(frame))
        for block in range(300):
            samples = array(
                "h",
                (
                    (
                        int(9000 * math.sin(2 * math.pi * 440 * n / RATE))
                        if n >= 2 * RATE
                        else 0
                    )
                    for n in range(block * 960, (block + 1) * 960)
                ),
            )
            frame = av.AudioFrame("s16", "mono", 960)
            frame.sample_rate, frame.pts = RATE, block * 960
            frame.planes[0].update(
                samples.tobytes().ljust(frame.planes[0].buffer_size, b"\0")
            )
            output.mux(audio.encode(frame))
        output.mux(audio.encode(None))
        output.mux(video.encode(None))
    return path


def _run(tmp_path, **job):
    asked = tmp_path / "job.json"
    asked.write_text(json.dumps({**job, "out": str(tmp_path / "answer.json")}))
    assert cli.main([str(asked)]) == 0
    return json.loads((tmp_path / "answer.json").read_text())


def _speech(tmp_path, film, **more):
    levels = tmp_path / "levels.json"
    item = {"film": str(film), "wav": str(tmp_path / "s.wav"), "levels": str(levels)}
    _run(tmp_path, do="sound", items=[{**item, **more}])
    return json.loads(levels.read_text())["speech"]


def _tone(samples: int, peak: int = 32767) -> bytes:
    """A 1 kHz tone at the script's own rate."""
    wave = (math.sin(2 * math.pi * 1000 * n / 16_000) for n in range(samples))
    return array("h", (int(peak * value) for value in wave)).tobytes()


class TestASubtitlesWords:
    @pytest.mark.parametrize(
        ("raw", "words"),
        [
            (b"0,0,Default,,0,0,0,,Well, yes, I do.", "Well, yes, I do."),
            (b"3,0,Default,,0,0,0,,{\\i1}Two{\\i0}\\Nlines", "Two\nlines"),
            (b"One, two, three, four, five, six, seven, eight, nine", None),
            ("Déjà vu".encode(), None),
        ],
    )
    def test_only_the_words_are_kept(self, raw, words):
        expected = raw.decode() if words is None else words

        assert cli._plain(SimpleNamespace(ass=raw)) == expected

    def test_a_format_with_plain_text_is_read_too(self):
        assert cli._plain(SimpleNamespace(ass=b"", text=b" Hi. ")) == "Hi."


class TestLevels:
    def test_a_full_tone_and_silence(self):
        left = array("h")

        assert cli._levels(_tone(640), left) == [-3, -3]
        assert cli._levels(bytes(640), left) == [-90]
        assert len(left) == 0

    def test_samples_short_of_a_level_wait_for_the_next_piece(self):
        left = array("h")

        assert cli._levels(_tone(300), left) == [] and len(left) == 300
        assert len(cli._levels(_tone(40), left)) == 1 and len(left) == 20


class TestMain:
    def test_it_wants_one_job(self, capsys):
        assert cli.main([]) == 2 and "usage" in capsys.readouterr().err

    def test_a_command_it_does_not_know_is_an_error_line(self, tmp_path, capsys):
        job = tmp_path / "job.json"
        job.write_text(json.dumps({"do": "dance"}))

        assert cli.main([str(job)]) == 1
        assert "dance" in json.loads(capsys.readouterr().out)["error"]

    def test_what_a_command_answers_is_written(self, tmp_path, monkeypatch):
        monkeypatch.setitem(cli._COMMANDS, "probe", lambda job: {"got": job["film"]})

        assert _run(tmp_path, do="probe", film="x") == {"got": "x"}


@pytest.mark.integration
class TestScript:
    def test_probe_says_what_is_in_it(self, film, tmp_path):
        found = _run(tmp_path, do="probe", film=str(film))

        assert found["duration"] == pytest.approx(6, abs=0.2)
        assert (found["width"], found["height"], found["video"]) == (320, 180, 0)
        assert [track["kind"] for track in found["tracks"]] == ["audio"]

    def test_sound_is_quiet_then_loud_where_the_tone_starts(self, film, tmp_path):
        speech = _speech(tmp_path, film)

        assert max(speech[:90]) < -60 and min(speech[110:280]) > -30

    @pytest.mark.parametrize("picture", [{"width": 200, "crf": 45}, None])
    def test_two_clips_keep_the_sound_where_it_was(self, film, tmp_path, picture):
        ending = "webm" if picture else "mp3"
        outs = [tmp_path / f"{n}.{ending}" for n in (1, 2)]
        clips = [
            {"start": 1.5, "end": 4.0, "out": str(outs[0])},
            {"start": 0.0, "end": 3.0, "out": str(outs[1])},
        ]
        _run(
            tmp_path,
            do="cut",
            film=str(film),
            video=0,
            track=1,
            picture=picture,
            clips=clips,
        )

        # The tone starts 0.5 s into the first and 2 s into the second (a step is 20 ms; MP3
        # adds its encoder's own few hundredths).
        for out, starts in zip(outs, (0.5, 2.0), strict=True):
            speech = _speech(tmp_path, out)
            first = next(n for n, level in enumerate(speech) if level > -30) * 0.02
            assert first == pytest.approx(starts, abs=0.08)
        found = _run(tmp_path, do="probe", film=str(outs[0]))
        assert found["duration"] == pytest.approx(2.5, abs=0.15)
        assert found["width"] == (200 if picture else 0)

    def test_a_clip_has_its_still_and_a_sound_alone_has_none(self, film, tmp_path):
        for picture, ending in (({"width": 200, "crf": 45}, "webm"), (None, "mp3")):
            clip = {
                "start": 3.0,
                "end": 5.0,
                "out": str(tmp_path / f"c.{ending}"),
                "still": str(tmp_path / f"{ending}.jpg"),
            }
            job = {"film": str(film), "video": 0, "track": 1, "picture": picture}
            _run(tmp_path, do="cut", clips=[clip], **job)

        assert (tmp_path / "webm.jpg").read_bytes()[:2] == b"\xff\xd8"
        assert not (tmp_path / "mp3.jpg").exists()

    def test_stills_of_the_whole_film_and_one_large(self, film, tmp_path):
        outs = [tmp_path / f"{number}.jpg" for number in range(3)]
        large = tmp_path / "large.jpg"
        _run(
            tmp_path,
            do="stills",
            film=str(film),
            video=0,
            outs=[str(out) for out in outs],
            large=str(large),
        )

        assert all(path.read_bytes()[:2] == b"\xff\xd8" for path in (*outs, large))

    def test_a_wave_is_flat_until_the_tone_starts(self, film, tmp_path):
        [wave] = _run(tmp_path, do="waves", films=[str(film)], bars=6)

        assert wave[0] == 0 and min(wave[3:]) > 50

    def test_a_subtitle_tracks_rows(self, tmp_path):
        pytest.importorskip("av")
        words = tmp_path / "words.srt"
        words.write_text(
            "1\n00:00:01,000 --> 00:00:02,500\n<i>Well, yes.</i>\nI do.\n\n"
            "2\n00:00:03,000 --> 00:00:04,000\nBye.\n"
        )

        rows = _run(tmp_path, do="subtitle", film=str(words), track=0)

        assert rows == [
            [1.0, 2.5, "Well, yes.\nI do."],
            [3.0, 4.0, "Bye."],
        ]

    def test_a_file_that_is_no_film_fails_with_its_reason(self, tmp_path, capsys):
        pytest.importorskip("av")
        bad = tmp_path / "x.mp4"
        bad.write_text("no")
        job = tmp_path / "job.json"
        job.write_text(json.dumps({"do": "probe", "film": str(bad)}))

        assert cli.main([str(job)]) == 1
        assert "error" in json.loads(capsys.readouterr().out)
