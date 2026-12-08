"""Memory Stages' explanations: a page per setting, in EN and VI; its terms are the shared glossary's.

``book`` renders them (:class:`HelpBook`); ``en`` and ``vi`` hold the words, one module per
language. Pure: no ``aqt``/``anki``.
"""

from omnia.gui.reviewing.word_mastery.help.book import (
    FORMATS_TERM,
    HELP_PAGE,
    SETTING_SCHEME,
    TERMS_TAB,
    HelpBook,
    HelpText,
    SettingHelp,
)

__all__ = [
    "FORMATS_TERM",
    "HELP_PAGE",
    "SETTING_SCHEME",
    "TERMS_TAB",
    "HelpBook",
    "HelpText",
    "SettingHelp",
]
