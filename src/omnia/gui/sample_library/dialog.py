"""The "Samples & study guides" dialog: list the samples, install one, read its guide.

Qt glue only. Every decision — a sample's status, what an install would change, which tools
need the user's say, what to record afterwards — is made by
:class:`~omnia.plugins.sample_library.services.library.SampleLibrary` and its collaborators,
which test headless; this module asks the questions and shows the answers.

Native widgets rather than a webview, like the other per-plugin dialogs: they follow Anki's
light/dark palette with no theme code, and the guide is rendered by ``QTextBrowser``'s own
Markdown support (Qt 5.14+) — no renderer of our own, and nothing in it can run script.

Beside the guide, the Note type features tab (``features_panel``) turns the sample's features on
and off per note type (ADR-040).
"""

from __future__ import annotations

from collections.abc import Callable, Collection
from pathlib import Path
from typing import Any, Optional

from aqt.qt import (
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
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from omnia.core import anki_compat
from omnia.core.i18n import Text, message_of, t, tr
from omnia.core.logging import get_logger
from omnia.gui.guides.view import GuideView
from omnia.gui.guides.windows import GuideWindows
from omnia.gui.sample_library.feature_settings import FeatureSettings
from omnia.gui.sample_library.features_panel import SampleFeaturesPanel
from omnia.gui.widgets import hint_label, localize_buttons
from omnia.plugins.sample_library.domain.catalog import Sample, SampleCatalog
from omnia.plugins.sample_library.domain.note_type import NoteTypeNames
from omnia.plugins.sample_library.features import FeatureDeclarations, SampleFeature
from omnia.plugins.sample_library.services.installer import (
    InstallError,
    InstallMode,
    InstallPlan,
    SampleInstaller,
)
from omnia.plugins.sample_library.services.ledger import ConfigSections, SampleStatus
from omnia.plugins.sample_library.services.library import SampleLibrary
from omnia.plugins.sample_library.services.tools import (
    ToolAction,
    ToolChange,
    UserToolFolder,
)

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


class SampleLibraryDialog(QDialog):
    """Lists the samples, installs or updates one, and shows its study guide."""

    def __init__(
        self,
        repo: ConfigSections,
        parent: Optional[QWidget] = None,
        *,
        catalog: Optional[SampleCatalog] = None,
        tools_dir: Optional[Path] = None,
        on_features_changed: Optional[Callable[[], None]] = None,
    ) -> None:
        """Build the dialog.

        Args:
            repo: The config repository (the install record and Word Mastery's roles go
                through it).
            parent: The Qt parent.
            catalog: The samples to offer; defaults to the shipped ``samples/`` folder.
            tools_dir: The user tools folder; defaults to ``user_files/tools``.
            on_features_changed: Called after anything that changes where a sample feature
                runs: its settings saved, or a sample installed or recorded (a feature may be
                on for the note type it brought). The library restarts its features then.
        """
        super().__init__(parent)
        self._on_features_changed = on_features_changed or (lambda: None)
        if tools_dir is None:
            from omnia import addon_user_files_dir

            tools_dir = addon_user_files_dir() / "tools"
        self._repo = repo
        self._catalog = catalog or SampleCatalog(SampleCatalog.default_root())
        self._library = SampleLibrary.build(
            repo, self._catalog, UserToolFolder(tools_dir)
        )
        #: The features' guides, opened from their Details buttons.
        self._guides = GuideWindows(repo, on_language=self.relanguage)
        self.setMinimumSize(980, 680)
        self._build()
        self._retranslate()
        self._refresh()

    # --- layout ---------------------------------------------------------------------------
    def _build(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 12)
        layout.setSpacing(10)
        self._intro = hint_label(self, "")
        layout.addWidget(self._intro)

        splitter = QSplitter(Qt.Orientation.Horizontal, self)
        splitter.addWidget(self._build_list())
        splitter.addWidget(self._build_detail())
        splitter.setStretchFactor(0, 0)
        splitter.setStretchFactor(1, 1)
        splitter.setSizes([280, 700])
        layout.addWidget(splitter, 1)

        self._buttons = localize_buttons(
            QDialogButtonBox(QDialogButtonBox.StandardButton.Close, self)
        )
        self._buttons.rejected.connect(self.reject)
        layout.addWidget(self._buttons)

    def _build_list(self) -> QWidget:
        pane = QWidget(self)
        column = QVBoxLayout(pane)
        column.setContentsMargins(0, 0, 0, 0)
        self._list = QListWidget(pane)
        self._list.setSpacing(3)
        self._list.currentItemChanged.connect(lambda *_: self._show_current())
        column.addWidget(self._list, 1)
        self._show_hidden = QCheckBox(pane)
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
        self._install = QPushButton(pane)
        self._install.clicked.connect(lambda: self._on_install(update=False))
        self._update = QPushButton(pane)
        self._update.clicked.connect(lambda: self._on_install(update=True))
        self._tools_button = QPushButton(pane)
        self._tools_button.clicked.connect(self._on_install_tools)
        self._mark = QPushButton(pane)
        self._mark.clicked.connect(self._on_mark_installed)
        heading.addWidget(self._tools_button)
        heading.addWidget(self._mark)
        heading.addWidget(self._install)
        heading.addWidget(self._update)
        column.addLayout(heading)

        self._summary = QLabel(pane)
        self._summary.setWordWrap(True)
        column.addWidget(self._summary)

        self._tabs = QTabWidget(pane)
        self._guide = GuideView(self._tabs, on_language=self._on_language)
        self._tabs.addTab(self._guide, "")
        self._tabs.addTab(QWidget(), "")
        column.addWidget(self._tabs, 1)
        return pane

    def _retranslate(self) -> None:
        """The dialog's own words, in Omnia's current language."""
        self.setWindowTitle(
            t("Omnia · Samples & study guides", "Omnia · Mẫu & hướng dẫn học")
        )
        self._intro.setText(
            t(
                "Ready-made note types with their Smart Notes setup and a study guide. "
                "Installing never deletes a field, a card type or a note.",
                "Các note type làm sẵn, kèm thiết lập Smart Notes và một hướng dẫn học. "
                "Cài đặt không bao giờ xóa field, loại thẻ hay note nào.",
            )
        )
        self._show_hidden.setText(t("Show hidden samples", "Hiện mẫu ẩn"))
        self._show_hidden.setToolTip(
            t(
                "Samples still being prepared. Their guides can be read; most cannot be "
                "installed yet.",
                "Các mẫu đang được chuẩn bị. Đọc được hướng dẫn của chúng; phần lớn chưa "
                "cài được.",
            )
        )
        self._tabs.setTabText(0, t("Study guide", "Hướng dẫn học"))
        self._tabs.setTabText(1, t("Note type features", "Tính năng của note type"))
        self._install.setText(t("Install", "Cài"))
        self._update.setText(t("Update", "Cập nhật"))
        self._tools_button.setText(t("Install tools", "Cài công cụ"))
        # "Tools" opens a sentence below: the sample's tools, not Anki's Tools menu.
        self._tools_button.setToolTip(
            t(  # i18n: keep
                "Copy this sample's tools to this computer. Tools are files and do not sync; "
                "your collection already has the note type, so nothing in it changes.",
                "Chép công cụ của mẫu này vào máy tính này. Công cụ là file và không đồng "
                "bộ; bộ sưu tập của bạn đã có note type, nên không có gì trong đó thay đổi.",
            )
        )
        self._mark.setText(t("Mark as installed", "Đánh dấu đã cài"))
        self._mark.setToolTip(
            t(
                "Your note type already is this sample: record it as installed, so the "
                "library tells you about future updates. Nothing in your collection changes.",
                "Note type của bạn chính là mẫu này: ghi nhận là đã cài, để thư viện báo cho "
                "bạn các bản cập nhật sau này. Không có gì trong bộ sưu tập thay đổi.",
            )
        )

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
            item = QListWidgetItem(f"{sample.title}\n{tr(status.label)}")
            item.setData(Qt.ItemDataRole.UserRole, sample.id)
            item.setToolTip(
                "\n\n".join(
                    text
                    for text in (sample.manifest.summary, tr(status.explanation))
                    if text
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
            self._title.setText(t("No samples", "Không có mẫu nào"))
            self._summary.setText(
                t(
                    "No samples were found. Reinstall Omnia if this persists.",
                    "Không tìm thấy mẫu nào. Nếu vẫn vậy, hãy cài lại Omnia.",
                )
            )
            for widget in (self._badge, self._version, self._install, self._update):
                widget.setVisible(False)
            self._tools_button.setVisible(False)
            self._mark.setVisible(False)
            self._guide.clear()
            self._show_features(None)
            return
        status = self._status(sample, self._note_type_names())
        self._title.setText(sample.title)
        self._badge.setText(tr(status.label))
        self._badge.setToolTip(tr(status.explanation))
        self._badge.setStyleSheet(_badge_css(status))
        self._version.setText(
            t(
                "version {version}",
                "phiên bản {version}",
                version=sample.manifest.version,
            )
        )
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
            tip = t(
                "Already in your collection — press Install tools for this computer.",
                "Đã có trong bộ sưu tập của bạn — bấm Cài công cụ cho máy tính này.",
            )
        elif self._update.isEnabled():
            tip = t(
                "Bring “{name}” up to this version's card templates, styling and Smart "
                "Notes rules. Fields and notes are kept.",
                "Đưa card template, giao diện và quy tắc Smart Notes của “{name}” lên "
                "phiên bản này. Field và note được giữ nguyên.",
                name=self._update_target(sample),
            )
        else:
            tip = t("Install the sample first.", "Hãy cài mẫu trước.")
        self._update.setToolTip(tip)
        self._show_guide(sample)
        self._show_features(sample)

    def _show_guide(self, sample: Sample) -> None:
        """The guide in the chosen language, or in English when the sample lacks that one."""
        recommended = sample.manifest.recommended_markdown()
        self._guide.show_texts(
            sample.guides,
            self._library.guide_language,
            base_dir=sample.directory,
            suffix=("\n\n" + recommended) if recommended else "",
        )

    def _show_features(self, sample: Optional[Sample]) -> None:
        """Redraw the Note type features tab for ``sample`` from what is stored now."""
        current = self._tabs.currentIndex()
        label = self._tabs.tabText(1)
        self._tabs.removeTab(1)
        self._tabs.insertTab(1, self._features_panel(sample), label)
        self._tabs.setCurrentIndex(current)

    def _features_panel(self, sample: Optional[Sample]) -> QWidget:
        names = self._note_type_names()
        offered = FeatureDeclarations.offered(sample) if sample is not None else []
        # Decoration like the list: a section that cannot be read must not stop the guide.
        try:
            declarations = FeatureDeclarations(self._catalog, self._repo, names)
            settings = [
                FeatureSettings(feature, declarations, self._repo)
                for feature, _decl in offered
            ]
        except Exception:
            logger.exception("sample_library: could not read the sample features")
            return hint_label(
                self,
                t(
                    "The note type features could not be read — see the Omnia log.",
                    "Không đọc được tính năng của note type — xem log của Omnia.",
                ),
            )
        return SampleFeaturesPanel(
            settings,
            note_types=names,
            fields_of=_note_type_fields,
            on_guide=self._open_feature_guide,
            on_saved=self._features_saved,
        )

    def _open_feature_guide(self, feature: type[SampleFeature]) -> None:
        self._guides.show(feature, self)

    def _features_saved(self) -> None:
        """A feature's settings were written: restart the features, and redraw the tab."""
        from aqt.utils import tooltip

        self._features_changed()
        tooltip(t("Saved", "Đã lưu"), parent=self)
        self._show_features(self._current())

    def _on_language(self, language: str) -> None:
        """Switch Omnia to ``language`` (this switch mirrors the settings header's)."""
        try:
            self._library.choose_guide_language(language)
        # The choice is a convenience: a config write that fails must not stop the reading.
        except Exception:
            logger.exception(
                "sample_library: could not remember the interface language"
            )
        self.relanguage()

    def relanguage(self) -> None:
        """Redraw the dialog and the guide in Omnia's current language."""
        self._guide.relanguage()
        self._retranslate()
        localize_buttons(self._buttons)
        self._refresh()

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
            showWarning(message_of(exc), parent=self)
            return

        actions = self._library.tool_plan(sample)
        replace = self._choose_conflicts(self._library.conflicts(actions))
        if replace is None:
            return
        text = "\n".join([*plan.describe(), *_tool_lines(actions, replace)])
        if not askUser(
            t("{plan}\n\nGo ahead?", "{plan}\n\nTiếp tục?", plan=text),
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
            showWarning(
                t(
                    "The sample could not be recorded:\n\n{error}",
                    "Không ghi nhận được mẫu:\n\n{error}",
                    error=exc,
                ),
                parent=self,
            )
            return
        self._features_changed()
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
            showWarning(
                t(
                    "The tools could not be installed:\n\n{error}",
                    "Không cài được công cụ:\n\n{error}",
                    error=exc,
                ),
                parent=self,
            )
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

    def _choose_conflicts(self, conflicts: list[str]) -> Optional[set[str]]:
        """Ask about tools the user changed: the set to replace, or None to cancel."""
        if not conflicts:
            return set()
        box = QMessageBox(self)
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
                t(
                    "The note type “{name}” is installed, but finishing the install "
                    "failed:\n\n{error}",
                    "Note type “{name}” đã được cài, nhưng bước hoàn tất bị lỗi:\n\n{error}",
                    name=plan.target_name,
                    error=exc,
                ),
                parent=self,
            )
            self._refresh(sample.id)
            return
        self._features_changed()
        showInfo("\n".join(report.lines()), parent=self, title=sample.title)
        self._refresh(sample.id)

    def _features_changed(self) -> None:
        """Let the library restart its sample features; a failure there is only logged."""
        # Broad at the UI boundary: the restart runs plugin code, and the install itself is
        # done and recorded whatever it raises.
        try:
            self._on_features_changed()
        except Exception:
            logger.exception("sample_library: restarting the sample features failed")

    def _failed(self, exc: Exception) -> None:
        from aqt.utils import showWarning

        logger.warning("sample_library: install failed: %s", exc)
        showWarning(
            t(
                "The sample was not installed:\n\n{error}",
                "Mẫu chưa được cài:\n\n{error}",
                error=exc,
            ),
            parent=self,
        )
        self._refresh()


def _note_type_fields(name: str) -> list[str]:
    """``name``'s field names, or none when the collection cannot be read."""
    try:
        return anki_compat.note_type_field_names(name)
    # Decoration: a picker that offers nothing still keeps the stored name (marked).
    except Exception:
        logger.exception("sample_library: could not read the fields of %r", name)
        return []


def _badge_css(status: SampleStatus) -> str:
    r, g, b = _BADGE_RGB[status]
    return (
        f"color: rgb({r}, {g}, {b}); background: rgba({r}, {g}, {b}, 40); "
        "border-radius: 9px; padding: 2px 9px; font-weight: 600;"
    )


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
