"""Guards against the free models' false positives, applied before a finding is posted.

- ``files``: :class:`HeadFiles`, the PR's files at the head, read once per run.
- ``evidence``: :class:`EvidenceCheck`, drops a finding whose ``quote`` is not in the file
  near its line, or that calls a symbol (or the tests) missing when the head has it.
- ``confirm``: :class:`CrossCheck`, asks a second provider whether a Critical/Major finding is
  a real defect; one it does not confirm is posted as Minor (Tech debt), with a note.
- ``tally``: :class:`PrecisionTally`, per provider, how many findings were unverifiable,
  unconfirmed, ruled not a defect or fixed, for the gate report's footer.
"""
