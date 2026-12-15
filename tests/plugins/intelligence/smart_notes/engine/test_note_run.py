"""A filled field that follows its source (``FieldDep.recompute``) is remade when the source changes.

The run is driven by hand — gates, then made-up outcomes, then commit — so each test says
exactly what every field's chain "produced" and reads back what the run reported and chained.
The note is generic: a word, its list of synonyms, the picked synonym, its audio and a quiz.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping

from omnia.plugins.intelligence.smart_notes.config import (
    FieldDep,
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


def _config(
    *, follow: bool = True, synonyms_overwrite: bool = True
) -> SmartNotesNoteTypeConfig:
    return SmartNotesNoteTypeConfig(
        note_type="Vocab",
        base_field="Word",
        fields=[
            _row("Synonyms", "Synonyms of {{Word}}", overwrite=synonyms_overwrite),
            _row("Pick", "{{Synonyms}}", FieldDep(field="Synonyms", recompute=follow)),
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
