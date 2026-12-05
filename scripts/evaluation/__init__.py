"""The Assistant's evaluation tool: the scope guard over the eval set, and answers from a model.

- ``assistant_eval``: the command line (``python -m scripts.evaluation.assistant_eval``).
- ``eval_set``: :class:`EvalItem`, one question of ``eval_set.json`` and what it should get.
- ``harness``: :class:`AssistantHarness`, the Assistant wired as the add-on wires it, and the
  recording provider an endpoint is measured through.
- ``guard_eval``: :class:`GuardReport`, the guard's verdict on every item, and
  :class:`ThresholdSweep`, the same over a grid of thresholds.
- ``answer_eval``: :class:`AnswerEval`, the whole Assistant asked the questions against a model.
- ``collection_eval``: :class:`CollectionEval`, the collection questions against a
  :class:`SyntheticCollection`.

Importing the package puts the add-on's source and its vendored deps on ``sys.path``, as the
add-on's own entry point does, so every module here can import ``omnia``.
"""

from __future__ import annotations

import sys

from scripts import REPO_ROOT

for _path in (REPO_ROOT / "src", REPO_ROOT / "vendor" / "universal"):
    if str(_path) not in sys.path:
        sys.path.insert(0, str(_path))
