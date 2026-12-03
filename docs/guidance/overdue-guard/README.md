# Overdue Guard

When you review a card long after it was due, pressing Good or Easy can send it even further away
although you had nearly forgotten it. Overdue Guard caps the grade of such a card: Hard, Good or
Easy becomes **Hard**, and if Hard would still schedule it more than a week out, **Again**. It
only ever lowers a grade, never raises one, and it leaves a grade that was measured (by Typing
Accuracy or Voice Answer) alone.

## Where

*Tools → Omnia* → the **Grading** tile → **Overdue Guard** → switch it on → *Configure…*.

It has no button of its own: it acts in the reviewer when you answer an overdue card. With
**Grading Status** on, the reviewer label tells you before you answer, for example *→ Hard by
Overdue Guard*. With **Display Interval** on, its label shows the shorter interval the card will
get.

## How to use

1. Switch it on. The defaults are a good start: **Overdue Ratio** `0.8`, **Min days** `2`,
   **Force overdue as again after days** `7`.
2. Review as usual and press whichever button you like.
3. On an overdue card, the grade is lowered as described below. **Again** is never changed.

A card counts as **overdue** when both are true:

- days late ÷ the card's interval ≥ **Overdue Ratio**, and
- days late ≥ **Min days**.

"Days late" counts from the card's due date, so a card reviewed on time is 0 days late. New and
learning cards have no interval in days and are never overdue.

## Example

With the defaults (ratio `0.8`, min days `2`):

| Interval | Days late | Days late ÷ interval | Overdue? |
|---|---|---|---|
| 10 days | 3 | 0.3 | No |
| 10 days | 8 | 0.8 | Yes |
| 1 day | 1 | 1.0 | No: under Min days |
| 2 days | 3 | 1.5 | Yes |

The 2-day card, 3 days late: you press Good, Overdue Guard lowers it to Hard. Hard would bring it
back in about 3 days, which is under 7, so the grade stays **Hard**.

The 10-day card, 8 days late: Hard would usually schedule it more than 7 days out, so the grade
becomes **Again** and the card is relearned. Set **Force overdue as again after days** to `0` and
it would stay Hard.

## Settings

| Setting | What it does |
|---|---|
| **Overdue Ratio** | How late counts as overdue, as a share of the interval. `1.0` = a full interval late; higher triggers less often. |
| **Min days** | A card is never overdue until it is at least this many days late, whatever the ratio. Keeps short-interval cards from being caught for a day's delay. |
| **Force overdue as again after days** | After lowering to Hard, use Again instead when Hard would schedule the card more than this many days out. `0` = never Again. |

**With FSRS:** FSRS already takes lateness into account, and Again records the card as forgotten.
Consider setting **Force overdue as again after days** to `0` so a guess based on lateness never
marks a card you may still remember as forgotten.

## When it looks wrong

| You see | Likely cause / what to do |
|---|---|
| You pressed Good and the card was graded Hard or Again | Overdue Guard counted it as overdue. Grading Status's details panel gives the reason, such as *12 days late on a 10-day interval*. |
| Too many cards end up as Again | Set **Force overdue as again after days** to `0`, or raise it. |
| Cards only a day or two late are caught | Raise **Min days** or **Overdue Ratio**. |
| A very late card was not capped | Its grade was measured (a typed or spoken answer), which Overdue Guard leaves alone; or it was a new or learning card. |
| Display Interval and Anki's time above Good disagree | Expected on an overdue card: Display Interval shows the interval after Overdue Guard. |
