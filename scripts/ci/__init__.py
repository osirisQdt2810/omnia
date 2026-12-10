"""Helpers the CI workflows run.

- ``review_shards``: :class:`ReviewShards`, a PR's changed files split into the shards the
  Claude review job reviews in parallel (a big shard in chunks of at most 60 review files).
- ``pr_changes``: :class:`PullRequestChanges`, the PR's diff read from git against its base.
- ``mechanical_diff``: :class:`MechanicalDiff`, which changed files are mechanical (renames,
  import and module-path-only edits, verified by tests), so a shard lists but does not review
  them.
- ``review_marker``: :class:`ReviewMarker`, one shard's line in the marker comment (the commit
  its last review read and the verdict).
- ``marker_board``: :class:`MarkerBoard`, the PR's one marker comment, kept by CI.
- ``review_plan``: :class:`ReviewPlan`, each shard's mode from its newest marker: carried,
  delta or full.
- ``review_gate``: the review gate, the ``REVIEW_CHAIN`` reviewers (CodeRabbit, Claude, off)
  tried in order until one decides.
"""
