# Memory Stages

## How to use

Memory Stages asks each card the way your memory of it calls for, every time it comes up: **choice**
(four options) while it is new or shaky, a **cue** (the answer with letters hidden) in between, and
**type** (no help) once it has lasted. It reads the card's own [stability and
retrievability](../glossary/README.md#fsrs-stability-and-retrievability), so a break brings the
easier question back by itself. A card can also wait, locked, until another card of its
[note](../glossary/README.md#note) is secure. It works with any
[note type](../glossary/README.md#note-type), and never changes your
[card templates](../glossary/README.md#card-template).

You follow a small note type, *Basic+Example*, with the fields *Front*, *Back* and *Example*. Its
**Card 1** shows the word and its back the meaning; **Card 2** shows the meaning and asks for the
word. You want Card 2 to ask for *Front*, sometimes from the example sentence, and to open only
once Card 1 is known well.

1. **Add the note type.** *Tools → Omnia* → **Memory Stages**. Type part of its name in **Search
   note types…** and press **Add**. Each change saves as you make it, with **Undo** in the message
   that says so. Click any setting's name for its help.

   ![Memory Stages' page: the note type search box and its Add button](images/01-add.png)
2. **Read the thresholds.** One line per kind (S: stability, R: recall): **Choice** when recall
   is below its mark (70% by default); **Type** from S ≥ 7 days · R ≥ 85%; a **cue** in between.
   **Cue penalties** sit folded under them. Under **Unlocking**: **Secure** from S ≥ 21 days ·
   R ≥ 85%, **Notes unlocked per day**, and **Hold back below** and **Unlocked cards go first**
   (all note types). **Spoken answer at a choice: penalty** (all note types, 0% by default) is
   what an answer said at a choice, instead of clicked, loses.

   ![The thresholds, one line per kind, and the Unlocking group](images/02-thresholds.png)
3. **Set Card 2.** Set **Answer field** to *Front*; leave **Choices from** and **Hint** at their
   defaults. Under **At the type level**, press **+ Add**
   beside **Front: ask from** and choose *Back* → *Example*; keep **Swap share** at 70% and
   **hide the answer**. Card 1 asks nothing itself: leave its **Answer field** at *(none)*.

   ![Card 2's row: Front, Back → Example at 70%](images/03-template-rows.png)
4. **Open Card 2 after Card 1.** In Card 2's row set **Opens after** to *Card 1*. Its badge now
   reads *🔒 opens when Card 1 is secure*; Card 1's reads *● always open*.

   ![The badges: Card 1 always open, Card 2 opens when Card 1 is secure](images/04-unlock-chain.png)
5. **Read the check.** The line under the note type's name says *✓ no problems*. A problem with one
   pair is shown in small text right under that pair; the others stay under the name. A setup
   that cannot work is shown in red and not saved: asking Card 2 from *Front*, its own answer, is
   one.

   ![The check in red: the type form cannot ask from Front, the answer field itself](images/05-check-blocking.png)
6. **A new card: pick from four.** When Card 2 opens, its first reviews show four words under the
   card and hide the typing box. A click turns the card over, and Answer Grading's **Choice**
   section grades it: right is **Good** (Hard when slower than its slow limit), wrong is **Again**.

   ![Card 2 as a choice: four words, the typing box hidden](images/06-choice.png)
7. **A few reviews later: a cue.** The word is shown with letters hidden, such as `r e _ i _ _ e _ t`
   (fill blanks), the box beside it. Type the whole word there; Answer Grading grades it, less the
   cue's [penalty](terms.md#cue-penalty) (its help deduction).

   ![Card 2 as a cue: the box beside the letters](images/07-cue.png)
8. **Once you know it: type it.** No hint; type the word.

   ![Card 2 in the type form: only the typing box](images/08-type.png)
9. **Sometimes from the example.** About 7 reviews in 10, the type form asks from *Example* with
   the word hidden: *She was _________ after the loss.*

   ![Card 2 asking from the example, the word hidden](images/09-type-swap.png)
10. **Locked until then.** Until a note's Card 1 is secure, its Card 2 stays
    [suspended](../glossary/README.md#suspended) in the Browser. At most **Notes unlocked per day**
    (10 by default) open each day, the strongest first.

    ![The Browser: Card 2 of five notes suspended](images/10-locked-browser.png)
11. **See how it was graded.** On the answer side, Grading Status' panel names the grader and the
    cue's cost: *Graded by Answer Grading (a typed answer)* and *Help deduction: 5%*.

    ![Grading Status on a cue: graded by Answer Grading, help deduction 5%](images/11-grading-status.png)
12. **Preview a card.** At the end of the note type's block, press **Preview**. Choose the
    **Card**, the **Form** (a card that asks nothing has none), and on each side what to show:
    **as is**, or **→** one of its pairs. **Open in Anki's preview** opens
    a random card of yours in Anki's own Preview window, asked that way, and names it by its
    answer; each press shows another. Turn it over with the arrows. A pick there only shows right
    or wrong: nothing is graded or reviewed.

    ![The preview: Card 2, cue, the front asked from Example](images/12-preview-strip.png)

    ![Anki's preview: the example with the word hidden, and the cue with its box](images/13-preview-anki.png)

How your answers are graded:

| You answer by | Graded |
|---|---|
| Clicking an option (choice) | By Answer Grading's **Choice** section: right **Good** (Hard when slow), wrong **Again**. Never Easy. |
| Typing (cue or type) | By Answer Grading's **Typing** section; at a cue, the score first loses the cue's penalty, so a cue is **Easy** only when **Easy from** is below 100% and you were close to perfect. |
| Saying it ([Voice Answer](../voice-answer/README.md)) | Typed into the box and graded as typing; at a choice, less **Spoken answer at a choice: penalty**. Voice Answer also checks it by the card's key phrases: the grader higher in Grading Status › **Grading order** decides. |
| Pressing a button, or Answer Grading off | Your button, as usual. |

## Watch out

- **Memory Stages grades nothing.** It asks; Answer Grading grades what you click or type, and
  Overdue Guard comes last: see the [grading order](../glossary/README.md#grading-order).
- **Your templates are never changed.** Only Omnia's reviewer (and the preview you open from
  Memory Stages) shows the copy Memory Stages draws. AnkiMobile, AnkiDroid, AnkiWeb, the Browser's preview, Card Layout and the Previewer show
  your template as written.
- **Button labels do not change.** When the back plays Example 1's audio, a button labelled
  *Definition* plays it.
- **Swaps start at the type level.** Before a card reaches **Type**, its front and back are as
  written, whatever its pairs; a card that asks nothing itself reaches that level by the same
  test.
- **Enter at a choice** with no option picked compares an empty box: Answer Grading grades it as
  "I don't know".
- **Auto Flip** waits while a choice is on screen.
- **Overdue Guard** keeps a typed or spoken grade on an overdue card; a click is not one of its
  [trusted answers](../glossary/README.md#trusted-answers) by default, so an overdue click can become **Hard**.
- **A template with its own quiz** keeps it: Memory Stages does not ask on it, and Answer
  Grading's **Choice** section grades the quiz.

## When something looks wrong

| What you see | Why, and what to do |
|---|---|
| No options, hint or box on a card | Its card template has no **Answer field**, or its note type is not listed or is switched off. |
| A cue shows no hint | The answer has fewer than 3 letters: the box alone asks. |
| Fewer than four options | Fewer than three other answers to pick from: the card is asked as a cue instead. Fill **Choices from**, or add notes. |
| The example shows the word | **hide the answer** is off, or the word is written differently there; the check counts the notes where it is not found. |
| A card never opens | Its note has no card of the template it opens after, so it is open; or the cap of the day is spent: it opens on a later day. |
| The check is red | The change was not saved. Read the line, fix it, and it saves. |
| The check says answers are not graded | Answer Grading is off: switch it on, or your own press grades the card. |

## Where

*Tools → Omnia → Reviewing → Memory Stages*. Words used here: [Memory Stages terms](terms.md).
Setting up your own note type: [Set up a note type](setup.md).
