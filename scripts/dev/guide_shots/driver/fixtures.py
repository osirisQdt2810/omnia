"""The synthetic cards a guide's pictures show (:class:`SyntheticCollection`).

Everything comes from the shot list: note types it describes, samples installed through the
Sample Library's own installer, notes whose fields it spells out. Nothing is read from any real
collection, and every deck sits under ``Omnia demo::``.

Before each shot the guide's deck is dealt anew with only the notes that shot studies, as new
cards (or overdue reviews, when a note says so). A shot therefore always starts on the same
card in the same state, however the previous one ended: answered, flipped or mid-recording.
"""

from __future__ import annotations

import io
import math
import struct
import time
import wave
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from scripts.dev.guide_shots.shot_list import NoteTypeSpec, ShotList

#: Every synthetic deck sits under this one.
DECK_ROOT = "Omnia demo"
#: Anki card types/queues for a review card.
_REVIEW = 2
_SECONDS_PER_DAY = 86_400
_GOOD = 3
#: The ids dealt cards get, from one shot to the next (a fixed day in 2020, in epoch ms).
_FIRST_CARD_ID = 1_600_000_000_000
#: The tone written for a media file a note references: a soft A for half a second.
_TONE_HZ, _TONE_SECONDS, _TONE_RATE = 440.0, 0.5, 16000


class SyntheticCollection:
    """Creates a list's note types, samples and media, and deals its deck per shot."""

    def __init__(self, col: Any, samples_root: Path) -> None:
        self._col = col
        self._samples_root = samples_root
        self._installed: set[str] = set()

    def prepare(self, shots: ShotList) -> None:
        """Make what every shot of ``shots`` needs: note types, samples, media."""
        for sample_id in shots.samples:
            self.install_sample(sample_id)
        for spec in shots.note_types:
            self.note_type(spec)
        for name in shots.media:
            if not self._col.media.have(name):
                self._col.media.write_data(name, self.tone())

    def note_type(self, spec: NoteTypeSpec) -> int:
        """The id of note type ``spec``, created when the collection has none by its name."""
        models = self._col.models
        existing = models.by_name(spec.name)
        if existing is not None:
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
        """Install a sample's note type through the Sample Library's own installer, once.

        Raises:
            KeyError: No sample has that id.
        """
        if sample_id in self._installed:
            return
        from omnia.plugins.samples.sample_library.domain.catalog import SampleCatalog
        from omnia.plugins.samples.sample_library.services.installer import (
            InstallMode,
            SampleInstaller,
        )

        sample = SampleCatalog(self._samples_root).get(sample_id)
        if sample is None:
            raise KeyError(f"no sample {sample_id!r}")
        installer = SampleInstaller(sample)
        if InstallMode.CREATE in installer.modes(self._col):
            installer.apply(self._col, installer.plan(self._col, InstallMode.CREATE))
        self._installed.add(sample_id)

    def deal(self, shots: ShotList, keys: Sequence[str]) -> int:
        """Deal the guide's deck anew with the notes ``keys``, in order; return its id."""
        name = f"{DECK_ROOT}::{shots.guide.replace('/', '::')}"
        # Every synthetic deck goes, the previous list's too: the cards dealt next take the
        # same stable ids (see _stable_id).
        old = self._col.decks.id_for_name(DECK_ROOT)
        if old:
            self._col.decks.remove([old])
        deck_id = int(self._col.decks.id(name))
        # The card's own sounds never play: a picture needs no audio, and a reader's speakers
        # should not sound while the harness runs.
        config = self._col.decks.config_dict_for_deck_id(deck_id)
        config["autoplay"] = False
        self._col.decks.update_config(config)
        serial = 0
        for key in keys:
            spec = shots.note(key)
            note = self._col.new_note(self._col.models.by_name(spec.note_type))
            for field, value in spec.fields.items():
                note[field] = value
            note.tags = list(spec.tags)
            self._col.add_note(note, deck_id)
            for card_id in note.card_ids():
                serial += 1
                self._stable_id(card_id, serial)
            if spec.overdue is not None:
                for card in note.cards():
                    self.forge_overdue(card, *spec.overdue)
        return deck_id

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
        reviewed_ms = int((time.time() - (interval + late) * _SECONDS_PER_DAY) * 1000)
        # revlog: id(=review time ms), cid, usn, ease, ivl, lastIvl, factor, time, type.
        self._col.db.execute(
            "insert or replace into revlog values (?,?,?,?,?,?,?,?,?)",
            reviewed_ms,
            card.id,
            -1,
            _GOOD,
            interval,
            5,
            2500,
            8000,
            0,
        )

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
