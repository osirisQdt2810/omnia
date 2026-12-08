# Terms

The words Omnia's guides use, each explained once. The tabs that start with **Anki** hold Anki's
own terms; the tabs that start with **Omnia** hold the ones Omnia adds. A linked word in any guide
opens its entry here.

Each term says **What it is**, shows it in a picture where one helps, and ends with an
**Example**. Most examples follow one card: you press Good on Nov 1, FSRS schedules 10 days (due
Nov 11), and you open it again on Dec 31, 50 days late.

## Anki · Notes and cards

### Note

**What it is**

One thing you learn, kept as a set of [fields](#field). Anki makes one or more [cards](#card)
from each note.

**Example**

The word *reluctant*, with its meaning *unwilling and hesitant*, is one note.

### Note type

**What it is**

The shape of a note: which [fields](#field) it has, and which [card templates](#card-template)
turn it into cards. *Basic* and *Cloze* come with Anki; the Sample Library installs ready-made
ones. Many Omnia settings are chosen per note type: Memory Stages, for one, works only on the note
types you add to its page.

**Example**

*Basic* has the fields **Front** and **Back**. In Anki: *Tools → Manage Note Types*.

### Field

**What it is**

One named part of a note, such as **Front**, **Back** or **KeyPhrases**. A card shows a field
where its template names it.

![The Add window: a note's fields, Front, Back and KeyPhrases, each in its own box](images/11-key-phrases-field.png)

**Example**

`{{Back}}` in a template shows the Back field: *unwilling and hesitant*.

### Card template

**What it is**

The page Anki draws for a card, front and back: HTML with field names in double braces. Each
template of a note type makes one card per note. On Memory Stages' page each template gets a
[role](#role).

**Example**

A front template `{{Front}}` shows *reluctant*. In Anki: **Browse** → a card → **Cards…**.

### Card

**What it is**

One question Anki asks you, made from a note by one of its card templates. It is what you review
and grade.

**Example**

A note whose note type has two templates, word → meaning and meaning → word, gives two cards.

### Typing box

**What it is**

The `{{type:Back}}` field reference in a card template (any field name can stand in for Back).
Anki draws it as a text box on the front; on the back it compares what you typed with that field,
letter by letter. Typing Accuracy grades only cards whose front template has one.

![A card's front: the question, and the typing box under it with a few letters typed](images/01-typing-box.png)

**Example**

The card asks *to make someone extremely interested*; you type *fasci…* into the box.

## Anki · Reviewing

### Grade buttons

**What it is**

**Again**, **Hard**, **Good** and **Easy**: the four buttons under the back of a card. Again says
you forgot; Hard that you recalled it with real difficulty; Good that you recalled it; Easy that it
took no effort. Anki calls the button a review ends on its *ease* (1 for Again up to 4 for Easy),
and schedules the card from it: FSRS raises the card's
[stability](#fsrs-stability-and-retrievability) more after Good than after Hard.

**Example**

On Nov 1 you remember the card easily enough and press **Good**.

### Interval

**What it is**

How long Anki waits before it shows a card again: the time from this review to the next. Good on a
card you know well gives a long interval; Again a short one. It is chosen at the review, and nothing
lowers it while you are away, so it cannot say how well you know a card today: Memory Stages reads
the card's [retrievability](#fsrs-stability-and-retrievability) instead, and the interval only
without FSRS.

![The Browser: each card's Due date and Interval, 10 days for the two reviewed cards](images/04-browser.png)

**Example**

Good on Nov 1, and FSRS schedules 10 days: the interval is 10 days.

### Due and overdue

**What it is**

A card is due on the day its interval ends, and overdue when you review it later than that, after
a break for example. Overdue Guard counts a card as overdue only when it is late by a large share of
its interval and by a few days at least (**Late by at least** and **And at least** in its pane).
A card you have never reviewed, new or still learning, is never overdue.

![The Browser's Due column: one card due today, one due weeks ago (overdue), one new](images/04-browser.png)

**Example**

The card is due Nov 11. Opened Dec 31, it is 50 days late: 5× its 10-day interval, so Overdue
Guard counts it as overdue.

### Old interval

**What it is**

The [interval](#interval) a card got at its last review: what FSRS scheduled then. You find it in
*Card info* and in the **Interval** column of **Browse**, not on the grade buttons.

![Card info: Latest Review, Due and Interval 10 days, then Stability and Retrievability](images/05-card-info.png)

**Example**

Good on Nov 1 scheduled 10 days, so the old interval is 10 days, however late you open the card.

### New interval

**What it is**

What each [grade button](#grade-buttons) would schedule if you pressed it now: the small times
above **Again**, **Hard**, **Good** and **Easy**. FSRS works them out from the card's memory,
counting the days late.

![A 10-day card opened on its due day: Again <10m, Hard 19d, Good 24d, Easy 1.1mo](images/06-new-interval.png)

**Example**

Opened on Dec 31, 50 days late, the card shows Hard *1mo* above its button.

### Late review bonus

**What it is**

Why a late card you still remember gets a long [new interval](#new-interval): recalling it after a
long gap shows the memory lasted longer than FSRS expected, and FSRS raises its stability most when
recall was least likely.

![A 10-day card opened 50 days late: Hard 1mo, Good 1.4mo, Easy 2.3mo](images/07-late-bonus.png)

**Example**

On its due day the 10-day card would show Hard *19d*. You still remember it on Dec 31, 50 days
late: Hard shows *1mo*.

### FSRS, stability and retrievability

**What it is**

FSRS (Free Spaced Repetition Scheduler) is the scheduler Anki offers in *Deck options → FSRS*. It
keeps two numbers per card and picks the next due date from them:

- **Stability** (S): how many days the memory lasts, counted until your chance of recall falls to
  90%. It grows each time you recall the card and shrinks when you forget it; time away does not
  change it.
- **Retrievability** (R): the chance you recall the card right now. Close to 100% just after a
  review, it falls every day until the next one, so it notices a break. How fast is the
  [forgetting curve](#forgetting-curve-and-decay).

Memory Stages and Cultivation read them; neither changes how FSRS schedules. Without FSRS a card has
no stability, and Memory Stages reads its [interval](#interval) instead.

![Card info: Stability 10 days and Retrievability 64%](images/05-card-info.png)

**Example**

On Dec 31 the card's stability is 10 days, and its retrievability has fallen to 64%.

### Forgetting curve and decay

**What it is**

The shape of how your chance of recall falls after a review. Its steepness is the **decay**, which
FSRS learns per preset and Anki stores on each card: a small decay (about 0.15, typical of a trained
preset) is a flat curve, a large one (0.5) a steep one. A card without one (an older Anki, or a
card FSRS has not seen) is read with 0.5.

The curve is R = (1 + f · t / S) ^ (−decay): t is the days since the review, and f makes R 90% when
t is the [stability](#fsrs-stability-and-retrievability) S.

**Example**

The same card, S = 30 days, on the two curves:

| Days since the review | R, decay 0.15 | R, decay 0.5 |
|---|---|---|
| 30 | 90.0% | 90.0% |
| 60 | 84.7% | 82.5% |
| 180 | 74.5% | 64.5% |

### Desired retention

**What it is**

The chance of recall at which FSRS schedules the next review: *Deck options → FSRS*, 90% by default.
A card reviewed on its due day is shown with a
[retrievability](#fsrs-stability-and-retrievability) close to it. Memory Stages' recall bars are
read against it: a bar above it is met only by cards reviewed early, one far below it only after a
break.

**Example**

With 90%, a card reviewed on its due day reads R ≈ 90%, so Memory Stages asks it with no help: its
**Free recall from recall** is 90% too.

### Card states

**What it is**

Where a card is in Anki's schedule. **New**: never studied. **Learning**: in its first short steps.
**Review**: graduated, scheduled in days. **Relearning**: forgotten in review (a [lapse](#lapse)),
back in short steps. Memory Stages counts new, learning and relearning cards, and cards failed
today, as not known yet: they are at the meaning [stage](#stage) and asked as a choice, whatever
their numbers.

**Example**

*resilient* is new on Nov 1, learning for its first steps that day, then review. Again on Nov 20
makes it relearning until you recall it again.

### Lapse

**What it is**

Pressing **Again** on a card in review: you forgot it. FSRS lowers its
[stability](#fsrs-stability-and-retrievability), and the card goes to relearning
([card states](#card-states)). Memory Stages counts a card failed today as shaky, whatever its
numbers, until you recall it in a review or the day ends: it is at the meaning [stage](#stage),
asked as a choice, and its word's [relation cards](#relation-card) are [held back](#hold-back) for
the day.

**Example**

On Dec 31 you press Again on *reluctant*: a lapse. Its synonym card due today waits until tomorrow.

### Filtered deck

**What it is**

A deck that borrows cards from your other decks for a while, by a search: *Custom Study* makes
one. Each card goes back to its home deck when you answer it for good, or empty the deck.

**Example**

*Custom Study* → *Review forgotten cards* gathers the cards you pressed Again on today.

### Suspended

**What it is**

A suspended card is kept, its schedule as it was, but never shown in reviews until you unsuspend it
(**Browse** → the card → **Toggle Suspend**). The Browser shows it in yellow.

**Example**

Memory Stages keeps a word's relation cards suspended until the word is secure
([lock and unlock](#lock-and-unlock)).

### Buried

**What it is**

A buried card is hidden until tomorrow: Anki brings it back the next day, its schedule untouched.
Search *is:buried* in the Browser to list them.

**Example**

On a shaky day Memory Stages buries a word's relation cards due today ([hold back](#hold-back)):
they are back tomorrow, on the same due date.

## Omnia · Grading

### Measured grade

**What it is**

A grade Omnia works out from your actual answer on this card, not from how you feel about it and
not from a guess. It replaces the button you press. Typing Accuracy (what you typed), Voice Answer
(what you said) and Memory Stages (the card's quiz) measure.

![A typed answer with one letter missing, and the panel: measured Good, 89% typed correctly](images/10-measured.png)

**Example**

You type *fasinate* for *fascinate*: 89% of the letters right, a measured Good. On an overdue
card, Overdue Guard keeps it only from its [trust mark](#trust-mark), and never turns it into
Again.

### Trust mark

**What it is**

The score from which Overdue Guard keeps a [measured grade](#measured-grade) on an
[overdue](#due-and-overdue) card: **Trust a measured grade from** in its pane, 100% by default.
At or above it, Good or Easy stands; below it, Good or Easy becomes Hard (a measured Again stays
Again).

![Overdue Guard's Trust a measured grade from, at 100%](images/09-trust-mark.png)

**Example**

On Dec 31 you type the answer 100% right: Good stands. 85% right is under the mark: Hard.

### Hard cap

**What it is**

How long an [overdue](#due-and-overdue) card answered Hard may wait: its
[old interval](#old-interval) × **Late Hard waits at most** (1.2× by default), at most
**…and at most** days when that is set, and always at least one day more than the old interval
(even past that day limit). It only shortens Anki's [new interval](#new-interval), and the grade
stays Hard.

![An overdue card's buttons with Display Interval on: Hard 1mo → 12d, Good and Easy → Hard 12d](images/08-hard-cap.png)

**Example**

Old interval 10 days × 1.2 = 12 days. On Dec 31 Hard would wait *1mo*; the button reads
*1mo → 12d*, and the card comes back in 12 days.

### Force Again

**What it is**

Overdue Guard's optional last step (**Again when Hard would wait over**, *Never* by default): a
grade nothing measured becomes Again when Hard would still wait longer than that many days. It never
applies to a [measured grade](#measured-grade).

**Example**

Set to 7 days: on Dec 31 Hard would wait *1mo*, more than 7, so a pressed Good becomes Again.
The limit is read against Anki's Hard, before the [Hard cap](#hard-cap).

### Grading order

**What it is**

The fixed order the grading features act in: your button, then Typing Accuracy, Voice Answer,
Memory Stages and Overdue Guard. Each acts only on the cards it applies to, starting from the grade
the one before it left, so the last one that acts decides. The full table is under *Watch out* in
[Grading Status](../grading-status/README.md#watch-out).

**Example**

A typed answer measured Good on an overdue card goes on to Overdue Guard, which acts last.

### Speaking card

**What it is**

A card you answer aloud instead of typing: its front template has no [typing box](#typing-box).
Voice Answer records what you say and compares it with the model answer on the back.

**Example**

*Describe your morning routine.* With **Grade speaking cards from coverage** on, it is graded
only when its note lists [key phrases](#key-phrases); saying nothing is graded Again.

### Key phrases

**What it is**

The phrases a good spoken answer should contain, listed in a field of the note (**KeyPhrases** by
default), separated by `||` or one per line. Voice Answer ticks the ones you said.

![A speaking note's KeyPhrases field: wake up || have breakfast || take the bus || listen to a podcast](images/11-key-phrases-field.png)

**Example**

*wake up || have breakfast || take the bus || listen to a podcast*: four phrases.

### Coverage

**What it is**

The share of a speaking card's [key phrases](#key-phrases) you said. With **Grade speaking cards
from coverage** on, Voice Answer turns it into a grade on its [grade bands](#grade-bands).

![A speaking card's back: what you said, then 3/4 key phrases, each ticked or crossed](images/02-key-phrases.png)

**Example**

You say three of the four phrases: 3/4 is 75%, Hard on the default bands.

### Grade bands

**What it is**

The track that turns a measured score into a grade: each band, Again to Easy, covers a range of
scores, and you drag the mark between two bands to move it. Typing Accuracy and Voice Answer each
have one in their pane.

![Typing Accuracy's Grade bands track: Hard below 0.7, Good from 0.7, Easy from 0.95](../typed-accuracy/images/04-easy-band.png)

**Example**

Voice Answer's default bands: Again below 50%, Hard from 50%, Good from 80%, Easy from 95%. 75%
falls in Hard.

### Quiz score

**What it is**

What a Memory Stages quiz reports when you answer it: how many parts you got right, out of how
many, and how long you took. It comes from Memory Stages' [answer overlay](#answer-overlay), or from
a card template that runs a quiz and sends its score
([Memory Stages for template authors](../memory-stages/templates.md)). The card is graded from it
instead of from the button you press, and never Easy: a quiz is a recognition test at best. Only a
score from the reviewer's own card counts (not the previewer's or the card editor's), and it is
forgotten when the next card appears.

![A Memory Stages quiz: the meaning, and four choices under it](images/03-quiz.png)

**Example**

All right → Good (Hard when slower than **Slow answer after**, 60 s), some right → Hard, none →
Again. A synonym quiz with all 3 right in 75 seconds: Hard.

### Auto Flip

**What it is**

Omnia's hands-free study: the card plays its audio, turns over and is graded Good on a timer. That
Good says the card was shown, not that you recalled it. So Memory Stages reads a word's strength
from its [truth card](#truth-card), and a choice or a typing box in its
[answer overlay](#answer-overlay) holds the card until you answer. See
[Auto Flip](../auto-flip/README.md).

**Example**

On a walk, Auto Flip shows *resilient*, pauses, shows the answer and presses Good: nothing was
[measured](#measured-grade).

## Omnia · Memory Stages

### Role

**What it is**

What a card template is for, set for each template of a note type on Memory Stages' page:
**Core**, **Truth**, **Relation** or **Not used** (left out of the word's strength). A role is not a
field: your note type needs no field called Core or Truth. A note type you have never set up starts
with its typing templates as Truth and the others as Core.

![Card templates and their roles: Meaning → Word as Truth, Synonym as Relation](../memory-stages/images/02-roles.png)

**Example**

*Vocab* has two templates: *Meaning → Word* is **Truth (typed card)**, *Synonym* is **Relation**.

### Core card

**What it is**

A card that tests the word itself, such as word → meaning or a cloze of the example sentence. Until
a [truth card](#truth-card) has been reviewed, the weakest core card speaks for the
[word's strength](#word-strength).

**Example**

*resilient* → *able to recover quickly after something difficult* is a core card.

### Truth card

**What it is**

The card where recall is really measured, usually the one you type the answer on (*mean2word* in
AnkiVocabulary). The [word's strength](#word-strength) is read from it. One card decides because a
card studied hands-free with [Auto Flip](#auto-flip) is graded Good by a timer: its numbers say how
often it was shown, not whether you recalled it. A truth card also counts as a
[core card](#core-card).

**Example**

*Meaning → Word* shows *able to recover quickly after something difficult*, and you type
*resilient*.

### Relation card

**What it is**

A card about the word's neighbours: synonyms, antonyms, word family, phrasal verbs. Studied too
early, it is noise that competes with the meaning, so Memory Stages keeps it
[locked](#lock-and-unlock) until the word is secure. Once released it is a normal card, except that
it is [held back](#hold-back) on a day the word is shaky.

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

### Stage

**What it is**

What a card's template should focus on, from the weakest memory to the strongest: **meaning** (the
definition), **usage** (the word in an example sentence) and **transfer** (harder prompts: a new
context, the word's relations, producing it). Worked out each time the card is shown, from its
[stability and retrievability](#fsrs-stability-and-retrievability): transfer from 21 days and 85% by
default, usage from 4 days and 80%, meaning for the rest. Because R falls during a break, a card
goes back down by itself, unlike a rule based on the [interval](#interval). Memory Stages tells the
template the stage ([window.omniaMastery](#windowomniamastery)); the template decides what to show.

![An AnkiVocabulary card at the meaning stage: the definition in the highlighted block](images/12-stage-meaning.png)

**Example**

A new word shows its definition (meaning). Reviewed on its due day with S = 9 days and R ≈ 90%, it
shows an example sentence (usage). Three months later R is 69.6%: back to the definition.

### Stage change margin

**What it is**

A buffer around the recall bars, so a card hovering near one does not switch [stage](#stage) back
and forth on alternate days. It is measured from the stage the card showed the last time you
answered it: to climb, R must reach the bar plus the margin; to stay or come back down, the bar
minus the margin. It is in percentage points: 3 points around an 85% bar mean 88% and 82%, not 3%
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
[retrievability](#fsrs-stability-and-retrievability) right now, so the question is hard enough to be
worth answering and no harder: choice under 75% by default, cued up to 90%, produce from 90%. New,
learning and relearning cards and cards failed today are always asked as a choice. The
[answer overlay](#answer-overlay), or your own template, draws it.

![The question with the hint "r________" and Show answer](../memory-stages/images/06-cued.png)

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
box waits, [Auto Flip](#auto-flip) does not turn the card over. A card type whose template runs its
own quiz gets no panel, and the previewer and the card editor show none.

![The question with four buttons: a wrong pick red, "resilient" green](../memory-stages/images/05-choice.png)

**Example**

*Vocab* with **Answer field** *Word*: a weak card shows four words under it. You click *resilient*,
it turns green, and the card is graded Good.

### Lock and unlock

**What it is**

Locked: Omnia has [suspended](#suspended) a [relation card](#relation-card) and marked it as its
own, so it is not shown. Unlocked: the card is active again, marked released, and arrives like any
new card. A word unlocks once its [word strength](#word-strength) is secure (21 days and 85% by
default, nothing learning or failed today), the strongest first, at most **Words unlocked per day**.
Only a new relation card is ever locked: one you studied is never locked again, and one you
suspended yourself is never touched. Switching Memory Stages off unsuspends all it locked.

**Example**

*resilient*'s truth card reaches S = 32 days: the [check](#relation-check) right after your answer
unlocks its synonym card, which comes up with your new cards.

### Hold back

**What it is**

On a day a released word is shaky, its relation cards due today are [buried](#buried) until
tomorrow; nothing is rescheduled. Shaky means the [word's strength](#word-strength) reads a chance
of recall under **Hold relations back below recall** (80% by default), one of its cards is learning
or relearning, or you failed one today (a [lapse](#lapse)).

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

### window.omniaMastery

**What it is**

What Memory Stages hands a card template on both sides of the card: its [stage](#stage),
[question format](#question-format), chance of recall and stability, and the word's stage and
recall. A template reads it to decide what to show. It is missing in the card editor, the previewer
and while Memory Stages is off, so a template needs a fallback for those. Every key:
[Memory Stages for template authors](../memory-stages/templates.md).

**Example**

AnkiVocabulary's *word2mean* moves its highlighted block from the definition to Example 1 to
Example 2 as the card goes from meaning to usage to transfer.

## Omnia · AI models

### Provider

**What it is**

Who runs a model for Omnia: a cloud service such as OpenAI or OpenRouter, or one of your own
[endpoints](#endpoint). A paid provider bills each request.

**Example**

OpenRouter, with your key, runs the model Phrase Check asks.

### Endpoint

**What it is**

A server of your own that Omnia sends AI requests to: an address (its **Base URL**), a key, and the
models it has. It shows up as a provider under its own name. See
[Self-hosted models](../local-server/README.md).

**Example**

*AI settings* → **🔑 Keys** → a name such as `my-server` → **Add endpoint**, then its Base URL
`http://<server>:8000/v1`.

### API key

**What it is**

The secret a provider gives you, so it knows who is asking and whom to bill. It stays on this
computer and never syncs.

**Example**

Paste your OpenRouter key on the **OpenRouter** card in **🔑 Keys**, then **Save**.

### Model kinds

**What it is**

The jobs a model does, one tab each in *AI settings*: **Text** writes and checks words, **Image**
draws pictures for notes, **Sound** reads text aloud in a voice, **Speech** turns what you say into
text. Each kind has its own default model.

**Example**

Smart Notes' Definition field uses a Text model; its Example audio field a Sound model.

### Omnia’s default

**What it is**

The model *AI settings* sets for each kind. Every feature uses it unless you give that feature a
model of its own, on the **Model** row of its pane.

**Example**

Phrase Check left on **Omnia’s default** uses the Text tab's model.

### Inherit

**What it is**

*(inherit)* on a Smart Notes field means "nothing of my own": the field uses Smart Notes' model.

**Example**

Pick a **Provider** and **Model** on the field to give it its own.

### CPU and GPU mode

**What it is**

Where an omnia-infer server runs a model: on its processor (**CPU**: works on any computer, slower)
or on its graphics card (**GPU**: much faster, needs a card that can run it). Each mode lists its
own models, and a model may be [installed](#installed-model) for one mode or both; a mode the
server cannot run is greyed out with its reason.

![A Model menu: an omnia-infer endpoint, then GPU and the model installed for it](../ai-settings/images/05-cascade.png)

**Example**

Text on the GPU, speech on the CPU: each row of an endpoint's card keeps its own mode.

## Omnia · Local runtime

### Native runtimes

**What it is**

The tab of *AI settings* that installs what Omnia cannot carry inside Anki: omnia-infer, to run
models on this computer, and **Other runtimes** such as the audio codec that cuts cloze audio.

![Native runtimes: omnia-infer running, with its address and key, then its Models](../ai-settings/images/06-native.png)

**Example**

*AI settings* → **Native runtimes** → **Install omnia-infer**.

### omnia-infer

**What it is**

Omnia's own model server. Installed from **Native runtimes**, it runs text, speech, voice and
sentence-embedding models on this computer, or on another machine you run, and Omnia reaches it as
an [endpoint](#endpoint). See [omnia-infer](../ai-settings/omnia-infer.md).

**Example**

Once it runs, add it in **🔑 Keys** with the **Address** and **API key** its row shows.

### Prepare

**What it is**

Installing the runtime a model needs on omnia-infer, for CPU or GPU: *Native runtimes* →
**Models** → **Prepare**. It is shared by every size on the model's card. Only a prepared model
can be [installed](#installed-model) on the omnia-infer card in **🔑 Keys**.

![Models: a prepared model, one preparing with Cancel, and Prepare on a third](../ai-settings/images/o03-models.png)

**Example**

**Prepare for GPU** on a model's card downloads the runtime it needs, not the model itself.

### Installed (model)

**What it is**

A model whose [weights](#weights) are on the server for a mode: every request that names it in
that mode can use it, and it loads when one first does. Every model picker lists only installed
models.

**Example**

On an endpoint's card in **🔑 Keys** it says **Installed · 2.5 GB**; one not installed yet says
**⬇ Download · 2.5 GB** (pick it and **Save** to install it). **🗑 Remove** on its row uninstalls
it, for CPU and GPU.

### Weights

**What it is**

The model itself: the large files of numbers it has learned, often hundreds of megabytes.

**Example**

omnia-infer downloads them when you install a prepared model on its card (**⬇ Download**, then
**Save**), and deletes them when you remove it (**🗑**); the runtime stays prepared.
