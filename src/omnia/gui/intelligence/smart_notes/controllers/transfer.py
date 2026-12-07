"""The Export / Import buttons: moving one note type's setup between collections.

Thin Qt glue over :mod:`omnia.plugins.intelligence.smart_notes.transfer`. Everything that decides anything
— what a bundle contains, how fields map, what an import would do — lives there and is pure;
this owns the file dialogs, the collection handle, and the shape of what the page is told.

Import is three round trips on purpose, and only the last one writes. ``read_import_file``
answers "here is what is in the file"; the page shows the collision choice (clone under a new
name, or overwrite with a field mapping), and every time that choice changes it asks
``preview_import`` what applying it right now would do — the same :meth:`ImportPlanner.plan` call the
apply makes, so the warnings on screen are the ones that will come true. ``apply_import`` then
carries out that plan. An import can rewrite prompts, drop rules and run tool code the file
carried; none of it may first become visible afterwards.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Optional

from omnia import addon_user_files_dir
from omnia.core.components.logs import get_logger
from omnia.core.language.i18n import Text, message_of, t, tr
from omnia.core.system import anki_compat
from omnia.plugins.intelligence.smart_notes.toolbox.user.guard import risky_operations
from omnia.plugins.intelligence.smart_notes.toolbox.user.loader import UserToolLoader
from omnia.plugins.intelligence.smart_notes.toolbox.user.naming import USER_TOOL_PREFIX
from omnia.plugins.intelligence.smart_notes.toolbox.user.store import UserToolStore
from omnia.plugins.intelligence.smart_notes.transfer import (
    MODE_CLONE,
    MODE_CREATE,
    MODE_OVERWRITE,
    BundleExporter,
    BundleImporter,
    ImportPlanner,
    TransferError,
)
from omnia.plugins.intelligence.smart_notes.transfer.bundle import (
    BundleError,
    parse_bundle,
)
from omnia.plugins.intelligence.smart_notes.transfer.remap import suggest_renames

logger = get_logger("smart_notes")

#: Suffix for a bundle file. Distinctive enough that a user's Downloads folder sorts them
#: together and Anki's own ``.apkg`` is never confused for one.
BUNDLE_SUFFIX = ".omnia-notetype.json"


class _NothingPendingError(RuntimeError):
    """The modal asked about an import that is not there, or asked for something nonsensical.

    Separate from :class:`TransferError` because it is a wiring fault, not a judgement about
    the bundle: a preview reports the second as a warning and keeps going, but has nothing at
    all to preview in the first.
    """


class TransferController:
    """Handles the Export / Import ops the Smart Notes footer buttons send."""

    def __init__(self, ctx: Any, tool_loader: Optional[UserToolLoader] = None) -> None:
        """Initialise the controller.

        Args:
            ctx: The shared dialog context.
            tool_loader: Reads, writes AND REGISTERS ``user:`` tools. A loader rather than a
                bare store because an imported tool has to be registered before the remap
                reads it — see ``BundleImporter.apply``. Injected by the smoke harness so a test run
                never writes Python into the source tree; defaults to the add-on's own
                ``user_files/tools`` (mirroring ``UserToolsController``).
        """
        self._ctx = ctx
        self._loader = tool_loader
        self._pending: Optional[Any] = None  # the bundle awaiting a collision decision

    def ops(self) -> dict[str, Any]:
        return {
            "export_note_type": self.on_export,
            "read_import_file": self.on_read_import_file,
            "preview_import": self.on_preview_import,
            "apply_import": self.on_apply_import,
            "cancel_import": self.on_cancel_import,
        }

    # -- shared -------------------------------------------------------------------------
    def _collection(self) -> Any:
        return anki_compat.main_window().col

    def _tool_loader(self) -> UserToolLoader:
        if self._loader is None:
            self._loader = UserToolLoader(
                UserToolStore(addon_user_files_dir() / "tools")
            )
        return self._loader

    def _profile_name(self) -> str:
        try:
            return str(anki_compat.main_window().pm.name or "")
        except Exception:
            return ""

    # -- export -------------------------------------------------------------------------
    def on_export(self, data: dict[str, Any]) -> dict[str, Any]:
        """Write the selected note type's setup to a file the user picks."""
        note_type = str(data.get("note_type", "")).strip()
        if not note_type:
            return {
                "ok": False,
                "error": t("Pick a note type first.", "Hãy chọn một note type trước."),
            }
        try:
            bundle = BundleExporter(self._collection()).export(
                note_type,
                tool_store=self._tool_loader().store,
                profile=self._profile_name(),
            )
        except TransferError as exc:
            return {"ok": False, "error": message_of(exc)}
        except Exception as exc:  # boundary: a bad export must not take the dialog down
            logger.exception("smart_notes: export failed for %r", note_type)
            return {
                "ok": False,
                "error": t(
                    "Could not read that note type: {error}",
                    "Không đọc được note type đó: {error}",
                    error=exc,
                ),
            }

        suggested = _safe_filename(note_type) + BUNDLE_SUFFIX
        path = self._ask_save_path(suggested)
        if not path:
            return {"ok": False, "cancelled": True}
        try:
            Path(path).write_text(bundle.to_json(), encoding="utf-8")
        except OSError as exc:
            return {
                "ok": False,
                "error": t(
                    "Could not write {path}: {error}",
                    "Không ghi được {path}: {error}",
                    path=path,
                    error=exc,
                ),
            }

        missing = bundle.missing_user_tools()
        return {
            "ok": True,
            "path": path,
            "note_type": note_type,
            "fields": len(bundle.smart_notes.fields),
            "tools": sorted(bundle.user_tools),
            "missing_tools": missing,
        }

    def on_cancel_import(self, _data: dict[str, Any]) -> dict[str, Any]:
        """Drop the parsed bundle when the user closes the modal.

        Harmless to keep — the page gates on its own state — but a bundle carries tool
        SOURCE, and holding someone else's code in memory for the dialog's lifetime is not
        something to do by omission.
        """
        self._pending = None
        return {"ok": True}

    # -- import, step 1: read the file and describe what would happen ---------------------
    def on_read_import_file(self, _data: dict[str, Any]) -> dict[str, Any]:
        """Let the user pick a bundle, then report what importing it would do."""
        path = self._ask_open_path()
        if not path:
            return {"ok": False, "cancelled": True}
        try:
            bundle = parse_bundle(Path(path).read_text(encoding="utf-8"))
        except (BundleError, OSError) as exc:
            return {"ok": False, "error": message_of(exc)}

        self._pending = bundle
        col = self._collection()
        existing = col.models.by_name(bundle.note_type_name)
        target_fields = (
            [str(f.get("name", "")) for f in existing.get("flds", [])]
            if existing
            else []
        )
        source_fields = bundle.field_names()
        return {
            "ok": True,
            "path": path,
            "note_type": bundle.note_type_name,
            "source": bundle.source.dict(),
            "collides": existing is not None,
            "source_fields": source_fields,
            "target_fields": target_fields,
            "suggested_renames": (
                suggest_renames(source_fields, target_fields) if existing else {}
            ),
            "rules": len(bundle.smart_notes.fields),
            "enabled": sum(1 for rule in bundle.smart_notes.fields if rule.enabled),
            "user_tools": sorted(bundle.user_tools),
            "carried_tools": self._carried_tools(bundle),
            "missing_tools": bundle.missing_user_tools(),
            "note_type_names": sorted(anki_compat.note_type_names(col)),
        }

    def _plan(self, data: dict[str, Any]) -> Any:
        """Plan the pending import from what the modal sent. Raises; writes nothing.

        Shared by preview and apply ON PURPOSE: a preview that computed its warnings any
        differently from the apply that follows would be a preview of something else.
        """
        bundle = self._pending
        if bundle is None:
            raise _NothingPendingError(
                Text(
                    "Nothing to import — pick a file first.",
                    "Không có gì để nhập — hãy chọn một tệp trước.",
                )
            )
        mode = str(data.get("mode", "")) or MODE_CREATE
        if mode not in (MODE_CREATE, MODE_CLONE, MODE_OVERWRITE):
            raise _NothingPendingError(
                Text(
                    "Unknown import mode {mode}.", "Không rõ cách nhập {mode}."
                ).format(mode=repr(mode))
            )
        target = str(data.get("target_name", "")).strip() or bundle.note_type_name
        # Absent means "decide for me"; an EMPTY object means "none of them" — the user
        # set every row to "not imported". Collapsing the two with ``or None`` would
        # import everything they just declined.
        raw_renames = data.get("renames")
        renames = (
            None
            if raw_renames is None
            else {str(k): str(v) for k, v in dict(raw_renames).items() if v}
        )
        return ImportPlanner(self._collection()).plan(
            bundle,
            mode=mode,
            target_name=target,
            renames=renames,
            tool_loader=self._tool_loader(),
            approved_tools=[str(name) for name in (data.get("approved_tools") or [])],
        )

    def _carried_tools(self, bundle: Any) -> list[dict[str, Any]]:
        """Describe each ``user:`` tool the bundle carries, for the approval list.

        The page shows the SOURCE and what it reaches for, because installing one runs it and
        the add-on's safety boundary for user tools is that read-and-run review — the import
        allowlist stopped being it once it had to permit ``os`` and ``subprocess``.
        """
        installed = set(self._tool_loader().store.slugs())
        described: list[dict[str, Any]] = []
        for name in bundle.required_user_tools():
            code = bundle.user_tools.get(name)
            if code is None:
                continue
            slug = name[len(USER_TOOL_PREFIX) :]
            described.append(
                {
                    "name": name,
                    "slug": slug,
                    "code": code,
                    "risks": risky_operations(code),
                    # An already-installed slug is never overwritten, so there is nothing to
                    # approve: what runs is the copy this machine's owner already reviewed.
                    "already_installed": slug in installed,
                }
            )
        return described

    # -- import, step 2: say what the decision WOULD do -----------------------------------
    def on_preview_import(self, data: dict[str, Any]) -> dict[str, Any]:
        """Plan the pending import without applying it, so the modal can show the warnings.

        Same call ``on_apply_import`` makes, minus :meth:`BundleImporter.apply`. It is what makes the
        two-step real: "an import can rewrite prompts and drop rules" is only a useful thing
        to say while the user can still change the mapping or press Cancel.
        """
        try:
            plan = self._plan(data)
        except TransferError as exc:
            # A mapping the user is still editing is expected to be invalid part of the way
            # through (two fields onto one, say). That is the warning, not a failure.
            return {"ok": True, "blocked": message_of(exc), "warnings": []}
        except _NothingPendingError as exc:
            return {"ok": False, "error": message_of(exc)}
        return {
            "ok": True,
            "warnings": [tr(warning) for warning in plan.warnings],
            "unapproved_tools": plan.unapproved_tools,
            "tools_to_install": plan.tools_to_install,
        }

    # -- import, step 3: carry out the decision ------------------------------------------
    def on_apply_import(self, data: dict[str, Any]) -> dict[str, Any]:
        """Apply the pending bundle with the mode and mapping the user chose."""
        try:
            plan = self._plan(data)
            result = BundleImporter(self._collection()).apply(
                self._pending,
                plan,
                tool_loader=self._tool_loader(),
            )
        except _NothingPendingError as exc:
            return {"ok": False, "error": message_of(exc)}
        except TransferError as exc:
            return {"ok": False, "error": message_of(exc)}
        except Exception as exc:  # boundary: never take the dialog down on a bad bundle
            logger.exception(
                "smart_notes: import failed for %r", data.get("target_name")
            )
            return {
                "ok": False,
                "error": t(
                    "Import failed: {error}",
                    "Nhập không thành công: {error}",
                    error=exc,
                ),
            }

        self._pending = None
        report = result.remap
        return {
            "ok": True,
            "note_type": result.note_type,
            "created": result.created_note_type,
            "fields": result.fields_configured,
            "tools": result.tools_written,
            "tools_failed": result.tools_failed,
            "warnings": [tr(warning) for warning in plan.warnings],
            "unapproved_tools": plan.unapproved_tools,
            "dropped_fields": list(report.dropped_fields) if report else [],
            "dropped_dependencies": list(report.dropped_dependencies) if report else [],
            "unchecked_tool_params": (
                list(report.unchecked_tool_params) if report else []
            ),
            "dropped_tool_params": (list(report.dropped_tool_params) if report else []),
        }

    # -- file dialogs --------------------------------------------------------------------
    def _ask_save_path(self, suggested: str) -> str:
        from aqt.qt import QFileDialog

        parent = self._ctx.parent_widget()
        path, _filter = QFileDialog.getSaveFileName(
            parent,
            t("Export Smart Notes setup", "Xuất thiết lập Smart Notes"),
            str(Path.home() / suggested),
            t("Omnia note type (*.json)", "Note type của Omnia (*.json)"),
        )
        return path or ""

    def _ask_open_path(self) -> str:
        from aqt.qt import QFileDialog

        parent = self._ctx.parent_widget()
        path, _filter = QFileDialog.getOpenFileName(
            parent,
            t("Import a Smart Notes setup", "Nhập một thiết lập Smart Notes"),
            str(Path.home()),
            t(
                "Omnia note type (*.json);;All files (*)",
                "Note type của Omnia (*.json);;Mọi tệp (*)",
            ),
        )
        return path or ""


def _safe_filename(name: str) -> str:
    """Make ``name`` safe as a file name on every platform Omnia ships to."""
    cleaned = "".join("-" if ch in '<>:"/\\|?*' else ch for ch in name).strip(" .")
    return cleaned or "note-type"
