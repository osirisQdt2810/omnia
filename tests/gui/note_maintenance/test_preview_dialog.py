"""Tests for the note-maintenance preview dialog's non-Qt parts (real Qt isn't available headless).

The module binds its ``aqt.qt`` symbols at module top, so the stub below supplies the names it
imports — which also makes importing it a smoke test. What is actually asserted is the pieces
with logic in them: the diff palette, which turns ``diff.py``'s semantic ``<del>``/``<ins>``
marks into the inline styles Qt's rich text engine understands, and the tree's relayout.
"""

from __future__ import annotations

import enum
import sys
import types
from typing import Any

from tests.gui.aqt_stubs import install_gui_stubs

# Every Qt name the panel and its shared controls import, whichever test file runs first: the
# panel's list below grew one name at a time and still missed QSizePolicy when run on its own.
install_gui_stubs()
_qt = sys.modules["aqt.qt"]
for _name in (
    "QAbstractItemView",
    "QApplication",
    "QCheckBox",
    "QColor",
    "QColorDialog",
    "QComboBox",
    "QCompleter",
    "QDialog",
    "QDialogButtonBox",
    "QDoubleSpinBox",
    "QFont",
    "QFormLayout",
    "QHBoxLayout",
    "QHeaderView",
    "QIcon",
    "QLabel",
    "QLineEdit",
    "QListWidget",
    "QListWidgetItem",
    "QPainter",
    "QPalette",
    "QPixmap",
    "QPoint",
    "QPushButton",
    "QSize",
    "QSpinBox",
    "QStackedWidget",
    "QStyle",
    "QStyledItemDelegate",
    "QStyleOptionViewItem",
    "Qt",
    "QTableWidget",
    "QTableWidgetItem",
    "QTextDocument",
    "QToolButton",
    "QToolTip",
    "QTreeWidget",
    "QTreeWidgetItem",
    "QVBoxLayout",
    "QWidget",
):
    if not hasattr(_qt, _name):
        setattr(_qt, _name, type(_name, (), {}))
# A signal is declared at class level with arguments, which a bare stub class cannot take.
if "pyqtSignal" not in vars(_qt):
    _qt.pyqtSignal = lambda *_types: None


class _CheckState(enum.Enum):
    """``Qt.CheckState``: what the preview's ticks are compared against."""

    Unchecked = 0
    PartiallyChecked = 1
    Checked = 2


# Additive on whichever ``Qt`` stub is registered (the preview binds THAT object at import).
if not hasattr(_qt.Qt, "CheckState"):
    _qt.Qt.CheckState = _CheckState

# Reuse the registered stub if another gui test installed one first — mutating a copy that
# ISN'T in sys.modules would leave the module under test reading a different theme_manager.
_theme = sys.modules.setdefault("aqt.theme", types.ModuleType("aqt.theme"))
if not hasattr(_theme, "theme_manager"):
    _theme.theme_manager = types.SimpleNamespace(night_mode=False)

import aqt  # noqa: E402  (the conftest stub package)

aqt.theme = _theme

from omnia.gui.note_maintenance.preview_dialog import (  # noqa: E402
    _DIFF_COLUMN,
    _DiffPalette,
    _PreviewTree,
)


class TestDiffPalette:
    def test_marks_become_styled_spans(self):
        palette = _DiffPalette(removed="R", added="A")

        assert (
            palette.rich("keep <del>gone</del>") == 'keep <span style="R">gone</span>'
        )
        assert palette.rich("keep <ins>new</ins>") == 'keep <span style="A">new</span>'

    def test_escaped_field_markup_is_left_alone(self):
        # diff.py escapes the field's own markup, so nothing in the text can be mistaken for
        # a diff mark and re-styled.
        palette = _DiffPalette(removed="R", added="A")

        assert palette.rich("&lt;b&gt;bold&lt;/b&gt;") == "&lt;b&gt;bold&lt;/b&gt;"

    def test_the_palette_follows_the_active_theme(self, monkeypatch):
        monkeypatch.setattr(_theme.theme_manager, "night_mode", False)
        day = _DiffPalette.current()
        monkeypatch.setattr(_theme.theme_manager, "night_mode", True)
        night = _DiffPalette.current()

        assert day != night
        assert "line-through" in day.removed and "line-through" in night.removed

    def test_a_cell_carries_both_lines_styled(self):
        palette = _DiffPalette(removed="R", added="A")

        cell = palette.cell("old <del>word</del>", "old <ins>text</ins>")

        assert cell == (
            '<div>− old <span style="R">word</span></div>'
            '<div>+ old <span style="A">text</span></div>'
        )


class TestPreviewTreeRelayout:
    """A column drag must cost ONE relayout, not one per pixel (every row is re-measured)."""

    def _tree(self, scheduled: list) -> Any:
        # __new__: the tree is a QTreeWidget, which needs a real Qt. Only the debounce state
        # the two methods touch is filled in.
        tree = _PreviewTree.__new__(_PreviewTree)
        tree._relayout_pending = False
        tree.doItemsLayout = lambda: scheduled.append("laid out")
        return tree

    def test_a_burst_of_resizes_schedules_one_pass(self, monkeypatch):
        timers: list = []
        monkeypatch.setattr(
            _qt.QTimer, "singleShot", lambda _ms, _ctx, fn: timers.append(fn)
        )
        done: list = []
        tree = self._tree(done)

        for _ in range(50):
            tree._on_section_resized(_DIFF_COLUMN, 0, 0)

        assert len(timers) == 1
        timers[0]()  # the drag settles
        assert done == ["laid out"]

    def test_a_later_drag_schedules_again(self, monkeypatch):
        timers: list = []
        monkeypatch.setattr(
            _qt.QTimer, "singleShot", lambda _ms, _ctx, fn: timers.append(fn)
        )
        tree = self._tree([])

        tree._on_section_resized(_DIFF_COLUMN, 0, 0)
        timers[0]()
        tree._on_section_resized(_DIFF_COLUMN, 0, 0)

        assert len(timers) == 2

    def test_the_label_column_never_schedules(self, monkeypatch):
        timers: list = []
        monkeypatch.setattr(
            _qt.QTimer, "singleShot", lambda _ms, _ctx, fn: timers.append(fn)
        )

        self._tree([])._on_section_resized(0, 0, 0)

        assert timers == []
