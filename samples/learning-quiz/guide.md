# How to study with Learning Quiz

Learning Quiz is a note type for learning a technical subject in small steps: a programming
language, a library, a system you have to understand. Every card asks **one thing**, and almost
every card **grades itself**: you pick an option, type one value or tap lines in order, and the
card knows whether you were right. Omnia's **Memory Stages** turns that result into the card's
grade, so the schedule follows what you actually knew rather than the button you felt like
pressing.

The note type ships with Omnia; the cards are yours. Every example below is invented.

## Install

1. *Tools → Omnia* → the **Sample Library** tile → *Configure…*, select **Learning Quiz** and
   press **Install**. It creates the note type **Learning Quiz**: its fields, the two card
   templates and their styling.
2. Switch on **Memory Stages** (*Tools → Omnia*, under *Reviewing*) if it is off. Nothing has to
   be set up in it for this note type; keep its setting *Expose to card templates* on (the
   default).
3. Switch **Auto Flip** off for the decks that hold these cards (see *Recommended settings*).
4. Add your cards, or import them. Each note makes one card: put any text (an *x* will do) in
   **QuizCard** or in **SelfCard**, then fill the fields that card uses (see *The fields*).

If you already have a note type called **Learning Quiz** with every field and card template of
the sample, the library shows **In your collection**. Press **Update** to bring its templates and
styling to this version, or **Mark as installed** to record it without changing anything.

## Quick reference

| Card | What you do | Who grades |
|---|---|---|
| **Quiz**, choice | pick one option: click it, or press its number; **0** = I don't know | your pick |
| **Quiz**, typed | type one value, then Enter; an empty Enter = I don't know | the value you typed |
| **Quiz**, order | tap the lines in the order they belong; **0** = I don't know | your taps |
| **Self**, checklist used | answer in your head or aloud, turn the card over, untick the key points you missed | your ticks |
| **Self**, checklist left alone | answer in your head or aloud, turn the card over, press a button | you |

"Your pick", "the value you typed", "your taps" and "your ticks" are measured: Memory Stages turns
them into the grade, and it replaces the button you press on the back. See *How your answers are
graded*.

## The two card templates

### Quiz

The front shows a row of chips (the subject, the module, the card's place in it, and its format),
the question, the code if there is any, the worked steps on a faded example, a figure when the
figure is part of the question, then the answer widget. The footer says which keys work.

When you answer, the card colours the result, shows why, reports the score to Omnia and turns
itself over: after about one second when you were right, about two when you were not, so you can
read the explanation of your mistake.

The back repeats the question in small type, then says what you answered ("You picked 2 · the
answer is 3", "You typed 0.3 · the answer is 0.25") and lists every option with ✓ or ✗ and the
reason it is right or wrong. Then come the figure, the explanation and a footer with what the card
builds on, its source and its ID. A line under the explanation says whether Omnia graded the card
from your answer or whether you should grade it yourself.

### Self

For what cannot be checked by a program: a worked example to study, a "why" to explain, an open
comparison. The front asks; answer in your head or out loud, then turn the card over.

The back shows the model answer and its **key points**, all ticked. Untick each point you missed.
The first time you touch the list, the card starts reporting "ticked out of total" to Omnia, and
it reports again on every change. If you leave the list alone, the button you press grades the
card.

Be honest with the ticks: a point you only half said is missed.

## The 13 formats

The **Format** field holds the format's two-letter ID; the card shows its name.

| ID | Format | It asks you to | Card · answered by |
|---|---|---|---|
| CQ | Concept check | recall one term or fact that later cards rely on | Quiz · choice, or Self |
| PM | Predict the output | say exactly what a piece of code prints, when that is not a single number | Quiz · choice |
| PT | Predict the value | give the one number (or True/False) a piece of code returns | Quiz · typed |
| KC | Code cloze | pick the missing token or line of an idiom | Quiz · choice |
| PO | Put in order | order the steps of a procedure | Quiz · order |
| SB | Spot the bug | find the wrong line in code that fails | Quiz · choice |
| WE | Worked example | study a solved problem with labelled steps, then explain one step | Self |
| FE | Faded example | finish a worked example whose last steps are blank | Quiz · choice, or Self |
| EW | Explain why | explain a mechanism or what happens if something changes | Self |
| CC | Compare | tell two similar things apart on one point | Quiz · choice |
| DL | Label the diagram | name the part of a figure marked with "?" | Quiz · choice |
| SC | Scenario | choose the best approach for a concrete situation | Quiz · choice |
| NE | Estimate | estimate a size or a count, roughly | Quiz · typed |

### Choice: pick one option

Each option is numbered 1, 2, 3… on screen; click one or press its number. **0**, or the
*I don't know* button, gives up honestly: it counts as wrong and shows you the answer.

- The options are **shuffled at every review**, and stay in the same order if the card is drawn
  again during the same showing. So you remember the answer, not its position.
- After your pick, the right option turns green, a wrong pick turns red, and the reason under
  your pick says why it is right or wrong.
- Options of a *Predict the output* or *Code cloze* card, and options that span several lines,
  are shown exactly as written, in a code font.

Example (invented), a *Predict the output* card: the code is `print(7 // 2)` and the options are
3, 3.5, 4 and 3.0. Picking 3.5 shows "That is 7 / 2, true division" under it and marks 3 as the
answer.

### Typed: one value

Type one value and press Enter (or *Check*). The value is read the way a programmer writes it:

| You type | Read as |
|---|---|
| 0.25, .25, 2.5e-1 | 0.25 |
| 1/4 | 0.25 |
| tensor(0.2500) | 0.25: the wrapper is dropped |
| True, false | true or false |
| spaces anywhere | ignored |

The card's **Accept** field says how close is close enough: within an absolute amount (for an
exact result, such as 0.25 give or take 0.000001), within a share of the answer (for an
estimate, such as 10%), or one of a few other spellings it should accept. Without Accept, the
**Answer** field is the value, and only that value counts.

Example (invented), an *Estimate* card: "A book has 300 pages of about 400 words each. Estimate
the words, in thousands." The answer is 120, accepted within 10%: 110 and 130 are right, 100 is
not.

An empty Enter means "I don't know". The back shows what you typed, the answer and what was
accepted.

### Order: tap the lines in order

The lines are shuffled, never in the right order, and shown exactly as written, in a code font.
Tap them in the order they belong, or press the number shown next to each line; *Reset* starts
again. When the last line is tapped:

- all lines in place → right;
- anything else → wrong. A procedure in the wrong order is a wrong procedure, so there is no
  half credit.

Each misplaced line then shows where you put it and where it belongs ("2 → 4"). The back lists
the right order and marks each line ✓, or with the place you gave it.

### Self: the key-point checklist

The back lists two to four key points, all ticked. Untick the ones you missed:

| You leave | Grade |
|---|---|
| every point ticked | Good (Hard if you took more than 60 seconds to answer) |
| some points ticked | Hard |
| no point ticked | Again |
| the list untouched | the button you press |

The time is counted from the moment the question appeared until you turned the card over.

## How your answers are graded

### The grade each answer gets

| Your answer | Grade |
|---|---|
| right, within 60 seconds | Good |
| right, after more than 60 seconds | Hard |
| wrong, or I don't know | Again |
| a Self checklist | see *Self: the key-point checklist* |
| a Quiz card turned over without answering | the button you press |

- The measured grade **replaces the button** you press on the back: Again, Hard, Good or Easy all
  record the measured grade. It is never Easy.
- 60 seconds is Memory Stages' *Slow answer* setting. A card you are often slow on is usually a
  card that asks too much at once: split it.
- **Grading Status** shows it as it happens. On a Quiz card's front its label lists **Quiz**, and
  its panel says Memory Stages is "waiting for a quiz answer"; on the back the label gives the
  grade and who set it, such as "→ Good by Memory Stages". A Self card is listed only once you
  touch its checklist, because it may never report.

### Who decides, in order

| Step | Who | Acts on | What it does |
|---|---|---|---|
| 0 | **Your button** | every card | the starting grade |
| 1 | **Memory Stages** | an answered Quiz card, a touched Self checklist | replaces it with the measured grade |
| 2 | **Overdue Guard** | late cards whose grade nothing measured | lowers Hard, Good or Easy; never raises a grade |

So Overdue Guard only ever touches a Self card whose checklist you left alone, or a Quiz card you
turned over without answering.

### Without Omnia

On AnkiMobile, AnkiDroid or in a preview there is no Omnia. The widgets still work and still show
right and wrong, the options keep the order they were written in (the lines of an order card are
still shuffled), and the card says "grade yourself": use the buttons. Nothing is reported, and on
a phone you turn the card over yourself.

## The fields

The field names and their order are fixed: an importer relies on them.

| Field | What it holds |
|---|---|
| **ID** | a unique key such as `PY-01-008` (subject, module, number); the first field, and what Browse sorts by |
| **Track**, **Module**, **Seq** | the subject, the module and the card's place in it (`8/12`), shown as chips |
| **Format** | the format's two-letter ID, such as `PM` |
| **Grading** | `choice`, `typed`, `order` or `self` |
| **Prompt** | the question |
| **Code** | the code the question is about, as plain text or as highlighted code |
| **Steps** | the steps of a worked or faded example, each with a short label; a blank step shows "?" |
| **Options** | the options in their stored order (A, B, C…); for an order card, the lines in the right order |
| **AnswerKey** | the right option's letter: A for the first option, B for the second… |
| **OptionWhy** | one line per option: why it is right or wrong |
| **Answer** | typed: the answer; Self: the model answer; choice: an optional note shown on the back |
| **Accept** | typed: the value and what else counts (see *Typed: one value*) |
| **KeyPoints** | Self: the checklist, two to four points |
| **Explanation** | one to three sentences, shown on the back under the figure |
| **FigureFront** | a figure shown with the question: only one that does not give the answer away |
| **FigureBack** | the figure that explains the answer (without it, FigureFront is shown again) |
| **Prereq** | the IDs of the earlier cards this one builds on |
| **Source** | the lesson or documentation it comes from |
| **Verified** | how the answer was checked; empty, together with the tag `verify`, while it is not |
| **QuizCard**, **SelfCard** | which card the note makes: put text in exactly one of them |

**Lists** (Steps, Options, OptionWhy, KeyPoints, and the object in Accept) are best written as
JSON by an importer, for example `["3", "3.5", "4", "3.0"]` for Options and
`{"value": 0.25, "abs_tol": 0.000001, "also": ["1/4"]}` for Accept (or `"rel_tol": 0.1` for 10%).
By hand in the editor, separate the items with `||` instead: `3 || 3.5 || 4 || 3.0`.

A note tagged `verify` shows a red **verify** chip: check that card before you rely on it.

## Recommended settings

### Omnia features

| Feature | Setting | Why |
|---|---|---|
| **Memory Stages** | on; *Expose to card templates* on | it receives the score and grades the card; the card id it passes keeps a late score off the next card and seeds the shuffle |
| **Auto Flip** | off for these decks | a quiz needs thinking time, and a Self card needs your judgement |
| **Overdue Guard** | on | it lowers only grades nothing measured, after a break |
| **Grading Status** | label shown | it shows "waiting for a quiz answer" and who set the grade |
| **Typing Accuracy** | no effect | no card of this note type uses Anki's typing box |

- **Auto Flip off.** In the deck list, the deck's gear → **Omnia: Auto-Flip…**, then untick
  *Auto-flip in this deck*. Do it for every deck that holds these cards: a parent deck's setting
  does not reach its subdecks. If you would rather not, keep Auto Flip paused while you study
  them (Ctrl+J; it starts paused every time Anki opens).
- **Why not Auto Flip?** In Auto mode the question turns over on a timer, possibly while you are
  still thinking, and an unanswered quiz then gets Auto Flip's Good. In Semi-auto mode a Self card
  whose checklist you left alone is graded Good after the delay, whatever you recalled.

### Deck options

Give the decks of one subject a module each, numbered so that alphabetical order is learning
order (*Subject::01 Basics*, *Subject::02 Functions*…), and add each module's cards in the order
they should be learned. Then give those decks a deck options preset like this:

| Option | Value | Why |
|---|---|---|
| New cards/day (the preset) | high, such as 999 | a module deck must never stop first, or the next module would start before this one ends |
| New cards/day (*This deck*, on the subject's top deck) | your daily number, such as 5 | the real limit for the subject |
| Insertion order | Sequential | new cards keep the order you added them in |
| New card gather order | Deck | modules one after the other, each in the order you added its cards |
| New card sort order | Order gathered | no reshuffling: exactly the learning order |
| New/review order | Show after reviews | reviews first, then the day's new cards as one ordered block |
| FSRS | on, desired retention 0.90 | the schedule learns from the measured grades |

Reviews still mix every module and subject on their own; only new cards come in order. A card
that builds on another is then never shown before it.

## When something looks wrong

- **The options are in the same order at every review.** Memory Stages is off, or its *Expose to
  card templates* is off, or you are on another app or in a preview.
- **The card turned over before I answered.** Auto Flip is on for that deck: switch it off as in
  *Recommended settings*, or pause it with Ctrl+J.
- **The number keys do nothing.** Click once on the card so it has the keyboard, then press the
  number.
- **The grade is not the button I pressed.** That is the measured grade replacing it; Grading
  Status says who set it.
- **A typed answer was marked wrong but it is right.** Check the card's Accept field: widen the
  tolerance or add the spelling under `also`. For an answer of 0, give an absolute tolerance.
- **The card says "This card needs Options and an AnswerKey".** Fill both: the options, and the
  letter of the right one.
