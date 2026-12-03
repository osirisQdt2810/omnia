# Grading Status

Several Omnia features can change the grade a card gets: **Typing Accuracy** grades from what you
typed, **Memory Stages** grades from a quiz in the card template, **Overdue Guard** caps the grade
of a card you left waiting too long, and **Auto Flip** answers Good for you after a delay. With a
few of them on it is easy to lose track of which ones are working, and then a card graded Hard
looks like a mystery.

Grading Status puts a small label in a corner of the reviewer that says which of them will act
on the card on screen, and what the card is about to be graded.

## What the label shows

**On the question side**, the features that will act on this card:

> ⚖ Auto-flip Good · Typing · Overdue

A feature that is on but will not touch this card (no typing box, a card that is not overdue,
Auto Flip paused) is left out of the label. When none of them will act, the label reads
*your press stands*: the button you press is the grade. With every grading feature switched off
there is no label at all.

If a feature decided the previous card's grade, a second, smaller line says so, for example
*Last card: Hard by Overdue Guard*.

**On the answer side**, the grade the card is about to get and who decided it:

> ⚖ → Hard by Overdue Guard

- *→ Good by Typing Accuracy*: your typed answer was measured; that grade replaces whichever
  button you press.
- *→ Hard by Overdue Guard*: the card is overdue, so a Good is capped to Hard (or Again, for a
  very stale card).
- *→ Good by Auto Flip*: Auto Flip will answer Good when its timer runs out.
- *→ your press stands*: nothing will change the button you press.

A typed answer or a template quiz is scored a moment after the answer appears; the label
updates by itself when the score arrives.

## The details panel

Hover over the label, or click it to keep it open, to see every active feature with:

- its **state**, such as *on*, *measured: Good*, *overdue → Hard*, *waiting for a quiz answer*,
  *paused (Ctrl+J)* or *will not apply*;
- a **one-line reason**, such as *12 days late on a 10-day interval* or
  *82% typed correctly*.

Features that will not act on this card are listed dimmed. On the answer side, once a grade
was measured (typed or quizzed), Overdue Guard is shown as *steps aside*: it only caps grades
nothing measured.

On the question side the panel also gives the previous card's outcome and its reason. Click the
label again to close the panel.

Features that are switched off are never listed.

## Where

*Tools → Omnia* → the **Grading** category → the **Grading status** button at the top right,
beside the category name. Grading Status is not a feature you switch on: the label is always
available, and this button opens its settings:

- **Show the label**: on by default; switch it off to remove the label. If you had switched
  Grading Status off in an earlier version of Omnia, the label starts hidden; switch this on to
  bring it back.
- **Position**: the corner of the card area the label sits in: top right (the default), top
  left, bottom right or bottom left. Bottom right leaves room for Auto Flip's countdown ring.
- **Icon only**: show just the ⚖ icon; hover or click it for everything else.

Press **Save**; the label follows the new settings from the next card.

The label floats over the card without moving it. It never covers Anki's answer buttons, and
the top corners leave room for Anki's flag and mark star.

## Hide it

- To keep it out of the way but still at hand, switch on **Icon only**.
- To remove it completely, switch off **Show the label**.

## When it looks wrong

- **The label is missing.** Check that **Show the label** is on (the **Grading status** button
  in the Grading category) and that at least one grading feature (Typing Accuracy, Memory Stages,
  Overdue Guard, Auto Flip) is on, then show the next card: the label is drawn when a card is
  shown.
- **A feature you switched on is not listed.** It is only listed while it is on; a feature that
  is on but will not act on this card appears in the details panel, dimmed, with the reason.
- **Typing is listed as "will not apply".** The card's front has no typing box, so there is
  nothing to measure.
- **Memory Stages is not listed for a quiz card.** It is listed as soon as the template reports a
  score. Before that, it is listed as *waiting for a quiz answer* only when the template sends its
  score the way the [Memory Stages guide](../memory-stages/README.md) describes.
- **Auto Flip says "paused (Ctrl+J)".** Auto Flip starts paused every session; press Ctrl+J in
  the reviewer to start it.
- **The label covers part of your card.** Move it to another corner, or switch on **Icon only**.
