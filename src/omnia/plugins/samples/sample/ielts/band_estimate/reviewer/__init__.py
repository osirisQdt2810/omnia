"""Band Estimate's reviewer glue: the test heard, the model asked, what the block says.

Modules:

- ``exam``: :class:`ExamReviewer`, the two sides of an Exam card and the page's messages (glue).
- ``requests``: :class:`EstimateRequests`, one request per answer, and its result kept.
- ``spoken``: :class:`SpokenTest`, a Speaking test heard through Voice Answer.
- ``labels``: :class:`BlockLabels`, every word the page shows, in Omnia's language.
"""

from omnia.plugins.samples.sample.ielts.band_estimate.reviewer.exam import (
    ExamReviewer,
)

__all__ = ["ExamReviewer"]
