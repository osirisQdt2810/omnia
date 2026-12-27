"""IELTS Listening's Smart Notes tool, ``dialogue-audio``, and the rows that make the audio.

The tool ships inside the sample (its ``## Tools`` section), so it is compiled here with Smart
Notes' own loader, as an install compiles it. It restates the exam markup's Script line rule (a
user tool imports only Smart Notes' tool surface): the golden corpus the Python reference and the
cards' JavaScript are held to holds it to the same reading. Its accents rotate as the cards name
them, which the cards' own script is asked in node (skipped without node).
"""

from __future__ import annotations

import json
import logging
import sys
from typing import ClassVar

import pytest

from omnia.core.intelligence.providers.tts.edge.more_voices import MORE_VOICES
from omnia.plugins.samples.library.catalog import SampleCatalog
from tests.conftest import REPO_ROOT
from tests.plugins.samples.library.ielts_page import (
    LESSON_PAGE,
    IeltsSample,
    run_page,
)
from tests.plugins.samples.sample.ielts.exam_markup.corpus import Corpus

_SLUG = "dialogue-audio"
#: The fields a Script's modes read. Demo text, never shipped.
_FIELDS = {
    "Accent": "AU",
    "Script": (
        "A(f): The beginners' class is on Mondays, isn't it? || "
        "B(m): It was, but it's moved. It's on <i>Thursdays</i> now, at half past six."
    ),
    "Echo": "It's on Thursdays now, at half past six.",
    "Gap": "Day of the class: ___",
}
#: A lesson note's ideas. Demo text, never shipped.
_IDEAS = "<br>".join(
    [
        "~ B(m): Bankside Sports Centre, hello.",
        "## Day | Day: ___ evenings",
        "answer: Thursday",
        "also: Thursdays",
        "A(f): The class is on Mondays, isn't it?",
        "B(m): It's moved. It's on <i>[[Thursdays]]</i> now.",
        "~ A(f): Thursday suits me.",
        "say: It's on Thursdays now.",
        "trap: Monday was the old day.",
        "## Cost | Cost: £___",
        "answer: 45",
        "A(f): [[Forty-five]] pounds, then?",
        "B(m): That's right.",
        "say: So it is forty-five pounds.",
        "vi: Bốn mươi lăm bảng.",
    ]
)
#: The script cases the tool refuses as the reference does: a line it cannot voice. The others
#: (markers, a question marked twice, a speaker changing sex) are for the content check, and a
#: blank part is no line at all, as on the cards (whose clip for a line is its place).
_UNSPEAKABLE = ("a script line opens with its speaker and sex", "the line has no words")


def _unspeakable(case: dict) -> bool:
    """A corpus case whose error is a line, not blank, that cannot be voiced."""
    error = case.get("error", {})
    if not error.get("message", "").startswith(_UNSPEAKABLE):
        return False
    return bool(Corpus.text(case).split("||")[error["line"] - 1].strip())


@pytest.fixture(scope="module")
def sample():
    return SampleCatalog(REPO_ROOT / "docs" / "samples").get("ielts-listening")


@pytest.fixture(scope="module")
def compiled(sample, tmp_path_factory):
    """The tool's class and its module, compiled by Smart Notes' own loader."""
    from omnia.plugins.intelligence.smart_notes.toolbox.user.loader import (
        UserToolLoader,
    )
    from omnia.plugins.intelligence.smart_notes.toolbox.user.source import (
        UserToolSource,
    )
    from omnia.plugins.intelligence.smart_notes.toolbox.user.store import (
        UserToolStore,
    )

    loader = UserToolLoader(UserToolStore(tmp_path_factory.mktemp("tools")))
    tool = loader.compile_tool(UserToolSource.parse(_SLUG, sample.tools[_SLUG]))
    return tool, sys.modules[tool.__module__]


@pytest.fixture
def registered(compiled):
    """The tool registered under its name for the test (the rules look it up there)."""
    from omnia.plugins.intelligence.smart_notes.engine.tools import (
        register_tool,
        unregister_tool,
    )

    tool, _module = compiled
    register_tool(tool.name)(tool)
    yield tool
    unregister_tool(tool.name)


class _Speech:
    """A TTS provider that records what it is asked to say."""

    audio_ext = "mp3"

    def __init__(self) -> None:
        self.said: list[tuple[str, str]] = []

    def synthesize(self, text, *, lang=None, voice=None, speed=1.0):
        self.said.append((voice, text))
        return f"{voice}|{text}".encode()


class _Providers:
    def __init__(self, speech: _Speech) -> None:
        self.speech = speech
        self.asked: list[str] = []

    def tts(self, *, provider="", voice="", model="", mode=""):
        self.asked.append(provider)
        return self.speech


def _run(tool, params, fields, media):
    from omnia.plugins.intelligence.smart_notes.engine.tools import (
        ToolContext,
        ToolRequest,
    )

    speech = _Speech()
    ctx = ToolContext(
        providers=_Providers(speech),
        detector=None,
        logger=logging.getLogger("test"),
        media_dir=lambda: str(media),
    )
    outcome = tool().run(
        ToolRequest(
            rule=None, fields=fields, params=tool.parse_params(params), note_id=7
        ),
        ctx,
    )
    return outcome, speech


def _gates(rules, fields) -> tuple[list[str], list[str]]:
    """``(made, held)``: the rows a run sends to their tools on a note holding ``fields``, and
    the rows it reports blocked. Each tool "makes" a clip, so later rows see their sources.
    """
    from omnia.plugins.intelligence.smart_notes.engine.generators import (
        GenerationResult,
    )
    from omnia.plugins.intelligence.smart_notes.engine.note_run import NoteRun
    from omnia.plugins.intelligence.smart_notes.engine.tools.pipeline import (
        PipelineResult,
    )

    run = NoteRun(list(rules), dict(fields))
    made: list[str] = []
    while not run.done:
        level = run.next_dispatch()
        made += [rule.target_field for rule in level]
        clip = PipelineResult(GenerationResult("text", text="<audio>"), ())
        run.commit([clip for _rule in level])
    _results, blocked, failed = run.finish()
    assert failed == []
    return made, [item.target_field for item in blocked]


class TestTheToolCompiles:
    def test_with_smart_notes_own_loader(self, compiled):
        tool, _module = compiled

        assert tool.name == "user:dialogue-audio"
        assert not tool.uses_provider


class TestItReadsTheScriptAsTheReferenceDoes:
    @pytest.mark.parametrize(
        "case", [c for c in Corpus("script").params() if "parsed" in c.values[0]]
    )
    def test_each_script_reads_the_same_lines(self, compiled, case):
        _tool, module = compiled

        lines = module.DialogueScript.lines(Corpus.text(case))

        assert [(line.speaker, line.sex, line.text) for line in lines] == [
            (line["speaker"], line["sex"], line["text"])
            for line in case["parsed"]["lines"]
        ]

    @pytest.mark.parametrize(
        "case", [c for c in Corpus("script").params() if _unspeakable(c.values[0])]
    )
    def test_a_line_it_cannot_voice_is_refused(self, compiled, case):
        from omnia.plugins.intelligence.smart_notes.engine.tools import ToolError

        _tool, module = compiled

        with pytest.raises(ToolError, match=f"line {case['error']['line']}"):
            module.DialogueScript.lines(Corpus.text(case))

    def test_a_blank_part_is_no_line_as_on_the_cards(self, compiled):
        _tool, module = compiled
        script = "A(f): Hi. || || B(m): Hello. ||"
        block = IeltsSample("ielts-listening").block("ielts-listening")
        kit = IeltsSample("ielts-listening").block("ielts-kit")

        (card,) = run_page(
            kit,
            block,
            f"out.push(window.IELTSListening.lines({json.dumps(script)}).map("
            "function (l) { return l.text; }));",
        )
        lines = module.DialogueScript.lines(script)

        assert [line.text for line in lines] == card == ["Hi.", "Hello."]


class TestTheVoices:
    def test_each_speaker_by_sex_in_the_slots_accent(self, compiled):
        tool, _module = compiled

        speech = {
            slot: tool.speech(
                {"mode": "lines", "source_field": "Script", "accent_slot": slot},
                _FIELDS,
            )
            for slot in (1, 2, 3)
        }

        # AU, then the next accents: Audio 2 is US, Audio 3 CA. [Qn] and tags never spoken.
        assert [voice for voice, _text in speech[1]] == [
            "en-AU-NatashaNeural",
            "en-AU-WilliamMultilingualNeural",
        ]
        assert [voice for voice, _text in speech[2]] == [
            "en-US-AvaNeural",
            "en-US-AndrewNeural",
        ]
        assert [voice for voice, _text in speech[3]] == [
            "en-CA-ClaraNeural",
            "en-CA-LiamNeural",
        ]
        assert speech[1][1][1] == (
            "It was, but it's moved. It's on Thursdays now, at half past six."
        )

    def test_a_second_speaker_of_the_same_sex_takes_the_next_accent(self, compiled):
        tool, _module = compiled
        fields = {
            "Accent": "NZ",
            "Script": "A(f): Shall we start? || B(m): Yes. || C(f): Fine by [Q3]me.",
        }

        speech = tool.speech({"mode": "lines", "source_field": "Script"}, fields)

        assert speech == [
            ("en-NZ-MollyNeural", "Shall we start?"),
            ("en-NZ-MitchellNeural", "Yes."),
            ("en-GB-HollieNeural", "Fine by me."),
        ]

    def test_the_echo_is_said_by_the_speaker_of_its_line(self, compiled):
        tool, _module = compiled

        speech = tool.speech({"mode": "line", "source_field": "Echo"}, _FIELDS)

        assert speech == [
            (
                "en-AU-WilliamMultilingualNeural",
                "It's on Thursdays now, at half past six.",
            )
        ]

    def test_labelled_parts_are_the_examiners_without_their_labels(self, compiled):
        tool, _module = compiled
        fields = {
            "FollowUps": (
                "P1: Where do you live? || "
                "P2: Describe a park you like · where it is · why you go there || "
                "P3: Should cities have more parks?"
            )
        }

        speech = tool.speech({"mode": "labelled", "source_field": "FollowUps"}, fields)

        assert speech == [
            ("en-GB-HollieNeural", "Where do you live?"),
            (
                "en-GB-HollieNeural",
                "Describe a park you like. where it is. why you go there",
            ),
            ("en-GB-HollieNeural", "Should cities have more parks?"),
        ]

    def test_an_exams_examiner_may_have_another_voice(self, compiled):
        tool, _module = compiled

        speech = tool.speech(
            {"mode": "labelled", "source_field": "FollowUps", "examiner": "bf_emma"},
            {"FollowUps": "P1: Where do you live?"},
        )

        assert speech == [("bf_emma", "Where do you live?")]

    def test_its_accents_rotate_as_the_cards_name_them(self, compiled):
        _tool, module = compiled
        block = IeltsSample("ielts-listening").block("ielts-listening")

        (named,) = run_page(
            block,
            "out.push(['UK', 'AU', 'US', 'CA', 'NZ'].map(window.IELTSListening.accents));",
        )

        assert named == [
            [module.VoiceCast(accent, slot).accent for slot in (1, 2, 3)]
            for accent in module.ACCENTS
        ]


class TestALesson:
    """The modes that voice an Ideas field."""

    _PARAMS: ClassVar[dict] = {"source_field": "Ideas", "accent_slot": 1}

    def _speech(self, compiled, mode, ideas=_IDEAS, accent="AU", **fields):
        tool, _module = compiled
        return tool.speech(
            {**self._PARAMS, "mode": mode},
            {"Accent": accent, "Ideas": ideas, **fields},
        )

    def test_every_line_from_the_first_to_the_last_without_the_marks(self, compiled):
        # The lines that lead from one idea to the next are part of the conversation.
        assert self._speech(compiled, "lesson") == [
            ("en-AU-WilliamMultilingualNeural", "Bankside Sports Centre, hello."),
            ("en-AU-NatashaNeural", "The class is on Mondays, isn't it?"),
            ("en-AU-WilliamMultilingualNeural", "It's moved. It's on Thursdays now."),
            ("en-AU-NatashaNeural", "Thursday suits me."),
            ("en-AU-NatashaNeural", "Forty-five pounds, then?"),
            ("en-AU-WilliamMultilingualNeural", "That's right."),
        ]

    def test_each_sentence_by_the_speaker_of_its_line(self, compiled):
        # The first is in the staff's line; the second in none, so the line with the answer.
        # The narrator says first what to do with them.
        narrator, *sentences = self._speech(compiled, "sentences")

        assert narrator[0] == "en-IE-EmilyNeural"
        assert narrator[1].startswith("Listen to the recording. After each part")
        assert sentences == [
            ("en-AU-WilliamMultilingualNeural", "It's on Thursdays now."),
            ("en-AU-NatashaNeural", "So it is forty-five pounds."),
        ]

    def test_the_narrator_is_nobody_of_the_cast_and_every_voice_is_offered(
        self, compiled
    ):
        # A voice Edge no longer lists is served as another one: two roles would then be one.
        _tool, module = compiled
        cast = [voice for pair in module.VOICES.values() for voice in pair.values()]
        roles = [module.NARRATOR, module.EXAMINER, *cast]

        assert module.NARRATOR not in cast and len(set(cast)) == len(cast)
        assert set(roles) <= {voice.voice for voice in MORE_VOICES}

    def test_the_narrator_opens_it_with_the_situation_and_the_task(self, compiled):
        scene = {
            "Context": "A woman phones a sports centre.",
            "Task": "Complete the form. Write ONE WORD AND/OR A NUMBER for each answer.",
        }
        own = (
            "narrator: You will hear a woman.<br>narrator: Complete the form.<br>"
            + _IDEAS
        )

        from_fields = self._speech(compiled, "lesson", **scene)
        written = self._speech(compiled, "lesson", own, **scene)

        # A voice of nobody in the talk; capitals are read as words, not letter by letter.
        assert from_fields[:3] == [
            ("en-IE-EmilyNeural", "A woman phones a sports centre."),
            (
                "en-IE-EmilyNeural",
                "Complete the form. Write one word and or a number for each answer.",
            ),
            ("en-AU-WilliamMultilingualNeural", "Bankside Sports Centre, hello."),
        ]
        assert [text for _voice, text in written[:2]] == [
            "You will hear a woman.",
            "Complete the form.",
        ]
        assert written[2:] == from_fields[2:]

    def test_only_the_task_has_its_capitals_read_as_words(self, compiled):
        ideas = (
            "narrator: You will hear a manager of a US company.<br>"
            "narrator: Write ONE WORD ONLY for each answer.<br>" + _IDEAS
        )
        alone = "narrator: You will hear a manager of a US company.<br>" + _IDEAS

        assert [
            text for _voice, text in self._speech(compiled, "lesson", ideas)[:2]
        ] == [
            "You will hear a manager of a US company.",
            "Write one word only for each answer.",
        ]
        assert self._speech(compiled, "lesson", alone)[0][1].endswith("a US company.")

    def test_a_linking_line_never_changes_a_speakers_voice(self, compiled):
        # B and C are of one sex: cast by the lines that ask, as before the links were voiced, so
        # the clips a note already has keep their names.
        ideas = (
            "~ C(m): Hi.<br>## Day<br>answer: Monday<br>B(m): On [[Monday]].<br>"
            "~ (the door opens)<br>C(m): Fine."
        )

        assert self._speech(compiled, "lesson", ideas, "UK") == [
            ("en-AU-WilliamMultilingualNeural", "Hi."),
            ("en-GB-OliverNeural", "On Monday."),
            ("en-AU-WilliamMultilingualNeural", "Fine."),
        ]

    def test_an_exams_narrator_opens_its_script(self, compiled):
        tool, _module = compiled
        script = "N(f): You will hear a man. || A(f): Hello. || B(m): Hi, [Q1]Ann."

        speech = tool.speech(
            {"mode": "lines", "source_field": "Script"},
            {"Accent": "UK", "Script": script},
        )

        assert speech == [
            ("en-IE-EmilyNeural", "You will hear a man."),
            ("en-GB-HollieNeural", "Hello."),
            ("en-GB-OliverNeural", "Hi, Ann."),
        ]

    def test_the_words_and_voice_of_a_script_line_make_the_same_file(
        self, compiled, tmp_path
    ):
        # A lesson built from clip notes finds the audio it already has.
        tool, _module = compiled
        script = {
            "Accent": "AU",
            "Script": "A(f): Hello there. || B(m): Hi, on Monday.",
        }
        ideas = (
            "## Day<br>answer: Monday<br>A(f): Hello there.<br>B(m): Hi, on [[Monday]]."
        )

        lines, _said = _run(tool, {"mode": "lines"}, script, tmp_path)
        lesson, unsaid = _run(
            tool,
            {**self._PARAMS, "mode": "lesson"},
            {"Accent": "AU", "Ideas": ideas},
            tmp_path,
        )

        assert lesson.result.text == lines.result.text and unsaid.said == []

    def test_the_card_plays_as_many_clips_as_the_tool_makes(self, compiled):
        scene = {"Context": "A woman phones.", "Task": "Complete the form."}
        fields = {"Ideas": _IDEAS, **scene}
        for field, mode in (("Audio", "lesson"), ("Echo audio", "sentences")):
            count = len(self._speech(compiled, mode, **scene))
            fields[field] = "".join(
                f'<audio src="{n}.mp3"></audio>' for n in range(count)
            )
        (state,) = run_page(
            LESSON_PAGE,
            IeltsSample("ielts-listening").side("Dictation", False, fields),
            """
            var read = window.LessonRecording.read();
            var sound = window.LessonRecording.sound("a1", "", read);
            var says = window.LessonRecording.sentences("a1", "", read.ideas);
            out.push([sound.whole, sound.opening.length, sound.problem, !!says.task,
                      says.clips.length, says.problem]);
            """,
        )

        assert state == [True, 2, "", True, 2, ""]

    def test_a_line_with_no_speaker_is_refused(self, compiled):
        from omnia.plugins.intelligence.smart_notes.engine.tools import ToolError

        with pytest.raises(ToolError, match="Idea 2"):
            self._speech(compiled, "lesson", _IDEAS.replace("A(f): [[Forty", "[[Forty"))


class TestARun:
    def test_it_writes_one_clip_per_line_once_and_returns_their_audio_tags(
        self, compiled, tmp_path
    ):
        from omnia.plugins.intelligence.smart_notes.engine.tools import Produced

        tool, _module = compiled
        params = {"mode": "lines", "source_field": "Script", "when_field": "Gap"}

        outcome, speech = _run(tool, params, _FIELDS, tmp_path)
        again, unsaid = _run(tool, params, _FIELDS, tmp_path)

        assert isinstance(outcome, Produced)
        names = sorted(p.name for p in tmp_path.iterdir())
        assert len(names) == 2
        assert all(
            n.startswith("ielts-") and len(n) == len("ielts-") + 12 + 4 for n in names
        )
        assert outcome.result.text.count("<audio ") == 2
        assert outcome.result.text.startswith('<audio src="ielts-')
        assert len(speech.said) == 2
        # The same words in the same voice: the files are reused, nothing is said again.
        assert again.result.text == outcome.result.text
        assert unsaid.said == []

    def test_a_note_that_leaves_the_when_field_blank_is_not_its_row(
        self, compiled, tmp_path
    ):
        from omnia.plugins.intelligence.smart_notes.engine.tools import NotApplicable

        tool, _module = compiled
        params = {"mode": "lines", "source_field": "Script", "when_field": "ExamCard"}

        outcome, speech = _run(tool, params, _FIELDS, tmp_path)

        assert isinstance(outcome, NotApplicable)
        assert speech.said == [] and list(tmp_path.iterdir()) == []

    def test_a_script_line_with_no_speaker_fails_the_field(self, compiled, tmp_path):
        from omnia.plugins.intelligence.smart_notes.engine.tools import ToolError

        tool, _module = compiled
        fields = {**_FIELDS, "Script": "A(f): Hello. || Goodbye."}

        with pytest.raises(ToolError, match="line 2"):
            _run(tool, {"mode": "lines", "source_field": "Script"}, fields, tmp_path)

    @pytest.mark.parametrize(
        ("params", "fields"),
        [
            ({"mode": "lines"}, ["Script", "Accent"]),
            ({"mode": "lines", "when_field": "Gap"}, ["Script", "Accent", "Gap"]),
            (
                {"mode": "lesson", "source_field": "Ideas"},
                ["Ideas", "Accent", "Context", "Task"],
            ),
            ({"mode": "sentences", "source_field": "Ideas"}, ["Ideas", "Accent"]),
            ({"mode": "line", "source_field": "Echo"}, ["Echo", "Accent", "Script"]),
            (
                {
                    "mode": "labelled",
                    "source_field": "FollowUps",
                    "when_field": "ExamCard",
                },
                ["FollowUps", "ExamCard"],
            ),
        ],
    )
    def test_it_names_every_field_it_reads(self, compiled, params, fields):
        tool, _module = compiled

        assert tool.referenced_fields(params) == fields


class TestTheRows:
    """The sample's Smart Notes entry: parsed with Smart Notes' own model (ADR-027)."""

    @pytest.fixture
    def rules(self, sample, registered):
        from omnia.plugins.intelligence.smart_notes.config import (
            SmartNotesNoteTypeConfig,
        )
        from omnia.plugins.intelligence.smart_notes.engine.rules import (
            compile_field_rule,
        )

        config = SmartNotesNoteTypeConfig.parse_obj(sample.smart_notes_entry)
        assert config.note_type == "IELTS Listening"
        return {
            rule.target_field: rule
            for rule in (
                compile_field_rule(f, config.base_field) for f in config.fields
            )
        }

    def test_each_audio_field_is_made_by_the_tool(self, sample):
        rows = {row["field"]: row for row in sample.smart_notes_entry["fields"]}

        made = {
            field: (
                row["tools"][0]["params"]["mode"],
                row["tools"][0]["params"]["accent_slot"],
            )
            for field, row in rows.items()
        }
        assert made == {
            "Audio": ("lesson", 1),
            "Audio 2": ("lesson", 2),
            "Audio 3": ("lesson", 3),
            "Echo audio": ("sentences", 1),
            "Exam audio": ("lines", 1),
        }
        assert all(
            r["tools"][0]["tool"] == "user:dialogue-audio" for r in rows.values()
        )
        assert not any(r["overwrite"] for r in rows.values())

    def test_no_rule_names_a_missing_field(self, sample, rules):
        from omnia.plugins.intelligence.smart_notes.engine.rules import (
            rule_prerequisites,
        )

        fields = set(sample.note_type.fields)
        for rule in rules.values():
            named = {rule.target_field, *(n for n, _k in rule_prerequisites(rule))}
            assert named <= fields, rule.target_field

    def test_lesson_rows_wait_for_the_ideas_and_the_exam_row_for_examcard(self, rules):
        from omnia.plugins.intelligence.smart_notes.engine.rules import (
            blocking_prerequisites,
        )

        blocks = {
            field: sorted(blocking_prerequisites(rule)) for field, rule in rules.items()
        }

        # A note without an Accent still gets its audio (in UK voices).
        assert blocks == {
            "Audio": ["Ideas"],
            "Audio 2": ["Ideas"],
            "Audio 3": ["Ideas"],
            "Echo audio": ["Ideas"],
            "Exam audio": ["ExamCard", "Script"],
        }

    def test_each_audio_row_is_meant_for_its_kind_of_note(self, sample):
        rows = {row["field"]: row for row in sample.smart_notes_entry["fields"]}

        # The marker each kind's cards are made from.
        assert {field: row.get("applies_when") for field, row in rows.items()} == {
            "Audio": "Ideas",
            "Audio 2": "Ideas",
            "Audio 3": "Ideas",
            "Echo audio": "Ideas",
            "Exam audio": "ExamCard",
        }

    @pytest.mark.parametrize(
        ("kind", "made"),
        [
            ("lesson", ["Audio", "Audio 2", "Audio 3", "Echo audio"]),
            ("exam", ["Exam audio"]),
        ],
    )
    def test_a_note_gets_its_kinds_audio_and_is_blocked_on_none(
        self, sample, rules, kind, made
    ):
        fields = dict.fromkeys(sample.note_type.fields, "")
        fields.update(Accent="UK")
        if kind == "lesson":
            fields.update(Ideas=_IDEAS)
        else:
            fields.update(Script=_FIELDS["Script"], ExamCard="y")

        assert _gates(rules.values(), fields) == (made, [])

    def test_an_exam_note_without_its_script_is_still_blocked(self, sample, rules):
        fields = dict.fromkeys(sample.note_type.fields, "")
        fields.update(ExamCard="y")

        _made, held = _gates(rules.values(), fields)

        assert held == ["Exam audio"]

    def test_the_entry_names_no_deck_and_no_layout(self, sample):
        entry = sample.smart_notes_entry

        assert entry["decks"] == [] and entry["node_positions"] == {}
        assert json.dumps(entry).count("custom:") == 0


class TestAnUpdatedInstallLosesItsStaleBlockedTags:
    """1.0.0 had no row conditions, so a full Generate tagged every exam note
    ``omnia::gen::blocked`` on the clip rows (and every clip note, as lesson notes then were, on Exam audio). The update
    merges 1.0.1's rows over the stored ones, as the library merges any update, and the next
    Generate over those notes takes the tag off.
    """

    def _exam_note(self, sample):
        from tests.plugins.intelligence.smart_notes.generation.batch.fakes import (
            FakeNote,
        )

        fields = dict.fromkeys(sample.note_type.fields, "")
        fields.update(
            Accent="UK",
            Script=_FIELDS["Script"],
            ExamCard="y",
            **{"Exam audio": '<audio src="ielts-0123456789ab.mp3"></audio>'},
        )
        note = FakeNote(1, "IELTS Listening", fields)
        note.tags = ["topic::listening", "omnia::gen::blocked"]
        return note

    def _generate(self, monkeypatch, note, blob):
        from omnia.plugins.intelligence.smart_notes.config import SmartNotesSettings
        from omnia.plugins.intelligence.smart_notes.generation.batch import (
            BatchGenerator,
        )
        from tests.plugins.intelligence.smart_notes.generation.batch.fakes import (
            FakeCompat,
            generator_for,
            patch_compat,
        )

        patch_compat(monkeypatch, FakeCompat({note.id: note}))
        settings = SmartNotesSettings.parse_obj(
            {**blob, "regenerate_when_batching": False}
        )
        summaries: list = []
        BatchGenerator(generator_for(settings), settings).run([1], summaries.append)
        return summaries[0]

    def test_the_update_brings_the_conditions_and_the_next_generate_clears_the_tag(
        self, sample, registered, monkeypatch
    ):
        from omnia.plugins.samples.library.install.smart_notes_entry import (
            SmartNotesEntryMerge,
        )

        installed = json.loads(json.dumps(sample.smart_notes_entry))
        for row in installed["fields"]:
            row.pop("applies_when")
        stored = {"note_types": [installed]}
        note = self._exam_note(sample)

        before = self._generate(monkeypatch, note, stored)
        assert before.blocked == 4 and "omnia::gen::blocked" in note.tags

        updated = SmartNotesEntryMerge(sample.smart_notes_entry).merge(
            stored, "IELTS Listening"
        )
        after = self._generate(monkeypatch, note, updated.blob)

        assert after.blocked == 0
        assert note.tags == ["topic::listening"]
        assert note["Audio"] == "" and note["Echo audio"] == ""
