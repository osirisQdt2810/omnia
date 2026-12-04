# Grading Status

Grading Status puts a small label in Anki's bottom bar, right after the **Edit** button, that says
which Omnia features will change the grade of the card on screen, and what the card is about to be
graded.

![The question side: the label lists Auto Flip's Good, Typing and Overdue, and the last card's outcome](images/question-label.png)

## What it does

- **Names the features that will act.** Several Omnia features can change a card's grade:
  **Typing Accuracy** grades from what you typed, **Memory Stages** from a quiz in the card
  template, **Overdue Guard** caps the grade of a card you left waiting too long, and **Auto
  Flip** answers Good for you after a delay. With a few of them on, a card graded Hard can look
  like a mystery; the label says who did it.
- **Shows the coming grade.** On the answer side, the label gives the grade the card is about to
  get and who decided it.
- **Explains itself.** Hover over the label for every active feature's state and a one-line
  reason, in a panel that opens above the bar; click the label to keep the panel open.

**Use it on**

- Any collection where more than one grading feature is on. The label shows by default.

**Avoid it on**

- Nothing needs it hidden: when it is in the way, switch on **Icon only** rather than hiding it,
  so the reasons stay one hover away.

## Where

- *Tools → Omnia* → the ⚙ button at the left of **Grading** in the sidebar (**Grading
  settings**) → the **Grading Status** tab. Grading Status is not a feature you switch on: the
  label is always available, and this tab holds its settings.
- In the reviewer: Anki's bottom bar, right after **Edit** (after Voice Answer's 🎤 when that is
  on). **Position** moves it to a corner of the card area instead.

## How to use

1. Switch on the grading features you want. The label is on by default.
2. Review as usual. On the **question side**, the label lists the features that will act on this
   card.
3. Show the answer. The label now reads the coming grade, for example *→ Good by Typing Accuracy*.
4. **Hover** over the label: the details panel opens above the bar. **Click** the label to keep
   the panel open; click it again, press **Esc** or click anywhere on the card to close it. The
   next card closes it too.

### Example

Say a typed card comes up while Auto Flip is running and Overdue Guard is on. On its question
side the label reads:

> ⚖ Auto-flip Good · Typing · Overdue
>
> Last card: Hard by Overdue Guard

You type the word with one letter missing and the answer appears. The label reads
*→ Good by Typing Accuracy*, and its panel explains: Auto Flip *will grade Good*, Typing Accuracy
*measured: Good* (89% typed correctly), Overdue Guard *steps aside*.

![The answer side: "→ Good by Typing Accuracy", with the details panel open](images/typed-answer.png)

## What the label shows

**On the question side**, the features that will act on this card:

> ⚖ Auto-flip Good · Typing · Overdue

- A feature that is on but will not touch this card (no typing box, a card that is not overdue,
  Auto Flip paused) is left out of the label.
- When none of them will act, the label reads *your press stands*: the button you press is the
  grade.
- With every grading feature switched off there is no label at all.
- If a feature decided the previous card's grade, a second, smaller line says so, for example
  *Last card: Hard by Overdue Guard*.

**On the answer side**, the grade the card is about to get and who decided it:

> ⚖ → Hard by Overdue Guard

| The label reads | Meaning |
|---|---|
| *→ Good by Typing Accuracy* | Your typed answer was measured; that grade replaces whichever button you press. |
| *→ Hard by Overdue Guard* | The card is overdue, so a Good is capped to Hard (or Again, for a very stale card). |
| *→ Good by Auto Flip* | Auto Flip will answer Good when its timer runs out. |
| *→ your press stands* | Nothing will change the button you press. |

A typed answer or a template quiz is scored a moment after the answer appears; the label updates
by itself when the score arrives.

## The details panel

Hover over the label, or click it to keep it open, to see every active feature with:

- its **state**, such as *on*, *measured: Good*, *overdue → Hard*, *waiting for a quiz answer*,
  *paused (Ctrl+J)* or *will not apply*;
- a **one-line reason**, such as *12 days late on a 10-day interval* or *82% typed correctly*.

Also in the panel:

- Features that will not act on this card are listed dimmed.
- On the answer side, once a grade was measured (typed or quizzed), Overdue Guard is shown as
  *steps aside*: it only caps grades nothing measured.
- On the question side, the panel also gives the previous card's outcome and its reason.
- Features that are switched off are never listed.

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
> **Grading Status** shows this decision live, in Anki's bottom bar after Edit.

> **⚠ Hide it, or keep it out of the way**
>
> - To keep it out of the way but still at hand, switch on **Icon only**.
> - To remove it completely, switch off **Show the label** (⚙ Grading settings → Grading Status).
> - In the bottom bar the label never covers the card, and never moves or covers Anki's answer
>   buttons: a long label is cut short (the panel says it in full); in a narrow window only the
>   ⚖ shows, and in a very narrow one it is left out.
> - In a corner it floats over the card without moving it. It never covers Anki's answer buttons,
>   and the top corners leave room for Anki's flag and mark star.
> - With Anki's **Hide bottom bar during review** preference on, the label shows with the bar
>   when you move the pointer down to it. To keep it always in view, pick a corner.

## Settings

| Setting | What it does |
|---|---|
| **Show the label** | On by default; switch it off to remove the label. If you had switched Grading Status off in an earlier version of Omnia, the label starts hidden; switch this on to bring it back. |
| **Position** | Where the label sits: **Bottom bar, after Edit** (the default), or a corner of the card area: top right, top left, bottom right or bottom left. Bottom right leaves room for Auto Flip's countdown ring. A corner chosen in an earlier version of Omnia is kept. |
| **Icon only** | Show just the ⚖ icon; hover or click it for everything else. |

**Position** and **Icon only** are greyed while **Show the label** is off; their values are kept.
A change applies as you make it; the label follows it from the next card. The top of the tab shows
an example card's answer side with the label where **Position** puts it, as it will read.

## When something looks wrong

| You see | What to do |
|---|---|
| The label is missing | Check that **Show the label** is on (⚙ Grading settings → Grading Status) and that at least one grading feature (Typing Accuracy, Memory Stages, Overdue Guard, Auto Flip) is on, then show the next card: the label is drawn when a card is shown. |
| A feature you switched on is not listed | It is only listed while it is on; a feature that is on but will not act on this card appears in the details panel, dimmed, with the reason. |
| Typing is listed as "will not apply" | The card's front has no typing box, so there is nothing to measure. |
| Memory Stages is not listed for a quiz card | It is listed as soon as the template reports a score. Before that, it is listed as *waiting for a quiz answer* only when the template sends its score the way the [Memory Stages guide](../memory-stages/README.md) describes. |
| Auto Flip says "paused (Ctrl+J)" | Auto Flip starts paused every session; press Ctrl+J in the reviewer to start it. |
| The label covers part of your card | Set **Position** to **Bottom bar, after Edit** or another corner, or switch on **Icon only**. |
| The label is still in a corner after an update | Your settings keep the corner an earlier version stored. Set **Position** to **Bottom bar, after Edit**. |
| No label after **Edit**, or only ⚖ | The window is too narrow for it: the label gives way to Anki's answer buttons, first to ⚖ alone, then altogether, and below about 580 pixels Anki hides Edit itself. Widen the window, or pick a corner. |
