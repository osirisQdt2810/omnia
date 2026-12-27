"""The script held against what a speech model heard (:class:`ScriptCheck`). Pure.

The whole sound is heard once, and its words lined up with the script: letter, line, letter, line.
No word times are needed, so any speech model will do.
"""

from __future__ import annotations

from collections.abc import Mapping

from omnia.core.language.spelling import WordMatch


class ScriptCheck:
    """Says which lines of a script the sound says otherwise."""

    @staticmethod
    def differs(script: Mapping[str, str], heard: str) -> dict[str, str]:
        """``{letter: what was heard}`` for each line whose words are not the script's."""
        asked: list[str] = []
        spans: dict[str, tuple[int, int]] = {}
        for letter, line in script.items():
            words = line.split()
            spans[letter] = (len(asked) + 1, len(asked) + 1 + len(words))
            asked += [letter, *words]
        said = heard.split()
        match = WordMatch.compare(asked, said)
        found: dict[str, str] = {}
        for letter, (first, end) in spans.items():
            before = [g[1] for g in match.given[:first] if g]
            after = [g[0] for g in match.given[end:] if g]
            # From the letter on, or what follows the last word known before it.
            words = said[
                (before[-1] + 1 if before else 0) : after[0] if after else None
            ]
            said_there = " ".join(words)
            if not ScriptCheck.same(script[letter], said_there):
                found[letter] = said_there
        return found

    @staticmethod
    def same(line: str, heard: str) -> bool:
        """Whether ``heard`` is the words of ``line``, all of them and no other."""
        match = WordMatch.compare(line.split(), heard)
        return not match.extra and all(ok in (True, None) for ok in match.ok)
