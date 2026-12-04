# Display Interval

Display Interval puts a small **interval: X** label on the answer side: how long until you see
the card again if you answer **Good**.

![The Display Interval tab of the Grading settings, inside Omnia's settings](images/settings-tab.png)

## What it does

- **Shows the next interval.** On the answer side, at the bottom right of the Again / Hard /
  Good / Easy bar, the label says when the card comes back if you answer Good.
- **Counts Omnia's own grading.** When Overdue Guard, Typing Accuracy or Voice Answer will change
  the grade, the label shows the interval the card will really get. Anki's own times above the
  answer buttons do not know about those features; this label does.
- **Can hand the number to your templates** (optional), for templates written to use it.

## Where

- *Tools → Omnia* → the ⚙ button at the left of **Grading** in the sidebar (**Grading
  settings**) → the **Display Interval** tab. It is a setting, not a feature with a switch of its
  own: turn on **Show the interval** there.
- If you had Display Interval switched on in an earlier version of Omnia, the label is still on.
- In the reviewer, on the answer side, at the bottom right of the Again / Hard / Good / Easy bar.
  It is hidden while the question is shown.

## How to use

1. Turn on **Show the interval** (see *Where*). It applies at once. The top of the tab shows the
   label on Anki's answer bar, in Anki's light theme and its dark one, in the colour you picked,
   with how well it reads on each (*readable*, or *hard to read*).
2. Review as usual and show the answer.
3. Read the label at the bottom right of the answer buttons, for example *interval: 4d*.

The units are short:

| Label | Means |
|---|---|
| `<5m` | under ten minutes |
| `25m` | minutes |
| `3h` | hours |
| `4d` | days |
| `2mo` | months |
| `1.3y` | years |

### Example

What the label reads in three situations:

- **On time:** a card with a 3-day interval comes up on its due date. Anki shows about *8d* above
  Good, and the label reads *interval: 8d*: nothing changes the grade.
- **4 days late, with Overdue Guard on:** Overdue Guard will lower a Good to Hard, so the label
  reads the shorter interval Hard gives, for example *interval: 5d*, while Anki's time above Good
  still shows a long one. The label is right: that is the interval the card will get whether you
  press Hard, Good or Easy.
- **A typed card, with Typing Accuracy on:** the label is drawn again a moment after the answer
  appears, once your typed answer has been scored.

## Watch out

> **⚠ It shows the grade; it never changes it**
>
> - The label shows the interval of the grade Omnia's grading features will record. Who decides
>   that grade, and in which order, is explained in the [Grading Status guide](../grading-status/README.md).
> - **Expose to card templates** only works while a feature that changes grades (Overdue Guard,
>   Typing Accuracy) is on.

## Settings

| Setting | What it does |
|---|---|
| **Show the interval** | Shows the label. Off unless you had Display Interval switched on in an earlier version of Omnia. The two settings below are greyed while it is off; their values are kept. |
| **Text color** | The label's colour (default a muted red). The preview at the top of the tab says how well it reads on Anki's light and dark answer bars. |
| **Expose to card templates** | Also gives the predicted interval to the card template, for templates written to use it (for example to play the definition while a card is still new to you, the example once it is well known). Only while a feature that changes grades (Overdue Guard, Typing Accuracy) is on. Templates that do not use it are not affected. |

## When something looks wrong

| You see | What to do |
|---|---|
| No label | It only shows on the answer side. Check that **Show the interval** is on (⚙ Grading settings → Display Interval), then show the next card. |
| The label disagrees with the time above Good | Expected when an Omnia feature will change the grade. With **Grading Status** on, its label says which feature and why. |
| The label changes a moment after the answer appears | Typing Accuracy or Voice Answer finished scoring your answer, and the label now shows the interval of that grade. |
| Hard to read on your theme | Pick another **Text color**: the preview at the top of the tab says *readable* for each theme it reads well on. |
