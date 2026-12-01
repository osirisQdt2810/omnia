# Typing Accuracy

On a card where you type the answer, Anki marks each character you typed as right, wrong or
missing. Typing Accuracy turns that into a score, the correct characters over all the characters
Anki marks, and picks the review grade from it. The grade is chosen as the answer side
appears, and whichever answer button you then press (Enter and Space included) records that
grade. Every result is also logged for a panel on Anki's Statistics screen.

The score falls into four bands, low to high, and each band always gives the same grade:

| Score | Grade |
|---|---|
| below the Again mark | Again |
| from the Again mark up to the pass mark | Hard |
| from the pass mark up to the Easy mark | Good |
| at or above the Easy mark | Easy |

Each mark belongs to the band above it: a score exactly on the pass mark is Good. A band can be
switched to **No**: that band then picks no grade, and the button you press counts as usual.

Out of the box there is no Again band (its mark is at `0`) and no Easy band, so a score is either
Hard (below the pass mark of `0.70`) or Good.

## Where

*Tools → Omnia* → the **Typing Accuracy** tile → switch it on → *Configure…*. The **Grade bands**
row is one track with three handles (Again below, Pass mark, Easy from) and the four bands between
them. Under the track, the box beside each mark's name takes an exact value (`0.72` is fine, while
the handles move in steps of `0.05`).

If **Display Interval** is on, its "interval: …" label shows the interval of the grade that
will actually be recorded.

## Set it up

Typing Accuracy works on cards whose template asks you to type the answer, such as Anki's
built-in **Basic (type in the answer)** note type.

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

When two handles sit on the same spot, press there and move: moving right takes the higher mark,
moving left the lower one. With a handle selected, the arrow keys move it one step and Page Up /
Page Down ten steps.

## How the score works

With a pass mark of `0.70`, an Easy mark of `0.95` and no Again band, on the word `necessary`:

| You type | Score | Grade |
|---|---|---|
| `necessary` | 1.00 | Easy |
| `necesary` | 0.89 | Good |
| `nesesary` | 0.74 | Good |
| `nesry` | 0.56 | Hard |
| nothing | 0 | Hard |

The score is not "letters right out of letters in the word". When you are wrong, Anki shows
your line and, under an arrow, the correct one, and every marked character on both lines counts:
the matching letters twice, each gap once. The scores above are what Anki's own comparison
gives.

## The Statistics panel

With **Show stats** on, Anki's *Statistics* screen gains a Typing Accuracy card: a donut and a
Good / Bad / Miss / Empty breakdown of your typed answers. With it off, grading still works;
only the panel is hidden.

## When it looks wrong

| You see | Likely cause |
|---|---|
| No grade is chosen | The card has no type-in field, or that band is switched to **No** |
| Always **Hard** | The answer was empty, or the pass mark is higher than you think: check the value in its box |
| Never **Again** | There is no Again band: its mark is at `0` |
| Never **Easy** | There is no Easy band (its box is empty), or the Easy mark is above what you reach (`1.00` needs a perfect answer) |
| Grades changed after syncing | A device on an older Omnia saved its own settings: update Omnia there too |
| The interval label shows the wrong grade | An older Omnia drew the label before choosing the grade: update Omnia |
