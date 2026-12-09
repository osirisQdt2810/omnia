# Memory Stages terms

The words Memory Stages' page and guide use, each explained once, as **What it is**, a picture
where one helps, and an **Example**. Words Anki and other features share (stability,
interval, note type…) are in the shared [glossary](../glossary/README.md).

## Roles

### Role

**What it is**

What a card template is for, set for each template of a note type on Memory Stages' page:
**Core**, **Truth**, **Relation** or **Not used** (left out of the word's strength). A role is not a
field: your note type needs no field called Core or Truth. A note type you have never set up starts
with its typing templates as Truth and the others as Core.

![Card templates and their roles: Meaning → Word as Truth, Synonym as Relation](images/02-roles.png)

**Example**

*Vocab* has two templates: *Meaning → Word* is **Truth (typed card)**, *Synonym* is **Relation**.

### Core card

**What it is**

A card that tests the word itself, such as word → meaning or a cloze of the example sentence. Until
a [truth card](#truth-card) has been reviewed, the weakest core card speaks for the
[word's strength](#word-strength).

![A core card: AnkiVocabulary's word2mean, resilient and its meaning](images/08-meaning-stage.png)

**Example**

*resilient* → *able to recover quickly after something difficult* is a core card.

### Truth card

**What it is**

The card where recall is really measured, usually the one you type the answer on (*mean2word* in
AnkiVocabulary). The [word's strength](#word-strength) is read from it. One card decides because a
card studied hands-free with [Auto Flip](../auto-flip/README.md) is graded Good by a timer: its numbers say how
often it was shown, not whether you recalled it. A truth card also counts as a
[core card](#core-card).

![The truth card asked to produce: an empty typing box for the word](images/07-produce.png)

**Example**

*Meaning → Word* shows *able to recover quickly after something difficult*, and you type
*resilient*.

### Relation card

**What it is**

A card about the word's neighbours: synonyms, antonyms, word family, phrasal verbs. Studied too
early, it is noise that competes with the meaning, so Memory Stages keeps it
[locked](#lock-and-unlock) until the word is secure. Once released it is a normal card, except that
it is [held back](#hold-back) on a day the word is shaky.

![AnkiVocabulary's wordweb card: a synonym, an antonym and a word family to pick](images/09-relation-card.png)

**Example**

*Synonym* asks *resilient ≈ ?* for *hardy*. It stays suspended until the truth card reaches 21 days
and 85%.

### Word strength

**What it is**

How well the word as a whole is known: the lowest stability and chance of recall among its
[truth cards](#truth-card), or, while none has been reviewed, among its [core cards](#core-card). It
decides when [relation cards](#relation-card) unlock and when they are held back. New cards are left
out once any card of the word has been studied, so adding a template later does not drag every word
back to zero. Each card's own stage and format still follow that card's own numbers.

**Example**

*resilient*'s truth card has S = 32 days and R = 95%: so has the word.

## Stages and questions

### Stage

**What it is**

What a card's template should focus on, from the weakest memory to the strongest: **meaning** (the
definition), **usage** (the word in an example sentence) and **transfer** (harder prompts: a new
context, the word's relations, producing it). Worked out each time the card is shown, from its
[stability and retrievability](../glossary/README.md#fsrs-stability-and-retrievability): transfer from
**Transfer stage: stability at least** (21 days by default) and
**Transfer stage: recall at least** (85% by default), usage from
**Usage stage: stability at least** (4 days by default) and
**Usage stage: recall at least** (80% by default), meaning for the rest. Because R falls during a break, a card
goes back down by itself, unlike a rule based on the [interval](../glossary/README.md#interval). Memory Stages tells the
template the stage ([window.omniaMastery](#windowomniamastery)); the template decides what to show.

![An AnkiVocabulary card at the meaning stage: the definition in the highlighted block](images/08-meaning-stage.png)

**Example**

A new word shows its definition (meaning). Reviewed on its due day with S = 9 days and R ≈ 90%, it
shows an example sentence (usage). Three months later R is 69.6%: back to the definition.

### Stage change margin

**What it is**

A buffer around the recall bars, so a card hovering near one does not switch [stage](#stage) back
and forth on alternate days. It is measured from the stage the card showed the last time you
answered it: to climb, R must reach the bar plus the margin; to stay or come back down, the bar
minus the margin (**Stage change margin**, 3 points by default). It is in
percentage points: 3 points around an 85% bar mean 88% and 82%, not 3%
of 85%. A thermostat works the same way: it heats up to 21 °C, and starts again only once the room
is down to 19 °C.

**Example**

With the defaults (transfer 85%, margin 3 points), a card with S = 30 days that showed transfer keeps
it until R drops under 82%, 81 days after its review; with no margin it would drop at 85%, after 58.

### Question format

**What it is**

How the card on screen is asked: **choice**, pick the answer from a few options; **cued**, with a
hint such as the first letters or a gap (hands-free: the prompt, a pause, the answer); **produce**,
type or say it with no help. Chosen from the card's
[retrievability](../glossary/README.md#fsrs-stability-and-retrievability) right now, so the question is hard enough to be
worth answering and no harder: choice under **Cued question from recall** (75% by default),
cued up to **Free recall from recall** (90% by default), produce from there. New,
learning and relearning cards and cards failed today are always asked as a choice. The
[answer overlay](#answer-overlay), or your own template, draws it.

![The question with the hint "r________" and Show answer](images/06-cued.png)

**Example**

A card with S = 30 days: on its due day R ≈ 90%, produce; after 45 days 87%, cued; after 6 months
74.5%, choice.

### Formats these cards can show

**What it is**

The [question formats](#question-format) a note type's templates can really draw, ticked under its
card templates on Memory Stages' page; all three by default. A card is always asked in a ticked
format: when the one its chance of recall asks for is not ticked, the nearest ticked one is used,
from choice one step up (cued, then produce), from produce one step down (cued, then choice). A cued
card whose templates draw only choice and produce gets choice, the easier one. The last ticked
format cannot be unticked. Templates are told both: **format**, the one to show, and
**format_wanted**, what the chance of recall alone suggests.

![Formats these cards can show, under the card templates: choice, cued and produce ticked](images/02-roles.png)

**Example**

A Phrasal Verbs note type with no list of options ticks only cued and produce. A phrasal verb you
have mostly forgotten (R = 60%, a choice) is asked cued: its first letters.

### Answer overlay

**What it is**

A panel Memory Stages draws under the card on the question side, asking in the card's
[question format](#question-format): buttons for choice, a hint for cued, a typing box (or a prompt
to say it) for produce. It works with any note type: choose the field that holds the answer, no
template editing. A choice or a typed answer is checked at once, the card turns over about a second
later, and it is graded from the result as a [quiz score](#quiz-score). While a choice or a typing
box waits, [Auto Flip](../auto-flip/README.md) does not turn the card over. A card type whose template runs its
own quiz gets no panel, and the previewer and the card editor show none.

![The question with four buttons: a wrong pick red, "resilient" green](images/05-choice.png)

**Example**

*Vocab* with **Answer field** *Word*: a weak card shows four words under it. You click *resilient*,
it turns green, and the card is graded Good.

### Quiz score

**What it is**

What a Memory Stages quiz reports when you answer it: how many parts you got right, out of how
many, and how long you took. It comes from Memory Stages' [answer overlay](#answer-overlay), or from
a card template that runs a quiz and sends its score
([Memory Stages for template authors](templates.md)). The card is graded from it
instead of from the button you press, and never Easy: a quiz is a recognition test at best. Only a
score from the reviewer's own card counts (not the previewer's or the card editor's), and it is
forgotten when the next card appears.

![A Memory Stages quiz: the meaning, and four choices under it](../glossary/images/03-quiz.png)

**Example**

All right → Good (Hard when slower than **Slow answer after**, 60 s by default)<!-- setting: word_mastery.slow_answer_ms -->, some right → Hard, none →
Again. A synonym quiz with all 3 right in 75 seconds: Hard.

### window.omniaMastery

**What it is**

What Memory Stages hands a card template on both sides of the card: its [stage](#stage),
[question format](#question-format), chance of recall and stability, and the word's stage and
recall. A template reads it to decide what to show. It is missing in the card editor, the previewer
and while Memory Stages is off, so a template needs a fallback for those. Every key:
[Memory Stages for template authors](templates.md).

**Example**

AnkiVocabulary's *word2mean* moves its highlighted block from the definition to Example 1 to
Example 2 as the card goes from meaning to usage to transfer.

## Locking relation cards

### Lock and unlock

**What it is**

Locked: Omnia has [suspended](../glossary/README.md#suspended) a [relation card](#relation-card) and marked it as its
own, so it is not shown. Unlocked: the card is active again, marked released, and arrives like any
new card. A word unlocks once its [word strength](#word-strength) is secure:
**Unlock relations: word stability at least** (21 days by default) and
**Unlock relations: word recall at least** (85% by default), nothing
learning or failed today. The strongest go first, at most
**Words unlocked per day** (10 by default).
Only a new relation card is ever locked: one you studied is never locked again, and one you
suspended yourself is never touched. Switching Memory Stages off unsuspends all it locked.

![The Browser: each word's Synonym card suspended, in yellow, until the word is secure](../glossary/images/16-suspended.png)

**Example**

*resilient*'s truth card reaches S = 32 days: the [check](#relation-check) right after your answer
unlocks its synonym card, which comes up with your new cards.

### Hold back

**What it is**

On a day a released word is shaky, its relation cards due today are [buried](../glossary/README.md#buried) until
tomorrow; nothing is rescheduled. Shaky means the [word's strength](#word-strength) reads a chance
of recall under **Hold relations back below recall** (80% by default)<!-- setting: word_mastery.hold_below -->, one of its cards is learning
or relearning, or you failed one today (a [lapse](../glossary/README.md#lapse)).

**Example**

After four months away, *resilient* (S = 30 days) reads R = 78.4%: its synonym card due today waits
until tomorrow, on the same due date.

### Relation check

**What it is**

When Memory Stages locks, unlocks and holds back relation cards: a couple of seconds after your
profile opens, after every sync, and right after you answer a core or truth card (that word only).
Each check is one step in *Edit → Undo*, named *Omnia: Memory Stages*; what an answer caused joins
the answer's own undo step, so one undo takes back both.

**Example**

You recall *resilient*'s truth card; the check that follows finds the word secure and unlocks its
synonym card. One **Undo** takes back the answer and the unlock.

## Answer forms and the unlock chain

### Answer field

**What it is**

The field a card template asks you to recall, set per card template on Memory Stages' page. A
template with one is asked as a [choice](#choice), a [cue](#cue) or in the [type form](#type-form);
one without asks nothing itself, and only its [back audio](#back-audio) can change.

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

`r e _ i _ _ e _ t` above the typing box.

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
field (a [swap](#swap)).

**Example**

Two weeks after learning *resilient* you type it from its definition.

### Swap

**What it is**

In the type form, asking from another field than the template's own, a share of the reviews, with
the answer hidden in it. Its companion fields go along, and a note that leaves the other field
empty keeps the original. Your card template is never changed.

**Example**

Definition → Example 1 at 70 %: *She was ______ after the loss* instead of the definition.

### Secure

**What it is**

A card known well enough to open the cards that wait for it: 21 days' stability and an 85 % chance
of recall by default. A secure card also plays the strong [back audio](#back-audio).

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

### Back audio

**What it is**

For a card template with no answer field: the audio its back plays as the card gets stronger, from
three fields: weak, middle, strong.

**Example**

Definition while the word is new, Example 1 from 4 days' stability, Example 2 once it is secure.
