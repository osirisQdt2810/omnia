"""Answer wordweb by voice on the reviewer: :class:`WordwebReviewer`, a walk through the blanks.

On the question of a wordweb card it is on for (its note type's entry on, its template carrying
the voice marker ``data-omnia-wordweb``, and Voice Answer on to hear it), it:

* claims the card (``ctx.answers.askers``): Memory Stages draws no panel on it and Voice Answer
  does not grade it;
* holds Auto Flip's question timer while blanks are still to be said, and hands the page
  ``omnia-wordweb`` once the card is drawn (:mod:`.page`); the page waits for the definition,
  then reports its blanks (``omnia:wordweb_voice:start``);
* asks each blank in order through the core ``SpokenAnswers`` seam (ADR-124): its prompt said,
  one answer heard and scored as Voice Answer's settings for the card say, its verdict said;
  a wrong one goes straight on to the next, and the page marks each;
* once every blank is heard, says the blanks' scores and the grade on the card, and turns it
  over; graded by :mod:`.grader` (the mean, by Voice Answer's bands).

Turned over early, the walk closes: a blank not said scores 0. Everything is per showing: a card
shown again (Again, Undo) starts a new walk. Without Voice Answer the card is left as the sample
draws it, and a tooltip says why. While on, it takes the wordweb card from Voice Answer's own
Note types / cards (``TakenCards``). Imports Anki only through ``anki_compat``, and no other
feature (ADR-019).
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import TYPE_CHECKING, Any, Optional

from omnia.core.components import services
from omnia.core.components.logs import get_logger
from omnia.core.components.services import TakenCard, TakenCards
from omnia.core.language.i18n import Text, t, tr
from omnia.core.reviewer.ease_pipeline import Showing
from omnia.core.reviewer.spoken_answer import (
    ExpectedAnswer,
    SpokenAnswers,
    SpokenOutcome,
)
from omnia.core.system import anki_compat
from omnia.plugins.samples.sample.ankivocabulary.wordweb_voice.asking import (
    Blank,
    BlankWalk,
    PromptClips,
)
from omnia.plugins.samples.sample.ankivocabulary.wordweb_voice.config import (
    WordwebVoiceNoteType,
)
from omnia.plugins.samples.sample.ankivocabulary.wordweb_voice.reviewer.grader import (
    MEASURES,
    PRIORITY,
    WordwebGrader,
)
from omnia.plugins.samples.sample.ankivocabulary.wordweb_voice.reviewer.page import (
    ASK as ASKING,
)
from omnia.plugins.samples.sample.ankivocabulary.wordweb_voice.reviewer.page import (
    RIGHT,
    WRONG,
    WordwebPage,
)

if TYPE_CHECKING:
    from omnia.core.plugin import PluginContext
    from omnia.plugins.samples.sample.scope import FeatureScope

logger = get_logger("sample_library")

#: The attribute the wordweb front's panel carries: only such a template is walked.
MARKER = "data-omnia-wordweb"
#: The card template it takes from Voice Answer's own settings.
WORDWEB = "wordweb"
#: The feature whose settings for that card are refused while this is on.
VOICE_ANSWER = "voice_answer"
#: Published by Auto Flip while it runs, asked for by NAME, never imported.
AUTO_FLIP = "auto_flip.runtime"
#: Where the running walker is kept while it runs, so the stop finds the one that started.
RUNNING = "wordweb_voice.walk"
#: After the last blank's verdict, the card turns over this much later.
FLIP_AFTER_MS = 900

#: Said when the card cannot be answered by voice.
NEEDS_VOICE = Text(
    "Answer wordweb by voice needs Voice Answer switched on.",
    "Trả lời wordweb bằng giọng nói cần bật Voice Answer.",
)
#: What Voice Answer's Note types / cards says of the wordweb card while this is on.
TAKEN = Text(
    "Voice Answer can't be used here: {note_type} answers wordweb by voice.",
    "Không dùng Voice Answer ở đây được: {note_type} trả lời wordweb bằng giọng nói.",
)


class WordwebReviewer:
    """Walks the wordweb blanks of the note types the feature is on for.

    Args:
        feature_id: The feature's id: its ``pycmd`` namespace, grader and claim.
        scope: Where the feature is on, and each note type's entry.
        prompts: The clips said before each blank.
        voice: Finds the spoken answers' provider now (None while Voice Answer is off).
        media: The collection's media folder.
    """

    def __init__(
        self,
        feature_id: str,
        scope: FeatureScope,
        prompts: Optional[PromptClips] = None,
        voice: Callable[[], Optional[SpokenAnswers]] = SpokenAnswers.lookup,
        media: Callable[[], str] = anki_compat.media_dir,
    ) -> None:
        self._id = feature_id
        self._scope = scope
        self._prompts = prompts or PromptClips.bundled()
        self._voice = voice
        self._media = media
        self._ctx: Optional[PluginContext] = None
        self._grader: Optional[WordwebGrader] = None
        # The walk of the card on screen (one at a time), by card id.
        self._walks: dict[int, BlankWalk] = {}
        # Whether a showing is walked, decided once per showing: every asker asks.
        self._asks: dict[tuple[int, int], bool] = {}
        # The card a "needs Voice Answer" tooltip was shown for (once per showing).
        self._told: Optional[tuple[int, int]] = None

    # --- lifecycle ------------------------------------------------------------------------
    def attach(self, ctx: PluginContext) -> None:
        """Claim, draw, route and grade through ``ctx``'s seams; take the wordweb card."""
        self._ctx = ctx
        self._grader = WordwebGrader(
            self._id, self.walk_of, self.grades, ctx.ease, self._voice
        )
        ctx.answers.askers.claim(self._id, self.asks)
        ctx.web.add_dynamic(
            self._id, on_question=self.question_js, on_answer=self.answer_js
        )
        ctx.web.add_handler(self._id, "start", self.on_start)
        ctx.ease.add_transformer(
            self._id,
            self._grader.grade,
            PRIORITY,
            measures=MEASURES,
            describer=self._grader.describe,
        )
        anki_compat.subscribe_hook("reviewer_will_end", self.forget)
        services.provide(RUNNING, self)
        TakenCards.declare(
            self._id,
            [
                TakenCard(
                    self._id,
                    VOICE_ANSWER,
                    note_type,
                    WORDWEB,
                    TAKEN.format(note_type=note_type),
                )
                for note_type in self._scope.entries
            ],
        )

    def stop(self) -> None:
        """Undo :meth:`attach`."""
        ctx = self._ctx
        if ctx is None:
            return
        WordwebReviewer.release(ctx, self._id)
        anki_compat.unsubscribe_hook("reviewer_will_end", self.forget)
        if services.lookup(RUNNING) is self:
            services.revoke(RUNNING)
        self.forget()
        self._ctx = None

    @staticmethod
    def detach(ctx: PluginContext, feature_id: str) -> None:
        """Stop the walker running now; harmless when none runs."""
        running = services.lookup(RUNNING)
        if isinstance(running, WordwebReviewer):
            running.stop()
        WordwebReviewer.release(ctx, feature_id)

    @staticmethod
    def release(ctx: PluginContext, feature_id: str) -> None:
        """Take every seam ``feature_id`` holds back (each is safe when it holds none)."""
        ctx.answers.askers.release(feature_id)
        ctx.web.remove(feature_id)
        ctx.ease.remove_transformer(feature_id)
        TakenCards.withdraw(feature_id)

    def forget(self, *_args: Any) -> None:
        """Leaving the reviewer: the turn running is dropped and no walk is kept."""
        self._cancel_turn()
        self._walks.clear()
        self._asks.clear()

    # --- which cards ----------------------------------------------------------------------
    def asks(self, card: Any) -> bool:
        """Whether ``card``'s question is walked by voice (the claim other askers read)."""
        if card is None:
            return False
        showing = Showing.of(card)
        key = (showing.card_id, showing.reps)
        if key not in self._asks:
            self._asks = {
                key: self._entry(card) is not None and self._voice() is not None
            }
        return self._asks[key]

    def _entry(self, card: Any) -> Optional[WordwebVoiceNoteType]:
        """``card``'s entry when the feature is on for it and its front is the wordweb's."""
        try:
            note_type = anki_compat.card_note_type_name(card)
            if not self._scope.applies_to(note_type):
                return None
            front, _back = anki_compat.card_template_sources(card)
        # Broad at this boundary: a card that cannot be read is a card left as it is.
        except Exception:
            logger.exception("wordweb_voice: could not read the card")
            return None
        entry = self._scope.entry_for(note_type)
        if MARKER not in front or not isinstance(entry, WordwebVoiceNoteType):
            return None
        return entry

    def grades(self, card: Any) -> bool:
        """Whether ``card``'s note type grades it from the blanks."""
        entry = self._entry(card) if card is not None else None
        return entry is not None and entry.grade_card

    def walk_of(self, card: Any) -> Optional[BlankWalk]:
        """The walk of ``card``'s showing on screen, or None."""
        if card is None:
            return None
        walk = self._walks.get(int(card.id))
        showing = Showing.of(card)
        if walk is None or walk.showing != (showing.card_id, showing.reps):
            return None
        return walk

    # --- the question ---------------------------------------------------------------------
    def question_js(self, card: Any) -> Optional[str]:
        """Start the walk of ``card``'s showing and hand its page the start; None elsewhere."""
        self._cancel_turn()
        self._walks = {}
        if card is None or self._entry(card) is None:
            return None
        showing = Showing.of(card)
        if not self.asks(card):
            self._needs_voice((showing.card_id, showing.reps))
            return None
        walk = BlankWalk(showing.card_id, showing.reps)
        self._walks = {walk.card_id: walk}
        self._hold_auto_flip(walk.card_id)
        self._announce()
        return WordwebPage.start_js(walk.card_id)

    def _needs_voice(self, showing: tuple[int, int]) -> None:
        """Say once per showing that Voice Answer is needed (the card works as drawn)."""
        if self._told != showing:
            self._told = showing
            anki_compat.show_tooltip(tr(NEEDS_VOICE), 4000)

    @staticmethod
    def _hold_auto_flip(card_id: int) -> None:
        """Keep Auto Flip from turning the card over while blanks are still to be said."""
        hold = getattr(services.lookup(AUTO_FLIP), "hold_question", None)
        if not callable(hold):
            return
        try:
            hold(card_id)
        # Another plugin's failure must not cost the walk; the timer then simply runs.
        except Exception:
            logger.exception("wordweb_voice: could not hold Auto Flip's question timer")

    # --- the blanks -----------------------------------------------------------------------
    def on_start(self, data: dict[str, Any], context: Any) -> dict[str, Any]:
        """The page reports its blanks (only the live reviewer's, on its question)."""
        reviewer = getattr(anki_compat.main_window(), "reviewer", None)
        card = getattr(reviewer, "card", None)
        if reviewer is None or context is not reviewer or card is None:
            return {"ok": False, "error": "not from the reviewer"}  # i18n: keep
        if anki_compat.reviewer_side() != "question":
            return {"ok": False, "error": "not on the question"}  # i18n: keep
        walk = self.walk_of(card)
        if walk is None or str(data.get("card_id", "")) != str(walk.card_id):
            return {"ok": False, "error": "no walk on this card"}  # i18n: keep
        if not walk.start(Blank.parse_all(data)):
            return {"ok": False, "error": "already started"}  # i18n: keep
        self._ask_next(card, walk)
        return {"ok": True, "blanks": len(walk.blanks)}

    def _ask_next(self, card: Any, walk: BlankWalk) -> None:
        """Ask the next blank, or end the walk once none is left."""
        blank = walk.next_blank()
        voice = self._voice()
        if blank is None or voice is None:
            self._ended(card, walk)
            return
        entry = self._entry(card)
        fields = anki_compat.card_note_fields(card)
        family = fields.get(entry.family_audio_field, "") if entry else ""
        prompt = self._prompts.for_blank(
            blank,
            say=entry is None or entry.say_prompts,
            family_field=family,
            media=Path(self._media()),
        )
        anki_compat.reviewer_eval(WordwebPage.mark_js(blank.kind, ASKING))
        voice.ask(
            card,
            ExpectedAnswer(blank.answer, prompt),
            lambda outcome: self._heard(walk, blank, outcome),
        )

    def _heard(self, walk: BlankWalk, blank: Blank, outcome: SpokenOutcome) -> None:
        """A blank was answered (or could not be): mark it, then the next one at once."""
        card = anki_compat.current_card()
        if card is None or self.walk_of(card) is not walk:
            return
        if not walk.record(blank, outcome):
            return
        if outcome.error:
            anki_compat.show_tooltip(outcome.error, 5000)
            self._ended(card, walk)
            return
        state = RIGHT if outcome.right else WRONG
        anki_compat.reviewer_eval(WordwebPage.mark_js(blank.kind, state, outcome.heard))
        self._announce()
        self._ask_next(card, walk)

    def _ended(self, card: Any, walk: BlankWalk) -> None:
        """No blank is left: say the scores and the grade, then turn the card over.

        A page that reported no blank is turned over too (Auto Flip's timer is held, so nothing
        else would); a walk stopped with blanks left (a turn that could not listen) is not.
        """
        self._announce()
        if walk.blanks and not walk.finished:
            return
        if self._grader is not None and walk.finished:
            anki_compat.reviewer_eval(
                WordwebPage.status_js(self._grader.line(card, walk))
            )
        anki_compat.single_shot(FLIP_AFTER_MS, lambda: self._flip(walk))

    def _flip(self, walk: BlankWalk) -> None:
        """Turn the card over, when its question is still the one walked."""
        card = anki_compat.current_card()
        if self.walk_of(card) is not walk or anki_compat.reviewer_side() != "question":
            return
        anki_compat.reviewer_show_answer()

    # --- the answer -----------------------------------------------------------------------
    def answer_js(self, card: Any) -> Optional[str]:
        """The back: a walk turned over early closes (a blank not said scores 0)."""
        walk = self.walk_of(card)
        if walk is None:
            return None
        if walk.open or not walk.finished:
            self._cancel_turn()
            walk.close()
            self._announce()
        return None

    # --- switching it on ------------------------------------------------------------------
    @staticmethod
    def refusal(
        note_type: str,
        voice: Callable[[], Optional[SpokenAnswers]] = SpokenAnswers.lookup,
    ) -> str:
        """Why the feature may not be switched on for ``note_type`` now (``""``: it may).

        Only while Voice Answer itself answers that note type's wordweb card by voice: two
        features must not both listen on one card. A Voice Answer that is off, or switched off
        for that card (or its note type) in its Note types / cards, does not stand in the way.
        """
        provider = voice()
        if provider is None or not provider.answers_card(note_type, WORDWEB):
            return ""
        return t(
            "Voice Answer answers {note_type} › {card} by voice. Switch Voice Answer off for "
            "that card with its On/Off icon in Voice Answer › Note types / cards, then switch "
            "this on.",
            "Voice Answer đang trả lời {note_type} › {card} bằng giọng nói. Hãy tắt Voice "
            "Answer cho thẻ đó bằng biểu tượng Bật/Tắt ở Voice Answer › Note type / thẻ, rồi "
            "bật mục này.",
            note_type=note_type,
            card=WORDWEB,
        )

    # --- helpers --------------------------------------------------------------------------
    def _cancel_turn(self) -> None:
        voice = self._voice()
        if voice is not None:
            voice.cancel()

    def _announce(self) -> None:
        """Grading Status' label follows the walk."""
        if self._ctx is not None:
            self._ctx.ease.announce_status_change()
