# Grading Status

## How to use

Grading Status tells you which feature will grade this card, and why. It is a small label in Anki's
bottom bar, after **Edit**.

You review a typed card while Auto Flip runs and Overdue Guard is on:

1. **Find its settings.** The label is on by default. Its settings are in *Tools → Omnia* → the ⚙
   at the left of **Grading** (**Grading settings**) → the **Grading Status** tab.
   - **Show the label** off removes it. **Show only the icon** keeps just the ⚖.
   - **Where the label sits** moves it from **Bottom bar, after Edit** to a corner of the card.
   - **Note types / cards**, at the top of the tab, gives a note type or one card its own: hide the label on the
     cards where it is in the way, and keep it elsewhere.

   ![The Grading Status tab: a preview of the label, then Show the label, Where the label sits and Show only the icon](images/01-tab.png)
2. **Read the question side.** The label lists the features that will act on this card:
   *⚖ Auto-flip Good · Typing · Overdue*.
   - A feature that will not touch this card is left out. With none, it reads *your press stands*.

   ![The bottom bar: "⚖ Auto-flip Good · Typing · Overdue"](images/02-question.png)
3. **Read the answer side.** You type the word with one letter missing. The label now gives the
   coming grade: *→ Good by Answer Grading*.
   - In a narrow window the bar cuts it short. **Where the label sits** can put it in a corner instead, as in
     the picture.

   | The label reads | Meaning |
   |---|---|
   | *→ Good by Answer Grading* | Your typed answer was [measured](../glossary/README.md#measured-grade); it replaces your button. |
   | *→ Hard by Overdue Guard* | The card is [overdue](../glossary/README.md#due-and-overdue), so Good is lowered to Hard (or Again with [Force Again](../overdue-guard/terms.md#force-again) on). |
   | *→ Good by Auto Flip* | Auto Flip will press Good when its timer runs out. |
   | *→ your press stands* | Nothing will change the button you press. |

   ![The answer side: "→ Good by Answer Grading" in the top right corner](images/03-answer.png)
4. **Open the panel.** Hover the label, or click it to keep the panel open. Each feature shows its
   state and a one-line reason. On a late typed card, Overdue Guard reads *keeps measured Good*:
   a typed answer is one of its [trusted answers](../glossary/README.md#trusted-answers). After a click on a choice it reads
   *Hard: 31 days → 12 days* (*a choice or quiz is not a trusted answer*). A dimmed feature is not
   acting on this card: hover it to read so. On the answer side each grader's row keeps its own
   line, and the panel ends with one line after the last row: the grade, who decided it and its
   score, *→ Hard by Voice Answer: 75%* (a rule shows no score: *→ Hard by Overdue Guard*). When
   the question changed the score (a hint's [help deduction](../glossary/README.md#help-deduction),
   a [Level 2 reward](../glossary/README.md#level-2-reward)), they come first, grouped by kind:
   *penalty (cue hint −5%) · reward (Memory Stages Level 2 +50%) → Good by Voice Answer: 90.6%*. Hover a grader to read its score bands (*Again < 50% ≤ Hard < 80% ≤
   Good < 95% ≤ Easy*).
   - Click again, press `Esc` or click the card to close it.

   ![The panel: Auto Flip will grade Good, Answer Grading measured Good at 89%, and Overdue Guard's state](images/04-panel.png)
   ![The panel on a Level 2 cue: a penalty and a reward, then the score](images/05-adjusted.png)
5. **Change the grading order.** Under the tab's settings, **Grading order** lists the graders,
   then what runs after grading. Graders run top to bottom: a grader lower in the list that
   measured the answer replaces the grade above it. Drag a row, or use its ↑ and ↓. **Reset to
   defaults** puts every feature back in its place.
   - **Order for** picks one note type, or one of its card types (indented under it, such as
     *Vocabulary › mean2word*), to give its own order. A card type uses its note type's order, and a
     note type the order of every note type, until you press **Customise for this card type** (or
     move a row); **Reset to defaults** then clears only that one.
   - Moving Overdue Guard above a grader is allowed, with a warning: on an overdue card the
     measured grade then replaces the capped one, so the card loses its protection.

## Watch out

- **Which feature wins.** Several features can change the grade of one card. They act in the
  [grading order](../glossary/README.md#grading-order) (the order page above): graders run top to bottom, and **each
  grader that measured your answer replaces the grade so far, so the lowest one that measured
  decides**; Overdue Guard then weighs it. Memory Stages grades nothing: it asks the question,
  a hint it gave lowers a typed or spoken score by its
  [help deduction](../glossary/README.md#help-deduction), and a Level 2 round lifts every score by
  its [Level 2 reward](../glossary/README.md#level-2-reward). Each grader then grades the adjusted
  score by its own bands.

  | Priority | Feature | Applies to | Kind of grade |
  |---|---|---|---|
  | 0 | **Your button** | Every card: your press, or Auto Flip's Good | The starting grade |
  | 1 | **Answer Grading** | Cards with a [typing box](../glossary/README.md#typing-box), an option clicked, or a template's [quiz score](../glossary/README.md#quiz-score) | [Measured](../glossary/README.md#measured-grade) |
  | 2 | **Voice Answer** | Any card it heard an answer on that has [key phrases](../glossary/README.md#key-phrases), with **Grade spoken answers** on | [Measured](../glossary/README.md#measured-grade) |
  | 3 | **Overdue Guard** | [Overdue](../glossary/README.md#due-and-overdue) cards, unless the grade came from one of its [trusted answers](../glossary/README.md#trusted-answers) | A rule of thumb |

  Two rules settle every case:

  - **The last measured grade wins.** A grader lower in the order that measured the answer
    replaces the grade above it; one that measured nothing leaves it as it is. The panel's last
    line names who decided. By default a spoken answer typed into the box is decided by
    Voice Answer.
  - **A [measured grade](../glossary/README.md#measured-grade) from a [trusted answer](../glossary/README.md#trusted-answers) stands** on an overdue card (typed and
    spoken by default). From any other answer, Overdue Guard lowers Good or Easy to Hard, never to
    Again.

  | You review | Final grade |
  |---|---|
  | A typed card answered at 89%, three months overdue, you press Good | **Good**: a typed answer is trusted |
  | A choice clicked right, three months overdue | **Hard**: a choice is not trusted by default, and its wait is capped ([Hard cap](../glossary/README.md#hard-cap)) |
  | A card with no typing box, three months overdue, you press Good | **Hard**: lowered for being overdue, and its wait is capped |
  | A card none of these apply to | **Your press** |

  The label shows the result of this order on every card: *→ Good by Answer Grading*.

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
| The label covers part of your card | Set **Where the label sits** to **Bottom bar, after Edit** or another corner, or switch on **Show only the icon**. |
| Only ⚖ after **Edit**, or nothing | The window is too narrow. Widen it, or pick a corner. |
| A warning under Overdue Guard's row | It runs before a grader in **Grading order**: drag it back below, or press **Reset to defaults**. |
| Memory Stages is not listed | It grades nothing. A click or a quiz is listed under Answer Grading. |

## Where

- *Tools → Omnia* → ⚙ at the left of **Grading** → the **Grading Status** tab, with **Grading
  order** under its settings.
- In the reviewer: Anki's bottom bar, after **Edit**, or the corner **Where the label sits** names.
