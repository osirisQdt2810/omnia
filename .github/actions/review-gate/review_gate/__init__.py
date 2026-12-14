"""The PR pipeline's review gate: the repo variable ``REVIEW_CHAIN`` tried in order.

The composite action beside this package (``action.yml``) runs it as ``python -m review_gate``
(:mod:`review_gate.__main__`, :class:`GateRun`): every repo's PR review uses that action, so
this is the only copy of the gate. Tested by ``tests/scripts/ci/review_gate/`` against the
recorded API shapes in the action's ``fixtures/``.

- ``outcome``: :class:`Outcome` (one entry's verdict, or a fall-through) and :class:`Finding`.
- ``coderabbit``: the ``coderabbit`` entry: CodeRabbit's review of the head and its threads.
- ``llm``: the ``gemini``, ``groq`` and ``openrouter`` entries: a free model reviews the head
  and posts one PR review with inline comments.
- ``pull_request``: :class:`PullRequestApi`, the PR's endpoints through ``gh`` and the gate's
  report comments (one per head; older heads' minimised).
- ``chain``: :class:`ReviewChain`, the entries tried until one decides.
- ``report``: :class:`GateReport`, the verdict as the PR comment and the job summary.
- ``pr_body``: :class:`PullRequestBody`, whether a PR description keeps its template's
  headings (outside code fences; ``python -m review_gate.pr_body``).
- ``recheck``: :class:`ThreadRecheck`, the blocking threads read again right before a merge
  (``python -m review_gate.recheck``).
- ``decide``: :class:`ReviewVerdict`, the shared PR review's one verdict (PR description,
  gate and Claude review combined; ``python -m review_gate.decide``).

Stdlib only, Python 3.10+: it runs on the runner's own ``python3``, before anything is
installed.
"""
