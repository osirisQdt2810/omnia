"""The PR pipeline's review gate: the repo variable ``REVIEW_CHAIN`` tried in order.

Run as ``python -m scripts.ci.review_gate`` (:mod:`scripts.ci.review_gate.__main__`).

- ``outcome``: :class:`Outcome` (one entry's verdict, or a fall-through) and :class:`Finding`.
- ``coderabbit``: the ``coderabbit`` entry: CodeRabbit's review of the head and its threads.
- ``pull_request``: :class:`PullRequestApi`, the PR's endpoints through ``gh`` and the gate's
  one comment.
- ``chain``: :class:`ReviewChain`, the entries tried until one decides.
- ``report``: :class:`GateReport`, the verdict as the PR comment and the job summary.

Stdlib only: CI runs it straight after checkout, before anything is installed.
"""
