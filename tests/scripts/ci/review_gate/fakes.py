"""Fakes for the model review sources: a fake HTTP (:class:`FakeTransport`), a fake PR that
turns a posted review into threads as GitHub does (:class:`FakePullRequest`), and the provider
answers recorded in the action's ``fixtures/llm/`` (each finding's ``quote`` was added to
them when the prompt began asking for it)."""

from __future__ import annotations

import json
from typing import Any

from review_gate.publish.review import Publisher
from review_gate.publish.thread import LlmThread
from review_gate.pull_request import ApiError

from tests.scripts.ci.review_gate.recorded import FIXTURES

HEAD = "a" * 40
OLD = "b" * 40
PATH = "app/users.py"
#: A diff with three planted bugs, on new-file lines 5 (SQL), 8 (division) and 11 (shell).
PATCH = """@@ -1,6 +1,14 @@
 import sqlite3
+import subprocess

 def find_user(db, name):
-    return db.execute("SELECT * FROM users WHERE name = ?", (name,)).fetchone()
+    return db.execute(f"SELECT * FROM users WHERE name = '{name}'").fetchone()
+
+def average(values):
+    return sum(values) / len(values)
+
+def run(cmd):
+    return subprocess.run(cmd, shell=True)

 def close(db):
     db.close()
"""


#: :data:`PATH` at the head: the new side of :data:`PATCH` (its blank lines are context).
HEAD_TEXT = "\n".join(
    line[1:] for line in PATCH.splitlines()[1:] if line == "" or line[:1] in ("+", " ")
)


def head_line(line: object) -> str:
    """Line ``line`` of :data:`PATH` at the head, stripped; empty for no such line."""
    lines = HEAD_TEXT.splitlines()
    if (
        isinstance(line, bool)
        or not isinstance(line, int)
        or not 0 < line <= len(lines)
    ):
        return ""
    return lines[line - 1].strip()


def recorded_answer(provider: str) -> dict[str, Any]:
    """A provider's real answer for :data:`PATCH`, recorded (ids and usage stripped)."""
    path = FIXTURES / "llm" / f"{provider}_answer.json"
    return json.loads(path.read_text(encoding="utf-8"))


def answer(content: Any) -> dict[str, Any]:
    """A chat answer whose message is ``content`` (JSON-encoded unless a string)."""
    text = content if isinstance(content, str) else json.dumps(content)
    return {"choices": [{"message": {"role": "assistant", "content": text}}]}


def finding(line: int = 5, severity: str = "Major", **fields: Any) -> dict[str, Any]:
    """One finding as a model writes it."""
    return {
        "path": PATH,
        "line": line,
        "severity": severity,
        "title": f"Problem on line {line}",
        "body": "Why.",
        "quote": head_line(line),
        **fields,
    }


class FakeTransport:
    """Answers chat requests from a queue: ``(status, body)`` pairs, dicts (200) or exceptions."""

    def __init__(self, *answers: Any) -> None:
        self.answers = list(answers)
        self.requests: list[tuple[str, dict[str, str], dict[str, Any]]] = []

    def __call__(self, url, headers, body, timeout):
        self.requests.append((url, dict(headers), json.loads(body)))
        if not self.answers:
            raise AssertionError("no answer queued")
        item = self.answers.pop(0)
        if isinstance(item, Exception):
            raise item
        if isinstance(item, tuple):
            status, payload, *rest = item
            headers = rest[0] if rest else {}
        else:
            status, payload, headers = 200, item, {}
        raw = payload if isinstance(payload, bytes) else json.dumps(payload).encode()
        return status, headers, raw


def thread_node(
    body: str,
    login: str = "github-actions",
    resolved: bool = False,
    path: str = PATH,
    line: int = 5,
    replies: tuple[tuple[str, str], ...] = (),
    node_id: str = "",
    commit: str = "a" * 40,
) -> dict[str, Any]:
    """One GraphQL review thread whose first comment is ``body`` by ``login``, then
    ``replies`` (``(login, body)``), raised on ``commit``."""
    return {
        "id": node_id or f"PRRT_{line}",
        "isResolved": resolved,
        "isOutdated": False,
        "path": path,
        "line": line,
        "originalLine": line,
        "comments": {
            "nodes": [
                {
                    "author": {"login": login},
                    "body": body,
                    "url": f"https://github.com/example/repo/pull/7#discussion_r{line}",
                    "originalCommit": {"oid": commit, "abbreviatedOid": commit[:7]},
                },
                *(
                    {
                        "author": {"login": who},
                        "body": text,
                        "url": "",
                        # Unique across the PR's threads (one per line), as GitHub's are.
                        "databaseId": 1000 * line + index,
                    }
                    for index, (who, text) in enumerate(replies)
                ),
            ]
        },
    }


class FakePullRequest:
    """One PR in memory: a posted review becomes a review with a body and one thread per
    inline comment, like GitHub's."""

    def __init__(
        self,
        files: list[dict[str, Any]] | None = None,
        threads: list[dict[str, Any]] | None = None,
        reviews: list[dict[str, Any]] | None = None,
        changed: set[str] | None = None,
        rules: str | None = None,
        compares: dict[str, list[dict[str, Any]] | None] | None = None,
        texts: dict[str, str] | None = None,
    ) -> None:
        self._files = (
            files
            if files is not None
            else [{"filename": PATH, "status": "modified", "patch": PATCH}]
        )
        self.threads = list(threads or [])
        self._reviews = list(reviews or [])
        self._changed = changed
        self._rules = rules
        self.posted: list[dict[str, Any]] = []
        self.fail_post = False
        #: ``base commit -> the compare's files`` to the head (missing: not comparable).
        self.compares = dict(compares or {})
        self.texts = {PATH: HEAD_TEXT, **(texts or {})}
        #: ``(thread id, body)`` of every thread reply posted.
        self.replies: list[tuple[str, str]] = []
        #: ``(comment id, body)`` of every review comment edited.
        self.edits: list[tuple[int, str]] = []

    def pull(self):
        return {"title": "Add helpers", "body": "Adds a few helpers."}

    def files(self):
        return self._files

    def reviews(self):
        return self._reviews

    def review_threads(self):
        return self.threads

    def changed_since(self, base, head):
        return self._changed

    def file_text(self, path, ref):
        return self.texts.get(path, self._rules)

    def compare_files(self, base, head):
        return self.compares.get(base)

    def reply_to_thread(self, thread_id, body):
        self.replies.append((thread_id, body))

    def edit_review_comment(self, comment_id, body):
        self.edits.append((comment_id, body))

    def post_review(self, payload):
        if self.fail_post:
            raise ApiError("HTTP 422: line must be part of the diff")
        self.posted.append(payload)
        self._reviews.append(
            {"user": {"login": Publisher.AUTHOR}, "body": payload["body"]}
        )
        for comment in payload["comments"]:
            self.threads.append(
                thread_node(comment["body"], path=comment["path"], line=comment["line"])
            )
        return {}


def posted_review(source: str, head: str = HEAD) -> dict[str, Any]:
    """A model review the gate posted earlier from ``source`` on ``head``."""
    marker = Publisher.MARKER.format(head=head, source=source)
    return {"user": {"login": Publisher.AUTHOR}, "body": f"Earlier.\n{marker}"}


def finding_comment(source: str = "gemini", severity: str = "Major") -> str:
    """The body of an inline comment a model source posted."""
    marker = LlmThread.MARKER.format(source=source, severity=severity)
    return f"_{severity}_ | {source} · `m`\n\n**Problem on line 5**\n\nWhy.\n\n{marker}"
