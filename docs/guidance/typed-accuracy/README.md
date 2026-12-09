# Typing Accuracy

## How to use

Typing Accuracy grades a typed answer by how much of it was right. A near miss is not graded like a
blank.

You study a vocabulary card that asks you to type the word:

1. **Switch it on.** Its page shows **Grade bands**: one track with three marks, **Again below**,
   **Pass mark** and **Easy from**. Out of the box, a score under `0.70` is Hard and the rest is
   Good.
   - Drag a mark, or click it and use the arrow keys. Its value shows above it.
   - Click a band to switch it to **No**: your own button then counts in that band.

   ![Typing Accuracy's page: the Grade bands track, Hard below 0.7 and Good above](images/01-bands.png)
2. **Type your answer.** The card asks for *to make someone extremely interested*. You type
   `fasinate` and press `Enter`. Only a card with Anki's own [typing box](../glossary/README.md#typing-box) is graded.

   ![The question side: "fasinate" typed in Anki's typing box](images/02-typing.png)
3. **Read the grade.** The answer side shows Anki's comparison. The label after **Edit** reads
   *→ Good by Typing Accuracy*; its panel says *89% typed correctly*.
   - Press any answer button: Good is recorded.

   ![The answer side: Anki's comparison, and the panel "measured: Good, 89% typed correctly"](images/03-graded.png)
4. **Optional: add an Easy band.** Drag the hollow handle at the right end of the track in to
   `0.95`. On the word `necessary`:

   | You type | Score | Grade |
   |---|---|---|
   | `necessary` | 1.00 | Easy |
   | `necesary` | 0.89 | Good |
   | `nesry` | 0.56 | Hard |

   ![The Grade bands track with an Easy band from 0.95](images/04-easy-band.png)

## Watch out

- **Your button does not count** on a [measured](../glossary/README.md#measured-grade) card: the band's grade replaces it, Auto Flip's
  Good included. Easy after a perfect answer is Good while there is no Easy band.
- **Other graders:** a [template](../glossary/README.md#card-template) quiz scored by Memory Stages comes later and wins. On an
  overdue card, Overdue Guard keeps your grade only from its [trust mark](../glossary/README.md#trust-mark) (100%); below it, Good
  or Easy becomes Hard. [Grading order](../glossary/README.md#grading-order): see [Grading Status](../grading-status/README.md).
- **Only Anki's own typing box counts.** A template's own boxes are not seen. The box Memory
  Stages adds is Anki's own.
- **Voice Answer:** words you say into a typing card are graded here, as if typed.
- **Auto Flip:** in *Auto* mode it turns the card over while you type. An **Answer shown for** of
  `0` may grade before the score arrives.
- **An empty answer** scores 0: it falls in the lowest band (Hard out of the box).
- **The score is not "letters right".** When you are wrong, Anki shows two lines. Every marked
  character on both counts.

## When something looks wrong

| You see | What to do |
|---|---|
| No grade is chosen | The card has no Anki [typing box](../glossary/README.md#typing-box), or that band is switched to **No**. |
| Always **Hard** | The answer was empty, or **Pass mark** is higher than you think: check the value above its mark. |
| Never **Again** | There is no Again band: **Again below** is `0`. |
| Never **Easy** | **Easy from** reads *off*, or is above what you reach (`1.00` needs a perfect answer). |
| Grades changed after syncing | A device on an older Omnia saved its own settings: update Omnia there too. |
| The [interval](../glossary/README.md#interval) label shows the wrong grade | An older Omnia drew the label before the grade: update Omnia. |

## Where

- *Tools → Omnia* → **Typing Accuracy**, under **Grading**: its switch and **Grade bands**.
- **Note types** beside **Guide** on that page: a [note type's own](../glossary/README.md#note-type-settings) grade bands.
- **Show stats** on the same page adds a Typing Accuracy panel to Anki's *Statistics* screen.
