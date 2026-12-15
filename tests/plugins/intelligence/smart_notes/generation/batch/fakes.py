"""The fakes the batch tests share: notes, cards, the ``anki_compat`` seams and canned runs."""

from __future__ import annotations

from omnia.plugins.intelligence.smart_notes.config import (
    SmartNotesFieldConfig,
    SmartNotesNoteTypeConfig,
    SmartNotesSettings,
)
from omnia.plugins.intelligence.smart_notes.engine import GenerationService
from omnia.plugins.intelligence.smart_notes.generation.batch import (
    BatchGenerator,
)
from omnia.plugins.intelligence.smart_notes.generation.progress import ProgressSurface
from tests.conftest import FakeLLMProvider


def text_of(note, field):
    """A field as a READER sees it — without Omnia's provenance mark.

    Omnia stamps the text it writes with `<!--omnia:hash-->` so a later regeneration can tell
    its own output from something the user typed. The mark is invisible while reviewing, so a
    test asserting what the note now says should not see it either.
    """
    from omnia.plugins.intelligence.smart_notes.generation.records.provenance import (
        unstamp,
    )

    return unstamp(note[field])


def note_type_config(note_type="Basic", *, enabled=True, decks=None):
    """A Basic note type whose 'Def' field is generated from the 'Word' base field."""
    return SmartNotesNoteTypeConfig(
        note_type=note_type,
        base_field="Word",
        fields=[
            SmartNotesFieldConfig(
                field="Def", enabled=enabled, type="text", prompt="define {{Word}}"
            )
        ],
        decks=list(decks or []),
    )


class FakeCard:
    def __init__(self, did: int) -> None:
        self.did = did


class FakeNote:
    """A dict-like note exposing ``keys()`` + ``note_type()`` + ``cards()`` like Anki's Note."""

    def __init__(
        self, nid: int, note_type: str, fields: dict[str, str], decks=(1,)
    ) -> None:
        self.id = nid
        self._note_type = note_type
        self._fields = dict(fields)
        self._decks = list(decks)

    def keys(self):
        return list(self._fields.keys())

    def __contains__(self, key: str) -> bool:
        return key in self._fields

    def __getitem__(self, key: str) -> str:
        return self._fields[key]

    def __setitem__(self, key: str, value: str) -> None:
        self._fields[key] = value

    def note_type(self) -> dict[str, str]:
        return {"name": self._note_type}

    def cards(self):
        return [FakeCard(did) for did in self._decks]


class StubHub:
    def __init__(self, llm) -> None:
        self._llm = llm

    def llm(self, *, model: str = "", provider: str = ""):
        return self._llm

    def tts(self):
        raise AssertionError("no TTS in these tests")

    def tts_speed(self):
        """The central pace every field falls back to; 1.0 is the voice's own."""
        return 1.0


class FakeCompat:
    """Records progress calls + note writes; drives cancel via a queued flag list."""

    def __init__(self, notes: dict[int, FakeNote], cancel_after: int | None = None):
        self._notes = notes
        self.updated: list[int] = []
        self.progress: list[str] = []
        self.media: list[str] = []
        self._cancel_after = cancel_after
        self._cancel_polls = 0
        self.run_on_main_calls = 0
        self.in_review = False
        self.pending_timers: list = []
        self.trashed: list = []
        #: Filenames some OTHER note still points at — a note duplicated in the Browser keeps
        #: the same ``[sound:…]``, so these must survive a regeneration of the original.
        self.still_referenced: set = set()

    # collection
    def get_note(self, nid, col=None):
        return self._notes[nid]

    def note_deck_ids(self, note, col=None):
        return [int(c.did) for c in note.cards()]

    def update_notes(self, notes, col=None):
        """One write for many notes — what the batch actually uses.

        Recorded into the same `updated` list as the singular form, because what every test
        here cares about is WHICH notes were persisted, not how many transactions it took.
        """
        for note in notes:
            self.update_note(note)

    def update_note(self, note, col=None):
        self.updated.append(note.id)

    def trash_media_files(self, filenames, col=None):
        self.trashed.extend(filenames)

    def media_still_referenced(self, filenames, col=None):
        return {name for name in filenames if name in self.still_referenced}

    def add_media_file(self, filename, data, col=None):
        self.media.append(filename)
        return filename

    # progress
    def surface(self) -> ProgressSurface:
        """A progress surface recording into ``progress``, whose Stop is ``cancel_after``."""
        fake = self

        class _Recorder(ProgressSurface):
            def start(self, total: int) -> None:
                fake.progress.append("start")

            def publish(self, done: int, total: int) -> None:
                fake.progress.append(f"{done}/{total}")

            def finish(self) -> None:
                fake.progress.append("finish")

            def cancelled(self) -> bool:
                fake._cancel_polls += 1
                return (
                    fake._cancel_after is not None
                    and fake._cancel_polls > fake._cancel_after
                )

        return _Recorder()

    # reviewer / timers
    def reviewing(self):
        return getattr(self, "in_review", False)

    def single_shot(self, milliseconds, callback):
        """Hold the callback instead of firing it, so a test drives the clock itself."""
        self.pending_timers.append(callback)

    def fire_timers(self):
        """Run whatever is waiting, once — the tick Anki's timer would have delivered."""
        waiting, self.pending_timers = self.pending_timers, []
        for callback in waiting:
            callback()

    def drain_timers(self, limit=5000):
        """Keep delivering ticks until nothing is waiting.

        Counts them, because the COUNT is the evidence a slice was deferred rather than called
        inline: a write-back that recurses finishes with zero ticks and an exhausted stack.
        """
        ticks = 0
        while self.pending_timers and ticks < limit:
            self.fire_timers()
            ticks += 1
        return ticks

    # threading
    def run_on_main(self, callback):
        self.run_on_main_calls += 1
        callback()

    def run_in_background(
        self, op, *, on_success, on_failure=None, label=None, uses_collection=True
    ):
        # `uses_collection` is recorded rather than ignored: a batch that stopped asking
        # for the collection thread is the difference between Anki staying usable and
        # Anki putting a modal window over itself for the length of the run.
        self.uses_collection = uses_collection
        try:
            on_success(op())
        except Exception as exc:  # mirror QueryOp routing
            if on_failure:
                on_failure(exc)


def patch_compat(monkeypatch, fake: FakeCompat) -> None:
    import omnia.plugins.intelligence.smart_notes.generation.batch as batch

    for name in (
        "get_note",
        "note_deck_ids",
        "update_note",
        "update_notes",
        "add_media_file",
        "trash_media_files",
        "media_still_referenced",
        "run_on_main",
        "run_in_background",
        "reviewing",
        "single_shot",
    ):
        monkeypatch.setattr(batch.write_back.anki_compat, name, getattr(fake, name))


def generator_for(settings: SmartNotesSettings) -> GenerationService:
    return GenerationService(StubHub(FakeLLMProvider(text="generated")))


def bare_generator() -> BatchGenerator:
    """A generator with no providers behind it, for tests that drive ``BatchWriteBack.apply`` directly."""
    return BatchGenerator(CannedService(), SmartNotesSettings())


def outcome_of(nid, *, blocked=0, field_failures=0, failed=False, **kw):
    """A ``NoteOutcome`` whose verdict is built from counts (fields named B0…, F0…)."""
    from omnia.plugins.intelligence.smart_notes.generation.batch.item import (
        NoteOutcome,
    )
    from omnia.plugins.intelligence.smart_notes.generation.records.gen_status import (
        GenerationStatus,
    )

    status = GenerationStatus(
        failed_fields=tuple(f"F{i}" for i in range(field_failures)),
        blocked_fields=tuple(f"B{i}" for i in range(blocked)),
        broken=failed,
    )
    return NoteOutcome(nid, status=status, **kw)


class CannedRun:
    """A :class:`NoteRun` stand-in that finishes in one empty round with a fixed triple."""

    def __init__(self, triple) -> None:
        self._triple = triple
        self.done = False

    def commit(self, outcomes) -> None:
        assert outcomes == []

    def finish(self):
        return self._triple


class CannedService:
    """A GenerationService stand-in: every note resolves at once to one canned triple.

    Lets a test drive the REAL cohort runner (gates, commit, outcome building, `BatchWriteBack.apply`)
    against an exact ``(results, blocked, failed)`` without standing up providers.
    """

    def __init__(self, results=(), blocked=(), failed=()) -> None:
        self._triple = (list(results), list(blocked), list(failed))
        self.materializers: list = []

    def make_run(self, config, fields, **kwargs):
        self.materializers.append(kwargs.get("materialize"))
        return CannedRun(self._triple)

    def works_for(self, run):
        run.done = True
        return []
