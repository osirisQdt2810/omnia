"""Every sample under ``samples/``, a broken one left out with a log line (:class:`SampleCatalog`)."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Optional

from omnia.core.components.logs import get_logger
from omnia.plugins.samples.sample_library.catalog.document import (
    DOCUMENT_FILE,
)
from omnia.plugins.samples.sample_library.catalog.folder import Sample
from omnia.plugins.samples.sample_library.catalog.validation import ManifestError

logger = get_logger("sample_library")


class SampleCatalog:
    """Every sample under one root folder, read and validated once.

    A broken sample is logged and left out of the list (and kept in :attr:`broken` for a
    diagnostic), never offered: the library must not be the thing that half-installs a note
    type.

    A bundle (ADR-107) is checked against the others once all are read: each member must be a
    sample here that is not a bundle itself and belongs to no other bundle, or the bundle is
    broken. Its members stay in the list as they are (their guides, their note types); the
    settings window offers them through their bundle (:meth:`bundle_of`).
    """

    def __init__(self, root: Path, log: Optional[logging.Logger] = None) -> None:
        self._root = Path(root)
        self._log = log or logger
        self._samples: list[Sample] = []
        self.broken: dict[str, str] = {}
        self._load()

    @property
    def root(self) -> Path:
        """The folder the samples were read from."""
        return self._root

    def samples(self, *, include_hidden: bool = False) -> list[Sample]:
        """The valid samples, by title; hidden ones only when asked for."""
        return [s for s in self._samples if include_hidden or not s.manifest.hidden]

    def get(self, sample_id: str) -> Optional[Sample]:
        """The sample with ``sample_id`` (hidden or not), or None."""
        return next((s for s in self._samples if s.id == sample_id), None)

    def members(self, bundle: Sample) -> list[Sample]:
        """The samples ``bundle`` installs, in its manifest's order (none for a non-bundle)."""
        found = (self.get(member_id) for member_id in bundle.manifest.members)
        return [member for member in found if member is not None]

    def bundle_of(self, sample: Sample) -> Optional[Sample]:
        """The bundle ``sample`` is a member of, or None."""
        return next((s for s in self._samples if sample.id in s.manifest.members), None)

    @staticmethod
    def default_root() -> Path:
        """Locate ``samples/`` beside the add-on (deployed) or ``docs/samples`` (checkout).

        ``samples`` is not inside the source package: deployed, it is a sibling of the package
        items in the add-on folder; in a checkout it is the repo's ``docs/samples``. Both are
        found from :func:`omnia.addon_dir`, so this module can move without the lookup
        changing. The same two-layout rule as ``GuideCatalog.default_root``.
        """
        from omnia import addon_dir

        candidates = (
            addon_dir() / "samples",
            addon_dir().parents[1] / "docs" / "samples",
        )
        return next((c for c in candidates if c.is_dir()), candidates[0])

    def _load(self) -> None:
        if not self._root.is_dir():
            self._log.warning("sample_library: no samples folder at %s", self._root)
            return
        for directory in sorted(p for p in self._root.iterdir() if p.is_dir()):
            if not (directory / DOCUMENT_FILE).is_file():
                continue
            try:
                self._samples.append(Sample.load(directory))
            except ManifestError as exc:
                self.broken[directory.name] = str(exc)
                self._log.warning(
                    "sample_library: skipped the sample %r: %s", directory.name, exc
                )
        self._drop_broken_bundles()
        self._samples.sort(key=lambda s: s.title.casefold())

    def _drop_broken_bundles(self) -> None:
        """Leave out a bundle whose members are not all plain samples of its own alone."""
        ids = {s.id: s for s in self._samples}
        claimed: dict[str, str] = {}
        for bundle in [s for s in self._samples if s.is_bundle]:
            problem = ""
            for member_id in bundle.manifest.members:
                member = ids.get(member_id)
                if member is None:
                    problem = f"its member {member_id!r} is not a sample here"
                elif member.is_bundle:
                    problem = f"its member {member_id!r} is a bundle itself"
                elif claimed.get(member_id, bundle.id) != bundle.id:
                    problem = (
                        f"{member_id!r} is already a member of {claimed[member_id]!r}"
                    )
                if problem:
                    break
            if problem:
                self._samples.remove(bundle)
                self.broken[bundle.id] = problem
                self._log.warning(
                    "sample_library: skipped the bundle %r: %s", bundle.id, problem
                )
                continue
            claimed.update(dict.fromkeys(bundle.manifest.members, bundle.id))
