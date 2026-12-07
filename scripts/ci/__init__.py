"""Helpers the CI workflows run.

- ``review_shards``: :class:`ReviewShards`, a PR's changed files split into the shards the
  Claude review job reviews in parallel.
- ``review_marker``: :class:`ReviewMarker`, the hidden line a shard's review comment ends with
  (the commit it reviewed and its verdict).
- ``review_plan``: :class:`ReviewPlan`, each shard's mode from its newest marker: carried,
  delta or full.
"""
