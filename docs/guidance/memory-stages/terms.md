# Memory Stages terms

The words Memory Stages' page and guide use, each explained once, as **What it is**, a picture
where one helps, and an **Example**. Words Anki and other features share (stability,
interval, note type…) are in the shared [glossary](../glossary/README.md).

## Answer forms

### Answer field

**What it is**

The field a card template asks you to recall, set per card template on Memory Stages' page. A
template with one is asked as a [choice](#choice), a [cue](#cue) or in the [type form](#type-form);
one without asks nothing itself, and only its [swaps](#swap) and [back audio](#back-audio) can
change it.

**Example**

*mean2word* asks for *Word*; *word2mean* shows the word and asks nothing.

### Choice

**What it is**

The answer form for a card that is new, being learned, failed today, or whose chance of recall has
fallen low: four options. A click marks it right (Good) or wrong (Again) on the spot.

**Example**

A new word shows *resilient*, *reside*, *resist* and *recover*; you click *resilient*: Good.

### Cue

**What it is**

The answer form between a choice and the type form: the answer shown with some letters hidden, in
the card template's [cue style](#cue-style). You type (or say) the whole answer.

**Example**

`r e _ i _ _ e _ t` below the typing box.

### Cue style

**What it is**

How a cue hides the answer: fill blanks, first and last letter, first half, or scramble. Random,
the default, picks one per review among those that suit the answer (a 3-4 letter answer never gets
first half or scramble).

**Example**

*bounce back* with first and last letter: `b _ _ _ _ e   b _ _ k`.

### Cue penalty

**What it is**

What a measured answer given with a cue loses, by its cue style: 3 % for first and last letter, 5 %
for fill blanks, 8 % for first half, 10 % for scramble (you can change them).

**Example**

Typed perfectly with fill blanks: 95 %. If Easy starts at 95 % that is Easy; with scramble, 90 %:
Good.

### Type form

**What it is**

The answer form for a card whose memory has lasted (7 days' stability) and still holds (85 %
recall): no hint, the answer typed or said from memory. Some of the time it is asked from another
field (a [swap](#swap)) and its back plays other audio ([back audio](#back-audio)). A card that
asks nothing itself reaches this level by the same test, for its swaps.

**Example**

Two weeks after learning *resilient* you type it from its definition.

### Swap

**What it is**

Once a card reaches the type form, asking from another field than the template's own, a share of
the reviews (**Swap share**, 70 % by default), with the answer hidden in it. You list pairs of
fields per card template under **Front: ask from**; a review that swaps picks one pair at random
among those whose second field the note fills. Its companion fields go along. Your card template
is never changed.

**Example**

Definition → Example 1 and Definition → Example 2 at 70 %: *She was ______ after the loss*, or the
second example, instead of the definition.

### Back audio

**What it is**

Other audio a card's back plays instead of its own, once the card reaches the
[type form](#type-form), a share of the reviews: pairs of audio fields you list per card template
under **Back: play audio**, one picked at random. Any card template can have them.

**Example**

Definition (audio) → Example 1 (audio) and → Example 2 (audio): a word you can type plays one of
its examples about 7 times in 10, the definition otherwise.

## The unlock chain

### Secure

**What it is**

A card known well enough to open the cards that wait for it: 21 days' stability and an 85 % chance
of recall by default.

**Example**

A word reviewed well for about a month is secure.

### Unlock chain

**What it is**

Which card template of a note waits for which: a template that opens after another stays locked
(suspended and marked) in each note until that note's card of the other template is
[secure](#secure). At most 10 notes a day open, the strongest first. A note without the other card
leaves the waiting one open.

**Example**

*mean2word* opens after *word2mean*, *wordweb* after *mean2word*.

### Hold back

**What it is**

On a day the card a released card waits for is shaky, the released card is, if due today, [buried](../glossary/README.md#buried) until tomorrow; nothing is
rescheduled. Shaky means its chance of recall is under **Hold back below** (80% by default)<!-- setting: word_mastery.hold_below -->,
it is learning or relearning, or you failed it today (a [lapse](../glossary/README.md#lapse)).

**Example**

After four months away, *resilient*'s Card 1 (S = 30 days) reads R = 78.4%: its Card 2 due today
waits until tomorrow, on the same due date.

## Templates

### Quiz score

**What it is**

What a Memory Stages quiz reports when you answer it: how many parts you got right, out of how
many, and how long you took. It comes from a spoken [cue](#cue) you mark yourself, or from a card
template that runs a quiz and sends its score with
`pycmd("omnia:word_mastery:score:<right>:<total>:<ms>:<card id>")`. The card is graded from it
instead of from the button you press, and never Easy: a quiz is a recognition test at best. Only a
score from the reviewer's own card counts (not the previewer's or the card editor's), and it is
forgotten when the next card appears.

![A Memory Stages quiz: the meaning, and four choices under it](../glossary/images/03-quiz.png)

**Example**

All right → Good (Hard when slower than **Slow quiz answer**, 60 s by default)<!-- setting: word_mastery.slow_answer_ms -->, some right → Hard, none →
Again. A synonym quiz with all 3 right in 75 seconds: Hard.

### window.omniaCard

**What it is**

What Omnia hands a card template on both sides of the card in the reviewer: the card's id and how
many times it has been answered (`card_id`, `reps`). A template sends the id back with its quiz
score, and can rotate what it asks by the count. It says nothing about Memory Stages: the form a
card is asked in is drawn by Memory Stages itself. It is missing in the card editor and the
previewer, so a template needs a fallback there.

**Example**

AnkiVocabulary's *wordweb* picks which synonyms to ask by `reps`, so the next review asks others.
