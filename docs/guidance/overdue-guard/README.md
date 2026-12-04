# Overdue Guard

When you review a card long after it was due, pressing Good or Easy can send it even further away
although you had nearly forgotten it. Overdue Guard caps the grade of such a card.

![The answer side of an overdue card: "→ Hard by Overdue Guard", with the reason in the details panel](images/answer-label.png)

## What it does

- **Caps a late card's grade.** Hard, Good or Easy becomes **Hard**; and if Hard would still
  schedule the card more than a week out, **Again**.
- **Only ever lowers.** It never raises a grade, and **Again** is never changed.
- **Leaves a measured grade alone.** A grade measured by Typing Accuracy, Voice Answer or a
  Memory Stages quiz is kept, however late the card is.

**Use it on**

- Cards graded by a button press or by Auto Flip's Good, where nothing measures what you
  remembered.
- A collection you come back to after a break.

**Avoid it on** (it has no effect there)

- Cards whose grade is measured: typed, spoken with coverage grading, or quizzed.
- New and learning cards: they have no interval in days and are never overdue.

## Where

- *Tools → Omnia* → **Overdue Guard** in the sidebar, under **Grading**. Its switch is at the
  top right of its page, and its settings are below it.
- It has no button of its own: it acts in the reviewer when you answer an overdue card.
- With **Grading Status** on, the reviewer label tells you before you answer, for example
  *→ Hard by Overdue Guard*.
- With **Display Interval** on, its label shows the shorter interval the card will get.

## How to use

1. Switch it on. The defaults are a good start: **Late by at least** `0.8×`, **And at least**
   `2 days`, **Again when Hard would wait over** `7 days`.
   The **grade path** at the top of its page shows what these settings do to an example card:
   pick its interval, how late it is and the button you press, and it walks the card through the
   grading features in order, ending with the grade Anki receives. It follows your settings as you
   change them.
2. Review as usual and press whichever button you like.
3. On an overdue card, the grade is lowered as described below. **Again** is never changed.

A card counts as **overdue** when both are true:

- days late ÷ the card's interval ≥ **Late by at least**, and
- days late ≥ **And at least**.

"Days late" counts from the card's due date, so a card reviewed on time is 0 days late.

### Example

That rule with the defaults (ratio `0.8`, min days `2`):

| Interval | Days late | Days late ÷ interval | Overdue? |
|---|---|---|---|
| 10 days | 3 | 0.3 | No |
| 10 days | 8 | 0.8 | Yes |
| 1 day | 1 | 1.0 | No: under "And at least" |
| 2 days | 3 | 1.5 | Yes |

- **The 2-day card, 3 days late:** you press Good, Overdue Guard lowers it to Hard. Hard would
  bring it back in about 3 days, which is under 7, so the grade stays **Hard**.
- **The 10-day card, 8 days late:** Hard would usually schedule it more than 7 days out, so the
  grade becomes **Again** and the card is relearned. Switch **Again when Hard would wait over**
  off (*Never*) and it would stay Hard (as in the picture at the top of *What it does*).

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

> **⚠ With FSRS**
>
> - FSRS already takes lateness into account, and Again records the card as forgotten.
> - Consider switching **Again when Hard would wait over** off (*Never*), so a guess based on
>   lateness never marks a card you may still remember as forgotten.

## Settings

| Setting | What it does |
|---|---|
| **Late by at least** | How late counts as overdue, as a share of the interval. `1.0×` = a full interval late; higher triggers less often. |
| **And at least** | A card is never overdue until it is at least this many days late, whatever the share. Keeps short-interval cards from being caught for a day's delay. |
| **Again when Hard would wait over** | After lowering to Hard, use Again instead when Hard would schedule the card more than this many days out. Switched off, it reads *Never*: never Again. |

## When something looks wrong

| You see | What to do |
|---|---|
| You pressed Good and the card was graded Hard or Again | Overdue Guard counted it as overdue. Grading Status's details panel gives the reason, such as *12 days late on a 10-day interval*. |
| Too many cards end up as Again | Switch **Again when Hard would wait over** off, or raise it. |
| Cards only a day or two late are caught | Raise **And at least** or **Late by at least**. |
| The grade path says "about" an interval | It is an estimate from Anki's default deck options: the settings page has no real card to ask Anki about. The grades it shows are the real rule's. |
| A very late card was not capped | Its grade was measured (a typed or spoken answer), which Overdue Guard leaves alone; or it was a new or learning card. |
| Display Interval and Anki's time above Good disagree | Expected on an overdue card: Display Interval shows the interval after Overdue Guard. |
