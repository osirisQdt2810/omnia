"""Tests for the generic plugin config form's widget building.

``config_form`` imports many ``aqt.qt`` symbols at module top (real Qt isn't available
headless), so the :func:`config_form` fixture imports it against fakes of the widgets it
builds. QComboBox needs real behaviour for the choice-preselect test; QPushButton/QColor/
QColorDialog need enough for the ``_ColorButton`` picker. What is exercised is
:class:`ConfigFieldEditor` — the field -> control mapping and the value read back off it —
which needs no QDialog at all.
"""

from __future__ import annotations

import importlib
import sys
import types
from collections.abc import Iterator
from enum import Enum

import pytest

from omnia.core import i18n
from omnia.core.config.schema import schema_from_model
from omnia.core.i18n import Text
from omnia.core.plugin import ConfigField
from omnia.plugins.display_interval.config import DisplayIntervalSettings

_MODULE = "omnia.gui.settings.config_form"
#: Imported by config_form when it first draws a field picker, so bound to the fakes as well.
_COMBOS = "omnia.gui.settings.controls.field_combos"


# --- fakes of the Qt widgets config_form builds -------------------------------------


class _FakeComboBox:
    """Mimics QComboBox: the first item added is current until setCurrentIndex; items carry data."""

    def __init__(self, parent=None) -> None:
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

    def setItemText(self, index, text) -> None:
        self._entries[index] = (text, self._entries[index][1])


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


#: The symbols config_form binds at import that no test exercises. Each gets a distinct
#: placeholder class (not a shared ``object``), so values()' isinstance chain discriminates
#: widget types.
_PLACEHOLDERS = (
    "QCheckBox",
    "QDialog",
    "QDialogButtonBox",
    "QFont",
    "QFormLayout",
    "QHBoxLayout",
    "QHeaderView",
    "QIcon",
    "QLabel",
    "QLineEdit",
    "QPainter",
    "QPixmap",
    "QPoint",
    "QSize",
    "QTableWidget",
    "Qt",
    "QToolButton",
    "QToolTip",
    "QVBoxLayout",
    "QWidget",
)

#: The widgets the tests do exercise, with enough behaviour to be read back.
_FAKES = {
    "QComboBox": _FakeComboBox,
    "QPushButton": _FakeButton,
    "QColor": _FakeColor,
    "QColorDialog": _FakeColorDialog,
    "QSpinBox": _FakeSpin,
    "QDoubleSpinBox": _FakeDoubleSpin,
}


@pytest.fixture(scope="module")
def config_form() -> Iterator[types.ModuleType]:
    """``config_form`` imported afresh against the fakes, then put back as it was.

    It binds its Qt names, and builds ``_ColorButton`` on QPushButton, when it is first
    imported, and a test module collected earlier may already have imported it against the
    generic stubs (the Note Maintenance panel's does). So the fakes go into ``aqt.qt`` and the
    module is imported anew; afterwards both leave again, and the next importer gets the
    module it would have had without these tests. The field pickers' module, which
    config_form imports when it first draws one, is treated the same way.
    """
    import omnia.gui.settings as package
    import omnia.gui.settings.controls as controls

    qt = sys.modules["aqt.qt"]
    with pytest.MonkeyPatch.context() as patch:
        for name in _PLACEHOLDERS:
            # ``vars``: ``hasattr`` would ask a stub's ``__getattr__``, which makes one up.
            if name not in vars(qt):
                patch.setattr(qt, name, type(name, (), {}), raising=False)
        for name, fake in _FAKES.items():
            patch.setattr(qt, name, fake, raising=False)
        # Each records what was there, or that nothing was, and the undo puts it back: the
        # module in ``sys.modules`` and the package attribute an import binds beside it.
        patch.setitem(sys.modules, _MODULE, None)
        patch.setattr(package, "config_form", None, raising=False)
        patch.setitem(sys.modules, _COMBOS, None)
        patch.setattr(controls, "field_combos", None, raising=False)
        del sys.modules[_MODULE], sys.modules[_COMBOS]
        yield importlib.import_module(_MODULE)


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

    def test_enum_member_preselects_its_value(self, config_form):
        widget = config_form.ConfigFieldEditor(_CHOICE_FIELD, _Color.GREEN).widget
        assert widget.currentText() == "green"

    def test_string_non_first_value_preselects(self, config_form):
        widget = config_form.ConfigFieldEditor(_CHOICE_FIELD, "blue").widget
        assert widget.currentText() == "blue"

    def test_unknown_value_is_preserved(self, config_form):
        # An out-of-range stored value must be kept (appended as its own option) and selected,
        # not silently coerced to index 0 — otherwise OK would overwrite the user's real value.
        widget = config_form.ConfigFieldEditor(_CHOICE_FIELD, "purple").widget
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

    def test_the_label_is_shown_and_the_value_saved(self, config_form):
        editor = config_form.ConfigFieldEditor(self._FIELD, "semi_auto")

        assert editor.widget.currentText() == "Semi-auto"
        assert editor.widget._items == ["auto", "Semi-auto"]
        assert editor.value() == "semi_auto"

    def test_the_label_follows_the_language(self, config_form):
        i18n.set_language("vi")

        editor = config_form.ConfigFieldEditor(self._FIELD, "semi_auto")

        assert editor.widget.currentText() == "Bán tự động"
        assert editor.value() == "semi_auto"


class TestNumericBounds:
    """A legit ``0`` bound must be honored, not treated as unset (``is None``, not truthiness)."""

    def test_int_zero_maximum_is_honored(self, config_form):
        field = ConfigField(
            key="offset", label="Offset", kind="int", default=0, minimum=-10, maximum=0
        )
        widget = config_form.ConfigFieldEditor(field, -3).widget
        assert widget._min == -10
        assert widget._max == 0

    def test_int_unset_maximum_uses_default(self, config_form):
        field = ConfigField(key="n", label="N", kind="int", default=0)
        widget = config_form.ConfigFieldEditor(field, 5).widget
        assert widget._min == 0
        assert widget._max == 1_000_000

    def test_float_zero_maximum_is_honored(self, config_form):
        field = ConfigField(
            key="ratio",
            label="Ratio",
            kind="float",
            default=0.0,
            minimum=-1.0,
            maximum=0.0,
        )
        widget = config_form.ConfigFieldEditor(field, -0.5).widget
        assert widget._min == -1.0
        assert widget._max == 0.0


class TestColorWidget:
    """A ``color`` field renders a picker button that round-trips its hex through the editor."""

    def test_the_editor_preselects_the_default_hex(self, config_form):
        widget = config_form.ConfigFieldEditor(_COLOR_FIELD, "#c62828").widget
        assert isinstance(widget, config_form._ColorButton)
        assert widget.hex() == "#c62828"

    def test_color_field_derived_from_model(self):
        color = self._color_field()
        assert color.kind == "color"
        assert color.default == "#c62828"

    def test_value_returns_selected_hex(self, config_form):
        # Build the field list from the real model so the color kind flows end-to-end, then
        # read a picked colour back; the pick is simulated by setting the hex directly.
        color = self._color_field()
        editor = config_form.ConfigFieldEditor(color, color.default)
        editor.widget._hex = "#00ff00"  # a pick, without opening a real QColorDialog

        assert editor.value() == "#00ff00"

    @staticmethod
    def _color_field() -> ConfigField:
        fields = schema_from_model(DisplayIntervalSettings)
        return next(field for field in fields if field.key == "text_color")


class TestFieldPickers:
    """A field option is a dropdown of the note type's fields, and keeps a field it lost."""

    _FIELD = ConfigField(key="field", label="Field", kind="note_field", default="")

    def test_it_offers_the_note_types_fields(self, config_form):
        editor = config_form.ConfigFieldEditor(
            self._FIELD, "Back", fields=["Front", "Back"]
        )

        assert editor.widget._items == ["Front", "Back"]
        assert editor.value() == "Back"

    def test_a_stored_field_the_note_type_lost_is_kept_and_marked(self, config_form):
        editor = config_form.ConfigFieldEditor(self._FIELD, "Gone", fields=["Front"])

        assert editor.widget._items == ["Front", "Gone — not in this note type"]
        assert editor.value() == "Gone"

    def test_relabelling_rewords_the_entries_and_keeps_the_pick(self, config_form):
        from omnia.gui.settings.controls.field_choices import FieldChoices

        editor = config_form.ConfigFieldEditor(self._FIELD, "Gone", fields=["Front"])
        i18n.set_language("vi")

        editor.widget.relabel(FieldChoices(["Front"]))

        assert editor.widget._items == ["Front", "Gone — không có trong note type này"]
        assert editor.value() == "Gone"
