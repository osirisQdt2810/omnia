"""The page under Phrase Check's settings form: the test panel and the rules on note types.

Drawn in a frame of Phrase Check's own pane, beneath the form that holds its languages, its
Model row and its switches (``PanePages.under_forms``). Two cards, in the look of the AI settings'
test playground:

* **Try a sentence** — a sentence checked the way a clipper checks it (:class:`~.playground.Playground`);
* **Rules on note types** — each note type · source field → dest field, added, edited and
  deleted here (:class:`~.rules_editor.RulesEditor`), run by the Browser's "Fix phrases…".

Its ops: ``check`` (start a check; the answer is pushed), ``model`` (the model a check uses
now), ``fields`` (a note type's fields), ``save_rule``, ``delete_rule`` and ``rules`` (the list as
stored, after the window's Undo).

Imports no ``aqt`` at load: the document is string building, and the collection is read through
:mod:`omnia.core.system.anki_compat`, lazily.
"""

from __future__ import annotations

import json
from collections.abc import Callable, Mapping
from typing import Any, Optional

from omnia.core.components.logs import get_logger
from omnia.core.intelligence.providers.presets import AIChoice
from omnia.core.system import anki_compat
from omnia.gui.intelligence.phrase_check.playground import Playground
from omnia.gui.intelligence.phrase_check.rules_editor import RulesEditor
from omnia.gui.shell.kit.assets import (
    read_asset,
    script_safe,
    with_i18n,
    with_sender,
    with_tokens,
)
from omnia.gui.shell.kit.embedded import EmbeddedPage, FrameHost, PageOp
from omnia.gui.shell.settings.categories import feature_style

logger = get_logger("phrase_check")


class CollectionNoteTypes:
    """The collection's note types and their fields; nothing read is fatal (logged, empty)."""

    @staticmethod
    def note_types() -> list[str]:
        """Every note type's name (none when the collection cannot be read)."""
        try:
            return list(anki_compat.note_type_names())
        except Exception:
            logger.exception("phrase_check: could not read note type names")
            return []

    @staticmethod
    def fields(name: str) -> list[str]:
        """``name``'s fields (none for a note type the collection lacks, or cannot read)."""
        try:
            return list(anki_compat.note_type_field_names(name))
        except Exception:
            logger.exception("phrase_check: could not read fields of %r", name)
            return []


class PhraseCheckPage(EmbeddedPage):
    """The test panel and the rules, under Phrase Check's form.

    Args:
        repo: The ``ConfigRepository`` (the rules are read per call and written by a save).
        host: Where the page is drawn: its pushes, the window for background work.
        model: The model a check uses now and Omnia's default (see :class:`~.playground.Playground`).
        before_write: Called with the values a rule save is about to write (the window's Undo).
    """

    def __init__(
        self,
        repo: Any,
        host: FrameHost,
        *,
        model: Callable[[], tuple[AIChoice, Mapping[str, Any]]],
        before_write: Optional[Callable[[Mapping[str, Any]], None]] = None,
    ) -> None:
        self._host = host
        self._rules = RulesEditor(
            repo, CollectionNoteTypes(), before_write=before_write
        )
        self._playground = Playground(host.eval_js, model, parent=host.parent_widget)

    def html(self) -> str:
        """The page, in Omnia's language and Anki's theme."""
        from aqt.theme import theme_manager

        return build_phrase_check_html(
            {**self._rules.payload(), "model": self._playground.model_label()},
            dark=theme_manager.night_mode,
        )

    def ops(self) -> Mapping[str, PageOp]:
        """A check, the model, a note type's fields, and the rules' save, delete and reread."""
        return {
            "check": self._playground.run,
            "model": lambda _data: {"model": self._playground.model_label()},
            "fields": lambda data: {
                "fields": self._rules.fields(str(data.get("note_type", "")))
            },
            "save_rule": self._rules.save,
            "delete_rule": self._rules.delete,
            "rules": lambda _data: self._rules.payload(),
        }

    def shown(self) -> None:
        """Back on screen: a note type may have been added, or the model changed, elsewhere."""
        payload = {**self._rules.payload(), "model": self._playground.model_label()}
        self._host.eval_js(
            "window.phraseCheckPage && window.phraseCheckPage.update("
            f"{json.dumps(payload)});"
        )


def build_phrase_check_html(payload: Mapping[str, Any], *, dark: bool) -> str:
    """The page's document: its shell, sheet and script, with ``payload`` baked in."""
    return read_asset(__file__, "web", "page.html").format(
        theme_class="omnia-dark" if dark else "omnia-light",
        hue=feature_style("phrase_check", "AI").hue,
        css=with_tokens(read_asset(__file__, "web", "page.css")),
        payload=script_safe(json.dumps(payload)),
        js=with_i18n(with_sender(read_asset(__file__, "web", "page.js"))),
    )
