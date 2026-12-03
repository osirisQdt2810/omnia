"""Omnia's one interface language, and the English/Vietnamese pairs every UI string carries.

Every user-visible string is written as a PAIR, next to the code that shows it, rather than
looked up in a catalog file by key:

* :class:`Text` for anything defined at import time — class attributes, module tables,
  ``Field(title=..., description=...)``, band labels. It IS the English ``str`` (so every reader
  that compares, hashes, logs or serializes it keeps working and sees English) and carries the
  Vietnamese as ``.vi``.
* :func:`t` inside a function body, where the language is known: it returns the half for the
  current language straight away.
* :func:`tr` at every render boundary: it turns a :class:`Text` (or a plain ``str``) into the
  string to show.

The language itself is module state, set once at bootstrap from the synced ``[ui] language``
(:class:`UiLanguage`) and again by the settings page's EN | VI switch — the same shape as
``usage.set_default_recorder``: one process-wide value that every renderer reads, instead of a
language threaded through every constructor.

Pure: no ``aqt``/``anki`` import, so every rule here tests headless.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable
from typing import Any, Protocol

from omnia.core.logging import get_logger

logger = get_logger()

#: The languages Omnia speaks: ``(code, button label, name in that language)``. English first —
#: it is the source every Vietnamese half is written from, and what a missing one falls back to.
LANGUAGES = (("en", "EN", "English"), ("vi", "VI", "Tiếng Việt"))
#: Just the codes, in :data:`LANGUAGES` order.
LANGUAGE_CODES = tuple(code for code, _label, _name in LANGUAGES)
DEFAULT_LANGUAGE = "en"

_language = DEFAULT_LANGUAGE
#: Vietnamese templates whose ``format`` already failed once, so the log says it once.
_broken_vi: set[str] = set()


class Text(str):
    """An English string that carries its Vietnamese.

    ``str(text)``, ``==``, ``hash``, ``json.dumps``, ``%s`` and f-strings all see the English:
    a :class:`Text` is safe anywhere a ``str`` was, and nothing that stores, compares or logs it
    changes. Only :func:`tr` looks at ``.vi``.

    Concatenating two :class:`Text` (``a + b``) gives a plain English ``str`` and loses the
    Vietnamese — write the whole sentence as one pair with ``{placeholders}`` and
    :meth:`format` it instead.
    """

    vi: str

    def __new__(cls, en: str, vi: str = "") -> Text:
        obj = super().__new__(cls, en)
        obj.vi = vi
        return obj

    def format(self, *args: Any, **kwargs: Any) -> Text:
        """Fill the placeholders of BOTH halves.

        An argument that is itself a :class:`Text` fills the English half with its English and
        the Vietnamese half with its Vietnamese, so a pair built from pairs keeps both.

        A Vietnamese half whose placeholders do not match is a translation bug, not a reason
        to break the screen: that half falls back to the formatted English (logged once).
        """
        en = str.format(self, *args, **kwargs)
        vi = ""
        if self.vi:
            try:
                vi = self.vi.format(
                    *(_vi_of(arg) for arg in args),
                    **{key: _vi_of(arg) for key, arg in kwargs.items()},
                )
            except (KeyError, IndexError, ValueError):
                _log_broken(self.vi)
                vi = en
        return Text(en, vi)

    def __repr__(self) -> str:
        return f"Text({str.__repr__(self)}, vi={self.vi!r})"


def _vi_of(value: Any) -> Any:
    """``value``'s Vietnamese when it has one, else ``value`` itself.

    A :class:`Text` gives its ``.vi``; so does an exception raised with one, so
    ``Text("Install failed: {error}", …).format(error=exc)`` reads Vietnamese all the way
    through rather than carrying the error's English inside the Vietnamese sentence.
    """
    if isinstance(value, BaseException):
        value = text_of(value)
    if isinstance(value, Text) and value.vi:
        return value.vi
    return value


def _log_broken(vi: str) -> None:
    if vi not in _broken_vi:
        _broken_vi.add(vi)
        logger.warning("i18n: Vietnamese placeholders do not match: %r", vi)


def language() -> str:
    """The language Omnia is showing now (a code from :data:`LANGUAGE_CODES`)."""
    return _language


def set_language(code: str) -> None:
    """Switch every renderer to ``code`` from now on.

    Raises:
        ValueError: ``code`` is not one of :data:`LANGUAGE_CODES`.
    """
    global _language
    if code not in LANGUAGE_CODES:
        raise ValueError(f"unsupported language: {code!r}")
    _language = code


def tr(value: object) -> str:
    """THE resolver: what ``value`` reads as in the current language.

    A :class:`Text` gives its Vietnamese while Omnia speaks Vietnamese and has one, else its
    English; a plain ``str`` is returned as it is; ``None`` is ``""``; anything else is
    ``str(value)``. Always a plain ``str``, so a resolved value is never resolved twice.
    """
    if value is None:
        return ""
    if isinstance(value, Text):
        if _language == "vi" and value.vi:
            return value.vi
        return str.__str__(value)
    if isinstance(value, str):
        return value
    return str(value)


def t(en: str, vi: str, /, **params: Any) -> str:
    """The current language's half of ``(en, vi)``, with ``params`` filled in.

    Eager — the language is read NOW — so it belongs inside a function body. Anything defined at
    import time is a :class:`Text`, resolved later by :func:`tr`.
    """
    return tr(Text(en, vi).format(**params) if params else Text(en, vi))


def text_of(exc: BaseException) -> str:
    """What an error says, still as a pair: its :class:`Text` message, else ``str(exc)``.

    For pure code that passes an error's message ON (a trace, a summary, a reply) without
    deciding the language: the pair travels, and whoever shows it resolves it with :func:`tr`
    while a log or a clipper reply reads its English.
    """
    if exc.args and isinstance(exc.args[0], Text):
        return exc.args[0]
    return str(exc)


def message_of(exc: BaseException) -> str:
    """What an error says to the reader: its :class:`Text` message resolved, else ``str(exc)``.

    An exception raised with a :class:`Text` logs English (``str(exc)``); a UI boundary shows
    this instead.
    """
    return tr(text_of(exc))


def join(sep: str, parts: Iterable[object]) -> Text:
    """``sep.join(parts)`` for both halves: a :class:`Text` part gives each half its own
    language, any other part is used as it is in both.

    The pair-keeping form of ``"; ".join(tr(p) for p in parts)``, which decides the language
    too early: a pure module that joins pairs hands back a pair, and only the code that SHOWS
    it calls :func:`tr`.
    """
    items = list(parts)
    return Text(
        sep.join(str(item) for item in items),
        sep.join(str(_vi_of(item)) for item in items),
    )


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
