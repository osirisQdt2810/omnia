"""The Word Mastery dialog's explanations: one entry per setting and per term, in EN and VI.

Pure (no Qt), so the coverage rules test headless: every setting the dialog draws has all four
sections in every language, and every term a text links to is in that language's glossary.

The texts are Markdown, rendered by ``QTextBrowser``'s own Markdown support (as the sample
guides are). Two link schemes tie them together: ``[stability](term:stability)`` opens a
glossary entry and ``[Hold relations back below](setting:hold_below)`` opens a setting's
explanation. A setting's "Terms used" list is read off the term links in its own text, so it
cannot drift from what the text actually mentions.

The words themselves live in :mod:`.help_en` and :mod:`.help_vi`, one module per language.
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any, Protocol

#: The languages offered, in switch order.
LANGUAGES = ("en", "vi")
DEFAULT_LANGUAGE = "en"

TERM_SCHEME = "term"
SETTING_SCHEME = "setting"
_LINK = re.compile(r"\]\((term|setting):([a-z0-9_]+)\)")


@dataclass(frozen=True)
class SettingHelp:
    """One setting, explained.

    Attributes:
        label: The row label in the dialog (short; the help is where the detail goes).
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
class TermHelp:
    """One glossary term.

    Attributes:
        title: The term as a heading.
        definition: A plain-language definition, short enough to list under "Terms used".
        more: Further paragraphs, shown only in the term's own entry.
    """

    title: str
    definition: str
    more: str = ""


@dataclass(frozen=True)
class HelpText:
    """Everything the dialog says in one language.

    Attributes:
        code: The language code (``"en"``).
        settings: Setting key -> its help.
        glossary: Term id -> its entry, in the order the glossary lists them.
        sections: Section id -> ``(title, one-line blurb)``.
        units: :class:`~.fields.Unit` value -> the suffix after a number (``" days"``).
        ui: Every other string the dialog shows, by key.
    """

    code: str
    settings: Mapping[str, SettingHelp]
    glossary: Mapping[str, TermHelp]
    sections: Mapping[str, tuple[str, str]]
    units: Mapping[str, str]
    ui: Mapping[str, str]


class HelpBook:
    """Renders the help texts as Markdown pages, in the learner's language."""

    def __init__(self, texts: Mapping[str, HelpText]) -> None:
        self._texts = dict(texts)

    @classmethod
    def shipped(cls) -> HelpBook:
        """The English and Vietnamese texts shipped with Omnia."""
        from omnia.gui.word_mastery import help_en, help_vi

        return cls({help_en.TEXT.code: help_en.TEXT, help_vi.TEXT.code: help_vi.TEXT})

    def text(self, language: str) -> HelpText:
        """``language``'s texts; English for a language this book lacks."""
        return self._texts.get(language) or self._texts[DEFAULT_LANGUAGE]

    @staticmethod
    def links(markdown: str) -> list[tuple[str, str]]:
        """Every ``(scheme, target)`` link in ``markdown``, in order."""
        return _LINK.findall(markdown)

    def terms_used(self, key: str, language: str) -> list[str]:
        """The terms a setting's text links to, in order of first mention."""
        help_ = self.text(language).settings[key]
        seen: list[str] = []
        for scheme, target in self.links("\n".join(help_.sections())):
            if scheme == TERM_SCHEME and target not in seen:
                seen.append(target)
        return seen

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
        terms = self.terms_used(key, language)
        if terms:
            parts.append(f"### {ui['terms']}")
            parts += [self._term_line(text, term) for term in terms]
        return "\n\n".join(parts)

    def term_markdown(self, term: str, language: str) -> str:
        """A glossary entry, with links to the terms it mentions."""
        text = self.text(language)
        entry = text.glossary[term]
        parts = [f"## {entry.title}", entry.definition]
        if entry.more:
            parts.append(entry.more)
        related = [
            target
            for scheme, target in self.links(entry.definition + "\n" + entry.more)
            if scheme == TERM_SCHEME and target != term
        ]
        if related:
            links = ", ".join(
                f"[{text.glossary[t].title}](term:{t})" for t in dict.fromkeys(related)
            )
            parts.append(f"**{text.ui['related']}:** {links}")
        return "\n\n".join(parts)

    def glossary_markdown(self, language: str) -> str:
        """Every term with its short definition; each title opens the full entry."""
        text = self.text(language)
        parts = [f"## {text.ui['glossary_title']}", text.ui["glossary_intro"]]
        parts += [self._term_line(text, term) for term in text.glossary]
        return "\n\n".join(parts)

    @staticmethod
    def _term_line(text: HelpText, term: str) -> str:
        entry = text.glossary[term]
        return f"- **[{entry.title}](term:{term})** — {entry.definition}"


class _Sections(Protocol):
    def raw_section(self, section: str) -> dict[str, Any]: ...

    def update_section(self, section: str, values: dict[str, Any]) -> None: ...


class HelpLanguage:
    """The ``word_mastery`` section's ``help_language``: the language the dialog speaks.

    Word Mastery's own key, not the Sample Library's ``guide_language``: the two plugins are
    switched on and off independently, and reading another plugin's section is a restated
    contract that needs its own pin test (ADR-027) — for a preference that costs one click to
    set again.
    """

    SECTION = "word_mastery"
    KEY = "help_language"

    def __init__(self, repo: _Sections) -> None:
        self._repo = repo

    def get(self) -> str:
        """The stored language; English when none (or one not offered) is stored."""
        value = self._repo.raw_section(self.SECTION).get(self.KEY)
        return value if value in LANGUAGES else DEFAULT_LANGUAGE

    def set(self, language: str) -> None:
        """Remember ``language`` (no write when it is already the stored one).

        Raises:
            ValueError: ``language`` is not one of :data:`LANGUAGES`.
        """
        if language not in LANGUAGES:
            raise ValueError(f"unsupported help language: {language!r}")
        if self._repo.raw_section(self.SECTION).get(self.KEY) != language:
            self._repo.update_section(self.SECTION, {self.KEY: language})
