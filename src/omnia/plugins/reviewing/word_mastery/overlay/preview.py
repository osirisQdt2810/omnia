"""The settings page's preview: one card drawn as reviewing draws it, asked by a forced plan.

The settings page's journey preview shows a card of the learner's in a card view of its own (a
webview set up as Anki's previewer sets up its own: ``anki_compat.card_webview``), which renders
it exactly as reviewing does: its CSS, its script, its audio, both sides. While it shows that
card, :class:`PreviewSession` applies a FORCED plan to it, the one the journey decided for this
step (its form, its swap pairs, its hint):

* the reviewer's renderer (:class:`~..rendering.renderer.CardRenderer`) rewrites that card, and
  that card only, from its template copy: the chosen pair swapped in, the answer hidden, the
  typing box added (drawn as a box to type in, since a preview drops Anki's own);
* the answer panel (:class:`~.builder.OverlayBuilder`) is drawn on its front: the choice's four
  options or the cue's hint with its box. A pick only shows right or wrong; nothing is sent to
  be published or graded, and turning over (:data:`FLIP_MESSAGE`) is the card view's to do.

The card is never answered, so nothing is reviewed, logged or scheduled, and the stored template
is never written. The plan ends with :meth:`PreviewSession.end`. Anki is reached only through
:mod:`omnia.core.system.anki_compat`.
"""

from __future__ import annotations

import html
import json
import re
from dataclasses import replace
from typing import Any, Optional

from omnia.core.language.i18n import tr
from omnia.core.language.notes.text import strip_markup
from omnia.core.system import anki_compat
from omnia.plugins.reviewing.word_mastery.overlay.answer import (
    CLEAR_JS,
    OVERLAY_CSS,
    OVERLAY_LIB_JS,
    read_pool,
)
from omnia.plugins.reviewing.word_mastery.overlay.builder import (
    LABELS,
    OverlayBuilder,
    OverlayQuestion,
)
from omnia.plugins.reviewing.word_mastery.rendering import CardRenderer
from omnia.plugins.reviewing.word_mastery.stages.forms import AnswerForm, ShowPlan

#: What the panel's "turn over" sends in a preview (never the reviewer's flip op).
FLIP_MESSAGE = "omnia_preview:flip"
_TYPE_BOX = re.compile(r"\[\[type:[^\]]*\]\]")
_QUESTION = "previewQuestion"
_ANSWER = "previewAnswer"
#: The typing box's Enter: what the reviewer's ``_typeAnsPress`` sends.
_ENTER_SENDS_ANS = "if (event.key === 'Enter') { pycmd('ans'); }"


class PreviewSession:
    """One card shown in a preview with a forced plan, until :meth:`end`.

    Args:
        builder: Decides what the panel asks (injected in tests).
    """

    def __init__(self, builder: Optional[OverlayBuilder] = None) -> None:
        self._builder = builder or OverlayBuilder()
        self._card: Any = None
        self._plan: Optional[ShowPlan] = None
        self._panel: Optional[OverlayQuestion] = None
        self._installed = False
        self._renderer = CardRenderer(self.plan_for, shows=self.shows)

    @property
    def open(self) -> bool:
        """A card is shown with a plan."""
        return self._card is not None

    def show(self, card: Any, plan: ShowPlan) -> None:
        """Ask ``card`` by ``plan`` from its next render on.

        ``plan`` is used as decided (its card, review count, form, pairs and hint); its form is
        dropped for a template that asks nothing. The hooks go in with the first card shown.
        """
        form = plan.form if plan.spec.asks else None
        self._card = card
        self._plan = replace(plan, form=form, hint=plan.hint if form else None)
        self._panel = self._question(card, self._plan)
        if not self._installed:
            self._install()

    def end(self) -> None:
        """The preview is gone: the plan ends and every hook goes."""
        if self._installed:
            self._renderer.remove()
            anki_compat.unsubscribe_anki_hook("card_did_render", self._on_render)
            anki_compat.unsubscribe_hook("card_will_show", self._on_show)
            self._installed = False
        self._card = self._plan = self._panel = None

    def shows(self, card: Any) -> bool:
        """``card`` is the very card this session shows (identity, as the reviewer's is)."""
        return card is not None and card is self._card

    def plan_for(self, card: Any) -> Optional[ShowPlan]:
        """The forced plan, for this session's card only."""
        return self._plan if self.shows(card) else None

    def _install(self) -> None:
        # The renderer first: the box is drawn on what it rendered.
        self._renderer.install()
        anki_compat.subscribe_anki_hook("card_did_render", self._on_render)
        anki_compat.subscribe_hook("card_will_show", self._on_show)
        self._installed = True

    def _question(self, card: Any, plan: ShowPlan) -> Optional[OverlayQuestion]:
        """The panel the plan asks for, marked as a preview's; None for none."""
        if plan.form is None:
            return None
        spec = plan.spec
        plain = {
            name: strip_markup(value)
            for name, value in anki_compat.card_note_fields(card).items()
            if name in spec.fields()
        }
        pool = None
        if plan.form is AnswerForm.CHOICE:
            note_type = anki_compat.card_note_type_name(card)
            pool = read_pool(note_type, spec.pool_fields())
        # The renderer adds the box a card asking for an answer lacks: there is always one.
        question = self._builder.build(plan, plain, pool=pool, typed_box=True)
        return replace(question, preview=True) if question is not None else None

    def _on_render(self, output: Any, ctx: Any) -> None:
        """A preview drops Anki's typing box: this card's front draws one to type in.

        Enter in it sends ``ans``, as the reviewer's own box does (``_typeAnsPress``): the
        journey turns the card over on it.
        """
        if not self.shows(ctx.card()):
            return
        label = html.escape(tr(LABELS["type_here"]), quote=True)
        box = (
            f"<center><input type='text' id='typeans' placeholder='{label}'"
            f' onkeydown="{_ENTER_SENDS_ANS}"></center>'
        )
        output.question_text = _TYPE_BOX.sub(lambda _m: box, str(output.question_text))

    def _on_show(self, text: str, card: Any, kind: str) -> str:
        """The panel's page assets and its draw, on this card's question; cleared otherwise.

        The panel lives outside the card's own content, so a front that asks with none (the
        type form, a self-asking card) clears the one an earlier showing drew, as the back does.
        """
        if not self.shows(card):
            return text
        if kind == _ANSWER or (kind == _QUESTION and self._panel is None):
            return text + f"<script>{CLEAR_JS}</script>"
        if kind != _QUESTION or self._panel is None:
            return text
        payload = json.dumps(self._panel.payload()).replace("</", "<\\/")
        draw = f"window.omniaOverlay && window.omniaOverlay.render({payload});"
        return (
            text
            + f"<style>{OVERLAY_CSS}</style>"
            + f"<script>{OVERLAY_LIB_JS}\n{draw}</script>"
        )
