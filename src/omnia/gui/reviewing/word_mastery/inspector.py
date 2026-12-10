"""What Memory Stages' page reads from the collection about a note type, and its setup check.

:class:`NoteTypeInspector` reads the note types, a note type's card templates (and which of them
ask to type the answer) and its fields, offers each template's swap pairs
(:class:`~omnia.plugins.reviewing.word_mastery.stages.swap_choices.SwapChoices`), and runs the
setup check
(:class:`~omnia.plugins.reviewing.word_mastery.stages.setup_checks.SetupChecks`) on what the check needs:
the note type's fronts, a sample of its notes, and which card types Auto Flip grades — read once
per note type. The preview renders a sampled note's card front as the reviewer would
(:meth:`~NoteTypeInspector.fronts`).

Nothing read is fatal: the page around it is decoration of the settings, so a collection that
cannot be read reads as empty (logged), and a check that cannot read finds nothing. ``aqt`` is
only reached through :mod:`omnia.core.system.anki_compat`, called lazily, so the class tests headless
with those calls replaced.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from typing import Any, Optional

from omnia.core.components.logs import get_logger
from omnia.core.system import anki_compat
from omnia.plugins.reviewing.word_mastery.rendering import CardRenderer
from omnia.plugins.reviewing.word_mastery.stages.forms import ShowPlan
from omnia.plugins.reviewing.word_mastery.stages.setup_checks import (
    AutoFlipDecks,
    NoteTypeModel,
    SetupChecks,
    SetupWarning,
    TemplateFront,
)
from omnia.plugins.reviewing.word_mastery.stages.swap_choices import SwapChoices
from omnia.plugins.reviewing.word_mastery.stages.template_spec import NoteTypeSetup

logger = get_logger("word_mastery")

#: How many notes the setup check reads per note type (a random sample).
SAMPLE_SIZE = 300
_AUTO_FLIP = "auto_flip"

# The note type, a sample of its notes, its Auto-Flipped card types, whether Auto Flip turns
# their questions over (not in Semi-auto), and the sampled notes' ids (in the sample's order).
_Loaded = tuple[NoteTypeModel, list[dict[str, str]], frozenset[str], bool, list[int]]


class NoteTypeInspector:
    """Reads the collection for Memory Stages' page, and runs a note type's setup check.

    Args:
        repo: The ``ConfigRepository``, for Auto Flip's switch and deck rows.
        answers_graded: Whether something grades typed and chosen answers now (read at each
            check, so a grader switched on or off while the page is open counts).
    """

    def __init__(
        self, repo: Any, answers_graded: Callable[[], bool] = lambda: True
    ) -> None:
        self._repo = repo
        self._answers_graded = answers_graded
        # Per note type: what the check read, or None when it could not be (read once either way).
        self._cache: dict[str, Optional[_Loaded]] = {}

    @staticmethod
    def note_types() -> list[str]:
        """Every note type in the collection (none when it cannot be read)."""
        try:
            return list(anki_compat.note_type_names())
        except Exception:
            logger.exception("word_mastery: could not read note type names")
            return []

    @staticmethod
    def templates(name: str) -> list[str]:
        """``name``'s card templates, in order (none when it cannot be read)."""
        try:
            return list(anki_compat.note_type_template_names(name))
        except Exception:
            logger.exception("word_mastery: could not read templates of %r", name)
            return []

    @staticmethod
    def typed_templates(name: str) -> list[str]:
        """``name``'s card templates that ask to type the answer."""
        try:
            return list(anki_compat.note_type_typed_template_names(name))
        except Exception:
            logger.exception("word_mastery: could not read templates of %r", name)
            return []

    @staticmethod
    def fields(name: str) -> list[str]:
        """``name``'s fields, in order (none when it cannot be read)."""
        try:
            return list(anki_compat.note_type_field_names(name))
        except Exception:
            logger.exception("word_mastery: could not read the fields of %r", name)
            return []

    def check(self, name: str, setup: NoteTypeSetup) -> list[SetupWarning]:
        """What looks wrong with ``name`` set up as ``setup``.

        Nothing when the note type cannot be read (it is not in this collection, or the read
        failed — that is logged): a check must never stand between the learner and Save.
        """
        if name not in self._cache:
            self._cache[name] = self._read(name)
        loaded = self._cache[name]
        if loaded is None:
            return []
        model, notes, flipped, flips_question, _ids = loaded
        return SetupChecks(
            model,
            setup,
            notes,
            flipped,
            auto_flips_question=flips_question,
            answers_graded=self._answers_graded(),
        ).run()

    def swap_choices(self, name: str) -> dict[str, dict[str, dict[str, list[str]]]]:
        """Per card template, the pairs its swap lists may hold.

        ``{template: {"front": {from: [to, ...]}, "back": {from: [to, ...]}}}``; empty when
        the note type cannot be read.
        """
        if name not in self._cache:
            self._cache[name] = self._read(name)
        loaded = self._cache[name]
        if loaded is None:
            return {}
        model, notes = loaded[0], loaded[1]
        choices = SwapChoices.of(model.fields, notes)
        return {
            front.name: {
                "front": choices.front(front.source),
                "back": choices.back(front.back),
            }
            for front in model.fronts
        }

    def sample_notes(self, name: str) -> list[dict[str, str]]:
        """The sample of ``name``'s notes the check reads (none when it cannot be read)."""
        if name not in self._cache:
            self._cache[name] = self._read(name)
        loaded = self._cache[name]
        return list(loaded[1]) if loaded is not None else []

    def fronts(
        self, name: str, index: int, template: str, plans: Sequence[ShowPlan]
    ) -> list[tuple[str, str]]:
        """Sample note ``index``'s card of ``template``: its front for each of ``plans``.

        Each as ``(question HTML, CSS)``, rendered from the template copy the reviewer would
        draw (:meth:`~omnia.plugins.reviewing.word_mastery.rendering.CardRenderer.front`).
        Empty when the note has no card of that template, or it cannot be rendered (logged).
        """
        if name not in self._cache:
            self._cache[name] = self._read(name)
        loaded = self._cache[name]
        if loaded is None or not 0 <= index < len(loaded[4]):
            return []
        renderer = CardRenderer(lambda _card: None)
        try:
            card = anki_compat.note_template_card(loaded[4][index], template)
            if card is None:
                return []
            return [renderer.front(card, plan) for plan in plans]
        # Broad at this boundary: the preview is decoration; a render that fails costs it alone.
        except Exception:
            logger.exception("word_mastery: could not render a preview of %r", name)
            return []

    def _read(self, name: str) -> Optional[_Loaded]:
        try:
            fields = anki_compat.note_type_field_names(name)
            if not fields:
                return None
            sources = anki_compat.note_type_template_sources(name)
            model = NoteTypeModel(
                name,
                tuple(fields),
                tuple(TemplateFront(n, f, b) for n, f, b in sources),
                is_cloze=anki_compat.note_type_is_cloze(name),
            )
            rows = anki_compat.note_type_field_values(name, fields, limit=SAMPLE_SIZE)
            notes = [values for _nid, values in rows]
            decks = AutoFlipDecks.from_section(
                self._repo.is_enabled(_AUTO_FLIP), self._repo.raw_section(_AUTO_FLIP)
            )
            flipped = decks.templates(anki_compat.note_type_template_deck_ids(name))
        # Broad at this boundary: a check reads the collection and another plugin's config; any
        # failure there must cost the check, never the page.
        except Exception:
            logger.exception(
                "word_mastery: could not read %r for the setup check", name
            )
            return None
        return model, notes, flipped, decks.flips_question, [nid for nid, _v in rows]
