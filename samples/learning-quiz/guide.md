# Learning Quiz study guide

## What it's for

This sample is for learning a technical subject in small steps: a programming language, a
library, a system you have to understand. Every card asks one thing, and almost every card grades
itself, so your schedule follows what you actually knew rather than the button you felt like
pressing. The note type ships with Omnia; the cards are yours.

## How it works

| Card | You answer by | The grade comes from |
|---|---|---|
| **Quiz** | picking an option, typing one value, or tapping lines in order | the card: it knows whether you were right |
| **Self** | answering aloud, then unticking the key points you missed | your ticks |

- **One note makes one card**, in one of 13 formats: predict the output, spot the bug, put in
  order, explain why, and so on. A **What to do** box under the question lists the steps for it.
- **Cards are grouped by module.** Module decks are numbered so that A→Z order is learning order,
  and new cards come in the order they were added, so a card never comes before the cards it
  builds on.
- **Memory Stages** turns each card's result into the card's grade.

## How to study

1. **Once:** install the sample (Reference → Install and update), set up grading as listed in
   Grading, and give the decks the options in Reference → Deck options.
2. **Before a new module:** click its deck and read the description, with its goals and the lesson
   its cards come from. Ideally do that lesson first, 10 to 20 minutes: the cards test it, they do
   not replace it.
3. **Every day:** click the subject's top deck, not a module, and press **Study Now**. Reviews come
   first, then the new cards in their order.
4. **Keep new cards small and steady:** five a day beats thirty on a Sunday.
5. **When a module goes badly,** missing more than about one card in three, stop new cards for the
   day, finish your reviews, and redo the module's lesson before you go on.

**On each card:** think first, answer, then read the back.

- **Options:** answer in your head first, then click the matching option or press its number.
- **One value to type:** work it out (paper is fine), type it, press Enter.
- **Lines to put in order:** picture the whole procedure, then tap the lines in the order they run.
- **Self:** answer aloud, turn the card over, untick each key point you missed.
- **Don't know?** Press **0**, *I don't know*, or Enter in an empty box, instead of guessing.
- **Missed it?** Read the reason under your pick, the figure and the explanation, then say the
  right answer once in your own words.

## Grading

Most cards grade themselves: what you pick, type, tap or tick is measured, and that grade replaces
the button you press. Set Omnia's grading features up once for the decks with these cards:

| Feature | For these decks | Why |
|---|---|---|
| **Memory Stages** | on; *Expose to card templates* on (the default); nothing else to set up | it receives each card's score and turns it into the grade |
| **Auto Flip** | off for these decks | it turns a card over while you think, and grades a Self card Good before you tick |
| **Overdue Guard** | on | after a break it lowers only a grade nothing measured |
| **Grading Status** | label shown | it says which feature will grade the card, and which one did |
| **Typing Accuracy** | no effect: leave it as it is | it grades only Anki's typing box, and these cards have their own |
| **Voice Answer** | optional, to answer a Quiz card aloud | what you say is picked, typed or tapped as if by hand, and measured the same way; it grades nothing itself |

- **Auto Flip off:** in the deck list, the deck's gear → **Omnia: Auto-Flip…**, untick *Auto-flip
  in this deck*. Do it for every deck with these cards (a parent deck's setting does not reach
  its subdecks), or keep Auto Flip paused with Ctrl+J while you study them.
- **Memory Stages:** leave **Learning Quiz** out of its note types (or set its *Answer field* to
  **(none)**), so its answer overlay does not ask a second question under the card's own.
- **Voice Answer, to answer aloud:** say the option's number, letter or words, a value, or the
  lines' numbers in order; "zero" or "I don't know" is 0, and each is measured as a tap. A Self
  card is turned over before you tick: answer it aloud without recording.

**Who decides.** The grade starts as the button you press. Memory Stages replaces it with the
measured grade, Again and Easy included; a measured grade is never Easy. Overdue Guard comes last
and lowers only a grade nothing measured.

**Grade honestly:**

- **0 instead of a guess.** A lucky guess is graded Good and brings the card back too late.
- **Answer before you look at the options.** Recognising an answer is easier than recalling it.
- **Untick strictly** on a Self card: a point you only half said is a point you missed.

**Avoid:**

- **Turning a Quiz card over before you answer** (Show Answer or Space): nothing is measured, and
  your button grades it.
- **Leaving a Self checklist untouched when you missed a point:** untouched, your button grades
  it.

## Reference

### Terms

- **Quiz card / Self card:** the two card templates. A Quiz card checks your answer itself; a Self
  card shows the model answer and a checklist for you to judge.
- **Format:** what a card asks of you, as a two-letter ID such as PM (Predict the output).
- **Module:** one deck of a subject, learned in order.
- **Key points:** the two to four points a Self card's answer must contain.
- **Measured grade:** a grade set from what you did (a pick, a typed value, taps, ticks), not from
  a button.
- **What to do box:** the steps under each question for its format; once you have answered a card
  twice, it folds to one line with its key step (click to open it).
- **Expose to card templates:** a Memory Stages setting that passes each card's id to the
  templates: it keeps a late score off the next card and shuffles the options.

### The two card templates

**Quiz.** The front shows chips (subject, module, the card's place in it, format), the question,
any code, the **What to do** box, a faded example's steps, a figure when it is part of the
question, then the answer widget; the footer lists the keys that work. When you answer, the card
colours the result, shows why, reports the score to Omnia and turns itself over: after about one
second when you were right, two when not. The back says what you answered ("You picked 2 · the
answer is 3", "You typed 0.3 · the answer is 0.25"), lists every option with ✓ or ✗ and its
reason, then the figure, the explanation, and what the card builds on, its source and ID. A line
under the explanation says whether Omnia graded the card or you should grade yourself.

**Self.** For what a program cannot check: a worked example, a "why" to explain, an open
comparison. Answer in your head or aloud, turn the card over, and untick each key point you
missed. The first touch on the list starts reporting "ticked out of total" to Omnia, again on
every change; leave it alone and your button grades the card.

### The 13 formats

The **Format** field holds the ID; the card shows the name.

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

**Choice.** The options are numbered on screen; click one or press its number. **0**, or *I don't
know*, counts as wrong and shows the answer. The options are shuffled at every review, so you
remember the answer, not its place. Example: for `print(7 // 2)` with options 3, 3.5, 4 and 3.0,
picking 3.5 shows "That is 7 / 2, true division" and marks 3 as the answer.

**Typed.** Type one value and press Enter (or *Check*); an empty Enter means "I don't know". The
value is read the way a programmer writes it:

| You type | Read as |
|---|---|
| 0.25, .25, 2.5e-1 | 0.25 |
| 1/4 | 0.25 |
| tensor(0.2500) | 0.25: the wrapper is dropped |
| True, false | true or false |
| spaces anywhere | ignored |

The card's **Accept** field says how close counts: within an amount (0.25 give or take
0.000001), within a share of the answer (10% for an estimate), or a few other spellings. Without
Accept, only the **Answer** value counts. Example: a book of 300 pages of about 400 words, in
thousands of words: 120 within 10%, so 110 and 130 are right and 100 is not.

**Order.** The lines are shuffled, never in the right order. Tap them in order, press the
number by each line, or say the numbers in order (Voice Answer); *Reset* starts again. Only all lines in place is right: a procedure in the
wrong order is wrong. Each misplaced line then shows where you put it and where it belongs
("2 → 4").

### How your answers are graded

| Your answer | Grade |
|---|---|
| right, within 60 seconds | Good |
| right, after more than 60 seconds | Hard |
| wrong, or I don't know | Again |
| a Quiz card turned over without answering | the button you press |

| On a Self card you leave | Grade |
|---|---|
| every point ticked | Good (Hard if you took more than 60 seconds to answer) |
| some points ticked | Hard |
| no point ticked | Again |
| the list untouched | the button you press |

Example (Self): *Why is the mean of 2, 4 and 9 equal to 5?* You say "add them all, then divide by
how many there are"; the back lists three key points and you said two, so you untick the third:
Hard.

| Step | Who | Acts on | What it does |
|---|---|---|---|
| 0 | **Your button** | every card | the starting grade |
| 1 | **Memory Stages** | an answered Quiz card, a touched Self checklist | replaces it with the measured grade |
| 2 | **Overdue Guard** | late cards whose grade nothing measured | lowers Hard, Good or Easy; never raises a grade |

- 60 seconds is Memory Stages' *Slow answer after* setting; on a Self card it counts until you turn
  the card over. A card you are often slow on usually asks too much at once: split it.
- **Grading Status** shows it live. On a Quiz card's front its label lists **Quiz** and its panel
  says Memory Stages is "waiting for a quiz answer"; on the back the label gives the grade and who
  set it, such as "→ Good by Memory Stages". A Self card is listed only once you touch its
  checklist.
- **Without Omnia** (AnkiMobile, AnkiDroid, a preview), the widgets still show right and wrong,
  the options keep their written order (an order card's lines are still shuffled), nothing is
  reported, and the card says "grade yourself": use the buttons.

### Fields

The field names and their order are fixed: an importer relies on them.

| Field | What it holds |
|---|---|
| **ID** | a unique key such as `PY-01-008` (subject, module, number); the first field, and what Browse sorts by |
| **Track**, **Module**, **Seq** | the subject, the module and the card's place in it (`8/12`), shown as chips |
| **Format** | the format's two-letter ID, such as `PM` |
| **Grading** | `choice`, `typed`, `order` or `self` |
| **Prompt** | the question |
| **Code** | the code the question is about, plain or highlighted |
| **Steps** | the steps of a worked or faded example, each with a short label; a blank step shows "?" |
| **Options** | the options in their stored order (A, B, C…); for an order card, the lines in the right order |
| **AnswerKey** | the right option's letter: A for the first option, B for the second… |
| **OptionWhy** | one line per option: why it is right or wrong |
| **Answer** | typed: the answer; Self: the model answer; choice: an optional note on the back |
| **Accept** | typed: the value and what else counts |
| **KeyPoints** | Self: the checklist, two to four points |
| **Explanation** | one to three sentences, on the back under the figure |
| **FigureFront** | a figure shown with the question: only one that does not give the answer away |
| **FigureBack** | the figure that explains the answer (without it, FigureFront is shown again) |
| **Prereq** | the IDs of the earlier cards this one builds on |
| **Source** | the lesson or documentation it comes from |
| **Verified** | how the answer was checked; empty, with the tag `verify`, while it is not |
| **QuizCard**, **SelfCard** | which card the note makes: put text (an *x* will do) in exactly one |

In the editor, separate list items (Steps, Options, OptionWhy, KeyPoints) with `||`, as in
`3 || 3.5 || 4 || 3.0`. An importer may write them as JSON lists instead, and Accept as an object
such as `{"value": 0.25, "abs_tol": 0.000001, "also": ["1/4"]}` (or `"rel_tol": 0.1` for 10%). A
note tagged `verify` shows a red **verify** chip: check it before you rely on it.

### Deck options

Give each module its own deck, numbered so that alphabetical order is learning order
(*Subject::01 Basics*, *Subject::02 Functions*…), and add each module's cards in the order they
should be learned. Then give those decks a preset like this:

| Option | Value | Why |
|---|---|---|
| New cards/day (the preset) | high, such as 999 | a module deck must never stop first, or the next module would start before this one ends |
| New cards/day (*This deck*, on the subject's top deck) | your daily number, such as 5 | the real limit for the subject |
| Insertion order | Sequential | new cards keep the order you added them in |
| New card gather order | Deck | modules one after the other, each in the order you added its cards |
| New card sort order | Order gathered | no reshuffling: exactly the learning order |
| New/review order | Show after reviews | reviews first, then the day's new cards as one ordered block |
| FSRS | on, desired retention 0.90 | the schedule learns from the measured grades |

Reviews still mix every module and subject; only new cards come in order.

### When something looks wrong

- **The card turned over before I answered.** Auto Flip is on for that deck: switch it off
  (Grading), or pause it with Ctrl+J.
- **The options are in the same order at every review.** Memory Stages or its *Expose to card
  templates* is off, or you are on another app or in a preview.
- **The What to do box is one line.** You have answered the card at least twice; click the line.
- **The number keys do nothing.** Click once on the card so it has the keyboard.
- **The grade is not the button I pressed.** The measured grade replaced it; Grading Status says
  who set it.
- **A typed answer was marked wrong but it is right.** Widen the tolerance in the card's Accept
  field, or add the spelling under `also`. For an answer of 0, give an absolute tolerance.
- **The card says "This card needs Options and an AnswerKey".** Fill both: the options, and the
  letter of the right one.

### Install and update

*Tools → Omnia* → **Samples**, select **Learning Quiz** and press **Install**. It creates the
note type **Learning Quiz**: its fields, the two card templates and their styling. Switch on
**Memory Stages** if it is off; nothing has to be set up in it for this note type.

- **In your collection:** a note type of this name already has every field and card template.
  Press **Update** to bring its templates and styling to this version, or **Mark as installed**
  to record it without changing anything.
- **Update available:** press **Update**; your fields and notes are kept.
