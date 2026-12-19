"""A setting's ⓘ explanation, in short titled sections of bullets (:class:`Help`).

Every setting's ⓘ reads the same way: **What it is** · **What it's for** · **Formula** (only when
there is one) · **Example** · **Details** · **Watch out**, each a few short bullets, one idea per
bullet. :class:`Help` builds that text from bullet pairs, so the English and the Vietnamese
halves always have the same sections and the same bullets, and it IS a :class:`~.text.Text`
(``Field(description=Help(...))`` goes wherever a pair went).

The text it builds is plain lines, a section title on its own line and each bullet after it on
a line starting with ``•``::

    What it is
    • The pause before the card flips.
    What it's for
    • Time to read the question.

which is what the shared ⓘ (``gui/shell/kit/web/info-marker.js``) draws as bold titles over
their bullets, and what a row's one line of help is taken from (its first bullet).
:meth:`Help.sections` reads such a text back, in either language.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any, ClassVar, Optional, Union, cast

from omnia.core.language.i18n.text import Text, tr

#: One section's bullets: a single pair, or several in order.
Bullets = Union[Text, tuple[Text, ...]]

#: A bullet line's mark.
BULLET = "•"


class Help(Text):
    """A setting's explanation in titled sections, built from bullet pairs.

    ``what`` and ``why`` are required; every other section is left out when it has no bullet.
    Each argument is one :class:`Text` bullet or a tuple of them.

    Example::

        Help(
            what=Text("The pause before the card flips.", "Khoảng chờ trước khi thẻ lật."),
            why=Text("Time to read the question.", "Thời gian để đọc câu hỏi."),
        )
    """

    #: Each section's keyword and title, in the order they are written.
    TITLES: ClassVar[tuple[tuple[str, Text], ...]] = (
        # The two kept lines: short ⓘ titles, not the guides' "Đây là gì" (STANDARD_VI).
        ("what", Text("What it is", "Là gì")),  # i18n: keep
        ("why", Text("What it's for", "Để làm gì")),  # i18n: keep
        ("formula", Text("Formula", "Công thức")),
        ("example", Text("Example", "Ví dụ")),
        ("details", Text("Details", "Chi tiết")),
        ("watch_out", Text("Watch out", "Lưu ý")),
    )

    def __new__(
        cls,
        *,
        what: Bullets,
        why: Bullets,
        formula: Bullets = (),
        example: Bullets = (),
        details: Bullets = (),
        watch_out: Bullets = (),
    ) -> Help:
        given = {
            "what": what,
            "why": why,
            "formula": formula,
            "example": example,
            "details": details,
            "watch_out": watch_out,
        }
        built: list[tuple[Text, tuple[Text, ...]]] = []
        for key, title in cls.TITLES:
            bullets = cls._bullets(given[key])
            if not bullets and key in ("what", "why"):
                raise ValueError(f"a Help needs at least one {key!r} bullet")
            if bullets:
                built.append((title, bullets))
        en = "\n".join(cls._lines(built, vi=False))
        vi = "\n".join(cls._lines(built, vi=True))
        return cast(Help, super().__new__(cls, en, vi))

    def __reduce__(self) -> tuple[Any, ...]:
        # A copy (pydantic deep-copies field metadata) is the plain pair it reads as.
        return (Text, (str.__str__(self), self.vi))

    @staticmethod
    def _bullets(value: Bullets) -> tuple[Text, ...]:
        if isinstance(value, str):
            value = (value,)
        for bullet in value:
            if not isinstance(bullet, Text) or not bullet.vi:
                raise ValueError(f"a Help bullet must be a Text pair: {bullet!r}")
            if "\n" in bullet or "\n" in bullet.vi:
                raise ValueError(f"a Help bullet is one line: {bullet!r}")
        return tuple(value)

    @staticmethod
    def _lines(built: list[tuple[Text, tuple[Text, ...]]], *, vi: bool) -> list[str]:
        lines: list[str] = []
        for title, bullets in built:
            lines.append(title.vi if vi else str.__str__(title))
            lines += [
                f"{BULLET} {bullet.vi if vi else str.__str__(bullet)}"
                for bullet in bullets
            ]
        return lines

    @classmethod
    def written(cls, **sections: Sequence[str]) -> str:
        """A sectioned explanation of bullets already in the interface language, with the
        section titles in it too: for words built at run time (a worked example with this
        card's numbers). Each keyword is one of :attr:`TITLES`'; they are written in its order,
        and one with no bullet is left out."""
        unknown = set(sections) - {key for key, _title in cls.TITLES}
        if unknown:
            raise ValueError(f"no such Help section: {sorted(unknown)}")
        lines: list[str] = []
        for key, title in cls.TITLES:
            bullets = [bullet for bullet in sections.get(key, ()) if bullet]
            if bullets:
                lines.append(tr(title))
                lines += [f"{BULLET} {bullet}" for bullet in bullets]
        return "\n".join(lines)

    @classmethod
    def is_title(cls, line: str) -> bool:
        """Whether ``line`` is one of the section titles, in either language."""
        found = line.strip().replace("’", "'").casefold()
        return any(
            found in (str.__str__(title).casefold(), title.vi.casefold())
            for _key, title in cls.TITLES
        )

    @classmethod
    def sections(cls, text: str) -> Optional[list[tuple[str, list[str]]]]:
        """``text`` read back as ``[(title, [bullet, …]), …]``, or None when it is not sectioned.

        Sectioned: its first line is a section title, every other line is a title or a bullet,
        and every title has at least one bullet.
        """
        lines = [
            line.strip() for line in str.__str__(text).splitlines() if line.strip()
        ]
        if not lines or not cls.is_title(lines[0]):
            return None
        found: list[tuple[str, list[str]]] = []
        for line in lines:
            if line.startswith(BULLET):
                found[-1][1].append(line[len(BULLET) :].strip())
            elif cls.is_title(line):
                found.append((line, []))
            else:
                return None
        if any(not bullets for _title, bullets in found):
            return None
        return found


#: The help of a feature's own older model setting, kept on its settings model only so an older
#: build still finds it (ADR-024): the choice is made in the feature's model row now, beside the
#: setting that uses it (ADR-034). One constant, so every place says the same.
LEGACY_FIELD_NOTE = Help(
    what=Text(
        "A setting only older Omnia still reads.",
        "Cài đặt chỉ Omnia bản cũ còn đọc.",
    ),
    why=Text(
        "Set it in this feature's model row instead.",
        "Hãy đặt ở dòng model của tính năng này.",
    ),
)
