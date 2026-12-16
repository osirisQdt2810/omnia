"""One repo's PRs and its "Tech debt" issue through ``gh`` (:class:`TechDebtApi`).

``gh`` authenticates with ``GH_TOKEN``: in CI the caller's ``GITHUB_TOKEN`` (``issues:
write``, ``pull-requests: read``, ``contents: read``), locally the maintainer's login (the
one-off ``--seed`` and ``--migrate``); the ``touched`` mode also needs ``pull-requests: write``
for its sticky comment. A PR's threads, reviews and comments are read with the review gate's
:class:`~review_gate.pull_request.PullRequestApi`; every call goes through its ``gh`` runner
and raises :class:`~review_gate.pull_request.ApiError`.
"""

from __future__ import annotations

from typing import Any
from urllib.parse import quote

from review_gate.pull_request import ApiError, PullRequestApi
from tech_debt.issue import DebtLedger

Item = dict[str, Any]


class TechDebtApi:
    """The endpoints of one repo the tech-debt run needs."""

    PIN = "mutation($id: ID!) { pinIssue(input: {issueId: $id}) { issue { number } } }"

    def __init__(self, repo: str) -> None:
        self._repo = repo

    @property
    def authors(self) -> frozenset[str]:
        """The bot whose item comments are read; the repo's owner, members and collaborators
        are trusted by ``author_association`` (:meth:`DebtLedger.trusted`)."""
        return frozenset({PullRequestApi.AUTHOR})

    def ledger(self) -> tuple[Item | None, DebtLedger]:
        """Return the open "Tech debt" issue (``None`` when missing) and its items."""
        issue = self.find_issue()
        if issue is None:
            return None, DebtLedger()
        comments = self._get(
            f"issues/{issue['number']}/comments?per_page=100", paginate=True
        )
        return issue, DebtLedger(issue.get("body") or "", comments, self.authors)

    def post_comment(self, number: int, body: str) -> Item:
        """Post a comment on issue ``number`` and return it (its id and ``html_url``)."""
        return PullRequestApi.flatten(
            PullRequestApi.gh(
                "-X",
                "POST",
                f"repos/{self._repo}/issues/{number}/comments",
                "-f",
                f"body={body}",
            )
        )[0]

    def comment(self, comment_id: int) -> Item:
        """Return comment ``comment_id`` as it is now."""
        return PullRequestApi.flatten(
            PullRequestApi.gh(f"repos/{self._repo}/issues/comments/{comment_id}")
        )[0]

    def edit_comment(self, comment_id: int, body: str) -> Item:
        """Replace comment ``comment_id``'s body and return the comment."""
        return PullRequestApi.flatten(
            PullRequestApi.gh(
                "-X",
                "PATCH",
                f"repos/{self._repo}/issues/comments/{comment_id}",
                "-f",
                f"body={body}",
            )
        )[0]

    def pull(self, number: int) -> Item:
        """Return PR ``number`` (its body and ``merged_at``)."""
        return self._get(f"pulls/{number}")[0]

    def merged_pulls(self, limit: int) -> list[int]:
        """Return the numbers of the ``limit`` most recently merged PRs, oldest first."""
        pulls = self._get("pulls?state=closed&per_page=100", paginate=True)
        merged = sorted(
            (p for p in pulls if p.get("merged_at")),
            key=lambda p: p["merged_at"],
            reverse=True,
        )[:limit]
        return [p["number"] for p in reversed(merged)]

    def sources(self, number: int) -> tuple[list[Item], list[Item], list[Item]]:
        """Return PR ``number``'s review threads, reviews and conversation comments."""
        pull = PullRequestApi(self._repo, number)
        return pull.review_threads(), pull.reviews(), pull.issue_comments()

    def changed_files(self, number: int) -> list[str]:
        """Return the files PR ``number`` changes (a renamed file under both names)."""
        files = self._get(f"pulls/{number}/files?per_page=100", paginate=True)
        names = [f.get("filename") or "" for f in files]
        names += [f["previous_filename"] for f in files if f.get("previous_filename")]
        return [n for n in names if n]

    def sync_comment(self, number: int, marker: str, body: str | None) -> str:
        """Make PR ``number``'s one comment carrying ``marker`` say ``body``: post it, edit
        it, or delete it when ``body`` is ``None``. Return what was done."""
        mine = [
            c
            for c in self._get(f"issues/{number}/comments?per_page=100", paginate=True)
            if (c.get("user") or {}).get("login") == PullRequestApi.AUTHOR
            and marker in (c.get("body") or "")
        ]
        comments = f"repos/{self._repo}/issues/comments"
        if body is None:
            for comment in mine:
                PullRequestApi.gh("-X", "DELETE", f"{comments}/{comment['id']}")
            return "deleted" if mine else "nothing to do"
        if not mine:
            PullRequestApi.gh(
                "-X",
                "POST",
                f"repos/{self._repo}/issues/{number}/comments",
                "-f",
                f"body={body}",
            )
            return "posted"
        if (mine[-1].get("body") or "").replace("\r\n", "\n") == body:
            return "up to date"
        PullRequestApi.gh(
            "-X", "PATCH", f"{comments}/{mine[-1]['id']}", "-f", f"body={body}"
        )
        return "updated"

    def find_issue(self) -> Item | None:
        """Return the open issue titled "Tech debt" (labelled ``tech-debt``), if any."""
        issues = self._get(
            f"issues?state=open&labels={DebtLedger.LABEL}&per_page=100", paginate=True
        )
        for issue in issues:
            if issue.get("title") == DebtLedger.TITLE and "pull_request" not in issue:
                return issue
        return None

    def create_issue(self, body: str) -> Item:
        """Create the issue (labelled, and pinned when the token may), and return it."""
        try:
            PullRequestApi.gh(
                "-X",
                "POST",
                f"repos/{self._repo}/labels",
                "-f",
                f"name={DebtLedger.LABEL}",
                "-f",
                "color=c5def5",
                "-f",
                "description=Non-blocking review findings (the Tech debt issue)",
            )
        except ApiError as error:
            if "already_exists" not in str(error):
                print(
                    f"::warning::could not create the {DebtLedger.LABEL} label: {error}"
                )
        issue = PullRequestApi.flatten(
            PullRequestApi.gh(
                "-X",
                "POST",
                f"repos/{self._repo}/issues",
                "-f",
                f"title={DebtLedger.TITLE}",
                "-f",
                f"body={body}",
                "-f",
                f"labels[]={DebtLedger.LABEL}",
            )
        )[0]
        try:
            PullRequestApi.gh(
                "graphql", "-f", f"query={self.PIN}", "-f", f"id={issue['node_id']}"
            )
        except ApiError as error:
            print(f"::warning::could not pin the issue: {error}")
        return issue

    def update_issue(self, number: int, body: str) -> None:
        """Replace issue ``number``'s body."""
        PullRequestApi.gh(
            "-X", "PATCH", f"repos/{self._repo}/issues/{number}", "-f", f"body={body}"
        )

    def exists(self, path: str, ref: str) -> bool:
        """Whether ``path`` exists on ``ref``; an error other than 404 counts as existing,
        so an outage never ticks or drops an item."""
        try:
            PullRequestApi.gh(
                f"repos/{self._repo}/contents/{quote(path)}?ref={quote(ref)}"
            )
        except ApiError as error:
            if "404" in str(error):
                return False
            print(f"::warning::could not check {path}: {error}")
        return True

    def _get(self, path: str, paginate: bool = False) -> list[Item]:
        args = ["--paginate"] if paginate else []
        return PullRequestApi.flatten(
            PullRequestApi.gh(*args, f"repos/{self._repo}/{path}")
        )
