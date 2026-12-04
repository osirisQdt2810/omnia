"""Every English/Vietnamese pair agrees with Omnia's terminology (CONVENTIONS, "i18n").

Runs over EVERY pair, pending areas included: a pair that exists must already be right. A pair
whose line carries ``i18n: keep`` is exempt.

1. A protected term in the English (a plugin name, a provider, a model id, an Anki button or
   noun, a Memory Stages term — :func:`i18n_collect.protected_terms`) appears verbatim in the
   Vietnamese; a Vietnamese gloss in parentheses after it is fine.
2. ``{placeholders}`` are the same multiset in both halves.
3. Keyboard shortcuts (``Ctrl+K``; a key named as one: "press Enter", "the Esc key") survive.
4. A ``→`` path has as many steps in Vietnamese, and each step is that label's Vietnamese (or
   the protected English) wherever the label is known.
5. Popover markup keeps its shape: the same number of ``**Heading**`` lines and ``- `` bullets,
   and a standard heading reads as its standard Vietnamese.
6. A string in :data:`i18n_collect.STANDARD_VI` reads as its standard Vietnamese.
7. The same English reads the same in Vietnamese everywhere.
"""

from __future__ import annotations

import re
from collections import Counter, defaultdict

import pytest

from tests.i18n.i18n_collect import (
    _ROLE_TERMS,
    STANDARD_VI,
    Inventory,
    Pair,
    protected_terms,
    term_pattern,
)

_PLACEHOLDER = re.compile(r"\{\w*\}")
_COMBO = re.compile(r"\b(?:Ctrl|Cmd|Alt|Shift|Meta|Option)(?:\+[\w\[\]]+)+")
_KEYS = ("Enter", "Esc", "Escape", "Space", "Delete", "Backspace", "Tab")
_KEY_MENTION = re.compile(
    r"(?:[Pp]ress\s+|<kbd>|`)("
    + "|".join(_KEYS)
    + r")\b|\b("
    + "|".join(_KEYS)
    + r")(?:</kbd>|`|\s+key)"
)
_HEADING = re.compile(r"^\s*\*\*([^*]+)\*\*\s*$", re.MULTILINE)
_BULLET = re.compile(r"^\s*- ", re.MULTILINE)
_EDGE_PUNCT = " \t\n.,;:!?…*\"'“”‘’()"


def check_terms(pair: Pair) -> list[str]:
    problems = []
    for term in protected_terms():
        if not term_pattern(term).search(pair.en):
            continue
        if term in _ROLE_TERMS:
            found = re.search(rf"(?<![\w-]){re.escape(term)}(?![\w-])", pair.vi)
        else:
            found = re.search(
                rf"(?<![\w-]){re.escape(term)}",
                pair.vi,
                re.IGNORECASE if term[:1].islower() else 0,
            )
        if not found:
            problems.append(f"protected term {term!r} is not kept in the Vietnamese")
    return problems


def check_placeholders(pair: Pair) -> list[str]:
    en, vi = Counter(_PLACEHOLDER.findall(pair.en)), Counter(
        _PLACEHOLDER.findall(pair.vi)
    )
    return [] if en == vi else [f"placeholders differ: {dict(en)} vs {dict(vi)}"]


def check_shortcuts(pair: Pair) -> list[str]:
    problems = []
    if Counter(_COMBO.findall(pair.en)) != Counter(_COMBO.findall(pair.vi)):
        problems.append("keyboard shortcuts differ")
    for key, count in Counter(a or b for a, b in _KEY_MENTION.findall(pair.en)).items():
        if len(re.findall(rf"\b{key}\b", pair.vi)) < count:
            problems.append(f"the {key} key is not named in the Vietnamese")
    return problems


def _norm(step: str) -> str:
    return step.strip(_EDGE_PUNCT)


def check_path(pair: Pair, known: dict[str, str]) -> list[str]:
    if "→" not in pair.en:
        return []
    en_steps, vi_steps = pair.en.split("→"), pair.vi.split("→")
    if len(en_steps) != len(vi_steps):
        return [
            f"→ path has {len(en_steps)} steps in English, {len(vi_steps)} in Vietnamese"
        ]
    problems = []
    for index, (en_step, vi_step) in enumerate(zip(en_steps, vi_steps, strict=True)):
        expected = _expected_step(en_step, index, len(en_steps), known)
        if expected is None:
            continue
        vi_norm = _norm(vi_step)
        first, last = index == 0, index == len(en_steps) - 1
        if first and not last:
            ok = vi_norm.endswith(expected)
        elif last and not first:
            ok = vi_norm.startswith(expected)
        else:
            ok = vi_norm == expected or (first and expected in vi_norm)
        if not ok:
            problems.append(f"→ step {_norm(en_step)!r} should read {expected!r}")
    return problems


def _expected_step(
    en_step: str, index: int, count: int, known: dict[str, str]
) -> str | None:
    """The Vietnamese a path step must read as, or None when the label is unknown.

    An inner step is the whole text between two arrows. The first step ends with the label
    (the words before it are the sentence: "Open Tools"), the last starts with it.
    """
    words = _norm(en_step).split()
    if 0 < index < count - 1:
        candidates = [" ".join(words)]
    elif index == 0:
        candidates = [" ".join(words[i:]) for i in range(len(words))]
    else:
        candidates = [" ".join(words[:i]) for i in range(len(words), 0, -1)]
    protected = set(protected_terms())
    for candidate in candidates:
        if candidate in protected:
            return candidate
        if candidate in known:
            return _norm(known[candidate])
    return None


def check_markup(pair: Pair) -> list[str]:
    problems = []
    en_heads, vi_heads = _HEADING.findall(pair.en), _HEADING.findall(pair.vi)
    if len(en_heads) != len(vi_heads):
        problems.append(
            f"{len(en_heads)} headings in English, {len(vi_heads)} in Vietnamese"
        )
    if len(_BULLET.findall(pair.en)) != len(_BULLET.findall(pair.vi)):
        problems.append("bullet count differs")
    for en_head, vi_head in zip(en_heads, vi_heads, strict=False):
        standard = STANDARD_VI.get(en_head.strip())
        if standard is not None and vi_head.strip() != standard:
            problems.append(f"heading {en_head!r} should read {standard!r}")
    return problems


def check_standard(pair: Pair) -> list[str]:
    standard = STANDARD_VI.get(pair.en.strip())
    if standard is None or pair.vi.strip() == standard:
        return []
    return [f"{pair.en.strip()!r} reads {standard!r} everywhere"]


@pytest.fixture(scope="module")
def pairs() -> list[Pair]:
    return [pair for pair in Inventory.build().pairs if not pair.keep]


def _known(pairs: list[Pair]) -> dict[str, str]:
    known = {_norm(en): vi for en, vi in STANDARD_VI.items()}
    for pair in pairs:
        known.setdefault(_norm(pair.en), pair.vi)
    return known


def _report(problems: list[str]) -> str:
    return "\n".join(problems)


class TestEveryPairFollowsTheGlossary:
    def test_protected_terms_stay_english(self, pairs):
        problems = [f"{p.file}:{p.line}: {m}" for p in pairs for m in check_terms(p)]
        assert not problems, _report(problems)

    def test_placeholders_match(self, pairs):
        problems = [
            f"{p.file}:{p.line}: {m}" for p in pairs for m in check_placeholders(p)
        ]
        assert not problems, _report(problems)

    def test_shortcuts_survive(self, pairs):
        problems = [
            f"{p.file}:{p.line}: {m}" for p in pairs for m in check_shortcuts(p)
        ]
        assert not problems, _report(problems)

    def test_paths_translate_step_by_step(self, pairs):
        known = _known(pairs)
        problems = [
            f"{p.file}:{p.line}: {m}" for p in pairs for m in check_path(p, known)
        ]
        assert not problems, _report(problems)

    def test_popover_markup_keeps_its_shape(self, pairs):
        problems = [f"{p.file}:{p.line}: {m}" for p in pairs for m in check_markup(p)]
        assert not problems, _report(problems)

    def test_standard_strings_read_the_standard_way(self, pairs):
        problems = [f"{p.file}:{p.line}: {m}" for p in pairs for m in check_standard(p)]
        assert not problems, _report(problems)

    def test_the_same_english_reads_the_same_everywhere(self, pairs):
        seen: dict[str, dict[str, list[str]]] = defaultdict(lambda: defaultdict(list))
        for pair in pairs:
            seen[pair.en][pair.vi].append(f"{pair.file}:{pair.line}")
        problems = [
            f"{en!r}: "
            + " | ".join(f"{vi!r} at {', '.join(at)}" for vi, at in vis.items())
            for en, vis in seen.items()
            if len(vis) > 1
        ]
        assert not problems, _report(problems)


class TestTheChecksThemselves:
    """Each rule catches what it is for and lets the right thing through."""

    def test_a_dropped_term_is_caught_and_a_gloss_is_fine(self):
        assert check_terms(Pair("f", 1, "Pick a note type.", "Chọn một loại ghi chú."))
        assert not check_terms(Pair("f", 1, "Pick a note type.", "Chọn một note type."))
        assert not check_terms(Pair("f", 1, "Grades Hard.", "Chấm Hard (khó)."))

    def test_a_role_word_is_a_term_only_when_marked(self):
        assert not check_terms(Pair("f", 1, "Your choice.", "Tùy bạn."))
        assert check_terms(Pair("f", 1, "Format **choice**.", "Dạng **lựa chọn**."))

    def test_placeholders_must_match(self):
        assert check_placeholders(Pair("f", 1, "{on} of {total}", "{on} trên {tong}"))
        assert not check_placeholders(Pair("f", 1, "{on} of {total}", "{on}/{total}"))

    def test_shortcuts_must_survive(self):
        assert check_shortcuts(Pair("f", 1, "Press Ctrl+K.", "Nhấn Ctrl+L."))
        assert check_shortcuts(Pair("f", 1, "Press Enter.", "Nhấn phím xuống dòng."))
        assert not check_shortcuts(Pair("f", 1, "Enter your key.", "Nhập key."))

    def test_a_path_step_must_be_its_label(self):
        known = {"AI settings": "Cài đặt AI", "Keys": "Khóa"}
        good = Pair(
            "f",
            1,
            "Open Tools → Omnia → AI settings.",
            "Mở Tools → Omnia → Cài đặt AI.",
        )
        bad = Pair(
            "f", 1, "Open Tools → Omnia → AI settings.", "Mở Tools → Omnia → AI."
        )
        short = Pair("f", 1, "Tools → Omnia", "Tools")

        assert not check_path(good, known)
        assert check_path(bad, known)
        assert check_path(short, known)

    def test_popover_shape_and_headings(self):
        en = "**What it is**\n- A thing.\n\n**Example**\nA case."
        assert not check_markup(
            Pair("f", 1, en, "**Đây là gì**\n- Một thứ.\n\n**Ví dụ**\nMột ca.")
        )
        assert check_markup(
            Pair("f", 1, en, "**Là gì**\n- Một thứ.\n\n**Ví dụ**\nMột ca.")
        )
        assert check_markup(
            Pair("f", 1, en, "**Đây là gì**\nMột thứ.\n\n**Ví dụ**\nMột ca.")
        )
