"""Review rounds started by a comment or a label, not a push (``python -m review_gate.rounds``).

- ``route``: :class:`RoundRouter`, which events act (a trusted reply on a review thread, a
  ``/review`` or ``/adjudicate`` command, the ``automerge`` label) and which are ignored (bots,
  so the gate cannot loop on its own replies; untrusted authors; anything else).
- ``ruling``: :class:`ThreadRuling`, adjudicates the threads a comment asks about, then
  resolves the ``invalid`` ones and keeps (or reopens) the ``valid`` ones.
- ``rerun``: :class:`GateRerun`, re-runs one job of the PR pipeline's run on the head (the
  review gate, or Auto-merge after the label), so the verdict and the merge follow without a
  new push and without a second full pipeline.
"""
