# Overdue Guard

## How to use

Overdue Guard lowers Good or Easy to Hard on a card you left too long. A grade you never earned
does not send the card even further away.

You come back to a deck after a break:

1. **Switch it on.** The **grade path** at the top of its page tries an example card: pick its
   [interval](../glossary/README.md#interval), how late it is and the button you press, and it shows what Anki receives.
   - A card is [overdue](../glossary/README.md#due-and-overdue) when *days late ÷ interval* reaches **Late by at least** (`0.8×`) and the
     days late reach **And at least** (`2 days`).

   | Interval | Days late | Overdue? |
   |---|---|---|
   | 10 days | 3 | No: 0.3× |
   | 10 days | 8 | Yes: 0.8× |
   | 1 day | 1 | No: under **And at least** |

   ![Overdue Guard's page: the grade path walks an example card to "Anki receives", then the settings](images/01-grade-path.png)
2. **Meet a late card.** A card with a 4-day interval comes up 4 days late. The label after
   **Edit** lists *Overdue*: it will act on this card.

   ![The bottom bar on the question side: the label reads "Overdue"](images/02-question.png)
3. **Show the answer.** The label reads *→ Hard by Overdue Guard*. Its panel gives the reason:
   *4 days late on a 4-day interval*. With **Display Interval** on, *interval: 6d* is the interval
   the card really gets.
   - Press Good: Hard is recorded. Again is never changed.
   - When Hard would still wait longer than **Again when Hard would wait over** (`7 days`), the
     grade becomes Again. *Never* keeps it at Hard.

   ![The answer side: "→ Hard by Overdue Guard", the reason in the panel, and "interval: 6d"](images/03-answer.png)

## Watch out

- **[Measured grades](../glossary/README.md#measured-grade) are left alone.** A grade from Typing Accuracy, Voice Answer or a Memory Stages
  quiz stands, however late the card is. [Grading order](../glossary/README.md#grading-order): see
  [Grading Status](../grading-status/README.md).
- **Auto Flip's Good** is a press: it is lowered like one.
- **New and learning cards** have no [interval](../glossary/README.md#interval) in days: they are never [overdue](../glossary/README.md#due-and-overdue).
- **With FSRS:** [FSRS](../glossary/README.md#fsrs-stability-and-retrievability) already counts lateness, and Again marks a card forgotten. Consider setting
  **Again when Hard would wait over** to *Never*.
- **Anki's time above Good** does not know about Overdue Guard. **Display Interval** shows the real
  interval.

## When something looks wrong

| You see | What to do |
|---|---|
| You pressed Good and the card was graded Hard or Again | Overdue Guard counted it as [overdue](../glossary/README.md#due-and-overdue). The label's panel gives the reason, such as *12 days late on a 10-day interval*. |
| Too many cards end up as Again | Set **Again when Hard would wait over** to *Never*, or raise it. |
| Cards only a day or two late are caught | Raise **And at least** or **Late by at least**. |
| The grade path says "about" an [interval](../glossary/README.md#interval) | It is an estimate from Anki's default deck options. The grades it shows are the real rule's. |
| A very late card was not lowered | Its grade was [measured](../glossary/README.md#measured-grade) (typed, spoken or quizzed), or it was a new or learning card. |
| Display Interval and Anki's time above Good disagree | Expected on an overdue card: Display Interval shows the interval after Overdue Guard. |

## Where

- *Tools → Omnia* → **Overdue Guard**, under **Grading**: its switch, the grade path and the
  settings.
