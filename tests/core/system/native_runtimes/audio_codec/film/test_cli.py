"""The film script on a real, generated film. PyAV only lives in the managed venv, so this is
marked ``integration`` and skips where ``av`` is absent; ``pip install av`` runs it. The film is a
tone that starts at two seconds over a plain picture, written here."""

from __future__ import annotations

import json
import math
from array import array
from pathlib import Path

import pytest

from omnia.core.system.native_runtimes.audio_codec.film import cli

pytestmark = pytest.mark.integration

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

    def test_a_file_that_is_no_film_fails_with_its_reason(self, tmp_path, capsys):
        bad = tmp_path / "x.mp4"
        bad.write_text("no")
        job = tmp_path / "job.json"
        job.write_text(json.dumps({"do": "probe", "film": str(bad)}))

        assert cli.main([str(job)]) == 1
        assert "error" in json.loads(capsys.readouterr().out)
