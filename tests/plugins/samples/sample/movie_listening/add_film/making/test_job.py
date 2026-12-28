"""The whole path from a film to its draft, on a film tool that writes real (silent) files."""

from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path

import pytest

from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.system.native_runtimes.audio_codec.film import (
    FilmCancelledError,
    FilmInfo,
    FilmTrack,
    Picture,
)
from omnia.plugins.samples.sample.movie_listening.add_film.making.job import (
    HEARING,
    NO_WORD_TIMES,
    FilmJob,
)
from omnia.plugins.samples.sample.movie_listening.add_film.making.request import (
    FILE,
    MODEL,
    NONE,
    TRACK,
    FilmRequest,
    LineSource,
)
from omnia.plugins.samples.sample.movie_listening.scene.fields import SceneTalk
from omnia.plugins.samples.sample.movie_listening.scene.writing import Asked
from tests.plugins.samples.sample.movie_listening.add_film.fakes import (
    ScriptedEar,
    levels,
    said,
    untimed,
    write_wav,
)

#: Where the film speaks, and what is said there.
SPOKEN = {
    (5.0, 8.0): "When is lunch served today?",
    (9.0, 12.0): "After the noon boat.",
    (60.0, 63.0): "My umbrella dries by the door.",
    (64.0, 67.0): "Mine is still wet.",
}
DURATION = 100.0


def _srt(shift: float = 0.0, spoken=None) -> str:
    def stamp(at):
        return f"00:{int(at // 60):02d}:{at % 60:06.3f}".replace(".", ",")

    return "\n".join(
        f"{n}\n{stamp(start + shift)} --> {stamp(end + shift)}\n{text}\n"
        for n, ((start, end), text) in enumerate((spoken or SPOKEN).items(), 1)
    )


class _Tool:
    """A film that speaks where ``SPOKEN`` says; ``silent``: its clips have no sound."""

    def __init__(self, silent=False):
        self.silent, self.cuts, self.wavs = silent, [], []

    def sounds(self, requests, on_done=lambda _n: None):
        found = []
        for request in requests:
            clip = next((c for c in self.cuts if c.out == request.film), None)
            start, end = (
                (clip.start, clip.end)
                if clip
                else (request.start, request.end or DURATION)
            )
            write_wav(request.wav, end - start)
            self.wavs.append(request.wav)
            spoken = [(a - start, b - start) for a, b in SPOKEN]
            found.append(
                levels(end - start, [] if clip and self.silent else spoken, loud=-20)
            )
        return found

    def subtitle(self, _film, _track):
        return [(a, b, text) for (a, b), text in SPOKEN.items()]

    def cut(self, film, clips, *, track, picture, on_done):
        self.cuts, self.track, self.picture = list(clips), track, picture
        for number, clip in enumerate(clips, 1):
            clip.out.write_bytes(b"x" * 1000)
            # The last one has no picture worth keeping.
            if picture and number < len(clips):
                clip.still.write_bytes(b"jpeg")
            on_done(number)


class _Llm:
    def __init__(self, fails=False):
        self.fails = fails
        self.prompts, self.systems = [], []

    def generate_text(self, prompt, *, system):
        self.prompts.append(prompt)
        self.systems.append(system)
        if self.fails:
            raise ProviderError("no key")
        asked = json.loads(prompt[prompt.rindex("{") :])
        if '"title"' in prompt:
            named = {"title": "At the door", "about": "Two friends meet."}
            return json.dumps(dict.fromkeys(asked, named))
        return json.dumps({key: "tiếng Việt" for key in asked}, ensure_ascii=False)


def _request(tmp_path, english, vietnamese=NONE, **more):
    film = FilmInfo(
        tmp_path / "Film.mp4", DURATION, 0, 640, 360, (FilmTrack(1, "audio"),)
    )
    defaults = {"picture": Picture(480, 40), "sound": 1}
    return FilmRequest(
        film=film,
        name="A Film",
        english=english,
        vietnamese=LineSource(vietnamese),
        **{**defaults, **more},
    )


def _file(tmp_path, shift=0.0):
    path = tmp_path / "Film.srt"
    path.write_text(_srt(shift))
    return LineSource(FILE, path=path)


def _by_piece(texts):
    """An ear that hears ``texts`` in turn; asked with no language it says English."""
    left = list(texts)

    def reply(_n, language):
        return left.pop(0) if language else said("Where are you")

    return ScriptedEar(reply)


class TestAModelWritesTheLines:
    """No subtitle at all: the video is enough."""

    def _heard(self):
        return _by_piece(
            [
                said("When is lunch served today? After the noon boat.", each=0.7),
                said("My umbrella dries by the door. Mine is still wet.", each=0.7),
            ]
        )

    def test_the_video_alone_becomes_scenes_with_both_languages(self, tmp_path):
        tool, stages = _Tool(), []

        draft = FilmJob(
            _request(tmp_path, LineSource(MODEL), MODEL),
            tool,
            stt=self._heard(),
            llm=_Llm(),
            progress=lambda stage, done, total: stages.append((stage, done, total)),
        ).run()

        assert [len(made.scene.lines) for made in draft.scenes] == [2, 2]
        first = draft.scenes[0].scene.lines[0]
        assert first.text == "When is lunch served today?"
        assert first.vi == "tiếng Việt" and first.timed
        assert first.start == pytest.approx(5, abs=0.4)
        assert draft.source == "Lines written by scripted-1"
        assert all(made.offered for made in draft.scenes)
        assert (HEARING, 2, 2) in stages
        assert draft.scenes[0].clip.name == "mv-a-film-00003.webm"
        # Only the clips are left, the film's sound is not.
        assert {p.suffix for p in draft.folder.iterdir()} == {".webm", ".jpg"}
        draft.discard()
        assert not draft.folder.exists()

    def test_a_model_with_no_word_times_still_gives_timed_lines(self, tmp_path):
        ear = ScriptedEar(lambda _n, _l: untimed("Something is said here now."))

        draft = FilmJob(_request(tmp_path, LineSource(MODEL)), _Tool(), stt=ear).run()

        assert NO_WORD_TIMES in draft.remarks
        lines = [one for made in draft.scenes for one in made.scene.lines]
        assert lines and not any(one.timed for one in lines)
        draft.discard()

    def test_another_language_is_said(self, tmp_path):
        ear = ScriptedEar(
            lambda _n, language: said("Some words here.", language=language or "fr")
        )

        draft = FilmJob(_request(tmp_path, LineSource(MODEL)), _Tool(), stt=ear).run()

        assert any("“fr”" in remark for remark in draft.remarks)
        draft.discard()

    def test_with_no_model_it_says_to_choose_one(self, tmp_path):
        with pytest.raises(ProviderError, match="speech model"):
            FilmJob(_request(tmp_path, LineSource(MODEL)), _Tool()).run()

    def test_a_part_keeps_the_films_times(self, tmp_path):
        ear = _by_piece([said("My umbrella dries by the door.", each=0.5)])

        draft = FilmJob(
            _request(tmp_path, LineSource(MODEL), start=50.0, end=90.0),
            _Tool(),
            stt=ear,
        ).run()

        assert draft.scenes[0].scene.lines[0].start == pytest.approx(60, abs=0.4)
        draft.discard()


class TestASubtitle:
    def _right(self):
        """An ear that hears what the film says in any stretch it is given."""
        return ScriptedEar(lambda _n, _l: said("nothing of the kind"))

    def test_with_no_speech_model_the_sound_is_checked_and_it_says_so(self, tmp_path):
        draft = FilmJob(_request(tmp_path, _file(tmp_path)), _Tool()).run()

        assert [made.offered for made in draft.scenes] == [True, True]
        assert any("not compared" in remark for remark in draft.remarks)
        assert draft.source == "Subtitle: Film.srt"
        draft.discard()

    def test_a_track_inside_the_film_is_read_by_the_tool(self, tmp_path):
        draft = FilmJob(_request(tmp_path, LineSource(TRACK, track=2)), _Tool()).run()

        assert sum(len(made.scene.lines) for made in draft.scenes) == 4
        draft.discard()

    def test_silent_clips_fail_and_start_unticked(self, tmp_path):
        draft = FilmJob(_request(tmp_path, _file(tmp_path)), _Tool(silent=True)).run()

        assert all(made.report.failed and not made.offered for made in draft.scenes)
        assert draft.scenes[0].reasons
        draft.discard()

    def test_another_films_subtitle_fails_when_a_model_listens(self, tmp_path):
        draft = FilmJob(
            _request(tmp_path, _file(tmp_path)), _Tool(), stt=self._right()
        ).run()

        assert all(made.report.failed for made in draft.scenes)
        assert "wrong subtitle" in draft.scenes[0].reasons[0]
        draft.discard()

    def test_a_model_that_tells_no_times_still_makes_the_deck(self, tmp_path):
        ear = ScriptedEar(lambda _n, _l: untimed("Something is said here now."))

        draft = FilmJob(_request(tmp_path, _file(tmp_path)), _Tool(), stt=ear).run()

        assert len(draft.scenes) == 2
        draft.discard()

    def test_the_translation_failing_is_said_and_not_fatal(self, tmp_path):
        draft = FilmJob(
            _request(tmp_path, _file(tmp_path), MODEL), _Tool(), llm=_Llm(fails=True)
        ).run()

        assert len(draft.scenes) == 2
        assert any("no key" in remark for remark in draft.remarks)
        draft.discard()

    @pytest.mark.parametrize(("named", "title"), [(True, "At the door"), (False, "")])
    def test_a_text_model_names_the_scenes_unless_switched_off(
        self, tmp_path, named, title
    ):
        draft = FilmJob(
            _request(tmp_path, _file(tmp_path), named=named), _Tool(), llm=_Llm()
        ).run()

        assert [made.scene.title for made in draft.scenes] == [title, title]
        draft.discard()

    def test_naming_that_fails_is_said_and_the_scenes_keep_their_number(self, tmp_path):
        draft = FilmJob(
            _request(tmp_path, _file(tmp_path)), _Tool(), llm=_Llm(fails=True)
        ).run()

        assert len(draft.scenes) == 2
        assert any("No titles were written" in remark for remark in draft.remarks)
        draft.discard()

    def test_the_scenes_offered_get_their_questions_in_the_clips_own_time(
        self, tmp_path
    ):
        asked = []

        class _Writer:
            def write(self, scenes, on_done):
                asked.extend(scenes)
                on_done(len(scenes), len(scenes))
                return [Asked(talk=SceneTalk("Why?")) for _scene in scenes]

        def questions(film, _check):
            assert film == "A Film"
            return _Writer()

        draft = FilmJob(
            _request(tmp_path, _file(tmp_path)),
            _Tool(),
            llm=_Llm(),
            questions=questions,
        ).run()

        assert [made.asked.talk.asks for made in draft.scenes] == ["Why?", "Why?"]
        assert asked[1].title == "At the door"
        first, scene = asked[1].lines[0], draft.scenes[1].scene
        assert first.start == pytest.approx(scene.lines[0].start - scene.start)
        draft.discard()

    def test_a_scene_that_failed_costs_no_question_and_a_model_that_fails_is_said(
        self, tmp_path
    ):
        def fails(_film, _check):
            raise ProviderError("no key")

        silent = FilmJob(
            _request(tmp_path, _file(tmp_path)),
            _Tool(silent=True),
            questions=lambda _film, _check: None,
        ).run()
        draft = FilmJob(
            _request(tmp_path, _file(tmp_path)), _Tool(), questions=fails
        ).run()

        assert all(not made.asked.whole for made in silent.scenes)
        assert any("were not written (no key)" in remark for remark in draft.remarks)
        silent.discard()
        draft.discard()

    def test_the_still_of_the_scene_at_hand_is_told_and_one_may_have_none(
        self, tmp_path
    ):
        seen: list = []
        draft = FilmJob(
            _request(tmp_path, _file(tmp_path)), _Tool(), pictured=seen.append
        ).run()

        first, last = draft.scenes
        # As its clip is cut, and again as its sound is checked.
        assert seen == [first.still, first.still] and not last.still.exists()
        draft.discard()
        assert not first.still.exists()

    def test_sound_only_writes_mp3(self, tmp_path):
        tool = _Tool()

        draft = FilmJob(_request(tmp_path, _file(tmp_path), picture=None), tool).run()

        assert tool.picture is None and draft.scenes[0].clip.suffix == ".mp3"
        draft.discard()

    def test_a_sound_file_is_a_podcast(self, tmp_path):
        """No picture whatever was chosen, and the text model is told what it reads."""
        tool, llm = _Tool(), _Llm()
        request = _request(tmp_path, _file(tmp_path), MODEL)
        episode = FilmInfo(
            tmp_path / "Film.m4a", DURATION, tracks=(FilmTrack(1, "audio"),)
        )

        draft = FilmJob(replace(request, film=episode), tool, llm=llm).run()

        assert draft.request.talk and not request.talk
        assert tool.picture is None
        assert {made.clip.suffix for made in draft.scenes} == {".mp3"}
        assert all("Podcast episode: A Film" in asked for asked in llm.prompts)
        assert any("parts of the episode" in asked for asked in llm.prompts)
        assert len(llm.systems) >= 2, "the lines, and the titles"
        assert all("podcast" in told and "film" not in told for told in llm.systems)
        draft.discard()

    def test_a_podcast_is_cut_at_a_breath_and_a_film_waits_for_a_pause(self, tmp_path):
        """People who talk on, half a second between sentences: 40 lines, 140 seconds."""
        path = tmp_path / "Talk.srt"
        said = {(n * 3.5, n * 3.5 + 3): f"This is line {n}." for n in range(40)}
        path.write_text(_srt(spoken=said))
        request = _request(tmp_path, LineSource(FILE, path=path), compare=False)
        ends = {}
        for name, video in (("Film.mp4", 0), ("Film.m4a", -1)):
            film = FilmInfo(
                tmp_path / name, 145.0, video, tracks=(FilmTrack(1, "audio"),)
            )
            draft = FilmJob(replace(request, film=film), _Tool()).run()
            ends[name] = [round(made.scene.length) for made in draft.scenes]
            draft.discard()

        assert max(ends["Film.m4a"]) <= 45 < 80 < max(ends["Film.mp4"])

    def test_a_subtitle_with_nothing_said_stops_it(self, tmp_path):
        path = tmp_path / "Film.srt"
        path.write_text("1\n00:00:01,000 --> 00:00:02,000\n[wind]\n")

        with pytest.raises(ProviderError, match="No spoken line"):
            FilmJob(_request(tmp_path, LineSource(FILE, path=path)), _Tool()).run()


class TestStopping:
    def test_nothing_is_left_behind(self, tmp_path, monkeypatch):
        made: list[Path] = []
        import tempfile

        real = tempfile.mkdtemp

        def spy(**kwargs):
            made.append(Path(real(dir=tmp_path, **kwargs)))
            return str(made[-1])

        monkeypatch.setattr(tempfile, "mkdtemp", spy)
        ear = ScriptedEar(lambda _n, _l: said("Some words."))

        with pytest.raises(FilmCancelledError):
            FilmJob(
                _request(tmp_path, LineSource(MODEL)),
                _Tool(),
                stt=ear,
                cancelled=lambda: True,
            ).run()

        assert made and not made[0].exists()
