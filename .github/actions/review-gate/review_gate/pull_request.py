"""One PR through the ``gh`` CLI (:class:`PullRequestApi`): what the gate reads and posts.

``gh`` authenticates with ``GH_TOKEN`` (the workflow's ``GITHUB_TOKEN``). Review threads come
from GraphQL (REST has no "resolved"), the rest from REST. The gate posts nothing but its
report (ONE issue comment per PR head, carrying :attr:`PullRequestApi.MARKER` with the head's
SHA), the model reviews, and its adjudication replies on resolved model threads. A new head gets a new comment; a re-run on the same head edits that head's comment; the
older heads' comments (and the sticky one from before, whose marker names no head) are
minimised as outdated. A report-comment API error is a warning: it never fails the gate.
"""

from __future__ import annotations

import json
import re
import subprocess
from typing import Any

Item = dict[str, Any]


class ApiError(Exception):
    """A GitHub API call failed."""


class PullRequestApi:
    """The GitHub REST endpoints of one PR the gate needs."""

    MARKER = "<!-- omnia-review-gate head={head} -->"
    #: The marker, read back: the head it names (none on the old sticky comment).
    FOUND = re.compile(r"<!-- omnia-review-gate(?: head=(?P<head>[0-9a-f]+))? -->")
    AUTHOR = "github-actions[bot]"
    REPLY = (
        "mutation($id: ID!, $body: String!) { addPullRequestReviewThreadReply(input:"
        " {pullRequestReviewThreadId: $id, body: $body}) { comment { id } } }"
    )
    #: Resolve or unresolve one review thread (``{verb}`` = ``resolve`` / ``unresolve``).
    THREAD_STATE = (
        "mutation($id: ID!) {{ {verb}ReviewThread(input: {{threadId: $id}})"
        " {{ thread {{ isResolved }} }} }}"
    )
    MINIMIZE = (
        "mutation($id: ID!) { minimizeComment(input: {subjectId: $id,"
        " classifier: OUTDATED}) { minimizedComment { isMinimized } } }"
    )

    def __init__(self, repo: str, number: int) -> None:
        self._repo = repo
        self._number = number

    @property
    def number(self) -> int:
        """The PR's number."""
        return self._number

    THREADS = """
query($owner: String!, $name: String!, $number: Int!, $endCursor: String) {
  repository(owner: $owner, name: $name) {
    pullRequest(number: $number) {
      reviewThreads(first: 100, after: $endCursor) {
        pageInfo { hasNextPage endCursor }
        nodes {
          id isResolved isOutdated path line originalLine originalStartLine
          comments(first: 100) {
            totalCount
            nodes {
              author { login } authorAssociation databaseId body url
              originalCommit { oid abbreviatedOid }
            }
          }
        }
      }
    }
  }
}
"""
    #: The rest of one thread's comments, past the first 100 (``totalCount`` above, not a
    #: ``pageInfo``, says a thread has more: ``gh --paginate`` follows only one cursor).
    THREAD_COMMENTS = """
query($id: ID!, $endCursor: String) {
  node(id: $id) {
    ... on PullRequestReviewThread {
      comments(first: 100, after: $endCursor) {
        pageInfo { hasNextPage endCursor }
        nodes {
          author { login } authorAssociation databaseId body url
          originalCommit { oid abbreviatedOid }
        }
      }
    }
  }
}
"""

    def check_runs(self, sha: str) -> list[Item]:
        """Return the check runs on commit ``sha``."""
        pages = self._list(f"commits/{sha}/check-runs")
        return [run for page in pages for run in page.get("check_runs") or []]

    def reviews(self) -> list[Item]:
        """Return the PR's reviews."""
        return self._list(f"pulls/{self._number}/reviews")

    def issue_comments(self) -> list[Item]:
        """Return the PR's conversation comments."""
        return self._list(f"issues/{self._number}/comments")

    def review_threads(self) -> list[Item]:
        """Return the PR's review threads (GraphQL nodes), every page."""
        owner, _, name = self._repo.partition("/")
        pages = self.flatten(
            self._gh(
                "graphql",
                "--paginate",
                "-f",
                f"query={self.THREADS}",
                "-f",
                f"owner={owner}",
                "-f",
                f"name={name}",
                "-F",
                f"number={self._number}",
            )
        )
        threads: list[Item] = []
        for page in pages:
            if page.get("errors"):
                raise ApiError(f"GraphQL: {page['errors']}"[:300])
            pull = ((page.get("data") or {}).get("repository") or {}).get("pullRequest")
            if not pull:
                raise ApiError("GraphQL: no pull request in the answer")
            threads += pull["reviewThreads"]["nodes"]
        for thread in threads:
            comments = thread.get("comments") or {}
            nodes = comments.get("nodes") or []
            if (comments.get("totalCount") or 0) > len(nodes):
                comments["nodes"] = self._thread_comments(thread["id"])
        return threads

    def _thread_comments(self, thread_id: str) -> list[Item]:
        """Every comment of the thread ``thread_id``, every page."""
        pages = self.flatten(
            self._gh(
                "graphql",
                "--paginate",
                "-f",
                f"query={self.THREAD_COMMENTS}",
                "-f",
                f"id={thread_id}",
            )
        )
        nodes: list[Item] = []
        for page in pages:
            if page.get("errors"):
                raise ApiError(f"GraphQL: {page['errors']}"[:300])
            node = (page.get("data") or {}).get("node") or {}
            nodes += (node.get("comments") or {}).get("nodes") or []
        return nodes

    def pull(self) -> Item:
        """Return the PR itself (its title and body)."""
        return self._list(f"pulls/{self._number}")[0]

    def files(self) -> list[Item]:
        """Return the PR's changed files, each with its ``patch`` (none when binary)."""
        return self._list(f"pulls/{self._number}/files?per_page=100")

    def changed_since(self, base: str, head: str) -> set[str] | None:
        """Return the files changed from ``base`` to ``head``; ``None`` when ``head`` does
        not descend from ``base`` (a force-push) or the compare fails."""
        files = self.compare_files(base, head)
        if files is None:
            return None
        names: set[str] = set()
        for item in files:
            names.add(item.get("filename") or "")
            if item.get("previous_filename"):
                names.add(item["previous_filename"])
        return names - {""}

    def compare_files(self, base: str, head: str) -> list[Item] | None:
        """Return the changed files (each with its ``patch``) from ``base`` to ``head``;
        ``None`` when ``head`` does not descend from ``base`` (a force-push) or the compare
        fails."""
        try:
            pages = self._list(f"compare/{base}...{head}")
        except ApiError as error:
            print(f"::warning::could not compare {base[:7]}...{head[:7]}: {error}")
            return None
        if not pages or pages[0].get("status") not in ("ahead", "identical"):
            return None
        return [item for page in pages for item in page.get("files") or []]

    def file_text(self, path: str, ref: str) -> str | None:
        """Return ``path`` at ``ref`` as text; ``None`` when it does not exist there.

        Raises:
            ApiError: The read failed, including a 404 for ``ref`` itself ("No commit found
                for the ref"): the file is unknown then, never gone.
        """
        try:
            return self._gh(
                "-H",
                "Accept: application/vnd.github.raw",
                f"repos/{self._repo}/contents/{path}?ref={ref}",
            )
        except ApiError as error:
            if "No commit found" in str(error):
                raise
            if "404" in str(error) or "Not Found" in str(error):
                return None
            raise

    def post_review(self, payload: Item) -> Item:
        """Post one PR review (its body and inline comments) and return it."""
        answer = self._gh(
            "-X",
            "POST",
            f"repos/{self._repo}/pulls/{self._number}/reviews",
            "--input",
            "-",
            stdin=json.dumps(payload),
        )
        return self.flatten(answer)[0]

    def comment(self, body: str) -> None:
        """Post ``body`` as a PR conversation comment (a request to a review bot)."""
        self._gh(
            "-X",
            "POST",
            f"repos/{self._repo}/issues/{self._number}/comments",
            "-f",
            f"body={body}",
        )

    def reply_to_thread(self, thread_id: str, body: str) -> None:
        """Reply ``body`` on the review thread ``thread_id`` (its GraphQL node id)."""
        self._graphql(self.REPLY, thread_id, body=body)

    def edit_review_comment(self, comment_id: int, body: str) -> None:
        """Replace the body of the review comment ``comment_id`` (one the gate posted)."""
        self._gh(
            "-X",
            "PATCH",
            f"repos/{self._repo}/pulls/comments/{comment_id}",
            "-f",
            f"body={body}",
        )

    def set_resolved(self, thread_id: str, resolved: bool) -> None:
        """Resolve (or unresolve) the review thread ``thread_id``."""
        verb = "resolve" if resolved else "unresolve"
        self._graphql(self.THREAD_STATE.format(verb=verb), thread_id)

    def react(self, comment_id: int, content: str) -> None:
        """Add the reaction ``content`` (``eyes``) to the PR conversation comment."""
        self._gh(
            "-X",
            "POST",
            f"repos/{self._repo}/issues/comments/{comment_id}/reactions",
            "-f",
            f"content={content}",
        )

    def pipeline_runs(self, workflow: str, head: str) -> list[Item]:
        """The ``pull_request`` runs of the caller's ``workflow`` file on commit ``head``,
        newest first."""
        pages = self._list(
            f"actions/workflows/{workflow}/runs?head_sha={head}&event=pull_request"
        )
        return [run for page in pages for run in page.get("workflow_runs") or []]

    def run_jobs(self, run_id: int) -> list[Item]:
        """The jobs of the latest attempt of run ``run_id``."""
        pages = self._list(f"actions/runs/{run_id}/jobs")
        return [job for page in pages for job in page.get("jobs") or []]

    def rerun_job(self, job_id: int) -> None:
        """Re-run job ``job_id`` and the jobs that depend on it."""
        self._gh("-X", "POST", f"repos/{self._repo}/actions/jobs/{job_id}/rerun")

    def _graphql(self, query: str, node_id: str, **fields: str) -> None:
        args = ["graphql", "-f", f"query={query}", "-f", f"id={node_id}"]
        for name, value in fields.items():
            args += ["-f", f"{name}={value}"]
        answer = self.flatten(self._gh(*args))
        if any(page.get("errors") for page in answer):
            raise ApiError(f"GraphQL: {answer[0].get('errors')}"[:300])

    def publish_report(self, body: str, head: str) -> None:
        """Post ``head``'s report, or edit the one an earlier run on it posted, then minimise
        the older heads' reports. An API error is printed as a warning, never raised.

        The older reports are minimised only once this one is written (a failed write leaves
        the last one visible) and only while ``head`` is still the PR's head (a re-run for a
        superseded head must not hide the live head's report).
        """
        try:
            current, older = self.report_comments(self.issue_comments(), head)
        except ApiError as error:
            print(f"::warning::could not read the PR's comments: {error}")
            return
        body = f"{self.MARKER.format(head=head)}\n{body}"
        try:
            if current:
                path = f"repos/{self._repo}/issues/comments/{current[-1]['id']}"
                self._gh("-X", "PATCH", path, "-f", f"body={body}")
            else:
                path = f"repos/{self._repo}/issues/{self._number}/comments"
                self._gh("-X", "POST", path, "-f", f"body={body}")
        except ApiError as error:
            print(f"::warning::could not post the gate comment: {error}")
            return
        if not self._is_live(head):
            print(
                f"::notice::{head[:7]} is no longer the PR's head: the other reports are"
                " left as they are"
            )
            return
        for comment in older:
            try:
                self.minimize(comment["node_id"])
            except (ApiError, KeyError) as error:
                print(
                    f"::warning::could not minimise gate comment {comment.get('id')}: {error}"
                )

    def _is_live(self, head: str) -> bool:
        """Whether ``head`` is the PR's head now (True when that cannot be read)."""
        try:
            live = (self.pull().get("head") or {}).get("sha")
        except (ApiError, IndexError) as error:
            print(f"::warning::could not read the PR's head: {error}")
            return True
        return not live or live == head

    @classmethod
    def report_comments(
        cls, comments: list[Item], head: str
    ) -> tuple[list[Item], list[Item]]:
        """Split the gate's own report comments into ``head``'s and the older heads'.

        A comment counts when the gate's author posted it and it carries the marker; one whose
        marker names no head (the sticky comment before reports were per head) is older.
        """
        current: list[Item] = []
        older: list[Item] = []
        for comment in comments:
            if (comment.get("user") or {}).get("login") != cls.AUTHOR:
                continue
            found = cls.FOUND.search(comment.get("body") or "")
            if found:
                (current if found["head"] == head else older).append(comment)
        return current, older

    def minimize(self, node_id: str) -> None:
        """Hide one comment as outdated (GraphQL ``minimizeComment``)."""
        answer = self.flatten(
            self._gh("graphql", "-f", f"query={self.MINIMIZE}", "-f", f"id={node_id}")
        )
        if any(page.get("errors") for page in answer):
            raise ApiError(f"GraphQL: {answer[0].get('errors')}"[:300])

    def _list(self, path: str) -> list[Item]:
        return self.flatten(self._gh("--paginate", f"repos/{self._repo}/{path}"))

    @staticmethod
    def flatten(text: str) -> list[Item]:
        """Return the items of ``gh api --paginate`` output: one JSON value per page.

        A page that is an array contributes its items; one that is an object, itself.
        """
        decoder = json.JSONDecoder()
        items: list[Item] = []
        index = 0
        text = text.strip()
        try:
            while index < len(text):
                value: Any
                value, index = decoder.raw_decode(text, index)
                items.extend(value if isinstance(value, list) else [value])
                while index < len(text) and text[index].isspace():
                    index += 1
        except json.JSONDecodeError as error:
            raise ApiError(f"unreadable API output: {error}") from error
        return items

    @classmethod
    def gh(cls, *args: str) -> str:
        """Run ``gh api`` with ``args`` and return its output; raise :class:`ApiError`.

        The one ``gh`` runner the packages beside this one reuse (the tech-debt collector).
        """
        return cls._gh(*args)

    @staticmethod
    def _gh(*args: str, stdin: str | None = None) -> str:
        try:
            done = subprocess.run(
                ["gh", "api", *args],
                input=stdin,
                capture_output=True,
                text=True,
                encoding="utf-8",
                check=False,
                timeout=60,
            )
        except (OSError, subprocess.TimeoutExpired) as error:
            raise ApiError(str(error)) from error
        if done.returncode != 0:
            raise ApiError(
                (done.stderr or done.stdout).strip()[:300] or "gh api failed"
            )
        return done.stdout
