# Auto Flip

## How to use

Auto Flip turns the card over and presses **Good** for you, on a timer.

An improved version of the [Automatically flip cards 2](https://ankiweb.net/shared/info/1226543617) add-on.

You review a listening deck hands-free:

1. **Set the two delays.** Switch Auto Flip on. On its page, set **Question shown for** and
   **Answer shown for** (3 seconds each by default). The timeline at the top follows your settings.
   - **How cards are flipped** has three modes, side by side:
     - *Auto*: it flips the question, then moves on from the answer.
     - *Semi-auto: move on only*: you flip the question yourself with `Enter` or `Space`; only
       the answer is timed.
     - *Semi-auto: flip only*: it flips the question on its timer; you move on from the answer
       yourself, with an answer key or by voice ([Voice Answer](../voice-answer/README.md#move-on-by-voice)).
   - Moving on records the default grade, **Good**, or the grade Voice Answer or Answer Grading
     measured.
   - The ⓘ after a setting's name says what it is, what it is for, an example and what to watch
     out for.

   ![Auto Flip's page: the timeline of one card, then How cards are flipped and the two delays](images/01-pane.png)

   ![The ⓘ of Question shown for, open: What it is, What it's for, Example, Details and Watch out](images/07-info-sections.png)
2. **Start it.** Start reviewing and press `Ctrl+J` (`Cmd+J` on macOS). Auto Flip starts paused
   every time Anki opens. A ring in the corner counts down the question.
   - With **Wait for the card's audio** on, the count starts only after the audio ends.
   - **Show the countdown ring** off hides the ring; the timer still runs.

   ![The question side: the countdown ring in the bottom right corner](images/02-question-ring.png)
3. **Listen to the answer.** When the ring runs out, the card turns over. The answer plays, and the
   ring counts down again.

   ![The answer side, with its own countdown ring](images/03-answer-ring.png)
4. **Let it grade.** When the ring runs out again, the card is answered Good and the next one
   appears. The label after **Edit** says so ahead of time: *Auto-flip Good*.

   ![The bottom bar: the label after Edit reads "Auto-flip Good"](images/04-label.png)
5. **Take over one card.** Press `Enter` while the ring counts: the countdown stops, and the ring
   shows it was cancelled. Press `Enter` again to flip or answer yourself. An answer button
   always works.

   ![A cancelled card: the ring has stopped and the label reads "your press stands"](images/05-cancelled.png)
6. **Give one deck its own delays.** In the deck list, open the deck's gear menu →
   **Omnia: Auto-Flip…**. Untick **Use the global delays for this deck** and set the two delays.
   Untick **Auto-flip in this deck** to keep Auto Flip out of that deck.

   ![The deck dialog: Use the global delays for this deck, Auto-flip in this deck, the two delays](images/06-deck-dialog.png)

## Watch out

- **Other graders:** its Good is a press, not a measurement. Answer Grading and Voice Answer
  replace it, and Overdue Guard may lower it to Hard. [Grading order](../glossary/README.md#grading-order): see
  [Grading Status](../grading-status/README.md).
- **Typing cards:** in *Auto* mode the timer turns the card over while you type. Use *Semi-auto:
  move on only*, or untick **Auto-flip in this deck** for that deck.
- **Moving on by voice:** with Voice Answer's **When the answer is right: move on**, **When the
  answer is wrong: say it again** or *“done”*, Auto Flip is not paused: whichever moves on first wins, and the other
  stands down. If it moves on before you can say the answer again, lengthen its answer time or use
  *Semi-auto: flip only* to leave the answer side to your voice alone.
- **Asking the Assistant:** while its [💬 panel](../assistant/README.md) is open, the card does not flip or move on.
  It starts counting again when you close the panel.
- **Memory Stages' answer panel:** a choice holds the question until you pick one. A cue and a
  [typing box](../glossary/README.md#typing-box) do not wait.
- **A template's own quiz** (such as an Order card made before Interview Speaking 2.0) is not held: the timer turns it over
  unfinished. Turn Auto Flip off for that card.
- **Voice Answer:** in its *Manual* mode the timer keeps running while you record. Its *Auto
  (hands-free)* mode holds the question until you have answered.
- **A card asked in steps** (a lesson card, [Idea by Idea](../idea-by-idea/README.md)) is timed step by step:
  the question's delay shows the step's answer, the answer's delay goes on to the next step. Voice Answer
  does not hold it there: whichever is done first goes on.
- **Pronunciation check:** while its panel is open, the answer is not graded by the timer.
- **A deck changes only its delays.** A deck's gear menu changes its delays, or switches Auto Flip
  off there; a [note type, or one card of it](../glossary/README.md#note-type-settings), can have
  its own **How cards are flipped** and delays (**Note types / cards**). A deck's own delays win over a card's, a card's over
  its note type's, and a note type's over the default. A card in a filtered deck uses its home
  deck's delays.

## When something looks wrong

| You see | What to do |
|---|---|
| Nothing happens | Auto Flip is paused: press `Ctrl+J`. It starts paused every time Anki opens. |
| It works in every deck but one | That deck's gear menu → **Omnia: Auto-Flip…** has **Auto-flip in this deck** unticked. |
| The delays are not the ones you set | The deck has its own delays (its gear menu → **Omnia: Auto-Flip…**). |
| The card turns over in the middle of the audio | **Wait for the card's audio** is off. |
| The question never turns over | **How cards are flipped** is *Semi-auto: move on only*, or the card asks you something first (Memory Stages' panel), which Auto Flip waits for. |
| The answer never moves on | **How cards are flipped** is *Semi-auto: flip only*: press an answer key, or move on by voice. |
| The card was graded Hard or Again, not Good | Another grader changed it. The label after **Edit** says which. |
| The card turned over while you answered by voice | Voice Answer is in *Manual* mode. Pause with `Ctrl+J`, give the deck longer delays, or use Voice Answer's *Auto (hands-free)* mode. |

## Where

- *Tools → Omnia* → **Auto Flip**, under **Reviewing**: its switch and settings.
- **Note types / cards** beside **Guide** on that page: [a note type's or a card's own](../glossary/README.md#note-type-settings) mode and delays.
- *Tools → Omnia · Auto-Flip (Ctrl+J)*: start or pause it while you review.
- The deck list → a deck's gear menu → **Omnia: Auto-Flip…**: that deck's own delays.
