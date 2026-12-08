# Grading Status

## How to use

Grading Status tells you which feature will grade this card, and why. It is a small label in Anki's
bottom bar, after **Edit**.

You review a typed card while Auto Flip runs and Overdue Guard is on:

1. **Find its settings.** The label is on by default. Its settings are in *Tools → Omnia* → the ⚙
   at the left of **Grading** (**Grading settings**) → the **Grading Status** tab.
   - **Show the label** off removes it. **Icon only** keeps just the ⚖.
   - **Position** moves it from **Bottom bar, after Edit** to a corner of the card.

   ![The Grading Status tab: a preview of the label, then Show the label, Position and Icon only](images/01-tab.png)
2. **Read the question side.** The label lists the features that will act on this card:
   *⚖ Auto-flip Good · Typing · Overdue*.
   - A feature that will not touch this card is left out. With none, it reads *your press stands*.

   ![The bottom bar: "⚖ Auto-flip Good · Typing · Overdue"](images/02-question.png)
3. **Read the answer side.** You type the word with one letter missing. The label now gives the
   coming grade: *→ Good by Typing Accuracy*.
   - In a narrow window the bar cuts it short. **Position** can put it in a corner instead, as in
     the picture.

   | The label reads | Meaning |
   |---|---|
   | *→ Good by Typing Accuracy* | Your typed answer was [measured](../glossary/README.md#measured-grade); it replaces your button. |
   | *→ Hard by Overdue Guard* | The card is [overdue](../glossary/README.md#due-and-overdue), so Good is lowered to Hard (or Again with [Force Again](../overdue-guard/terms.md#force-again) on). |
   | *→ Good by Auto Flip* | Auto Flip will press Good when its timer runs out. |
   | *→ your press stands* | Nothing will change the button you press. |

   ![The answer side: "→ Good by Typing Accuracy" in the top right corner](images/03-answer.png)
4. **Open the panel.** Hover the label, or click it to keep the panel open. Each feature shows its
   state and a one-line reason. On a late typed card, Overdue Guard reads *keeps measured Good*
   when the [measured grade](../glossary/README.md#measured-grade) reaches its [trust mark](../glossary/README.md#trust-mark), or *Hard: 31 days → 12 days* with
   the score under it (*measured 85% < 100%*). A dimmed feature is not acting on this card: hover
   it to read so.
   - Click again, press `Esc` or click the card to close it.

   ![The panel: Auto Flip will grade Good, Typing Accuracy measured Good at 89%, and Overdue Guard's state](images/04-panel.png)

## Watch out

- **Which feature wins.** Several features can change the grade of one card. Each one acts **only
  on the cards it applies to**, and they act **in a fixed order**, each starting from the grade the
  one before it left, so **the last one that acts decides**.

  | Priority | Feature | Applies to | Kind of grade |
  |---|---|---|---|
  | 0 | **Your button** | Every card: your press, or Auto Flip's Good | The starting grade |
  | 1 | **Typing Accuracy** | Cards with a [typing box](../glossary/README.md#typing-box) | [Measured](../glossary/README.md#measured-grade) |
  | 2 | **Voice Answer** | [Speaking cards](../voice-answer/terms.md#speaking-card) that list [key phrases](../glossary/README.md#key-phrases), with **Grade speaking cards from coverage** on | [Measured](../glossary/README.md#measured-grade) |
  | 3 | **Memory Stages** | Cards that report a [quiz score](../memory-stages/terms.md#quiz-score) | [Measured](../glossary/README.md#measured-grade) |
  | 4 | **Overdue Guard** | [Overdue](../glossary/README.md#due-and-overdue) cards, unless a [measured grade](../glossary/README.md#measured-grade) reaches its [trust mark](../glossary/README.md#trust-mark) | A rule of thumb |

  Two rules settle every case:

  - **A later feature wins over an earlier one.** A Memory Stages quiz on a typed card has the last
    word over Typing Accuracy.
  - **A [measured grade](../glossary/README.md#measured-grade) reaching Overdue Guard's [trust mark](../glossary/README.md#trust-mark) stands.** Below it, Overdue Guard
    lowers Good or Easy to Hard, never to Again.

  | You review | Final grade |
  |---|---|
  | A typed card answered at 89%, three months overdue, you press Good | **Hard**: [measured](../glossary/README.md#measured-grade) under the [trust mark](../glossary/README.md#trust-mark) (100%), and its wait is capped ([Hard cap](../glossary/README.md#hard-cap)) |
  | A card with no typing box, three months overdue, you press Good | **Hard**: lowered for being overdue, and its wait is capped |
  | A typed card whose [template](../glossary/README.md#card-template) also reports a quiz score | **The quiz's grade**: the quiz acts last |
  | A card none of these apply to | **Your press** |

  The label shows the result of this order on every card: *→ Good by Typing Accuracy*.

- **A narrow window:** the label shrinks to ⚖, then leaves the bar. Below about 580 pixels Anki
  hides Edit too. Widen the window, or pick a corner.
- **The bar order** after Edit is Voice Answer's 🎤, its 🗣, then ⚖.
- **Corners:** Voice Answer's 🎤 and Conversation View's button can sit in corners too. Two in one
  corner overlap: keep them apart.
- **Hide bottom bar during review** (Anki's preference) hides the label with the bar. Pick a corner
  to keep it in view.

## When something looks wrong

| You see | What to do |
|---|---|
| The label is missing | Check **Show the label**, and that a grading feature is on. Then show the next card. |
| A feature you switched on is not listed | It will not act on this card. The panel lists it dimmed, with the reason. |
| Typing reads *will not apply* | The card has no Anki [typing box](../glossary/README.md#typing-box). |
| Auto Flip reads *paused (Ctrl+J)* | Auto Flip starts paused every session: press `Ctrl+J`. |
| The label covers part of your card | Set **Position** to **Bottom bar, after Edit** or another corner, or switch on **Icon only**. |
| Only ⚖ after **Edit**, or nothing | The window is too narrow. Widen it, or pick a corner. |
| Memory Stages is not listed for a quiz card | It is listed once the [template](../glossary/README.md#card-template) reports a score: see [Memory Stages for template authors](../memory-stages/templates.md). |

## Where

- *Tools → Omnia* → ⚙ at the left of **Grading** → the **Grading Status** tab.
- In the reviewer: Anki's bottom bar, after **Edit**, or the corner **Position** names.
