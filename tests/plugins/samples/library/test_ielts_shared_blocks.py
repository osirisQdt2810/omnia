"""The blocks every IELTS note type copies byte for byte, as IELTS Reading carries them.

Each shared block sits between ``/* <name>:begin */`` and ``/* <name>:end */``; every copy of a
block is the same, byte for byte (``IeltsSample.block`` fails when two differ). Reading is
where they are authored: the kit on every side with a script, the Exam
shell, the markup twin and the answer paper on both Exam sides, the audio player on the Exam
front, and the base, shell and paper styles. The player is exercised here on the page of the
Reading Exam front (whose own notes have no audio), so the copy every member takes is tested.
Every other member's copies are Reading's (:class:`TestEveryMemberCopiesTheBlocks`).
Skips without node.
"""

from __future__ import annotations

import json
import re

import pytest

from omnia.core.reviewer.answer_events import reports_quiz
from tests.plugins.samples.library.ielts_page import IeltsSample, run_page

_SAMPLE = IeltsSample("ielts-reading")
#: The smallest exam note: the page the shared blocks run on.
_EXAM = {
    "ID": "RX-90-1",
    "ExamCard": "20",
    "Paragraphs": "Kestrels nest on ledges.",
    "Questions": "## 1 | short | Answer the question.<br>Where do kestrels nest? {1}",
    "Answers": "(on) ledges",
}


def _front(template: str, fields: dict[str, str]) -> str:
    return _SAMPLE.side(template, False, fields)


#: An audio field's clips put on the page, and a player that records what it plays.
_PLAYER = """
var played = [], playing = null;
Node.prototype.play = function () { played.push(this.src); return playing; };
var box = make(qa, "div", {id: "avAud"});
var span = make(box, "span", {"data-aud": "exam"});
span.innerHTML = '<audio src="ielts-lx-01.mp3" preload="none"></audio>' +
  '<audio src="part1.mp3#t=101.2,114.8" preload="none"></audio>';
var A = window.IELTSAudio, player = document.getElementById("dynPlayer");
"""


class TestTheSharedAudioPlayer:
    """The ielts-audio block, as every IELTS card that plays audio carries it."""

    def test_clips_are_read_in_order_with_their_stretches(self):
        (state,) = run_page(
            _front("Exam", _EXAM), _PLAYER, 'out.push(A.clips("exam"));'
        )

        assert state == [
            {
                "file": "ielts-lx-01.mp3",
                "start": None,
                "end": None,
                "url": "ielts-lx-01.mp3",
            },
            {
                "file": "part1.mp3",
                "start": 101.2,
                "end": 114.8,
                "url": "part1.mp3#t=101.2,114.8",
            },
        ]

    def test_clips_play_one_after_another_after_a_wake_up_silence(self):
        (state,) = run_page(
            _front("Exam", _EXAM),
            _PLAYER,
            """
            var started = [], done = false;
            A.play(A.clips("exam"), {started: function (i) { started.push(i); },
                                     done: function () { done = true; }});
            var lead = played[0].slice(0, 22);
            player.onended();
            player.onended();
            player.currentTime = 114.8;
            player.ontimeupdate();
            out.push({lead: lead, played: played.slice(1), started: started, done: done});
            """,
        )

        assert state["lead"] == "data:audio/wav;base64,"
        assert state["played"] == ["ielts-lx-01.mp3", "part1.mp3#t=101.2,114.8"]
        assert state["started"] == [0, 1]
        assert state["done"]

    def test_soon_after_a_clip_no_silence_plays_first(self):
        (state,) = run_page(
            _front("Exam", _EXAM),
            _PLAYER,
            """
            var clips = A.clips("exam");
            A.play(clips, {});
            player.onended();
            player.onended();
            player.currentTime = 115;
            player.ontimeupdate();
            clock += 2000;
            played = [];
            A.play(clips, {});
            out.push(played);
            """,
        )

        assert state == ["ielts-lx-01.mp3"]

    def test_a_blocked_start_waits_for_a_tap_then_plays_from_the_first_clip(self):
        (state,) = run_page(
            _front("Exam", _EXAM),
            _PLAYER,
            """
            var button = make(qa, "button", {"data-aud": "exam"});
            playing = {then: function (ok, fail) { fail({name: "NotAllowedError"}); }};
            A.play(A.clips("exam"), {});
            var marked = button.classList.contains("avTap");
            playing = null;
            played = [];
            fire(document.body, "pointerdown");
            out.push({marked: marked, after: button.classList.contains("avTap"),
                      played: played});
            """,
        )

        assert state["marked"]
        assert not state["after"]
        assert state["played"][0].startswith("data:audio/wav")

    @pytest.mark.parametrize("how", ["stopped", "another clip"])
    def test_a_clip_let_go_while_it_loads_does_not_come_back(self, how):
        (state,) = run_page(
            _front("Exam", _EXAM),
            _PLAYER,
            f"var how = {json.dumps(how)};",
            """
            var refused = [];
            playing = {then: function (ok, fail) { refused.push(fail); }};
            var running = A.play(A.clips("exam"), {});
            player.onended();             // the silence: the first clip is asked for
            if (how === "stopped") running.stop();
            else player.onended();
            var before = played.length;
            refused[1]({name: "AbortError"});
            out.push([before, played.length, player.onerror === null]);
            """,
        )

        before, after, quiet = state
        assert after == before
        assert quiet is (how == "stopped")

    def test_a_clip_that_cannot_be_played_is_told_and_the_next_one_plays(self):
        (state,) = run_page(
            _front("Exam", _EXAM),
            _PLAYER,
            """
            var failed = [], done = false;
            A.play(A.clips("exam"), {failed: function (i, clip) { failed.push([i, clip.file]); },
                                     done: function () { done = true; }});
            player.onended();
            player.onerror(); player.onerror();
            var next = played.slice(1);
            player.onerror(); player.onerror();
            out.push([failed, next, done]);
            """,
        )

        failed, played, done = state
        assert played == [
            "ielts-lx-01.mp3",
            "/ielts-lx-01.mp3",
            "part1.mp3#t=101.2,114.8",
        ]
        assert failed == [[0, "ielts-lx-01.mp3"], [1, "part1.mp3"]] and done

    def test_once_leaves_replay_doing_nothing_and_replay_with_runs_again(self):
        (state,) = run_page(
            _front("Exam", _EXAM),
            _PLAYER,
            """
            var runs = 0;
            A.replayWith(function () { runs += 1; });
            window.omniaReplay();
            window.omniaReplay();
            clock += 1000;
            window.omniaReplay();
            A.once();
            window.omniaReplay();
            out.push(runs);
            """,
        )

        assert state == 2

    @pytest.mark.parametrize(
        ("files", "shown"),
        [
            (["ielts-private-b01-t1.mp3"], False),
            (["ielts-private-b01-t1.mp3", "ielts-3f2a9c0d1e7b.mp3"], True),
        ],
    )
    def test_the_ai_voice_chip_shows_when_a_clip_was_made_by_a_speech_engine(
        self, files, shown
    ):
        clips = [{"file": f} for f in files]
        (state,) = run_page(
            _front("Exam", _EXAM),
            f"""
            var chip = make(qa, "span", {{class: "ie-chip ie-ai ie-hide"}});
            window.IELTSAudio.aiVoice(chip, {json.dumps(clips)});
            out.push(!chip.classList.contains("ie-hide"));
            """,
        )

        assert state is shown


class TestTheSharedBlocks:
    """The blocks every IELTS note type copies byte for byte, as this sample carries them."""

    @pytest.mark.parametrize(
        ("name", "sides"),
        [
            ("ielts-kit", 5),
            ("ielts-shell", 2),
            ("ielts-markup", 2),
            ("ielts-paper", 2),
            ("ielts-audio", 1),
            ("ielts-base-css", 1),
            ("ielts-shell-css", 1),
            ("ielts-paper-css", 1),
        ],
    )
    def test_each_block_is_the_same_wherever_it_is(self, name, sides):
        assert _SAMPLE.block(name)
        assert len(_SAMPLE.copies(name)) == sides

    def test_no_script_holds_a_field_reference(self):
        # Anki fills in {{Field}} anywhere, a script's comments included.
        for side, source in _SAMPLE.sides().items():
            for body in re.findall(r"<script\b[^>]*>(.*?)</script>", source, re.S):
                assert "{{" not in body, side

    @pytest.mark.parametrize(
        ("template", "reports"),
        [("Main idea", False), ("True or False", False), ("Exam", True)],
    )
    def test_only_the_exam_reports_a_score_of_its_own(self, template, reports):
        front, back = _SAMPLE.templates[template]

        assert reports_quiz(front + back) is reports


#: The other members and how many of their sides (the stylesheet is one) carry each block:
#: Listening plays audio on its two lesson fronts (their backs are the fronts again) and on
#: both Exam sides, where it reads a question paper;
#: Writing's eight lesson fronts play the teacher's opening; Speaking plays audio on every side
#: it has; neither reads a question paper.
_MEMBERS = {
    "ielts-listening": {
        "ielts-kit": 4,
        "ielts-shell": 2,
        "ielts-markup": 2,
        "ielts-paper": 2,
        "ielts-audio": 4,
        "ielts-base-css": 1,
        "ielts-shell-css": 1,
        "ielts-paper-css": 1,
    },
    "ielts-writing": {
        "ielts-kit": 10,
        "ielts-shell": 2,
        "ielts-audio": 8,
        "ielts-base-css": 1,
        "ielts-shell-css": 1,
    },
    "ielts-speaking": {
        "ielts-kit": 11,
        "ielts-shell": 2,
        "ielts-audio": 11,
        "ielts-base-css": 1,
        "ielts-shell-css": 1,
    },
}


class TestEveryMemberCopiesTheBlocks:
    """A member's copy of a shared block is Reading's, byte for byte."""

    @pytest.mark.parametrize(
        ("member", "name", "sides"),
        [
            (member, name, sides)
            for member, blocks in _MEMBERS.items()
            for name, sides in blocks.items()
        ],
    )
    def test_each_block_is_readings_wherever_it_is(self, member, name, sides):
        sample = IeltsSample(member)

        assert sample.block(name) == _SAMPLE.block(name)
        assert len(sample.copies(name)) == sides

    @pytest.mark.parametrize("member", sorted(_MEMBERS))
    def test_the_kit_comes_first_on_every_side_with_a_script(self, member):
        sample = IeltsSample(member)

        for side, source in sample.sides().items():
            if side == "css" or "{{FrontSide}}" in source:
                continue  # the front again, kit included
            scripts = [
                body.strip()
                for body in re.findall(r"<script\b[^>]*>(.*?)</script>", source, re.S)
                if "var CFG" not in body
            ]
            assert scripts[0].startswith("/* ielts-kit:begin */"), side
