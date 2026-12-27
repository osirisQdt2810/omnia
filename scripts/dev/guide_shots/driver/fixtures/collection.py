"""The synthetic cards a guide's pictures show (:class:`SyntheticCollection`).

Everything comes from the shot list: note types it describes, samples installed through the
Sample Library's own installer, notes whose fields it spells out. Nothing is read from any real
collection; every deck sits under ``Omnia demo::`` unless the list names its deck.

Before each shot the guide's deck is dealt anew with only the notes that shot studies, as new
cards, overdue reviews, or reviews with a forged FSRS memory (a stability and the recall it has
today), as each note says. A shot therefore always starts on the same card in the same state,
however the previous one ended: answered, flipped or mid-recording. FSRS is on exactly for the
lists whose notes carry a memory, so every other list's intervals read as they always did.
What a list makes lasts for its own shots: the note types, a sample's included, and what was
written into the collection's config go before the next list, so a picture is the same whether its
list runs alone or after others.
"""

from __future__ import annotations

import io
import math
import struct
import time
import wave
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from scripts.dev.guide_shots.driver.fixtures.old_samples import OldSamples
from scripts.dev.guide_shots.shot_list import (
    MemorySpec,
    NoteSpec,
    NoteTypeSpec,
    ShotList,
)

#: Every synthetic deck sits under this one.
DECK_ROOT = "Omnia demo"
#: Anki card types/queues for a review card.
_REVIEW = 2
_SECONDS_PER_DAY = 86_400
_GOOD = 3
#: The ids dealt cards get, from one shot to the next (a fixed day in 2020, in epoch ms).
_FIRST_CARD_ID = 1_600_000_000_000
#: Media a tone cannot stand for: ``harbour-light.webm``, the film scene of the Movie Listening
#: pictures, is a drawing made for them (nothing of a real film), silent and 35 s long.
_MEDIA = Path(__file__).parent / "media"
#: The tone written for a media file a note references: a soft A for half a second.
_TONE_HZ, _TONE_SECONDS, _TONE_RATE = 440.0, 0.5, 16000
#: The forgetting curve's decay a forged memory is dated with, and written onto its card: the
#: FSRS-4.5 curve, which Memory Stages also reads for a card that carries no decay.
FORGED_DECAY = 0.5


class SyntheticCollection:
    """Creates a list's note types, samples and media, and deals its deck per shot."""

    def __init__(
        self,
        col: Any,
        samples_root: Path,
        repo: Any = None,
        old_samples: OldSamples | None = None,
    ) -> None:
        """Args:
        col: The scratch collection.
        samples_root: The bundled samples' folder.
        old_samples: Where a list that names a commit finds its samples.
        repo: Omnia's configuration repository, where a sample's install is finished (its
            Memory Stages roles, Voice Answer fields and install record); None: not finished.
        """
        self._col = col
        self._samples_root = samples_root
        self._repo = repo
        self._old_samples = old_samples
        #: The samples folder the current list installs from.
        self._from = samples_root
        self._installed: set[str] = set()
        #: Every deck dealt so far, removed before the next deal.
        self._dealt: set[str] = {DECK_ROOT}
        #: The notes of the last deal: their ids, by key.
        self.notes: dict[str, int] = {}
        #: The note types and the collection config the run began with.
        self._began: tuple[set[int], dict[str, Any]] | None = None

    def prepare(self, shots: ShotList) -> None:
        """Make what every shot of ``shots`` needs: note types, samples, media, FSRS or not,
        and its collection config, once what the previous list made is gone."""
        self._begin_again()
        self._col.set_config("fsrs", any(note.memory for note in shots.notes))
        for key, value in shots.collection_config.items():
            self._col.set_config(key, value)
        self._from = self._samples_root
        if shots.samples_at and self._old_samples is not None:
            self._from = self._old_samples.root(shots.samples_at)
        for sample_id in shots.samples:
            self.install_sample(sample_id)
        for spec in shots.note_types:
            self.note_type(spec)
        for name in shots.media:
            if not self._col.media.have(name):
                self._col.media.write_data(name, self.media(name))

    def _begin_again(self) -> None:
        """Take away the note types (their notes with them) and the collection config the
        previous list left: a feature reads both, and would show another guide's."""
        types = {int(entry.id) for entry in self._col.models.all_names_and_ids()}
        config = dict(self._col.all_config())
        if self._began is None:
            self._began = (types, config)
            return
        own_types, own_config = self._began
        for notetype_id in sorted(types - own_types):
            self._col.models.remove(notetype_id)
        for key in config.keys() - own_config.keys():
            self._col.remove_config(key)
        for key, value in own_config.items():
            if config.get(key) != value:
                self._col.set_config(key, value)
        self._installed.clear()

    def note_type(self, spec: NoteTypeSpec) -> int:
        """The id of note type ``spec``, created when the collection has none by its name.

        Raises:
            ValueError: One of that name exists with other fields (another list's).
        """
        models = self._col.models
        existing = models.by_name(spec.name)
        if existing is not None:
            fields = tuple(field["name"] for field in existing["flds"])
            if fields != spec.fields:
                raise ValueError(
                    f"a note type {spec.name!r} already has the fields {fields}: give this "
                    "list's another name"
                )
            return int(existing["id"])
        model = models.new(spec.name)
        for name in spec.fields:
            models.add_field(model, models.new_field(name))
        for template in spec.templates:
            card = models.new_template(template.name)
            card["qfmt"], card["afmt"] = template.front, template.back
            models.add_template(model, card)
        if spec.css:
            model["css"] = spec.css
        models.add(model)
        return int(models.by_name(spec.name)["id"])

    def install_sample(self, sample_id: str) -> None:
        """Install a sample as its Install button does, once: the note type, then the rest.

        The collection half is the Sample Library's installer; the rest is the library's own
        finish step (its tools, the Memory Stages roles and Voice Answer fields it hands over,
        the install record), so the sample's cards show what an installed sample's do. A
        bundle installs its members in its order, then records itself (ADR-107).

        Raises:
            KeyError: No sample has that id.
        """
        if sample_id in self._installed:
            return
        from omnia.plugins.samples.library.catalog import SampleCatalog
        from omnia.plugins.samples.library.install.installer import (
            InstallMode,
            SampleInstaller,
        )

        catalog = SampleCatalog(self._from)
        sample = catalog.get(sample_id)
        if sample is None:
            raise KeyError(f"no sample {sample_id!r}")
        if sample.is_bundle:
            for member in catalog.members(sample):
                self.install_sample(member.id)
            if self._repo is not None:
                self._library(catalog).record_bundle(sample)
            self._installed.add(sample_id)
            return
        installer = SampleInstaller(sample)
        if InstallMode.CREATE in installer.modes(self._col):
            plan = installer.plan(self._col, InstallMode.CREATE)
            installer.apply(self._col, plan)
            if self._repo is not None:
                self._finish(catalog, sample, plan)
        self._installed.add(sample_id)

    def _finish(self, catalog: Any, sample: Any, plan: Any) -> None:
        """The Sample Library's finish step, as after its Install button's collection op."""
        library = self._library(catalog)
        library.finish(sample, plan, library.tool_plan(sample))

    def _library(self, catalog: Any) -> Any:
        """The Sample Library over this list's repository, as its Install button finds it."""
        from omnia import addon_user_files_dir
        from omnia.plugins.samples.library.install.coordinator import (
            SampleLibrary,
        )
        from omnia.plugins.samples.library.install.tools import UserToolFolder

        return SampleLibrary.build(
            self._repo, catalog, UserToolFolder(addon_user_files_dir() / "tools")
        )

    @staticmethod
    def deck_name(shots: ShotList) -> str:
        """The full name of the deck ``shots``' notes are dealt into."""
        return shots.deck.name or f"{DECK_ROOT}::{shots.guide.replace('/', '::')}"

    def deal(self, shots: ShotList, keys: Sequence[str]) -> int:
        """Deal the guide's deck anew with the notes ``keys``, in order; return its id."""
        name = self.deck_name(shots)
        # Every synthetic deck goes, the previous lists' too: the cards dealt next take the
        # same stable ids (see _stable_id).
        for dealt in sorted(self._dealt):
            old = self._col.decks.id_for_name(dealt)
            if old:
                self._col.decks.remove([old])
        self._dealt.add(name.split("::")[0])
        deck_id = int(self._col.decks.id(name))
        if shots.deck.description:
            deck = self._col.decks.get(deck_id)
            deck["desc"] = shots.deck.description
            self._col.decks.save(deck)
        # The card's own sounds never play: a picture needs no audio, and a reader's speakers
        # should not sound while the harness runs.
        config = self._col.decks.config_dict_for_deck_id(deck_id)
        config["autoplay"] = False
        self._col.decks.update_config(config)
        serial = 0
        self.notes = {}
        for number, key in enumerate(keys, start=1):
            spec = shots.note(key)
            note = self._col.new_note(self._col.models.by_name(spec.note_type))
            for field, value in spec.fields.items():
                note[field] = value
            note.tags = list(spec.tags)
            self._col.add_note(note, deck_id)
            card_ids = list(note.card_ids())
            self.notes[key] = self._stable_note_id(int(note.id), number)
            stable_ids = []
            for card_id in card_ids:
                serial += 1
                self._stable_id(card_id, serial)
                stable_ids.append(_FIRST_CARD_ID + serial)
                card = self._col.get_card(stable_ids[-1])
                if spec.overdue is not None:
                    self.forge_overdue(card, *spec.overdue)
                elif spec.memory is not None:
                    self.forge_memory(card, spec.memory)
            if spec.suspended:
                self._col.sched.suspend_cards(stable_ids)
            else:
                set_aside = self.set_aside(spec, self._template_names(stable_ids))
                if set_aside:
                    self._col.sched.suspend_cards(set_aside)
        return deck_id

    @staticmethod
    def set_aside(spec: NoteSpec, cards: Mapping[int, str]) -> list[int]:
        """The cards of ``cards`` (id -> template name) that ``spec`` does not study.

        None when the note is studied whole (no ``templates``) or names every template its
        cards have.
        """
        if not spec.templates:
            return []
        return [card for card, name in cards.items() if name not in spec.templates]

    def _template_names(self, card_ids: Sequence[int]) -> dict[int, str]:
        """Each card's template name, by card id."""
        return {
            card_id: str(self._col.get_card(card_id).template()["name"])
            for card_id in card_ids
        }

    def _stable_id(self, card_id: int, serial: int) -> None:
        """Give a dealt card the same id in every shot.

        Anki fuzzes an interval with a seed taken from the card's id, and a new card's id is
        the time it was added: without this, the Easy button reads 3d in one picture and 4d
        in the next. The deck is dealt anew each shot, so the old card is gone first; its
        reviews are not (Anki keeps the revlog of a deleted card), and they would be read as
        this card's, so they go too.
        """
        stable = _FIRST_CARD_ID + serial
        self._col.db.execute("delete from revlog where cid = ?", stable)
        self._col.db.execute("update cards set id = ? where id = ?", stable, card_id)

    def _stable_note_id(self, note_id: int, number: int) -> int:
        """Give a dealt note the same id in every shot (a preview names notes by id)."""
        stable = _FIRST_CARD_ID + number
        self._col.db.execute("update notes set id = ? where id = ?", stable, note_id)
        self._col.db.execute("update cards set nid = ? where nid = ?", stable, note_id)
        return stable

    def forge_overdue(self, card: Any, interval: int, late: int) -> None:
        """Make ``card`` a review card ``late`` days past its ``interval``-day due date.

        Overdue Guard measures lateness from the last review, read from the revlog (whose row
        id is the review time); the card's ``mod`` is restamped on every update, so the review
        is written there. The same forging as the real-Qt smoke's.
        """
        card.type = card.queue = _REVIEW
        card.ivl = interval
        card.due = self._col.sched.today - late
        card.reps = 5
        card.factor = 2500
        self._col.update_card(card)
        self._log_review(card.id, interval, interval + late)

    def forge_memory(self, card: Any, memory: MemorySpec) -> None:
        """Make ``card`` a review whose FSRS memory gives ``memory.recall`` today.

        The stability and difficulty are written as its memory state and its last review is
        dated :meth:`elapsed_days` ago (on the card, and in the revlog). Its interval is the
        stability, rounded; it is due today whatever that says, so the shot studies it.
        """
        from anki.cards import FSRSMemoryState

        elapsed = self.elapsed_days(memory.recall, memory.stability)
        interval = max(1, round(memory.stability))
        card.type = card.queue = _REVIEW
        card.ivl = interval
        card.due = self._col.sched.today
        card.reps = 5
        card.factor = 2500
        card.memory_state = FSRSMemoryState(
            stability=memory.stability, difficulty=memory.difficulty
        )
        card.decay = FORGED_DECAY
        card.last_review_time = int(time.time() - elapsed * _SECONDS_PER_DAY)
        self._col.update_card(card)
        self._log_review(card.id, interval, elapsed)

    @staticmethod
    def elapsed_days(
        recall: float, stability: float, decay: float = FORGED_DECAY
    ) -> float:
        """Days since the last review at which a ``stability``-day memory recalls ``recall``.

        The FSRS forgetting curve, ``R = (1 + factor * t / S) ** -decay`` with
        ``factor = 0.9 ** (-1 / decay) - 1``, solved for ``t``.
        """
        factor = 0.9 ** (-1.0 / decay) - 1.0
        return float(stability * (recall ** (-1.0 / decay) - 1.0) / factor)

    def _log_review(self, card_id: int, interval: int, days_ago: float) -> None:
        """A Good review of ``card_id`` ``days_ago`` days ago, with ``interval`` as its result."""
        reviewed_ms = int((time.time() - days_ago * _SECONDS_PER_DAY) * 1000)
        # revlog: id(=review time ms), cid, usn, ease, ivl, lastIvl, factor, time, type.
        self._col.db.execute(
            "insert or replace into revlog values (?,?,?,?,?,?,?,?,?)",
            reviewed_ms,
            card_id,
            -1,
            _GOOD,
            interval,
            5,
            2500,
            8000,
            0,
        )

    @classmethod
    def media(cls, name: str) -> bytes:
        """The file ``name`` kept in :data:`_MEDIA`, else :meth:`tone`."""
        kept = _MEDIA / name
        return kept.read_bytes() if kept.is_file() else cls.tone()

    @staticmethod
    def tone() -> bytes:
        """Half a second of a soft 440 Hz tone, as a mono 16-bit WAV."""
        frames = b"".join(
            struct.pack(
                "<h", int(6000 * math.sin(2 * math.pi * _TONE_HZ * i / _TONE_RATE))
            )
            for i in range(int(_TONE_RATE * _TONE_SECONDS))
        )
        buffer = io.BytesIO()
        with wave.open(buffer, "wb") as out:
            out.setnchannels(1)
            out.setsampwidth(2)
            out.setframerate(_TONE_RATE)
            out.writeframes(frames)
        return buffer.getvalue()
