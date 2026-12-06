"""Build a distributable ``.ankiaddon`` from the source-only package + repo-root data.

An ``.ankiaddon`` is a zip whose members live at the archive root (``__init__.py`` at the top,
not nested under a folder). The repo keeps the package under ``src/omnia/`` and its non-source
data at the repo root (``vendor/``, ``models/``, ``config/``) and under ``docs/``
(``docs/samples/``, ``docs/guidance/``), so this script assembles them into one archive:

* ``src/omnia/**`` at the archive root (``__init__.py`` at the top),
* ``vendor/**`` under ``vendor/`` (shipped vendored deps),
* ``models/**`` under ``models/`` MINUS the ``.onnx`` weights (see below), and
* ``config/*.example.toml`` under ``config/`` (tracked templates the add-on seeds from), and
* ``docs/samples/**`` under ``samples/`` (the Sample Library's note types, Smart Notes setups,
  user tools and study guides), and
* ``docs/guidance/**`` under ``guidance/`` (the user guides a settings card's Details button
  opens; ``core/guides/catalog.py``), and
* ``knowledge/subrepos.json.gz``: the companion repositories' source and documents, packed from
  the ``3rdparty/`` submodules for the Assistant (``scripts/packaging/knowledge_bundle.py``,
  ADR-069; about 320 KB). Left out, with a warning, when no submodule is checked out.

It EXCLUDES everything that must not ship: tests/requirements/deploy/scripts, ``docs/`` except
``docs/guidance`` and ``docs/samples``, the live
``*.toml`` config + ``.secrets/``, ``user_files/``, caches, ``meta.json``, ``.DS_Store``, and
the ``*.onnx`` TTS voice weights.

**Why the weights are excluded.** One piper voice is ~60 MB; with it the package was ~59 MB and
without it ~1 MB. AnkiWeb users would download that 60 MB to install AND again on every update,
for a voice most of them never play. The add-on fetches a voice on first use into ``user_files``
instead (``core/providers/tts/local/voice_models.py``). The tiny ``.onnx.json`` next to it (~5 KB)
and the README DO still ship: the JSON is piper's inference config, which piper loads by guessing
``<model>.json``, so keeping it means a user on a blocked network can drop a hand-downloaded
``.onnx`` into ``models/piper/`` and have a complete voice — and the README is where that is
explained.

Usage:
    python -m scripts.packaging.build_addon
"""

from __future__ import annotations

import json
import os
import zipfile
from pathlib import Path
from typing import Optional

from scripts import REPO_ROOT
from scripts.console import Utf8Console
from scripts.packaging.knowledge_bundle import KnowledgeBundle


class AddonBuilder:
    """Zips the add-on package and its shippable data into ``dist/omnia.ankiaddon``.

    Args:
        repo_root: The checkout to build from.
        dist_dir: Where the archive is written (``<repo>/dist`` by default).
    """

    #: Directories never shipped inside the add-on.
    EXCLUDE_DIRS = frozenset(
        {
            "__pycache__",
            ".pytest_cache",
            ".mypy_cache",
            ".secrets",
            "user_files",
        }
    )
    #: ``.onnx`` = TTS voice weights (tens of MB each). Never packaged — the add-on downloads the
    #: voice it needs on first use into user_files (see this module's docstring).
    EXCLUDE_SUFFIXES = frozenset({".pyc", ".pyo", ".onnx"})
    EXCLUDE_NAMES = frozenset(
        {
            ".DS_Store",
            "meta.json",  # created by Anki at install time
        }
    )

    def __init__(
        self, repo_root: Path = REPO_ROOT, *, dist_dir: Optional[Path] = None
    ) -> None:
        self.addon_dir = repo_root / "src" / "omnia"
        self.vendor_dir = repo_root / "vendor"
        self.models_dir = repo_root / "models"
        self.config_dir = repo_root / "config"
        self.samples_dir = repo_root / "docs" / "samples"
        self.guidance_dir = repo_root / "docs" / "guidance"
        self.knowledge = KnowledgeBundle(repo_root)
        self.dist_dir = dist_dir if dist_dir is not None else repo_root / "dist"
        self.output = self.dist_dir / "omnia.ankiaddon"

    @classmethod
    def should_skip(cls, path: Path) -> bool:
        """Return True if ``path`` must not be included in the package."""
        if any(part in cls.EXCLUDE_DIRS for part in path.parts):
            return True
        if path.suffix in cls.EXCLUDE_SUFFIXES:
            return True
        return path.name in cls.EXCLUDE_NAMES

    @staticmethod
    def is_live_toml(path: Path) -> bool:
        """Return True if ``path`` is a LIVE config TOML (only ``*.example.toml`` may ship)."""
        return path.suffix == ".toml" and not path.name.endswith(".example.toml")

    def stamped_manifest(self, version: str) -> bytes:
        """Return ``manifest.json`` with ``human_version`` set, for the archive.

        The repo's copy carries no version: there is nothing local to number, and a number
        committed by hand goes stale the moment someone forgets. The BUILD knows which one it is,
        so it writes it in — and Anki shows ``human_version`` next to the add-on in its list,
        which is the only way a person sitting at another machine can answer "am I on the latest
        build?" without comparing file dates.

        Args:
            version: What to stamp (the release tag, or "dev" for a local build).

        Returns:
            The manifest bytes to store in the archive. The file on disk is not touched.
        """
        data = json.loads(
            (self.addon_dir / "manifest.json").read_text(encoding="utf-8")
        )
        data["human_version"] = version
        return json.dumps(data, indent=2).encode("utf-8")

    def build(self) -> Path:
        """Assemble the add-on archive into ``dist/omnia.ankiaddon`` and return its path."""
        if not self.addon_dir.is_dir():
            raise SystemExit(f"Add-on source not found: {self.addon_dir}")
        if not self.vendor_dir.is_dir():
            raise SystemExit(
                f"Vendored deps not found: {self.vendor_dir}. A shipped add-on without vendor/ "
                "is broken — run `python -m scripts.packaging.vendor_deps` first."
            )

        self.dist_dir.mkdir(exist_ok=True)
        if self.output.exists():
            self.output.unlink()

        # Set by the release workflow to the tag it is publishing; "dev" everywhere else, so a
        # hand-built package never claims to be a release.
        version = os.environ.get("OMNIA_BUILD_VERSION", "dev").strip() or "dev"

        count = 0
        with zipfile.ZipFile(self.output, "w", zipfile.ZIP_DEFLATED) as zf:
            # The manifest is written from memory with the version stamped in, so the tree must
            # not also write the flat copy from disk.
            count += self._add_tree(
                zf, self.addon_dir, "", skip=frozenset({"manifest.json"})
            )
            zf.writestr("manifest.json", self.stamped_manifest(version))
            count += 1
            count += self._add_tree(zf, self.vendor_dir, "vendor")
            if self.models_dir.is_dir():
                count += self._add_tree(zf, self.models_dir, "models")
            if self.config_dir.is_dir():
                # Only the tracked templates ship (live *.toml are excluded by is_live_toml).
                count += self._add_tree(zf, self.config_dir, "config")
            if self.samples_dir.is_dir():
                count += self._add_tree(zf, self.samples_dir, "samples")
            if self.guidance_dir.is_dir():
                count += self._add_tree(zf, self.guidance_dir, "guidance")
            bundle = self.knowledge.data()
            if bundle is not None:
                zf.writestr(f"knowledge/{KnowledgeBundle.FILE}", bundle)
                count += 1
                print(f"Knowledge bundle: {len(bundle) / 1024:.0f} KB")

        print(f"Built {self.output} ({count} files, version {version})")
        return self.output

    def _add_tree(
        self,
        zf: zipfile.ZipFile,
        root: Path,
        prefix: str,
        skip: frozenset[str] = frozenset(),
    ) -> int:
        """Zip every shippable file under ``root`` at archive path ``prefix``; return the count.

        Args:
            zf: The open zip archive.
            root: The directory whose contents are added.
            prefix: The archive-relative prefix (``""`` for the root, ``"vendor"`` etc.).
            skip: Archive paths this tree must NOT write, because the caller writes them
                itself. A zip can hold two members of one name and readers disagree about which
                wins, so "write it twice and hope" is not an option.

        Returns:
            The number of files written.
        """
        count = 0
        for path in sorted(root.rglob("*")):
            if path.is_dir() or self.should_skip(path) or self.is_live_toml(path):
                continue
            rel = path.relative_to(root).as_posix()
            arcname = f"{prefix}/{rel}" if prefix else rel
            if arcname in skip:
                continue
            zf.write(path, arcname)
            count += 1
        return count


def main() -> None:
    """Build the add-on from this checkout."""
    Utf8Console.enable()
    AddonBuilder().build()


if __name__ == "__main__":
    main()
