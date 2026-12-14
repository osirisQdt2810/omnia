"""The PR pipeline's review gate: the repo variable ``REVIEW_CHAIN`` tried in order.

The composite action beside this package (``action.yml``) runs it as ``python -m review_gate``
(:mod:`review_gate.__main__`, :class:`GateRun`): every repo's PR review uses that action, so
this is the only copy of the gate. Tested by ``tests/scripts/ci/review_gate/`` against the
recorded API shapes in the action's ``fixtures/``.

- ``sources/``: the reviewers, one class each, registered by chain id (``ReviewSource`` and
  its template method; hosted bots, model sources, ``off``).
- ``findings/``: what a finding is (:class:`Severity`, :class:`RawFinding`,
  :class:`Finding`, :class:`SourceThread`), how a model answer is parsed and escaped, and
  how a finding is checked against the code (:class:`FindingVerifier`).
- ``adjudication/``: a second provider judging a finding: the audit of resolved ones and the
  confirmation of new ones.
- ``publish/``: the ONE PR review a model source posts (:class:`Publisher`) and its threads.
- ``verdict/``: what an entry answered (:class:`Outcome`), the gate's report, the precision
  tally and the PR review's one verdict (:class:`GateVerdict`).
- ``rounds/``: review rounds started by a comment or the label (``python -m
  review_gate.rounds``).
- ``chain``: :class:`ReviewChain`, the entries tried until one decides.
- ``pull_request``: :class:`PullRequestApi`, the PR's endpoints through ``gh``.
- ``pr_body``, ``recheck``, ``decide``: the other entry points (``python -m review_gate.X``).

Stdlib only, Python 3.10+: it runs on the runner's own ``python3``, before anything is
installed.
"""
