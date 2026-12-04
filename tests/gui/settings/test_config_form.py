"""Tests for the generic plugin config form's widget building.

``config_form`` imports many ``aqt.qt`` symbols at module top (real Qt isn't available
headless), so we extend conftest's ``aqt.qt`` stub with the names it binds. QComboBox needs
real behaviour for the choice-preselect test; QPushButton/QColor/QColorDialog need enough for
the ``_ColorButton`` picker. What is exercised is :class:`ConfigFieldEditor` — the field ->
control mapping and the value read back off it — which needs no QDialog at all.
"""

from __future__ import annotations

import sys
import types
from enum import Enum

from omnia.core import i18n
from omnia.core.config.schema import schema_from_model
from omnia.core.i18n import Text
from omnia.core.plugin import ConfigField
from omnia.plugins.display_interval.config import DisplayIntervalSettings

# --- extend the aqt.qt stub with the symbols config_form imports --------------------
_qt = sys.modules["aqt.qt"]


class _FakeComboBox:
    """Mimics QComboBox: the first item added is current until setCurrentIndex; items carry data."""

    def __init__(self) -> None:
        self._entries: list[tuple[str, object]] = []
        self._index = -1

    @property
    def _items(self) -> list[str]:
        return [text for text, _data in self._entries]

    def addItem(self, text, data=None) -> None:
        self._entries.append((text, data))
        if self._index < 0:
            self._index = 0

    def setCurrentIndex(self, index) -> None:
        self._index = index

    def currentText(self) -> str:
        return self._entries[self._index][0] if self._index >= 0 else ""

    def currentData(self):
        return self._entries[self._index][1] if self._index >= 0 else None


class _FakeSpin:
    """Mimics QSpinBox: records the range so the ``0``-bound test can read it back."""

    def __init__(self) -> None:
        self._min = None
        self._max = None
        self._value = None

    def setRange(self, lo, hi) -> None:
        self._min = lo
        self._max = hi

    def setValue(self, v) -> None:
        self._value = v

    def value(self):
        return self._value


class _FakeDoubleSpin(_FakeSpin):
    """Mimics QDoubleSpinBox (distinct class); adds the float-only setters config_form calls."""

    def setDecimals(self, n) -> None:
        pass

    def setSingleStep(self, s) -> None:
        pass


class _FakeButton:
    """Minimal QPushButton stand-in so ``_ColorButton`` can be built headless."""

    def __init__(self, parent=None) -> None:
        self._text = ""
        self._style = ""
        self.clicked = types.SimpleNamespace(connect=lambda *_a, **_k: None)

    def setText(self, text) -> None:
        self._text = text

    def setStyleSheet(self, style) -> None:
        self._style = style

    def setToolTip(self, text) -> None:
        pass


class _FakeColor:
    """Minimal QColor stand-in: constructed from a hex string; RGB channels for luminance."""

    def __init__(self, value="") -> None:
        self._value = value

    def red(self) -> int:
        return 0

    def green(self) -> int:
        return 0

    def blue(self) -> int:
        return 0

    def name(self) -> str:
        return self._value

    def isValid(self) -> bool:
        return True


class _FakeColorDialog:
    """Minimal QColorDialog stand-in (never actually opened in the headless test)."""

    @staticmethod
    def getColor(initial=None, parent=None):
        return initial


# Distinct placeholder classes (not a shared ``object``) for the symbols config_form binds at
# import, so values()' isinstance chain discriminates widget types; only set if unset so this
# never clobbers another test module's richer stub.
for _name in (
    "QCheckBox",
    "QColor",
    "QColorDialog",
    "QDialog",
    "QDialogButtonBox",
    "QDoubleSpinBox",
    "QFont",
    "QFormLayout",
    "QHBoxLayout",
    "QIcon",
    "QLabel",
    "QLineEdit",
    "QPainter",
    "QPixmap",
    "QPoint",
    "QPushButton",
    "QSize",
    "QSpinBox",
    "Qt",
    "QToolButton",
    "QToolTip",
    "QVBoxLayout",
    "QWidget",
):
    if not hasattr(_qt, _name):
        setattr(_qt, _name, type(_name, (), {}))
# Functional stubs the widgets actually exercise (force-set: config_form is the only importer).
_qt.QComboBox = _FakeComboBox
_qt.QPushButton = _FakeButton
_qt.QColor = _FakeColor
_qt.QColorDialog = _FakeColorDialog
_qt.QSpinBox = _FakeSpin
_qt.QDoubleSpinBox = _FakeDoubleSpin

# config_form binds these names, and builds ``_ColorButton`` on QPushButton, when it is first
# imported. A test module collected earlier may have imported it against the generic stubs
# (the Note Maintenance panel does), so it is imported afresh here against the fakes above.
sys.modules.pop("omnia.gui.settings.config_form", None)
from omnia.gui.settings.config_form import ConfigFieldEditor, _ColorButton  # noqa: E402


class _Color(Enum):
    """A plain (non-str) Enum, as pydantic v1 hands back without use_enum_values."""

    RED = "red"
    GREEN = "green"
    BLUE = "blue"


_CHOICE_FIELD = ConfigField(
    key="color",
    label="Color",
    kind="choice",
    default="red",
    choices=("red", "green", "blue"),
)

_COLOR_FIELD = ConfigField(
    key="text_color",
    label="Text color",
    kind="color",
    default="#c62828",
)


class TestChoiceWidgetPreselect:
    """L10: an Enum-backed choice value must preselect, not silently reset to index 0."""

    def test_enum_member_preselects_its_value(self):
        widget = ConfigFieldEditor(_CHOICE_FIELD, _Color.GREEN).widget
        assert widget.currentText() == "green"

    def test_string_non_first_value_preselects(self):
        widget = ConfigFieldEditor(_CHOICE_FIELD, "blue").widget
        assert widget.currentText() == "blue"

    def test_unknown_value_is_preserved(self):
        # An out-of-range stored value must be kept (appended as its own option) and selected,
        # not silently coerced to index 0 — otherwise OK would overwrite the user's real value.
        widget = ConfigFieldEditor(_CHOICE_FIELD, "purple").widget
        assert widget.currentText() == "purple"
        assert "purple" in widget._items


class TestChoiceLabels:
    """A choice reads as its declared words; the stored value is what comes back."""

    _FIELD = ConfigField(
        key="mode",
        label="Mode",
        kind="choice",
        default="semi_auto",
        choices=("auto", "semi_auto"),
        choice_labels={"semi_auto": Text("Semi-auto", "Bán tự động")},
    )

    def test_the_label_is_shown_and_the_value_saved(self):
        editor = ConfigFieldEditor(self._FIELD, "semi_auto")

        assert editor.widget.currentText() == "Semi-auto"
        assert editor.widget._items == ["auto", "Semi-auto"]
        assert editor.value() == "semi_auto"

    def test_the_label_follows_the_language(self):
        i18n.set_language("vi")

        editor = ConfigFieldEditor(self._FIELD, "semi_auto")

        assert editor.widget.currentText() == "Bán tự động"
        assert editor.value() == "semi_auto"


class TestNumericBounds:
    """A legit ``0`` bound must be honored, not treated as unset (``is None``, not truthiness)."""

    def test_int_zero_maximum_is_honored(self):
        field = ConfigField(
            key="offset", label="Offset", kind="int", default=0, minimum=-10, maximum=0
        )
        widget = ConfigFieldEditor(field, -3).widget
        assert widget._min == -10
        assert widget._max == 0

    def test_int_unset_maximum_uses_default(self):
        field = ConfigField(key="n", label="N", kind="int", default=0)
        widget = ConfigFieldEditor(field, 5).widget
        assert widget._min == 0
        assert widget._max == 1_000_000

    def test_float_zero_maximum_is_honored(self):
        field = ConfigField(
            key="ratio",
            label="Ratio",
            kind="float",
            default=0.0,
            minimum=-1.0,
            maximum=0.0,
        )
        widget = ConfigFieldEditor(field, -0.5).widget
        assert widget._min == -1.0
        assert widget._max == 0.0


class TestColorWidget:
    """A ``color`` field renders a picker button that round-trips its hex through the editor."""

    def test_the_editor_preselects_the_default_hex(self):
        widget = ConfigFieldEditor(_COLOR_FIELD, "#c62828").widget
        assert isinstance(widget, _ColorButton)
        assert widget.hex() == "#c62828"

    def test_color_field_derived_from_model(self):
        color = self._color_field()
        assert color.kind == "color"
        assert color.default == "#c62828"

    def test_value_returns_selected_hex(self):
        # Build the field list from the real model so the color kind flows end-to-end, then
        # read a picked colour back; the pick is simulated by setting the hex directly.
        color = self._color_field()
        editor = ConfigFieldEditor(color, color.default)
        editor.widget._hex = "#00ff00"  # a pick, without opening a real QColorDialog

        assert editor.value() == "#00ff00"

    @staticmethod
    def _color_field() -> ConfigField:
        fields = schema_from_model(DisplayIntervalSettings)
        return next(field for field in fields if field.key == "text_color")
