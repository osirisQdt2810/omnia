# Terms

The words Omnia's guides use, each explained once. The tabs that start with **Anki** hold Anki's
own terms; the tabs that start with **Omnia** hold the ones several of Omnia's features share. A
linked word in any guide opens its entry here. A word only one feature uses is on that feature's own
terms page instead: [Memory Stages](../memory-stages/terms.md),
[Overdue Guard](../overdue-guard/terms.md), [Voice Answer](../voice-answer/terms.md).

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

![The Add window: Type shows the note's note type, Speaking (demo), and its fields under it](images/11-key-phrases-field.png)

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
template of a note type makes one card per note. On Memory Stages' page each template gets its
own tab: its [answer field](../memory-stages/terms.md#answer-field) and the card it opens after.

![Anki's Cards window: the front template {{Front}}, and its preview, reluctant](images/12-card-template.png)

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
letter by letter. Answer Grading grades only cards whose front template has one.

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

![The four grade buttons under a card's back, each with what it would schedule](images/06-new-interval.png)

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

Opened on its due day, Nov 11, the card shows Hard *19d* and Good *24d*, as in the picture.
Opened on Dec 31, 50 days late, it shows Hard *1mo* above its button.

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

![Card info's Forgetting Curve: recall falls from 100% past the 90% line, more slowly each week](images/13-forgetting-curve.png)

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

![Deck options, FSRS: Desired retention at 90%](images/14-desired-retention.png)

**Example**

With 90%, a card reviewed on its due day reads R ≈ 90%, above Memory Stages' **Type from recall**
(85%): once it has lasted a week it is asked with no help.

### Card states

**What it is**

Where a card is in Anki's schedule. **New**: never studied. **Learning**: in its first short steps.
**Review**: graduated, scheduled in days. **Relearning**: forgotten in review (a [lapse](#lapse)),
back in short steps. Memory Stages counts new, learning and relearning cards, and cards failed
today, as not known yet: they are asked as a [choice](../memory-stages/terms.md#choice), whatever
their numbers.

![The Browser: Card State in the sidebar lists New, Learning, Review, Suspended and Buried](images/16-suspended.png)

**Example**

*resilient* is new on Nov 1, learning for its first steps that day, then review. Again on Nov 20
makes it relearning until you recall it again.

### Lapse

**What it is**

Pressing **Again** on a card in review: you forgot it. FSRS lowers its
[stability](#fsrs-stability-and-retrievability), and the card goes to relearning
([card states](#card-states)). Memory Stages counts a card failed today as shaky, whatever its
numbers, until you recall it in a review or the day ends: it is asked as a
[choice](../memory-stages/terms.md#choice), and the cards waiting for it are
[held back](../memory-stages/terms.md#hold-back) for the day.

**Example**

On Dec 31 you press Again on *reluctant*: a lapse. Its synonym card due today waits until tomorrow.

### Filtered deck

**What it is**

A deck that borrows cards from your other decks for a while, by a search: *Custom Study* makes
one. Each card goes back to its home deck when you answer it for good, or empty the deck.

![Custom Study: Review forgotten cards, Review ahead, Preview new cards, Study by card state or tag](images/15-custom-study.png)

**Example**

*Custom Study* → *Review forgotten cards* gathers the cards you pressed Again on today.

### Suspended

**What it is**

A suspended card is kept, its schedule as it was, but never shown in reviews until you unsuspend it
(**Browse** → the card → **Toggle Suspend**). The Browser shows it in yellow.

![The Browser: two suspended cards in yellow, their due dates in brackets](images/16-suspended.png)

**Example**

Memory Stages keeps a card suspended until the card of its note it waits for is secure
([unlock chain](../memory-stages/terms.md#unlock-chain)).

### Buried

**What it is**

A buried card is hidden until tomorrow: Anki brings it back the next day, its schedule untouched.
Search *is:buried* in the Browser to list them.

**Example**

On a shaky day Memory Stages buries the opened cards due today ([hold back](../memory-stages/terms.md#hold-back)):
they are back tomorrow, on the same due date.

## Omnia · Settings

### Note type settings

**What it is**

Settings a [note type](#note-type), or one card of it (*Vocab › Synonym*), has of its own in Auto
Flip, Audio Speed, Answer Grading, Overdue Guard or Voice Answer: their **Note types / cards**
button, beside **Guide**.
A card's settings win over its note type's. A saved one keeps **all** its values: a later change
to the default never reaches it; remove it (×) to follow the default again. ● marks a value that
differs from the default, and the list says how many ("2 values differ from the default").
**Save** works right after adding, to pin today's defaults. A "Same for every note type" setting
is changed on the default page. Until it has its own, a card uses its note type's settings and a
note type the default page's: the page says so, with **Customise**.

![Auto Flip editing for Vocab (demo) › Synonym; Note types counts 1](images/17-note-type-settings.png)

**Example**

Auto Flip shows the answer for 3 s. Under **Note types / cards** add *Vocab*, set **Answer shown for** to
6 s; add *Vocab › Synonym*, set 2 s. Each is saved as you set it. A deck's
own delays still win.

### Named settings

**What it is**

One note type studied in more than one way. The **List** icon of a row in **Note types / cards** shows every
[settings](#note-type-settings) it keeps, each with a name of its own and a dot on the one in use.

- **Press another** to use it from the next card on.
- **Add** a name: it starts as a copy of the one in use, and is used at once. Then **Edit** it.
- **Rename** or **Remove** one; the one in use is not removed.

Point at a long name to read it whole. Each feature has its own list: give settings meant to go together (Auto Flip's and
Voice Answer's) the same name. The row's **On / Off** switch stays the same whichever is in use.

![Speaking (demo) keeps three settings; Say it on the back is in use](images/50-named-settings.png)

**Example**

*Vocab* keeps *Answer on the front* and *Say it on the back* in both Voice Answer and Auto Flip: pick today's in each.

### Switching note type settings off

**What it is**

Each row of the **Note types / cards** list has five icons, named when you point at them:
**Edit**, **List** ([named settings](#named-settings)), the switch (**On here: turn off** or **Off here: turn on**), **Copy to…** and **Remove**
(×). Switched **Off**, a note type or card
keeps its [note type settings](#note-type-settings), but the feature does not run on its cards:
its row is greyer, and its page says "Off here". You can still edit it. **Run on other note
types**, at the foot of the list, switched off, stops the feature on every note type the list does
not name. A card follows its own switch if it has one, else its note type's: a card listed on its
own runs by default though its note type is not listed (that note type's other cards do not).

![Speaking (demo) on; Vocab (demo) › Synonym switched off, greyer, its switch saying "Off here: turn on"](images/18-note-type-rows.png)

**Example**

Auto Flip has 2 s of its own for *Vocab › Synonym*. To stop it there for a while, press the row's
**On here: turn off** icon: the row turns grey, and its 2 s are kept for when you switch it back on.

### Copying note type settings

**What it is**

Giving another note type or card the same [note type settings](#note-type-settings): in the
**Note types / cards** list, press a row's **Copy to…** icon and pick where they go. Its **On /
Off** switch is not copied. One that already has settings of its own
is asked about first (**Replace** or **Cancel**); **Undo** in the message takes the copy back.
Grading Status' order has its own on its page (**Copy this order to**). Memory Stages keeps its
note types in a list on its own page, whose rows have the same **Copy to…**, switch and ×; a
Memory Stages setup the target note type cannot work with is not copied, and the page says why.

**Example**

*Vocab* has Voice Answer settings of its own. Press **Copy to…** on its row, pick *Words*: *Words*
now reads the same settings. Pick *Phrases*, which has its own: it asks before replacing them.

## Omnia · Grading

### Measured grade

**What it is**

A grade Omnia works out from your actual answer on this card, not from how you feel about it and
not from a guess. It replaces the button you press. Answer Grading (what you typed, or the option
you clicked) and Voice Answer (what you said) measure.

![A typed answer with one letter missing, and the panel: measured Good, 89% typed correctly](images/10-measured.png)

**Example**

You type *fasinate* for *fascinate*: 89% of the letters right, a measured Good. On an overdue
card, Overdue Guard keeps it when it came from one of its [trusted answers](#trusted-answers),
and never turns it into Again.

### Quiz score

**What it is**

What an option clicked, or a card template's own quiz, reports: how many parts you got right, out
of how many, and how long you took. A template sends it with
`pycmd("omnia:answer:quiz:<right>:<total>:<ms>:<card id>")`; a Memory Stages choice sends it for
you. Answer Grading's **Choice** section grades the card from it instead of from the button you
press, and never Easy: a quiz is a recognition test at best. Only a score from the reviewer's own
card counts (not the previewer's or the card editor's), and it is forgotten when the next card
appears.

![A Memory Stages quiz: the meaning, and four choices under it](images/03-quiz.png)

**Example**

From 80% right Good, from 50% Hard, less Again; slower than 10 s a question loses 25%. A synonym
quiz with all 3 right in 20 seconds: Good; in 40 seconds: Hard.

### Trusted answers

**What it is**

The kinds of answer whose [measured grade](#measured-grade) Overdue Guard keeps on an
[overdue](#due-and-overdue) card, ticked under **Trusted answers** in its pane: typed and spoken
answers by default, choices and quizzes not. A measured Good or Easy from an answer not ticked
becomes Hard (a measured Again stays Again).

**Example**

On Dec 31 you type the answer right: Good stands. You click the right option among four: Hard,
until you tick **Choices and quizzes keep their grade**.

### Help deduction

**What it is**

A penalty: what an answer given with help loses before it is graded. A Memory Stages cue costs
its [cue style's](../memory-stages/terms.md#cue-style) share on a typed or spoken answer, and an
answer said at a Memory Stages choice costs **Spoken answer at a choice: penalty** (0% by
default) on a spoken answer only. A click never pays one. Two penalties together cost less than
their sum: two of 10% cost 19%.

**Example**

Typed perfectly with fill blanks (5%): 0.95, shown in Grading Status as *penalty (cue hint −5%)
→ Answer Grading: 95% · Good*.

### Level 2 reward

**What it is**

A reward: what an answer at a Memory Stages [Level 2](../memory-stages/terms.md#level-2) round
earns, as it asks one of the note's other answers, a harder question. Typed, chosen and spoken
answers all earn it (**Level 2 reward**, 50% by default). With a penalty P and a reward R, each
grader's score s becomes **R + (1 − R) × (1 − P) × s**, then meets that grader's own bands:

- the penalty is paid first, then the reward fills part of what the score lacks;
- the lowest score is R: with 50%, a wrong answer is 0.50, Hard with the default bands;
- only a perfect answer with no penalty reaches 100%, and the higher the score, the less it gains.

**Example**

With 50%: 1.00 stays 1.00, 0.95 becomes 0.975, 0.75 becomes 0.875, 0.40 becomes 0.70 and 0
becomes 0.50. A synonym said at 0.79 with a fill-blanks cue (5%): 0.50 + 0.50 × 0.95 × 0.79 =
0.875, Good; without the reward, 0.75, Hard.

### Hard cap

**What it is**

How long an [overdue](#due-and-overdue) card answered Hard may wait: its
[old interval](#old-interval) × **Late Hard waits at most** (1.2× by default), at most
**…and at most** days when that is set, and always at least one day more than the old interval
(even past that day limit). It only shortens Anki's [new interval](#new-interval), and the grade
stays Hard.

![An overdue card's buttons with Display Interval on: Hard 1mo → 12d, Good and Easy keep Anki's times](images/08-hard-cap.png)

**Example**

Old interval 10 days × 1.2 = 12 days. On Dec 31 Hard would wait *1mo*; the button reads
*1mo → 12d*, and the card comes back in 12 days.

### Grading order

**What it is**

The order the grading features act in: your button, then Answer Grading, Voice Answer and Overdue
Guard. Graders run top to bottom: each one that measured your answer replaces the grade so far,
so the last one that measured decides, and Overdue Guard then weighs it. You can change it in
Grading Status' **Grading order**, also for one note type or one card type. The full table is under
*Watch out* in [Grading Status](../grading-status/README.md#watch-out).

![The panel: Auto Flip will grade Good, Answer Grading measured Good at 89%, and Overdue Guard's state](../grading-status/images/04-panel.png)

**Example**

A spoken answer typed into the box is measured by Answer Grading and Voice Answer alike: Voice
Answer, lower by default, replaces Answer Grading's grade and decides; Overdue Guard acts last.

### Key phrases

**What it is**

The phrases a good spoken answer should contain, listed in a field of the note (**KeyPhrases** by
default), separated by `||` or one per line. Voice Answer ticks the ones you said.

![A speaking note's KeyPhrases field: wake up || have breakfast || take the bus || listen to a podcast](images/11-key-phrases-field.png)

**Example**

*wake up || have breakfast || take the bus || listen to a podcast*: four phrases.

### Grade bands

**What it is**

The track that turns a measured score into a grade: each band, Again to Easy, covers a range of
scores, and you drag the mark between two bands to move it. Answer Grading and Voice Answer each
have one in their pane.

![Answer Grading's Grade bands track: Hard below 0.7, Good from 0.7, Easy from 0.95](../answer-grading/images/04-easy-band.png)

**Example**

Voice Answer's default bands: Again below 50%, Hard from 50%, Good from 80%, Easy from 95%. 75%
falls in Hard.

## Omnia · AI models

### Provider

**What it is**

Who runs a model for Omnia: a cloud service such as OpenAI or OpenRouter, or one of your own
[endpoints](#endpoint). A paid provider bills each request.

![🔑 Keys: the OpenRouter card, a provider waiting for its API key](../ai-settings/images/02-keys.png)

**Example**

OpenRouter, with your key, runs the model Phrase Check asks.

### Endpoint

**What it is**

A server of your own that Omnia sends AI requests to: an address (its **Base URL**), a key, and the
models it has. It shows up as a provider under its own name. See
[Self-hosted models](../local-server/README.md).

![The endpoint's card: Base URL, API key and its model lists](../local-server/images/02-card.png)

**Example**

*AI settings* → **🔑 Keys** → a name such as `my-server` → **Add endpoint**, then its Base URL
`http://<server>:8000/v1`.

### API key

**What it is**

The secret a provider gives you, so it knows who is asking and whom to bill. It stays on this
computer and never syncs.

![🔑 Keys: the OpenRouter card and its API key box](../ai-settings/images/02-keys.png)

**Example**

Paste your OpenRouter key on the **OpenRouter** card in **🔑 Keys**, then **Save**.

### Model kinds

**What it is**

The jobs a model does, one tab each in *AI settings*: **Text** writes and checks words, **Image**
draws pictures for notes, **Sound** reads text aloud in a voice, **Speech** turns what you say into
text. Each kind has its own default model.

![AI settings: a tab per kind, Text, Image, Sound and Speech recognition](../ai-settings/images/01-open.png)

**Example**

Smart Notes' Definition field uses a Text model; its Example audio field a Sound model.

### Omnia’s default

**What it is**

The model *AI settings* sets for each kind. Every feature uses it unless you give that feature a
model of its own, on the **Model** row of its pane.

![Text tab: Omnia’s default, a Provider, a Model and its Mode](../ai-settings/images/03-default.png)

**Example**

Phrase Check left on **Omnia’s default** uses the Text tab's model.

### Inherit

**What it is**

*(inherit)* on a Smart Notes field means "nothing of my own": the field uses Smart Notes' model.

![Smart Notes' Fields table: each field's Provider and Model at (inherit)](../smart-notes/images/02-fields.png)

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

## Omnia · Local models

### Local models

**What it is**

The tab of *AI settings* that runs AI models on this computer: offline, free, and your data stays
here. It installs what Omnia cannot carry inside Anki: omnia-infer, to run the models, and **Other
runtimes** such as the audio codec that cuts cloze audio.

![Local models: omnia-infer running, with its address and key, then its Models](../ai-settings/images/06-native.png)

**Example**

*AI settings* → **Local models** → **Install omnia-infer**.

### omnia-infer

**What it is**

Omnia's own model server. Installed from **Local models**, it runs text, speech, voice and
sentence-embedding models on this computer, or on another machine you run, and Omnia reaches it as
an [endpoint](#endpoint). See [omnia-infer](../ai-settings/omnia-infer.md).

![omnia-infer (local), Running: its Address, its API key and its buttons](../ai-settings/images/o02-running.png)

**Example**

Once it runs, add it in **🔑 Keys** with the **Address** and **API key** its row shows.

### Prepare

**What it is**

Installing the runtime a model needs on omnia-infer, for CPU or GPU. A model's **⬇ Download** on
the omnia-infer card in **🔑 Keys** does it first when the runtime is missing. One runtime is shared
by every model that runs on it, so it is prepared once.

![Models: the catalog, a model's sizes, its badges and its state](../ai-settings/images/o03-models.png)

**Example**

Whisper small's **⬇ Download · 1.6 GB** on GPU: its ⓘ says **Runtime mlx_whisper 120 MB + weights
1.5 GB**. Whisper base downloaded next only fetches its weights: the runtime is prepared.

### Installed (model)

**What it is**

A model whose [weights](#weights) are on the server for a mode: every request that names it in
that mode can use it, and it loads when one first does. Every model picker lists only installed
models.

![The endpoint's card: each model row with CPU or GPU, the installed models, and a download in progress](../local-server/images/05-model-rows.png)

**Example**

On an endpoint's card in **🔑 Keys** it says **Installed · 2.5 GB**; one not installed yet says
**⬇ Download · 2.5 GB** with its **⬇ Download** button. **🗑 Remove** on its row uninstalls it
from that mode.

### Weights

**What it is**

The model itself: the large files of numbers it has learned, often hundreds of megabytes.

**Example**

omnia-infer downloads them when you press a model's **⬇ Download** on its card, and deletes them
when you remove the model from its last mode (**🗑 Remove**).
