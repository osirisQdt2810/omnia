"""Omnia's one interface language, and the English/Vietnamese pairs every UI string carries.

- ``text``: :class:`Text`, the resolvers (:func:`t`, :func:`tr`, :func:`text_of`,
  :func:`message_of`, :func:`join`), the process-wide current language
  (:func:`language` / :func:`set_language`).
- ``ui_setting``: :class:`UiLanguage`, the synced ``[ui] language`` setting.
- ``help``: :class:`Help`, a setting's ⓘ explanation in titled sections of bullets, and the
  explanation more than one part of Omnia gives, defined once (:data:`LEGACY_FIELD_NOTE`).
- ``shortcuts``: :class:`ShortcutLabel` / :func:`shortcut_label`, a key combination as this
  computer's keyboard writes it (``⇧⌘R`` on macOS).

Callers import from this package. A test that patches something the package calls internally
patches the defining submodule. Pure: no ``aqt``/``anki`` import.
"""

from omnia.core.language.i18n.help import LEGACY_FIELD_NOTE, Help
from omnia.core.language.i18n.shortcuts import ShortcutLabel, shortcut_label
from omnia.core.language.i18n.text import (
    DEFAULT_LANGUAGE,
    LANGUAGE_CODES,
    LANGUAGES,
    Text,
    join,
    language,
    message_of,
    set_language,
    t,
    text_of,
    tr,
)
from omnia.core.language.i18n.ui_setting import UiLanguage

__all__ = [
    "DEFAULT_LANGUAGE",
    "LANGUAGES",
    "LANGUAGE_CODES",
    "LEGACY_FIELD_NOTE",
    "Help",
    "ShortcutLabel",
    "Text",
    "UiLanguage",
    "join",
    "language",
    "message_of",
    "set_language",
    "shortcut_label",
    "t",
    "text_of",
    "tr",
]
