"""The samples as an earlier commit had them (:class:`OldSamples`).

A guide may still explain a card its sample no longer ships, because collections that had it keep it
(Step-through and Conversation View on Interview Speaking 1.x). Its list names the commit
(``samples_at``), and the pictures are taken on the card as it was, with today's Omnia around it.
"""

from __future__ import annotations

import io
import subprocess
import tarfile
from pathlib import Path


class OldSamples:
    """Reads ``docs/samples`` out of the repository's history, once a commit."""

    FOLDER = "docs/samples"

    def __init__(self, repo_root: Path, out: Path) -> None:
        """Args:
        repo_root: The checkout whose history is read.
        out: A folder of the run's own, where each commit's samples are written.
        """
        self._repo = repo_root
        self._out = out

    def root(self, commit: str) -> Path:
        """The samples folder as ``commit`` had it.

        Raises:
            RuntimeError: This checkout's history does not reach the commit.
        """
        target = self._out / commit
        if not target.is_dir():
            done = subprocess.run(
                ["git", "archive", "--format=tar", commit, self.FOLDER],
                cwd=self._repo,
                capture_output=True,
                check=False,
            )
            if done.returncode:
                raise RuntimeError(
                    f"no samples at {commit}: {done.stderr.decode(errors='replace').strip()}"
                )
            with tarfile.open(fileobj=io.BytesIO(done.stdout)) as archive:
                archive.extractall(target, filter="data")
        return target / self.FOLDER
