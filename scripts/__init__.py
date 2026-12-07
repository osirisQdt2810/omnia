"""The repository's developer tools, one package per job.

Run each from the repo root as a module, e.g. ``python -m scripts.packaging.build_addon``:

- ``console``: :class:`~scripts.console.Utf8Console`, which every entry point arms first so its
  output survives a non-UTF-8 terminal.
- ``packaging``: build the ``.ankiaddon``, assemble the add-on into a local Anki, vendor the
  pure-Python dependencies.
- ``release``: publish a build to AnkiWeb, and turn ``coverage.xml`` into the README badge.
- ``dev``: bring a fresh clone up to a working add-on, the one test-suite invocation CI runs
  (``dev/run_tests.sh``), and the guides' screenshot harness (``dev/guide_shots``).
- ``evaluation``: the Assistant's evaluation tool.
- ``ci``: helpers the CI workflows run (the Claude review's shards).

Stdlib only at import time: CI runs some of these before anything is vendored.
"""

from __future__ import annotations

from pathlib import Path

#: The repository root, which every tool's paths are relative to.
REPO_ROOT = Path(__file__).resolve().parent.parent
