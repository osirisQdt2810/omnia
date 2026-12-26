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
change it. A field listing several items (*a || b*, or a bulleted list) is one answer: shown with
its items apart (*a · b*), and hinted item by item.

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
the card template's [cue style](#cue-style), with the box to answer in right on the hint line. You
type (or say) the whole answer there.

**Example**

`r e _ i _ _ e _ t` and the box beside it.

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

Once a card reaches the type form, showing another field in place of one the template shows, a
share of the reviews (**Swap share**, 70 % by default), with the answer hidden in it when it holds
text and **hide the answer** is on. You list groups per card template under **Front swaps**: a
pair (→ one way, ↔ both ways, each in the other's place) and the pairs linked to it with **+**,
which swap with it (a sentence and its audio). A review that swaps picks one group at random among
those whose second field the note fills. Any field may stand in for any other. Your card template
is never changed.

**Example**

Definition → Example 1 and Definition → Example 2 at 70 %: *She was ______ after the loss*, or the
second example, instead of the definition.

### Back audio

**What it is**

Other audio a card's back plays instead of its own, once the card reaches the
[type form](#type-form), a share of the reviews: groups you list per card template under **Back
swaps**, one picked at random; a back swap may show any other field too, but the answer field
only ever changes places with another (↔). Any card template can have them.

**Example**

Definition (audio) → Example 1 (audio) and → Example 2 (audio): a word you can type plays one of
its examples about 7 times in 10, the definition otherwise.

### Form ticks

**What it is**

The forms a card template may be asked in, ticked under **Forms**: choice, cue, type. When a
review calls for a form that is not ticked, the next harder ticked form is used, else the nearest
easier one; with none ticked, Memory Stages asks nothing on the card.

**Example**

Choice unticked: a new card shows a cue instead of four options.

## Answer levels

### Level 1

**What it is**

The level every card starts at: it asks the card template's own answer field, in the form its
memory calls for (choice, cue or type).

**Example**

*mean2word* shows the definition and asks for *resilient*.

### Level 2

**What it is**

The level a strong card reaches (by default stability of 30 days and recall of 90 %): it asks one
of the note's other answers instead, a [target](#target), each with a [ladder](#ladder) of its
own. A lapse brings the card back to Level 1.

**Example**

*mean2word* shows the definition with a **Synonym** badge and asks for *tough* or *hardy*.

### Target

**What it is**

One labelled answer Level 2 may ask: a label shown on the card, a field of [items](#item), how
they are read, and a Sound field for their clips. A card template has at most five.

**Example**

Synonym (field *Synonyms*), Antonym (field *Antonyms*).

### Item

**What it is**

One answer a target's field lists: *tough, hardy; strong* holds three. Typing accepts any of
them; a choice or a cue asks one, pinned for that review.

**Example**

Asked a synonym of *resilient* by typing, *hardy* is right and so is *tough*.

### Answer part

**What it is**

The part of an item that is the answer; the rest are its details, shown on the back with it.

**Example**

“bounce back (informal): to recover quickly” → *bounce back*.

### Ladder

**What it is**

Where one target of a card stands at Level 2: choice, cue or typed (or back at Level 1 after a
miss at the choice). Right answers in a row move it up, misses in a row move it down; it is kept
in the card's own data, so each target of each card climbs on its own and a lapse does not lose
it.

**Example**

Synonyms picked right once move up to a cue, while the same card's antonyms are still a choice.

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
[secure](#secure). It can wait for several at once, when their names differ only in their number
(*every Question card*): it opens with the last of them, and one you suspend yourself is not waited for. At most 10 notes a day open, the strongest first. A note without the other card
leaves the waiting one open.

**Example**

*mean2word* opens after *word2mean*, *wordweb* after *mean2word*.

### Hold back

**What it is**

On a day the card a released card waits for is shaky, the released card is, if due today, [buried](../glossary/README.md#buried) until tomorrow; nothing is
rescheduled. Shaky means its chance of recall is under **Hold back below** (80% by default)<!-- setting: memory_stage.hold_below -->,
it is learning or relearning, or you failed it today (a [lapse](../glossary/README.md#lapse)).

**Example**

After four months away, *resilient*'s Card 1 (S = 30 days) reads R = 78.4%: its Card 2 due today
waits until tomorrow, on the same due date.

## Templates

### window.omniaCard

**What it is**

What Omnia hands a card template on both sides of the card in the reviewer: the card's id and how
many times it has been answered (`card_id`, `reps`). A template sends the id back with its quiz
score, and can rotate what it asks by the count. It says nothing about Memory Stages: the form a
card is asked in is drawn by Memory Stages itself. It is missing in the card editor and the
previewer, so a template needs a fallback there.

**Example**

AnkiVocabulary's *wordweb* picks which synonyms to ask by `reps`, so the next review asks others.
