"""English texts of the Memory Stages settings dialog (see :mod:`.book` for the format).

Every R value quoted below was computed with the FSRS-6 forgetting curve the plugin uses
(:class:`omnia.plugins.reviewing.word_mastery.stages.memory.Recall`): decay 0.15 unless the text says
otherwise.
Change a default in ``config.py`` and the examples that quote it must change with it.
"""

from __future__ import annotations

from textwrap import dedent

from omnia.gui.reviewing.word_mastery.help.book import HelpText, SettingHelp, TermHelp


def _md(text: str) -> str:
    return dedent(text).strip()


_SETTINGS = {
    "usage_stability_days": SettingHelp(
        label="Usage stage: stability at least",
        what=_md("""
            The smallest memory [stability](term:stability) a card needs before it can move from
            the **meaning** [stage](term:stage) up to the **usage** stage.

            Stability is the number of days [FSRS](term:fsrs) expects it takes until your chance
            of recalling the card falls to 90 %. It is one of two conditions for usage: the card
            also needs enough [chance of recall](term:retrievability) right now, set in
            [Usage stage: recall at least](setting:usage_retrievability).
            """),
        effect=_md("""
            While a card's stability is below this value it stays at **meaning**, and a
            [card template](term:card_template) that follows Memory Stages shows the
            definition. Once stability reaches it (and recall is high enough), the card is at
            **usage** and the template shows the word in an example sentence instead.

            - **Raise it** to keep the definition on screen for longer.
            - **Lower it** to move to example sentences sooner. At 0, stability never holds a
              card back and only the chance of recall decides.

            It changes what the template shows, never when the card is due. New, learning and
            relearning cards and cards you failed today are at meaning whatever their numbers
            (see [card states](term:card_states)).
            """),
        example=_md("""
            With the default **4 days**: you learn a new word and after the first reviews FSRS
            gives it S = 2.5 days, so it stays at meaning (definition). You recall it again and
            S grows to 9 days. The next time it is shown on its due day, its chance of recall
            is about 90 %, above the 80 % bar, so the card is at usage and shows the example
            sentence.

            Set to 10 days instead, the same card stays at meaning until one more successful
            review lifts its stability above 10 days.
            """),
    ),
    "usage_retrievability": SettingHelp(
        label="Usage stage: recall at least",
        what=_md("""
            The smallest chance of recalling the card **right now**
            ([retrievability](term:retrievability), R) a card needs to be at the **usage**
            [stage](term:stage). The other condition is
            [Usage stage: stability at least](setting:usage_stability_days).

            Stability only changes when you review; R falls every day you do not. This is the
            setting that notices a break.
            """),
        effect=_md("""
            Each time a card is shown, Memory Stages reads its R. Below this bar the card is at
            **meaning** however large its stability, so after a break the template goes back to
            the definition by itself. The next successful review lifts R back up and the example
            sentence returns.

            The bar is moved a little by the
            [stage change margin](setting:hysteresis_margin): a card that showed usage or
            transfer last time keeps usage down to 77 %, one coming up from meaning needs 83 %.

            Keep it **below your [desired retention](term:desired_retention)** (90 % by
            default): a card reviewed on its due day has R close to that value, so a higher bar
            would only ever be met by cards reviewed early.
            """),
        example=_md("""
            A card with S = 4 days, on an FSRS curve with decay 0.15, shown after:

            | Days since the last review | R | No stage recorded yet (bar 80 %) | Showed usage last time (bar 77 %) |
            |---|---|---|---|
            | 4 (its due day) | 90 % | usage | usage |
            | 13 | 80.3 % | usage | usage |
            | 14 | 79.6 % | meaning | usage |
            | 18 | 77.3 % | meaning | usage |
            | 21 | 75.8 % | meaning | meaning |

            A card with S = 30 days still reads 81 % after three months away, so it keeps its
            example sentence much longer.
            """),
    ),
    "transfer_stability_days": SettingHelp(
        label="Transfer stage: stability at least",
        what=_md("""
            The smallest [stability](term:stability) a card needs for the **transfer**
            [stage](term:stage), the highest one: the word is well known, and a template may
            use its hardest prompts (a new context, the word's relations, producing it in a
            sentence). The other condition is
            [Transfer stage: recall at least](setting:transfer_retrievability).
            """),
        effect=_md("""
            A card below this stability can reach usage at most.

            - **Raise it** (say to 30 days) if transfer prompts come too early and feel too
              hard.
            - **Lower it** if well-known words keep the easier usage prompts for too long.

            Keep it **at or above**
            [Usage stage: stability at least](setting:usage_stability_days): transfer is
            checked first, so a lower value would let a card skip usage altogether.
            """),
        example=_md("""
            With the default **21 days**: a card with S = 30 days shown on its due day has
            R ≈ 90 %. 30 ≥ 21 and 90 % ≥ 85 %, so it is at transfer. A younger card with
            S = 12 days and R = 95 % is at usage only, because 12 < 21: however sure you are
            today, the memory has not lasted long enough yet.
            """),
    ),
    "transfer_retrievability": SettingHelp(
        label="Transfer stage: recall at least",
        what=_md("""
            The smallest chance of recalling the card right now
            ([retrievability](term:retrievability)) for the **transfer**
            [stage](term:stage), together with
            [Transfer stage: stability at least](setting:transfer_stability_days).
            """),
        effect=_md("""
            A card whose R falls below this bar drops back to usage (or further, if it also
            fails the usage bar), so a word you have not seen for a while is asked with an
            easier prompt first. The [stage change margin](setting:hysteresis_margin) moves the
            bar: a card that showed transfer last time keeps it down to 82 %; one climbing from
            usage needs 88 %.

            Keep it **at or above** [Usage stage: recall at least](setting:usage_retrievability)
            and below your [desired retention](term:desired_retention).
            """),
        example=_md("""
            Your truth card with S = 30 days, FSRS decay ≈ 0.15:

            | When it is shown | R | Stage |
            |---|---|---|
            | 1 day after the review | 99.5 % | transfer |
            | 2 months away | 84.7 % | just under 85 %: stays transfer if it showed transfer last time (bar 82 %), otherwise usage |
            | 6 months away | 74.5 % | meaning (below the usage bar too) |

            S stays 30 days in every row; only R changed.
            """),
    ),
    "hysteresis_margin": SettingHelp(
        label="Stage change margin",
        what=_md("""
            A small buffer around the two recall bars ([hysteresis](term:hysteresis)), so a card
            hovering near a bar does not switch its [stage](term:stage) back and forth on
            alternate days. It is measured from the stage the card showed **the last time you
            answered it**:

            - to **climb** to a higher stage, R must reach the bar **plus** the margin;
            - to **stay** (or come back down), R only has to reach the bar **minus** the margin.

            The value is in percentage points: 3 points around an 85 % bar means 82 % and 88 %.
            """),
        effect=_md("""
            Cards near a bar change stage less often, so the template does not switch between
            the definition and the example sentence every other day. 0 turns the buffer off.

            The last stage is stored on the card itself (so it syncs) and only for the
            [note types](term:note_type) you add, and only while
            [Tell card templates the stage](setting:expose_to_templates) is on. Other cards
            always meet the plain bars. It does not affect the stability conditions or the
            [question format](term:question_format).
            """),
        example=_md("""
            With the defaults (usage 80 %, transfer 85 %, margin 3 points):

            | Stage shown last time | Transfer needs R of | Usage needs R of |
            |---|---|---|
            | meaning | 88 % | 83 % |
            | usage | 88 % | 77 % |
            | transfer | 82 % | 77 % |
            | not recorded yet | 85 % | 80 % |

            A card with S = 30 days that showed transfer stays at transfer until R drops below
            82 %, about 81 days after its last review; without the margin it would drop at 85 %,
            after about 58 days.
            """),
    ),
    "demote_below": SettingHelp(
        label="Drop one stage below recall",
        what=_md("""
            A safety net on the chance of recall ([retrievability](term:retrievability)): when
            R falls below this value, the card drops **one** [stage](term:stage) below the one
            it would otherwise earn (transfer → usage, usage → meaning).
            """),
        effect=_md("""
            **With the shipped values it changes nothing**: a card whose R is under 70 % has
            already failed the usage bar (80 %, or 77 % with the margin) and is at meaning.

            It starts to matter only if you lower a recall bar below it, for example to keep
            long-lasting words at transfer even after a long break. Then this setting still
            asks a word you are clearly losing with an easier prompt. Keep it below
            [Usage stage: recall at least](setting:usage_retrievability) unless that is what
            you want.
            """),
        example=_md("""
            Suppose you lowered the transfer recall bar to 65 % and kept this at 70 %. A card
            with S = 30 days that you have not seen for ten months (300 days) has R ≈ 69.6 %
            (decay 0.15). It would earn transfer (30 ≥ 21 days and 69.6 % ≥ 65 %), but 69.6 % is
            below 70 %, so it is shown at usage.
            """),
    ),
    "reset_below": SettingHelp(
        label="Back to meaning below recall",
        what=_md("""
            The last safety net: when the chance of recall
            ([retrievability](term:retrievability)) falls below this value, the card goes
            straight back to the **meaning** [stage](term:stage), whatever its stability.
            """),
        effect=_md("""
            With the shipped values the usage bar already sends such cards to meaning, so this
            matters only if you lower the recall bars a long way.

            How soon a card gets this low depends on your
            [forgetting curve](term:forgetting_curve). On a flat FSRS-6 curve (decay about
            0.15) R falls slowly: a card with S = 4 days takes about 13 months to reach 50 %,
            one with S = 30 days about 8 years. On a steep curve (decay 0.5: the older FSRS, or
            a card without a decay value) it comes much sooner.
            """),
        example=_md("""
            On a steep curve (decay 0.5), a card with S = 10 days reads R ≈ 51 % after four
            months away and 44 % after six. At four months it is still judged by the other
            settings; at six months it is back to meaning by this rule alone.
            """),
    ),
    "cued_from": SettingHelp(
        label="Cued question from recall",
        what=_md("""
            The first of the two [question format](term:question_format) bars, read from the
            chance of recall ([retrievability](term:retrievability)) of the card on screen:

            - below this value: **choice**, pick the answer from a few options (one click, with
              immediate feedback);
            - from this value up to [Free recall from recall](setting:produce_from): **cued**,
              a hint such as the first letter or a gap (studying hands-free: prompt, pause,
              then the answer).

            The template decides what each format looks like; Memory Stages only tells it which
            one ([window.omniaMastery](term:omnia_mastery)).
            """),
        effect=_md("""
            New, learning and relearning cards and cards failed today are always asked as
            choice: there is nothing reliable to recall yet ([card states](term:card_states)).

            - **Lower it** to get hints instead of multiple choice sooner.
            - **Raise it** to keep multiple choice for longer.

            There is no margin on the format: it follows R on every showing.
            """),
        example=_md("""
            Your card with S = 30 days (decay 0.15): on its due day R ≈ 90 % (produce); after
            45 days 87 % (cued); after 6 months 74.5 %, just under 75 % (choice).

            A younger card with S = 4 days: 82.7 % after 10 days (cued), 75.8 % after 21 days
            (still cued), 72.4 % after 30 days (choice).
            """),
    ),
    "produce_from": SettingHelp(
        label="Free recall from recall",
        what=_md("""
            The second [question format](term:question_format) bar: from this chance of recall
            ([retrievability](term:retrievability)) up, the card is asked as **produce**, typed
            or said with no help.
            """),
        effect=_md("""
            A card reviewed exactly on its due day has R close to your
            [desired retention](term:desired_retention) (90 % by default). So with the default
            90 %, cards reviewed on time or early are asked as produce and overdue cards get a
            hint.

            - If your desired retention is lower (say 85 %), lower this too, or cards will
              rarely reach produce.
            - Keep it above [Cued question from recall](setting:cued_from).
            """),
        example=_md("""
            A card with S = 30 days (decay 0.15):

            | Days since the last review | R | Format |
            |---|---|---|
            | 7 | 96.9 % | produce |
            | 30 (due day) | 90.0 % | produce |
            | 45 | 87.0 % | cued |
            | 180 | 74.5 % | choice |
            """),
    ),
    "unlock_stability_days": SettingHelp(
        label="Unlock relations: word stability at least",
        what=_md("""
            A word's [relation cards](term:relation_card) (synonyms, antonyms, word family,
            phrasal verbs) stay [locked](term:unlock) until the word is secure. Secure means
            all three:

            - the [word's strength](term:word_strength) has a [stability](term:stability) of
              at least this many days;
            - its chance of recall is at least
              [Unlock relations: word recall at least](setting:unlock_retrievability);
            - none of its cards read is in learning or relearning or was failed today.

            The word is judged by its [truth card](term:truth_card) once that has been
            reviewed, before that by its weakest [core card](term:core_card).
            """),
        effect=_md("""
            - **Higher**: relation cards arrive later, only for words you know well.
            - **Lower**: they arrive sooner.

            This only affects the [note types](term:note_type) you add that have a template
            set to Relation. Once a word's relation cards are released they are never locked
            again; on a shaky day they are [held back](term:hold_back) instead. Unlocking
            happens during a [check](term:check), within the
            [daily limit](setting:daily_unlock_cap).
            """),
        example=_md("""
            The truth card of "resilient" (typing the word) has S = 12 days, so its wordweb
            card stays locked. You recall it again and FSRS raises S to 32 days. The check that
            runs right after your answer sees S = 32 ≥ 21 and R ≈ 100 % (you just recalled it),
            so the wordweb card is unlocked, if today's limit still has room. It then comes up
            like any new card.
            """),
    ),
    "unlock_retrievability": SettingHelp(
        label="Unlock relations: word recall at least",
        what=_md("""
            The chance of recall ([retrievability](term:retrievability)) the
            [word's strength](term:word_strength) must reach before its
            [relation cards](term:relation_card) are [unlocked](term:unlock), together with
            [Unlock relations: word stability at least](setting:unlock_stability_days).
            """),
        effect=_md("""
            A word you have not reviewed for a while is not unlocked until a review lifts its R
            again. It only decides the **first** release: a word whose cards were already
            released is judged by [Hold relations back below recall](setting:hold_below)
            instead.

            Keep it **above** the hold-back bar (85 % against 80 % by default). With both at
            the same value, a word hovering around it would flip between states from one day to
            the next.
            """),
        example=_md("""
            A word whose truth card has S = 30 days but has not been reviewed for 2 months
            reads R = 84.7 %, just under 85 %: its relation cards stay locked. The next time you
            recall the truth card, R jumps to about 100 % and the cards are unlocked.
            """),
    ),
    "release_to_front": SettingHelp(
        label="Unlocked cards go first",
        what=_md("""
            When a word's [relation cards](term:relation_card) are [unlocked](term:unlock), they
            move to the front of the new-card queue instead of waiting at its end.
            """),
        effect=_md("""
            Relation cards are usually created long after your other cards (by adding a card
            type to notes you already have), so Anki puts them behind every other new card. With
            this on, a word unlocked today is introduced at your next study session, next to its
            other cards. No other card moves.
            """),
        example=_md("""
            You have 3,000 new word2mean cards waiting. "promise" is unlocked today: with this on,
            its wordweb card is among the first new cards you see; with it off it would come
            after all 3,000.
            """),
    ),
    "daily_unlock_cap": SettingHelp(
        label="Words unlocked per day",
        what=_md("""
            At most this many words have their [relation cards](term:relation_card)
            [unlocked](term:unlock) per day, the strongest words first (highest
            [stability](term:stability), then highest chance of recall). The day is Anki's
            collection day, the same on every synced device, and the count survives a restart.
            0 unlocks nothing new.
            """),
        effect=_md("""
            It stops the first [check](term:check) on a large collection from flooding your
            new-card queue: every unlocked card arrives as a new card, on top of your usual new
            words (your deck's new cards/day limit still applies). Words that are ready but over
            the limit stay locked and wait for a later day.

            The limit counts **words**: a note type with three relation templates releases up
            to three cards per word.
            """),
        example=_md("""
            On your first day, 300 words are already secure. With the default **10**, the 10
            strongest are unlocked today, the next 10 tomorrow, and so on: about a month to work
            through them, about 10 new wordweb cards a day. Raise it to 30 to get through them
            in about ten days, if you can take 30 extra new cards a day.
            """),
    ),
    "hold_below": SettingHelp(
        label="Hold relations back below recall",
        what=_md("""
            For a word whose [relation cards](term:relation_card) were already released: on a
            day the word is shaky, its relation cards due today are
            [held back](term:hold_back), [buried](term:bury) until tomorrow. Shaky means the
            [word's](term:word_strength) chance of recall
            ([retrievability](term:retrievability)) is below this value, or one of its cards is
            in learning or relearning, or you failed one today ([lapse](term:lapse)).
            """),
        effect=_md("""
            A question about a word's neighbours is noise while you are losing the word itself,
            so it waits a day. Nothing is rescheduled: Anki unburies the cards at the next day
            and their due dates are untouched. Cards not due today and cards still locked are
            not touched at all.

            Keep it **below**
            [Unlock relations: word recall at least](setting:unlock_retrievability), so a word
            near one number does not flip every day.
            """),
        example=_md("""
            "resilient" was unlocked long ago; its truth card has S = 30 days. You take a four
            month break: when you come back, R = 78.4 %, below 80 %, so its wordweb card due
            today is buried. Tomorrow it is back. If you failed the truth card that day, the
            word is shaky whatever its R, and the same happens.
            """),
    ),
    "slow_answer_ms": SettingHelp(
        label="Slow answer after",
        what=_md("""
            For [card templates](term:card_template) that run their own quiz and report the
            result ([template score](term:template_score)): an answer that is all correct but
            took longer than this is graded **Hard** instead of **Good**. 0: speed never
            matters.
            """),
        effect=_md("""
            A reported score is turned into a [grade](term:grade):

            | Result | Grade |
            |---|---|
            | all correct | Good, or Hard if slower than this |
            | some correct | Hard |
            | none correct | Again |

            Never Easy: a quiz in a template is a recognition test at best. The grade replaces
            the next answer button pressed, including the Good [Auto Flip](term:auto_flip)
            presses on a timer, and FSRS learns from it ([stability](term:stability) grows less
            after Hard than after Good). Cards whose template reports nothing are graded as
            usual.
            """),
        example=_md("""
            A wordweb card asks for a synonym, an antonym and a word-family form. You get all 3
            right in 25 seconds: Good. All 3 right in 75 seconds: Hard (slower than 60 s).
            2 of 3: Hard, however fast. 0 of 3: Again. The time is measured by the template,
            from showing its quiz to your last answer.
            """),
    ),
    "expose_to_templates": SettingHelp(
        label="Tell card templates the stage",
        what=_md("""
            Gives your [card templates](term:card_template)
            [window.omniaMastery](term:omnia_mastery) on both sides of the card: its
            [stage](term:stage), [question format](term:question_format), chance of recall and
            stability, and the word's stage and recall.
            """),
        effect=_md("""
            **Off**: templates see nothing and use their own fallback (often the interval), so
            stages and formats stop changing what you see. Omnia also stops recording the
            stage each card showed, which the
            [stage change margin](setting:hysteresis_margin) is measured from.

            Locking, unlocking and holding back relation cards, and grading from a template's
            own score, keep working either way. Switch it off to compare, or while you debug a
            template.
            """),
        example=_md("""
            The AnkiVocabulary word2mean card moves its highlighted block from Definition to
            Example 1 to Example 2 as the card goes from meaning to usage to transfer. With this
            off, it moves by the interval instead, and does not move back after a break.
            """),
    ),
    "answer_field": SettingHelp(
        label="Answer field",
        what=_md("""
            The field of this [note type](term:note_type) that holds what you must recall:
            the word, the phrasal verb, the formula. Choosing it switches on the
            [answer overlay](term:answer_overlay) for this note type, so Memory Stages asks the
            question itself and your [card templates](term:card_template) need no change.
            """),
        effect=_md("""
            On the question side of the note type's [core](term:core_card) and
            [truth](term:truth_card) cards a panel appears under the card, in the
            [question format](term:question_format) the card is due for:

            - **choice**: this field's text and three wrong options as buttons;
            - **cued**: a hint, then a button that turns the card over;
            - **produce**: a box to type this field's text into, or, with the
              [answer mode](setting:answer_mode) set to Say, a prompt to say it aloud.

            A note whose answer field is empty gets no panel. **(none)** switches the overlay
            off for this note type, and its cards look exactly as before.
            """),
        example=_md("""
            A Phrasal Verbs note type with the fields Phrasal (*give up*), Meaning and
            Meaning (vi): choose **Phrasal**. When you type it, *Give Up!* counts as *give up*
            (case, spaces and punctuation are ignored), but a typo does not: *giev up* is
            wrong (unlike Typing Accuracy, which grades a near miss Hard). Separate other
            accepted spellings with a semicolon: *colour; color* accepts either. A comma does
            not separate spellings, so *Yes, please* and *1,000* are one answer each.
            """),
    ),
    "cue_field": SettingHelp(
        label="Cue field",
        what=_md("""
            Optional. The field shown as the hint when a card is asked
            [cued](term:question_format): a translation, a definition, the first letter.
            """),
        effect=_md("""
            **(none)**, or an empty field on a note: the hint is the answer's first letters,
            one underscore per letter left: *give up* → **g___ u_**. When a
            [cue phrases field](setting:cue_phrases_field) is chosen and one of its phrases is in
            the answer, that hint comes first, and this field is used only for the notes where
            none is found.

            If the hint text contains the answer itself, in any form, it is masked the same
            way, so the hint never gives the answer away: *she gave up smoking* →
            *she g___ u_ smoking*. The answer field itself cannot be the hint: chosen here, it
            gets a warning when you save, and the first letters are shown instead.
            """),
        example=_md("""
            Phrasal Verbs: choose **Meaning (vi)**. The *give up* card asked cued shows
            *Hint: từ bỏ* under the card; you recall *give up*, press **Show answer** and
            grade yourself (or [Auto Flip](term:auto_flip) does).
            """),
    ),
    "choices_field": SettingHelp(
        label="Choices field",
        what=_md("""
            Optional. A field holding wrong options for the **choice**
            [question format](term:question_format), written in one of three ways:

            - on one line, separated by two bars: `give in || give out || take up`;
            - one option per line;
            - JSON with an `options` list (the AnkiVocabulary quiz field works as is).

            The answer itself may be in the list; it is left out of the wrong options.
            """),
        effect=_md("""
            A card asked as choice shows its answer and three wrong options, in an order that
            stays the same while the card is on screen and changes from one review to the next.
            With fewer than three wrong options written, the rest are taken from the answers of
            the note type's other notes.

            **(none)**: every wrong option is another note's answer, the most confusable first
            (same first letter, same number of words, similar length). If the note type has
            fewer than four notes with an answer, the card is asked cued instead.
            """),
        example=_md("""
            Phrasal Verbs without a choices field: the *give up* card offers *give in*,
            *give out* and *give away* beside *give up*, picked from your other notes. With a
            Family field holding `give in || give out || take up` chosen here, those three are
            the options.
            """),
    ),
    "answer_mode": SettingHelp(
        label="Answer mode",
        what=_md("""
            How you answer this [note type](term:note_type)'s cards: **Type** the answer
            (the default), or **Say** it aloud. Choose Say for answers that are sentences you
            practise speaking, such as interview answers.
            """),
        effect=_md("""
            With **Say**, the [answer overlay](term:answer_overlay) changes two formats:

            - **produce**: no typing box. The panel asks you to say the answer aloud, then to
              show it. Nothing is measured: your own button grades the card, or
              [Auto Flip](term:auto_flip)'s Good.
            - **cued**: you say the whole answer from the hint, press **Show the missing
              parts**, untick the parts you did not say and press **Done**. The share you
              ticked grades the card, like a [template score](term:template_score): all of them
              is Good (Hard when slow), some is Hard, none is Again. When Auto Flip turns the
              card's question over by itself (its Auto mode), the cued card is asked hands-free
              instead: the hint, a pause, the answer, and nothing is measured. In Semi-auto
              mode you turn the question over yourself, so you are asked to mark it.

            **choice** stays the same. With **Type**, the panel works as described under
            [answer field](setting:answer_field).
            """),
        example=_md("""
            An interview note type with the answer *I start by listening first, then I propose
            one concrete fix* and the key phrases *listening first || one concrete fix*: on a
            cued day the hint reads *I start by l________ f____, then I propose o__ c_______
            f__*. You say the whole answer, show the missing parts, and untick *one concrete
            fix* because you said something else: 1 of 2 ticked, so the card is graded Hard.
            """),
    ),
    "cue_phrases_field": SettingHelp(
        label="Cue phrases field",
        what=_md("""
            Optional. A field listing the key phrases of the answer, written like a
            [choices field](setting:choices_field): `listening first || one concrete fix`, one
            per line, or JSON.
            """),
        effect=_md("""
            On a [cued](term:question_format) card, the hint becomes the answer itself with
            those phrases masked, so you recall the missing words while saying the whole
            answer. A phrase is found in any form (*gave up* for *give up*); a phrase the answer
            does not contain is skipped. A note where none is found uses the
            [cue field](setting:cue_field) or the first letters. With the
            [answer mode](setting:answer_mode) Say, the masked phrases are also the parts you
            tick after showing them.
            """),
        example=_md("""
            Answer *We shipped it in two weeks by cutting the scope early*, key phrases *two
            weeks || cutting the scope*: the hint is *We shipped it in t__ w____ by c______
            t__ s____ early*.
            """),
    ),
    "group_field": SettingHelp(
        label="Group field",
        what=_md("""
            Optional. A field whose value sorts the notes into groups: a section, a chapter, a
            lesson.
            """),
        effect=_md("""
            When the wrong options of a **choice** [question](term:question_format) come from
            other notes, the notes of the same group are used first, so the options look like the answer; other notes fill in
            when the group has too few. Notes with this field empty form no group.
            """),
        example=_md("""
            Interview notes with a Section field (*Behavioural*, *System design*): a
            behavioural answer is offered other behavioural answers as its wrong options, not
            a design step.
            """),
    ),
    "distinct_field": SettingHelp(
        label="Distinct field",
        what=_md("""
            Optional. A field whose value a wrong option must never share: a topic, the
            question itself.
            """),
        effect=_md("""
            A **choice** [question](term:question_format) never offers, as a wrong option, the
            answer of another note with the same value in this field. Use it when several notes answer the same question, so
            their answers are all right. Notes with this field empty keep nothing out. It
            cannot be the same field as the [group field](setting:group_field).
            """),
        example=_md("""
            Three notes on the topic *Why this role* each hold a good answer to it. With
            **Topic** as the distinct field, none of them is offered as a wrong option for
            another.
            """),
    ),
    "overlay": SettingHelp(
        label="Draw the overlay",
        what=_md("""
            Switches the [answer overlay](term:answer_overlay) on or off for this
            [note type](term:note_type), keeping the fields you chose.
            """),
        effect=_md("""
            On by default as soon as an [answer field](setting:answer_field) is chosen.
            Switch it off for a note type whose own [card templates](term:card_template)
            already ask in the right [question format](term:question_format), so the question
            is not asked twice. Stages, relation cards and grading from a template's own
            [score](term:template_score) keep working either way.
            """),
        example=_md("""
            The AnkiVocabulary sample's templates read the format themselves and draw their own
            options: leave this off for it. Your own Phrasal Verbs note type has plain
            templates: leave it on.
            """),
    ),
    "overlay_templates": SettingHelp(
        label="Overlay on this card type",
        what=_md("""
            One switch per [card template](term:card_template), beside its role: whether the
            [answer overlay](term:answer_overlay) is drawn on that card type's cards.
            """),
        effect=_md("""
            By default it is on for [core](term:core_card) and [truth](term:truth_card) card
            types and off for [relation](term:relation_card) and Not used ones, and it follows
            a role you change until you switch it yourself. A card whose front already has
            Anki's typing box gets no second box: when it is due for produce,
            Typing Accuracy measures that box and no panel is drawn.
            """),
        example=_md("""
            Phrasal Verbs: on for *Meaning → Phrasal* (Truth) and *Example sentence* (Core),
            off for *Same verb, other particles* (Relation) and *Listening* (Not used). Switch
            it off on *Example sentence* if that card should only be read and flipped.
            """),
    ),
}

_GLOSSARY = {
    "fsrs": TermHelp(
        title="FSRS",
        definition=(
            "The Free Spaced Repetition Scheduler, built into Anki (Deck options → Advanced → "
            "FSRS). It models your memory of each card with two numbers, "
            "[stability](term:stability) and [retrievability](term:retrievability), and picks "
            "the next due date from them."
        ),
        more=_md("""
            Memory Stages reads those two numbers; it does not change how FSRS schedules.

            FSRS-6 (current Anki) also learns how steep your
            [forgetting curve](term:forgetting_curve) is, per preset. Without FSRS (Anki's
            older SM-2 scheduler) a card has no stability, so the card's
            [interval](term:interval) stands in for it and the results are rougher.
            """),
    ),
    "stability": TermHelp(
        title="Stability (S)",
        definition=(
            "How long a memory lasts: the number of days after a review until your chance of "
            "recalling the card falls to 90 %. It grows each time you recall the card and "
            "shrinks when you forget it. Time away does not change it."
        ),
        more=_md("""
            S = 30 days means: 30 days after the last review, your
            [chance of recall](term:retrievability) is about 90 %. Anki shows it in the
            Browser's Card Info. A [lapse](term:lapse) lowers it; a Good or Easy
            [grade](term:grade) raises it.
            """),
    ),
    "retrievability": TermHelp(
        title="Retrievability (R), the chance of recall",
        definition=(
            "The chance that you would recall the card right now, from 0 to 1 (this window "
            "shows it as a percentage: 0.85 = 85 %). Close to 100 % just after a review, then "
            "falling every day until the next one."
        ),
        more=_md("""
            Every "recall" setting in this window is a bar on R. How fast R falls is set by
            the card's [stability](term:stability) and your
            [forgetting curve](term:forgetting_curve). A card with S = 30 days, decay 0.15:

            | Days since the last review | R |
            |---|---|
            | 1 | 99.5 % |
            | 30 | 90.0 % |
            | 60 | 84.7 % |
            | 180 | 74.5 % |

            Unlike the [interval](term:interval), R notices a break.
            """),
    ),
    "forgetting_curve": TermHelp(
        title="Forgetting curve and decay",
        definition=(
            "The shape of how your chance of recall falls over time. Its steepness is the "
            "decay: a small decay (about 0.15, typical of a trained FSRS-6 preset) is a flat "
            "curve, a large one (0.5) a steep one."
        ),
        more=_md("""
            Memory Stages uses the FSRS-6 curve: R = (1 + f · t / S) ^ (−decay), where t is the
            days since the last review and f is chosen so that R = 90 % when t = S. Anki stores
            the decay on each card. For a card without one (an older Anki, or a card FSRS has
            not seen), Memory Stages assumes 0.5, the FSRS-4.5 curve.

            The same card (S = 30 days) on the two curves:

            | Days away | R, decay 0.15 | R, decay 0.5 |
            |---|---|---|
            | 60 | 84.7 % | 82.5 % |
            | 180 | 74.5 % | 64.5 % |
            """),
    ),
    "desired_retention": TermHelp(
        title="Desired retention",
        definition=(
            "The chance of recall at which FSRS schedules the next review (Deck options; 90 % "
            "by default). A card reviewed on its due day therefore has R close to this value "
            "when it is shown."
        ),
        more=_md("""
            Compare Memory Stages's recall bars with it: a bar above your desired retention is
            met only by cards you review early, and a bar far below it only after you fall
            behind or take a break.
            """),
    ),
    "interval": TermHelp(
        title="Interval",
        definition=(
            "The number of days between a review and the next due date, chosen at the last "
            "review. Nothing lowers it while you are away, which is why Memory Stages does not "
            "use it to judge how well you know a word today."
        ),
    ),
    "lapse": TermHelp(
        title="Lapse (Again)",
        definition=(
            "Answering Again on a card in review: you forgot it. FSRS lowers its "
            "[stability](term:stability) and the card goes back to relearning "
            "([card states](term:card_states))."
        ),
        more=_md("""
            Memory Stages counts a card you failed today as shaky, whatever its numbers, until
            you recall it in a review or the day ends: it is at the meaning stage, asked as
            choice, and its word's relation cards are held back for the day.
            """),
    ),
    "card_states": TermHelp(
        title="Card states: new, learning, review, relearning",
        definition=(
            "Anki's card states. New: never studied. Learning: in its first short steps. "
            "Review: graduated, scheduled in days. Relearning: failed in review, back in short "
            "steps."
        ),
        more=_md("""
            Memory Stages treats new, learning and relearning cards, and cards you failed today,
            as not known yet: they are at the meaning [stage](term:stage) and asked as choice
            ([question format](term:question_format)), whatever their numbers.
            """),
    ),
    "grade": TermHelp(
        title="Grades: Again, Hard, Good, Easy",
        definition=(
            "The four answer buttons. Again: forgotten. Hard: recalled with real difficulty. "
            "Good: recalled. Easy: recalled without effort. FSRS updates the card's "
            "[stability](term:stability) from the grade."
        ),
    ),
    "stage": TermHelp(
        title="Stage: meaning, usage, transfer",
        definition=(
            "What a card's template should focus on, from the weakest memory to the strongest: "
            "meaning (the definition), usage (the word in an example sentence), transfer "
            "(harder prompts: a new context, relations, producing the word)."
        ),
        more=_md("""
            Worked out every time a card is shown, from its [stability](term:stability) and
            its [chance of recall](term:retrievability) right now:

            - **transfer**: stability and recall both reach the transfer bars;
            - **usage**: they reach the usage bars;
            - **meaning**: everything else, and always for new, learning and relearning cards
              and cards failed today.

            A [margin](term:hysteresis) keeps a card near a bar from switching every day.
            Because R falls during a break, a card goes back down by itself, unlike a rule
            based on the [interval](term:interval). The template receives it in
            [window.omniaMastery](term:omnia_mastery).
            """),
    ),
    "hysteresis": TermHelp(
        title="Hysteresis (the stage change margin)",
        definition=(
            "A buffer around a bar, so a value hovering near it does not switch back and "
            "forth. Like a thermostat that heats up to 21 °C but only starts again once the "
            "room is down to 19 °C."
        ),
        more=_md("""
            The margin is in percentage points: the difference between two percentages. A
            3-point margin around an 85 % bar means 88 % to move up and 82 % to stay, not 3 %
            of 85 %.
            """),
    ),
    "question_format": TermHelp(
        title="Question format: choice, cued, produce",
        definition=(
            "How a template should ask the card on screen. Choice: pick the answer from a few "
            "options. Cued: with a hint such as the first letter or a gap (hands-free: prompt, "
            "pause, answer). Produce: type or say it with no help."
        ),
        more=_md("""
            Chosen from the card's [chance of recall](term:retrievability) right now, so the
            question is hard enough to be worth answering and no harder: free recall of a word
            you have mostly lost only produces a failed card, and four choices for a word you
            know cold teach nothing. A template that cannot draw every format says so per note
            type: see [formats these cards can show](term:supported_formats).
            """),
    ),
    "supported_formats": TermHelp(
        title="Formats these cards can show",
        definition=(
            "The [question formats](term:question_format) a note type's templates can really "
            "draw, ticked under its card templates. All three by default. A card is always "
            "asked in one of the ticked formats."
        ),
        more=_md("""
            The format is first chosen from the card's
            [chance of recall](term:retrievability). When the templates cannot show it, the
            nearest ticked format is used instead: from choice one step up (cued, then
            produce), from produce one step down (cued, then choice). A cued card whose
            templates draw only choice and produce gets choice, the easier one: a question too
            easy costs one easy answer, one too hard a failed card. With one format ticked,
            every card is asked that way. The last ticked format cannot be unticked.

            Templates are told both: **format**, the one to show, and **format_wanted**, what
            the chance of recall alone suggests.

            Example: a Phrasal Verbs note type whose cards have no list of options ticks only
            cued and produce. A phrasal verb you have mostly forgotten (R = 60 %, which would
            be choice) is then asked cued: the first letter is shown, instead of a multiple
            choice the card cannot draw.
            """),
    ),
    "note_type": TermHelp(
        title="Note type",
        definition=(
            "The kind of note: its fields and its [card templates](term:card_template), such "
            "as AnkiVocabulary or a Phrasal Verbs note type of your own; any note type works. "
            "Memory Stages manages relation cards only for the note types you "
            "add in this window."
        ),
    ),
    "card_template": TermHelp(
        title="Card template",
        definition=(
            "The HTML that turns a note into one kind of card, such as word → meaning, meaning "
            "→ typed word or a synonym card. Each template makes one card per note. In this window each template gets "
            "a role: Core, Truth, Relation or Not used."
        ),
    ),
    "core_card": TermHelp(
        title="Core card",
        definition=(
            "A card that tests the word itself, such as word → meaning or a cloze of the "
            "example sentence. Until a [truth card](term:truth_card) has been reviewed, the "
            "weakest core card speaks for the word."
        ),
    ),
    "truth_card": TermHelp(
        title="Truth card",
        definition=(
            "The card where recall is really measured, usually the one where you type the answer "
            "(mean2word in AnkiVocabulary). The [word's strength](term:word_strength) is read from it."
        ),
        more=_md("""
            Why one card decides: cards studied hands-free with [Auto Flip](term:auto_flip)
            are graded Good by a timer, so their numbers say how often they were shown, not
            whether you recalled them. A truth card is also counted as a
            [core card](term:core_card). A note type you have never set up starts with its
            typing templates as Truth.
            """),
    ),
    "relation_card": TermHelp(
        title="Relation card",
        definition=(
            "A card about the word's neighbours: synonyms, antonyms, word family, phrasal "
            "verbs. Useful only once the word itself is secure, so Memory Stages keeps it "
            "[locked](term:unlock) until then."
        ),
        more=_md("""
            Studied too early, a relation card is noise that competes with the meaning for the
            same memory. Once released it is a normal card, except that it is
            [held back](term:hold_back) on a day the word is shaky.
            """),
    ),
    "word_strength": TermHelp(
        title="The word's strength",
        definition=(
            "How well the word as a whole is known: the lowest stability and chance of recall "
            "among its [truth cards](term:truth_card), or, while none has been reviewed, among "
            "its [core cards](term:core_card). It decides when relation cards unlock and when "
            "they are held back."
        ),
        more=_md("""
            New cards are left out while any card of the word has been studied, so adding a
            template later does not drag every word back to zero. Each card's own stage and
            format still follow that card's own numbers.
            """),
    ),
    "unlock": TermHelp(
        title="Lock and unlock",
        definition=(
            "Locked: Omnia has [suspended](term:suspend) the relation card and marked it as its "
            "own, so it is not shown. Unlocked: the card is active again and marked released; "
            "it arrives like any new card."
        ),
        more=_md("""
            Only a relation card that is new and not yet handled is ever locked; a card you have
            studied is never locked again. Omnia only unsuspends cards carrying its own mark: a
            card you suspended yourself is never touched. Switching Memory Stages off unsuspends
            everything it locked and removes its marks.
            """),
    ),
    "hold_back": TermHelp(
        title="Hold back",
        definition=(
            "On a day a released word is shaky, its relation cards due today are "
            "[buried](term:bury) until tomorrow. Nothing is rescheduled."
        ),
    ),
    "suspend": TermHelp(
        title="Suspend",
        definition=(
            "Anki's way of taking a card out of study until it is unsuspended (shown yellow in "
            "the Browser). Its scheduling is kept as it was."
        ),
    ),
    "bury": TermHelp(
        title="Bury",
        definition=(
            "Hide a card until tomorrow: Anki brings it back at the next day and its schedule is "
            "untouched. The Browser search is:buried lists buried cards."
        ),
    ),
    "check": TermHelp(
        title="Check",
        definition=(
            "When Memory Stages locks, unlocks and holds back relation cards: a couple of "
            "seconds after your profile opens, after every sync, and right after you answer a "
            "core or truth card (that word only)."
        ),
        more=_md("""
            Each check is one step in Edit → Undo, named "Omnia: Memory Stages". The changes an
            answer caused join the answer's own undo step, so one undo takes back both.
            """),
    ),
    "auto_flip": TermHelp(
        title="Auto Flip",
        definition=(
            "Omnia's hands-free study: the card plays its audio, flips and is graded Good on a "
            "timer. That Good says the card was shown, not that you recalled it."
        ),
    ),
    "template_score": TermHelp(
        title="Template score",
        definition=(
            "A template that runs its own quiz (choose the meaning, fill the gap) reports how "
            "many items you got right and how long it took. The card is then graded from that "
            "report instead of from the button press."
        ),
        more=_md("""
            Only a score sent by the reviewer's own card counts; one from the previewer or the
            card editor is ignored. A report is forgotten when the next card appears.
            """),
    ),
    "omnia_mastery": TermHelp(
        title="window.omniaMastery",
        definition=(
            "The object Memory Stages hands a card template on both sides of the card: its "
            "stage, question format, chance of recall and stability, and the word's stage and "
            "recall. A template reads it to decide what to show."
        ),
        more=_md("""
            It is missing in the card editor, the previewer, and when Memory Stages is off, so a
            template needs a fallback for those. Template authors: the Memory Stages guide lists
            every key.
            """),
    ),
    "answer_overlay": TermHelp(
        title="Answer overlay",
        definition=(
            "A panel Memory Stages draws under the card on the question side, asking in the "
            "card's [question format](term:question_format): buttons for choice, a hint for "
            "cued, a typing box (or a prompt to say it) for produce. It works with any note "
            "type: choose the field to recall, no template editing."
        ),
        more=_md("""
            The panel sits outside the card's own HTML, at the bottom of the card area, and
            never moves the card. A choice click or a typed answer is checked at once: the
            panel shows whether it was right and the answer, then turns the card over after
            about a second, and the card is graded from the result as a
            [template score](term:template_score) would be. While a choice or a typing box
            waits for you, [Auto Flip](term:auto_flip) does not turn the card over. A cued card
            is graded by you, or by Auto Flip; when the answers are said aloud, you mark the
            parts you said and that is the grade (unless Auto Flip, in its Auto mode, turns the
            question over by itself: it is then asked hands-free). A card type whose template
            runs its own quiz
            gets no panel. The panel is not drawn in the previewer or the card editor.
            """),
    ),
}

TEXT = HelpText(
    code="en",
    settings=_SETTINGS,
    glossary=_GLOSSARY,
    sections={
        "stages": (
            "Stages: what a card focuses on",
            "The stage tells a card's template what to show: the definition (meaning), an "
            "example sentence (usage) or harder prompts (transfer).",
        ),
        "format": (
            "Question format",
            "How a template should ask the card on screen: pick from choices, answer with a "
            "hint, or produce it yourself.",
        ),
        "relations": (
            "Relation cards: unlock & hold-back",
            "When a word's synonym, antonym and word-family cards become available, and when "
            "they wait a day.",
        ),
        "grading": (
            "Grading of interactive cards",
            "For card templates that run their own quiz and report the score.",
        ),
        "templates": (
            "Templates",
            "What Omnia tells your card templates.",
        ),
    },
    units={
        "days": " days",
        "percent": " %",
        "points": " pts",
        "seconds": " s",
        "words": " words",
        "switch": "",
    },
    ui={
        "window_title": "Memory Stages — settings",
        "heading": "Memory Stages",
        "intro": (
            "Card templates and relation cards follow how well you remember each card right "
            "now, not how long its interval is. Works with any note type: add it, then choose "
            "what each of its card templates is for (its role; a role is not a field). To have "
            "Memory Stages ask the question in a panel, pick which of your fields holds the "
            "answer under Answer overlay. Click a setting's name for a full explanation."
        ),
        "language": "Language:",
        "glossary_button": "Glossary",
        "note_types": "Note types",
        "note_types_hint": (
            "Listed note types are managed. Removing one keeps its roles for later."
        ),
        "note_types_search": "Search note types…",
        "note_types_add": "Add",
        "note_types_empty": "Search for a note type above to add it.",
        "note_types_remove": "Remove from the list",
        "note_types_missing_tip": (
            "This note type is not in this collection (renamed, deleted, or another "
            "device's). Its roles are kept."
        ),
        "templates": "Card templates and their roles",
        "no_templates": "This note type has no card templates here.",
        "no_note_type": "Select a note type on the left.",
        "formats_label": "Formats these cards can show",
        "roles_title": "The roles",
        "roles": _md("""
            - **[Core](term:core_card)**: tests the word itself (word → meaning, a cloze).
            - **[Truth](term:truth_card)**: the card you type; the word's strength is read
              from it.
            - **[Relation](term:relation_card)**: synonyms, antonyms, word family; locked until
              the word is secure.
            - **Not used**: left out of the word's strength.
            """),
        "role_core": "Core",
        "role_truth": "Truth (typed card)",
        "role_relation": "Relation",
        "role_unused": "Not used",
        "missing_suffix": " — not in this collection",
        "stale_suffix": " — not in this note type",
        "link_tip": "Click for a full explanation",
        "facts": "Now: {current} · Default: {default} · Stored as `{key} = {stored}`",
        "help_window": "Memory Stages — help",
        "back": "Back",
        "what": "What it is",
        "effect": "What it changes on your cards",
        "example": "Example",
        "terms": "Terms used",
        "related": "Related",
        "glossary_title": "Glossary",
        "glossary_intro": "Every term this window uses. Click one for its full entry.",
        "overlay_box": "Answer overlay",
        "overlay_hint": (
            "Memory Stages asks the question itself, in a panel under the card: no template "
            "editing. Choose the field to recall; the others are optional."
        ),
        "overlay_column": "Overlay",
        "field_none": "(none)",
        "cue_auto": "(none: first letters, g___ u_)",
        "choices_auto": "(none: other notes' answers)",
        "cue_phrases_auto": "(none: the cue field)",
        "group_none": "(none: all notes alike)",
        "distinct_none": "(none: nothing kept out)",
        "mode_type": "Type",
        "mode_say": "Say",
        "checks_title": "Check of this note type",
        "checks_none": "No problems found.",
        "save_check_title": "Memory Stages — check your setup",
        "save_check_intro": "Some settings look wrong:",
        "save_check_others": (
            "Note types you did not change (for information; they do not stop the save):"
        ),
        "save_anyway": "Save anyway",
        "go_back": "Go back",
        "warn_no_main": (
            "No card type is Truth or Core, so the note's strength has nothing "
            "to be read from."
        ),
        "warn_truth_untyped": (
            "The Truth card type \u201c{template}\u201d has no typing box, and "
            "Auto Flip grades its deck. It would be graded Good by the timer, which says "
            "nothing about recall."
        ),
        "warn_relation_main": (
            "The Relation card type \u201c{template}\u201d asks for the answer "
            "the same way as \u201c{main}\u201d. It looks like a main card: give it the Core "
            "or Truth role?"
        ),
        "warn_answer_missing": (
            "The answer field \u201c{field}\u201d is not a field of this note type."
        ),
        "warn_answer_empty": (
            "The answer field \u201c{field}\u201d is empty in {percent} % of the "
            "notes checked ({count} of {total}); those cards get no overlay."
        ),
        "warn_cue_is_answer": (
            "The cue field is the answer field \u201c{field}\u201d, so the hint "
            "would be the answer. The first letters are shown instead."
        ),
        "warn_cue_missing": (
            "The cue field \u201c{field}\u201d is not a field of this note type."
        ),
        "warn_choices_missing": (
            "The choices field \u201c{field}\u201d is not a field of this note " "type."
        ),
        "warn_overlay_cloze": (
            "This is a cloze note type: each card hides a different part of one field, which "
            "one answer field cannot hold. The overlay is not useful here; switch it off."
        ),
        "warn_template_reports": (
            "The card type \u201c{template}\u201d runs its own quiz and reports its score, so "
            "the overlay is not drawn on it (two quizzes would ask twice)."
        ),
        "warn_choices_unreadable": (
            "The choices field \u201c{field}\u201d cannot be read in {percent} % "
            "of the notes that fill it ({count} of {total}). Write the options as "
            "a || b || c, one per line, or JSON with an options list."
        ),
        "warn_cue_phrases_missing": (
            "The cue phrases field \u201c{field}\u201d is not a field of this note type."
        ),
        "warn_cue_phrases_unmatched": (
            "None of the phrases in \u201c{field}\u201d is found in the answer in {percent} % "
            "of the notes that fill it ({count} of {total}); those cards get the cue field or "
            "the first letters as their hint."
        ),
        "warn_group_missing": (
            "The group field \u201c{field}\u201d is not a field of this note type."
        ),
        "warn_distinct_missing": (
            "The distinct field \u201c{field}\u201d is not a field of this note type."
        ),
        "warn_group_is_distinct": (
            "\u201c{field}\u201d is both the group field and the distinct field, so the "
            "group is never used. Choose a different field for one of them."
        ),
        "warn_spoken_auto_flip": (
            "Answers are said aloud and Auto Flip, in its Auto mode, turns the questions of "
            "\u201c{template}\u201d over by itself. While it does, a cued card is asked "
            "hands-free and nothing measures it. To mark the parts you said, switch Auto Flip "
            "to Semi-auto mode, or pause it (Ctrl+J)."
        ),
    },
)
