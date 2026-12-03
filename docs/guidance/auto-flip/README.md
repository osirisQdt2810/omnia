# Auto Flip

Auto Flip reviews for you, hands-free: it shows the question for a few seconds, turns the card
over, and a few seconds later answers **Good**. It waits for the card's audio to finish first, and
a ring in the corner counts down to the next step. It suits listening decks and passive review.

## Where

*Tools → Omnia* → the **Reviewing** tile → **Auto Flip** → switch it on → *Configure…*.

While it is on you also have:

- *Tools → Omnia · Auto-Flip (Ctrl+J)*: starts and pauses it while you review.
- In the deck list, each deck's gear menu → **Omnia: Auto-Flip…**: delays for that deck only, or
  Auto Flip switched off in it.

## How to use

1. Switch Auto Flip on, set the two delays in *Configure…* (3 seconds each by default) and press
   **Save**.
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

**Semi-auto** mode (*Mode* in *Configure…*) leaves the question to you: turn it over yourself with
`Enter` or `Space`, and the answer is then graded Good after the answer delay.

## Example

Mode *Auto*, 4 seconds on the question, 2 seconds on the answer, **Wait for audio** on. The front
plays a 3-second word, the back a 5-second sentence:

| Time | What happens |
|---|---|
| 0–3 s | The word plays. |
| 3–7 s | The ring counts down 4 seconds. |
| 7 s | The answer appears and the sentence plays. |
| 12–14 s | The ring counts down 2 seconds. |
| 14 s | The card is answered Good; the next card appears. |

The Good goes through Omnia's other grading features like a button press: on an overdue card
**Overdue Guard** may lower it to Hard, and on a card with a typing box **Typing Accuracy**
grades from what you typed. **Grading Status** shows which of them will act.

## Settings

| Setting | What it does |
|---|---|
| **Mode** | *Auto*: Omnia turns the question over and answers the card. *Semi-auto*: you turn the question over; only the answer is timed. |
| **Delay question seconds** | How long the question stays before it turns over (`0` = at once). Not used in Semi-auto. |
| **Delay answer seconds** | How long the answer stays before the card is answered Good (`0` = at once). |
| **Wait for audio** | Start counting only once the side's audio has finished, including audio the template plays itself. |
| **Show timer** | Show the countdown ring. Off: the timer still runs, without the ring. |

A deck's own delays win over these. A card studied in a filtered deck uses its home deck's
settings.

## When it looks wrong

| You see | Likely cause / what to do |
|---|---|
| Nothing happens | Auto Flip is paused: press `Ctrl+J`. It starts paused every time Anki opens. |
| It works in every deck but one | That deck's gear menu → **Omnia: Auto-Flip…** has **Auto-flip in this deck** unticked. |
| The delays are not the ones you set | The deck has its own delays (its gear menu → **Omnia: Auto-Flip…**). |
| The card turns over in the middle of the audio | **Wait for audio** is off. |
| The question never turns over | Mode is *Semi-auto*, or the card asks you something first (a Memory Stages question), which Auto Flip waits for. |
| The card was answered Hard or Again, not Good | Overdue Guard or Typing Accuracy changed the grade. With **Grading Status** on, its label says which. |
| The card turned over while you were answering by voice | The timer keeps running while you record. Pause with `Ctrl+J` or give the deck longer delays. |
