"""One adjudicator's verdict on a resolved model finding (:class:`Adjudication`).

The gate posts it as a reply on the finding's thread, with the marker
:attr:`Adjudication.MARKER` naming the head, the provider and the verdict. That reply is the
cache: a later run on the same head reads it back (:meth:`Adjudication.posted`) instead of
asking again. Only a reply by the workflow token counts, so nobody can post a verdict by hand.

Pure: stdlib only, no I/O.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass

VALID = "valid"
INVALID = "invalid"


@dataclass(frozen=True)
class Adjudication:
    """``provider`` (``groq``) judged a finding ``valid`` (a defect) or ``invalid`` on ``head``."""

    provider: str
    verdict: str
    reason: str
    head: str

    MARKER = (
        "<!-- omnia-adjudication head={head} provider={provider} verdict={verdict} -->"
    )
    FOUND = re.compile(
        r"<!-- omnia-adjudication head=(?P<head>[0-9a-f]+) provider=(?P<provider>[\w-]+)"
        r" verdict=(?P<verdict>valid|invalid) -->"
    )
    #: The workflow token's login, in GraphQL and in REST.
    AUTHORS = frozenset({"github-actions", "github-actions[bot]"})

    @property
    def clears(self) -> bool:
        """Whether this verdict clears the finding (only ``invalid`` does)."""
        return self.verdict == INVALID

    def status(self) -> str:
        """Why the finding still blocks, for the gate report."""
        return (
            f"resolved without a fix; adjudicator {self.provider} says {self.verdict}:"
            f" {self.reason}"
        )

    def reply(self) -> str:
        """The thread reply that records this verdict (and caches it for the head)."""
        if self.clears:
            outcome = "the finding is cleared."
        else:
            outcome = "the finding still blocks the merge until the code is fixed."
        marker = self.MARKER.format(
            head=self.head, provider=self.provider, verdict=self.verdict
        )
        return (
            f"**Review gate adjudication** (`{self.provider}`, head `{self.head[:7]}`):"
            f" **{self.verdict}**. This thread was resolved without a change to the"
            f" flagged lines, so an independent model was asked; {outcome}\n\n"
            f"> {self.reason}\n\n{marker}"
        )

    @classmethod
    def posted(
        cls, replies: Sequence[tuple[str, str]], head: str
    ) -> Adjudication | None:
        """The newest verdict the gate posted for ``head`` among ``(login, body)`` replies."""
        found = None
        for login, body in replies:
            marker = cls.FOUND.search(body)
            if login not in cls.AUTHORS or not marker or marker["head"] != head:
                continue
            quoted = [line[2:] for line in body.splitlines() if line.startswith("> ")]
            found = cls(marker["provider"], marker["verdict"], " ".join(quoted), head)
        return found

    @classmethod
    def is_reply(cls, login: str, body: str) -> bool:
        """Whether a reply is one of the gate's adjudications (not the author's argument)."""
        return login in cls.AUTHORS and bool(cls.FOUND.search(body))
