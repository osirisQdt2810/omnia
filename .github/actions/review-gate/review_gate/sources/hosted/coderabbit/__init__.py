"""The review chain's ``coderabbit`` entry: CodeRabbit's review of the PR's head commit.

- ``severity``: :class:`SeverityLabel`, which labels block (Critical, Major).
- ``thread``: :class:`ReviewThread`, one GraphQL review thread, blocking while open.
- ``review_body``: :class:`ReviewBody`, the findings a review lists only in its body (lines
  outside the diff, nitpicks, the "Major comments: N" sections of a large review); a
  Critical/Major one blocks like an open thread.
- ``tally``: :class:`FindingTally`, what is still open, counted for the gate's report.
- ``reading``: :class:`CodeRabbitReading`, whether CodeRabbit skipped, reviewed or has yet to
  review the head, and the open blocking threads.
- ``source``: :class:`CodeRabbitSource`, the chain entry, which waits for that review (8
  minutes idle, 20 once CodeRabbit is reviewing).
"""
