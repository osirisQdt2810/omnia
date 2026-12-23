"""One note's refreshed fields: only a value a reader would see change becomes a change."""

from __future__ import annotations

from types import SimpleNamespace

from omnia.plugins.intelligence.smart_notes.config import (
    FieldDep,
    FieldToolConfig,
    SmartNotesFieldConfig,
    SmartNotesNoteTypeConfig,
)
from omnia.plugins.intelligence.smart_notes.engine import GenerationService
from omnia.plugins.intelligence.smart_notes.engine.generators import GenerationResult
from omnia.plugins.intelligence.smart_notes.generation.derived import (
    DerivedPass,
    DerivedRows,
    FieldChange,
)
from omnia.plugins.intelligence.smart_notes.generation.records.provenance import (
    stamp,
    unstamp,
)
from tests.conftest import FakeTTSProvider


class _Service:
    """Hands back the results it was given and records how it was asked."""

    def __init__(self, results):
        self._results = results
        self.calls = []

    def generate_note(self, config, fields, **kwargs):
        self.calls.append((config, fields, kwargs))
        return self._results, [], []


def _rule(field):
    return SimpleNamespace(target_field=field)


def _text(field, text):
    return (_rule(field), GenerationResult("text", text=text))


def _materialize(rule, result):
    return result.text if result.kind == "text" else f"[sound:{rule.target_field}.mp3]"


class TestOnlyChangesAreKept:
    def test_a_value_that_changed_is_a_change_stored_with_omnias_mark(self):
        service = _Service([_text("Pick", "cheerful")])

        changes = DerivedPass(service, "config").changes_for(
            7, {"Pick": "glad"}, _materialize
        )

        assert len(changes) == 1
        change = changes[0]
        assert (change.note_id, change.field, change.before) == (7, "Pick", "glad")
        assert unstamp(change.value) == "cheerful"
        assert change.value == stamp("cheerful")

    def test_the_same_value_is_not_a_change_mark_or_no_mark(self):
        service = _Service([_text("Pick", "glad"), _text("Name", "glad.mp3")])

        changes = DerivedPass(service, "config").changes_for(
            7, {"Pick": stamp("glad"), "Name": "glad.mp3 "}, _materialize
        )

        assert changes == []

    def test_a_media_result_is_compared_as_the_reference_the_note_holds(self):
        result = (_rule("Pick audio"), GenerationResult("tts", data=b"x", ext="mp3"))
        service = _Service([result])

        changes = DerivedPass(service, "config").changes_for(
            7, {"Pick audio": "[sound:old.mp3]"}, _materialize
        )

        assert changes == [
            FieldChange(7, "Pick audio", "[sound:old.mp3]", "[sound:Pick audio.mp3]")
        ]

    def test_a_field_the_note_does_not_have_is_skipped(self):
        service = _Service([_text("Gone", "x")])

        assert DerivedPass(service, "config").changes_for(7, {}, _materialize) == []


class TestTheRun:
    def test_runs_the_refresh_config_under_the_learners_scope(self):
        service = _Service([])

        DerivedPass(service, "the config", overwrite_scope="ours_only").changes_for(
            7, {"Word": "glad"}, _materialize
        )

        config, fields, kwargs = service.calls[0]
        assert config == "the config"
        assert fields == {"Word": "glad"}
        assert kwargs["overwrite_scope"] == "ours_only"
        assert kwargs["note_id"] == 7
        assert (
            "force_overwrite" not in kwargs
        )  # the derived rows carry their own switch


class _CountingVoice(FakeTTSProvider):
    """Keeps every text it was asked to say."""

    def __init__(self) -> None:
        super().__init__()
        self.said: list[str] = []

    def synthesize(self, text, *, lang=None, voice=None, speed=1.0):
        self.said.append(text)
        return super().synthesize(text, lang=lang, voice=voice, speed=speed)


class _Hub:
    """A ProviderHub-shaped stub: every voice is the one counting voice."""

    def __init__(self, voice: _CountingVoice) -> None:
        self._voice = voice

    def tts(self, *, provider: str = "", voice: str = "", model: str = ""):
        return self._voice

    def tts_speed(self) -> float:
        return 1.0


_NOTE_TYPE = SmartNotesNoteTypeConfig(
    note_type="Vocab",
    base_field="Word",
    fields=[
        SmartNotesFieldConfig(
            field="Pick",
            type="text",
            enabled=True,
            tools=[
                FieldToolConfig(tool="cloze", params={"sentence_field": "Sentence"})
            ],
            depends_on=[FieldDep(field="Sentence", recompute=True)],
        ),
        SmartNotesFieldConfig(
            field="Pick audio",
            type="tts",
            prompt="{{Pick}}",
            enabled=True,
            provider="edge_tts",
            voice="random:en",
            depends_on=[FieldDep(field="Pick", recompute=True)],
        ),
    ],
)


class TestAFollowerVoiceInARefresh:
    """The refresh remakes every derived row; a voice following one is made only when it moved.

    Run through the real engine (the ``cloze`` tool stands in for a free picker), because the
    bug was the engine's: a sample update had thousands of voices remade whose pick came out
    the same.
    """

    @staticmethod
    def _refresh(fields: dict[str, str]) -> tuple[list[FieldChange], list[str]]:
        voice = _CountingVoice()
        run_config = DerivedRows(_NOTE_TYPE).run_config()
        service = GenerationService(_Hub(voice), detect_tts_language=False)
        changes = DerivedPass(service, run_config).changes_for(7, fields, _materialize)
        return changes, voice.said

    @classmethod
    def _note(cls, **fields: str) -> dict[str, str]:
        note = {"Word": "glad", "Sentence": "I am glad to see you."}
        note.update(fields)
        return note

    @classmethod
    def _pick_now(cls) -> str:
        """What the pick comes out as today, read off a first refresh of an empty note."""
        changes, _said = cls._refresh(cls._note(Pick="", **{"Pick audio": ""}))
        return unstamp({c.field: c.value for c in changes}["Pick"])

    def test_a_pick_that_came_out_the_same_is_not_voiced_again(self):
        note = self._note(Pick=self._pick_now(), **{"Pick audio": "[sound:old.mp3]"})

        changes, said = self._refresh(note)

        assert said == []
        assert changes == []

    def test_a_pick_that_changed_is_voiced_again(self):
        note = self._note(Pick="an old pick", **{"Pick audio": "[sound:old.mp3]"})

        changes, said = self._refresh(note)

        assert said == [self._pick_now()]
        assert [change.field for change in changes] == ["Pick", "Pick audio"]

    def test_an_empty_voice_is_still_filled(self):
        note = self._note(Pick=self._pick_now(), **{"Pick audio": ""})

        changes, said = self._refresh(note)

        assert said == [self._pick_now()]
        assert [change.field for change in changes] == ["Pick audio"]
