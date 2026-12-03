# Display Interval

Display Interval puts a small **interval: X** label on the answer side: how long until you see
the card again if you answer **Good**. It counts Omnia's own grading, so when Overdue Guard,
Typing Accuracy or Voice Answer will change the grade, the label shows the interval the card will
really get. Anki's own times above the answer buttons do not know about those features; this
label does.

## Where

*Tools → Omnia* → the **Reviewing** tile → **Display Interval** → switch it on → *Configure…*.

The label appears in the reviewer, on the answer side, at the bottom right of the Again / Hard /
Good / Easy bar. It is hidden while the question is shown.

## How to use

1. Switch it on.
2. Review as usual and show the answer.
3. Read the label at the bottom right of the answer buttons, for example *interval: 4d*.

The units are short: `<5m` (under ten minutes), `25m`, `3h`, `4d` (days), `2mo` (months), `1.3y`
(years).

## Example

A card with a 3-day interval comes up on its due date. Anki shows about *8d* above Good, and the
label reads *interval: 8d*: nothing changes the grade.

The same card comes up 4 days late, with **Overdue Guard** on. Overdue Guard will lower a Good to
Hard, so the label reads the shorter interval Hard gives, for example *interval: 5d*, while Anki's
time above Good still shows a long one. The label is right: that is the interval the card will
get whether you press Hard, Good or Easy.

On a card with a typing box and **Typing Accuracy** on, the label is drawn again a moment after
the answer appears, once your typed answer has been scored.

## Settings

| Setting | What it does |
|---|---|
| **Text color** | The label's colour (default a muted red). |
| **Expose to card templates** | Also gives the predicted interval to the card template, for templates written to use it (for example to play the definition while a card is still new to you, the example once it is well known). Only while a feature that changes grades (Overdue Guard, Typing Accuracy) is on. Templates that do not use it are not affected. |

## When it looks wrong

| You see | Likely cause / what to do |
|---|---|
| No label | It only shows on the answer side. Check that Display Interval is on, then show the next card. |
| The label disagrees with the time above Good | Expected when an Omnia feature will change the grade. With **Grading Status** on, its label says which feature and why. |
| The label changes a moment after the answer appears | Typing Accuracy or Voice Answer finished scoring your answer, and the label now shows the interval of that grade. |
| Hard to read on your theme | Pick another **Text color**. |
