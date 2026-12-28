"""The scenes made, as a sheet to look over (:class:`SceneSheet`): what the sound check found in
each, and which are to be added. Pure.

A scene that failed starts unticked and says why; the learner may still tick it. A line with
something against it is marked in its scene, and the card marks it too once added.
"""

from __future__ import annotations

from typing import Any, Optional

from omnia.core.language.i18n import t, tr
from omnia.core.language.notes.tables import clock
from omnia.gui.samples.sample.movie_listening.add_film.wording import Wording
from omnia.plugins.samples.sample.movie_listening.add_film.making.draft import (
    DraftScene,
    FilmDraft,
)


class SceneSheet:
    """One draft's scenes and their ticks.

    Args:
        draft: The scenes made.
    """

    def __init__(self, draft: FilmDraft) -> None:
        self.draft = draft
        self._words = Wording.of(draft.request.film)
        self._kept = {made.number for made in draft.scenes if made.offered}

    def scene(self, number: int) -> Optional[DraftScene]:
        """The scene ``number``, or None: there is no such."""
        return next((s for s in self.draft.scenes if s.number == number), None)

    def tick(self, number: int, on: bool) -> None:
        """Keep the scene ``number``, or leave it out."""
        if self.scene(number) is None:
            return
        if on:
            self._kept.add(number)
        else:
            self._kept.discard(number)

    def chosen(self) -> list[DraftScene]:
        """The scenes ticked, in film order."""
        return [made for made in self.draft.scenes if made.number in self._kept]

    # --- what the page draws ------------------------------------------------------------------
    def payload(self) -> dict[str, Any]:
        """The step's state."""
        scenes, words = self.draft.scenes, self._words
        look = sum(1 for made in scenes if made.report.flagged or made.reasons)
        failed = sum(1 for made in scenes if made.report.failed)
        some = words.count(len(scenes))
        head = words.found if look else words.fine
        return {
            "talk": self.draft.request.talk,
            "name": self.draft.request.name,
            "head": tr(head.format(some=some, look=look)),
            "look": look,
            "remarks": [
                *([tr(words.failed.format(failed=failed))] if failed else []),
                *(tr(remark) for remark in self.draft.remarks),
            ],
            "press": tr(words.press),
            "scenes": [self._scene(made) for made in scenes],
            **self.ticks(),
        }

    def ticks(self) -> dict[str, Any]:
        """Which scenes are ticked, and what the button says of them."""
        chosen = self.chosen()
        return {
            "kept": [made.number for made in chosen],
            "add": tr(
                self._words.add.format(
                    some=self._words.count(len(chosen)),
                    size=round(FilmDraft.weight(chosen), 1),
                )
            ),
        }

    def _scene(self, made: DraftScene) -> dict[str, Any]:
        scene, against = made.scene, made.report.by_line()
        return {
            "number": made.number,
            # A scene nobody named is told by how it begins.
            "title": scene.title or f"“{scene.lines[0].text}”",
            "about": scene.about if scene.title else "",
            "at": clock(scene.start, tenths=False),
            "length": clock(scene.length, tenths=False),
            "look": made.report.flagged or bool(made.reasons),
            "failed": made.report.failed,
            "why": self._why(made),
            "reasons": [tr(reason) for reason in made.reasons],
            "sound": made.clip.suffix == ".mp3",
            "lines": [
                {
                    "from": round(max(0.0, line.start - scene.start), 2),
                    "at": clock(line.start, tenths=False),
                    "text": line.text,
                    "vi": line.vi,
                    "why": tr(against[number]) if number in against else "",
                }
                for number, line in enumerate(scene.lines)
            ],
        }

    @staticmethod
    def _why(made: DraftScene) -> str:
        """Why to look at a scene, in a few words; ``""``: there is no reason to."""
        if made.reasons:
            return tr(made.reasons[0])
        lines = len(made.report.by_line())
        if lines == 1:
            return t("1 line to look at", "1 câu cần xem lại")
        if lines:
            return t("{count} lines to look at", "{count} câu cần xem lại", count=lines)
        return ""
