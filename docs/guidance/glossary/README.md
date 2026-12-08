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
ones. Many Omnia settings are chosen per note type.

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
template of a note type makes one card per note.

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
you forgot; the other three that you remembered, with more or less effort. Anki calls the button a
review ends on its *ease* (1 for Again up to 4 for Easy), and schedules the card from it.

**Example**

On Nov 1 you remember the card easily enough and press **Good**.

### Interval

**What it is**

How long Anki waits before it shows a card again: the time from this review to the next. Good on a
card you know well gives a long interval; Again a short one.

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

FSRS is the scheduler Anki offers in *Deck options → FSRS*. It keeps two numbers per card:
**stability**, how many days the memory lasts, and **retrievability**, the chance you recall the
card today. Memory Stages and Cultivation read them.

![Card info: Stability 10 days and Retrievability 64%](images/05-card-info.png)

**Example**

On Dec 31 the card's stability is 10 days, and its retrievability has fallen to 64%.

### Filtered deck

**What it is**

A deck that borrows cards from your other decks for a while, by a search: *Custom Study* makes
one. Each card goes back to its home deck when you answer it for good, or empty the deck.

**Example**

*Custom Study* → *Review forgotten cards* gathers the cards you pressed Again on today.

### Suspended

**What it is**

A suspended card is kept but never shown in reviews until you unsuspend it (**Browse** → the card →
**Toggle Suspend**).

**Example**

Memory Stages keeps a word's relation cards suspended until the word is secure.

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
many, and how long you took. It comes from Memory Stages' answer panel, or from a card template
that runs a quiz and sends its score ([Memory Stages for template authors](../memory-stages/templates.md)).

![A Memory Stages quiz: the meaning, and four choices under it](images/03-quiz.png)

**Example**

All right → Good (Hard when slow), some right → Hard, none → Again.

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
