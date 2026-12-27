"""The work from old notes to tapes (:class:`TapesJob`). Pure; off the Qt thread.

Each sound is read once: its levels say where the lines are, a speech model hears the whole of it,
and the script is held against that. Then a text model chooses the phrases and the titles. Nothing
touches the collection.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass, replace
from pathlib import Path
from typing import ClassVar, Optional

from omnia.core.components.logs import get_logger
from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.intelligence.providers.stt.provider import STTProvider
from omnia.core.intelligence.speech.recordings import WavFile
from omnia.core.language.i18n import Text, text_of
from omnia.core.system.native_runtimes.audio_codec.film import (
    FilmCancelledError,
    FilmTool,
    SoundLevels,
    SoundRequest,
)
from omnia.plugins.samples.sample.dictation_notebook.add_tapes.cutting import (
    PauseCutter,
    ScriptCheck,
)
from omnia.plugins.samples.sample.dictation_notebook.add_tapes.making.draft import (
    DraftLine,
    TapeDraft,
    TapesDraft,
)
from omnia.plugins.samples.sample.dictation_notebook.add_tapes.phrasing import (
    PhraseRule,
    PhraseWriter,
    TextGenerator,
)
from omnia.plugins.samples.sample.dictation_notebook.add_tapes.reading import (
    LetteredRows,
    OldTape,
)

logger = get_logger("add_tapes")

CUTTING = Text(
    "Finding the lines in each sound", "Đang tìm các câu trong từng âm thanh"
)
HEARING = Text("The speech model is listening", "Model giọng nói đang nghe")
CHOOSING = Text("Choosing the key phrases", "Đang chọn các cụm từ chính")

NO_SOUND = Text("its sound is not in your media", "không có âm thanh trong media")
NOT_CUT = Text(
    "its lines could not be told apart in the sound",
    "không tách được các câu trong âm thanh",
)
NOT_COMPARED = Text(
    "The texts were not compared with the sounds ({reason}).",
    "Chưa so lời với âm thanh ({reason}).",
)
SWITCHED_OFF = Text("switched off", "đã tắt")
NO_SPEECH_MODEL = Text("no speech model", "chưa có model giọng nói")
BY_RULE = Text(
    "The key phrases were chosen by a simple rule and the tapes have no titles ({reason}).",
    "Các cụm từ chính được chọn theo quy tắc đơn giản và băng chưa có tiêu đề ({reason}).",
)
NO_TEXT_MODEL = Text("no text model", "chưa có model văn bản")


@dataclass(frozen=True)
class Models:
    """Who hears and who chooses; None where there is nobody. ``compare``: whether to hear."""

    stt: Optional[STTProvider] = None
    llm: Optional[TextGenerator] = None
    compare: bool = True


class TapesJob:
    """Makes the tapes of old notes.

    Args:
        tapes: What the old notes hold.
        media: The folder of their sounds.
        folder: Where the WAVs go, the draft's own.
        tool: Reads the sounds.
        models: The speech model and the text model.
        progress: Told the stage, how many are done, of how many.
        cancelled: Polled between two steps; True stops the work.
    """

    #: Sounds read at a time, so that Stop is heard soon.
    _BATCH: ClassVar[int] = 20

    def __init__(
        self,
        tapes: Sequence[OldTape],
        media: Path,
        folder: Path,
        tool: FilmTool,
        models: Models,
        *,
        progress: Callable[[Text, int, int], None] = lambda _stage, _done, _all: None,
        cancelled: Callable[[], bool] = lambda: False,
    ) -> None:
        self._old = tapes
        self._media = media
        self._tool = tool
        self._models = models
        self._progress = progress
        self._cancelled = cancelled
        self._draft = TapesDraft(folder)

    def run(self) -> TapesDraft:
        """The draft.

        Raises:
            FilmCancelledError: The learner stopped it.
            ProviderError: The sounds could not be read.
        """
        self._draft.tapes = self._cut()
        self._compare()
        self._choose()
        return self._draft

    def _check(self) -> None:
        if self._cancelled():
            raise FilmCancelledError

    # --- the lines in the sounds -------------------------------------------------------------
    def _cut(self) -> list[TapeDraft]:
        made: list[TapeDraft] = []
        for at in range(0, len(self._old), self._BATCH):
            self._check()
            self._progress(CUTTING, at, len(self._old))
            batch = self._old[at : at + self._BATCH]
            there = [old for old in batch if (self._media / old.sound).is_file()]
            requests = [
                SoundRequest(
                    self._media / old.sound, self._draft.folder / f"{old.note_id}.wav"
                )
                for old in there
            ]
            levels = dict(
                zip(
                    [o.note_id for o in there], self._tool.sounds(requests), strict=True
                )
            )
            made += [self._tape(old, levels.get(old.note_id)) for old in batch]
        return made

    @staticmethod
    def _tape(old: OldTape, levels: Optional[SoundLevels]) -> TapeDraft:
        if levels is None:
            return TapeDraft(old, problem=NO_SOUND)
        times = PauseCutter(levels).sentences(len(old.lines))
        if times is None:
            return TapeDraft(old, problem=NOT_CUT)
        lines = (
            DraftLine(x.letter, x.text, x.vi, start, end, PhraseRule.find(x.text))
            for x, (start, end) in zip(old.lines, times, strict=True)
        )
        return TapeDraft(old, tuple(lines))

    # --- the words in the sounds -------------------------------------------------------------
    def _compare(self) -> None:
        """Hear every tape that was cut; a model that fails ends it, and the rest stays."""
        stt = self._models.stt
        if not self._models.compare or stt is None:
            why = NO_SPEECH_MODEL if self._models.compare else SWITCHED_OFF
            self._draft.remarks.append(NOT_COMPARED.format(reason=why))
            return
        tapes, total = self._draft.tapes, len(self._draft.tapes)
        for at, tape in enumerate(tapes):
            self._check()
            self._progress(HEARING, at, total)
            if tape.problem is not None:
                continue
            try:
                lines = self._heard(stt, tape)
            except ProviderError as exc:
                logger.warning("add_tapes: the sounds are not compared: %s", exc)
                self._draft.remarks.append(NOT_COMPARED.format(reason=text_of(exc)))
                return
            tapes[at] = replace(tape, lines=lines)

    def _heard(self, stt: STTProvider, tape: TapeDraft) -> tuple[DraftLine, ...]:
        """The lines of ``tape``, each with what the sound says where that is something else.

        A line that differs is heard once more by itself: a word lost between two others is found
        then, and the learner is asked about fewer.
        """
        path = self._draft.sound_of(tape)
        whole = stt.transcribe(path.read_bytes(), mime="audio/wav", language="en").text
        differs = ScriptCheck.differs({x.letter: x.text for x in tape.lines}, whole)
        lines = list(tape.lines)
        for at, line in enumerate(lines):
            if line.letter not in differs:
                continue
            self._check()
            alone = WavFile(path).between(line.start, line.end)
            said = stt.transcribe(alone, mime="audio/wav", language="en").text
            if said.strip() and not ScriptCheck.same(line.text, said):
                lines[at] = replace(line, heard=LetteredRows.tidy(said))
        return tuple(lines)

    # --- the phrases and the titles ----------------------------------------------------------
    def _choose(self) -> None:
        """Ask the text model; where it says nothing usable the rule's phrase stays."""
        llm, ready = self._models.llm, self._draft.ready
        if llm is None:
            self._draft.remarks.append(BY_RULE.format(reason=NO_TEXT_MODEL))
            return
        scripts = [{x.letter: x.text for x in tape.lines} for tape in ready]
        self._progress(CHOOSING, 0, len(ready))
        try:
            named = PhraseWriter(llm, check=self._check).write(
                scripts, lambda done, total: self._progress(CHOOSING, done, total)
            )
        except ProviderError as exc:
            logger.warning("add_tapes: no phrases were chosen: %s", exc)
            self._draft.remarks.append(BY_RULE.format(reason=text_of(exc)))
            return
        chosen = {
            tape.old.note_id: replace(
                tape,
                title=one.title,
                lines=tuple(
                    replace(x, phrases=one.phrases.get(x.letter) or x.phrases)
                    for x in tape.lines
                ),
            )
            for tape, one in zip(ready, named, strict=True)
        }
        self._draft.tapes = [chosen.get(t.old.note_id, t) for t in self._draft.tapes]
