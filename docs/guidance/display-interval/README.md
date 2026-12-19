# Display Interval

## How to use

Display Interval shows the real next [interval](../glossary/README.md#interval) on the answer side: when the card comes back.

You review as usual and want to know when a card returns:

1. **Turn it on.** *Tools → Omnia* → the ⚙ at the left of **Grading** (**Grading settings**) →
   the **Display Interval** tab → **Show the interval**.
   - The preview shows the label on Anki's light and dark answer bars, and says whether it reads
     well. Pick another **Color of the label** if it reads *hard to read*.

   ![The Display Interval tab: the preview on Anki's light and dark bars, then Show the interval and Text color](images/01-tab.png)
2. **Show the answer.** At the bottom right of the bar, the label reads *interval: 11d*: the
   card comes back in 11 days if you press Good.

   | Label | Means |
   |---|---|
   | `<5m` / `25m` | minutes |
   | `3h` | hours |
   | `11d` | days |
   | `2mo` | months |
   | `1.3y` | years |

   ![The answer bar: "interval: 11d" at the bottom right](images/02-label.png)
3. **Meet an overdue card.** With Overdue Guard on, a late card will be graded Hard. The label reads
   *interval: 12d*. Good and Easy keep Anki's own times: the label after **Edit** (*→ Hard by
   Overdue Guard*) already says that pressing them gives Hard. Overdue Guard's
   [Hard cap](../glossary/README.md#hard-cap) shortens Hard's wait, so Hard reads Anki's
   [new interval](../glossary/README.md#new-interval), then the capped one: *1mo → 12d*.

   ![An overdue card's answer bar: Hard reads "1mo → 12d", Good and Easy keep Anki's times, the label says "interval: 12d"](images/03-overdue.png)

## Watch out

- **It shows the grade; it never changes it.** Who decides the grade: see
  [Grading Status](../grading-status/README.md).
- **Expose to card templates** gives [templates](../glossary/README.md#card-template) the [interval](../glossary/README.md#interval), but only while a feature that changes
  grades (Overdue Guard, Answer Grading) is on.
- **A typed or spoken answer:** the label is drawn again a moment after the answer appears, once the
  answer is scored.
- **Hidden** on the question side, and with Anki's **Hide bottom bar during review** until you move
  the pointer down.

## When something looks wrong

| You see | What to do |
|---|---|
| No label | It shows only on the answer side. Check **Show the interval** (⚙ Grading settings → Display Interval), then show the next card. |
| The label disagrees with the time above Good | Expected when an Omnia feature will change the grade. The label after **Edit** says which. |
| Hard's time reads *1mo → 12d* | Overdue Guard caps Hard's wait on this late card. |
| Good and Easy show Anki's times, but the label after **Edit** reads *→ Hard by Overdue Guard* | Expected: pressing them gives Hard on this late card, and the card comes back after the time on Hard. |
| Hard's time goes back to Anki's own a moment after the answer appears | Answer Grading, Voice Answer or a quiz measured the answer: every button now gives that grade, and the label after **Edit** says what Overdue Guard does with it. |
| The label changes a moment after the answer appears | Answer Grading or Voice Answer finished scoring, and the label now shows that grade's [interval](../glossary/README.md#interval). |
| Hard to read on your theme | Pick another **Color of the label**: the preview says *readable* for each theme it reads well on. |

## Where

- *Tools → Omnia* → ⚙ at the left of **Grading** → the **Display Interval** tab.
- In the reviewer: the bottom right of the answer bar.
