"""The Memory Stages page's explanations: one entry per setting, in EN and VI.

Pure (no Qt), so the coverage rules test headless: every setting the page draws has all four
sections in every language, and every term a text links to is an entry of a guide page.

The texts are Markdown, drawn by the guides' renderer (``gui/shell/guides/markdown.py``). Two
kinds of link tie them together: ``[Hold relations back below](setting:hold_below)`` opens a
setting's explanation in the page, and a term links to its entry as Memory Stages' own guide
writes it: one only Memory Stages uses on its own terms page (``[stage](terms.md#stage)``), one
Anki or other features share in Omnia's shared glossary
(``[stability](../glossary/README.md#fsrs-stability-and-retrievability)``). The link is read from
that guide's page (:data:`HELP_PAGE`) and opens in the shared guide viewer, on the term's tab,
with the way back. A setting's "Terms used" list is read off the term links in its own text, each
named as its page heads it in the reader's language, so neither the list nor its words can drift
from what the text and the pages say.

The words themselves live in :mod:`.en` and :mod:`.vi`, one module per language.
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Optional

from omnia.core.language.guides import GuideCatalog, GuideSections

# The page speaks Omnia's one interface language (core/language/i18n); English is the fallback.
from omnia.core.language.i18n import DEFAULT_LANGUAGE

SETTING_SCHEME = "setting"
#: The guide page the explanations' links are read from, as if they were written in it.
HELP_PAGE = "memory-stages/README.md"
#: Memory Stages' own terms page, as a link from :data:`HELP_PAGE` names it: what the page's
#: Terms button opens.
TERMS_PAGE = "terms.md"
#: The entry the per-note-type "Formats these cards can show" row links to.
FORMATS_TERM = f"{TERMS_PAGE}#formats-these-cards-can-show"
_LINK = re.compile(r"\]\(([^)\s]+)\)")


@dataclass(frozen=True)
class SettingHelp:
    """One setting, explained.

    Attributes:
        label: The row label in the page (short; the help is where the detail goes).
        what: What the setting is.
        effect: What it changes on the learner's cards.
        example: A worked example with concrete numbers.
    """

    label: str
    what: str
    effect: str
    example: str

    def sections(self) -> tuple[str, str, str]:
        """The three authored sections, in display order."""
        return (self.what, self.effect, self.example)


@dataclass(frozen=True)
class HelpText:
    """Everything the page says in one language.

    Attributes:
        code: The language code (``"en"``).
        settings: Setting key -> its help.
        sections: Section id -> ``(title, one-line blurb)``.
        units: :class:`~..fields.Unit` value -> the suffix after a number (``" days"``).
        ui: Every other string the page shows, by key.
    """

    code: str
    settings: Mapping[str, SettingHelp]
    sections: Mapping[str, tuple[str, str]]
    units: Mapping[str, str]
    ui: Mapping[str, str]


class HelpBook:
    """Renders the setting help as Markdown pages, in the learner's language.

    Args:
        texts: Each language's words, by language code.
        catalog: The guides the term links are read in; the shipped ones by default.
    """

    def __init__(
        self, texts: Mapping[str, HelpText], catalog: Optional[GuideCatalog] = None
    ) -> None:
        self._texts = dict(texts)
        self._catalog = catalog

    @classmethod
    def shipped(cls) -> HelpBook:
        """The English and Vietnamese texts shipped with Omnia."""
        from omnia.gui.reviewing.word_mastery.help import en, vi

        return cls({en.TEXT.code: en.TEXT, vi.TEXT.code: vi.TEXT})

    @property
    def catalog(self) -> GuideCatalog:
        """The guides the term links are read in (built on first use)."""
        if self._catalog is None:
            self._catalog = GuideCatalog(GuideCatalog.default_root())
        return self._catalog

    def text(self, language: str) -> HelpText:
        """``language``'s texts; English for a language this book lacks."""
        return self._texts.get(language) or self._texts[DEFAULT_LANGUAGE]

    @staticmethod
    def links(markdown: str) -> list[str]:
        """Every link target in ``markdown``, in order."""
        return _LINK.findall(markdown)

    @staticmethod
    def is_term(href: str) -> bool:
        """Whether ``href`` links to a term: a heading of a guide page (not a setting)."""
        path, _hash, anchor = href.partition("#")
        return path.endswith(".md") and bool(anchor)

    def terms_used(self, key: str, language: str) -> list[str]:
        """The term links in a setting's text, in order of first mention."""
        help_ = self.text(language).settings[key]
        found = [h for h in self.links("\n".join(help_.sections())) if self.is_term(h)]
        return list(dict.fromkeys(found))

    def term_title(self, href: str, language: str) -> str:
        """The heading of the entry ``href`` names, in ``language``; "" for none."""
        page = self.catalog.document(HELP_PAGE)
        link = self.catalog.follow(page, href) if page is not None else None
        if link is None or link.document is None:
            return ""
        return GuideSections.heading_at(
            link.document.text_in(language), link.section, link.heading
        )

    def setting_markdown(self, key: str, language: str, facts: str = "") -> str:
        """A setting's page: what it is, what it changes, an example, the terms used.

        Args:
            key: The setting key.
            language: The language code.
            facts: An optional line under the title (the current and default value).
        """
        text = self.text(language)
        help_ = text.settings[key]
        ui = text.ui
        parts = [f"## {help_.label}"]
        if facts:
            parts.append(f"*{facts}*")
        for heading, body in zip(
            (ui["what"], ui["effect"], ui["example"]), help_.sections(), strict=True
        ):
            parts += [f"### {heading}", body]
        terms = [
            (title, href)
            for href in self.terms_used(key, language)
            if (title := self.term_title(href, language))
        ]
        if terms:
            parts.append(f"### {ui['terms']}")
            parts.append("\n".join(f"- [{title}]({href})" for title, href in terms))
        return "\n\n".join(parts)
