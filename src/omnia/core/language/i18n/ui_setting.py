"""The ``[ui] language`` setting, read and written through the config seam (:class:`UiLanguage`).

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any, Protocol

from omnia.core.language.i18n.text import DEFAULT_LANGUAGE, LANGUAGE_CODES, set_language


class _Sections(Protocol):
    def raw_section(self, section: str) -> dict[str, Any]: ...

    def update_section(self, section: str, values: dict[str, Any]) -> None: ...


class UiLanguage:
    """The ``[ui] language`` setting: the one language every Omnia window speaks.

    Lives in ``features.toml`` and so syncs with the collection — a learner who chose
    Vietnamese on one computer gets it on the others. Before anything is stored it is derived
    once from what the learner already said: any of the three per-window switches this replaced
    (:data:`LEGACY`) set to Vietnamese, else Anki's own interface language.
    """

    SECTION = "ui"
    KEY = "language"
    #: The per-window switches the one setting replaced, read (never written) as a first guess.
    #: Raw JSON restated from their owners' models — pinned by a test against each (ADR-027).
    LEGACY = (
        ("guides", "language"),
        ("word_mastery", "help_language"),
        ("sample_library", "guide_language"),
    )

    def __init__(
        self, repo: _Sections, fallback: Callable[[], str] = lambda: ""
    ) -> None:
        """Bind to ``repo`` (the config seam).

        Args:
            repo: The ``ConfigRepository`` (or anything with ``raw_section``/``update_section``).
            fallback: Anki's interface language (``"vi_VN"``…), asked only when nothing is
                stored; ``""`` when unknown.
        """
        self._repo = repo
        self._fallback = fallback

    def get(self) -> str:
        """The stored language, else the first guess, else English."""
        stored = self._repo.raw_section(self.SECTION).get(self.KEY)
        if stored in LANGUAGE_CODES:
            return str(stored)
        if any(
            self._repo.raw_section(section).get(key) == "vi"
            for section, key in self.LEGACY
        ):
            return "vi"
        if str(self._fallback() or "").lower().startswith("vi"):
            return "vi"
        return DEFAULT_LANGUAGE

    def set(self, code: str) -> None:
        """Remember ``code`` (only ``ui.language``; no write when it is already stored).

        Raises:
            ValueError: ``code`` is not one of :data:`LANGUAGE_CODES`.
        """
        if code not in LANGUAGE_CODES:
            raise ValueError(f"unsupported language: {code!r}")
        if self._repo.raw_section(self.SECTION).get(self.KEY) != code:
            self._repo.update_section(self.SECTION, {self.KEY: code})

    def choose(self, code: str) -> None:
        """Switch Omnia to ``code`` now, then remember it — what every EN | VI button does.

        Switched first: a config write that fails (the caller logs it) must not stop the
        reader from reading in the language they just pressed.
        """
        set_language(code)
        self.set(code)
