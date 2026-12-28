"""A sample pane's buttons: Install, Update, Install tools, Mark as installed (Qt glue).

Every decision — what an install would change, which tools need the learner's say, what to
record afterwards — is made by :class:`~omnia.plugins.samples.library.install.coordinator.
SampleLibrary` and its collaborators, which test headless; this module asks the questions in
Qt's own dialogs, runs the collection half in a ``CollectionOp`` (one undo step), and shows the
answers. When a flow ends, however it ends, ``on_done`` is called with the sample's id so the
pane is drawn again from what is stored now.

A bundle (ADR-107) runs the same flows over its members: each member is planned (a name clash
asks, as for a single sample), the learner confirms everything in one question, and the members
are installed one collection op after another, each finished and recorded as it lands; the
bundle is recorded once the last one is in, and one summary says it all. A failure stops the
chain: the members already in stay in and recorded, and the bundle's Update finishes the rest.

Only loaded inside Anki.
"""

from __future__ import annotations

from collections.abc import Callable, Collection
from dataclasses import dataclass
from typing import Any

from aqt.qt import QMessageBox, QWidget

from omnia.core.components.logs import get_logger
from omnia.core.language.i18n import Text, message_of, t, tr
from omnia.core.system import anki_compat
from omnia.gui.samples.library.pane import FEATURE_OP, SECOND_OP, SamplePanes
from omnia.plugins.samples.library.catalog import Sample
from omnia.plugins.samples.library.install.installer import (
    InstallError,
    InstallMode,
    InstallPlan,
    SampleInstaller,
)
from omnia.plugins.samples.library.install.ledger import SampleStatus
from omnia.plugins.samples.library.install.tools import ToolAction, ToolChange

logger = get_logger("sample_library")


class SampleActions:
    """Runs one of a sample pane's buttons, asking what has to be asked on the way.

    Args:
        panes: The samples (their library, status and update target).
        parent: The window the questions open over.
        on_done: Called with the sample's id when a flow ends: the pane is drawn again.
        on_features_changed: Called after anything that changes where a sample feature runs:
            a sample installed or recorded (a feature may now be on for the note type it
            brought). The library restarts its features then.
        on_tools_written: Called when an install wrote Smart Notes tools: a running Smart
            Notes is started again, which loads them (it loads them on start only).
    """

    def __init__(
        self,
        panes: SamplePanes,
        parent: QWidget,
        *,
        on_done: Callable[[str], None],
        on_features_changed: Callable[[], None],
        on_tools_written: Callable[[], None] = lambda: None,
    ) -> None:
        self._panes = panes
        self._library = panes.library
        self._parent = parent
        self._on_done = on_done
        self._on_features_changed = on_features_changed
        self._on_tools_written = on_tools_written

    def run(self, op: str, sample: Sample) -> None:
        """Run the button ``op`` (``install``, ``update``, ``tools``, ``mark``, or
        ``feature:<id>`` or ``second:<id>`` for one a feature brings) for ``sample``."""
        if op.startswith(FEATURE_OP):
            self._press_feature(op[len(FEATURE_OP) :])
        elif op.startswith(SECOND_OP):
            self._press_feature(op[len(SECOND_OP) :], second=True)
        elif sample.is_bundle:
            self._run_bundle(op, sample)
        elif op == "install":
            self._install(sample, update=False)
        elif op == "update":
            self._install(sample, update=True)
        elif op == "tools":
            self._install_tools(sample)
        elif op == "mark":
            self._mark_installed(sample)

    def _press_feature(self, feature_id: str, *, second: bool = False) -> None:
        feature = self._panes.feature(feature_id)
        if feature is None:
            return
        press = feature.press_second if second else feature.press
        if press(self._parent):
            return
        anki_compat.show_tooltip(
            t(
                "Switch {name} on for a note type first.",
                "Hãy bật {name} cho một note type trước.",
                name=feature.name,
            )
        )

    # --- the flows -----------------------------------------------------------------------
    def _install(self, sample: Sample, *, update: bool) -> None:
        from aqt.utils import askUser, showWarning

        col = anki_compat.main_window().col
        if col is None:
            return
        installer = self._library.installer(sample)
        try:
            if update:
                plan = installer.plan(
                    col,
                    InstallMode.UPDATE,
                    target_name=self._library.installed_as(sample) or "",
                )
            else:
                mode = self._choose_mode(installer, col, sample)
                if mode is None:
                    return
                plan = installer.plan(col, mode)
        except InstallError as exc:
            showWarning(message_of(exc), parent=self._parent)
            return

        actions = self._library.tool_plan(sample)
        replace = self._choose_conflicts(self._library.conflicts(actions))
        if replace is None:
            return
        notes = self._panes.update_notes(sample) if update else None
        # What the update brings and keeps first, then exactly what it writes.
        news = [*notes.lines(), ""] if notes else []
        text = "\n".join([*news, *plan.describe(), *_tool_lines(actions, replace)])
        if not askUser(
            t("{plan}\n\nGo ahead?", "{plan}\n\nTiếp tục?", plan=text),
            parent=self._parent,
            title=sample.title,
            defaultno=not plan.confirm_by_default,
        ):
            return
        if plan.needs_backup and not self._backed_up(sample):
            return
        self._run(installer, sample, plan, actions, replace)

    def _backed_up(self, sample: Sample) -> bool:
        """Take a backup before an update removes fields; on failure ask (default No)."""
        from aqt.utils import askUser

        reason = f"before {sample.title} {sample.manifest.version}"
        if anki_compat.backup_collection(reason):
            return True
        return bool(
            askUser(
                t(
                    "Anki could not make a backup of your collection, and this update "
                    "removes fields. Update without a backup?",
                    "Anki không tạo được bản sao lưu collection, mà bản cập nhật này xóa "
                    "field. Vẫn cập nhật khi không có bản sao lưu?",
                ),
                parent=self._parent,
                title=sample.title,
                defaultno=True,
            )
        )

    def _mark_installed(self, sample: Sample) -> None:
        """Record a sample the collection already holds as installed; change nothing in it."""
        from aqt.utils import showWarning

        try:
            self._library.mark_installed(sample)
        # Broad at the UI boundary, as in _finish: what a failed config write raises depends
        # on the storage backend.
        except Exception as exc:
            logger.exception("sample_library: marking %r installed failed", sample.id)
            showWarning(
                t(
                    "The sample could not be recorded:\n\n{error}",
                    "Không ghi nhận được mẫu:\n\n{error}",
                    error=exc,
                ),
                parent=self._parent,
            )
            return
        self._features_changed()
        self._on_done(sample.id)

    def _install_tools(self, sample: Sample) -> None:
        """Copy the tools only: for a computer whose collection got the sample by sync."""
        from aqt.utils import showInfo, showWarning

        actions = self._library.tool_plan(sample)
        replace = self._choose_conflicts(self._library.conflicts(actions))
        if replace is None:
            return
        try:
            report = self._library.install_tools(sample, actions, replace=replace)
        # Broad at the UI boundary: the record write can fail in backend-specific ways (see
        # _finish), and a silent failure would leave the badge saying the tools are missing.
        except Exception as exc:
            logger.exception(
                "sample_library: installing the tools of %r failed", sample.id
            )
            showWarning(
                t(
                    "The tools could not be installed:\n\n{error}",
                    "Không cài được công cụ:\n\n{error}",
                    error=exc,
                ),
                parent=self._parent,
            )
            return
        if report.loads_tools:
            self._on_tools_written()
        showInfo("\n".join(report.lines()), parent=self._parent, title=sample.title)
        self._on_done(sample.id)

    # --- a bundle's flows ----------------------------------------------------------------
    def _run_bundle(self, op: str, bundle: Sample) -> None:
        if op in ("install", "update"):
            self._install_bundle(bundle)
        elif op == "tools":
            for member in self._library.members(bundle):
                if self._library.missing_tools(member):
                    self._install_tools(member)
            self._on_done(bundle.id)
        elif op == "mark":
            self._mark_bundle(bundle)

    def _install_bundle(self, bundle: Sample) -> None:
        """Plan every member, confirm once, then install them one after another."""
        from aqt.utils import askUser, showWarning

        col = anki_compat.main_window().col
        if col is None:
            return
        statuses = self._panes.member_statuses(bundle)
        runs: list[_MemberRun] = []
        for step in self._library.member_steps(bundle, statuses):
            installer = self._library.installer(step.sample)
            mode = step.mode or self._choose_mode(installer, col, step.sample)
            if mode is None:
                return
            try:
                plan = installer.plan(col, mode, target_name=step.target_name)
            except InstallError as exc:
                showWarning(message_of(exc), parent=self._parent)
                return
            runs.append(
                _MemberRun(
                    step.sample, installer, plan, self._library.tool_plan(step.sample)
                )
            )
        conflicts = [c for run in runs for c in self._library.conflicts(run.actions)]
        replace = self._choose_conflicts(conflicts)
        if replace is None:
            return
        # On a first install nothing is new, and there is nothing yet to keep.
        updating = any(run.plan.mode is InstallMode.UPDATE for run in runs)
        notes = self._panes.update_notes(bundle) if updating else None
        lines = [*notes.lines(), ""] if notes and notes.changes else []
        for run in runs:
            lines += [
                f"{run.sample.title}:",
                *run.plan.describe(),
                *_tool_lines(run.actions, replace),
                "",
            ]
        if not askUser(
            t(
                "{plan}\n\nGo ahead?",
                "{plan}\n\nTiếp tục?",
                plan="\n".join(lines).strip(),
            ),
            parent=self._parent,
            title=bundle.title,
            defaultno=not all(run.plan.confirm_by_default for run in runs),
        ):
            return
        if any(run.plan.needs_backup for run in runs) and not self._backed_up(bundle):
            return
        self._next_member(bundle, runs, replace, [])

    def _next_member(
        self,
        bundle: Sample,
        runs: list[_MemberRun],
        replace: Collection[str],
        reports: list[Any],
    ) -> None:
        """Install the first member left (one collection op), then the rest; then finish."""
        if not runs:
            self._finish_bundle(bundle, reports)
            return
        from aqt.operations import CollectionOp

        run, rest = runs[0], runs[1:]

        def landed(_changes: Any) -> None:
            report = self._finish_member(run, replace)
            if report is None:
                self._on_done(bundle.id)
                return
            self._next_member(bundle, rest, replace, [*reports, report])

        op = CollectionOp(
            parent=self._parent, op=lambda col: run.installer.apply(col, run.plan)
        )
        op = op.success(landed)
        op = op.failure(lambda exc: self._failed(bundle, exc))
        op.run_in_background()

    def _finish_member(self, run: _MemberRun, replace: Collection[str]) -> Any:
        """Record one member as it lands; None (said) when that fails."""
        from aqt.utils import showWarning

        try:
            report = self._library.finish(
                run.sample, run.plan, run.actions, replace=replace
            )
        # Broad at the UI boundary, as in _finish: the note type is in, and a failed config
        # write raises what its backend raises.
        except Exception as exc:
            logger.exception("sample_library: finishing %r failed", run.sample.id)
            showWarning(
                t(
                    "The note type “{name}” is installed, but finishing the install "
                    "failed:\n\n{error}",
                    "Note type “{name}” đã được cài, nhưng bước hoàn tất bị lỗi:\n\n{error}",
                    name=run.plan.target_name,
                    error=exc,
                ),
                parent=self._parent,
            )
            return None
        try:
            self._library.refresh_derived_fields(run.sample, run.plan)
        except Exception:  # the update itself is done and recorded
            logger.exception(
                "sample_library: refreshing %r's notes failed", run.sample.id
            )
        return report

    def _finish_bundle(self, bundle: Sample, reports: list[Any]) -> None:
        from aqt.utils import showInfo, showWarning

        try:
            report = self._library.finish_bundle(bundle, reports)
        # Broad at the UI boundary: what a failed config write raises depends on the backend.
        except Exception as exc:
            logger.exception("sample_library: recording %r failed", bundle.id)
            showWarning(
                t(
                    "The sample could not be recorded:\n\n{error}",
                    "Không ghi nhận được mẫu:\n\n{error}",
                    error=exc,
                ),
                parent=self._parent,
            )
            self._on_done(bundle.id)
            return
        self._features_changed()
        if any(r.loads_tools for r in reports):
            self._on_tools_written()
        showInfo("\n".join(report.lines()), parent=self._parent, title=bundle.title)
        self._on_done(bundle.id)

    def _mark_bundle(self, bundle: Sample) -> None:
        """Record the members already in the collection, then the bundle; change nothing."""
        from aqt.utils import showWarning

        statuses = self._panes.member_statuses(bundle)
        try:
            for member in self._library.members(bundle):
                if statuses.get(member.id) is SampleStatus.IN_COLLECTION:
                    self._library.mark_installed(member)
            self._library.record_bundle(bundle)
        # Broad at the UI boundary, as in _mark_installed.
        except Exception as exc:
            logger.exception("sample_library: marking %r installed failed", bundle.id)
            showWarning(
                t(
                    "The sample could not be recorded:\n\n{error}",
                    "Không ghi nhận được mẫu:\n\n{error}",
                    error=exc,
                ),
                parent=self._parent,
            )
            return
        self._features_changed()
        self._on_done(bundle.id)

    # --- the questions -------------------------------------------------------------------
    def _choose_mode(
        self, installer: SampleInstaller, col: Any, sample: Sample
    ) -> InstallMode | None:
        """Create when the name is free; otherwise ask: update, copy, or cancel."""
        modes = installer.modes(col)
        if modes == (InstallMode.CREATE,):
            return InstallMode.CREATE
        name = sample.note_type.name if sample.note_type else sample.title
        box = QMessageBox(self._parent)
        box.setIcon(QMessageBox.Icon.Question)
        box.setWindowTitle(sample.title)
        box.setText(
            t(
                "This collection already has a note type called “{name}”.",
                "Bộ sưu tập này đã có một note type tên “{name}”.",
                name=name,
            )
        )
        box.setInformativeText(
            t(
                "Nothing is deleted either way. Updating rewrites its card templates and "
                "styling and adds any fields it is missing; a copy leaves it exactly as it is.",
                "Cách nào cũng không xóa gì. Cập nhật sẽ viết lại card template và giao diện "
                "của nó, thêm các field còn thiếu; bản sao thì để nguyên nó như cũ.",
            )
        )
        update = box.addButton(
            t(
                "Update templates && CSS (keep fields; add missing fields)",
                "Cập nhật template && CSS (giữ field; thêm field còn thiếu)",
            ),
            QMessageBox.ButtonRole.AcceptRole,
        )
        copy = box.addButton(
            t(
                "Install as a copy ({name})",
                "Cài thành bản sao ({name})",
                name=name + SampleInstaller.COPY_SUFFIX,
            ),
            QMessageBox.ButtonRole.AcceptRole,
        )
        box.addButton(QMessageBox.StandardButton.Cancel).setText(t("Cancel", "Hủy"))
        box.exec()
        clicked = box.clickedButton()
        if clicked is update:
            return InstallMode.UPDATE
        if clicked is copy:
            return InstallMode.COPY
        return None

    def _choose_conflicts(self, conflicts: list[str]) -> set[str] | None:
        """Ask about tools the user changed: the set to replace, or None to cancel."""
        if not conflicts:
            return set()
        box = QMessageBox(self._parent)
        box.setIcon(QMessageBox.Icon.Warning)
        box.setWindowTitle(
            t(
                "Your tools differ from the sample's",
                "Công cụ của bạn khác với của mẫu",
            )
        )
        box.setText(
            t(
                "These tools in your tools folder are not the sample's version — you "
                "changed them, or wrote your own with the same name:\n\n{list}",
                "Những công cụ này trong thư mục công cụ của bạn không phải bản của mẫu — "
                "bạn đã sửa chúng, hoặc tự viết công cụ cùng tên:\n\n{list}",
                list="• " + "\n• ".join(conflicts),
            )
        )
        box.setInformativeText(
            t(
                "Replace them with the sample's (yours are kept beside them as .bak "
                "files), or keep yours?",
                "Thay bằng bản của mẫu (bản của bạn được giữ bên cạnh dưới dạng file "
                ".bak), hay giữ bản của bạn?",
            )
        )
        replace = box.addButton(
            t("Replace (keep a backup)", "Thay (giữ bản sao lưu)"),
            QMessageBox.ButtonRole.AcceptRole,
        )
        keep = box.addButton(
            t("Keep mine", "Giữ bản của tôi"), QMessageBox.ButtonRole.AcceptRole
        )
        box.addButton(QMessageBox.StandardButton.Cancel).setText(t("Cancel", "Hủy"))
        box.exec()
        clicked = box.clickedButton()
        if clicked is replace:
            return set(conflicts)
        if clicked is keep:
            return set()
        return None

    # --- the collection half, then the rest ----------------------------------------------
    def _run(
        self,
        installer: SampleInstaller,
        sample: Sample,
        plan: InstallPlan,
        actions: list[ToolAction],
        replace: Collection[str],
    ) -> None:
        """Apply the plan in a ``CollectionOp`` (one undo step), then finish on success."""
        from aqt.operations import CollectionOp

        op = CollectionOp(
            parent=self._parent, op=lambda col: installer.apply(col, plan)
        )
        op = op.success(lambda _changes: self._finish(sample, plan, actions, replace))
        op = op.failure(lambda exc: self._failed(sample, exc))
        op.run_in_background()

    def _finish(
        self,
        sample: Sample,
        plan: InstallPlan,
        actions: list[ToolAction],
        replace: Collection[str],
    ) -> None:
        from aqt.utils import showInfo, showWarning

        try:
            report = self._library.finish(sample, plan, actions, replace=replace)
        # Broad at the UI boundary on purpose: the note type is already in, and what a failed
        # config write raises depends on the storage backend (an Anki backend error, OSError,
        # a ValidationError on reload). Narrowing would report a half-finished install as done.
        except Exception as exc:
            logger.exception("sample_library: finishing %r failed", sample.id)
            showWarning(
                t(
                    "The note type “{name}” is installed, but finishing the install "
                    "failed:\n\n{error}",
                    "Note type “{name}” đã được cài, nhưng bước hoàn tất bị lỗi:\n\n{error}",
                    name=plan.target_name,
                    error=exc,
                ),
                parent=self._parent,
            )
            self._on_done(sample.id)
            return
        self._features_changed()
        if report.loads_tools:
            self._on_tools_written()
        showInfo("\n".join(report.lines()), parent=self._parent, title=sample.title)
        # After the tools are loaded (above): the refresh must run the update's tools.
        try:
            self._library.refresh_derived_fields(sample, plan)
        except Exception:  # the update itself is done and recorded
            logger.exception("sample_library: refreshing %r's notes failed", sample.id)
        self._on_done(sample.id)

    def _failed(self, sample: Sample, exc: Exception) -> None:
        from aqt.utils import showWarning

        logger.warning("sample_library: install failed: %s", exc)
        showWarning(
            t(
                "The sample was not installed:\n\n{error}",
                "Mẫu chưa được cài:\n\n{error}",
                error=exc,
            ),
            parent=self._parent,
        )
        self._on_done(sample.id)

    def _features_changed(self) -> None:
        """Let the library restart its sample features; a failure there is only logged."""
        # Broad at the UI boundary: the restart runs plugin code, and the install itself is
        # done and recorded whatever it raises.
        try:
            self._on_features_changed()
        except Exception:
            logger.exception("sample_library: restarting the sample features failed")


@dataclass(frozen=True)
class _MemberRun:
    """One member of a bundle on its way in: its installer, its plan and its tools."""

    sample: Sample
    installer: SampleInstaller
    plan: InstallPlan
    actions: list[ToolAction]


def _tool_lines(actions: list[ToolAction], replace: Collection[str]) -> list[str]:
    """The tools part of the confirmation, one line per kind of change."""
    groups: dict[Text, list[str]] = {}
    for action in actions:
        if action.change is ToolChange.NEW:
            groups.setdefault(_ADD_TOOLS, []).append(action.slug)
        elif action.change is ToolChange.UPDATE:
            groups.setdefault(_UPDATE_TOOLS, []).append(action.slug)
        elif action.change is ToolChange.CONFLICT and action.slug in replace:
            groups.setdefault(_REPLACE_TOOLS, []).append(action.slug)
        elif action.change is ToolChange.CONFLICT:
            groups.setdefault(_KEEP_TOOLS, []).append(action.slug)
    return [tr(line.format(names=", ".join(slugs))) for line, slugs in groups.items()]


#: The tools lines of the confirmation, one per kind of change.
_ADD_TOOLS = Text("Add the tools: {names}.", "Thêm công cụ: {names}.")
_UPDATE_TOOLS = Text("Update the tools: {names}.", "Cập nhật công cụ: {names}.")
_REPLACE_TOOLS = Text(
    "Replace (with a backup): {names}.", "Thay (có bản sao lưu): {names}."
)
_KEEP_TOOLS = Text("Keep your own: {names}.", "Giữ bản của bạn: {names}.")
