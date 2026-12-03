"""The user guides that ship with Omnia, and how one guide page leads to another.

A guide is a Markdown page under ``docs/guidance`` in the repo, shipped beside the package as
``guidance/`` (``scripts/build_addon.py``, ``scripts/install_addon.py``)::

    guidance/
        README.md                 the index of every guide
        <slug>/README.md          one feature's guide, in English (the source)
        <slug>/README.vi.md       the same guide in Vietnamese (optional)
        <slug>/<other>.md         further pages it links to, each with its own translations

A feature names its guide with :attr:`~omnia.core.plugin.FeaturePlugin.guide` (the slug). The
catalog reads a page with every translation it has, and decides where a link in it goes: a web
link leaves for the browser, a relative ``.md`` link opens another page of the catalog, and
anything else — an absolute path, ``file:``, ``javascript:``, a path that climbs out of the
root, a symlink that points out of it — goes nowhere. The pages ship with the add-on, but the
rule is enforced here rather than trusted, because the reader never sees the target before it
opens.

Pure logic — no ``aqt``/``anki`` — so every rule here unit-tests headless.
"""

from __future__ import annotations

import posixpath
import re
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath
from typing import Any, Optional, Protocol
from urllib.parse import unquote, urlsplit

from omnia.core.logging import get_logger

logger = get_logger()

#: The languages a guide can be read in: ``(code, button label, tooltip)``. English first — it
#: is the source every translation is made from, and what a missing translation falls back to.
GUIDE_LANGUAGES = (("en", "EN", "English"), ("vi", "VI", "Tiếng Việt (Vietnamese)"))
#: The language a page is shown in when the reader's choice has no version of its own.
DEFAULT_LANGUAGE = "en"
_LANGUAGE_CODES = tuple(code for code, _label, _tip in GUIDE_LANGUAGES)

#: A guide slug is one folder name: lowercase letters, digits and inner dashes.
_SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9-]*$")
#: Link schemes handed to the browser. Every other scheme is refused.
EXTERNAL_SCHEMES = ("http", "https", "mailto")


@dataclass(frozen=True)
class GuideDocument:
    """One guide page, read in every language it has.

    Attributes:
        path: Where it sits in the catalog, POSIX and relative to the root, always the English
            file's name (``"typed-accuracy/README.md"``) — the key a link is resolved against.
        directory: The folder it is in on disk; images in the page are looked up there.
        texts: The Markdown per language code; always has :data:`DEFAULT_LANGUAGE`.
    """

    path: str
    directory: Path
    texts: Mapping[str, str] = field(default_factory=dict)

    @property
    def languages(self) -> tuple[str, ...]:
        """The languages the page can be read in, in :data:`GUIDE_LANGUAGES` order."""
        return tuple(code for code in _LANGUAGE_CODES if code in self.texts)

    def text_in(self, language: str) -> str:
        """The page in ``language``; in English when it has no such version."""
        return self.texts.get(language) or self.texts.get(DEFAULT_LANGUAGE) or ""


@dataclass(frozen=True)
class GuideLink:
    """Where a clicked link goes: the browser, another page, or (both empty) nowhere."""

    external: str = ""
    document: Optional[GuideDocument] = None


class GuideCatalog:
    """Every guide page under one root folder, read on demand."""

    #: The page a guide folder opens on, and the name a folder link resolves to.
    INDEX = "README.md"

    def __init__(self, root: Path) -> None:
        self._root = Path(root)

    @property
    def root(self) -> Path:
        """The folder the guides are read from."""
        return self._root

    @staticmethod
    def default_root() -> Path:
        """Locate ``guidance/`` beside the add-on (deployed) or ``docs/guidance`` (checkout).

        Deployed, ``guidance`` is a sibling of the package items, two levels above this file's
        folder (``<addon>/gui/guides/catalog.py``) — reached through the UNRESOLVED path, so the
        ``gui`` symlink of a dev install is not followed back into ``src/omnia``, where there is
        no ``guidance`` sibling. In a checkout the pages are the repo's ``docs/guidance``. The
        same two-layout rule as ``SampleCatalog.default_root``.
        """
        here = Path(__file__)
        candidates = (
            here.parents[2] / "guidance",
            here.parents[4] / "docs" / "guidance",
        )
        return next((c for c in candidates if c.is_dir()), candidates[0])

    def has(self, slug: str) -> bool:
        """Whether the guide ``slug`` ships (without reading it)."""
        path = self._index_path(slug)
        return path is not None and path.is_file()

    def for_plugin(self, slug: str) -> Optional[GuideDocument]:
        """The guide ``slug``'s first page, or None when there is no such guide."""
        if self._index_path(slug) is None:
            return None
        return self.document(f"{slug}/{self.INDEX}")

    def document(self, path: str) -> Optional[GuideDocument]:
        """The page at ``path`` (relative to the root) with its translations, or None.

        ``path`` may name a translation (``x/README.vi.md``): a Vietnamese page links to the
        Vietnamese file, and the page it means is the English one with every language it has.
        None for anything that is not a ``.md`` page inside the root, or has no English file.
        """
        rel = PurePosixPath(path)
        if rel.is_absolute() or rel.suffix != ".md":
            return None
        rel = rel.with_name(_english_name(rel.name))
        english = self._inside(rel.as_posix())
        if english is None:
            return None
        source = _read(english)
        if source is None:
            return None
        texts = {DEFAULT_LANGUAGE: source}
        for code in _LANGUAGE_CODES:
            if code == DEFAULT_LANGUAGE:
                continue
            translated = self._inside(
                rel.with_name(f"{rel.stem}.{code}{rel.suffix}").as_posix()
            )
            text = _read(translated) if translated is not None else None
            if text is not None:
                texts[code] = text
        return GuideDocument(path=rel.as_posix(), directory=english.parent, texts=texts)

    def follow(self, current: GuideDocument, href: str) -> GuideLink:
        """Where the link ``href`` on the page ``current`` goes."""
        parts = urlsplit(href.strip())
        if parts.scheme.lower() in EXTERNAL_SCHEMES:
            return GuideLink(external=href.strip())
        # Any other scheme (file:, javascript:, data:, a Windows drive letter) or a host.
        if parts.scheme or parts.netloc:
            return GuideLink()
        path = unquote(parts.path)
        if not path or path.startswith("/"):
            return GuideLink()
        if path.endswith("/"):
            path += self.INDEX
        # ponytail: a "#fragment" is dropped and the page opens at its top -- Qt's Markdown
        # import names no heading anchors; scroll to the heading by its text if guides need it.
        target = posixpath.normpath(
            posixpath.join(posixpath.dirname(current.path), path)
        )
        if target == ".." or target.startswith("../"):
            return GuideLink()
        return GuideLink(document=self.document(target))

    def _index_path(self, slug: str) -> Optional[Path]:
        if not _SLUG_RE.match(slug or ""):
            return None
        return self._inside(f"{slug}/{self.INDEX}")

    def _inside(self, rel: str) -> Optional[Path]:
        """``root / rel`` with links resolved, or None when it lands outside the root.

        Resolved before the check, so a symlink inside the root that points out of it is
        refused like a ``..`` — the same rule as the Sample Library's ``_inside``.
        """
        root = self._root.resolve()
        path = (root / rel).resolve()
        return path if root in path.parents else None


class _Sections(Protocol):
    def raw_section(self, section: str) -> dict[str, Any]: ...

    def update_section(self, section: str, values: dict[str, Any]) -> None: ...


class GuideLanguage:
    """The ``[guides] language`` setting: the language the reader last chose for guides.

    Omnia-level, not any one plugin's: the Details window opens from every card, whichever
    plugin it belongs to and whether or not that plugin is on.
    """

    # ponytail: three keys hold one preference -- this, sample_library.guide_language and
    # word_mastery.help_language -- so choosing Vietnamese in one place does not carry to the
    # others; read this key from the other two (with a pin test, ADR-027) when that matters.
    SECTION = "guides"
    KEY = "language"

    def __init__(self, repo: _Sections) -> None:
        self._repo = repo

    def get(self) -> str:
        """The stored language; English when none (or one not offered) is stored."""
        value = self._repo.raw_section(self.SECTION).get(self.KEY)
        return value if value in _LANGUAGE_CODES else DEFAULT_LANGUAGE

    def set(self, language: str) -> None:
        """Remember ``language`` (no write when it is already the stored one).

        Raises:
            ValueError: ``language`` is not one of :data:`GUIDE_LANGUAGES`.
        """
        if language not in _LANGUAGE_CODES:
            raise ValueError(f"unsupported guide language: {language!r}")
        if self._repo.raw_section(self.SECTION).get(self.KEY) != language:
            self._repo.update_section(self.SECTION, {self.KEY: language})


def _english_name(name: str) -> str:
    """``README.vi.md`` → ``README.md``; an English file name is returned as it is."""
    stem, _dot, suffix = name.rpartition(".")
    base, dot, code = stem.rpartition(".")
    if dot and code in _LANGUAGE_CODES and code != DEFAULT_LANGUAGE:
        return f"{base}.{suffix}"
    return name


def _read(path: Path) -> Optional[str]:
    """The file's text, or None when it is missing or unreadable (logged)."""
    if not path.is_file():
        return None
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        logger.warning("guides: cannot read %s: %s", path, exc)
        return None
