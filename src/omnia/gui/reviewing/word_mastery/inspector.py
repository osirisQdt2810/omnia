"""What Memory Stages' page reads from the collection about a note type, and its setup check.

:class:`NoteTypeInspector` reads the note types, a note type's card templates (and which of them
ask to type the answer) and its fields, offers each template's swap pairs
(:class:`~omnia.plugins.reviewing.word_mastery.stages.swap_choices.SwapChoices`), and runs the
setup check
(:class:`~omnia.plugins.reviewing.word_mastery.stages.setup_checks.SetupChecks`) on what the check
needs: the note type's fronts and a sample of its notes, read once per note type. The check also
renders each swap pair on a few of those notes the way the reviewer would
(:class:`~omnia.plugins.reviewing.word_mastery.stages.render_trial.RenderTrial`), each pair once
while the page lives. It counts each template's open cards (its tab's status,
:meth:`~NoteTypeInspector.open_cards`) and picks the random card the journey preview shows
(:meth:`~NoteTypeInspector.preview_card`).

Nothing read is fatal: the page around it is decoration of the settings, so a collection that
cannot be read reads as empty (logged), and a check that cannot read finds nothing. ``aqt`` is
only reached through :mod:`omnia.core.system.anki_compat`, called lazily, so the class tests headless
with those calls replaced.
"""

from __future__ import annotations

import random
from collections.abc import Callable
from typing import Any, Optional

from omnia.core.components.logs import get_logger
from omnia.core.system import anki_compat
from omnia.plugins.reviewing.word_mastery.rendering import CardRenderer, RenderOutcome
from omnia.plugins.reviewing.word_mastery.stages.plan import ShowPlan
from omnia.plugins.reviewing.word_mastery.stages.render_trial import RenderTrial
from omnia.plugins.reviewing.word_mastery.stages.setup_checks import (
    NoteTypeModel,
    SetupChecks,
    SetupWarning,
    TemplateFront,
)
from omnia.plugins.reviewing.word_mastery.stages.swap_choices import SwapChoices
from omnia.plugins.reviewing.word_mastery.stages.template_spec import (
    NoteTypeSetup,
    TemplateSpec,
)

logger = get_logger("word_mastery")

#: How many notes the setup check reads per note type (a random sample).
SAMPLE_SIZE = 300

# The note type, a sample of its notes, and the sampled notes' ids (in the sample's order).
_Loaded = tuple[NoteTypeModel, list[dict[str, str]], list[int]]


class NoteTypeInspector:
    """Reads the collection for Memory Stages' page, and runs a note type's setup check.

    Args:
        answers_graded: Whether something grades typed and chosen answers now (read at each
            check, so a grader switched on or off while the page is open counts).
    """

    def __init__(self, answers_graded: Callable[[], bool] = lambda: True) -> None:
        self._answers_graded = answers_graded
        # Per note type: what the check read, or None when it could not be (read once either way).
        self._cache: dict[str, Optional[_Loaded]] = {}
        # Each pair's trial render, by what it depends on: tried once while the page lives.
        self._trials: dict[tuple[Any, ...], list[SetupWarning]] = {}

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
        """What looks wrong with ``name`` set up as ``setup``, its pairs' trial renders last.

        Nothing when the note type cannot be read (it is not in this collection, or the read
        failed — that is logged): a check must never stand between the learner and Save.
        """
        loaded = self._loaded(name)
        if loaded is None:
            return []
        model, notes, ids = loaded
        found = SetupChecks(
            model, setup, notes, answers_graded=self._answers_graded()
        ).run()
        sample = list(zip(ids, notes, strict=True))
        for spec in setup.templates.values():
            if spec.swaps and model.front(spec.name) is not None:
                found += self._trial(name, spec, sample, found)
        return found

    def swap_choices(self, name: str) -> dict[str, dict[str, dict[str, list[str]]]]:
        """Per card template, the pairs its swap lists may hold.

        ``{template: {"front": {from: [to, ...]}, "back": {from: [to, ...]}}}``; empty when
        the note type cannot be read.
        """
        loaded = self._loaded(name)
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
        loaded = self._loaded(name)
        return list(loaded[1]) if loaded is not None else []

    def sample_rows(self, name: str) -> list[tuple[int, dict[str, str]]]:
        """The same sample with each note's id: ``(note id, fields)``."""
        loaded = self._loaded(name)
        return (
            list(zip(loaded[2], loaded[1], strict=True)) if loaded is not None else []
        )

    @staticmethod
    def open_cards(name: str) -> dict[str, tuple[int, int]]:
        """Per card template of ``name``: how many of its cards are open now, of how many.

        A card is open when it is not suspended: a locked card is one Memory Stages
        suspended (a card the learner suspended is not open either). Empty when the note type
        cannot be read.
        """
        try:
            counts: dict[str, tuple[int, int]] = {}
            for template, search in NoteTypeInspector._searches(name).items():
                total = len(anki_compat.find_card_ids(search))
                closed = len(anki_compat.find_card_ids(f"{search} is:suspended"))
                counts[template] = (total - closed, total)
            return counts
        except Exception:
            logger.exception("word_mastery: could not count the cards of %r", name)
            return {}

    @staticmethod
    def preview_card(name: str, template: str, avoid: int = 0) -> Optional[Any]:
        """A random card of ``template`` among ``name``'s notes, or None when it has none.

        Another card than ``avoid`` (the one the preview showed last) whenever there is one.
        """
        try:
            search = NoteTypeInspector._searches(name).get(template)
            if search is None:
                return None
            ids = anki_compat.find_card_ids(search)
            choices = [cid for cid in ids if cid != avoid] or ids
            return anki_compat.get_card(random.choice(choices)) if choices else None
        except Exception:
            logger.exception(
                "word_mastery: could not pick a card of %r to preview", name
            )
            return None

    @staticmethod
    def _searches(name: str) -> dict[str, str]:
        """Per card template of ``name``, the search finding its cards (empty: no such type).

        A template is found by its number, never its name: ``card:1`` means the first template
        even when another one is named "1". A cloze note type has one template, and every
        card of the note type is its card (``card:N`` would be cloze number N).
        """
        mid = anki_compat.note_type_id(name)
        if mid is None:
            return {}
        templates = anki_compat.note_type_template_names(name)
        if anki_compat.note_type_is_cloze(name):
            return {template: f"mid:{mid}" for template in templates[:1]}
        return {
            template: f"mid:{mid} card:{number}"
            for number, template in enumerate(templates, start=1)
        }

    def _trial(
        self,
        name: str,
        spec: TemplateSpec,
        sample: list[tuple[int, dict[str, str]]],
        found: list[SetupWarning],
    ) -> list[SetupWarning]:
        """``spec``'s pairs rendered on the sample, once per setup of them.

        A note's answer the field check already says cannot be found (``mask_unmatched``) is
        not said again for the same pair.
        """
        key = (
            name,
            spec.name,
            spec.answer_field,
            spec.swap_mask,
            spec.front_swaps,
            spec.back_audio_swaps,
        )
        if key not in self._trials:
            self._trials[key] = RenderTrial(self._render_for(spec.name)).run(
                spec, sample
            )
        said = {
            (w.code, dict(w.params).get("template"), dict(w.params).get("field"))
            for w in found
        }
        return [
            w
            for w in self._trials[key]
            if not (
                w.code == "front_unmasked"
                and ("mask_unmatched", spec.name, dict(w.params).get("field")) in said
            )
        ]

    @staticmethod
    def _render_for(
        template: str,
    ) -> Callable[[int, ShowPlan], Optional[RenderOutcome]]:
        """Renders a note's card of ``template`` from the reviewer's template copy."""
        renderer = CardRenderer(lambda _card: None)

        def render(nid: int, plan: ShowPlan) -> Optional[RenderOutcome]:
            try:
                card = anki_compat.note_template_card(nid, template)
            # Broad at this boundary: a note that cannot be read is not tried.
            except Exception:
                logger.exception("word_mastery: could not read note %s to try", nid)
                return None
            return renderer.copy(card, plan) if card is not None else None

        return render

    def _loaded(self, name: str) -> Optional[_Loaded]:
        if name not in self._cache:
            self._cache[name] = self._read(name)
        return self._cache[name]

    @staticmethod
    def _read(name: str) -> Optional[_Loaded]:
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
        # Broad at this boundary: a check reads the collection; any failure there must cost
        # the check, never the page.
        except Exception:
            logger.exception(
                "word_mastery: could not read %r for the setup check", name
            )
            return None
        return model, [values for _nid, values in rows], [nid for nid, _v in rows]
