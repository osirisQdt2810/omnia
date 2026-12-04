# How to study with Learning Quiz

Learning Quiz is a note type for learning a technical subject in small steps: a programming
language, a library, a system you have to understand. Every card asks **one thing**, and almost
every card **grades itself**: you pick an option, type one value or tap lines in order, and the
card knows whether you were right. Omnia's **Memory Stages** turns that result into the card's
grade, so the schedule follows what you actually knew rather than the button you felt like
pressing.

The note type ships with Omnia; the cards are yours. Every example below is invented.

## How to study

Every card has the same rhythm: **think first, answer, then read the back**. The front tells
you what to do: under the question, a small **What to do** box lists two to four steps for that
card's format. Once you have answered a card twice, the box folds to one line with its key step;
click the line to open it again. Without Omnia (on a phone, in a preview) it always shows in
full.

### Every day

1. **Reviews first, then new cards.** Click the subject's top deck and press **Study Now**. With
   the deck options in *Recommended settings*, Anki shows the day's due reviews first, then the
   new cards in their set order.
2. **Study the parent deck, not the modules one by one.** The module decks are numbered so that
   A→Z order is learning order (*Subject::01 Basics*, *Subject::02 Functions*…), and new cards
   come module by module, each in the order its cards were added. A card never comes before the
   cards it builds on.
3. **Keep the number small and steady.** Five new cards every day beat thirty on a Sunday: each
   new card comes back for reviews over the following weeks.

### Starting a new module

- **Read the module deck's description.** Click the module's deck: the screen with **Study Now**
  shows its description, with the module's goals and the lesson its cards come from.
- **Ideally, do that lesson first**, about 10 to 20 minutes, before the module's first card. The
  cards test and fix what the lesson taught; they do not replace it.
- A module starts with its easiest cards (concept checks, worked examples); the later ones build
  on them.

### What each card asks of you

| Family | Formats | On the front | On the back |
|---|---|---|---|
| Reading code | PM, KC, SB | read the code and answer in your head, then press the number of the option that matches | why each option is right or wrong, then the explanation |
| Numbers | PT, NE | work it out (paper is fine), type one value, press Enter | your value, the answer, and how close counts |
| Order | PO | picture the whole procedure, then tap the lines in the order they run | the right order, each line ✓ or with the place you gave it |
| Ideas and choices | CQ, CC, DL, SC | name the term, the difference, the part or your choice first, then pick it | why each option is right or wrong, the figure, the explanation |
| Worked examples | WE, FE | read each step and its reason (on a faded example, fill the blank steps yourself first), then answer the question aloud | the model answer and its key points to untick, or the options with their why |
| Explain why | EW | say two or three points aloud, then turn the card over | the model answer and its key points: untick each one you missed |

A *Concept check* or a *Faded example* can also be a Self card: you answer aloud, turn the card
over and untick what you missed, as its box says.

### Grade honestly

- **0 = I don't know.** When you do not know, press **0** (or *I don't know*, or Enter in an
  empty box) instead of guessing. A lucky guess is graded Good and brings the card back too late;
  an honest "I don't know" brings it back soon, which is what you need.
- **Answer before you look.** Predict the output, name the part, picture the order *before* you
  read the options: recognising an answer is easier than recalling it, and the box asks for the
  recall.
- **Untick strictly** on a Self card: a key point you only half said is a point you missed.

### When you miss

A quiz turns over about two seconds after a wrong answer. Use them, then the back:

1. Read the **why** under the option you picked: it names the mistake.
2. Look at the **figure** and read the **explanation**.
3. Say the right answer once, in your own words, before the next card.

### When a module goes badly

When you miss **more than about one card in three** in a module, stop new cards for the day:
finish your reviews and leave the module's other new cards for tomorrow (they wait in their
order). Redo the module's source lesson, named in its deck's description, before you go on.
Pushing through only adds cards you will keep failing.

### A walkthrough: three cards

The three cards are invented.

**A worked example (WE, a Self card).** The question: *Why is the mean of 2, 4 and 9 equal to
5?* Below it, three labelled steps: *Add: 2 + 4 + 9 = 15*, *Count: there are 3 numbers*,
*Divide: 15 / 3 = 5*. The box says: read each step and its reason, answer the question aloud,
flip, untick what you missed. You say "add them all, then divide by how many there are" and turn
the card over. The back lists three key points; you said two, so you untick the third. Omnia
grades the card Hard.

**A predict-the-output card (PM, a Quiz card).** The code sorts the list `[3, 1, 2]` and prints
its last item. Before you look at the options you say "3": sorted, the list ends with its
largest item. You press the number shown next to 3: it turns green, the card turns over by
itself, and Omnia grades it Good. Had you picked 2, the why under it would have said that 2 is
the last item before sorting.

**A self-explain card (EW, a Self card).** *Why does `len` of a list not get slower as the list
grows?* You say two points aloud: the list keeps a count of its items, and `len` reads that count
instead of walking through the list. You turn the card over: the back lists three key points,
the third being "no scan of the items". You said it in other words, so you leave all three
ticked: Good.

### Finding this guide again

*Tools → Omnia* → the **Sample Library** tile → *Configure…*, then select **Learning Quiz**: this
guide is shown beside the list, in English or Vietnamese.

## Grading tips

Most Learning Quiz cards grade themselves: what you pick, type, tap or tick is measured, and the
measured grade replaces the button you press. Set Omnia's grading features up once for the decks
that hold these cards:

| Feature | For these decks | Why |
|---|---|---|
| **Memory Stages** | on; *Expose to card templates* on (the default); nothing else to set up | it receives each card's score and turns it into the grade |
| **Auto Flip** | off for these decks | it turns a card over while you think, and grades a Self card Good before you tick |
| **Overdue Guard** | on | after a break it lowers only a grade nothing measured |
| **Grading Status** | label shown | it says which feature will grade the card, and which one did |
| **Typing Accuracy** | no effect: leave it as it is | it grades only cards with Anki's typing box, and these cards have none |
| **Voice Answer** | do not record on these cards | it has nothing to grade here, and recording turns the card over before you answer |

- **Memory Stages: on, with no setup.** Switch it on in *Tools → Omnia*, under *Reviewing*. A
  Quiz card sends its score on its own, and a Self card sends your ticks once you touch the
  checklist. Leave **Learning Quiz** out of its note types (or set its *Answer field* to
  **(none)**), so its *answer overlay* stays off: a Quiz card already runs its own quiz, and on a
  Self card the overlay would ask a second question under yours.
- **Auto Flip: off for these decks.** In the deck list, the deck's gear → **Omnia:
  Auto-Flip…**, then untick *Auto-flip in this deck*. Do it for every deck that holds these
  cards: a parent deck's setting does not reach its subdecks. If you would rather not, keep Auto
  Flip paused while you study them (Ctrl+J; it starts paused every time Anki opens).
  - In **Auto** mode the question turns over on a timer, possibly while you are still thinking,
    and an unanswered quiz then gets Auto Flip's Good.
  - In **Semi-auto** mode you turn the question over yourself, then the answer side is graded
    Good after its delay. A Quiz card keeps its measured grade, but the card may move on before
    you have read why you missed; a Self card whose checklist you have not touched yet is graded
    Good, whatever you recalled.
- **Overdue Guard: on.** On a late card it lowers an unmeasured Hard, Good or Easy. A quiz answer
  and a touched checklist are measured, so it acts only on a Self card whose checklist you left
  alone, or a Quiz card turned over without an answer.
- **Grading Status: label shown.** By default it sits in Anki's bottom bar, after Edit. On a
  Quiz card's front it lists **Quiz**; on the back it names the grade and who set it. Hover or
  click it for the details.
- **Typing Accuracy: no effect.** No card of this note type uses Anki's typing box: the typed
  answer is the card's own box. Leaving it on for your other decks changes nothing here.
- **Voice Answer: do not record on these cards.** It looks for key phrases in a field called
  KeyPhrases, and this note type keeps its checklist in KeyPoints, so it never grades these
  cards. A recording on a Quiz card's front turns the card over as soon as it is transcribed
  (its default), before you have answered.

### Who decides the grade

The grade starts as the button you press. Memory Stages then replaces it with the measured
grade (a quiz answer or a touched checklist), Again and Easy included; a measured grade is never
Easy. Overdue Guard comes last and lowers only a grade nothing measured. Typing Accuracy and
Voice Answer have their places in that order too, but never act on these cards. The full table
is in *How your answers are graded*.

### Traps to avoid

- **Auto Flip on these decks.** In Semi-auto mode a Self card is graded Good after the answer
  delay, before you have unticked anything; in Auto mode a quiz is turned over unanswered.
- **Turning a Quiz card over before you answer** (with Show Answer or Space). Nothing is
  measured: the button you press grades it, and Overdue Guard may lower it when the card is late.
- **Guessing instead of 0.** A guess that happens to be right is graded Good, and the card comes
  back when you no longer know it.
- **Leaving a Self checklist untouched when you missed a point.** Untouched, the button you press
  grades the card; untick what you missed, and the ticks grade it.

## Install

1. *Tools → Omnia* → the **Sample Library** tile → *Configure…*, select **Learning Quiz** and
   press **Install**. It creates the note type **Learning Quiz**: its fields, the two card
   templates and their styling.
2. Switch on **Memory Stages** (*Tools → Omnia*, under *Reviewing*) if it is off. Nothing has to
   be set up in it for this note type; keep its setting *Expose to card templates* on (the
   default).
3. Switch **Auto Flip** off for the decks that hold these cards (see *Grading tips*).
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
the question, the code if there is any, the **What to do** box (see *How to study*), the worked
steps on a faded example, a figure when the figure is part of the question, then the answer
widget. The footer says which keys work.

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
comparison. The front asks, with the same **What to do** box; answer in your head or out loud,
then turn the card over.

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

Which grading features to switch on or off for these decks, and why, is in *Grading tips* near
the top of this guide. Keep Memory Stages' *Expose to card templates* on: the card id it passes
keeps a late score off the next card and seeds the shuffle of the options.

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
  *Grading tips*, or pause it with Ctrl+J.
- **The What to do box is folded to one line.** You have answered the card at least twice; click
  the line to open the steps.
- **The number keys do nothing.** Click once on the card so it has the keyboard, then press the
  number.
- **The grade is not the button I pressed.** That is the measured grade replacing it; Grading
  Status says who set it.
- **A typed answer was marked wrong but it is right.** Check the card's Accept field: widen the
  tolerance or add the spelling under `also`. For an answer of 0, give an absolute tolerance.
- **The card says "This card needs Options and an AnswerKey".** Fill both: the options, and the
  letter of the right one.
