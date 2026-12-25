# Learning Quiz study guide

## How to use

Learn a technical subject in small steps. Most cards grade themselves. Each
[note](../../guidance/glossary/README.md#note) makes one [card](../../guidance/glossary/README.md#card):
the one whose marker [field](../../guidance/glossary/README.md#field) (**QuizCard** or
**SelfCard**) holds any text, such as *x*. A Quiz card asks the way its **Grading** field says.

| Card | What it asks | What you do | Needs fields |
|---|---|---|---|
| **Quiz**, *choice* | a question and its options | press the number of your answer | **Prompt**, **Options** (split by \|\|), **AnswerKey** (A, B…); **OptionWhy** gives each option's reason |
| **Quiz**, *typed* | a question with one value | type it, press Enter | **Prompt**, **Answer** (a number) or **Accept** |
| **Quiz**, *order* | lines, shuffled | tap them in the order they run | **Prompt**, **Options** (the lines in the right order) |
| **Self** | an open question | answer aloud, untick the key points you missed | **Prompt**, **Answer**; **KeyPoints** makes the checklist |

**Code**, **Steps**, **FigureFront** and **Explanation** add to any card. Without **Grading**, a Quiz
card with **Options** is a choice, one without is typed; *self* gives nothing to tap: grade yourself.

You study the first module of a Python subject:

1. **Set it up once.** In *Tools → Omnia* → **Samples**, select **Interview Prep** (it brings
   **Learning Quiz** with Interview Speaking) and press **Install**. Then set Omnia's graders:
   - **Answer Grading:** on, nothing to set up: its **Choice** section turns each card's result
     into its grade.
   - **Auto Flip:** off for these decks. In the deck list, the deck's gear → **Omnia: Auto-Flip…**,
     untick **Auto-flip in this deck**.
   - **Overdue Guard:** on. After a break it lowers a quiz's Good to Hard, unless you tick
     **Choice** under its **Trusted answers**.
   - **Grading Status:** label shown (**Show the label**). It names who will grade, and who did.
   - **Memory Stages:** not needed. If it is on, leave **Learning Quiz** out of its note types.
   - **Voice Answer:** optional, to answer a Quiz card aloud.

   ![The Learning Quiz pane in Samples, installed](images/01-install.png)
2. **Open the first module.** Give each module its own deck, numbered so A→Z is learning order,
   and an Anki preset like this:

   | Option | Value |
   |---|---|
   | New cards/day | 999 in the preset; your daily number (such as 5) as *This deck* on the subject's top deck |
   | Insertion order | Sequential |
   | New card gather order | Deck |
   | New card sort order | Order gathered |
   | New/review order | Show after reviews |
   | FSRS | on, desired retention 0.90 |

   Read the module's description: its goals and the lesson its cards test. Then study the
   subject's top deck.

   ![The module's study screen: its description and Study Now](images/02-module.png)
3. **Quiz, choice: pick an option.** Answer in your head first, then click the option or press its
   number. **0** is *I don't know*: press it instead of guessing. The **What to do** box lists the
   steps. **Grading Status** shows **Quiz**: "waiting for a quiz answer".

   ![A Quiz card: the code, What to do, and numbered options](images/03-quiz-pick.png)
4. **Read why.** Your pick turns green or red. The card turns over by itself, after about
   1 second when you were right, 2 when not. The back says "You picked 3 · the answer is 4" and
   gives each option's reason. Say the right answer once in your own words.

   ![The back: You picked 3 · the answer is 4, with each option's reason](images/04-feedback.png)
5. **Quiz, typed: one value.** Work it out, type it, press Enter or **Check**. An empty Enter means
   *I don't know*. 0.25, .25 and 1/4 all count as 0.25. The back says "You typed 5 · right".

   ![A typed value, checked right; Grading Status names who graded it](images/05-typed.png)
6. **Quiz, order: tap the lines.** Tap them in the order they run, or press the number by each
   line; **0** is *I don't know*. **Reset** starts again. The last tap turns the card over.

   ![An order card: four shuffled lines and Reset](images/06-order.png)
7. **Quiz, order: read the right order.** The back says "Your order: 1 of 4 in place" and lists
   the lines in their right order, each marked ✓ or with the place you gave it. Only every line in
   place is right: Good. Any other order is Again.

   ![The back of an order card: 1 of 4 in place, and the right order](images/07-order-back.png)
8. **Self: answer the open question.** The front asks it, with nothing to tap. Answer aloud, or in
   your head, then press **Show Answer**.

   ![A Self card's front: the question, answer aloud, then flip](images/08-self.png)
9. **Self: judge your answer.** The back shows the model answer and its key points. Every point
   starts ticked: untick each one you missed. All ticked is Good, some is Hard, none is Again;
   left untouched, your button grades.

   ![A Self card's back: one key point unticked, graded Hard](images/09-self-back.png)

### Every card over the weeks

| Card | When it comes | What changes | The grade |
|---|---|---|---|
| **Quiz**, *choice* | new, in module order; then on its due days | the options, in a new order each time | right in time: Good; slower: Hard; wrong or *0*: Again |
| **Quiz**, *typed* | the same | nothing: the same question | the same rules |
| **Quiz**, *order* | the same | the lines, shuffled again | every line in place: Good, or Hard when slow; else Again |
| **Self** | the same | nothing: the same question | 80 % or more ticked: Good; from 50 %: Hard; less: Again |

"In time" is within **Slower than** (10 s a question by default)<!-- setting: answer_grading.choice_slow_seconds -->.
**What to do** folds to one line from the third time. Days late, after a break, a Good becomes Hard
unless you tick **Choice** under Overdue Guard's **Trusted answers**; a wrong one stays Again. The
template shuffles the options itself, and [Answer Grading](../../guidance/answer-grading/README.md)
grades from your answer.

## Watch out

- **Quiz grades** come from Answer Grading's **Choice** section: right within **Slower than**
  (10 s a question by default)<!-- setting: answer_grading.choice_slow_seconds --> is Good; slower loses the
  **Deduction for a slow answer** (25 %), which makes it Hard; wrong or *I don't know* is Again. Never Easy.
- **Self grades:** the share of points you kept ticked: 80 % or more is Good, from 50 % Hard, less
  Again (the **Grade bands for choices**). Slower than 10 s a point loses the deduction for a slow answer. Untick
  strictly: a point you only half said is a point you missed.
- **A list left untouched, or a Quiz card turned over unanswered** (Show Answer or Space): nothing
  is measured, and your button grades the card.
- **Auto Flip:** it turns a card over while you think, and grades a Self card Good before you tick.
  Turn it off for every deck with these cards: a parent deck's setting does not reach its
  subdecks. Or pause it with Ctrl+J.
- **Memory Stages' answer panel:** leave **Learning Quiz** out of its note types, or set its
  **Answer field** to **(none)**. Otherwise a second question appears under the card's own.
- **Voice Answer:** say the option's number, letter or words, a value, or the lines' numbers in
  order. "Zero" or "I don't know" is 0. Each is measured as a tap. Answer a Self card aloud
  without recording: it is turned over before you tick.
- **Who decides:** your button starts the grade, Answer Grading replaces it with the
  [measured grade](../../guidance/glossary/README.md#measured-grade), and Overdue Guard comes last.
  On a late card it keeps a quiz's grade only when **Choice** is ticked under its **Trusted
  answers**.
- **Without Omnia** (AnkiMobile, AnkiDroid, a preview): right and wrong still show, nothing is
  reported, and the card says "grade yourself". Use the buttons.
- **The Hire bar or Strong-hire bar chip** (top right) comes from the note's `bar::hire` or
  `bar::strong-hire` tag: the interview bar its answer meets. It shows without Omnia too.
- **How long a Quiz card waits before it turns over:** edit the Settings block at the top of the
  card's script (**Manage Note Types → Cards**); a Sample Library Update replaces your edits.

## When something looks wrong

| You see | What to do |
|---|---|
| The card turned over before you answered | Auto Flip is on for that deck: untick **Auto-flip in this deck**, or pause it with Ctrl+J. |
| The options are in the same order at every review | Omnia is off: the template reads the card's review count from Omnia. A preview never shuffles them. |
| The **What to do** box is one line | You have answered the card twice. Click the line to open it. |
| The number keys do nothing | Click the card once so it has the keyboard. |
| The grade is not the button you pressed | The measured grade replaced it. **Grading Status** says who set it. |
| A typed answer is marked wrong, but it is right | Widen the card's **Accept** field, or add the other spelling there. |
| The card says "This card needs Options and an AnswerKey" | Fill both: the options, separated by `||`, and the letter of the right one. |
| A second question appears under the card | Memory Stages' answer panel: set **Answer field** to **(none)** for Learning Quiz. |

## Where

- *Tools → Omnia* → **Samples** → **Interview Prep**: install or update the note type (with
  Interview Speaking).
- *Tools → Omnia* → **Answer Grading** → **Choice**: **Grade bands for choices**, **Slower than**, **Slow
  deduction**.
- *Tools → Omnia* → **Overdue Guard** → **Trusted answers**: **Choices and quizzes keep their grade**.
- The deck list → a deck's gear → **Omnia: Auto-Flip…**: Auto Flip off for that deck.
- **💬** in Anki's bottom bar while reviewing: **Explain it simply**, **Why not the other
  options**, **When it matters in practice** or **Quiz me further**, asked about the card. Use
  them on the back: an answer gives the card away. They need a text model; edit them in the
  [Assistant](../../guidance/assistant/README.md) under **Quick asks**.
