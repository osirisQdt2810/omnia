# Auto Flip

Auto Flip reviews for you, hands-free: it shows the question for a few seconds, turns the card
over, and a few seconds later answers **Good**.

![Auto Flip's page in Omnia's settings: its switch at the top, a timeline of one card under it, its settings below](images/settings-pane.png)

## What it does

- **Flips and answers on a timer.** The question stays for a few seconds, then turns to the
  answer; a few seconds later the card is answered **Good** and the next card appears.
- **Waits for the audio.** It waits for the card's audio to finish first, and a ring in the
  corner counts down to the next step.
- **Steps aside when you want.** Press `Enter` to handle a card yourself; an answer button works
  at any time.

**Use it on**

- Listening decks and passive review: cards you only look at and listen to.
- Typing cards, in **Semi-auto** mode: you turn the card over yourself after typing, and the
  answer side is then timed.
- Memory Stages' spoken cues (*Answer mode: Say*), in **Semi-auto** mode: when you turn the
  question over, the card asks for your marks, Auto Flip waits for them, and the card is graded
  from them.

**Avoid it on**

- Cards whose template runs a quiz that takes longer than the question delay, in *Auto* mode: an
  unfinished quiz reports nothing, so the card gets a plain Good. The Interview Speaking sample's
  Order card is one: it is not held. (Memory Stages' own answer panel is different: Auto Flip waits
  for its choice or typing box.)
- Memory Stages' spoken cues, in *Auto* mode: Auto Flip turns the question over by itself, so the
  cue is a plain hint, nothing is measured, and the card gets Auto Flip's Good.
- A Memory Stages **Truth** card with no typing box: the timer grades it Good, which says nothing
  about recall.
- Cards you answer by voice: the timer keeps running while you record.

## Where

- *Tools → Omnia* → **Auto Flip** in the sidebar, under **Reviewing**. Its switch is at the top
  right of its page, and its settings are below it.
- *Tools → Omnia · Auto-Flip (Ctrl+J)*: starts and pauses it while you review.
- In the deck list, each deck's gear menu → **Omnia: Auto-Flip…**: delays for that deck only, or
  Auto Flip switched off in it.

## How to use

1. Switch Auto Flip on and set the two delays on its page (**Question shown for** and **Answer
   shown for**, 3 seconds each by default). A change is saved as you make it; **Undo** in the
   message that appears takes it back. The timeline at the top of the page follows your settings:
   the audio it waits for, the question, the flip, the answer, then Good, with the countdown ring
   beside it.
2. Start reviewing. Auto Flip starts **paused** every time Anki opens: press `Ctrl+J` (`Cmd+J` on
   macOS) to start it. Press it again to pause.
3. A ring in the corner counts down. When it runs out, the question turns to the answer; when the
   next one runs out, the card is answered Good and the next card appears.
4. To handle one card yourself, press `Enter` while the ring is counting: the countdown stops and
   the ring shows it was cancelled. Press `Enter` again to turn the card over or answer it yourself.
   Pressing an answer button works at any time.
5. To set a deck's own delays, open the deck's gear menu → **Omnia: Auto-Flip…**. Untick **Use
   the global delays for this deck** and set the two delays, or untick **Auto-flip in this deck**
   to keep Auto Flip out of that deck.

**Semi-auto** mode (*Mode* on its page) leaves the question to you: turn it over yourself with
`Enter` or `Space`, and the answer is then graded Good after the answer delay. The timeline then
draws the question dashed: it waits for you, not for a timer.

### Example

Back in *Auto* mode, say the question is shown for 4 seconds and the answer for 2, with **Wait for
the card's audio** on. A card comes up whose front plays a 3-second word and whose back plays a
5-second sentence:

| Time | What happens |
|---|---|
| 0–3 s | The word plays. |
| 3–7 s | The ring counts down 4 seconds. |
| 7 s | The answer appears and the sentence plays. |
| 12–14 s | The ring counts down 2 seconds. |
| 14 s | The card is answered Good; the next card appears. |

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

> **⚠ Auto Flip's Good is a press, not a measurement**
>
> - The Good goes through Omnia's other grading features like a button press: on an overdue card
>   **Overdue Guard** may lower it to Hard, and on a card with a typing box **Typing Accuracy**
>   grades from what you typed.
> - **Mode** is one setting for every deck. A deck's gear menu changes only that deck's delays, or
>   switches Auto Flip off there.
> - A deck's own delays win over the ones on Auto Flip's page. A card studied in a filtered deck uses
>   its home deck's settings.

## Settings

| Setting | What it does |
|---|---|
| **Mode** | *Auto*: Omnia turns the question over and answers the card. *Semi-auto*: you turn the question over; only the answer is timed. |
| **Question shown for** | How long the question stays before it turns over, in seconds (`0` = at once). Not used in Semi-auto. |
| **Answer shown for** | How long the answer stays before the card is answered Good, in seconds (`0` = at once). |
| **Wait for the card's audio** | Start counting only once the side's audio has finished, including audio the template plays itself. |
| **Show the countdown ring** | Show the countdown ring. Off: the timer still runs, without the ring. |

## When something looks wrong

| You see | What to do |
|---|---|
| Nothing happens | Auto Flip is paused: press `Ctrl+J`. It starts paused every time Anki opens. |
| It works in every deck but one | That deck's gear menu → **Omnia: Auto-Flip…** has **Auto-flip in this deck** unticked. |
| The delays are not the ones you set | The deck has its own delays (its gear menu → **Omnia: Auto-Flip…**). |
| The card turns over in the middle of the audio | **Wait for the card's audio** is off. |
| The question never turns over | Mode is *Semi-auto*, or the card asks you something first (a Memory Stages question), which Auto Flip waits for. |
| The card was answered Hard or Again, not Good | Overdue Guard or Typing Accuracy changed the grade. With **Grading Status** on, its label says which. |
| The card turned over while you were answering by voice | The timer keeps running while you record. Pause with `Ctrl+J` or give the deck longer delays. |
