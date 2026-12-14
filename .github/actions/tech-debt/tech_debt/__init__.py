"""The "Tech debt" issue: the non-blocking review findings of merged PRs, one comment per PR.

The review gate blocks only Critical/Major findings; the rest (CodeRabbit Minor, Trivial and
Nitpick, the findings its review bodies list with no severity, the model review sources' Minor
and Trivial threads, the Claude review's non-blocking notes) used to be lost at merge. The composite action beside this package (``action.yml``, called by
each repo's workflows after a merge) runs it as ``python -m tech_debt`` after a PR merges: it adds that PR's open non-blocking findings to the repo's one issue titled
"Tech debt" as a new comment (its body is an index of those comments), ticks the items the PR's
body names with ``Fixes td:<id>``, and ticks every open item whose file is gone from the
default branch. Tested by ``tests/scripts/ci/tech_debt/``
against the recorded API shapes in the action's ``fixtures/``.

- ``item``: :class:`DebtItem`, one finding as one checklist line, with its stable id.
- ``claude_notes``: :class:`ClaudeNotes`, the non-blocking notes of a Claude review comment.
- ``collect``: :class:`FindingCollector`, a merged PR's threads (CodeRabbit's and the model
  review sources'), review bodies and Claude reviews as debt items.
- ``issue``: :class:`DebtLedger`, the issue's items across its per-PR comments (migrate the
  old body checklist, add with recurrences, tick fixed, tick obsolete) and its index body.
- ``touched``: :class:`TouchedDebt`, the open items in the files a PR changes, as its sticky
  comment.
- ``github``: :class:`TechDebtApi`, the repo's PRs, its issue and comments, and the sticky
  comment through ``gh``.
- ``__main__``: :class:`TechDebtRun`, one run (one merged PR, or a local ``--seed`` or
  ``--migrate``), and
  ``--mode touched`` for an open PR.

It reuses the review gate's readers (``review_gate`` beside it: the CodeRabbit threads,
severity labels and review bodies, and its ``gh`` runner), so both read CodeRabbit one way.
Stdlib only, Python 3.10+: it runs on the runner's own ``python3``.
"""
