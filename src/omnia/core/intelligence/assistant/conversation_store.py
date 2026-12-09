"""Where the Assistant's conversations are kept: one JSON file each, on this computer only.

:class:`ConversationStore` keeps each :class:`~.conversation_record.ConversationRecord` as
``<id>.json`` in one folder: the add-on's own ``user_files/assistant/conversations/`` (the pane
resolves it from the add-on's folder; nothing here knows where that is). Never the synced
collection: a conversation can hold the learner's note text.

* **The newest** :attr:`ConversationStore.KEEP` that are not bookmarked are kept, and every
  bookmarked one: saving one prunes the others past it, by when each was last added to. A
  bookmarked one never counts towards the limit and is never pruned.
* **A file that cannot be read** (cut short, another version's, edited by hand) is left out of
  the list, never an error; a write that fails is logged and the conversation goes on unsaved.
* **Only an id a record may have** names a file (:meth:`ConversationRecord.valid_id`): an id
  from the page can never become a path elsewhere.
* A save writes a temporary file beside the real one, then replaces it, so a crash mid-write
  leaves the last good copy.

Pure: stdlib only.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import ClassVar, Optional

from omnia.core.components.logs import get_logger
from omnia.core.intelligence.assistant.conversation_record import ConversationRecord

logger = get_logger("assistant")


class ConversationStore:
    """Keeps conversations in ``folder`` (see the module docstring).

    Args:
        folder: Where the files go (made on the first save).
        keep: How many of the newest that are not bookmarked are kept.
    """

    #: How many conversations are kept.
    KEEP: ClassVar[int] = 50

    def __init__(self, folder: Path, *, keep: int = KEEP) -> None:
        self._folder = folder
        self._keep = keep

    @property
    def folder(self) -> Path:
        """Where the files are."""
        return self._folder

    def recent(self) -> list[ConversationRecord]:
        """Every readable conversation, the one last added to first."""
        if not self._folder.is_dir():
            return []
        found = []
        for path in self._folder.glob("*.json"):
            record = self._read(path)
            if record is not None:
                found.append(record)
        found.sort(key=lambda record: record.updated, reverse=True)
        return found

    def load(self, conversation_id: str) -> Optional[ConversationRecord]:
        """The conversation ``conversation_id``; None when there is none (or no such id)."""
        path = self._path(conversation_id)
        if path is None or not path.is_file():
            return None
        record = self._read(path)
        return record if record is not None and record.id == conversation_id else None

    def save(self, record: ConversationRecord) -> bool:
        """Write ``record``, then keep only the newest :attr:`KEEP` that are not bookmarked
        (and every bookmarked one); False when it failed."""
        path = self._path(record.id)
        if path is None:
            return False
        try:
            self._folder.mkdir(parents=True, exist_ok=True)
            temporary = path.with_suffix(".tmp")
            temporary.write_text(
                json.dumps(record.to_json(), ensure_ascii=False), encoding="utf-8"
            )
            temporary.replace(path)
        except OSError as exc:
            logger.warning("assistant: could not save a conversation: %s", exc)
            return False
        loose = [found for found in self.recent() if not found.bookmarked]
        for old in loose[self._keep :]:
            self.delete(old.id)
        return True

    def delete(self, conversation_id: str) -> bool:
        """Remove the conversation ``conversation_id``; False when there was none."""
        path = self._path(conversation_id)
        if path is None or not path.is_file():
            return False
        try:
            path.unlink()
        except OSError as exc:
            logger.warning("assistant: could not delete a conversation: %s", exc)
            return False
        return True

    # --- helpers ----------------------------------------------------------------------------
    def _path(self, conversation_id: str) -> Optional[Path]:
        if not ConversationRecord.valid_id(conversation_id):
            return None
        return self._folder / f"{conversation_id}.json"

    @staticmethod
    def _read(path: Path) -> Optional[ConversationRecord]:
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            logger.info("assistant: skipped an unreadable conversation file")
            return None
        return ConversationRecord.from_json(data)
