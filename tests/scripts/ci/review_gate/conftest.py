"""Puts the review gate's package (the composite action's ``review_gate``) on ``sys.path``.

The gate lives with its action in ``.github/actions/review-gate/`` (every repo's pipeline runs
it from there), not under ``scripts/``; these tests import it as ``review_gate``.
"""

from __future__ import annotations

import sys

from tests.conftest import REPO_ROOT

ACTION = REPO_ROOT / ".github" / "actions" / "review-gate"
if str(ACTION) not in sys.path:
    sys.path.insert(0, str(ACTION))
