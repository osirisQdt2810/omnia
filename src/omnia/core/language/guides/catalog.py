"""The user guides that ship with Omnia, and how one guide page leads to another.

A guide is a Markdown page under ``docs/guidance`` in the repo, shipped beside the package as
``guidance/`` (``scripts/packaging/build_addon.py``, ``scripts/packaging/install_addon.py``)::

    guidance/
        README.md                 the index of every guide
        <slug>/README.md          one feature's guide, in English (the source)
        <slug>/README.vi.md       the same guide in Vietnamese (optional)
        <slug>/<other>.md         further pages it links to, each with its own translations

A feature names its guide with :attr:`~omnia.core.plugin.FeaturePlugin.guide` (the slug). The
catalog reads a page with every translation it has, and decides where a link in it goes: a web
link leaves for the browser, a relative ``.md`` link opens another page of the catalog (on the
heading its ``#anchor`` names, if any: ``../glossary/README.md#typing-box``), and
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
from typing import Optional
from urllib.parse import unquote, urlsplit, urlunsplit

from omnia.core.components.logs import get_logger
from omnia.core.language.guides.sections import GuideSections
from omnia.core.language.i18n import DEFAULT_LANGUAGE, LANGUAGE_CODES

logger = get_logger()

# A guide is read in Omnia's one interface language (core/language/i18n): English is the source every
# translation is made from, and what a page with no version in the reader's language shows.
_LANGUAGE_CODES = LANGUAGE_CODES

#: A guide slug is one folder name: lowercase letters, digits and inner dashes.
_SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9-]*$")
#: Link schemes handed to the browser. Every other scheme is refused.
EXTERNAL_SCHEMES = ("http", "https", "mailto")
#: The image files a page may show, by suffix, with their media type.
IMAGE_TYPES = {
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".gif": "image/gif",
    ".webp": "image/webp",
    ".svg": "image/svg+xml",
}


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
        """The languages the page can be read in, in :data:`~omnia.core.language.i18n.LANGUAGES` order."""
        return tuple(code for code in _LANGUAGE_CODES if code in self.texts)

    def text_in(self, language: str) -> str:
        """The page in ``language``; in English when it has no such version."""
        return self.texts.get(language) or self.texts.get(DEFAULT_LANGUAGE) or ""


@dataclass(frozen=True)
class TitledGuide:
    """A guide page that is not a feature's, with the name it is known by.

    A sample's study guide, say: it lives beside the sample rather than under the guidance
    root, so a reader that indexes every guide (the Assistant) is handed it with its title.

    Attributes:
        key: What identifies it to its owner (a sample's id).
        title: Its name, the same in every language.
        document: The page, read in every language it has.
    """

    key: str
    title: str
    document: GuideDocument


@dataclass(frozen=True)
class GuideLink:
    """Where a clicked link goes: the browser, another page, or (both empty) nowhere.

    Attributes:
        external: The web address the browser opens.
        document: The guide page it opens.
        section: The section (``##``, a tab) of ``document`` it opens on.
        heading: The heading inside that section it scrolls to, by its index among the
            section's headings; ``-1``: the section's top. Both come from the link's
            ``#anchor`` (:meth:`GuideSections.find`), and are the same in every language.
    """

    external: str = ""
    document: Optional[GuideDocument] = None
    section: int = 0
    heading: int = -1


class GuideCatalog:
    """Every guide page under one root folder, read on demand."""

    #: The page a guide folder opens on, and the name a folder link resolves to.
    INDEX = "README.md"
    #: The shared glossary's slug: one page of terms, each a heading the other guides link to
    #: where they use it (``../glossary/README.md#typing-box``).
    GLOSSARY = "glossary"
    #: A feature's own terms page, beside its guide (``memory-stages/terms.md``): the words only
    #: that feature uses, each a heading its guide and its settings link to, read in the same
    #: viewer as the glossary. Words several features share stay in :attr:`GLOSSARY`.
    TERMS = "terms"

    def __init__(self, root: Path) -> None:
        self._root = Path(root)

    @property
    def root(self) -> Path:
        """The folder the guides are read from."""
        return self._root

    @staticmethod
    def default_root() -> Path:
        """Locate ``guidance/`` beside the add-on (deployed) or ``docs/guidance`` (checkout).

        Deployed, ``guidance`` is a sibling of the package items in the add-on folder; in a
        checkout the pages are the repo's ``docs/guidance``. Both are found from
        :func:`omnia.addon_dir`, so this module can move without the lookup changing. The same
        two-layout rule as ``SampleCatalog.default_root``.
        """
        from omnia import addon_dir

        candidates = (
            addon_dir() / "guidance",
            addon_dir().parents[1] / "docs" / "guidance",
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

    @staticmethod
    def external(href: str) -> str:
        """``href`` when it is a web link, for the browser (whatever page it is on); else ""."""
        return (
            href.strip()
            if urlsplit(href.strip()).scheme.lower() in EXTERNAL_SCHEMES
            else ""
        )

    def follow(self, current: GuideDocument, href: str) -> GuideLink:
        """Where the link ``href`` on the page ``current`` goes."""
        if self.external(href):
            return GuideLink(external=self.external(href))
        parts = urlsplit(href.strip())
        # Any other scheme (file:, javascript:, data:, a Windows drive letter) or a host.
        if parts.scheme or parts.netloc:
            return GuideLink()
        path = unquote(parts.path)
        same_page = not path and bool(parts.fragment)
        if same_page:
            # "#anchor" alone: a heading on this same page (none there: the link goes nowhere).
            path = PurePosixPath(current.path).name
        if path.endswith("/"):
            path += self.INDEX
        target = _relative(current, path)
        if target is None:
            return GuideLink()
        document = self.document(target)
        if document is None:
            return GuideLink()
        place = _place(document, PurePosixPath(path).name, unquote(parts.fragment))
        if place is None:
            # No such heading: another page opens at its top.
            return GuideLink() if same_page else GuideLink(document=document)
        return GuideLink(document=document, section=place[0], heading=place[1])

    def follow_beside(self, folder: str, path: str, href: str) -> GuideLink:
        """Where the link ``href`` goes from a page in a folder BESIDE the root.

        A sample's study guide, say: the samples ship beside the guides (``samples/`` next to
        ``guidance/``, in the add-on as in the repo's ``docs/``), so its page reaches a guide by
        the path it takes on disk: ``../../guidance/glossary/README.md#typing-box`` from
        ``samples/<id>/guide.md``. A web link leaves for the browser as from any page; a link
        that does not land inside this root goes nowhere.

        Args:
            folder: The name of the folder beside the root the page is in (``samples``).
            path: The page's path inside that folder (``ankivocabulary/guide.md``).
        """
        if self.external(href):
            return GuideLink(external=self.external(href))
        parts = urlsplit(href.strip())
        if parts.scheme or parts.netloc or not parts.path:
            return GuideLink()
        landed = posixpath.normpath(
            posixpath.join(folder, posixpath.dirname(path), parts.path)
        )
        head, _, inside = landed.partition("/")
        if head != self._root.name or not inside:
            return GuideLink()
        if parts.path.endswith("/"):
            inside += "/"
        # The same link read from a page at the root, so every rule of follow() applies to it.
        at_root = GuideDocument(path=self.INDEX, directory=self._root)
        return self.follow(at_root, urlunsplit(("", "", inside, "", parts.fragment)))

    def image(self, current: GuideDocument, source: str) -> Optional[Path]:
        """The image file ``source`` names on the page ``current``, or None.

        Under the same rule as a link: a path relative to the page that stays inside the root.
        A web address, an absolute path or a path that climbs out of the root is refused, and so
        is a file that is not an image (``IMAGE_TYPES``) or does not exist.
        """
        parts = urlsplit(source.strip())
        target = (
            None
            if parts.scheme or parts.netloc
            else _relative(current, unquote(parts.path))
        )
        file = self._inside(target) if target is not None else None
        if file is None or file.suffix.lower() not in IMAGE_TYPES or not file.is_file():
            return None
        return file

    def dark_variant(self, current: GuideDocument, source: str) -> Optional[Path]:
        """The dark-theme picture beside the one ``source`` names, or None when there is none.

        ``images/05-result.png`` → ``images/05-result.dark.png``, and a Vietnamese picture's
        ``05-result.vi.png`` → ``05-result.vi.dark.png``: the harness's naming. Under the same
        rule as :meth:`image` (inside the root, an image, a file that exists).
        """
        base, dot, suffix = source.strip().rpartition(".")
        if not dot or base.endswith(".dark"):
            return None
        return self.image(current, f"{base}.dark.{suffix}")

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


def _relative(current: GuideDocument, path: str) -> Optional[str]:
    """``path``, relative to the page ``current``, as a path from the root; None outside it."""
    if not path or path.startswith("/"):
        return None
    target = posixpath.normpath(posixpath.join(posixpath.dirname(current.path), path))
    if target == ".." or target.startswith("../"):
        return None
    return target


def _place(
    document: GuideDocument, name: str, anchor: str
) -> Optional[tuple[int, int]]:
    """Where ``anchor`` is on ``document``, read in the language of the file ``name`` first.

    A Vietnamese page links to ``README.vi.md#<its own heading's anchor>``; an English one, to
    the English anchor. Any other version that has the heading is asked next.
    """
    if not anchor:
        return None
    named = _language_of(name)
    for language in (named, *document.languages):
        place = GuideSections.find(document.texts.get(language, ""), anchor)
        if place is not None:
            return place
    return None


def _language_of(name: str) -> str:
    """``README.vi.md`` → ``vi``; an English file name → the default language."""
    stem, _dot, _suffix = name.rpartition(".")
    _base, dot, code = stem.rpartition(".")
    return code if dot and code in _LANGUAGE_CODES else DEFAULT_LANGUAGE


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
