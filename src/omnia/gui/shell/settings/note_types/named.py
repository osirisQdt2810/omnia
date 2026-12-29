"""The List button of a note type's (or card's) row: its named settings, one of them in use.

Answers the ``note-type`` op's ``named-…`` actions (ADR-173), each with the list drawn again:

- ``named-list``: the scope's settings, the one in use marked;
- ``named-add``: a copy of the ones in use under ``data["name"]``, used from now on;
- ``named-use``: read the settings called ``data["name"]`` instead;
- ``named-rename``: call them ``data["to"]``;
- ``named-remove``: drop them (never the ones in use).

Every change can be taken back with the toast's Undo, as any settings change.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import Any

from omnia.core.components.config.note_types import (
    NamedSettingsList,
    NameTakenError,
    NoteTypeOverrides,
    Scope,
)
from omnia.core.language.i18n import t

#: What an action starts with to be answered here.
PREFIX = "named-"


class NamedSettingsOps:
    """Answers one feature's ``named-…`` action for one scope.

    Args:
        overrides: The feature's stored override map.
        scope: The scope whose row was pressed.
        label: What the scope reads as ("Vocabulary › word2mean").
        differs: How many rows of the feature's form differ from its default with these values.
        write: Stores the whole map; answers the problem, or an empty table.
    """

    def __init__(
        self,
        overrides: NoteTypeOverrides,
        scope: Scope,
        label: str,
        differs: Callable[[Mapping[str, Any]], int],
        write: Callable[[dict[str, Any]], dict[str, Any]],
    ) -> None:
        self._overrides = overrides
        self._scope = scope
        self._label = label
        self._differs = differs
        self._write = write

    def answer(self, action: str, data: Mapping[str, Any]) -> dict[str, Any]:
        """Do ``action`` and answer the list as it is then, or the reason it was refused."""
        if not self._overrides.has(self._scope.note_type_id, self._scope.card):
            return {
                "error": t(
                    "Save {name} first: it has no settings of its own to name.",
                    "Hãy lưu {name} trước: nó chưa có cài đặt riêng để đặt tên.",
                    name=self._label,
                )
            }
        settings = NamedSettingsList(self._overrides, self._scope)
        name, to = str(data.get("name") or ""), str(data.get("to") or "")
        if action == "named-list":
            return self._payload(settings)
        try:
            if action == "named-add":
                stored, said = settings.add(name), self._using(name)
            elif action == "named-use":
                stored, said = settings.use(name), self._using(name)
            elif action == "named-rename":
                stored, said = settings.rename(name, to), t("Renamed", "Đã đổi tên")
            elif action == "named-remove":
                stored, said = settings.remove(name), t(
                    "Removed “{name}”", "Đã gỡ “{name}”", name=name
                )
            else:
                return {"error": t("Nothing to do.", "Không có gì để làm.")}
        except NameTakenError:
            return {
                "error": t(
                    "That name is taken: each one needs a name of its own.",
                    "Tên này đã có: mỗi cài đặt cần một tên riêng.",
                )
            }
        except ValueError:
            return {"error": self._refusal(action)}
        problem = self._write(stored)
        if problem:
            return problem
        after = NoteTypeOverrides(stored, run_unlisted=self._overrides.run_unlisted)
        return {
            **self._payload(NamedSettingsList(after, self._scope)),
            "done": said,
        }

    def _using(self, name: str) -> str:
        """What the toast says once ``name`` is in use."""
        return t(
            "{scope} now uses “{name}”",
            "{scope} giờ dùng “{name}”",
            scope=self._label,
            name=" ".join(name.split()),
        )

    @staticmethod
    def _refusal(action: str) -> str:
        """Why an action other than a taken name was refused."""
        if action in ("named-add", "named-rename"):
            return t(
                "Give it a name, up to 200 letters.",
                "Hãy đặt tên, tối đa 200 chữ.",
            )
        if action == "named-remove":
            return t(
                "These are in use: use other ones first.",
                "Cài đặt này đang dùng: hãy chuyển sang cái khác trước.",
            )
        return t("Those settings are gone.", "Cài đặt đó không còn nữa.")

    def _payload(self, settings: NamedSettingsList) -> dict[str, Any]:
        """The list as it is drawn."""
        return {
            "label": self._label,
            "items": [
                {
                    "name": item.name,
                    "inUse": item.in_use,
                    "differs": self._differs(item.values),
                }
                for item in settings.all()
            ],
        }
