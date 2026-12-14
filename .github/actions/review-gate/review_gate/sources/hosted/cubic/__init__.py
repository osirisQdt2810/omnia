"""The review chain's ``cubic`` entry: Cubic's review of the PR's head commit, on demand.

- ``levels``: :class:`CubicLevel`, Cubic's P0-P3 levels and its confidence, as the gate's
  severities (a low-confidence finding counts as Minor).
- ``thread``: :class:`CubicThread`, one inline finding Cubic posted, read from GraphQL.
- ``review``: :class:`CubicReview`, the summary of one Cubic review (its issue count and the
  ``<violation>`` entries it lists).
- ``source``: :class:`CubicSource`, the chain entry: asks Cubic to review the head, waits for
  that review, and judges its findings like everyone else's (verifier, cross-check,
  adjudication).
"""
