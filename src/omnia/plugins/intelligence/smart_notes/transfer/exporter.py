"""A note type's Smart Notes setup read out of a collection as a bundle (:class:`BundleExporter`)."""

from __future__ import annotations

import platform
import time
from typing import Any

from omnia.core.language.i18n import Text
from omnia.plugins.intelligence.smart_notes.config import (
    SmartNotesNoteTypeConfig,
)
from omnia.plugins.intelligence.smart_notes.toolbox.user.naming import USER_TOOL_PREFIX
from omnia.plugins.intelligence.smart_notes.transfer.bundle import (
    BundleSource,
    NoteTypeBundle,
)
from omnia.plugins.intelligence.smart_notes.transfer.target import (
    TransferError,
    TransferTarget,
)


class BundleExporter:
    """Reads one note type's complete setup — schema, rules, user tools, decks — out of ``col``."""

    def __init__(self, col: Any) -> None:
        self._col = col
        self._target = TransferTarget(col)

    def export(
        self,
        note_type_name: str,
        *,
        tool_store: Any = None,
        profile: str = "",
    ) -> NoteTypeBundle:
        """Read ``note_type_name``'s complete Smart Notes setup out of ``col``.

        Args:
            note_type_name: The note type to export.
            tool_store: A :class:`~omnia.plugins.intelligence.smart_notes.toolbox.user.store.UserToolStore`
                to read ``user:`` tool sources from. ``None`` exports without them, which the
                import then reports as missing.
            profile: The Anki profile name, recorded for the import preview.

        Returns:
            The bundle.

        Raises:
            TransferError: No such note type, or it has no Smart Notes configuration.
        """
        col = self._col
        model = col.models.by_name(note_type_name)
        if model is None:
            raise TransferError(
                Text(
                    "This collection has no note type called {name}.",
                    "Bộ sưu tập này không có note type nào tên {name}.",
                ).format(name=repr(note_type_name))
            )

        config = self._target.settings().note_type_config(note_type_name)
        if config is None:
            raise TransferError(
                Text(
                    "{name} has no Smart Notes configuration here yet — there is nothing to export.",
                    "{name} chưa có thiết lập Smart Notes nào ở đây — không có gì để xuất.",
                ).format(name=repr(note_type_name))
            )

        deck_names: list[str] = []
        for deck_id in config.decks:
            try:
                name = col.decks.name(deck_id)
            except Exception:
                name = ""
            if name:
                deck_names.append(name)

        tools: dict[str, str] = {}
        if tool_store is not None:
            for tool_name in self._referenced_user_tools(config):
                slug = tool_name[len(USER_TOOL_PREFIX) :]
                try:
                    source = tool_store.read(slug)
                except Exception:
                    source = None
                if source is not None:
                    tools[tool_name] = source.render()

        return NoteTypeBundle(
            source=BundleSource(
                machine=platform.node(),
                platform=platform.platform(),
                profile=profile,
                anki_version=self._anki_version(),
                exported_at=time.strftime("%Y-%m-%d %H:%M:%S"),
            ),
            note_type_name=note_type_name,
            anki_note_type=dict(model),
            smart_notes=config,
            deck_names=deck_names,
            user_tools=tools,
        )

    @staticmethod
    def _referenced_user_tools(config: SmartNotesNoteTypeConfig) -> list[str]:
        seen: list[str] = []
        for rule in config.fields:
            for spec in rule.tools:
                if spec.tool.startswith(USER_TOOL_PREFIX) and spec.tool not in seen:
                    seen.append(spec.tool)
        return seen

    @staticmethod
    def _anki_version() -> str:
        try:
            from anki.buildinfo import version

            return str(version)
        except Exception:
            return ""
