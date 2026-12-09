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
            cards that wait for it in its note, and its back plays the strong
            [back audio](terms.md#back-audio).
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
    "audio_mid_stability_days": SettingHelp(
        label="Middle audio from stability",
        what=_md(f"""
            The [stability]({_SR}) a card needs before its back plays the middle
            [back audio](terms.md#back-audio), together with
            [Middle audio from recall](setting:audio_mid_retrievability).
            """),
        effect=_md("""
            Below it the back plays the first (weak) slot.
            """),
        example=_md("""
            With 4 days: a word you have reviewed twice plays Example 1 instead of the
            definition.
            """),
    ),
    "audio_mid_retrievability": SettingHelp(
        label="Middle audio from recall",
        what=_md(f"""
            The chance of recall right now ([retrievability]({_SR})) a card needs for the
            middle [back audio](terms.md#back-audio).
            """),
        effect=_md("""
            After a break the back goes back to the first slot by itself.
            """),
        example=_md("""
            With 80 %: two weeks away from a card with S = 4 days, it plays the definition
            again.
            """),
    ),
    "cue_penalties": SettingHelp(
        label="Cue penalties",
        what=_md("""
            How much a measured answer given with a hint loses, per
            [cue style](terms.md#cue-style) (see [cue penalty](terms.md#cue-penalty)).
            """),
        effect=_md("""
            A hint that gives more away counts for less: the score Typing Accuracy or Voice
            Answer measured is lowered before it becomes a grade.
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
    "slow_answer_ms": SettingHelp(
        label="Slow quiz answer",
        what=_md("""
            For a card template running its own quiz ([quiz score](terms.md#quiz-score)): all
            correct grades Good, or Hard when it took longer than this.
            """),
        effect=_md("""
            0: speed never matters.
            """),
        example=_md("""
            With 60 s: 4 of 4 right in 75 s grades Hard.
            """),
    ),
    "answer_field": SettingHelp(
        label="Answer field",
        what=_md("""
            The field this card asks you to recall ([answer field](terms.md#answer-field)).
            None: the card asks nothing itself, and only its back audio can change.
            """),
        effect=_md("""
            With one set, the card is asked as a [choice](terms.md#choice), a
            [cue](terms.md#cue) or typed, by its memory. A typing box is added when the template
            has none; your card templates are never changed.
            """),
        example=_md("""
            mean2word with Word: a new word shows four words to pick from.
            """),
    ),
    "answer_mode": SettingHelp(
        label="Answer by",
        what=_md("""
            Typing or saying the [answer field](terms.md#answer-field).
            """),
        effect=_md("""
            Typing: the typing box asks and Typing Accuracy measures it. Saying: no box; a
            [cue](terms.md#cue) hides the key phrases and you mark what you said.
            """),
        example=_md("""
            An interview answer is said: Saying.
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
    "cue_phrases_field": SettingHelp(
        label="Key phrases",
        what=_md("""
            For a spoken answer: a field listing the phrases a [cue](terms.md#cue) hides in the
            answer.
            """),
        effect=_md("""
            You say the whole answer, then tick the phrases you got.
            """),
        example=_md("""
            “root cause || rolled back”: those words are hidden in the answer shown.
            """),
    ),
    "group_field": SettingHelp(
        label="Group options by",
        what=_md("""
            Wrong options for a [choice](terms.md#choice) come from notes with the same value
            in this field first.
            """),
        effect=_md("""
            Options look alike, so you must recall rather than guess.
            """),
        example=_md("""
            Section: options come from the same interview section.
            """),
    ),
    "distinct_field": SettingHelp(
        label="Keep options apart by",
        what=_md("""
            A wrong option for a [choice](terms.md#choice) never shares this field's value with
            the card.
            """),
        effect=_md("""
            Notes on one topic often have answers that are also right.
            """),
        example=_md("""
            Topic: two answers about the same project are never offered together.
            """),
    ),
    "swap": SettingHelp(
        label="At type, ask from",
        what=_md("""
            In the [type form](terms.md#type-form), ask from another field some of the time
            ([swap](terms.md#swap)), with the answer hidden in it.
            """),
        effect=_md("""
            Fields that belong to it go along (Definition (audio) → Example 1 (audio)). A note
            whose other field is empty keeps the original.
            """),
        example=_md("""
            Definition → Example 1 at 70 %: about 7 reviews in 10 show the example sentence
            with the word hidden.
            """),
    ),
    "back_audio": SettingHelp(
        label="Back audio",
        what=_md("""
            For a card with no answer field: the audio its back plays, by how well the card is
            known ([back audio](terms.md#back-audio)): weak, middle, strong.
            """),
        effect=_md("""
            The audio fields of the chosen field play instead of the first one's.
            """),
        example=_md("""
            Definition, Example 1, Example 2: a secure word plays its second example.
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
            "When a card is asked as a choice, a cue or typed, when it is secure, and its "
            "back audio.",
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
        "seconds": " s",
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
        "opens_when": "🔒 opens when {template} is secure",
        "audio_weak": "weak",
        "audio_mid": "middle",
        "audio_strong": "strong",
        "share": "of reviews",
        "mask": "hide the answer",
        "advanced": "Advanced",
        "mode_type": "Typing",
        "mode_say": "Saying",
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
        "warn_back_without_answer": (
            "{template}: the back does not show the answer field “{field}”."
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
        "warn_swap_unswappable": (
            "{template}: “{field}” is only used in a typing box, a cloze or a "
            "condition on the front, which the swap leaves as it is."
        ),
        "warn_choices_unreadable": (
            "{template}: the choices field “{field}” cannot be read in {percent} % "
            "of the notes that fill it ({count} of {total}). Write the options as "
            "a || b || c, one per line, or JSON with an options list."
        ),
        "warn_cue_phrases_unmatched": (
            "{template}: none of the phrases in “{field}” is found in the answer in "
            "{percent} % of the notes that fill it ({count} of {total})."
        ),
        "warn_template_reports": (
            "{template} runs its own quiz and reports its score, so Memory Stages does not "
            "ask on it (two quizzes would ask twice)."
        ),
        "warn_overlay_cloze": (
            "This is a cloze note type: each card hides a different part of one field, which "
            "one answer field cannot hold."
        ),
        "warn_spoken_auto_flip": (
            "{template}: answers are said aloud and Auto Flip, in its Auto mode, turns the "
            "question over by itself, so nothing measures them. Switch Auto Flip to "
            "Semi-auto mode, or pause it (Ctrl+J)."
        ),
    },
)
