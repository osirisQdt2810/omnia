"""A filled field that follows its source (``FieldDep.recompute``) is remade when the source changes.

The run is driven by hand — gates, then made-up outcomes, then commit — so each test says
exactly what every field's chain "produced" and reads back what the run reported and chained.
The note is generic: a word, its list of synonyms, the picked synonym, its audio and a quiz.
The pick is free to remake (no provider), the audio is not: only a free follower also follows
a source that was made but did not change.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import ClassVar

import pytest

from omnia.plugins.intelligence.smart_notes.config import (
    FieldDep,
    FieldToolConfig,
    SmartNotesFieldConfig,
    SmartNotesNoteTypeConfig,
)
from omnia.plugins.intelligence.smart_notes.engine import compile_note_type_rules
from omnia.plugins.intelligence.smart_notes.engine.generators import GenerationResult
from omnia.plugins.intelligence.smart_notes.engine.note_run import NoteRun
from omnia.plugins.intelligence.smart_notes.engine.tools.pipeline import (
    PipelineResult,
    ToolAttempt,
)
from omnia.plugins.intelligence.smart_notes.generation.records.provenance import (
    OURS_ONLY,
    stamp,
)

_Maker = Callable[[str, Mapping[str, str]], PipelineResult]


def _row(
    field: str, prompt: str, *deps: FieldDep, **extra: object
) -> SmartNotesFieldConfig:
    return SmartNotesFieldConfig(
        field=field,
        type="text",
        prompt=prompt,
        enabled=True,
        depends_on=list(deps),
        **extra,
    )


# The real pick (a sample's ``user:pick-relation``) is deterministic and provider-free; ``cloze``
# is the shipped tool that is too, so it stands in for it. The outcomes are made up by field name.
_FREE = [FieldToolConfig(tool="cloze", params={"sentence_field": "Synonyms"})]


def _config(
    *, follow: bool = True, synonyms_overwrite: bool = True
) -> SmartNotesNoteTypeConfig:
    return SmartNotesNoteTypeConfig(
        note_type="Vocab",
        base_field="Word",
        fields=[
            _row("Synonyms", "Synonyms of {{Word}}", overwrite=synonyms_overwrite),
            _row(
                "Pick",
                "{{Synonyms}}",
                FieldDep(field="Synonyms", recompute=follow),
                tools=_FREE,
            ),
            _row("Pick audio", "{{Pick}}", FieldDep(field="Pick", recompute=follow)),
            # The costly one: it reads the pick but does not follow it.
            _row("Quiz", "Quiz on {{Pick}}", FieldDep(field="Pick")),
        ],
    )


_FILLED = {
    "Word": "glad",
    "Synonyms": "<ul><li>glad</li><li>cheerful</li></ul>",
    "Pick": "glad",
    "Pick audio": "said: glad",
    "Quiz": "quiz on glad",
}


def _made(text: str) -> PipelineResult:
    return PipelineResult(GenerationResult("text", text=text), ())


def _declined() -> PipelineResult:
    return PipelineResult(None, (ToolAttempt("user:pick", "not_applicable"),))


def _maker(synonyms: str) -> _Maker:
    """Outcomes a real chain would give: the pick is the first listed word that is not Word."""

    def make(field: str, fields: Mapping[str, str]) -> PipelineResult:
        if field == "Synonyms":
            return _made(synonyms)
        if field == "Pick":
            words = [w for w in _items(fields["Synonyms"]) if w != fields["Word"]]
            return _made(words[0]) if words else _declined()
        if field == "Pick audio":
            return _made(f"said: {fields['Pick']}")
        return _made(f"quiz on {fields['Pick']}")

    return make


def _items(html: str) -> list[str]:
    return [part.split("</li>")[0] for part in html.split("<li>")[1:]]


def _drive(run: NoteRun, make: _Maker) -> list[str]:
    """Run every level; return the fields whose chains were called."""
    called: list[str] = []
    while not run.done:
        rules = run.next_dispatch()
        snapshot = run.snapshot
        called.extend(rule.target_field for rule in rules)
        run.commit([make(rule.target_field, snapshot) for rule in rules])
    return called


def _run(config: SmartNotesNoteTypeConfig, fields: dict[str, str]) -> NoteRun:
    return NoteRun(compile_note_type_rules(config), fields)


def _reported(run: NoteRun) -> dict[str, str]:
    results, _blocked, _failed = run.finish()
    return {rule.target_field: str(result.text) for rule, result in results}


class TestAFollowerFollowsAChangedSource:
    def test_a_changed_list_remakes_the_pick_and_its_audio_but_not_the_quiz(self):
        run = _run(_config(), dict(_FILLED))

        called = _drive(run, _maker("<ul><li>cheerful</li><li>glad</li></ul>"))

        assert called == ["Synonyms", "Pick", "Pick audio"]
        assert _reported(run) == {
            "Synonyms": "<ul><li>cheerful</li><li>glad</li></ul>",
            "Pick": "cheerful",
            "Pick audio": "said: cheerful",
        }
        assert (
            run.working["Quiz"] == "quiz on glad"
        )  # left for a deliberate regeneration

    def test_the_old_wrong_pick_is_corrected_when_the_list_is_remade(self):
        # The stale case: the pick was made from an earlier list and names the word itself.
        run = _run(_config(), dict(_FILLED))

        _drive(run, _maker("<ul><li>glad</li><li>cheerful</li><li>happy</li></ul>"))

        assert run.working["Pick"] == "cheerful"


class TestAFollowerFollowsAMadeSource:
    """A source made this run is followed even when it came out the same, or failed.

    The bug these pin: a pick made from an OLDER list (or by an older rule) stayed on the note
    whenever the list's own remake failed or came out identical, while the rows following the
    list's explained twin moved on — the ≈ / ≠ word then disagreed with its own list.
    """

    def test_a_list_remade_identically_repicks_but_writes_nothing_downstream(self):
        fields = dict(_FILLED, Pick="cheerful", **{"Pick audio": "said: cheerful"})
        run = _run(_config(), fields)

        called = _drive(run, _maker(fields["Synonyms"]))

        assert called == ["Synonyms", "Pick"]
        assert set(_reported(run)) == {"Synonyms"}

    def test_a_stale_pick_is_corrected_when_the_list_comes_out_the_same(self):
        fields = dict(_FILLED, Pick="happy", **{"Pick audio": "said: happy"})
        run = _run(_config(), fields)

        _drive(run, _maker(fields["Synonyms"]))

        assert _reported(run)["Pick"] == "cheerful"
        assert run.working["Pick audio"] == "said: cheerful"

    def test_a_stale_pick_is_corrected_when_the_list_failed(self):
        fields = dict(_FILLED, Pick="happy", **{"Pick audio": "said: happy"})
        run = _run(_config(), fields)
        maker = _maker("unused")

        def make(field: str, values: Mapping[str, str]) -> PipelineResult:
            if field == "Synonyms":
                return PipelineResult(None, (ToolAttempt("ai", "error", "timeout"),))
            return maker(field, values)

        _drive(run, make)

        assert run.working["Synonyms"] == _FILLED["Synonyms"]
        assert _reported(run)["Pick"] == "cheerful"


def _voice_config() -> SmartNotesNoteTypeConfig:
    """A free pick set to overwrite and the named voice that follows it: a derived refresh."""
    return SmartNotesNoteTypeConfig(
        note_type="Vocab",
        base_field="Word",
        fields=[
            _row(
                "Pick",
                "{{Synonyms}}",
                FieldDep(field="Synonyms", recompute=True),
                overwrite=True,
                tools=_FREE,
            ),
            SmartNotesFieldConfig(
                field="Pick voice",
                type="tts",
                prompt="{{Pick}}",
                enabled=True,
                provider="edge_tts",
                voice="random:en",
                depends_on=[FieldDep(field="Pick", recompute=True)],
            ),
        ],
    )


def _voicing(pick: str) -> _Maker:
    """The pick comes out as ``pick``; the voice says whatever the pick holds."""

    def make(field: str, fields: Mapping[str, str]) -> PipelineResult:
        if field == "Pick":
            return _made(pick)
        clip = f"said: {fields['Pick']}".encode()
        return PipelineResult(GenerationResult("tts", data=clip, ext="mp3"), ())

    return make


_VOICED = dict(_FILLED, Pick="cheerful", **{"Pick voice": "[sound:old.mp3]"})


class TestAFollowerThatCostsFollowsOnlyAChange:
    """A voice follows a source whose value CHANGED, not one that was only made again.

    The bug these pin: a derived refresh makes its picks again on every note, and the voice
    following one was made again on every note too, even where the pick came out the same —
    thousands of new clips for one sample update, the old ones left behind.
    """

    def test_a_pick_that_came_out_the_same_is_not_voiced_again(self):
        run = _run(_voice_config(), dict(_VOICED))

        assert _drive(run, _voicing("cheerful")) == ["Pick"]

    def test_a_pick_that_changed_is_voiced_again(self):
        run = _run(_voice_config(), dict(_VOICED))

        assert _drive(run, _voicing("joyful")) == ["Pick", "Pick voice"]

    def test_an_empty_voice_is_still_filled(self):
        run = _run(_voice_config(), dict(_VOICED, **{"Pick voice": ""}))

        assert _drive(run, _voicing("cheerful")) == ["Pick", "Pick voice"]


class TestAnOverwriteStillRemakesAsAsked:
    """A normal generate with Overwrite on keeps making the rows it is asked to make."""

    def test_overwrite_voices_again_although_the_pick_came_out_the_same(self):
        rules = compile_note_type_rules(_voice_config())
        run = NoteRun(rules, dict(_VOICED), force_overwrite=True)

        assert _drive(run, _voicing("cheerful")) == ["Pick", "Pick voice"]

    def test_the_scope_still_keeps_a_voice_the_learner_recorded(self):
        # Omnia's pick may be replaced, the learner's own clip may not, changed pick or not.
        fields = dict(_VOICED, Pick=stamp("cheerful"))
        rules = compile_note_type_rules(_voice_config())
        run = NoteRun(rules, fields, force_overwrite=True, overwrite_scope=OURS_ONLY)

        assert _drive(run, _voicing("joyful")) == ["Pick"]


class TestNothingFollowsAnUnchangedSource:

    def test_a_list_that_is_not_remade_leaves_its_followers_alone(self):
        run = _run(_config(synonyms_overwrite=False), dict(_FILLED))

        assert _drive(run, _maker("unused")) == []

    def test_without_the_flag_a_filled_field_keeps_its_value(self):
        run = _run(_config(follow=False), dict(_FILLED))

        called = _drive(run, _maker("<ul><li>cheerful</li></ul>"))

        assert called == ["Synonyms"]
        assert run.working["Pick"] == "glad"


class TestARemakeThatComesOutTheSame:
    def test_is_not_reported_and_stops_the_chain(self):
        # The list changes, but its first word other than Word does not: no write, no voice.
        fields = dict(_FILLED, Pick="cheerful", **{"Pick audio": "said: cheerful"})
        run = _run(_config(), fields)

        called = _drive(run, _maker("<ul><li>cheerful</li><li>joyful</li></ul>"))

        assert called == ["Synonyms", "Pick"]
        assert set(_reported(run)) == {"Synonyms"}

    def test_compares_what_a_reader_sees_not_omnias_mark(self):
        from omnia.plugins.intelligence.smart_notes.generation.records.provenance import (
            stamp,
        )

        fields = dict(_FILLED, Pick=stamp("cheerful"))
        run = _run(_config(), fields)

        _drive(run, _maker("<ul><li>cheerful</li></ul>"))

        assert "Pick" not in _reported(run)


class TestAFollowerWhoseSourceNoLongerYieldsAnything:
    def test_is_cleared_instead_of_describing_the_old_source(self):
        run = _run(_config(), dict(_FILLED))

        _drive(run, _maker("<ul><li>glad</li></ul>"))

        assert _reported(run)["Pick"] == ""
        assert run.working["Pick"] == ""

    def test_a_follower_that_broke_keeps_its_value_and_is_reported_failed(self):
        def make(field: str, fields: Mapping[str, str]) -> PipelineResult:
            if field == "Pick":
                return PipelineResult(
                    None, (ToolAttempt("user:pick", "error", "boom"),)
                )
            return _maker("<ul><li>cheerful</li></ul>")(field, fields)

        run = _run(_config(), dict(_FILLED))
        _drive(run, make)
        _results, _blocked, failed = run.finish()

        assert [item.field for item in failed] == ["Pick"]
        assert run.working["Pick"] == "glad"


class TestAnEmptyAnswerDoesNotEmptyAFilledField:
    """``keep_filled``: a refresh after an edit keeps what a new answer would only delete."""

    _FIELDS: ClassVar[dict[str, str]] = {
        "Word": "artery",
        "Synonyms": "<li>vessel</li>",
        "Quiz": "old quiz",
    }

    @staticmethod
    def _maker(made: str, seen: dict[str, str]):
        def make(field: str, fields: Mapping[str, str]) -> PipelineResult:
            if field == "Quiz":
                seen.update(fields)
                return _made("new quiz")
            return _made(made)

        return make

    def _drive(self, made: str, *, keep: bool, **row: object):
        config = SmartNotesNoteTypeConfig(
            note_type="Vocab",
            base_field="Word",
            fields=[
                _row("Synonyms", "Synonyms of {{Word}}", **row),
                _row(
                    "Quiz",
                    "{{Word}} {{Synonyms}}",
                    FieldDep(field="Synonyms", kind="soft"),
                ),
            ],
        )
        run = NoteRun(
            compile_note_type_rules(config),
            dict(self._FIELDS),
            force_overwrite=True,
            keep_filled=keep,
        )
        seen: dict[str, str] = {}
        _drive(run, self._maker(made, seen))
        return _reported(run), seen.get("Synonyms")

    @pytest.mark.parametrize("empty", ["", "  ", "<!--omnia:abc123-->"])
    def test_the_old_value_stays_and_the_next_field_reads_it(self, empty):
        reported, read = self._drive(empty, keep=True)

        assert reported == {"Quiz": "new quiz"} and read == "<li>vessel</li>"

    def test_a_free_step_still_clears_its_own(self):
        """It cost nothing and read the source as it is now: empty is what the source gives."""
        free = [FieldToolConfig(tool="cloze", params={"sentence_field": "Word"})]
        reported, read = self._drive("", keep=True, tools=free)

        assert reported["Synonyms"] == "" and read == ""

    def test_a_field_asked_for_by_name_is_emptied(self):
        reported, read = self._drive("", keep=False)

        assert reported == {"Synonyms": "", "Quiz": "new quiz"} and read == ""

    def test_a_real_answer_still_replaces_it(self):
        reported, _read = self._drive("<li>aorta</li>", keep=True)

        assert reported["Synonyms"] == "<li>aorta</li>"


class TestTheFlagIsStoredOnlyWhenOn:
    def test_an_edge_that_does_not_follow_serializes_as_before(self):
        assert FieldDep(field="Synonyms").dict() == {
            "field": "Synonyms",
            "kind": "hard",
            "auto": False,
        }

    def test_a_following_edge_round_trips(self):
        data = FieldDep(field="Synonyms", recompute=True).dict()

        assert data["recompute"] is True
        assert FieldDep.parse_obj(data).recompute is True


class TestAListIsCleanedBeforeItIsChained:
    @staticmethod
    def _cleaning_config() -> SmartNotesNoteTypeConfig:
        from omnia.plugins.intelligence.smart_notes.config import ListCleanup

        return SmartNotesNoteTypeConfig(
            note_type="Vocab",
            base_field="Word",
            fields=[
                _row("Synonyms", "Synonyms of {{Word}}", overwrite=True),
                _row(
                    "Antonyms",
                    "Antonyms of {{Word}}, not {{Synonyms}}",
                    FieldDep(field="Synonyms", kind="soft"),
                    overwrite=True,
                    list_cleanup=ListCleanup(exclude_field="Synonyms"),
                ),
            ],
        )

    def test_the_head_word_and_a_synonym_leave_the_antonyms(self):
        run = _run(
            self._cleaning_config(), {"Word": "glad", "Synonyms": "", "Antonyms": ""}
        )

        def make(field: str, fields: Mapping[str, str]) -> PipelineResult:
            if field == "Synonyms":
                return _made("<ul><li>happy</li></ul>")
            return _made("<ul><li>glad</li><li>happy</li><li>sad</li></ul>")

        _drive(run, make)

        assert _reported(run)["Antonyms"] == "<ul><li>sad</li></ul>"
        assert run.working["Antonyms"] == "<ul><li>sad</li></ul>"

    def test_a_row_without_the_option_is_left_as_made(self):
        run = _run(_config(), dict(_FILLED, Synonyms=""))

        _drive(run, _maker("<ul><li>glad</li><li>glad</li></ul>"))

        assert _reported(run)["Synonyms"] == "<ul><li>glad</li><li>glad</li></ul>"


class TestAMediaResultWithNoMaterializer:
    def test_is_reported_but_its_followers_do_not_reread_a_stale_reference(self):
        config = SmartNotesNoteTypeConfig(
            note_type="Vocab",
            base_field="Word",
            fields=[
                _row("Synonyms", "Synonyms of {{Word}}", overwrite=True),
                _row(
                    "Pick", "{{Synonyms}}", FieldDep(field="Synonyms", recompute=True)
                ),
                SmartNotesFieldConfig(
                    field="Pick audio",
                    type="tts",
                    prompt="{{Pick}}",
                    enabled=True,
                    depends_on=[FieldDep(field="Pick", recompute=True)],
                ),
                _row(
                    "Audio name",
                    "{{Pick audio}}",
                    FieldDep(field="Pick audio", recompute=True),
                ),
            ],
        )
        fields = dict(_FILLED, **{"Pick audio": "[sound:old.mp3]", "Audio name": "old"})
        run = _run(config, fields)
        maker = _maker("<ul><li>cheerful</li></ul>")

        def make(field: str, values: Mapping[str, str]) -> PipelineResult:
            if field == "Pick audio":
                return PipelineResult(GenerationResult("tts", data=b"x", ext="mp3"), ())
            return maker(field, values)

        called = _drive(run, make)

        assert called == ["Synonyms", "Pick", "Pick audio"]
        assert "Pick audio" in _reported(run)
        assert run.working["Pick audio"] == "[sound:old.mp3]"
