"""Puts the tech-debt package and the review gate's package it reuses on ``sys.path``.

Both live with their composite actions in ``.github/actions/`` (every repo's workflows run them
from there), not under ``scripts/``; these tests import them as ``tech_debt`` and
``review_gate``.
"""

from __future__ import annotations

import sys

from tests.conftest import REPO_ROOT

for _action in ("tech-debt", "review-gate"):
    _path = str(REPO_ROOT / ".github" / "actions" / _action)
    if _path not in sys.path:
        sys.path.insert(0, _path)
