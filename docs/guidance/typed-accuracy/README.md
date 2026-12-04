# Typing Accuracy

Typing Accuracy grades a card you answer by typing from how much of your answer was right, so a
near miss is not graded like a blank.

![A typed answer with one missing letter, graded Good by Typing Accuracy; the label explains why](../grading-status/images/typed-answer.png)

## What it does

- **Scores what you typed.** On a card where you type the answer, Anki marks each character you
  typed as right, wrong or missing. Typing Accuracy turns that into a score: the correct
  characters over all the characters Anki marks.
- **Picks the grade from the score.** The grade is chosen as the answer side appears. Whichever
  answer button you then press (Enter and Space included) records that grade.
- **Keeps a record.** Every result is also logged for a panel on Anki's *Statistics* screen.

**Use it on**

- Cards whose template has Anki's own typing box, such as Anki's **Basic (type in the answer)**
  note type.
- Answers that are one right string, typed character by character: a word, a spelling, a short
  phrase.

**Avoid it on**

- Cards without Anki's typing box: there is nothing to score, and the card is graded as usual.
- Answers that can be right in many wordings (a sentence in your own words). Anki compares you
  character by character with the one answer in the field, so a right rephrasing scores low.
- A template's own typing quiz (such as the AnkiVocabulary sample's wordweb card): its boxes are
  not Anki's, so Typing Accuracy never sees them.

## Where

- *Tools → Omnia* → **Typing Accuracy** in the sidebar, under **Grading**. Its switch is at the
  top right of its page, and its settings are below it.
- The **Grade bands** row on its page is one track with three handles (**Again below**,
  **Pass mark**, **Easy from**) and the four bands between them.
- Under the track, the box beside each mark's name takes an exact value (`0.72` is fine; the
  handles move in steps of `0.05`).
- With **Display Interval** on, its "interval: …" label shows the interval of the grade that will
  actually be recorded.

## How to use

1. Switch Typing Accuracy on.
2. Review a card with a typing box: type your answer and press Enter.
3. The answer side shows Anki's comparison, and Typing Accuracy picks the grade from your score.
4. Press any answer button: the chosen grade is recorded.

The score falls into four bands, low to high. Each band always gives the same grade:

| Score | Grade |
|---|---|
| below the Again mark | Again |
| from the Again mark up to the pass mark | Hard |
| from the pass mark up to the Easy mark | Good |
| at or above the Easy mark | Easy |

- Each mark belongs to the band above it: a score exactly on the pass mark is Good.
- A band switched to **No** picks no grade: the button you press counts as usual.
- Out of the box there is no Again band (its mark is at `0`) and no Easy band, so a score is
  either Hard (below the pass mark of `0.70`) or Good.

### Set the bands

- **Move a mark:** drag its handle, or type a value in its box. A handle stops at its neighbours;
  it never pushes another mark along.
- **Add an Again band:** drag the left handle up from `0`, for example to `0.40`. With FSRS this
  records a mostly wrong answer as forgotten while a near miss stays Hard.
- **Add an Easy band:** while there is none, the Easy handle waits as a hollow circle just past
  the right end of the track. Drag it in, or type a value in the **Easy from** box.
- **Easy only for a perfect answer:** drag the Easy handle to the right end of the track and let
  go there, type `1` in the **Easy from** box, or select the Easy handle and press the right arrow
  until it reads `1`. The Easy band then shows as a narrow strip at the right end.
- **Every pass Easy:** set the Easy mark equal to the pass mark.
- **Remove the Easy band:** drag its handle past the right end of the track and let go there,
  press **End** on it, clear the **Easy from** box, or type `0` (or any value below the pass mark)
  into it.
- **Switch a band to No:** click the band. It then reads **No**; click it again to switch it back.
- **Two handles on the same spot:** press there and move. Moving right takes the higher mark,
  moving left the lower one.
- **Keyboard:** with a handle selected, the arrow keys move it one step, Page Up / Page Down ten
  steps.

### Example

The card asks for the word meaning *to make someone extremely interested*. You type `fasinate`:
that is 89% right, so with the default marks Typing Accuracy grades it **Good**, whichever button
you or Auto Flip press.
Type `fasc` instead and it is graded **Hard**.

Now add an Easy band from `0.95` (see *Set the bands*), keeping the pass mark at `0.70` and no
Again band. On the word `necessary`:

| You type | Score | Grade |
|---|---|---|
| `necessary` | 1.00 | Easy |
| `necesary` | 0.89 | Good |
| `nesesary` | 0.74 | Good |
| `nesry` | 0.56 | Hard |
| nothing | 0 | Hard |

## How the score works

- The score is **not** "letters right out of letters in the word".
- When you are wrong, Anki shows your line and, under an arrow, the correct one. Every marked
  character on both lines counts: the matching letters twice, each gap once.
- The scores above are exactly what Anki's own comparison gives.

## Watch out

> **⚠ Who decides the grade**
>
> Omnia's grading features act in a fixed order. Each one starts from the grade the one before
> it left, so **a later one wins**:
>
> - **0 · Your button**, or Auto Flip's **Good**: the starting grade.
> - **1 · Typing Accuracy**: a card with a typing box.
> - **2 · Voice Answer**: only with *Grade speaking cards from coverage* on, and never on a
>   card with a typing box.
> - **3 · Memory Stages**: a quiz score: a template's own quiz (such as the Interview Speaking
>   sample's Order card), or the answer panel's choice, typing box or self-marked spoken cue.
> - **4 · Overdue Guard**: last. It only lowers a grade that nothing measured (steps 1 to 3).
>
> *A later one wins:* you type a card's answer 89% right (Typing Accuracy: **Good**), and its
> template quiz scores 1 of 2 (Memory Stages: **Hard**). Memory Stages comes later, so
> **Hard** is recorded, whichever button you press. Overdue Guard leaves it alone, even on a
> late card.
>
> **Grading Status** shows this decision live, in a corner of the card.

> **⚠ Your button does not change a measured grade**
>
> - A measured grade replaces whatever you press: Easy after a perfect answer is recorded as Good
>   while there is no Easy band.
> - To grade typed cards yourself in one band, switch that band to **No**.
> - An empty answer is scored 0, so it falls in the lowest band (Hard out of the box).

## Settings

| Setting | What it does |
|---|---|
| **Grade bands** | The three marks (Again below, Pass mark, Easy from) and the four bands between them; click a band to switch it to **No**. |
| **Show stats** | Adds a Typing Accuracy card to Anki's *Statistics* screen: a donut and a Good / Bad / Miss / Empty breakdown of your typed answers. Off: grading still works; only the panel is hidden. |

## When something looks wrong

| You see | What to do |
|---|---|
| No grade is chosen | The card has no type-in field, or that band is switched to **No**. |
| Always **Hard** | The answer was empty, or the pass mark is higher than you think: check the value in its box. |
| Never **Again** | There is no Again band: its mark is at `0`. |
| Never **Easy** | There is no Easy band (its box is empty), or the Easy mark is above what you reach (`1.00` needs a perfect answer). |
| Grades changed after syncing | A device on an older Omnia saved its own settings: update Omnia there too. |
| The interval label shows the wrong grade | An older Omnia drew the label before choosing the grade: update Omnia. |
