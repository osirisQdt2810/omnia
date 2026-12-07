"""Pages of Anki's own manual, as links only: titles, addresses and the words that lead to them.

The Assistant answers from Omnia's guides. A question about Anki itself (what Hard does, how
deck options work) may get a cloud model's general paragraph, labelled as such, and in every
case a link to the page of Anki's manual that covers it — never the manual's text. Bundling
that text is out of scope until its licence is checked; a table of titles, addresses and
keywords copies nothing and weighs nothing.

The keywords are matched on folded terms (:class:`~omnia.core.intelligence.assistant.knowledge.retrieval.Tokenizer`
words), English and Vietnamese, accents or not. They are also part of the scope guard's
lexicon: a question that names an Anki noun is about Anki.

Pure: stdlib only.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from itertools import pairwise

from omnia.core.intelligence.assistant.knowledge.retrieval.tokenizer import (
    Tokenizer,
    fold,
)
from omnia.core.language.i18n import Text

#: Where Anki's manual lives (every address in the table starts with it). Checked 2026-12-05:
#: every page answers 200 there (the old ``/<page>.html`` addresses redirect to it).
MANUAL_ROOT = "https://docs.ankiweb.net/manual/"


@dataclass(frozen=True)
class ManualLink:
    """One page of Anki's manual.

    Attributes:
        title: What the link says (a ``Text`` pair; Anki's own words stay English).
        url: The page, under :data:`MANUAL_ROOT`.
        keywords: Words (or space-separated word pairs) that lead to it, EN and VI.
    """

    title: str
    url: str
    keywords: tuple[str, ...]


_LINKS: tuple[ManualLink, ...] = (
    ManualLink(
        Text("Anki manual: Getting started", "Hướng dẫn Anki: Bắt đầu"),
        MANUAL_ROOT + "getting-started",
        ("getting started", "beginner", "first deck", "bắt đầu", "người mới"),
    ),
    ManualLink(
        Text("Anki manual: Spaced repetition", "Hướng dẫn Anki: Lặp lại ngắt quãng"),
        MANUAL_ROOT + "background",
        ("spaced repetition", "active recall", "forgetting", "lặp lại ngắt quãng"),
    ),
    ManualLink(
        Text("Anki manual: Studying", "Hướng dẫn Anki: Ôn tập"),
        MANUAL_ROOT + "studying",
        (
            "again",
            "hard",
            "good",
            "easy",
            "answer button",
            "relearning",
            "learning step",
            "study",
            "review",
            "lượt ôn",
            "ôn tập",
        ),
    ),
    ManualLink(
        Text("Anki manual: Deck options", "Hướng dẫn Anki: Deck options"),
        MANUAL_ROOT + "deck-options",
        (
            "deck options",
            "new cards per day",
            "maximum reviews",
            "daily limit",
            "learning steps",
            "graduating interval",
            "ease",
            "bury",
            "giới hạn",
        ),
    ),
    ManualLink(
        Text("Anki manual: FSRS", "Hướng dẫn Anki: FSRS"),
        MANUAL_ROOT + "deck-options#fsrs",
        (
            "fsrs",
            "desired retention",
            "retention",
            "stability",
            "retrievability",
            "difficulty",
            "optimize",
            "sm-2",
            "ghi nhớ",
        ),
    ),
    ManualLink(
        Text("Anki manual: Adding and editing", "Hướng dẫn Anki: Thêm và sửa note"),
        MANUAL_ROOT + "editing",
        ("add note", "editor", "edit note", "field", "thêm note", "sửa note"),
    ),
    ManualLink(
        Text("Anki manual: Cloze deletion", "Hướng dẫn Anki: Cloze"),
        MANUAL_ROOT + "editing#cloze-deletion",
        ("cloze", "đục lỗ"),
    ),
    ManualLink(
        Text("Anki manual: Card templates", "Hướng dẫn Anki: Card template"),
        MANUAL_ROOT + "templates/intro",
        (
            "card template",
            "template",
            "card type",
            "note type",
            "front template",
            "back template",
            "styling",
            "mẫu thẻ",
        ),
    ),
    ManualLink(
        Text("Anki manual: Field replacements", "Hướng dẫn Anki: Field replacement"),
        MANUAL_ROOT + "templates/fields",
        ("field replacement", "type answer", "typing the answer", "gõ đáp án"),
    ),
    ManualLink(
        Text("Anki manual: Browsing", "Hướng dẫn Anki: Browse"),
        MANUAL_ROOT + "browsing",
        ("browse", "browser", "suspend", "flag", "reposition", "duyệt"),
    ),
    ManualLink(
        Text("Anki manual: Searching", "Hướng dẫn Anki: Tìm kiếm"),
        MANUAL_ROOT + "searching",
        ("search", "query", "tag", "tìm kiếm"),
    ),
    ManualLink(
        Text("Anki manual: Filtered decks", "Hướng dẫn Anki: Filtered deck"),
        MANUAL_ROOT + "filtered-decks",
        ("filtered deck", "custom study", "cram", "học tùy chỉnh"),
    ),
    ManualLink(
        Text(
            "Anki manual: Syncing with AnkiWeb", "Hướng dẫn Anki: Đồng bộ với AnkiWeb"
        ),
        MANUAL_ROOT + "syncing",
        ("ankiweb", "ankidroid", "ankimobile", "anki account", "đồng bộ ankiweb"),
    ),
    ManualLink(
        Text("Anki manual: Backups", "Hướng dẫn Anki: Sao lưu"),
        MANUAL_ROOT + "backups",
        ("backup", "restore", "sao lưu", "khôi phục"),
    ),
    ManualLink(
        Text("Anki manual: Importing", "Hướng dẫn Anki: Nhập"),
        MANUAL_ROOT + "importing/intro",
        ("import", "apkg", "csv", "shared deck", "nhập"),
    ),
    ManualLink(
        Text("Anki manual: Exporting", "Hướng dẫn Anki: Xuất"),
        MANUAL_ROOT + "exporting",
        ("export", "xuất"),
    ),
    ManualLink(
        Text("Anki manual: Media", "Hướng dẫn Anki: Media"),
        MANUAL_ROOT + "media",
        ("media", "check media", "media folder"),
    ),
    ManualLink(
        Text("Anki manual: Statistics", "Hướng dẫn Anki: Thống kê"),
        MANUAL_ROOT + "stats",
        ("statistics", "stats", "card info", "thống kê"),
    ),
    ManualLink(
        Text("Anki manual: Add-ons", "Hướng dẫn Anki: Add-on"),
        MANUAL_ROOT + "addons",
        ("add-on", "addon", "add-ons"),
    ),
    ManualLink(
        Text("Anki manual: Preferences", "Hướng dẫn Anki: Preferences"),
        MANUAL_ROOT + "preferences",
        ("preferences", "night mode", "dark mode", "interface language"),
    ),
    ManualLink(
        Text("Anki manual: Profiles", "Hướng dẫn Anki: Profile"),
        MANUAL_ROOT + "profiles",
        ("profile", "switch profile"),
    ),
    ManualLink(
        Text("Anki manual: Leeches", "Hướng dẫn Anki: Leech"),
        MANUAL_ROOT + "leeches",
        ("leech", "lapses"),
    ),
    ManualLink(
        Text("Anki manual: Troubleshooting", "Hướng dẫn Anki: Khắc phục sự cố"),
        MANUAL_ROOT + "troubleshooting",
        ("troubleshooting", "check database", "crash", "khắc phục"),
    ),
)


#: Keywords that lead to a page but say nothing about scope on their own: "hard", "search" or
#: "backup" are as likely in a question about anything else. They match, but they are not in
#: :meth:`AnkiManualLinks.vocabulary`.
_BROAD = frozenset(
    {
        "again",
        "hard",
        "good",
        "easy",
        "study",
        "review",
        "relearning",
        "beginner",
        "forgetting",
        "ease",
        "bury",
        "retention",
        "stability",
        "difficulty",
        "optimize",
        "editor",
        "field",
        "template",
        "styling",
        "browse",
        "browser",
        "suspend",
        "flag",
        "reposition",
        "search",
        "query",
        "tag",
        "backup",
        "restore",
        "import",
        "csv",
        "export",
        "media",
        "statistics",
        "stats",
        "preferences",
        "profile",
        "lapses",
        "troubleshooting",
        "crash",
        "người mới",
        "lượt ôn",
        "ôn tập",
        "giới hạn",
        "ghi nhớ",
        "duyệt",
        "tìm kiếm",
        "sao lưu",
        "khôi phục",
        "nhập",
        "xuất",
        "thống kê",
        "khắc phục",
        "bắt đầu",
    }
)


class AnkiManualLinks:
    """Finds the pages of Anki's manual a question's terms lead to.

    Args:
        tokenizer: Folds the keywords the way a question is folded.
        links: The table (the shipped one by default).
    """

    def __init__(
        self, tokenizer: Tokenizer, links: Sequence[ManualLink] = _LINKS
    ) -> None:
        self._links = tuple(links)
        self._tokenizer = tokenizer
        # Folded: a keyword matches a question typed with accents or without.
        self._keys = [
            [tuple(tokenizer.folded_words(keyword)) for keyword in link.keywords]
            for link in self._links
        ]

    @property
    def links(self) -> tuple[ManualLink, ...]:
        """Every page in the table."""
        return self._links

    def matches(self, terms: Sequence[str], *, limit: int = 3) -> list[ManualLink]:
        """The pages whose keywords ``terms`` (a question's words) contain, most first.

        A two-word keyword matches only when both words are there; accents are ignored.
        """
        present = {fold(term) for term in terms}
        scored = []
        for index, (link, keys) in enumerate(zip(self._links, self._keys, strict=True)):
            hits = sum(1 for words in keys if words and set(words) <= present)
            if hits:
                scored.append((-hits, index, link))
        return [link for _hits, _index, link in sorted(scored)[:limit]]

    def vocabulary(self) -> frozenset[str]:
        """Anki's own nouns, as terms, for the scope lexicon.

        A one-word keyword is its word ("fsrs", "cloze"); a longer one is its word pairs
        ("deck+option"), which only a question about Anki has. Broad keywords are left out.
        """
        terms: set[str] = set()
        for link in self._links:
            for keyword in link.keywords:
                if keyword in _BROAD:
                    continue
                for words in (
                    self._tokenizer.words(keyword),
                    self._tokenizer.folded_words(keyword),
                ):
                    if len(words) == 1:
                        terms.add(words[0])
                    terms.update(f"{a}{Tokenizer.PAIR}{b}" for a, b in pairwise(words))
        return frozenset(terms)

    def allows(self, url: str) -> bool:
        """Whether ``url`` is one of the table's pages (the only links an answer may carry)."""
        return any(link.url == url for link in self._links)
