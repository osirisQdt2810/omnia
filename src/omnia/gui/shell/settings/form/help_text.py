"""A setting's help, as its row shows it: one line under the label, the rest behind its ⓘ.

A row's help says what the setting does, in a line; anything longer is for someone who wants to
know more, and printing all of it under every row turns a form into an essay. So the line under
the label is the help's first sentence, and a setting whose help says more than that is a
non-obvious one: its label gets an ⓘ (``gui/shell/kit/web/info-marker.js``) whose popover — on hover,
focus or click — reads the whole explanation. A setting whose help is one sentence has nothing
behind an ⓘ, and gets none.

Pure: no Qt, no ``aqt``; the words are already in the interface language.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from omnia.core.language.i18n import ShortcutLabel

#: A sentence ends at ``.``, ``!`` or ``?`` followed by a space and then a capital, a digit or an
#: opening quote or bracket — so "e.g. a hidden player" and "0.6" do not end one.
_SENTENCE_END = re.compile(r"[.!?](?=\s+(\S))")
_OPENS_A_SENTENCE = re.compile(r"[0-9“\"(]")
#: A bullet of a sectioned help.
_BULLET = "•"
#: The section titles of a sectioned help, in both interface languages (casefolded).
_HEADINGS = frozenset(
    title.casefold()
    for title in (
        "What it is",
        "What it's for",
        "Formula",
        "Example",
        "Examples",
        "Details",
        "Watch out",
        "Là gì",
        "Để làm gì",
        "Công thức",
        "Ví dụ",
        "Chi tiết",
        "Lưu ý",
    )
)


def _is_heading(line: str) -> bool:
    """Whether ``line`` is one of a sectioned help's section titles ("What it is")."""
    return line.strip().replace("’", "'").casefold() in _HEADINGS


@dataclass(frozen=True)
class HelpText:
    """One setting's help text, split into its row's line and the explanation behind its ⓘ."""

    text: str

    @property
    def line(self) -> str:
        """The first sentence of the help's first line (the whole line when it has no end)."""
        first, _ = self._split()
        return first

    @property
    def info(self) -> str:
        """The whole explanation when it says more than :attr:`line`, else ``""`` (no ⓘ)."""
        _, rest = self._split()
        return self.text.strip() if rest else ""

    def payload(self) -> dict[str, str]:
        """``{"help": line, "info": explanation}``, as a row's payload carries them.

        A shortcut the help names (``e.g. Ctrl+Shift+R``) is written as this computer's
        keyboard labels it.
        """
        keys = ShortcutLabel()
        return {"help": keys.in_text(self.line), "info": keys.in_text(self.info)}

    def _split(self) -> tuple[str, str]:
        text = self.text.strip()
        line, _, after = text.partition("\n")
        # A sectioned help ("What it is" then "• …" bullets): its row line is the first
        # bullet, never the section title.
        if _is_heading(line) and after.lstrip().startswith(_BULLET):
            bullet, _, more = after.lstrip().partition("\n")
            line, after = bullet[len(_BULLET) :].strip(), text
            first, rest = HelpText(line)._split()
            return first, after if (rest or more) else ""
        for found in _SENTENCE_END.finditer(line):
            following = found.group(1)
            if following != following.lower() or _OPENS_A_SENTENCE.match(following):
                rest = line[found.end() :].strip()
                return line[: found.end()], "\n".join(
                    part for part in (rest, after) if part
                )
        return line, after.strip()
