"""The "Samples & study guides" dialog: list the samples, install one, read its guide.

Qt glue only. Every decision — a sample's status, what an install would change, which tools
need the user's say, what to record afterwards — is made by
:class:`~omnia.plugins.sample_library.library.SampleLibrary` and its collaborators, which test
headless; this module asks the questions and shows the answers.

Native widgets rather than a webview, like the other per-plugin dialogs: they follow Anki's
light/dark palette with no theme code, and the guide is rendered by ``QTextBrowser``'s own
Markdown support (Qt 5.14+) — no renderer of our own, and nothing in it can run script.
"""

from __future__ import annotations

from collections.abc import Collection
from pathlib import Path
from typing import Any, Optional

from aqt.qt import (
    QButtonGroup,
    QCheckBox,
    QDialog,
    QDialogButtonBox,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPushButton,
    QSplitter,
    Qt,
    QTextBrowser,
    QVBoxLayout,
    QWidget,
)

from omnia.core import anki_compat
from omnia.core.logging import get_logger
from omnia.gui.widgets import hint_label
from omnia.plugins.sample_library.catalog import Sample, SampleCatalog
from omnia.plugins.sample_library.installer import (
    InstallError,
    InstallMode,
    InstallPlan,
    SampleInstaller,
)
from omnia.plugins.sample_library.ledger import ConfigSections, SampleStatus
from omnia.plugins.sample_library.library import SampleLibrary
from omnia.plugins.sample_library.note_type import NoteTypeNames
from omnia.plugins.sample_library.tools import ToolAction, ToolChange, UserToolFolder

logger = get_logger("sample_library")

#: Badge colour per status, as RGB. Drawn as that colour over a 16% wash of itself, which reads
#: on both of Anki's themes without a theme check.
_BADGE_RGB: dict[SampleStatus, tuple[int, int, int]] = {
    SampleStatus.INSTALLED: (16, 185, 129),
    SampleStatus.OUTDATED: (245, 158, 11),
    SampleStatus.TOOLS_MISSING: (244, 63, 94),
    SampleStatus.NOT_INSTALLED: (91, 110, 245),
    SampleStatus.IN_COLLECTION: (20, 184, 166),
    SampleStatus.NAME_TAKEN: (139, 92, 246),
    SampleStatus.COMING_SOON: (148, 163, 184),
}

#: The guide languages the switch offers: ``(code, button label, tooltip)``.
_LANGUAGES = (("en", "EN", "English"), ("vi", "VI", "Tiếng Việt (Vietnamese)"))


class SampleLibraryDialog(QDialog):
    """Lists the samples, installs or updates one, and shows its study guide."""

    def __init__(
        self,
        repo: ConfigSections,
        parent: Optional[QWidget] = None,
        *,
        catalog: Optional[SampleCatalog] = None,
        tools_dir: Optional[Path] = None,
    ) -> None:
        """Build the dialog.

        Args:
            repo: The config repository (the install record and Word Mastery's roles go
                through it).
            parent: The Qt parent.
            catalog: The samples to offer; defaults to the shipped ``samples/`` folder.
            tools_dir: The user tools folder; defaults to ``user_files/tools``.
        """
        super().__init__(parent)
        if tools_dir is None:
            from omnia import addon_user_files_dir

            tools_dir = addon_user_files_dir() / "tools"
        self._library = SampleLibrary.build(
            repo,
            catalog or SampleCatalog(SampleCatalog.default_root()),
            UserToolFolder(tools_dir),
        )
        self.setWindowTitle("Omnia · Samples & study guides")
        self.setMinimumSize(980, 680)
        self._build()
        self._refresh()

    # --- layout ---------------------------------------------------------------------------
    def _build(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 12)
        layout.setSpacing(10)
        layout.addWidget(
            hint_label(
                self,
                "Ready-made note types with their Smart Notes setup and a study guide. "
                "Installing never deletes a field, a card type or a note.",
            )
        )

        splitter = QSplitter(Qt.Orientation.Horizontal, self)
        splitter.addWidget(self._build_list())
        splitter.addWidget(self._build_detail())
        splitter.setStretchFactor(0, 0)
        splitter.setStretchFactor(1, 1)
        splitter.setSizes([280, 700])
        layout.addWidget(splitter, 1)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close, self)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _build_list(self) -> QWidget:
        pane = QWidget(self)
        column = QVBoxLayout(pane)
        column.setContentsMargins(0, 0, 0, 0)
        self._list = QListWidget(pane)
        self._list.setSpacing(3)
        self._list.currentItemChanged.connect(lambda *_: self._show_current())
        column.addWidget(self._list, 1)
        self._show_hidden = QCheckBox("Show hidden samples", pane)
        self._show_hidden.setToolTip(
            "Samples still being prepared. Their guides can be read; most cannot be "
            "installed yet."
        )
        self._show_hidden.toggled.connect(lambda _on: self._refresh())
        column.addWidget(self._show_hidden)
        return pane

    def _build_detail(self) -> QWidget:
        pane = QWidget(self)
        column = QVBoxLayout(pane)
        column.setContentsMargins(8, 0, 0, 0)
        column.setSpacing(8)

        self._title = QLabel(pane)
        font = self._title.font()
        if font.pointSizeF() > 0:
            font.setPointSizeF(font.pointSizeF() * 1.45)
        font.setBold(True)
        self._title.setFont(font)
        self._badge = QLabel(pane)
        self._version = hint_label(self, "")
        heading = QHBoxLayout()
        heading.addWidget(self._title)
        heading.addSpacing(8)
        heading.addWidget(self._badge)
        heading.addWidget(self._version)
        heading.addStretch(1)
        self._install = QPushButton("Install", pane)
        self._install.clicked.connect(lambda: self._on_install(update=False))
        self._update = QPushButton("Update", pane)
        self._update.clicked.connect(lambda: self._on_install(update=True))
        self._tools_button = QPushButton("Install tools", pane)
        self._tools_button.setToolTip(
            "Copy this sample's tools to this computer. Tools are files and do not sync; "
            "your collection already has the note type, so nothing in it changes."
        )
        self._tools_button.clicked.connect(self._on_install_tools)
        self._mark = QPushButton("Mark as installed", pane)
        self._mark.setToolTip(
            "Your note type already is this sample: record it as installed, so the library "
            "tells you about future updates. Nothing in your collection changes."
        )
        self._mark.clicked.connect(self._on_mark_installed)
        heading.addWidget(self._tools_button)
        heading.addWidget(self._mark)
        heading.addWidget(self._install)
        heading.addWidget(self._update)
        column.addLayout(heading)

        self._summary = QLabel(pane)
        self._summary.setWordWrap(True)
        column.addWidget(self._summary)

        switch = QHBoxLayout()
        switch.addStretch(1)
        switch.addWidget(hint_label(self, "Guide language:"))
        self._languages = QButtonGroup(pane)
        self._languages.setExclusive(True)
        self._language_buttons: dict[str, QPushButton] = {}
        for code, label, tip in _LANGUAGES:
            button = QPushButton(label, pane)
            button.setCheckable(True)
            button.setToolTip(tip)
            button.clicked.connect(lambda _on, c=code: self._on_language(c))
            self._languages.addButton(button)
            self._language_buttons[code] = button
            switch.addWidget(button)
        column.addLayout(switch)

        self._guide = QTextBrowser(pane)
        self._guide.setOpenExternalLinks(True)
        column.addWidget(self._guide, 1)
        return pane

    # --- state ----------------------------------------------------------------------------
    def _refresh(self, select: str = "") -> None:
        """Rebuild the list (keeping the selection) and the detail pane."""
        select = select or self._current_id()
        names = self._note_type_names()
        self._list.blockSignals(True)
        self._list.clear()
        samples = self._library.samples(include_hidden=self._show_hidden.isChecked())
        for sample in samples:
            status = self._status(sample, names)
            item = QListWidgetItem(f"{sample.title}\n{status.value}")
            item.setData(Qt.ItemDataRole.UserRole, sample.id)
            item.setToolTip(
                "\n\n".join(
                    t for t in (sample.manifest.summary, status.explanation) if t
                )
            )
            self._list.addItem(item)
        self._list.blockSignals(False)
        row = next(
            (i for i, s in enumerate(samples) if s.id == select), 0 if samples else -1
        )
        if row >= 0:
            self._list.setCurrentRow(row)
        self._show_current()

    def _show_current(self) -> None:
        sample = self._current()
        if sample is None:
            self._title.setText("No samples")
            self._summary.setText(
                "No samples were found. Reinstall Omnia if this persists."
            )
            for widget in (self._badge, self._version, self._install, self._update):
                widget.setVisible(False)
            self._tools_button.setVisible(False)
            self._mark.setVisible(False)
            for button in self._language_buttons.values():
                button.setVisible(False)
            self._guide.clear()
            return
        status = self._status(sample, self._note_type_names())
        self._title.setText(sample.title)
        self._badge.setText(status.value)
        self._badge.setToolTip(status.explanation)
        self._badge.setStyleSheet(_badge_css(status))
        self._version.setText(f"version {sample.manifest.version}")
        self._summary.setText(sample.manifest.summary)
        for widget in (self._badge, self._version, self._install, self._update):
            widget.setVisible(True)
        # Shown only where it is the answer: a computer that got the sample by sync.
        self._tools_button.setVisible(status is SampleStatus.TOOLS_MISSING)
        self._mark.setVisible(status is SampleStatus.IN_COLLECTION)
        # The collection already has it there: installing again would rewrite a synced note
        # type for nothing, so only the tools are offered.
        synced_here = status is SampleStatus.TOOLS_MISSING
        self._install.setEnabled(
            status is not SampleStatus.COMING_SOON and not synced_here
        )
        self._update.setEnabled(
            status
            in (
                SampleStatus.INSTALLED,
                SampleStatus.OUTDATED,
                SampleStatus.IN_COLLECTION,
            )
        )
        if synced_here:
            tip = "Already in your collection — press Install tools for this computer."
        elif self._update.isEnabled():
            tip = (
                f"Bring “{self._update_target(sample)}” up to this version's card "
                "templates, styling and Smart Notes rules. Fields and notes are kept."
            )
        else:
            tip = "Install the sample first."
        self._update.setToolTip(tip)
        self._show_guide(sample)

    def _show_guide(self, sample: Sample) -> None:
        """The guide in the chosen language, or in English when the sample lacks that one."""
        chosen = self._library.guide_language
        shown = chosen if chosen in sample.languages else "en"
        for code, button in self._language_buttons.items():
            button.setVisible(True)
            button.setEnabled(code in sample.languages)
            button.setChecked(code == shown)
        recommended = sample.manifest.recommended_markdown()
        self._guide.setMarkdown(
            sample.guide_in(shown) + ("\n\n" + recommended if recommended else "")
        )

    def _on_language(self, language: str) -> None:
        """Show the guide in ``language`` and remember the choice for next time."""
        sample = self._current()
        try:
            self._library.choose_guide_language(language)
        # The choice is a convenience: a config write that fails must not stop the reading.
        except Exception:
            logger.exception("sample_library: could not remember the guide language")
        if sample is not None:
            self._show_guide(sample)

    def _current_id(self) -> str:
        item = self._list.currentItem()
        return str(item.data(Qt.ItemDataRole.UserRole)) if item is not None else ""

    def _current(self) -> Optional[Sample]:
        sample_id = self._current_id()
        return next(
            (
                s
                for s in self._library.samples(include_hidden=True)
                if s.id == sample_id
            ),
            None,
        )

    def _status(self, sample: Sample, names: list[str]) -> SampleStatus:
        """The sample's status, looking inside a same-name note type to recognise it."""
        return self._library.status(sample, names, self._same_name(sample, names))

    @staticmethod
    def _same_name(sample: Sample, names: list[str]) -> Optional[NoteTypeNames]:
        """The fields and card types of the note type called like the sample, if any."""
        if sample.note_type is None or sample.note_type.name not in names:
            return None
        name = sample.note_type.name
        try:
            return NoteTypeNames(
                fields=tuple(anki_compat.note_type_field_names(name)),
                templates=tuple(anki_compat.note_type_template_names(name)),
            )
        # Decoration like the list itself: unreadable reads as "not the sample".
        except Exception:
            logger.exception("sample_library: could not read the note type %r", name)
            return None

    def _update_target(self, sample: Sample) -> str:
        """The note type Update rewrites: the one installed, else the sample's own name."""
        installed = self._library.installed_as(sample)
        if installed:
            return installed
        return sample.note_type.name if sample.note_type else sample.title

    @staticmethod
    def _note_type_names() -> list[str]:
        try:
            return anki_compat.note_type_names()
        # The list is decoration around the install; a collection that cannot be read must
        # not stop the guides from opening.
        except Exception:
            logger.exception("sample_library: could not read the note types")
            return []

    # --- install --------------------------------------------------------------------------
    def _on_install(self, *, update: bool) -> None:
        from aqt.utils import askUser, showWarning

        sample = self._current()
        col = anki_compat.main_window().col
        if sample is None or col is None:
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
            showWarning(str(exc), parent=self)
            return

        actions = self._library.tool_plan(sample)
        replace = self._choose_conflicts(self._library.conflicts(actions))
        if replace is None:
            return
        text = "\n".join([*plan.describe(), *_tool_lines(actions, replace)])
        if not askUser(
            f"{text}\n\nGo ahead?",
            parent=self,
            title=sample.title,
            defaultno=not plan.confirm_by_default,
        ):
            return
        self._run(installer, sample, plan, actions, replace)

    def _on_mark_installed(self) -> None:
        """Record a sample the collection already holds as installed; change nothing in it."""
        from aqt.utils import showWarning

        sample = self._current()
        if sample is None:
            return
        try:
            self._library.mark_installed(sample)
        # Broad at the UI boundary, as in _finish: what a failed config write raises depends
        # on the storage backend.
        except Exception as exc:
            logger.exception("sample_library: marking %r installed failed", sample.id)
            showWarning(f"The sample could not be recorded:\n\n{exc}", parent=self)
            return
        self._refresh(sample.id)

    def _on_install_tools(self) -> None:
        """Copy the tools only: for a computer whose collection got the sample by sync."""
        from aqt.utils import showInfo, showWarning

        sample = self._current()
        if sample is None:
            return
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
            showWarning(f"The tools could not be installed:\n\n{exc}", parent=self)
            return
        showInfo("\n".join(report.lines()), parent=self, title=sample.title)
        self._refresh(sample.id)

    def _choose_mode(
        self, installer: SampleInstaller, col: Any, sample: Sample
    ) -> Optional[InstallMode]:
        """Create when the name is free; otherwise ask: update, copy, or cancel."""
        modes = installer.modes(col)
        if modes == (InstallMode.CREATE,):
            return InstallMode.CREATE
        name = sample.note_type.name if sample.note_type else sample.title
        box = QMessageBox(self)
        box.setIcon(QMessageBox.Icon.Question)
        box.setWindowTitle(sample.title)
        box.setText(f"This collection already has a note type called “{name}”.")
        box.setInformativeText(
            "Nothing is deleted either way. Updating rewrites its card templates and styling "
            "and adds any fields it is missing; a copy leaves it exactly as it is."
        )
        update = box.addButton(
            "Update templates && CSS (keep fields; add missing fields)",
            QMessageBox.ButtonRole.AcceptRole,
        )
        copy = box.addButton(
            f"Install as a copy ({name}{SampleInstaller.COPY_SUFFIX})",
            QMessageBox.ButtonRole.AcceptRole,
        )
        box.addButton(QMessageBox.StandardButton.Cancel)
        box.exec()
        clicked = box.clickedButton()
        if clicked is update:
            return InstallMode.UPDATE
        if clicked is copy:
            return InstallMode.COPY
        return None

    def _choose_conflicts(self, conflicts: list[str]) -> Optional[set[str]]:
        """Ask about tools the user changed: the set to replace, or None to cancel."""
        if not conflicts:
            return set()
        box = QMessageBox(self)
        box.setIcon(QMessageBox.Icon.Warning)
        box.setWindowTitle("Your tools differ from the sample's")
        box.setText(
            "These tools in your tools folder are not the sample's version — you changed "
            "them, or wrote your own with the same name:\n\n• " + "\n• ".join(conflicts)
        )
        box.setInformativeText(
            "Replace them with the sample's (yours are kept beside them as .bak files), or "
            "keep yours?"
        )
        replace = box.addButton(
            "Replace (keep a backup)", QMessageBox.ButtonRole.AcceptRole
        )
        keep = box.addButton("Keep mine", QMessageBox.ButtonRole.AcceptRole)
        box.addButton(QMessageBox.StandardButton.Cancel)
        box.exec()
        clicked = box.clickedButton()
        if clicked is replace:
            return set(conflicts)
        if clicked is keep:
            return set()
        return None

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

        op = CollectionOp(parent=self, op=lambda col: installer.apply(col, plan))
        op = op.success(lambda _changes: self._finish(sample, plan, actions, replace))
        op = op.failure(self._failed)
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
                f"The note type “{plan.target_name}” is installed, but finishing the "
                f"install failed:\n\n{exc}",
                parent=self,
            )
            self._refresh(sample.id)
            return
        showInfo("\n".join(report.lines()), parent=self, title=sample.title)
        self._refresh(sample.id)

    def _failed(self, exc: Exception) -> None:
        from aqt.utils import showWarning

        logger.warning("sample_library: install failed: %s", exc)
        showWarning(f"The sample was not installed:\n\n{exc}", parent=self)
        self._refresh()


def _badge_css(status: SampleStatus) -> str:
    r, g, b = _BADGE_RGB[status]
    return (
        f"color: rgb({r}, {g}, {b}); background: rgba({r}, {g}, {b}, 40); "
        "border-radius: 9px; padding: 2px 9px; font-weight: 600;"
    )


def _tool_lines(actions: list[ToolAction], replace: Collection[str]) -> list[str]:
    """The tools part of the confirmation, one line per kind of change."""
    groups: dict[str, list[str]] = {}
    for action in actions:
        if action.change is ToolChange.NEW:
            groups.setdefault("Add the tools", []).append(action.slug)
        elif action.change is ToolChange.UPDATE:
            groups.setdefault("Update the tools", []).append(action.slug)
        elif action.change is ToolChange.CONFLICT and action.slug in replace:
            groups.setdefault("Replace (with a backup)", []).append(action.slug)
        elif action.change is ToolChange.CONFLICT:
            groups.setdefault("Keep your own", []).append(action.slug)
    return [f"{label}: {', '.join(slugs)}." for label, slugs in groups.items()]
