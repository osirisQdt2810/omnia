"""English texts of the Memory Stages settings page (see :mod:`.book` for the format).

Every R value quoted below was computed with the forgetting curve the plugin uses
(:class:`omnia.plugins.reviewing.memory_stage.asking.recall.Recall`). Change a default in
``asking/forms/`` or ``asking/template_spec.py`` and the examples that quote it must change
with it.
"""

from __future__ import annotations

from textwrap import dedent

from omnia.gui.reviewing.memory_stage.help.book import HelpText, SettingHelp

_SR = "../glossary/README.md#fsrs-stability-and-retrievability"


def _md(text: str) -> str:
    return dedent(text).strip()


_SETTINGS = {
    "choice_below": SettingHelp(
        label="Choice when recall is below",
        what=_md(f"""
            A card whose chance of recall right now ([retrievability]({_SR})) is below this is
            asked as a [choice](terms.md#choice): four options to pick from. New, learning and
            relearning cards, and cards you failed today, are always a choice.
            """),
        effect=_md("""
            **Raise it** to fall back to options sooner after a break; **lower it** to keep the
            hint or the typing box longer.
            """),
        example=_md("""
            With 70 %: a word you have not seen for eight months reads 65 % and comes back as
            four options; at 75 % it gets a hint.
            """),
    ),
    "type_stability_days": SettingHelp(
        label="Type from stability",
        what=_md(f"""
            The [stability]({_SR}) a card needs before it is asked in the
            [type form](terms.md#type-form): no hint, the answer typed (or said) from memory.
            The card also needs [Type from recall](setting:type_retrievability).
            """),
        effect=_md("""
            Below it the card is asked with a [cue](terms.md#cue). A higher value keeps the
            hint longer; a lower one asks you to produce the answer sooner.
            """),
        example=_md("""
            With 7 days: three days after learning a word (S = 2.3 days) you get a hint; two
            weeks later (S = 11 days) you type it.
            """),
    ),
    "type_retrievability": SettingHelp(
        label="Type from recall",
        what=_md(f"""
            The chance of recall right now ([retrievability]({_SR})) a card needs for the
            [type form](terms.md#type-form), together with
            [Type from stability](setting:type_stability_days).
            """),
        effect=_md("""
            After a break R falls: a card below this bar is asked with a hint again until a good
            review lifts it.
            """),
        example=_md("""
            With 85 %: a card with S = 46 days, two months after its last review, reads 85 %
            and is still typed.
            """),
    ),
    "unlock_stability_days": SettingHelp(
        label="Secure from stability",
        what=_md(f"""
            The [stability]({_SR}) that makes a card [secure](terms.md#secure), together with
            [Secure from recall](setting:unlock_retrievability). A secure card opens the
            cards that wait for it in its note.
            """),
        effect=_md("""
            A higher value keeps the next card of the [unlock chain](terms.md#unlock-chain)
            locked longer.
            """),
        example=_md("""
            With 21 days: a word reviewed well for about a month opens its next card.
            """),
    ),
    "unlock_retrievability": SettingHelp(
        label="Secure from recall",
        what=_md(f"""
            The chance of recall right now ([retrievability]({_SR})) a card needs to be
            [secure](terms.md#secure).
            """),
        effect=_md("""
            Keep it at or above [Hold back below](setting:hold_below), so a card that just
            opened is not held back the next day.
            """),
        example=_md("""
            With 85 %: a card with S = 30 days reviewed on its due day reads 90 %: secure.
            """),
    ),
    "daily_unlock_cap": SettingHelp(
        label="Notes unlocked per day",
        what=_md("""
            At most this many notes of this note type open a waiting card each day, the
            strongest first (see [unlock chain](terms.md#unlock-chain)).
            """),
        effect=_md("""
            A first run on a large collection does not flood your new cards. 0 opens nothing.
            """),
        example=_md("""
            With 10: 40 notes are ready today; 10 open now, the rest over the next days.
            """),
    ),
    "cue_penalties": SettingHelp(
        label="Cue score penalties",
        what=_md("""
            How much an answer given with a hint loses, per [cue style](terms.md#cue-style)
            (its Help deduction, see [cue penalty](terms.md#cue-penalty)).
            """),
        effect=_md("""
            A hint that gives more away counts for less: the score Answer Grading measures
            from your typed answer is lowered before it becomes a grade. Memory Stages itself
            grades nothing.
            """),
        example=_md("""
            Typed perfectly (100 %) with fill-blanks (5 %): 95 %. With Easy from 95 % that is
            Easy; with scramble (10 %) it is 90 %: Good.
            """),
    ),
    "hold_below": SettingHelp(
        label="Hold back below",
        what=_md(f"""
            An opened card whose prerequisite card's chance of recall
            ([retrievability]({_SR})) is lower than this, or which you just failed, is
            [held back](terms.md#hold-back) for the day.
            """),
        effect=_md("""
            It comes back tomorrow; nothing is rescheduled.
            """),
        example=_md("""
            With 80 %: after a month away a word reads 76 %; its synonym card waits a day.
            """),
    ),
    "release_to_front": SettingHelp(
        label="Unlocked cards go first",
        what=_md("""
            A card the [unlock chain](terms.md#unlock-chain) opens moves to the front of the
            new-card queue.
            """),
        effect=_md("""
            It comes up in your next session beside its note's other cards. Off: it keeps its
            place.
            """),
        example=_md("""
            A template added to 3,000 notes: its cards would otherwise wait behind every other
            new card.
            """),
    ),
    "choice_spoken_penalty": SettingHelp(
        label="Spoken answer at a choice: penalty",
        what=_md("""
            The Help deduction of an answer you SAY at a [choice](terms.md#choice) instead of
            clicking it, as Voice Answer grades it.
            """),
        effect=_md("""
            Voice Answer's score × (1 − this). 0 (the default): none, so a perfect spoken
            answer can reach Easy. A click is never charged it.
            """),
        example=_md("""
            With 20 %: said at 95 %, it scores 76 %: Hard with Voice Answer's default bands
            (Good from 80 %). The same answer clicked: 100 %, Good.
            """),
    ),
    "level_two_reward": SettingHelp(
        label="Level 2 reward",
        what=_md("""
            What an answer at a [Level 2](terms.md#level-2) round earns: asking one of the
            note's other answers is harder than asking its own, so each grader's score is
            lifted before it becomes a grade. Typed, chosen and spoken answers all earn it.
            """),
        effect=_md("""
            A score s (after any hint penalty) becomes **R + (1 − R) × s**, R being this
            reward. The reward fills part of what the score lacks: the lower the score, the
            more it adds, and a perfect answer stays 100 %. The lowest score is R, so with
            50 % a miss lands on Hard with the default bands instead of Again. 0: no reward.
            Each grader still grades by its own bands; no button is forced.
            """),
        example=_md("""
            With 50 %:

            | Measured | Graded at | Added |
            |---|---|---|
            | 100 % | 100 % | 0 |
            | 95 % | 97.5 % | +2.5 |
            | 75 % | 87.5 % | +12.5 |
            | 40 % | 70 % | +30 |
            | 0 % | 50 % | +50 |

            A synonym said at 79 % with a fill-blanks hint (5 %): 0.50 + 0.50 × 0.95 × 0.79 =
            87.5 %, Good. Without the reward it would be 75 %, Hard.
            """),
    ),
    "answer_field": SettingHelp(
        label="Answer field",
        what=_md("""
            The field this card asks you to recall ([answer field](terms.md#answer-field)).
            None: the card asks nothing itself, and only its swaps can change it.
            """),
        effect=_md("""
            With one set, the card is asked as a [choice](terms.md#choice), a
            [cue](terms.md#cue) or typed, by its memory, always in one box: the template's own
            typing box, else one added to the card (your card templates are never changed). At a
            cue the box sits on the hint line. Say the answer and Voice Answer types it in. A
            field listing several items (a || b, or a list) is one answer: shown with its items
            apart (a · b), and hinted item by item.
            """),
        example=_md("""
            mean2word with Word: a new word shows four words to pick from.
            """),
    ),
    "choices_field": SettingHelp(
        label="Choices from",
        what=_md("""
            A field holding wrong options for a [choice](terms.md#choice). None: the answers of
            other notes of this note type.
            """),
        effect=_md("""
            Written as a || b || c, one per line, or JSON with an options list.
            """),
        example=_md("""
            Word (quiz) holds “recover || resist || reside”.
            """),
    ),
    "cue_style": SettingHelp(
        label="Hint",
        what=_md("""
            How a [cue](terms.md#cue) hides the answer ([cue style](terms.md#cue-style)):
            fill blanks, first and last letter, first half, scramble, or Random.
            """),
        effect=_md("""
            Random picks one per review among those that suit the answer. Each style has its
            [cue penalty](terms.md#cue-penalty).
            """),
        example=_md("""
            resilient: fill blanks r e _ i _ _ e _ t; first half r e s i _ _ _ _ _.
            """),
    ),
    "group_field": SettingHelp(
        label="Group options by",
        what=_md("""
            A [choice](terms.md#choice)'s wrong options come first from the notes that share
            this field's value with the card asked, so the options are harder to tell apart.
            When that group has too few, the rest come from all the other notes. A note that
            leaves the field empty is in no group. Options written in **Choices from** are kept
            as written: only the ones added from other notes are grouped.
            """),
        effect=_md("""
            Options from the same group look alike: you have to recall the answer rather than
            rule out the ones that do not belong.
            """),
        example=_md("""
            `Topic`: a word whose Topic is "Health" gets its wrong options from the other
            "Health" words first, not from "Travel" or "Work".
            """),
    ),
    "distinct_field": SettingHelp(
        label="Keep options apart by",
        what=_md("""
            A [choice](terms.md#choice)'s wrong option never shares this field's value with
            the card asked, so an answer that is nearly right is never offered as a wrong one.
            A note that leaves the field empty keeps nothing apart. Options written in
            **Choices from** are kept as written: only the ones added from other notes are
            kept apart.
            """),
        effect=_md("""
            Words of one family, or notes on one topic, often have answers that would also be
            right; this keeps them out of each other's options.
            """),
        example=_md("""
            `Word (family)`: "resilient" and "resilience" both hold "resilient" there, so
            "resilience" is never offered as a wrong option for "resilient".
            """),
    ),
    "front_swaps": SettingHelp(
        label="Front swaps",
        what=_md("""
            Groups of fields: once the card reaches [Swap when](setting:swap_when), the front
            sometimes shows another field in place of one it shows ([swap](terms.md#swap)),
            with the answer hidden in it. You always answer the answer field: a swap only
            changes the clue the front shows. Any field may stand in for any other, whatever
            it holds. The arrow between two fields is a button: → puts the second in place of
            the first; ↔ swaps both ways, so each takes the other's place where the front
            shows it. **+** links another pair to the group: it is swapped whenever the group
            is, so a sentence and its audio change together.
            """),
        effect=_md("""
            With several groups, each review that swaps picks one of the groups whose second
            field the note fills, at random, each with the same chance, and swaps all its
            pairs. Two fields holding different kinds (text, audio, image) are said; inside an
            HTML tag or a script, where only one kind can work, they are refused. Before a
            change is saved, each group is tried on up to 20 of your notes: one that breaks the
            card or leaves its front blank is refused, and one where the answer still shows is
            a warning. An error in the template's own script cannot be seen this way.
            """),
        example=_md("""
            Definition → Example 1, with Definition (audio) → Example 1 (audio) linked: a
            swapping review shows the example sentence, the word hidden, and plays its audio.
            """),
    ),
    "back_swaps": SettingHelp(
        label="Back swaps",
        what=_md("""
            Groups of fields, as on the front, for the back: once the card reaches
            [Swap when](setting:swap_when), the back sometimes shows or plays another field in
            place of one it shows ([back audio](terms.md#back-audio) is the usual case). → puts
            the second in place of the first, ↔ swaps both ways, **+** links another pair that
            changes with it.
            """),
        effect=_md("""
            Each review that swaps picks one of the groups whose second field the note fills,
            at random, each with the same chance; a note that leaves it empty shows the first.
            The answer field may only change places (↔): the back always still shows the
            answer. Before a change is saved, each group is tried on up to 20 of your notes:
            one that breaks the card is refused.
            """),
        example=_md("""
            Example 1 (audio) ↔ Example 2 (audio): about 7 times in 10 the back plays the two
            examples the other way round, each once.
            """),
    ),
    "swap_share": SettingHelp(
        label="Swap share",
        what=_md("""
            The share of reviews that swap once the card reaches
            [Swap when](setting:swap_when): they use a pair's second field, the rest keep the
            first. Before that the first field is always used. The front and the back each
            decide on their own ([swap](terms.md#swap)).
            """),
        effect=_md("""
            0 % never swaps; 100 % always does, when a pair's second field is filled. The
            pick is fixed per review, so the question and the answer agree.
            """),
        example=_md("""
            70 %: 70 % of the reviews past Swap when ask from Example 1 and 30 % keep the
            definition.
            """),
    ),
    "swap_when": SettingHelp(
        label="Swap when",
        what=_md(f"""
            The memory a card needs before its swaps start: its [stability]({_SR}) and its
            chance of recall now. Until you set it here it follows the note type's **Type** line
            (the [type level](terms.md#type-form)) and changes with it; **Same as Type** links
            it again.
            """),
        effect=_md("""
            Below it the front and the back always show their first field. A new, learning or
            relearning card never swaps, and a [Level 2](terms.md#level-2) round never swaps,
            whatever its memory: it asks another answer, so its front stays as written.
            """),
        example=_md("""
            Type from S ≥ 7 days and R ≥ 85 %: a word typed well for a week starts showing
            example sentences. Set 2 days here and the examples come in after two days, while
            the card is still a cue.
            """),
    ),
    "unlocks_after": SettingHelp(
        label="Card order",
        what=_md("""
            Under the note type's **Unlocking**, each card template says what it opens after:
            it stays locked in each note until that note's card of the chosen template is
            [secure](terms.md#secure) ([unlock chain](terms.md#unlock-chain)). *Always open*:
            it never waits.
            """),
        effect=_md("""
            A note without that card leaves this one open. A loop is refused. Card templates
            that differ only in their number (Question 1, Question 2…) can be waited for
            together: *every Question card* opens it on the last of them to be secure. Each card
            template's tab shows its place: ● always open, 🔒 waiting, 🔓 open in some notes.
            """),
        example=_md("""
            wordweb opens after mean2word: the word web opens once you can type the word.
            """),
    ),
    "forms_choice": SettingHelp(
        label="Choice — pick from options",
        what=_md("""
            Whether this card template may be asked as a [choice](terms.md#choice): the answer
            among four options. One of its [form ticks](terms.md#form-ticks); the option beside
            it, **Choices from**, says where the wrong options come from at Level 1.
            """),
        effect=_md("""
            Unticked, a showing that calls for a choice is asked in the next harder ticked form
            (a cue, else typed), and only when none is ticked, in an easier one. The ticks hold
            at both [answer levels](terms.md#level-2).
            """),
        example=_md("""
            Choice unticked: a new card, which would be four options, shows a cue instead.
            """),
    ),
    "forms_cue": SettingHelp(
        label="Cue — answer from a hint",
        what=_md("""
            Whether this card template may be asked as a [cue](terms.md#cue): the answer with
            some letters hidden, in the [cue style](terms.md#cue-style) beside it (**Hint**).
            """),
        effect=_md("""
            Unticked, a showing that calls for a cue is typed, or with typing unticked too, a
            choice. A choice that cannot find three wrong options moves on to a cue when it is
            ticked.
            """),
        example=_md("""
            Cue unticked: a card halfway there (S = 3 days) is typed with no hint.
            """),
    ),
    "forms_type": SettingHelp(
        label="Type — answer with no help",
        what=_md("""
            Whether this card template may be asked in the [type form](terms.md#type-form): the
            answer typed (or said) with no hint. It is the hardest form.
            """),
        effect=_md("""
            Unticked, a strong card is asked in the nearest easier ticked form: a cue, else a
            choice. With no form ticked at all, Memory Stages asks nothing on the card: it shows
            as its template has it.
            """),
        example=_md("""
            Only Choice ticked: even a card known for months is four options.
            """),
    ),
    "answer_levels": SettingHelp(
        label="Answer levels",
        what=_md("""
            A card is asked at one of two levels. [Level 1](terms.md#level-1) asks its own
            answer field. Once it is strong, [Level 2](terms.md#level-2) asks one of the note's
            other answers instead (a synonym, an antonym, a collocation), each set up under the
            **Level 2** tab.
            """),
        effect=_md("""
            The tabs sit under **Answer** once the card has an answer field. Each level has
            its own form ticks: Level 1's with a choice's options and a cue's hint; Level 2's
            beside its entry, answers and ladder. A template with no Level 2 answers stays at
            Level 1. The swaps are a section of their own and never happen at Level 2.
            """),
        example=_md("""
            mean2word asks for the word; once it has lasted a month it may ask “a synonym of
            resilient” instead.
            """),
    ),
    "entry_stability_days": SettingHelp(
        label="Level 2 from",
        what=_md(f"""
            The [stability]({_SR}) a card needs before [Level 2](terms.md#level-2) asks it,
            together with the recall beside it. A new, learning or relearning card, or one
            failed today, never is.
            """),
        effect=_md("""
            Below it the card is asked at Level 1. A lapse (Again) sends it back there at once;
            its answers' ladders are kept for when it returns.
            """),
        example=_md("""
            With 30 days: a word you have typed well for a month and a half (S = 40 days)
            starts asking for its synonyms.
            """),
    ),
    "entry_retrievability": SettingHelp(
        label="Level 2 from recall",
        what=_md(f"""
            The chance of recall right now ([retrievability]({_SR})) a card needs for
            [Level 2](terms.md#level-2), together with
            [Level 2 from](setting:entry_stability_days).
            """),
        effect=_md("""
            After a break R falls: below this, the card is asked at Level 1 again until a good
            review lifts it.
            """),
        example=_md("""
            With 90 %: a card with S = 40 days reviewed on time reads about 90 %; two months
            late it reads 80 % and goes back to Level 1.
            """),
    ),
    "level_two_targets": SettingHelp(
        label="Level 2 answers",
        what=_md("""
            The labelled fields Level 2 may ask, at most five ([target](terms.md#target)). **+
            Add** asks for a label (it is shown on the card), then you pick the field and how
            its [items](terms.md#item) are read. Each row folds to its field, how many items the
            previewed note holds, and whether they have a sound.
            """),
        effect=_md("""
            Each Level-2 showing picks one of the answers this note fills, each with the same
            chance. One the note leaves empty is skipped; with all empty the card stays at
            Level 1. An item that is the card's own answer is never asked.
            """),
        example=_md("""
            Synonym (Synonyms) and Antonym (Antonyms): a note with both asks either, half the
            time each; a note without antonyms always asks a synonym.
            """),
    ),
    "target_label": SettingHelp(
        label="Label",
        what=_md("""
            What a Level-2 answer is called on the card: a badge over the question names what
            is asked ([target](terms.md#target)).
            """),
        effect=_md("""
            Shown on the front and the back. It changes nothing about how the card is graded.
            """),
        example=_md("""
            “Synonym”: the card shows the definition with a **Synonym** badge.
            """),
    ),
    "target_field": SettingHelp(
        label="Field",
        what=_md("""
            The field holding this Level-2 answer's [items](terms.md#item): one or many in one
            field (*tough, hardy, strong*).
            """),
        effect=_md("""
            A choice asks one item among other notes' items of the same field (never another of
            this note's); a cue hints one item; typing accepts any item of it.
            """),
        example=_md("""
            Synonyms holds “tough; hardy”: typed, either is right.
            """),
    ),
    "target_items": SettingHelp(
        label="Items",
        what=_md("""
            How the field is split into [items](terms.md#item). **Auto**: a list's entries,
            else the field split at the first of `;` `|` `·`, line breaks, commas (never inside
            parentheses). **Custom**: a regular expression (each match, or its first group) or
            your own Python class, an `ItemSplitter` with
            `def split(self, field: str) -> list[str]`.
            """),
        effect=_md("""
            A custom rule is checked on up to 20 of your notes before it is used (**Check**):
            the code must compile, define exactly one such class with that exact signature, and
            run on those notes in under 2 seconds. Python rules stay on this computer; another
            computer reads the field the Auto way, and so does a rule that fails on a card.
            """),
        example=_md("""
            “tough (adj), hardy; strong” → *tough (adj), hardy* and *strong* (the comma sits
            inside the first item, the `;` splits).
            """),
    ),
    "target_answer_part": SettingHelp(
        label="Answer part",
        what=_md("""
            Which part of each item is the answer ([answer part](terms.md#answer-part)); the
            rest is shown on the back as the item's details. **Auto**: the item without markup
            and list markers, a leading word class (*(v)*, *adj.*) dropped, cut at the first ` (`
            or `:`. **Custom**: a regular expression (its first match) or an `AnswerPicker` with
            `def pick(self, item: str) -> str | None`.
            """),
        effect=_md("""
            An item whose answer part is empty is skipped. Checked like Items before it is
            used.
            """),
        example=_md("""
            “bounce back (informal): to recover quickly” → *bounce back*.
            """),
    ),
    "target_sound_field": SettingHelp(
        label="Sound field",
        what=_md("""
            A field holding the items' audio clips (`[sound:…]`, `<audio>` or bare file names).
            The back plays only the asked [item](terms.md#item)'s clip: the file whose name holds
            the item's words as whole words.
            """),
        effect=_md("""
            Words are compared without case; a space matches `-` or `_`, and *note* never
            matches *noted*. Of several files, the one with the fewest other words wins. Where
            the back shows this field, it plays that one clip.
            """),
        example=_md("""
            Synonyms (audio) holds bounce_back.mp3 and rally.mp3: asked *bounce back*, the back
            plays bounce_back.mp3 only.
            """),
    ),
    "target_no_clip": SettingHelp(
        label="With no clip",
        what=_md("""
            What the back plays for an [item](terms.md#item) no clip of the Sound field matches:
            the item spoken with your TTS voice, or nothing.
            """),
        effect=_md("""
            A spoken item is made once, off the main thread, and kept in your media folder; the
            first time it may play when the answer shows, a moment late.
            """),
        example=_md("""
            *rally* has no clip: with **Speak with TTS** the back says “rally”.
            """),
    ),
    "move_up_after": SettingHelp(
        label="Move up after",
        what=_md("""
            How many right answers in a row move a Level-2 answer up its
            [ladder](terms.md#ladder): Level 1 → choice → cue → typed. Right is Good or Easy.
            """),
        effect=_md("""
            Each answer of a card climbs on its own. The count starts again after each move.
            """),
        example=_md("""
            With 1: a synonym picked right once is asked as a cue next time.
            """),
    ),
    "move_down_after": SettingHelp(
        label="Move down after",
        what=_md("""
            How many misses in a row move a Level-2 answer down its [ladder](terms.md#ladder):
            typed → cue → choice. A miss is Again or Hard.
            """),
        effect=_md("""
            A miss at the choice always sends it back to Level 1: showings that pick it then
            ask the card's own answer, and a right one moves it back up to the choice.
            """),
        example=_md("""
            With 2: a synonym typed wrong twice in a row is asked as a cue again.
            """),
    ),
    "level_two_preview": SettingHelp(
        label="Preview",
        what=_md("""
            A note of the note type, as Level 2 reads it: each answer's
            [items](terms.md#item), their answer parts, and their sound.
            """),
        effect=_md("""
            🔊 plays an item's clip, or speaks it when it has none and the answer says so. ↻
            shows another note. It follows your edit before it is saved.
            """),
        example=_md("""
            Synonym — Synonyms: *tough* 🔊, *hardy* 🔊.
            """),
    ),
}

TEXT = HelpText(
    code="en",
    settings=_SETTINGS,
    sections={
        "thresholds": (
            "Thresholds",
            "When a card is asked as a choice, a cue or typed, and when it is secure.",
        ),
        "templates": (
            "Card templates",
            "What each card asks, how, and what it waits for.",
        ),
        "global": (
            "Everywhere",
            "Settings every note type shares.",
        ),
    },
    units={
        "days": " days",
        "percent": " %",
        "notes": " notes",
        "switch": "",
    },
    ui={
        "window_title": "Memory Stages — settings",
        "heading": "Memory Stages",
        "intro": (
            "Each card is asked as your memory of it calls for: a choice while it is new or "
            "shaky, a hint in between, typed once it has lasted. Add a note type, then set "
            "each card template. Click a setting's name for a full explanation."
        ),
        "terms_button": "Terms",
        "note_types": "Note types",
        "note_types_hint": (
            "Listed note types are managed. Removing one keeps its setup for later."
        ),
        "note_types_search": "Search note types…",
        "note_types_add": "Add",
        "note_types_empty": "Search for a note type above to add it.",
        "note_types_remove": "Remove from the list",
        "note_types_missing_tip": (
            "This note type is not in this collection (renamed, deleted, or another "
            "device's). Its setup is kept."
        ),
        "missing_suffix": " — not in this collection",
        "stale_suffix": " — not in this note type",
        "no_note_type": "Select a note type on the left.",
        "no_templates": "This note type has no card templates here.",
        "facts": "Now: {current} · Default: {default} · Stored as `{key} = {stored}`",
        "help_window": "Memory Stages — help",
        "back": "Back",
        "what": "What it is",
        "effect": "What it changes on your cards",
        "example": "Example",
        "terms": "Terms used",
        "field_none": "(none)",
        "choices_auto": "(other notes' answers)",
        "always_open": "● always open",
        "status_open": "Always open",
        "status_waits": "Opens when {template} is secure",
        "status_open_count": "{open} of {total} notes open",
        "templates_title": "Card templates",
        "group_asking": "Asking",
        "group_forms_asked": "When each form is asked",
        "cue_penalties_title": "Cue score penalties",
        "card_order": "Card order",
        "card_order_hint": "What each card template opens after.",
        "always_open_choice": "always open",
        "opens_after": "opens after {template}",
        "every_card": "every {name} card",
        "level_one": "Level 1",
        "level_two": "Level 2",
        "answer_levels": "Answer levels",
        "group_answer": "Answer",
        "answer_field_label": "Answer field",
        "group_options_by": "Group options by",
        "keep_options_apart_by": "Keep options apart by",
        "group_forms": "Forms",
        "forms_hint": "Tick the forms Level 1 may ask this card in.",
        "forms_hint_two": "Tick the forms Level 2 may ask this card in.",
        "answer_none_hint": (
            "No answer field: Memory Stages asks nothing on this card; only its swaps below "
            "change it."
        ),
        "form_choice": "Choice — pick from options",
        "form_cue": "Cue — answer from a hint",
        "form_type": "Type — answer with no help",
        "choices_from": "Choices from",
        "hint_style": "Hint",
        "swap_share_label": "Swap share",
        "front_ask_from": "Front swaps",
        "back_play_audio": "Back swaps",
        "group_entry": "Entry",
        "entry_label": "Level 2 from",
        "entry_from_s": "Level 2 from stability",
        "entry_and_r": "Level 2 from recall",
        "group_answers": "Answers",
        "level_two_targets_label": "Level 2 answers",
        "add_target": "+ Add",
        "target_label_placeholder": "Label (e.g. Synonym)",
        "add_ok": "Add",
        "add_cancel": "Cancel",
        "targets_full": "Five answers at most.",
        "items_count": "{count} items",
        "sound_yes": "sound ✓",
        "sound_no": "no sound",
        "no_targets": "No Level 2 answers yet: the card stays at Level 1.",
        "remove_target": "Remove this answer",
        "target_label": "Label",
        "target_field": "Field",
        "target_items": "Items",
        "target_answer_part": "Answer part",
        "target_sound_field": "Sound field",
        "target_no_clip": "With no clip",
        "no_clip_tts": "Speak with TTS",
        "no_clip_none": "No sound",
        "rule_auto": "Auto",
        "rule_custom": "Custom",
        "rule_how": "Custom rule",
        "rule_regex": "Regex",
        "rule_python": "Python",
        "regex_items_placeholder": "Each match is an item, e.g. [^;,]+",
        "regex_answer_placeholder": "The first match is the answer, e.g. ^([^(:]+)",
        "code_missing": (
            "This code is not on this computer: the field is read the Auto way here."
        ),
        "check_code": "Check",
        "code_checked": "Checked and saved on this computer.",
        "rule_input": "Input:",
        "rule_output": "Output:",
        "rule_nothing": "(nothing)",
        "rule_another": "Another sample",
        "group_ladder": "Ladder",
        "move_up_after": "Move up after",
        "move_down_after": "Move down after",
        "right_in_a_row": "right in a row",
        "misses": "miss(es)",
        "group_preview": "Preview",
        "level_two_preview_label": "Preview",
        "preview_another": "Another note",
        "preview_no_note": "No note fills these answers yet.",
        "preview_none": "No item in this note.",
        "spoken_tip": "Spoken with your TTS voice",
        "play_item": "Play",
        "preview": "Preview",
        "preview_tip": "See a random card of this template asked review after review",
        "share": "of reviews",
        "mask": "hide the answer",
        "line_choice": "Choice",
        "line_type": "Type",
        "line_secure": "Secure",
        "line_secure_hint": "A secure card unlocks the next card of its note.",
        "line_daily_cap": "Notes unlocked per day",
        "when_r_below": "when R <",
        "from_s": "from S ≥",
        "and_r": "R ≥",
        "group_unlocking": "Unlocking",
        "all_note_types": "all note types",
        "swaps_title": "Swaps",
        "swap_when_label": "Swap when",
        "swaps_linked": "= the note type's Type line",
        "same_as_type": "Same as Type",
        "same_as_type_tip": "Follow the note type's Type thresholds again",
        "add_pair": "+ Add",
        "remove_pair": "Remove this pair",
        "one_way": "One way: the second field in place of the first. Click: both ways.",
        "both_ways": "Both ways: each in the other's place. Click: one way.",
        "link_pair": "Link a pair that is swapped with this one",
        "no_pairs": "none",
        "advanced": "Advanced",
        "style_random": "Random",
        "style_fill_blanks": "Fill blanks",
        "style_first_last": "First and last letter",
        "style_first_half": "First half",
        "style_scramble": "Scramble",
        "checks_title": "Check",
        "checks_none": "✓ no problems",
        "warn_field_missing": (
            "{template}: the field “{field}” is not a field of this note type."
        ),
        "warn_template_missing": (
            "{template} opens after “{after}”, which this note type does not have."
        ),
        "warn_unlock_cycle": (
            "The cards wait for each other in a loop ({templates}): none would ever open."
        ),
        "warn_swap_to_answer": (
            "{template}: the type form cannot ask from “{field}”, the answer "
            "field itself."
        ),
        "warn_kind_differs": (
            "{template}: “{field}” holds another kind of content (text, audio, "
            "image) than “{source}”; check the card shows it as you want."
        ),
        "warn_kind_in_markup": (
            "{template}: “{source}” is used inside an HTML tag or a script, where "
            "“{field}”, another kind of content, cannot work."
        ),
        "warn_field_empty_all": (
            "{template}: “{field}” is empty in every note checked."
        ),
        "warn_field_empty_some": (
            "{template}: “{field}” is empty in {percent} % of the notes checked "
            "({count} of {total}); those notes keep the original field."
        ),
        "warn_answer_empty_all": (
            "“{field}” is empty in every note checked: pick the field that holds the answer, "
            "or (none)."
        ),
        "warn_answer_empty_some": (
            "“{field}” is empty in {count} of {total} notes checked; Memory Stages asks "
            "nothing on those cards."
        ),
        "warn_mask_unmatched": (
            "{template}: the answer is not found in “{field}” in {percent} % of "
            "the notes checked ({count} of {total}), so it cannot be hidden there."
        ),
        "warn_render_failed": (
            "{template}: asking from “{field}” breaks the card's front in {count} of "
            "{total} notes tried."
        ),
        "warn_front_empty": (
            "{template}: asking from “{field}” leaves the card's front blank in {count} of "
            "{total} notes tried."
        ),
        "warn_front_unmasked": (
            "{template}: the answer still shows on the front when it asks from “{field}”, "
            "in {count} of {total} notes tried."
        ),
        "warn_back_render_failed": (
            "{template}: playing “{field}” on the back breaks the card in {count} of "
            "{total} notes tried."
        ),
        "warn_swap_not_on_front": (
            "{template}: “{field}” is not shown on the front (or only in a typing box, a "
            "cloze or a condition), so asking from another field changes nothing."
        ),
        "warn_swap_not_on_back": (
            "{template}: “{field}” is not shown on the back (or only in a condition), so "
            "swapping it changes nothing."
        ),
        "warn_choices_unreadable": (
            "{template}: the choices field “{field}” cannot be read in {percent} % "
            "of the notes that fill it ({count} of {total}). Write the options as "
            "a || b || c, one per line, or JSON with an options list."
        ),
        "warn_template_reports": (
            "{template} runs its own quiz and reports it, so Memory Stages does not ask on it "
            "(two quizzes would ask twice)."
        ),
        "warn_answers_not_graded": (
            "{template}: Answer Grading is off, so typed and chosen answers on this card type "
            "are not graded: your own press grades it."
        ),
        "warn_overlay_cloze": (
            "This is a cloze note type: each card hides a different part of one field, which "
            "one answer field cannot hold."
        ),
        "warn_regex_invalid": (
            "{template}: a Regex rule of the Level 2 answer “{field}” is not a valid regular "
            "expression."
        ),
        "warn_answer_looks_like_id": (
            "{template}: its answer field “{field}” holds ids such as “{example}”, not "
            "answers; they would be offered as choices. Pick the field that holds the answer, "
            "or (none)."
        ),
        "warn_level_two_no_items": (
            "{template}: the Level 2 answer “{field}” lists no item in any note checked, so "
            "it is never asked."
        ),
    },
)
