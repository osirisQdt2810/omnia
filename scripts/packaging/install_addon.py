"""Assemble the add-on into the local Anki ``addons21`` folder for live development.

The repo is source-only under ``src/omnia/`` with the non-source data (vendored deps, config
templates) at the repo root. A deployed Anki add-on, however, needs everything side-by-side in
ONE folder, so this script *assembles* that folder by:

* symlinking each source item (``__init__.py``, ``envs.py``, ``manifest.json``, ``core``,
  ``gui``, ``plugins``) from ``src/omnia`` into the target — edits are picked up on the next
  Anki restart, no rebuild;
* symlinking the repo-root sibling data dirs (``vendor``, ``config`` — the shipped
  ``*.example.toml`` templates — ``samples``, the Sample Library's note types and study guides
  from ``docs/samples``, and ``guidance``, the user guides from ``docs/guidance``) into the
  target;
* creating the runtime dir ``user_files`` (with its live ``config`` + ``config/.secrets``
  subdirs) as REAL directories in the target, only if absent (never clobbering user data on
  re-run); and
* seeding the secrets README into ``user_files/config/.secrets`` if missing (live ``*.toml``
  are NEVER seeded — the add-on writes them under ``user_files/config`` on first run);
* linking ``user_files/models`` (where the managed omnia-infer keeps downloaded weights) and
  ``user_files/assistant`` (the Assistant's saved conversations) to the repo's git-ignored
  ``models/`` and ``assistant/``, so a dev machine's data sits in the repo (not with
  ``--copy``); and
* writing the Assistant's knowledge bundle (``knowledge/subrepos.json.gz``, the companion
  repositories' source from ``3rdparty/``; ADR-069) as a real file, fresh on every run: a
  snapshot of the submodules as they are now.

The LIVE config + secrets live under ``user_files/`` so Anki preserves them across add-on
updates; the root ``config/`` is templates-only (refreshed on every update).

Because each top-level item is symlinked individually (not the whole package folder), the
add-on's ``__init__.py`` resolves its directory — not the file — so the runtime siblings it
needs (``vendor``, ``config`` templates, ``samples``, ``guidance``, ``user_files``) live next to
it in the assembled folder rather than back in ``src/omnia``.

Where the OS refuses a symlink — Windows without Developer Mode or an elevated shell — each
item falls back on its own: a directory becomes a **junction** (no privilege needed, and just
as live as a symlink) and the few top-level files are **copied**, so a stock Windows box gets
a working install and the run prints which items are snapshots rather than links.

Usage:
    python -m scripts.packaging.install_addon            # link-assemble (default)
    python -m scripts.packaging.install_addon --copy     # copy everything (a snapshot)
"""

from __future__ import annotations

import argparse
import shutil
from pathlib import Path
from typing import Optional

from scripts import REPO_ROOT
from scripts.console import Utf8Console
from scripts.packaging.anki_folders import AnkiFolders
from scripts.packaging.folder_links import FolderLinks
from scripts.packaging.knowledge_bundle import KnowledgeBundle


class AddonInstaller:
    """Assembles ``src/omnia`` and the repo-root data into one add-on folder for Anki."""

    #: The source items linked in from ``src/omnia``, one by one (see the module docstring).
    SOURCE_ITEMS = ("__init__.py", "envs.py", "manifest.json", "core", "gui", "plugins")
    #: Runtime dirs created as REAL dirs in the target, only if absent (they hold user data
    #: preserved across add-on updates). The live config + secrets live under
    #: ``user_files/config``.
    RUNTIME_DIRS = ("user_files", "user_files/config", "user_files/config/.secrets")
    #: The dev folder name inside ``addons21/``.
    ADDON_FOLDER_NAME = "omnia"

    def __init__(self, repo_root: Path = REPO_ROOT) -> None:
        self._repo_root = repo_root
        self.addon_dir = repo_root / "src" / "omnia"
        # Repo-root data dirs linked in as siblings of the source items. ``config`` is the
        # shipped TEMPLATE dir (its ``*.example.toml``); the LIVE config lives under
        # ``user_files/config``.
        self.sibling_links = {
            "vendor": repo_root / "vendor",
            "config": repo_root / "config",
            "samples": repo_root / "docs" / "samples",
            "guidance": repo_root / "docs" / "guidance",
        }
        #: Where a dev machine's own data lives, by its ``user_files/`` folder name: downloaded
        #: model weights and the Assistant's saved conversations (:meth:`link_data`). Git-ignored.
        self.data_dirs = {
            "models": repo_root / "models",
            "assistant": repo_root / "assistant",
        }

    def install(self, copy: bool = False, target: Optional[Path] = None) -> Path:
        """Assemble the add-on into ``target`` (default ``addons21/omnia``); return the target.

        Args:
            copy: Copy each item instead of symlinking (use where symlinks are unavailable, e.g.
                some Windows setups).
            target: The destination add-on folder. Defaults to ``AnkiFolders.addons()/"omnia"``;
                pass an explicit path to assemble into a temp dir (used by tests).

        Returns:
            The assembled target directory.
        """
        if not self.addon_dir.is_dir():
            raise SystemExit(f"Add-on source not found: {self.addon_dir}")

        target = target or (AnkiFolders.addons() / self.ADDON_FOLDER_NAME)
        target.parent.mkdir(parents=True, exist_ok=True)
        self.clear_prior_assembly(target)
        target.mkdir(parents=True, exist_ok=True)

        # What each item fell back to when the OS refused a symlink, reported at the end of the run
        # so a Windows dev knows which items are live-linked and which are snapshots.
        fallbacks: list[str] = []

        for name in self.SOURCE_ITEMS:
            src = self.addon_dir / name
            if not src.exists():
                raise SystemExit(f"Missing required source item: {src}")
            note = FolderLinks.place(src, target / name, copy=copy)
            if note:
                fallbacks.append(note)

        for name, src in self.sibling_links.items():
            if not src.exists():
                print(f"WARNING: optional data dir not found, skipping: {src}")
                continue
            note = FolderLinks.place(src, target / name, copy=copy)
            if note:
                fallbacks.append(note)

        for name in self.RUNTIME_DIRS:
            (target / name).mkdir(parents=True, exist_ok=True)

        self.seed_runtime(target)
        if not copy:
            for name in self.data_dirs:
                note = self.link_data(target, name)
                if note:
                    fallbacks.append(note)
        if KnowledgeBundle(self._repo_root).write(target / "knowledge") is None:
            # No submodule checked out: an older bundle would describe code no longer there.
            (target / "knowledge" / KnowledgeBundle.FILE).unlink(missing_ok=True)

        verb = "Copied" if copy else ("Assembled" if fallbacks else "Symlinked")
        print(f"{verb} the add-on into {target}")
        if fallbacks:
            print(
                "\nThis OS refused symlinks (Windows needs Developer Mode or an elevated shell),\n"
                "so these items were placed another way:"
            )
            for note in fallbacks:
                print(f"  - {note}")
        print("Restart Anki, then open Tools → Omnia.")
        return target

    def clear_prior_assembly(self, target: Path) -> None:
        """Remove a prior whole-folder symlink or assembled dir, preserving runtime data.

        A re-run must re-link the source/sibling items without destroying the user's runtime data
        (``config``/``.secrets``/``user_files``). So: a whole-folder symlink (an older
        ``install_dev`` layout) is unlinked; an assembled dir has only its source/sibling LINKS
        removed, leaving the real runtime dirs (and their contents) in place.

        Args:
            target: The add-on folder to clear before reassembly.
        """
        if FolderLinks.is_link(target):
            FolderLinks.remove(target)
            return
        if not target.is_dir():
            return
        for name in (*self.SOURCE_ITEMS, *self.sibling_links):
            item = target / name
            if FolderLinks.is_link(item):
                FolderLinks.remove(item)
            elif item.is_dir():
                # A prior --copy run left a real dir; remove it so the link/copy is fresh.
                shutil.rmtree(item)
            elif item.exists():
                item.unlink()

    def link_data(self, target: Path, name: str) -> Optional[str]:
        """Link ``user_files/<name>`` to the repo's ``<name>/`` (made if missing).

        ``models``: the managed omnia-infer keeps downloaded weights there
        (``serve --models-dir``). ``assistant``: the Assistant saves its conversations there.
        On a dev machine both then sit in the repo, git-ignored. A REAL ``user_files/<name>``
        from before has its content moved into the repo's first, never deleted: an entry the
        repo already has stays where it was, in that folder renamed ``<name>.kept`` beside the
        link.

        Args:
            target: The assembled add-on folder.
            name: A key of :attr:`data_dirs`.

        Returns:
            The link's fallback note (see :meth:`FolderLinks.place`), or None.
        """
        repo_dir = self.data_dirs[name]
        repo_dir.mkdir(parents=True, exist_ok=True)
        link = target / "user_files" / name
        if FolderLinks.is_link(link):
            FolderLinks.remove(link)
        elif link.is_dir():
            for item in sorted(link.iterdir()):
                if not (repo_dir / item.name).exists():
                    shutil.move(str(item), str(repo_dir / item.name))
            if any(link.iterdir()):
                kept = self._free_name(link.with_name(f"{name}.kept"))
                link.rename(kept)
                print(
                    f"WARNING: {kept} keeps what {repo_dir} already had; compare and merge."
                )
            else:
                link.rmdir()
        return FolderLinks.place(repo_dir, link, copy=False)

    @staticmethod
    def _free_name(path: Path) -> Path:
        """``path``, or ``path-2``, ``path-3``… the first that does not exist yet."""
        candidate, number = path, 1
        while candidate.exists():
            number += 1
            candidate = path.with_name(f"{path.name}-{number}")
        return candidate

    def seed_runtime(self, target: Path) -> None:
        """Seed the secrets README into the live secrets dir if missing.

        Config TEMPLATES ship at the add-on root ``config/`` (a symlink of the repo ``config/``),
        so they are never copied here. Live ``*.toml`` are never seeded either — the add-on writes
        ``providers.toml`` under ``user_files/config`` itself on first run. This only drops the
        secrets README next to where the live ``.secrets/`` will be, and only when absent.

        Args:
            target: The assembled add-on folder whose live secrets dir is seeded.
        """
        readme_src = self._repo_root / "config" / "secrets.README.md"
        readme_dst = target / "user_files" / "config" / ".secrets" / "README.md"
        if readme_src.exists() and not readme_dst.exists():
            shutil.copy2(readme_src, readme_dst)


def main(argv: Optional[list[str]] = None) -> None:
    """Assemble the add-on into this machine's Anki (``--copy`` for a snapshot)."""
    Utf8Console.enable()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--copy",
        action="store_true",
        help="copy instead of symlink (use if symlinks are unavailable, e.g. some Windows setups)",
    )
    AddonInstaller().install(parser.parse_args(argv).copy)


if __name__ == "__main__":
    main()
