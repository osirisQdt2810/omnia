"""Bespoke settings dialog for Word Lookup: pick note types, then their fields.

The generic settings form can render flat values, but this plugin's useful settings are
**per note type** — which fields to search in, and which to show — which is a mapping the flat
form cannot express. So the plugin declares this dialog instead.

Shape: the searchable note types down the left (search for one to add it), and for whichever
one is highlighted, two
field lists on the right — *Search in* and *Show* — each with an **Auto** button. Auto is what
makes a 35-field note type usable: it ticks the sensible default (the headword field for search;
the first ``max_fields`` for display) so nobody has to reason about 35 checkboxes.

Leaving a list empty is meaningful and is spelled out in the UI: empty *Search in* searches every
field of that note type, empty *Show* falls back to the automatic pick.
"""

from __future__ import annotations

import html
from typing import Any, Optional

from aqt.qt import (  # type: ignore[attr-defined]
    QCheckBox,
    QDialog,
    QDialogButtonBox,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QSpinBox,
    Qt,
    QVBoxLayout,
    QWidget,
)

from omnia.core.components import services
from omnia.core.components.logs import get_logger
from omnia.core.language.i18n import t
from omnia.core.system import anki_compat
from omnia.gui.shell.kit.note_type_picker import NoteTypePicker
from omnia.gui.shell.kit.widgets import (
    hint_with_details,
    localize_buttons,
    rich_tooltip,
)
from omnia.plugins.general.word_lookup.config import (
    LookupProfile,
    WordLookupSettings,
    store_profile,
)
from omnia.plugins.general.word_lookup.server import PORT_CAPABILITY, PortControl

logger = get_logger("word_lookup")


def _port_control() -> Optional[PortControl]:
    """The running service's port, as Word Lookup publishes it (None when it does not run)."""
    control = services.lookup(PORT_CAPABILITY)
    return control if isinstance(control, PortControl) else None


_PLUGIN_ID = "word_lookup"
# Field-name hints used ONLY to pre-tick Auto for the search list. Not a hard rule: the user can
# tick anything, and a note type matching none falls back to the note type's first field.
_HEADWORD_HINTS = ("word", "front", "term", "expression", "vocab", "headword", "kanji")


class WordLookupSettingsDialog(QDialog):
    """Pick searchable note types and, per note type, the fields to search and to show."""

    def __init__(
        self,
        repo: Any,
        parent: Optional[QWidget] = None,
        *,
        client: str,
        client_name: str = "",
    ) -> None:
        """Build the dialog from one client's saved lookup profile.

        Args:
            repo: The ``ConfigRepository`` (read on open, written on accept).
            parent: Parent widget.
            client: Which clipper this profile belongs to (``"web_clipper"`` /
                ``"desktop_clipper"``). Each one searches and shows what suits it, so a browser
                panel a few centimetres wide and a desktop panel with room for a note switcher
                need not agree.
            client_name: The clipper's display name, for the window title.
        """
        super().__init__(parent)
        self._repo = repo
        self._client = client.strip()
        who = client_name or t("every clipper", "mọi clipper")
        self.setWindowTitle(f"Word Lookup — {who}")
        self.resize(760, 520)

        # Kept for the save: rebuilding this client's entry from what the form renders would
        # drop the settings it does not (``hidden_fields``, anything a newer Omnia added), so
        # ``store_profile`` seeds the entry from what this client is served today.
        self._settings = repo.feature_settings(_PLUGIN_ID) or WordLookupSettings()
        settings = self._settings
        profile = settings.profile_for(self._client)
        self._search_fields: dict[str, list[str]] = {
            k: list(v) for k, v in dict(profile.search_fields).items()
        }
        self._display_fields: dict[str, list[str]] = {
            k: list(v) for k, v in dict(profile.display_fields).items()
        }
        self._current: str = ""

        root = QVBoxLayout(self)
        root.addWidget(
            hint_with_details(
                self,
                t(
                    "What the desktop clipper's magnifier searches.",
                    "Kính lúp của desktop clipper tìm trong những gì.",
                ),
                t(
                    "Double-clicking a word anywhere on your screen opens a lookup panel. "
                    "This decides which notes it searches and what it shows.\n\n"
                    "Add the note types to include, then select one to choose which of its "
                    "fields are searched and previewed.",
                    "Nhấp đúp vào một từ ở bất kỳ đâu trên màn hình sẽ mở khung tra cứu. Phần "
                    "này quyết định nó tìm trong note nào và hiện những gì.\n\n"
                    "Thêm các note type cần tìm, rồi chọn một note type để chọn field nào "
                    "được tìm và được xem trước.",
                ),
            )
        )

        columns = QHBoxLayout()
        columns.addWidget(self._note_type_column(profile), 1)
        columns.addWidget(
            self._field_column(
                t("Search in", "Tìm trong"),
                (
                    t(
                        "Whole-word match; empty = every field.",
                        "Khớp nguyên từ; trống = mọi field.",
                    ),
                    t(
                        "The word must appear as a WHOLE WORD: 'port' finds 'port of call', "
                        "not 'important'.\n\n"
                        "Leave every field unticked to search them all, where a substring is "
                        "allowed too.\n\n"
                        "Case never matters (PORT = Port = port).",
                        "Từ phải xuất hiện NGUYÊN VẸN: 'port' tìm thấy 'port of call', không "
                        "thấy 'important'.\n\n"
                        "Không chọn field nào để tìm trong tất cả, khi đó khớp một phần từ "
                        "cũng được.\n\n"
                        "Không phân biệt hoa thường (PORT = Port = port).",
                    ),
                ),
                on_auto=self._auto_search,
                attr="_search_list",
            ),
            1,
        )
        columns.addWidget(
            self._field_column(
                t("Preview", "Xem trước"),
                (
                    t(
                        "Shown in this order; empty = automatic.",
                        "Hiện theo thứ tự này; trống = tự động.",
                    ),
                    t(
                        "These fields appear in the lookup panel, in the order ticked "
                        "here.\n\n"
                        "Leave them all unticked and the panel picks for you: the first N "
                        "non-empty fields, where N is 'Auto-show fields' below.",
                        "Các field này hiện trong khung tra cứu, theo thứ tự bạn chọn ở "
                        "đây.\n\n"
                        "Không chọn field nào thì khung tự chọn giúp bạn: N field đầu tiên "
                        "không trống, với N là 'Số field tự hiện' bên dưới.",
                    ),
                ),
                on_auto=self._auto_display,
                attr="_display_list",
            ),
            1,
        )
        root.addLayout(columns, 1)

        self._word_forms = QCheckBox(
            t("Also match other forms", "Khớp cả các dạng khác của từ")
        )
        self._word_forms.setChecked(bool(profile.match_word_forms))
        self._word_forms.setToolTip(
            rich_tooltip(
                t(
                    "Double-clicking an inflected word still finds the card filed under its "
                    "base form.\n\nloved → love, studies → study, ran → run.",
                    "Nhấp đúp vào một từ đã chia vẫn tìm thấy thẻ được lưu theo dạng gốc của "
                    "nó.\n\nloved → love, studies → study, ran → run.",
                )
            )
        )
        root.addWidget(self._word_forms)

        self._max_results = self._spin(1, 25, int(profile.max_results))
        self._max_fields = self._spin(1, 30, int(profile.max_fields))
        self._port = self._spin(1024, 65535, int(settings.port))
        numbers = QHBoxLayout()
        numbers.addWidget(QLabel(t("Max results", "Số kết quả tối đa")))
        numbers.addWidget(self._max_results)
        numbers.addSpacing(16)
        numbers.addWidget(QLabel(t("Auto-show fields", "Số field tự hiện")))
        numbers.addWidget(self._max_fields)
        numbers.addSpacing(16)
        numbers.addWidget(QLabel(t("Service port", "Cổng dịch vụ")))
        numbers.addWidget(self._port)
        numbers.addStretch(1)
        root.addLayout(numbers)
        # A port another program holds is said here, beside the box that changes it.
        self._port_note = QLabel("")
        self._port_note.setWordWrap(True)
        self._port_note.hide()
        root.addWidget(self._port_note)
        control = _port_control()
        if control is not None and not control.serving:
            self._say_port_taken(control.port)

        buttons = localize_buttons(
            QDialogButtonBox(
                QDialogButtonBox.StandardButton.Save
                | QDialogButtonBox.StandardButton.Cancel
            )
        )
        buttons.accepted.connect(self._save)
        buttons.rejected.connect(self.reject)
        root.addWidget(buttons)

        chosen = self._note_types.chosen()
        if chosen:
            self._note_types.select(chosen[0])

    # -- construction helpers -------------------------------------------------------------

    @staticmethod
    def _spin(low: int, high: int, value: int) -> QSpinBox:
        spin = QSpinBox()
        spin.setRange(low, high)
        spin.setValue(value)
        return spin

    def _note_type_column(self, profile: LookupProfile) -> QWidget:
        holder = QWidget()
        layout = QVBoxLayout(holder)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(QLabel(f"<b>{html.escape(t('Note types', 'Note type'))}</b>"))

        collection = self._all_note_types()
        self._note_types = NoteTypePicker(
            collection, self._chosen_on_open(collection, profile.note_types)
        )
        self._note_types.currentChanged.connect(self._on_note_type_changed)
        layout.addWidget(self._note_types, 1)
        layout.addWidget(
            hint_with_details(
                self,
                t(
                    "None added = whole collection.",
                    "Không thêm gì = cả bộ sưu tập.",
                ),
                t(
                    "Add the note types the magnifier should look in. With none added it "
                    "searches every note in the collection.\n\n"
                    "Select one in the list to choose which of that note type's fields are "
                    "searched and shown.",
                    "Thêm các note type mà kính lúp cần tìm. Không thêm note type nào thì nó "
                    "tìm mọi note trong bộ sưu tập.\n\n"
                    "Chọn một note type trong danh sách để chọn field nào của nó được tìm và "
                    "được hiện.",
                ),
            )
        )
        return holder

    @staticmethod
    def _chosen_on_open(collection: list[str], stored: list[str]) -> list[str]:
        """The profile's note types as the list starts: collection spelling, then the missing.

        A stored name is matched case-insensitively and written back in the collection's
        spelling, as the tick-list did. One the collection lacks is kept (and marked by the
        picker) rather than silently dropped from the next save.
        """
        wanted = {name.strip().lower() for name in stored}
        present = {name.strip().lower() for name in collection}
        return [name for name in collection if name.strip().lower() in wanted] + [
            name for name in stored if name.strip().lower() not in present
        ]

    def _field_column(
        self, title: str, hint: tuple[str, str], on_auto: Any, attr: str
    ) -> QWidget:
        holder = QWidget()
        layout = QVBoxLayout(holder)
        layout.setContentsMargins(0, 0, 0, 0)
        header = QHBoxLayout()
        header.addWidget(QLabel(f"<b>{html.escape(title)}</b>"))
        header.addStretch(1)
        auto = QPushButton(t("Auto", "Tự động"))
        auto.setToolTip(
            t(
                "Tick the sensible default for this note type.",
                "Chọn mặc định hợp lý cho note type này.",
            )
        )
        auto.clicked.connect(on_auto)
        header.addWidget(auto)
        layout.addLayout(header)
        listing = QListWidget()
        layout.addWidget(listing, 1)
        layout.addWidget(hint_with_details(self, hint[0], hint[1]))
        setattr(
            self, attr, listing
        )  # explicit, so renaming a column can't rewire the lists
        return holder

    @staticmethod
    def _all_note_types() -> list[str]:
        """Every note type name in the collection (empty on any failure — never crash setup)."""
        try:
            return list(anki_compat.note_type_names())
        except Exception:
            logger.exception("word_lookup: could not read note type names")
            return []

    @staticmethod
    def _fields_of(note_type: str) -> list[str]:
        try:
            return list(anki_compat.note_type_field_names(note_type))
        except Exception:
            logger.exception("word_lookup: could not read fields of %r", note_type)
            return []

    # -- per-note-type field editing ------------------------------------------------------

    def _on_note_type_changed(self, current: Optional[str]) -> None:
        """Persist the outgoing note type's ticks, then load the incoming one's."""
        self._remember(self._current)
        self._current = current or ""
        self._load_fields(self._current)

    def _remember(self, note_type: str) -> None:
        """Copy the two field lists back into the in-memory maps for ``note_type``.

        Skipped for a note type the collection lacks: its lists show no fields, and copying
        those back would erase the field choices stored for it.
        """
        if not note_type or not self._fields_of(note_type):
            return
        self._search_fields[note_type] = self._checked(self._search_list)
        self._display_fields[note_type] = self._checked(self._display_list)

    def _load_fields(self, note_type: str) -> None:
        fields = self._fields_of(note_type) if note_type else []
        self._fill(self._search_list, fields, self._search_fields.get(note_type, []))
        self._fill(self._display_list, fields, self._display_fields.get(note_type, []))

    @staticmethod
    def _fill(listing: QListWidget, fields: list[str], checked: list[str]) -> None:
        """Show ``fields`` as checkboxes, ticking those in ``checked`` (case-insensitive)."""
        listing.clear()
        wanted = {name.strip().lower() for name in checked}
        for name in fields:
            item = QListWidgetItem(name)
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(
                Qt.CheckState.Checked
                if name.strip().lower() in wanted
                else Qt.CheckState.Unchecked
            )
            listing.addItem(item)

    @staticmethod
    def _checked(listing: QListWidget) -> list[str]:
        """The ticked field names, in list order."""
        return [
            listing.item(row).text()
            for row in range(listing.count())
            if listing.item(row).checkState() == Qt.CheckState.Checked
        ]

    def _auto_search(self) -> None:
        """Tick the field most likely to hold the headword (falls back to the first field)."""
        fields = self._fields_of(self._current)
        if not fields:
            return
        picked = [
            name
            for name in fields
            if any(hint in name.strip().lower() for hint in _HEADWORD_HINTS)
        ]
        self._fill(self._search_list, fields, picked or fields[:1])

    def _auto_display(self) -> None:
        """Tick the first ``Auto-show fields`` fields — the automatic pick, made explicit."""
        fields = self._fields_of(self._current)
        if fields:
            self._fill(self._display_list, fields, fields[: self._max_fields.value()])

    # -- persistence ----------------------------------------------------------------------

    def _say_port_taken(self, port: int) -> None:
        self._port_note.setText(
            t(
                "Port {port} is in use by another program: pick another Service port, then "
                "Save.",
                "Cổng {port} đang bị một chương trình khác dùng: hãy chọn Cổng dịch vụ khác, "
                "rồi bấm Lưu.",
                port=port,
            )
        )
        self._port_note.show()

    def _move_port(self) -> bool:
        """Serve on the port typed before it is saved; False (said, kept open) when taken.

        The running service moves at once, so the new port works without restarting Anki;
        it is only written once it is known to be free.
        """
        control = _port_control()
        port = self._port.value()
        if control is None or (control.serving and control.port == port):
            return True
        if control.serve_on(port):
            return True
        self._say_port_taken(port)
        return False

    def _save(self) -> None:
        """Write every setting back into the plugin's config section and close."""
        if not self._move_port():
            return
        self._remember(self._current)  # the visible note type has unsaved ticks
        note_types = self._note_types.chosen()
        # Drop empty entries so the config stays a record of real choices only.
        search = {k: v for k, v in self._search_fields.items() if v}
        display = {k: v for k, v in self._display_fields.items() if v}
        profile = {
            "note_types": note_types,
            "search_fields": search,
            "display_fields": display,
            "match_word_forms": self._word_forms.isChecked(),
            "max_results": self._max_results.value(),
            "max_fields": self._max_fields.value(),
        }
        try:
            # Building the section is inside the try with the write: a hand-edited `clients`
            # that is not a mapping makes it raise, and an exception leaving a Qt slot reaches
            # stderr — which Anki turns into an error dialog, with this one still open behind
            # it and no way out but to lose the edits.
            section = store_profile(
                self._repo.raw_section(_PLUGIN_ID),
                self._client,
                profile,
                port=self._port.value(),
                settings=self._settings,
            )
            self._repo.update_section(_PLUGIN_ID, section)
        except Exception:
            logger.exception("word_lookup: could not save settings")
        self.accept()
