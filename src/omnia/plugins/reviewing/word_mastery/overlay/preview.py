"""The settings page's preview: one card in Anki's previewer, asked the way the page chose.

The page picks a card template, a form (choice, cue, type) and, for each side, a swap pair or
none; Omnia opens a random card of that template in Anki's own previewer (the window Browse →
Preview opens), which renders it exactly as reviewing does: its CSS, its script, its audio,
both sides. While that previewer shows that card, :class:`PreviewSession` applies a FORCED plan
to it:

* the reviewer's renderer (:class:`~..rendering.renderer.CardRenderer`) rewrites that card, and
  that card only, from its template copy: the chosen pair swapped in, the answer hidden, the
  typing box added (drawn as a box to type in, since the previewer shows none);
* the answer panel (:class:`~.builder.OverlayBuilder`) is drawn in the previewer's page: the
  choice's four options or the cue's hint with its box. A pick only shows right or wrong;
  nothing is sent to be published or graded, and turning over is asked of the previewer.

The previewer never answers a card, so nothing is reviewed, logged or scheduled, and the stored
template is never written. The plan ends when the previewer closes. Anki is reached only through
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
from omnia.plugins.reviewing.word_mastery.quiz import HintMaker
from omnia.plugins.reviewing.word_mastery.rendering import CardRenderer
from omnia.plugins.reviewing.word_mastery.stages.forms import AnswerForm, ShowPlan

#: What the panel's "turn over" sends in the previewer (never the reviewer's flip op).
FLIP_MESSAGE = "omnia_preview:flip"
_TYPE_BOX = re.compile(r"\[\[type:[^\]]*\]\]")
_QUESTION = "previewQuestion"
_ANSWER = "previewAnswer"


class PreviewSession:
    """One card shown in Anki's previewer with a forced plan, until the previewer closes.

    Args:
        builder: Decides what the panel asks (injected in tests).
        hints: Picks a cue's style (injected in tests).
    """

    def __init__(
        self,
        builder: Optional[OverlayBuilder] = None,
        hints: Optional[HintMaker] = None,
    ) -> None:
        self._builder = builder or OverlayBuilder()
        self._hints = hints or HintMaker()
        self._card: Any = None
        self._plan: Optional[ShowPlan] = None
        self._panel: Optional[OverlayQuestion] = None
        self._previewer: Any = None
        self._renderer = CardRenderer(self.plan_for, shows=self.shows)

    @property
    def open(self) -> bool:
        """The previewer is open."""
        return self._previewer is not None

    def show(self, card: Any, plan: ShowPlan) -> str:
        """Show ``card`` in the previewer, asked by ``plan`` (the page's choice).

        Opens the previewer, or shows the card in the one already open. ``plan`` names the
        template's spec, the form (ignored for a template that asks nothing) and each side's
        pair; this card's id and review count fill it in.

        Returns:
            The card's answer, as plain text ("" for a template that asks nothing).

        Raises:
            AttributeError, TypeError: The running Anki's previewer has another shape (the
                session is left closed).
        """
        fields = anki_compat.card_note_fields(card)
        spec = plan.spec
        answer = strip_markup(fields.get(spec.answer_field, "") or "").strip()
        form = plan.form if spec.asks else None
        seed = f"{card.id}:preview"
        hint = (
            self._hints.choose(spec.cue_style, answer, seed)
            if form is AnswerForm.CUE
            else None
        )
        self._card = card
        self._plan = replace(
            plan, card_id=int(card.id), reps=int(card.reps), form=form, hint=hint
        )
        self._panel = self._question(card, self._plan, fields)
        if self._previewer is None:
            self._install()
            try:
                self._previewer = anki_compat.open_card_previewer(card, self.end)
            except (AttributeError, TypeError):
                self.end()
                raise
        else:
            anki_compat.previewer_show_card(self._previewer, card)
        return answer

    def end(self) -> None:
        """The previewer closed: the plan ends and every hook goes."""
        if self._card is None and self._previewer is None:
            return
        self._renderer.remove()
        anki_compat.unsubscribe_anki_hook("card_did_render", self._on_render)
        anki_compat.unsubscribe_hook("card_will_show", self._on_show)
        anki_compat.unsubscribe_hook("webview_did_receive_js_message", self._on_message)
        self._card = self._plan = self._panel = self._previewer = None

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
        anki_compat.subscribe_hook("webview_did_receive_js_message", self._on_message)

    def _question(
        self, card: Any, plan: ShowPlan, fields: dict[str, str]
    ) -> Optional[OverlayQuestion]:
        """The panel the plan asks for, marked as a preview's; None for none."""
        if plan.form is None:
            return None
        spec = plan.spec
        plain = {
            name: strip_markup(value)
            for name, value in fields.items()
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
        """The previewer drops Anki's typing box: this card's front draws one to type in."""
        if not self.shows(ctx.card()):
            return
        label = html.escape(tr(LABELS["type_here"]), quote=True)
        box = f"<center><input type='text' id='typeans' placeholder='{label}'></center>"
        output.question_text = _TYPE_BOX.sub(lambda _m: box, str(output.question_text))

    def _on_show(self, text: str, card: Any, kind: str) -> str:
        """The panel's page assets and its draw, on this card's question; cleared on its back."""
        if not self.shows(card):
            return text
        if kind == _ANSWER:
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

    def _on_message(
        self, handled: tuple[bool, Any], message: str, context: Any
    ) -> tuple[bool, Any]:
        """The panel's "turn over", from this previewer's page only."""
        if message != FLIP_MESSAGE or context is None or context is not self._previewer:
            return handled
        anki_compat.previewer_turn_over(self._previewer)
        return (True, None)
