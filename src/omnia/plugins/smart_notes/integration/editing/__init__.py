"""Smart Notes where notes are edited: the editor's ✨ button, a field's menu, the Browser's.

* :mod:`.editor` — the ✨ button that generates the open note's fields;
* :mod:`.field_menu` — a field's right-click menu: generate this field, or with a custom prompt;
* :mod:`.browser_menu` — the Browser's "generate" action, the notes under a sidebar node, and
  letting go of the Browser's open note before a batch writes.
"""

from __future__ import annotations

from omnia.plugins.smart_notes.integration.editing.browser_menu import (
    GEN_LABEL,
    GEN_TIP,
    branded_gen_action,
    release_browser_editor,
    sidebar_note_ids,
)
from omnia.plugins.smart_notes.integration.editing.editor import (
    add_generate_button,
    set_button_enabled,
)
from omnia.plugins.smart_notes.integration.editing.field_menu import (
    build_field_menu,
    single_field_config,
)

__all__ = [
    "GEN_LABEL",
    "GEN_TIP",
    "add_generate_button",
    "branded_gen_action",
    "build_field_menu",
    "release_browser_editor",
    "set_button_enabled",
    "sidebar_note_ids",
    "single_field_config",
]
