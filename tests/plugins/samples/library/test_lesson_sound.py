"""How a recording made of clips sounds (``docs/samples/shared/lesson/sound.js``), run in node.

Where a lesson's people are (its ``scene::`` tag, else its words), whose voice is on the phone, the
silence and the ring made on the page, and that a clip is dressed only where the page can do it and
plays as it is when anything fails. How the dressed voice sounds is measured in a real Anki, not here.
Skips without node.
"""

from __future__ import annotations

import json

import pytest

from tests.plugins.samples.library.ielts_page import (
    IeltsSample,
    run_page,
)

_BLOCK = IeltsSample("ielts-listening").block("lesson-sound")
#: A page that can dress a clip: its fetch, decoder and renderer are stand-ins that only count.
_ABLE = """
pycmd = function () {};
var asked = [], broken = {};
fetch = function (file) {
  asked.push(file);
  return Promise.resolve({ok: !broken[file], arrayBuffer: function () { return Promise.resolve(file); }});
};
function Param() { this.value = 0; }
function Piece() { this.frequency = new Param(); this.Q = new Param(); this.gain = new Param(); }
Piece.prototype = {connect: function () {}, start: function () {}};
function Sound(n) { this.length = n; this.data = new Float32Array(n).fill(0.25); }
Sound.prototype.getChannelData = function () { return this.data; };
window.OfflineAudioContext = function () {};
window.OfflineAudioContext.prototype = {
  decodeAudioData: function () { return Promise.resolve(new Sound(2400)); },
  createBuffer: function (_, n) { return new Sound(n); },
  startRendering: function () { return Promise.resolve(new Sound(2400)); },
};
["BufferSource", "BiquadFilter", "WaveShaper", "Convolver", "Gain"].forEach(function (name) {
  window.OfflineAudioContext.prototype["create" + name] = function () { return new Piece(); };
});
window.Blob = Blob;
var made = 0;
window.URL = {createObjectURL: function () { made += 1; return "blob:" + made; }, revokeObjectURL: function () {}};
"""


def _scene(tags: str, words: str = "", part: str = "") -> dict:
    (scene,) = run_page(
        _BLOCK,
        f"out.push(window.LessonSound.scene({json.dumps(tags)}, {json.dumps(words)}, "
        f"{json.dumps(part)}));",
    )
    return scene


class TestWhereThePeopleAre:
    @pytest.mark.parametrize(
        ("words", "part", "kind"),
        [
            ("A man phones a leisure centre.", "1", "phone"),
            ("A woman books a kayak tour. B = Caller", "1", "phone"),
            ("A woman joins the local library.", "1", ""),
            ("A guide shows visitors around.", "2", "tour"),
            ("On local radio, a guide talks about a tour.", "2", "radio"),
            ("A manager welcomes volunteers.", "2", "room"),
            ("Two students plan a talk.", "3", "room"),
            ("Why we forget.", "4", "lecture"),
            ("Three students plan a project on phone use and sleep.", "3", "room"),
            ("Two students phone each other's friends for a survey.", "3", "room"),
            ("A man asks in a shop about a new phone.", "1", ""),
            ("A man books a table over the phone.", "", "phone"),
            ("A psychology lecturer explains forgetting.", "", "lecture"),
        ],
    )
    def test_its_words_tell_when_no_tag_does(self, words, part, kind):
        assert _scene("band::7.5", words, part)["kind"] == kind

    @pytest.mark.parametrize(
        ("tag", "scene"),
        [
            ("scene::lecture", {"kind": "lecture", "far": "", "rings": True}),
            ("a::b Scene::Phone::B", {"kind": "phone", "far": "B", "rings": True}),
            ("scene::phone::quiet", {"kind": "phone", "far": "", "rings": False}),
            ("scene::none", {"kind": "none", "far": "", "rings": True}),
        ],
    )
    def test_the_tag_wins(self, tag, scene):
        assert _scene(tag, "A man phones a leisure centre.", "1") == scene

    def test_on_the_phone_only_the_far_speaker_sounds_so_and_a_room_is_everybodys(self):
        (state,) = run_page(
            _BLOCK,
            """
            var S = window.LessonSound;
            function of(tag, letter) { return S.of(S.scene(tag, "", ""), letter, "A"); }
            out.push([of("scene::phone", "A"), of("scene::phone", "B"), of("scene::phone::b", "B"),
                      of("scene::tour", "A"), of("scene::tour", "B"), of("scene::radio", "A")]);
            """,
        )

        assert state == ["phone", "", "phone", "tour", "tour", ""]


class TestWhatIsMadeOnThePage:
    def test_the_silence_is_silent_and_a_ring_is_soft_and_starts_and_ends_in_silence(
        self,
    ):
        (state,) = run_page(
            _BLOCK,
            """
            function bytes(clip) {
              return Array.from(atob(clip.url.split(",")[1])).slice(44).map(function (c) {
                return c.charCodeAt(0) - 128;
              });
            }
            var S = window.LessonSound, ring = bytes(S.ring("UK"));
            out.push({quiet: bytes(S.silence(2.5)).every(function (v) { return v === 0; }),
                      long: bytes(S.silence(2.5)).length / 8000, uk: ring.length / 8000,
                      us: bytes(S.ring("US")).length / 8000, loudest: Math.max.apply(null, ring),
                      edges: [ring[0], ring[ring.length - 1]]});
            """,
        )

        assert state["quiet"] and state["long"] == 2.5
        assert (state["uk"], state["us"]) == (1.6, 2.1)
        assert 5 < state["loudest"] < 20 and state["edges"] == [0, 0]


class TestDressing:
    def _dressed(self, setup: str) -> dict:
        (state,) = run_page(
            _BLOCK,
            setup,
            """
            var clips = ["a.mp3", "b.mp3", "c.mp3"].map(function (f) { return {file: f, url: f}; });
            window.LessonSound.dress([{clip: clips[0], how: "phone"}, {clip: clips[1], how: ""},
                                      {clip: clips[2], how: "tour"}]);
            """,
            "require('timers').setTimeout(function () {"
            " out.push({urls: clips.map(function (c) { return c.url; }),"
            " asked: typeof asked === 'undefined' ? [] : asked});"
            " process.stdout.write(JSON.stringify(out)); process.exit(0); }, 60);"
            " console.log = function () {};",
        )
        return state

    def test_each_clip_that_needs_it_gets_its_sound_and_the_others_are_left(self):
        assert self._dressed(_ABLE) == {
            "urls": ["blob:1", "b.mp3", "blob:2"],
            "asked": ["a.mp3", "c.mp3"],
        }

    def test_a_dressed_clip_is_as_loud_as_it_was(self):
        # The stand-in renderer gives back a tenth of the sound: the file must not be one.
        quieter = "return Promise.resolve(new Sound(2400));"
        assert quieter in _ABLE
        able = _ABLE.replace(
            "startRendering: function () { " + quieter,
            "startRendering: function () { var s = new Sound(2400); s.data.fill(0.025);"
            " return Promise.resolve(s);",
        )
        keep = """
        var kept = [];
        window.Blob = function (parts) { kept.push(parts[0]); };
        """
        (loudest,) = run_page(
            _BLOCK,
            able,
            keep,
            """
            window.LessonSound.dress([{clip: {file: "a.mp3", url: "a.mp3"}, how: "phone"}]);
            require('timers').setTimeout(function () {
              process.stdout.write(JSON.stringify([kept[0].getInt16(44 + 2000, true) / 32767]));
              process.exit(0);
            }, 60);
            console.log = function () {};
            """,
        )

        assert loudest == pytest.approx(0.25, abs=0.005)

    def test_a_clip_that_cannot_be_read_plays_as_it_is_and_the_next_is_still_dressed(
        self,
    ):
        state = self._dressed(_ABLE + 'broken["a.mp3"] = true;')

        assert state["urls"] == ["a.mp3", "b.mp3", "blob:1"]

    @pytest.mark.parametrize(
        "missing", ["pycmd = undefined;", "window.OfflineAudioContext = undefined;"]
    )
    def test_where_the_page_cannot_nothing_is_touched(self, missing):
        assert self._dressed(_ABLE + missing) == {
            "urls": ["a.mp3", "b.mp3", "c.mp3"],
            "asked": [],
        }
