"""What Interview Speaking sets up when it is installed: its cards' order, presets and voices.

How its cards look and run is in ``test_interview_lessons.py``; the Mock card's own page in
``test_interview_mock_card.py``.
"""

from __future__ import annotations

import logging
import re
from pathlib import Path

import pytest

from omnia.core.intelligence.providers.tts.edge.more_voices import MORE_VOICES
from omnia.plugins.samples.library.catalog import SampleCatalog
from tests.conftest import REPO_ROOT
from tests.plugins.samples.library.ielts_page import IeltsSample
from tests.plugins.samples.library.interview_lesson import CALL, QUESTIONS, WITHOUT

_SAMPLE = IeltsSample("interview-speaking")
_QUESTIONS = tuple(f"Question {n}" for n in range(1, 13))
_FULL = "Full conversation"
_MOCK = {"Prompt": "Plan it.", "Back": "a || b", "FollowUps": "Why?", "MockCard": "45"}


def _sample():
    return SampleCatalog(REPO_ROOT / "docs" / "samples").get("interview-speaking")


def _note(fields: dict[str, str]) -> dict[str, str]:
    return {name: fields.get(name, "") for name in _SAMPLE.note_type["fields"]}


class TestTheNoteType:
    def test_twelve_questions_the_whole_conversation_and_the_mock(self):
        assert list(_SAMPLE.templates) == [*_QUESTIONS, _FULL, "Mock"]
        assert set(CALL) <= set(_SAMPLE.note_type["fields"])

    def test_an_update_keeps_the_old_cards_and_makes_none_for_old_notes(self):
        from omnia.plugins.samples.library.install.installer import (
            InstallMode,
            SampleInstaller,
        )
        from tests.plugins.samples.library.library_fakes import FakeCollection

        col, name = FakeCollection(), "Interview Speaking"
        old = ["ID", "Format", "Section", "Topic", "Prompt", "Cue", "Back", "Answer"]
        old += ["FollowUps", "Source", "Prompt audio", "Figure", "MockCard"]
        col.models.add_existing(name, old, ["Ask", "Order", "Shadow", "Run", "Mock"])
        col.models.notes[name] = 40

        plan = SampleInstaller(_sample()).plan(col, InstallMode.UPDATE)

        assert plan.diff.templates_kept == ("Ask", "Order", "Shadow", "Run")
        assert plan.diff.templates_waiting == (*_QUESTIONS, _FULL)
        said = "\n".join(plan.describe())
        assert "your 40 existing notes get no new card" in said
        assert "creates new cards" not in said and "one-way (full) sync" in said


class TestTheWholeConversationComesLast:
    @pytest.fixture(scope="class")
    def setup(self):
        from omnia.plugins.reviewing.memory_stage.config import MemoryStageSettings
        from omnia.plugins.samples.library.install.ledger import NoteTypeEntryLink
        from tests.plugins.samples.library.library_fakes import FakeRepo

        repo, name = FakeRepo(), "Interview Speaking"
        assert NoteTypeEntryLink(repo, "memory_stage").write(
            name, _sample().manifest.memory_stage
        )
        settings = MemoryStageSettings(**repo.raw_section("memory_stage"))
        return settings.note_type_map().setup(name, list(_SAMPLE.templates), [])

    def test_it_waits_for_every_question_the_note_has(self, setup):
        from omnia.plugins.reviewing.memory_stage.relations.chain import UnlockChain

        chain = UnlockChain.of(setup.templates)
        cards = [t for t in _SAMPLE.templates if _SAMPLE.makes_card(t, CALL)]

        assert chain.gated() == {_FULL}
        assert chain.waits_for(_FULL, cards) == _QUESTIONS[:QUESTIONS]

    def test_no_card_is_asked_by_memory_stages_and_its_check_is_clean(self, setup):
        from omnia.plugins.reviewing.memory_stage.asking.setup_checks import (
            NoteTypeModel,
            SetupChecks,
            TemplateFront,
        )

        note_type = _sample().note_type
        model = NoteTypeModel(
            note_type.name,
            tuple(note_type.fields),
            tuple(TemplateFront(t.name, t.front, t.back) for t in note_type.templates),
        )

        assert not any(spec.asks for spec in setup.templates.values())
        assert SetupChecks(model, setup, [_note(CALL), _note(_MOCK)]).run() == []

    def test_a_question_is_secure_at_ten_days_and_85_percent(self, setup):
        assert setup.policy.secure_stability_days == 10
        assert setup.policy.secure_retrievability == 0.85


class TestTheFeaturePresets:
    """ADR-129: what Install presets, read back with each feature's own model."""

    @staticmethod
    def _settings(section):
        import omnia.plugins  # noqa: F401  (registers every feature)
        from omnia.core.components.config.note_types import NoteTypeSettings
        from omnia.core.registry import get_registered
        from omnia.plugins.samples.library.install.ledger import NoteTypeScopeLink
        from tests.plugins.samples.library.library_fakes import FakeRepo

        repo = FakeRepo()
        assert NoteTypeScopeLink(repo, section, lambda _name: 77).write(
            "Interview Speaking", _sample().manifest.settings.by_section[section]
        )
        model = get_registered()[section].config_model
        return NoteTypeSettings(model, repo.sections[section])

    def test_all_the_facts_are_good_half_of_them_hard(self):
        from omnia.core.reviewer.ease_pipeline import EASE_NAMES
        from omnia.plugins.grading.answer_grading.scoring.choice import ChoiceBands

        settings = self._settings("answer_grading")
        for card in (*_QUESTIONS, _FULL):
            bands = ChoiceBands.from_settings(settings.for_note_type(77, card))
            grades = [str(EASE_NAMES[bands.ease_for(s)]) for s in (1, 4 / 5, 1 / 2, 0)]
            assert grades == ["Good", "Good", "Hard", "Again"], card

    def test_voice_answer_hears_every_card_and_waits_for_a_thinking_pause(self):
        settings = self._settings("voice_answer")

        for card in (*_QUESTIONS, _FULL):
            scope = settings.for_note_type(77, card)
            assert settings.enabled_for(77, card) and scope.mode == "auto"
            assert scope.end_silence_seconds == 3
            assert not scope.say_verdict and not scope.grade_from_coverage
            assert not scope.move_on_when_right and not scope.say_again_when_wrong
            # In the whole conversation nothing shows between two questions to be done with.
            assert scope.done_enabled == (card != _FULL)

    def test_auto_flip_is_off_until_the_card_says_so(self):
        settings = self._settings("auto_flip")

        assert not any(settings.enabled_for(77, c) for c in _SAMPLE.templates)

    def test_the_lesson_and_its_teacher_are_on_when_it_is_installed(self):
        declared = {d.feature_id: d for d in _sample().manifest.features}

        # Step-through is for the Ask cards of versions 1.x, which a collection updated from one
        # keeps: no card here is stepped through, and without the entry those would stop being.
        assert list(declared) == [
            "lesson_walk",
            "teacher_note",
            "thread_view",
            "step_through",
        ]
        assert declared["step_through"].default_on
        assert dict(declared["step_through"].note_type) == {}
        assert all("data-omnia-step" not in side for side in _SAMPLE.sides().values())
        for feature_id in ("lesson_walk", "teacher_note"):
            assert declared[feature_id].default_on
            assert dict(declared[feature_id].note_type) == {"enabled": True}

    def test_conversation_view_opens_on_a_mock_and_on_no_conversation_card(self):
        from omnia.plugins.samples.sample.shared_features.conversation_view.spec import (
            ThreadSpec,
        )

        class _Entry:
            follow_ups_field, mock_field, rubric_field = "FollowUps", "MockCard", "Back"
            key_phrases_field, answer_field = "KeyPhrases", "Answer"

        (decl,) = [
            d for d in _sample().manifest.features if d.feature_id == "thread_view"
        ]
        entry = _Entry()
        for key, value in decl.note_type.items():
            setattr(entry, key, value)
        spec = ThreadSpec().with_fields(entry)

        mock = spec.read(1, [], _note(_MOCK))
        assert mock.mock and mock.has_conversation and len(mock.rubric) == 2
        assert not spec.read(1, [], _note(CALL)).has_conversation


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

    def tts(self, *, provider="", voice="", model="", mode=""):
        return self.speech


class TestTheVoices:
    """One clip for each thing the cards count, the interviewer's and the strong answers' apart."""

    _HERS = {"en-US-EmmaNeural", "en-US-JennyNeural"}
    _HIS = {"en-US-AndrewNeural", "en-US-ChristopherNeural"}
    _TO_HER, _TO_HIM = "en-US-BrianNeural", "en-US-AvaNeural"

    @pytest.fixture(scope="class")
    def tool(self, tmp_path_factory):
        from omnia.plugins.intelligence.smart_notes.engine.tools import (
            register_tool,
            unregister_tool,
        )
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
        source = UserToolSource.parse(
            "interview-audio", _sample().tools["interview-audio"]
        )
        compiled = loader.compile_tool(source)
        register_tool(compiled.name)(compiled)
        yield compiled
        unregister_tool(compiled.name)

    def _said(self, tool, mode: str, **fields) -> list[tuple[str, str]]:
        return tool.speech({"mode": mode}, _note({**CALL, **fields}))

    @pytest.mark.parametrize(
        ("mode", "field"),
        [
            ("opening", "Opening audio"),
            ("questions", "Question audio"),
            ("answers", "Model audio"),
        ],
    )
    def test_there_is_a_clip_for_each_thing_the_cards_wait_for(self, tool, mode, field):
        assert len(self._said(tool, mode)) == CALL[field].count("<audio ")

    @pytest.mark.parametrize("field", ["Question audio", "Model audio"])
    def test_a_short_conversation_waits_for_no_question_it_lacks(self, tool, field):
        """The tool looks into all twelve fields; most conversations fill four to eight."""
        from omnia.plugins.intelligence.smart_notes.config import SmartNotesFieldConfig
        from omnia.plugins.intelligence.smart_notes.engine.rules import (
            blocking_prerequisites,
            compile_field_rule,
        )

        (row,) = (
            row
            for row in _sample().smart_notes_entry["fields"]
            if row["field"] == field
        )
        rule = compile_field_rule(SmartNotesFieldConfig(**row), "Title")

        assert sorted(blocking_prerequisites(rule)) == ["Question 1", "With"]

    @pytest.mark.parametrize("n", WITHOUT)
    def test_an_emptied_question_is_passed_over(self, tool, n):
        note = WITHOUT[n]

        assert len(self._said(tool, "questions", **note)) == note[
            "Question audio"
        ].count("<audio ")
        assert len(self._said(tool, "answers", **note)) == note["Model audio"].count(
            "<audio "
        )
        first = self._said(tool, "questions", **{"Question 1": ""})[0][1]
        assert first == "How would you get the photo through?"

    def test_the_line_before_a_question_is_a_clip_of_its_own(self, tool):
        said = self._said(tool, "questions")

        assert said[0][0] in self._HERS
        assert said[0][1] == "Some photos never arrive. Where would you start?"
        assert said[1][1].startswith("Good. Say the numbers show")
        assert said[2][1] == "How would you get the photo through?"

    def test_an_answer_is_said_part_by_part_without_its_marks(self, tool):
        said = self._said(tool, "answers")

        assert {voice for voice, _text in said} == {self._TO_HER}
        assert said[1][1].startswith("Every photo gets a number of its own, and each")

    @pytest.mark.parametrize(
        ("who", "voices"),
        [
            ("Maya | leads it | she", _HERS),
            ("Daniel | leads it | he", _HIS),
            ("Sam", _HIS),
        ],
    )
    def test_the_interviewer_sounds_as_they_are_drawn(self, tool, who, voices):
        said = [
            *self._said(tool, "opening", With=who),
            *self._said(tool, "questions", With=who),
        ]

        spoken = {voice for voice, _text in said}
        assert len(spoken) == 1 and spoken <= voices

    def test_every_interviewer_keeps_a_voice_and_not_all_have_the_same(self, tool):
        people = ("Ana", "Bea", "Cleo", "Dora", "Eve", "Fay", "Gia", "Hana")
        cast = {n: tool.params_model().cast(f"{n} | leads it | she") for n in people}

        assert {voice for voice, _speaker in cast.values()} == self._HERS
        assert cast["Ana"] == tool.params_model().cast("ana | another role | She")

    def test_whoever_answers_never_sounds_like_whoever_asks(self, tool):
        params = tool.params_model()

        assert params.cast("Maya | leads it | she")[1] == self._TO_HER
        assert params.cast("Daniel | leads it | he")[1] == self._TO_HIM
        assert params.copy(update={"speaker": "one"}).cast("Maya | x | she")[1] == "one"

    def test_the_voices_can_come_from_another_model(self, tool, tmp_path):
        """A server of the learner's own: its provider, model and voices are the row's options."""
        from omnia.plugins.intelligence.smart_notes.engine.tools import (
            ToolContext,
            ToolRequest,
        )

        asked, speech = {}, _Speech()

        class _Asked(_Providers):
            def tts(self, **how):
                asked.update(how)
                return speech

        ctx = ToolContext(
            providers=_Asked(speech),
            detector=None,
            logger=logging.getLogger("test"),
            media_dir=lambda: str(tmp_path),
        )
        own = {"provider": "custom:mine", "model": "small", "she": "a_voice"}
        tool().run(
            ToolRequest(
                rule=None, params={"mode": "opening", **own}, fields=_note(CALL)
            ),
            ctx,
        )

        assert asked == {"provider": "custom:mine", "model": "small"}
        assert {voice for voice, _text in speech.said} == {"a_voice"}

    @pytest.mark.parametrize(
        ("written", "said"),
        [
            ("It is O(n) in C++.", "It is O of n in C plus plus."),
            (
                "A p99 of 200 ms, not 3x more.",
                "A p99 of 200 milliseconds, not 3 times more.",
            ),
            ("`customer_id` -> shard 7", "customer id to shard 7"),
            (
                "max-age=60, and 2^31 rows",
                "max-age equals 60, and 2 to the power of 31 rows",
            ),
            ("An 8B model at 4k tokens.", "An 8B model at 4k tokens."),
            (
                "It reads 5.3 TB/s, but the disk gives 7GB/s.",
                "It reads 5.3 terabytes per second, but the disk gives 7 gigabytes per second.",
            ),
            (
                "9,100 tok/s, or 40 tokens/s each",
                "9,100 tokens per second, or 40 tokens per second each",
            ),
            (
                "A 400 Gb/s link, counted in MB/s",
                "A 400 gigabits per second link, counted in megabytes per second",
            ),
            (
                "1 TB/s and 1 \u00b5s, 1.1 TB/s and 21 \u03bcs",
                "1 terabyte per second and 1 microsecond, 1.1 terabytes per second and "
                "21 microseconds",
            ),
            ("Compare with === in code", "Compare with equals in code"),
            # A line without a rate keeps its words, so its clip is not made again.
            (
                "1 GB and 24 GB, 6 TB and 8 KB; tell us in 3 ms",
                "1 gigabytes and 24 gigabytes, 6 TB and 8 KB; tell us in 3 milliseconds",
            ),
        ],
    )
    def test_signs_are_said_in_words(self, tool, written, said):
        note = {"Question 1": f"A | {written}"}

        assert self._said(tool, "questions", **note)[0][1] == said

    def test_no_two_roles_have_one_voice_and_each_is_offered(self, tool):
        from omnia.core.intelligence.providers.tts import edge

        params = tool.params_model()
        roles = set(re.findall(r"[\w-]+", f"{params.he} {params.she} {params.speaker}"))
        listed = {voice.voice for voice in MORE_VOICES}

        assert roles == self._HERS | self._HIS | {self._TO_HER, self._TO_HIM}
        source = re.findall(
            r'"(en-US-\w+Neural)"', Path(edge.__file__).read_text(encoding="utf-8")
        )
        assert roles <= listed | set(source)

    @pytest.mark.parametrize(
        ("mode", "question"),
        [
            ("answers", "A | One?<br>## B | c<br>fact: d"),
            ("answers", "A | One?"),
            ("questions", "No bar here"),
            ("songs", "A | One?"),
        ],
    )
    def test_a_clip_that_would_be_missing_stops_the_row(self, tool, mode, question):
        from omnia.plugins.intelligence.smart_notes.engine.tools import ToolError

        with pytest.raises(ToolError):
            self._said(tool, mode, **{"Question 2": question})

    def test_the_same_words_are_made_once(self, tool, tmp_path):
        from omnia.plugins.intelligence.smart_notes.engine.tools import (
            ToolContext,
            ToolRequest,
        )

        speech = _Speech()
        ctx = ToolContext(
            providers=_Providers(speech),
            detector=None,
            logger=logging.getLogger("test"),
            media_dir=lambda: str(tmp_path),
        )
        request = ToolRequest(
            rule=None, params={"mode": "questions"}, fields=_note(CALL)
        )

        first, again = tool().run(request, ctx), tool().run(request, ctx)

        assert first.result.text == again.result.text
        assert first.result.text.count("<audio ") == len(speech.said) == 7
        assert all(
            re.fullmatch(r"interview-[0-9a-f]{12}\.mp3", f.name)
            for f in tmp_path.iterdir()
        )

    def test_the_rows_name_real_fields_and_wait_for_their_words(self):
        rows = {r["field"]: r for r in _sample().smart_notes_entry["fields"]}
        fields = _SAMPLE.note_type["fields"]

        assert list(rows) == [
            "Opening audio",
            "Question audio",
            "Model audio",
            "Prompt audio",
        ]
        for row in rows.values():
            assert row["field"] in fields
            assert all(d["field"] in fields for d in row["depends_on"])
