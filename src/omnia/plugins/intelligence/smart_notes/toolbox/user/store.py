"""``user_files/tools/``: the on-disk home of every user-authored tool."""

from __future__ import annotations

from pathlib import Path
from typing import Optional

from omnia.core.components.logs import get_logger
from omnia.core.language.i18n import Text
from omnia.plugins.intelligence.smart_notes.toolbox.user.naming import (
    SLUG_RE,
    UserToolError,
    validate_slug,
)
from omnia.plugins.intelligence.smart_notes.toolbox.user.source import UserToolSource

logger = get_logger("smart_notes")


class UserToolStore:
    """Owns ``user_files/tools/``: the on-disk home of every user-authored tool.

    One file per tool (``<slug>.py``), and the directory is the whole database — there is no
    index to keep in step, deleting the file deletes the tool, and none of it reaches the synced
    collection. The directory is injected (DIP) so the tests run against ``tmp_path`` and never
    write Python into the repo.
    """

    def __init__(self, directory: Path) -> None:
        self._directory = Path(directory)

    @property
    def directory(self) -> Path:
        """The directory holding the tool files (created on first write)."""
        return self._directory

    def path_for(self, slug: str) -> Path:
        """Return the file path for ``slug`` (validated, so it cannot escape the directory)."""
        return self._directory / f"{validate_slug(slug)}.py"

    def slugs(self) -> list[str]:
        """Return the slugs of every ``.py`` file in the directory, sorted.

        Files whose name is not a legal slug (``__init__.py``, an editor backup) are skipped
        rather than reported: the directory is a plain folder the user can put anything in.
        """
        if not self._directory.is_dir():
            return []
        return sorted(
            path.stem
            for path in self._directory.glob("*.py")
            if SLUG_RE.match(path.stem)
        )

    def read(self, slug: str) -> Optional[UserToolSource]:
        """Return the stored tool for ``slug``, or None when there is no such file.

        Raises:
            UserToolError: When the file exists but cannot be read as text.
        """
        path = self.path_for(slug)
        if not path.is_file():
            return None
        try:
            text = path.read_text(encoding="utf-8")
        except OSError as exc:
            raise UserToolError(
                Text(
                    "could not read {name}: {error}", "không đọc được {name}: {error}"
                ).format(name=path.name, error=exc)
            ) from exc
        return UserToolSource.parse(slug, text)

    def list(self) -> list[UserToolSource]:
        """Return every readable tool in the directory, in slug order.

        An unreadable file is logged and skipped — one broken file must not empty the Tools tab.
        """
        sources: list[UserToolSource] = []
        for slug in self.slugs():
            try:
                source = self.read(slug)
            except UserToolError:
                logger.exception("smart_notes: could not read the user tool %r", slug)
                continue
            if source is not None:
                sources.append(source)
        return sources

    def write(self, source: UserToolSource) -> Path:
        """Persist ``source`` as ``<slug>.py`` (creating the directory), returning its path.

        Raises:
            UserToolError: When the file cannot be written.
        """
        path = self.path_for(source.slug)
        try:
            self._directory.mkdir(parents=True, exist_ok=True)
            path.write_text(source.render(), encoding="utf-8")
        except OSError as exc:
            raise UserToolError(
                Text(
                    "could not save {name}: {error}", "không lưu được {name}: {error}"
                ).format(name=path.name, error=exc)
            ) from exc
        return path

    def delete(self, slug: str) -> bool:
        """Delete ``slug``'s file, returning whether it existed.

        Raises:
            UserToolError: When the file exists but cannot be removed.
        """
        path = self.path_for(slug)
        if not path.is_file():
            return False
        try:
            path.unlink()
        except OSError as exc:
            raise UserToolError(
                Text(
                    "could not delete {name}: {error}", "không xóa được {name}: {error}"
                ).format(name=path.name, error=exc)
            ) from exc
        return True
