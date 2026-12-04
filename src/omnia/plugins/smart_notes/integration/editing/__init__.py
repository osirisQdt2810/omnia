"""Smart Notes where a note is edited: the editor's ✨ button and a field's right-click menu.

* :mod:`.editor` — the ✨ button that generates the open note's fields;
* :mod:`.field_menu` — a field's right-click menu: generate this field, or with a custom prompt.
"""

from __future__ import annotations

from omnia.plugins.smart_notes.integration.editing.editor import (
    add_generate_button,
    set_button_enabled,
)
from omnia.plugins.smart_notes.integration.editing.field_menu import (
    build_field_menu,
    single_field_config,
)

__all__ = [
    "add_generate_button",
    "build_field_menu",
    "set_button_enabled",
    "single_field_config",
]
