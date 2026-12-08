# Terms

The words Omnia's guides use, each explained once. The tabs that start with **Anki** hold Anki's
own terms; the tabs that start with **Omnia** hold the ones Omnia adds. A linked word in any guide
opens its entry here.

## Anki · Notes and cards

### Note

One thing you learn, kept as a set of fields: a word with its meaning, an example and its audio,
say. Anki makes one or more [cards](#card) from each note.

### Note type

The shape of a note: which [fields](#field) it has, and which [card templates](#card-template)
turn it into cards. *Basic* and *Cloze* come with Anki; the Sample Library installs ready-made
ones. Many Omnia settings are chosen per note type. In Anki: *Tools → Manage Note Types*.

### Field

One named part of a note, such as **Front**, **Back** or **KeyPhrases**. A card shows a field
where its template names it: `{{Back}}` shows the Back field.

### Card template

The page Anki draws for a card, front and back: HTML with field names in double braces. Each
template of a note type makes one card per note. In Anki: **Browse** → a card → **Cards…**.

### Card

One question Anki asks you, made from a note by one of its card templates. It is what you review
and grade. A note whose note type has two templates gives two cards.

### Typing box

The `{{type:Back}}` field reference in a card template (any field name can stand in for Back).
Anki draws it as a text box on the front of the card; on the back it compares what you typed with
that field, letter by letter. Typing Accuracy grades only cards whose front template has one.

![A card's front: the question, and the typing box under it with a few letters typed](images/01-typing-box.png)

## Anki · Reviewing

### Grade buttons

**Again**, **Hard**, **Good** and **Easy**: the four buttons under the back of a card. Again says
you forgot; the other three that you remembered, with more or less effort. Anki calls the button a
review ends on its *ease* (1 for Again up to 4 for Easy), and schedules the card from it.

### Interval

How long Anki waits before it shows a card again: the time from this review to the next. Good on a
card you know well gives a long interval; Again a short one.

### Due and overdue

A card is due on the day its interval ends. It is overdue when you review it later than that, after
a break for example. Overdue Guard counts a card as overdue only when it is late by a large share of
its interval and by a few days at least (**Late by at least** and **And at least** in its pane).
A card you have never reviewed, new or still learning, is never overdue.

### Old interval

The [interval](#interval) a card got at its last review: what FSRS scheduled then. You find it in
*Card info* and in the **Interval** column of **Browse**, not on the grade buttons. Example: Good on
Nov 1 scheduled 10 days, so the old interval is 10 days, however late you open the card.

### New interval

What each [grade button](#grade-buttons) would schedule if you pressed it now: the small times
above **Again**, **Hard**, **Good** and **Easy**. FSRS works them out from the card's memory,
counting the days late. Example: the same card opened 50 days late shows Hard *1mo* and Good
*2.5mo*.

### Late review bonus

Why a late card you still remember gets a long [new interval](#new-interval): recalling it after a
long gap shows the memory lasted longer than FSRS expected, and FSRS raises its stability most when
recall was least likely. Example: the 10-day card recalled 50 days late gets Good *2.5mo*, not
25 days.

### FSRS, stability and retrievability

FSRS is the scheduler Anki offers in *Deck options → FSRS*. It keeps two numbers per card:
**stability**, how many days the memory lasts, and **retrievability**, the chance you recall the
card today. Memory Stages and Cultivation read them.

### Suspended

A suspended card is kept but never shown in reviews until you unsuspend it (**Browse** → the card →
**Toggle Suspend**). Memory Stages keeps relation cards suspended until the word is secure.

## Omnia · Grading

### Measured grade

A grade Omnia works out from your actual answer on this card, not from how you feel about it and not
from a guess. It replaces the button you press. Three features measure:

- **Typing Accuracy**, from what you typed: 89% of the letters right → Good.
- **Voice Answer**, from what you said: 3 of 4 [key phrases](#key-phrases) → Hard.
- **Memory Stages**, from the card's quiz: the right choice picked → Good.

| Grade | What it is |
|---|---|
| Your button press | You judge yourself: the starting grade |
| A measured grade | Evidence from your answer |
| Overdue Guard's grade | A guess from how late the card is: a rule of thumb |

Evidence beats a guess from time, so Overdue Guard keeps a measured grade that reaches its
[trust mark](#trust-mark), and never turns a measured grade into Again.

### Trust mark

The score from which Overdue Guard keeps a [measured grade](#measured-grade) on an
[overdue](#due-and-overdue) card: **Trust a measured grade from** in its pane, 100% by default.
At or above it, Good or Easy stands; below it, Good or Easy becomes Hard (a measured Again stays
Again). Example: a late card typed 100% right keeps Good; typed 85% right, it becomes Hard.

### Hard cap

How long an [overdue](#due-and-overdue) card answered Hard may wait: its
[old interval](#old-interval) × **Late Hard waits at most** (1.2× by default), at most
**…and at most** days when that is set, and always at least one day more than the old interval
(even past that day limit). It only shortens Anki's
[new interval](#new-interval), and the grade stays Hard. Example: old interval 10 days, Hard would
wait *1mo*, so the card comes back in 12 days.

### Force Again

Overdue Guard's optional last step (**Again when Hard would wait over**, *Never* by default): a
grade nothing measured becomes Again when Hard would still wait longer than that many days. It never
applies to a [measured grade](#measured-grade). Example: set to 7 days, a pressed Good on a late card
whose Hard is *1mo* becomes Again.

### Grading order

The fixed order the grading features act in: your button, then Typing Accuracy, Voice Answer,
Memory Stages and Overdue Guard. Each acts only on the cards it applies to, starting from the grade
the one before it left, so the last one that acts decides. The full table is under *Watch out* in
[Grading Status](../grading-status/README.md#watch-out).

### Speaking card

A card you answer aloud instead of typing: its front template has no
[typing box](#typing-box). Voice Answer records what you say and compares it with the model answer
on the back. With **Grade speaking cards from coverage** on, it grades only a speaking card whose
note lists [key phrases](#key-phrases), and one you record but say nothing on is graded Again.

### Key phrases

The phrases a good spoken answer should contain, listed in a field of the note (**KeyPhrases** by
default), separated by `||` or one per line. Voice Answer ticks the ones you said.

![A speaking card's back: what you said, then 3/4 key phrases, each ticked or crossed](images/02-key-phrases.png)

### Coverage

The share of a speaking card's key phrases you said: 3 of 4 is 75%. With **Grade speaking cards
from coverage** on, Voice Answer turns it into a grade on its **Grade bands**: Again below
**Hard from** (50%), Hard from there, Good from **Good from** (80%), Easy from **Easy from** (95%).

### Quiz score

What a Memory Stages quiz reports when you answer it: how many parts you got right, out of how
many, and how long you took. It comes from Memory Stages' answer panel, or from a card template
that runs a quiz and sends its score ([Memory Stages for template authors](../memory-stages/templates.md)).
All right → Good (Hard when slow), some right → Hard, none → Again.

![A Memory Stages quiz: the meaning, and four choices under it](images/03-quiz.png)

## Omnia · AI models

### Provider

Who runs a model for Omnia: a cloud service such as OpenAI or OpenRouter, or one of your own
[endpoints](#endpoint). A paid provider bills each request.

### Endpoint

A server of your own that Omnia sends AI requests to: an address (its **Base URL**), a key, and the
models it has. You add one in *AI settings* → **🔑 Keys** → **Add endpoint**; it then shows up
as a provider under its own name. See [Self-hosted models](../local-server/README.md).

### API key

The secret a provider gives you, so it knows who is asking and whom to bill. Paste it on the
provider's card in **🔑 Keys**. It stays on this computer and never syncs.

### Model kinds

The jobs a model does, one tab each in *AI settings*: **Text** writes and checks words, **Image**
draws pictures for notes, **Sound** reads text aloud in a voice, **Speech** turns what you say into
text. Each kind has its own default model.

### Omnia’s default

The model *AI settings* sets for each kind. Every feature uses it unless you give that feature a
model of its own, on the **Model** row of its pane.

### Inherit

*(inherit)* on a Smart Notes field means "nothing of my own": the field uses Smart Notes' model.
Pick a **Provider** and **Model** on the field to give it its own.

### CPU and GPU mode

Where an omnia-infer server runs a model: on its processor (**CPU**: works on any computer, slower)
or on its graphics card (**GPU**: much faster, needs a card that can run it). Each mode lists its
own models, and a model may be [installed](#installed-model) for one mode or both; a mode the
server cannot run is greyed out with its reason.

## Omnia · Local runtime

### Native runtimes

The tab of *AI settings* that installs what Omnia cannot carry inside Anki: omnia-infer, to run
models on this computer, and **Other runtimes** such as the audio codec that cuts cloze audio.

### omnia-infer

Omnia's own model server. Installed from **Native runtimes**, it runs text, speech, voice and
sentence-embedding models on this computer, or on another machine you run, and Omnia reaches it as
an [endpoint](#endpoint). See [omnia-infer](../ai-settings/omnia-infer.md).

### Prepare

Installing the runtime a model needs on omnia-infer, for CPU or GPU: *Native runtimes* →
**Models** → **Prepare**. It is shared by every size on the model's card. Only a prepared model
can be [installed](#installed-model) on the omnia-infer card in **🔑 Keys**.

### Installed (model)

A model whose [weights](#weights) are on the server for a mode: every request that names it in
that mode can use it, and it loads when one first does. On an endpoint's card in **🔑 Keys** it
says **Installed · 2.5 GB**; one not installed yet says **⬇ Download · 2.5 GB** (pick it and
**Save** to install it). Every model picker lists only installed models. **🗑 Remove** on its row
uninstalls it, for CPU and GPU.

### Weights

The model itself: the large files of numbers it has learned, often hundreds of megabytes.
omnia-infer downloads them when you install a prepared model on its card (**⬇ Download**, then
**Save**), and deletes them when you remove it (**🗑**); the runtime stays prepared.
