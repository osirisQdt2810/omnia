# Overdue Guard

## How to use

Overdue Guard is for cards you left too long. On such a card, a Good or Easy you never earned is
lowered to Hard, and Hard brings the card back soon instead of sending it far away.

You come back to a deck after a break:

1. **Switch it on.** The **grade path** at the top of its page tries an example card: pick its
   [interval](../glossary/README.md#interval), how late it is, the button you press and where the answer **came from**. It shows
   each step and what Anki receives.
   - A card is [overdue](../glossary/README.md#due-and-overdue) when *days late ÷ interval* reaches **Late by at least** (`0.8×`) and the
     days late reach **And at least** (`2 days`).

   | Interval | Days late | Overdue? |
   |---|---|---|
   | 10 days | 3 | No: 0.3× |
   | 10 days | 8 | Yes: 0.8× |
   | 1 day | 1 | No: under **And at least** |

   ![Overdue Guard's page: the grade path walks an example card to "Anki receives", then the settings](images/01-grade-path.png)

   The ⓘ after **Late by at least** gives the rule as a formula, with examples:

   ![The ⓘ of Late by at least, open: What it is, What it's for, Formula, Example and Details](images/04-info-sections.png)
2. **Meet a late card.** The label after **Edit** lists *Overdue*: it will act on this card.

   ![The bottom bar on the question side: the label reads "Overdue"](images/02-question.png)
3. **Show the answer.** Anki's buttons show each grade's [new interval](../glossary/README.md#new-interval). With **Display Interval**
   on, Hard reads *1mo → 12d*: Overdue Guard caps its wait. Good and Easy keep Anki's times.
   The label after **Edit** reads *→ Hard by Overdue Guard*, and its panel gives the
   reason.

   ![The answer side: "→ Hard by Overdue Guard", the reason in the panel, and the interval label](images/03-answer.png)
4. **Answer.** What happens depends on where the grade comes from:

   | Your grade on an overdue card | What Anki receives |
   |---|---|
   | Again | Again. It is never changed. |
   | A press (yours, or Auto Flip's Good): Hard, Good or Easy | Hard, with the [Hard cap](../glossary/README.md#hard-cap). Again instead only when [Force Again](terms.md#force-again) is on. |
   | A [measured](../glossary/README.md#measured-grade) Good or Easy from a [trusted answer](../glossary/README.md#trusted-answers) | Good or Easy: you proved you remember. |
   | A measured Good or Easy from an answer not trusted | Hard, with the Hard cap. |
   | A measured Hard | Hard, with the Hard cap. A measured grade never becomes Again. |

   - The [Hard cap](../glossary/README.md#hard-cap) is the [old interval](../glossary/README.md#old-interval) × **Late Hard waits at most** (`1.2×`), and at most
     **…and at most** days when you set it. It only shortens: the card comes back at the cap or
     at Anki's own Hard, whichever is sooner. The grade recorded stays Hard.
   - The [trusted answers](../glossary/README.md#trusted-answers) are ticked under **Trusted answers**: **Typed answers keep their grade** and
     **Spoken answers keep their grade** on, **Choices and quizzes keep their grade** off. A choice shows you recognise the answer,
     weaker proof than recalling it.

### Example

You pressed Good on Nov 1, and FSRS scheduled 10 days: the card was due Nov 11. You open it on
Dec 31, 50 days late.

1. On the back, the buttons show the [new intervals](../glossary/README.md#new-interval): Again *10m*, Hard *1mo*, Good *1.4mo*, Easy
   *2.3mo*. They count the 50 days late (the [late review bonus](../glossary/README.md#late-review-bonus)).
2. The card is [overdue](../glossary/README.md#due-and-overdue): 50 days late is at least 0.8 × 10 days, and at least 2 days.
3. The [Hard cap](../glossary/README.md#hard-cap) is the [old interval](../glossary/README.md#old-interval) × 1.2: 10 × 1.2 = 12 days.
4. With Display Interval on, Hard reads *1mo → 12d*; Good and Easy keep Anki's times.
5. What Anki receives:
   - **Unmeasured**: you press Good, or Auto Flip does. Hard, and the card comes back in 12 days.
     Only with [Force Again](terms.md#force-again) on would it be Again.
   - **[Measured](../glossary/README.md#measured-grade)**: you type the answer, with Answer Grading on: Good stands (back in 1.4
     months). You click the right option of a choice instead: Hard, back in 12 days. Overdue Guard
     never makes a measured grade Again.

## Watch out

- **[Measured grades](../glossary/README.md#measured-grade)** from Answer Grading or Voice Answer stand only when their kind of answer is a
  [trusted answer](../glossary/README.md#trusted-answers): a click on a Memory Stages choice is not, by default.
  [Grading order](../glossary/README.md#grading-order): see [Grading Status](../grading-status/README.md); moving Overdue Guard above a grader there takes
  its protection away.
- **Auto Flip's Good** is a press: it is lowered like one.
- **New and learning cards** have no [interval](../glossary/README.md#interval) in days: they are never [overdue](../glossary/README.md#due-and-overdue).
- **With FSRS:** [FSRS](../glossary/README.md#fsrs-stability-and-retrievability) already counts lateness, and Again marks a card forgotten. Keep
  [Force Again](terms.md#force-again) (**Again when Hard would wait over**) at *Never*, its default.
- **The Hard cap is a reschedule after the answer.** The review history keeps Hard; Anki's
  *Set Due Date* moves the card to the cap. One undo takes back both.
- **In a filtered deck** (such as Custom Study), an overdue card answered Hard goes back to its
  home deck when its wait is shortened: *Set Due Date* takes a card out of a filtered deck.
- **Anki's times above the buttons** do not know about Overdue Guard. Turn on **Display Interval**
  to see the real ones.

## When something looks wrong

| You see | What to do |
|---|---|
| You pressed Good and the card was graded Hard or Again | Overdue Guard counted it as [overdue](../glossary/README.md#due-and-overdue). The label's panel gives the reason, such as *12 days late on a 10-day interval*. |
| A measured answer on a late card became Hard | Its kind is not ticked under [Trusted answers](../glossary/README.md#trusted-answers): the panel says, for example, *a choice or quiz is not a trusted answer*. Tick it to keep those grades. |
| Too many cards end up as Again | Set **Again when Hard would wait over** to *Never*, or raise it. |
| A late Hard comes back sooner than Anki's time above Hard | The [Hard cap](../glossary/README.md#hard-cap). Raise **Late Hard waits at most** for longer waits. |
| Cards only a day or two late are caught | Raise **And at least** or **Late by at least**. |
| The grade path says "about" an [interval](../glossary/README.md#interval) | It is an estimate from Anki's default deck options. The grades it shows are the real rule's. |
| A very late card was not lowered | Its grade was [measured](../glossary/README.md#measured-grade) from a [trusted answer](../glossary/README.md#trusted-answers), or it was a new or learning card. |
| Display Interval and Anki's time above a button disagree | Expected on an overdue card: Display Interval shows what Overdue Guard will do. |

## Where

- *Tools → Omnia* → **Overdue Guard**, under **Grading**: its switch, the grade path and the
  settings.
- **Note types / cards** beside **Guide** on that page: [a note type's or a card's own](../glossary/README.md#note-type-settings) overdue rule and
  Hard cap.
- [Overdue Guard terms](terms.md): the words only it uses; the ones it shares are in the
  [glossary](../glossary/README.md).
