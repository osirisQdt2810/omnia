"""Which events start a review round (:class:`RoundRouter`).

- ``pull_request_review_comment`` (``created``): a reply on a review thread by a trusted
  author (``OWNER``, ``MEMBER``, ``COLLABORATOR``) asks for the model threads it answers to be
  adjudicated (:data:`REPLIES`).
- ``issue_comment`` (``created``) on a PR whose first word is ``/review`` (:data:`REVIEW`: a
  fresh model review of the head, ignoring the same-head cache) or ``/adjudicate``
  (:data:`ADJUDICATE`: every resolved-without-fix blocker judged again), by a trusted author.

- ``pull_request`` (``labeled``) with the ``automerge`` label (:data:`MERGE`): the
  pipeline's Auto-merge job is re-run on the head. The pipeline itself no longer starts on
  ``labeled``: a PR opened with the label fired ``opened`` and ``labeled`` together, and the
  second full run cancelled the first on the same head (a cancelled suite in the PR list).

Everything else is :data:`IGNORE`, with the reason; a bot's comment always is, so the gate's
own replies never start a round (the loop guard).

Pure: stdlib only, no I/O.
"""

from __future__ import annotations

import datetime
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any, ClassVar

Item = dict[str, Any]

REPLIES = "replies"
REVIEW = "review"
ADJUDICATE = "adjudicate"
MERGE = "merge"
IGNORE = "ignore"


@dataclass(frozen=True)
class Route:
    """What one comment event asks for, on which PR, from which comment."""

    action: str
    pr: int = 0
    comment_id: int = 0
    why: str = ""


class RoundRouter:
    """Routes a comment event to a review round, or ignores it."""

    TRUSTED = frozenset({"OWNER", "MEMBER", "COLLABORATOR"})
    COMMANDS: ClassVar[Mapping[str, str]] = {
        "/review": REVIEW,
        "/adjudicate": ADJUDICATE,
    }
    LABEL = "automerge"

    @classmethod
    def route(cls, event: str, payload: Mapping[str, Any]) -> Route:
        """The round ``payload`` of the ``event`` asks for."""
        if event == "pull_request":
            return cls._label(payload)
        comment = payload.get("comment") or {}
        if payload.get("action") != "created":
            return Route(IGNORE, why=f"action {payload.get('action')!r}")
        if cls.is_bot(comment.get("user") or {}):
            return Route(IGNORE, why="a bot's comment (the gate never answers itself)")
        if comment.get("author_association") not in cls.TRUSTED:
            return Route(IGNORE, why="not by the owner, a member or a collaborator")
        if event == "pull_request_review_comment":
            if not comment.get("in_reply_to_id"):
                return Route(IGNORE, why="a new review comment, not a reply")
            number = (payload.get("pull_request") or {}).get("number") or 0
            return Route(REPLIES, number, comment.get("id") or 0)
        if event == "issue_comment":
            issue = payload.get("issue") or {}
            if not issue.get("pull_request"):
                return Route(IGNORE, why="a comment on an issue, not a PR")
            action = cls.command(comment.get("body") or "")
            if not action:
                return Route(IGNORE, why="no /review or /adjudicate command")
            return Route(action, issue.get("number") or 0, comment.get("id") or 0)
        return Route(IGNORE, why=f"event {event!r}")

    @classmethod
    def _label(cls, payload: Mapping[str, Any]) -> Route:
        label = (payload.get("label") or {}).get("name")
        if payload.get("action") != "labeled" or label != cls.LABEL:
            return Route(IGNORE, why=f"not the {cls.LABEL} label")
        return Route(MERGE, (payload.get("pull_request") or {}).get("number") or 0)

    #: Bots whose login may come without the ``[bot]`` suffix (GraphQL drops it) and whose
    #: account type may read ``User``.
    BOTS = frozenset(
        {
            "github-actions",
            "coderabbitai",
            "cubic-dev-ai",
            "claude",
            "copilot",
            "dependabot",
        }
    )

    @classmethod
    def is_bot(cls, user: Mapping[str, Any]) -> bool:
        """Whether ``user`` is a bot (the workflow token, CodeRabbit, Cubic …)."""
        login = (user.get("login") or "").lower()
        return (
            user.get("type") == "Bot"
            or login.endswith("[bot]")
            or login.endswith("-bot")
            or login in cls.BOTS
        )

    @classmethod
    def command(cls, body: str) -> str:
        """The command a comment starts with (its first word); empty when none."""
        words = body.strip().split(maxsplit=1)
        return cls.COMMANDS.get(words[0].lower(), "") if words else ""

    @classmethod
    def latest(cls, comments: Sequence[Item], action: str) -> str:
        """When (ISO time) the newest trusted comment asking for ``action`` was posted;
        empty when none did."""
        times = [
            c.get("created_at") or ""
            for c in comments
            if not cls.is_bot(c.get("user") or {})
            and c.get("author_association") in cls.TRUSTED
            and cls.command(c.get("body") or "") == action
        ]
        return max(times, key=cls.moment, default="")

    @staticmethod
    def moment(stamp: str) -> datetime.datetime:
        """An API timestamp (``2026-12-14T10:00:00Z``, any precision or offset) as an aware
        time; the earliest time when it is empty or unreadable."""
        try:
            moment = datetime.datetime.fromisoformat(stamp.replace("Z", "+00:00"))
        except ValueError:
            return datetime.datetime.min.replace(tzinfo=datetime.timezone.utc)
        if moment.tzinfo is None:
            moment = moment.replace(tzinfo=datetime.timezone.utc)
        return moment
