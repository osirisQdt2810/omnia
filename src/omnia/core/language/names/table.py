"""The thirteen languages a feature corrects into or translates to (:class:`LanguageNames`).

A language is stored, and named to a model, by its English name: a model asked to write in
"vi-VN" guesses at what that means. A name or code outside the table is passed on as it is
written, which is right for a model that understands "Bahasa Indonesia" perfectly well.

Pure: no ``aqt``/``anki``.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

from omnia.core.language.i18n import Text


@dataclass(frozen=True)
class Language:
    """One language: the name it is stored under, its ISO code, and what a dropdown shows."""

    name: str
    code: str
    label: Text


class LanguageNames:
    """The languages offered, in the order a dropdown lists them.

    Args:
        languages: The table, each name and code in it once.
    """

    def __init__(self, languages: Sequence[Language]) -> None:
        self._languages = tuple(languages)
        self._by_code = {language.code: language for language in self._languages}
        self._by_name = {language.name: language for language in self._languages}

    @property
    def choices(self) -> tuple[str, ...]:
        """Every name, as a settings field offers them."""
        return tuple(self._by_name)

    @property
    def labels(self) -> dict[str, Text]:
        """``{name: label}``, for the same field."""
        return {language.name: language.label for language in self._languages}

    def name_of(self, value: Any, fallback: str = "English") -> str:
        """``value`` (a name or a code, "vi" or "vi-VN") as the name to put in a prompt.

        ``fallback`` when it is empty; a value the table does not know is returned as it is.
        """
        text = str(value or "").strip()
        if not text:
            return fallback
        known = self._by_code.get(text.lower().replace("_", "-").split("-")[0])
        return known.name if known is not None else text

    def code_of(self, name: str) -> str:
        """The code of the language called ``name``; ``""`` for one the table does not know."""
        known = self._by_name.get(name)
        return known.code if known is not None else ""


#: The languages Omnia offers, English first.
LANGUAGE_NAMES = LanguageNames(
    (
        Language("English", "en", Text("English", "Tiếng Anh")),
        Language("Vietnamese", "vi", Text("Vietnamese", "Tiếng Việt")),
        Language("Chinese", "zh", Text("Chinese", "Tiếng Trung")),
        Language("Japanese", "ja", Text("Japanese", "Tiếng Nhật")),
        Language("Korean", "ko", Text("Korean", "Tiếng Hàn")),
        Language("French", "fr", Text("French", "Tiếng Pháp")),
        Language("German", "de", Text("German", "Tiếng Đức")),
        Language("Spanish", "es", Text("Spanish", "Tiếng Tây Ban Nha")),
        Language("Portuguese", "pt", Text("Portuguese", "Tiếng Bồ Đào Nha")),
        Language("Italian", "it", Text("Italian", "Tiếng Ý")),
        Language("Russian", "ru", Text("Russian", "Tiếng Nga")),
        Language("Thai", "th", Text("Thai", "Tiếng Thái")),
        Language("Indonesian", "id", Text("Indonesian", "Tiếng Indonesia")),
    )
)
