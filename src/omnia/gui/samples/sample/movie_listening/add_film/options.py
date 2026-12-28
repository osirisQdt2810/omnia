"""The choices of one row (:class:`Options`), and those a film brings for its lines
(:class:`LineOptions`). Pure."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Optional

from omnia.core.language.i18n import t
from omnia.plugins.samples.sample.movie_listening.add_film.making.request import (
    FILE,
    MODEL,
    NONE,
    LineSource,
)
from omnia.plugins.samples.sample.movie_listening.add_film.making.sources import (
    ENGLISH,
    OTHER,
    VIETNAMESE,
    FoundSubtitle,
)


@dataclass(frozen=True)
class Option:
    """One choice.

    Attributes:
        key: What the page calls it.
        name: What it is.
        hint: What it means, in a few words; ``""``: the row says it as it is drawn.
        value: What a request takes.
    """

    key: str
    name: str
    hint: str
    value: Any


class Options:
    """The choices of one row, one of them chosen.

    Args:
        options: The choices, in order.
        chosen: The key of the one chosen; the first when there is no such.
    """

    def __init__(self, options: Sequence[Option], chosen: str = "") -> None:
        self._options = list(options)
        self._chosen = options[0].key if options else ""
        self.choose(chosen)

    @property
    def value(self) -> Any:
        """What the one chosen stands for; None when there is nothing to choose."""
        return next((o.value for o in self._options if o.key == self._chosen), None)

    @property
    def chosen(self) -> str:
        """The key of the one chosen."""
        return self._chosen

    def __len__(self) -> int:
        return len(self._options)

    def choose(self, key: str) -> None:
        """Choose ``key``; one that is not there changes nothing."""
        if any(option.key == key for option in self._options):
            self._chosen = key

    def add_first(self, option: Option) -> None:
        """Put ``option`` before the others and choose it, in the place of one that stands for
        the same."""
        rest = [o for o in self._options if o.value != option.value]
        self._options = [option, *rest]
        self._chosen = option.key

    def payload(self, hints: Optional[dict[str, str]] = None) -> dict[str, Any]:
        """What the page draws; ``hints`` by key stand in for the options' own."""
        said = hints or {}
        return {
            "chosen": self._chosen,
            "options": [
                {"key": o.key, "name": o.name, "hint": said.get(o.key, o.hint)}
                for o in self._options
            ],
        }


class LineOptions(Options):
    """Where one language's lines may come from: what the film brings, a model, a file.

    Args:
        found: The film's subtitles.
        languages: Those offered, the one it is about first.
        others: What there is besides a subtitle.
        otherwise: The key of the one chosen when the film brings nothing sure.
    """

    def __init__(
        self,
        found: Sequence[FoundSubtitle],
        languages: Sequence[str],
        others: Sequence[Option],
        otherwise: str,
    ) -> None:
        subtitles = [
            self._subtitle(subtitle)
            for language in languages
            for subtitle in found
            if subtitle.language == language
        ]
        # A subtitle in a language nobody could tell is offered, never chosen for the learner.
        sure = any(subtitle.language == languages[0] for subtitle in found)
        super().__init__([*subtitles, *others], subtitles[0].key if sure else otherwise)
        self._picked = 0

    @classmethod
    def english(cls, found: Sequence[FoundSubtitle]) -> LineOptions:
        """The English lines': a speech model can always write them."""
        listens = t("A model listens", "Model nghe và viết")
        others = [Option(MODEL, listens, "", LineSource(MODEL))]
        return cls(found, (ENGLISH, OTHER), others, MODEL)

    @classmethod
    def vietnamese(
        cls, found: Sequence[FoundSubtitle], *, translates: bool
    ) -> LineOptions:
        """The Vietnamese lines': a text model can write them (``translates``: there is one), or
        there are none."""
        others = [
            Option(MODEL, t("A model translates", "Model dịch"), "", LineSource(MODEL)),
            Option(
                NONE,
                t("No Vietnamese", "Không có tiếng Việt"),
                t("English only", "chỉ tiếng Anh"),
                LineSource(NONE),
            ),
        ]
        return cls(found, (VIETNAMESE,), others, MODEL if translates else NONE)

    @property
    def by_subtitle(self) -> bool:
        """Whether the lines come from a subtitle."""
        source = self.value
        return isinstance(source, LineSource) and source.kind not in (MODEL, NONE)

    def pick(self, path: Path) -> None:
        """Take the subtitle file at ``path``."""
        self._picked += 1
        self.add_first(
            Option(
                f"picked{self._picked}",
                t("Subtitle file", "File phụ đề"),
                path.name,
                LineSource(FILE, path=path),
            )
        )

    @staticmethod
    def _subtitle(subtitle: FoundSubtitle) -> Option:
        source = subtitle.source
        if source.kind == FILE:
            key, name = f"file:{subtitle.name}", t("Subtitle file", "File phụ đề")
        else:
            key = f"track:{source.track}"
            name = t("Subtitle in the file", "Phụ đề trong file")
        return Option(key, name, subtitle.name, source)
