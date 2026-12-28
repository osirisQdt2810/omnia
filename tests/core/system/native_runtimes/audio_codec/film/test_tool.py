from __future__ import annotations

import json
from pathlib import Path

import pytest

from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.system.native_runtimes.audio_codec.film import (
    FilmCancelledError,
    FilmClip,
    FilmInfo,
    FilmTool,
    Picture,
    SoundLevels,
    SoundRequest,
)


class _Runtime:
    """The venv's manager: runs ``script(job)`` instead of a process."""

    def __init__(self, script):
        self.manager, self._script, self.jobs = self, script, []

    def is_installed(self):
        return True

    def run_tool(self, _spec, argv, *, on_line, cancelled):
        python, script, asked = argv
        assert python == "{python}" and Path(script).name == "cli.py"
        job = json.loads(Path(asked).read_text(encoding="utf-8"))
        self.jobs.append(job)
        code = 0
        for said in self._script(job) or ():
            on_line(said if isinstance(said, str) else json.dumps(said))
            code = 1 if isinstance(said, dict) and "error" in said else code
        return code, b""


def _tool(script, **more):
    runtime = _Runtime(script)
    return FilmTool(runtime, **more), runtime


class TestSubtitle:
    def test_a_tracks_rows_are_read_as_times_and_words(self):
        def script(job):
            Path(job["out"]).write_text(json.dumps([[1, 2.5, "Hello."], [3, 4, 7]]))

        tool, runtime = _tool(script)
        rows = tool.subtitle(Path("phim.mkv"), 2)

        assert rows == [(1.0, 2.5, "Hello."), (3.0, 4.0, "7")]
        assert [type(value) for value in rows[0]] == [float, float, str]
        job = runtime.jobs[0]
        assert (job["do"], job["film"], job["track"]) == ("subtitle", "phim.mkv", 2)


class TestProbe:
    def test_what_the_script_answers_is_read(self):
        def script(job):
            Path(job["out"]).write_text(
                json.dumps(
                    {
                        "duration": 60.5,
                        "video": 0,
                        "width": 640,
                        "height": 360,
                        "tracks": [
                            {"index": 1, "kind": "audio", "language": "eng"},
                            {"index": 2, "kind": "subtitle", "text": True},
                            {"index": 3, "kind": "subtitle", "text": False},
                        ],
                    }
                )
            )

        info = _tool(script)[0].probe(Path("phim.mkv"))

        assert info.duration == 60.5 and info.path == Path("phim.mkv")
        assert [t.index for t in info.sounds] == [1]
        assert [t.index for t in info.subtitles] == [2]

    def test_a_failure_says_the_scripts_reason(self):
        tool, _ = _tool(lambda _job: ["[mov] noise", {"error": "not a film"}])

        with pytest.raises(ProviderError, match="not a film"):
            tool.probe(Path("x.mp4"))

    def test_a_file_of_no_known_format_is_said_plainly_without_its_path(self):
        said = "InvalidDataError: [Errno 1094995529] Invalid data: '/films/x.mkv'"
        tool, _ = _tool(lambda _job: [{"error": said}])

        with pytest.raises(ProviderError, match="holds no film or sound") as failed:
            tool.probe(Path("x.mkv"))
        assert "/films" not in str(failed.value)


class TestSounds:
    def test_each_files_levels_come_back_in_order(self, tmp_path):
        done = []

        def script(job):
            for number, item in enumerate(job["items"], 1):
                Path(item["levels"]).write_text(
                    json.dumps({"step": 0.02, "whole": [number], "speech": [-number]})
                )
                yield {"done": number}

        tool, runtime = _tool(script)
        found = tool.sounds(
            [
                SoundRequest(Path("a.mkv"), tmp_path / "a.wav", 1, 5, 9),
                SoundRequest(Path("b.webm"), tmp_path / "b.wav"),
            ],
            done.append,
        )

        assert found == [SoundLevels(0.02, (1,), (-1,)), SoundLevels(0.02, (2,), (-2,))]
        assert done == [1, 2]
        assert [i["track"] for i in runtime.jobs[0]["items"]] == [1, -1]

    def test_nothing_asked_runs_nothing(self):
        tool, runtime = _tool(lambda _job: None)

        assert tool.sounds([]) == [] and runtime.jobs == []


class TestCut:
    def test_the_job_names_the_tracks_the_picture_and_each_clip(self):
        tool, runtime = _tool(lambda _job: None)
        film = FilmInfo(Path("f.mkv"), 100, video=0)

        tool.cut(
            film,
            [FilmClip(1, 2, Path("o.webm"), Path("o.jpg"))],
            track=3,
            picture=Picture(480, 40),
        )
        tool.cut(film, [FilmClip(1, 2, Path("o.mp3"))], track=3, picture=None)
        tool.cut(film, [], track=3, picture=None)

        first, second = runtime.jobs
        assert first["picture"] == {"width": 480, "crf": 40} and first["track"] == 3
        assert first["clips"] == [
            {"start": 1, "end": 2, "out": "o.webm", "still": "o.jpg"}
        ]
        assert second["clips"][0]["still"] is None
        assert second["picture"] is None

    def test_stopped_it_says_so_whatever_the_script_did(self):
        tool, _ = _tool(lambda _job: [{"error": "killed"}], cancelled=lambda: True)

        with pytest.raises(FilmCancelledError):
            tool.cut(
                FilmInfo(Path("f"), 1),
                [FilmClip(0, 1, Path("o"))],
                track=1,
                picture=None,
            )


class TestLevels:
    def test_a_stretch_is_asked_for_in_seconds(self):
        sound = SoundLevels(0.5, (), (1, 2, 3, 4))

        assert sound.between(0.5, 1.5) == (2, 3)
        assert sound.between(-3, 0.5) == (1,)


class TestStills:
    FILM = FilmInfo(Path("phim.mkv"), 60.0, video=0)

    def test_each_is_told_as_it_is_ready_and_the_large_one_last(self):
        def script(job):
            for number in (0, 2):
                Path(job["outs"][number]).write_bytes(b"still %d" % number)
                yield {"done": number + 1}
            Path(job["large"]).write_bytes(b"large")

        tool, runtime = _tool(script)
        told = []
        large = tool.stills(self.FILM, 3, lambda n, jpeg: told.append((n, jpeg)))

        assert told == [(0, b"still 0"), (2, b"still 2")] and large == b"large"
        job = runtime.jobs[0]
        assert (job["do"], job["video"], len(job["outs"])) == ("stills", 0, 3)
        assert not Path(job["large"]).parent.exists()

    def test_a_film_nothing_can_be_seen_of(self):
        tool, runtime = _tool(lambda _job: ())

        assert tool.stills(self.FILM, 3) == b""
        assert tool.stills(FilmInfo(Path("a.mp3"), 60.0), 3) == b""
        assert len(runtime.jobs) == 1


class TestWaves:
    def test_one_for_each_file(self):
        def script(job):
            Path(job["out"]).write_text(json.dumps([[0, 50], [100, 3]]))

        tool, runtime = _tool(script)

        assert tool.waves([Path("a.mp3"), Path("b.mp3")], 2) == [(0, 50), (100, 3)]
        assert runtime.jobs[0]["bars"] == 2
        assert tool.waves([], 2) == [] and len(runtime.jobs) == 1
