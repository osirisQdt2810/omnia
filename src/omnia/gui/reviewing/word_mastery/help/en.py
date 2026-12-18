"""English texts of the Memory Stages settings page (see :mod:`.book` for the format).

Every R value quoted below was computed with the forgetting curve the plugin uses
(:class:`omnia.plugins.reviewing.word_mastery.stages.memory.Recall`). Change a default in
``stages/forms.py`` or ``stages/template_spec.py`` and the examples that quote it must change
with it.
"""

from __future__ import annotations

from textwrap import dedent

from omnia.gui.reviewing.word_mastery.help.book import HelpText, SettingHelp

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
        label="Cue penalties",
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
            clicking it: Voice Answer types it into the card's hidden box, and Answer Grading
            grades it as typed.
            """),
        effect=_md("""
            Its score × (1 − this). 0 (the default): none, so a perfect spoken answer can reach
            Easy. A click is never charged it.
            """),
        example=_md("""
            With 20 %: said perfectly (100 %), it scores 80 %: Good with the default marks.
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
            cue the box sits on the hint line. Say the answer and Voice Answer types it in.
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
        label="Front: ask from",
        what=_md("""
            Pairs of fields: at the [type level](terms.md#type-form), the front sometimes asks
            from the second field of one pair instead of the first ([swap](terms.md#swap)),
            with the answer hidden in it. You always answer the answer field: a swap only
            changes the clue the front shows. Only fields the front shows can be picked first,
            and only a field holding the same kind of content (text, audio, image) second.
            """),
        effect=_md("""
            With several pairs, each review that swaps picks one of the pairs whose second
            field the note fills, at random, each with the same chance. Fields that belong to
            it go along (Definition (audio) → Example 1 (audio)). Add as many pairs as you
            like; the answer field is never offered. Before a change is saved, each pair is
            tried on up to 20 of your notes: one that breaks the card or leaves its front blank
            is refused, and one where the answer still shows is a warning. An error in the
            template's own script cannot be seen this way.
            """),
        example=_md("""
            Definition → Example 1 and Definition → Example 2: a swapping review shows one of
            the two example sentences, the word hidden.
            """),
    ),
    "back_audio_swaps": SettingHelp(
        label="Back: play audio",
        what=_md("""
            Pairs of audio fields: at the [type level](terms.md#type-form), the back sometimes
            plays the second field of one pair instead of the first
            ([back audio](terms.md#back-audio)). Only audio the back plays can be picked
            first, and only another audio field second.
            """),
        effect=_md("""
            Each review that swaps picks one of the pairs whose second field the note fills,
            at random, each with the same chance; a note that leaves it empty plays the first.
            Before a change is saved, each pair is tried on up to 20 of your notes: one that
            breaks the card is refused.
            """),
        example=_md("""
            Definition (audio) → Example 1 (audio) and → Example 2 (audio): a word you can
            type plays one of its examples about 7 times in 10.
            """),
    ),
    "swap_share": SettingHelp(
        label="Swap share",
        what=_md("""
            The share of reviews at the [type level](terms.md#type-form) that swap: they use a
            pair's second field, the rest keep the first. Below the type level the first field
            is always used. The front and the back each decide on their own
            ([swap](terms.md#swap)).
            """),
        effect=_md("""
            0 % never swaps; 100 % always does, when a pair's second field is filled. The
            pick is fixed per review, so the question and the answer agree.
            """),
        example=_md("""
            70 %: 70 % of the reviews at the type level ask from Example 1 and 30 % keep the
            definition.
            """),
    ),
    "unlocks_after": SettingHelp(
        label="Opens after",
        what=_md("""
            This card stays locked in each note until that note's card of the chosen template
            is [secure](terms.md#secure) ([unlock chain](terms.md#unlock-chain)).
            """),
        effect=_md("""
            A note without that card leaves this one open. A loop is refused.
            """),
        example=_md("""
            wordweb after mean2word: the word web opens once you can type the word.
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
        "status_open": "● Always open",
        "status_waits": "🔒 Opens when {template} is secure",
        "status_open_count": "{open} of {total} notes open",
        "templates_title": "Card templates",
        "group_asking": "Asking",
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
        "swaps_title": "Swaps at the Type level",
        "swaps_note": "when the card reaches Type",
        "add_pair": "+ Add",
        "remove_pair": "Remove this pair",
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
        "warn_kind_mismatch": (
            "{template}: “{field}” holds another kind of content (text, audio, "
            "image) than “{source}”."
        ),
        "warn_field_empty_all": (
            "{template}: “{field}” is empty in every note checked."
        ),
        "warn_field_empty_some": (
            "{template}: “{field}” is empty in {percent} % of the notes checked "
            "({count} of {total}); those notes keep the original field."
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
        "warn_audio_not_on_back": (
            "{template}: “{field}” is not played on the back, so swapping its audio changes "
            "nothing."
        ),
        "warn_not_audio": (
            "{template}: “{field}” does not hold audio; the back swaps audio fields only."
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
        "warn_level_two_no_items": (
            "{template}: the Level 2 answer “{field}” lists no item in any note checked, so "
            "it is never asked."
        ),
    },
)
