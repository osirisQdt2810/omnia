"""The review chain's ``coderabbit`` entry: CodeRabbit's full review of the PR's head commit.

- ``severity``: :class:`SeverityLabel`, which labels block (Critical, Major, Minor).
- ``review_body``: :class:`ReviewBody`, the findings a review lists only in its body.
- ``reading``: :class:`CodeRabbitReading`, CodeRabbit's verdict on the head from its review,
  inline comments and walkthrough.
- ``request``: :class:`FullReviewRequest`, the ``@coderabbitai full review`` comment, once per
  head.
- ``poller``: :class:`CodeRabbitPoller`, which asks for that review and waits up to 20 minutes.
"""
