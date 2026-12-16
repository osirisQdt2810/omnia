"""One adjudicator's verdict on a resolved model finding (:class:`Adjudication`).

The gate posts it as ONE reply on the finding's thread, with the marker
:attr:`Adjudication.MARKER` naming the dispute's key (a hash of the code around the finding
and the author's replies), the head it was judged on, the provider and the verdict. That reply
is the cache: while the code there and the replies are unchanged, every later run (on any
head) reads it back (:meth:`Adjudication.posted`) and neither asks again nor posts again; a
real re-adjudication edits that reply instead of adding one. Only a reply by the workflow
token counts, and only the last marker in it, so nobody can post or quote a verdict by hand.

``valid`` / ``invalid`` are the adjudicator's JSON words and stay internal: what people read
names what was judged (the finding) and the outcome (:attr:`Adjudication.outcome`).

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
    """``provider`` (``groq``) judged a finding ``valid`` (a defect) or ``invalid`` on
    ``head``, for the dispute whose code and replies hash to ``key``."""

    provider: str
    verdict: str
    reason: str
    head: str
    key: str = ""
    #: A check before the finding blocks (a second provider confirming a hosted bot's
    #: finding), not an adjudication of an author's reply.
    confirmation: bool = False

    MARKER = (
        "<!-- omnia-adjudication key={key} head={head} provider={provider}"
        " verdict={verdict}{kind} -->"
    )
    FOUND = re.compile(
        r"<!-- omnia-adjudication key=(?P<key>[0-9a-f]*) head=(?P<head>[0-9a-f]+)"
        r" provider=(?P<provider>[\w-]+) verdict=(?P<verdict>valid|invalid)"
        r"(?: kind=(?P<kind>confirm))? -->"
    )
    #: The workflow token's login, in GraphQL and in REST.
    AUTHORS = frozenset({"github-actions", "github-actions[bot]"})
    REASON = "Reason: "

    @property
    def clears(self) -> bool:
        """Whether this verdict clears the finding (only ``invalid`` does)."""
        return self.verdict == INVALID

    @property
    def outcome(self) -> str:
        """The verdict in the report's words."""
        if self.clears:
            return "cleared: not a defect"
        return "still blocking: finding stands"

    def status(self) -> str:
        """Why the finding still blocks, for the gate report."""
        return (
            f"resolved without a fix; {self.outcome} (adjudicator {self.provider}):"
            f" {self.reason}"
        )

    def reply(self) -> str:
        """The thread reply that records this verdict (and caches it for its key)."""
        if self.confirmation and self.clears:
            ruling = (
                "**the finding is not confirmed** — a second model read it against the"
                " current code and found no defect. It does not block; it goes to Tech"
                " debt."
            )
        elif self.confirmation:
            ruling = (
                "**the finding is confirmed** — a second model agrees it is a real"
                " defect. It blocks until fixed."
            )
        elif self.clears:
            ruling = (
                "**the finding is not a real defect** — the author's reply holds."
                " Cleared; it no longer blocks."
            )
        else:
            ruling = (
                "**the finding still stands** — the reply does not resolve it. It keeps"
                " blocking until fixed."
            )
        marker = self.MARKER.format(
            key=self.key,
            head=self.head,
            provider=self.provider,
            verdict=self.verdict,
            kind=" kind=confirm" if self.confirmation else "",
        )
        return (
            f"**Review gate adjudication** (`{self.provider}`, head `{self.head[:7]}`):"
            f" {ruling}\n\nReason: {self.reason}\n\n{marker}"
        )

    @classmethod
    def read(cls, login: str, body: str) -> Adjudication | None:
        """The verdict a reply records; ``None`` when it is not the gate's adjudication."""
        if login not in cls.AUTHORS:
            return None
        markers = list(cls.FOUND.finditer(body))
        if not markers:
            return None
        marker = markers[-1]
        reason = [
            line[len(cls.REASON) :]
            for line in body.splitlines()
            if line.startswith(cls.REASON)
        ]
        return cls(
            marker["provider"],
            marker["verdict"],
            reason[-1] if reason else "",
            marker["head"],
            marker["key"],
            marker["kind"] == "confirm",
        )

    @classmethod
    def latest(
        cls, replies: Sequence[tuple[str, str]], confirmation: bool | None = None
    ) -> Adjudication | None:
        """The newest verdict the gate posted among ``(login, body)`` replies; of one kind
        only when ``confirmation`` says which (a confirmation, or an adjudication)."""
        found = None
        for login, body in replies:
            verdict = cls.read(login, body)
            if verdict is not None and confirmation in (None, verdict.confirmation):
                found = verdict
        return found

    @classmethod
    def posted(
        cls, replies: Sequence[tuple[str, str]], key: str, confirmation: bool = False
    ) -> Adjudication | None:
        """The newest verdict of that kind the gate posted for the dispute ``key``."""
        found = None
        for login, body in replies:
            verdict = cls.read(login, body)
            if (
                verdict is not None
                and verdict.key == key
                and verdict.confirmation == confirmation
            ):
                found = verdict
        return found

    @classmethod
    def is_reply(cls, login: str, body: str) -> bool:
        """Whether a reply is one of the gate's adjudications (not the author's argument)."""
        return cls.read(login, body) is not None
