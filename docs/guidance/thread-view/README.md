# Conversation View

Conversation View puts a small 💬 button on cards that belong to an interview *thread*. A click
opens the whole conversation so far: each question of the interviewer, then your answer, turn by
turn, with the turn of the card you are reviewing highlighted.

## What it does

- **Shows the conversation around a card.** An interview deck often asks one question per card
  and splits a long answer over several cards. Reviewing one of them, you see where it sits: what
  was asked before, what you answered, and what comes next.
- **Keeps the card's answer hidden until you want it.** On the question side, this card's answer
  and every later turn wait behind **Show the rest**. On the answer side, this card's answer is
  shown and later turns still wait.
- **Stays out of the way.** The button only appears on cards whose note carries a thread tag, and
  the conversation is read only when you click it.

**Use it on**

- Interview or dialogue decks where one conversation is spread over many notes. Notes of the
  Interview Speaking note type (from the Sample Library) already use the default fields, Prompt
  and Answer: add the thread tags described below to them. Their `story::` tags are not read.

**Avoid it on**

- Nothing: on any other card there is no button. It is on by default.

## Where

- *Tools → Omnia* → the **Reviewing** tile → **Conversation View**. It is on by default;
  *Configure…* holds its settings.
- In the reviewer: a 💬 button in a corner of the card area (top left unless you move it).

## How to use

1. Tag the notes of one conversation (see *How the tags work* below).
2. Review as usual. On a card of the thread, click **💬**.
3. Read the conversation. The highlighted turn is the one this card is about, and the panel
   scrolls to it.
4. Press **Show the rest** to see what the card is hiding; press **Hide the rest** to hide it
   again.
5. Close the panel with **✕**, the **Esc** key, or a click anywhere outside it.

If the panel is open when you show the answer, it stays open and now shows this card's answer.

## How the tags work

Three tags place a note in a conversation:

| Tag | Means | Example |
|---|---|---|
| `thread::<name>` | the conversation the note belongs to | `thread::amazon-01` |
| `thread-step::<number>` | the turn: the interviewer's question number | `thread-step::2` or `thread-step::02` |
| `thread-part::<number>` | which part of the answer the note holds | `thread-part::1` |

- Turns and parts are put in number order: `2` comes before `10`, and `02` is the same as `2`.
- Notes of the same turn usually share the question. It is shown once, then the parts in order.
- **Only notes with a part tag are listed.** A note in the thread without one, such as a
  "say the whole answer" or a "pick the better answer" card for the same turn, is never listed,
  but its card still shows the button and highlights its turn.
- A note with two thread tags is listed in both conversations. Its own 💬 button opens the one
  whose tag comes first in alphabetical order, the order Anki lists a note's tags in.
- A note without a turn tag is not listed either; its card shows the button with every answer
  hidden on the question side.
- The question is read from the **Prompt** field and the answer from **Answer** (or **Back** when
  Answer is empty). Fields are shown as plain text: formatting, images and sounds are left out.

## Example

An interview with three turns, the second answer split in two:

| Note | Tags | Prompt | Answer |
|---|---|---|---|
| 1 | `thread::amazon-01` `thread-step::1` `thread-part::1` | Why do you want to join us? | Because I like building for customers. |
| 2 | `thread::amazon-01` `thread-step::2` `thread-part::1` | Tell me about a project you led. | Last year I led a migration… |
| 3 | `thread::amazon-01` `thread-step::2` `thread-part::2` | Tell me about a project you led. | In the end we cut costs by a third. |
| 4 | `thread::amazon-01` `thread-step::2` | Tell me about a project you led. | (the whole answer, to say in one go) |
| 5 | `thread::amazon-01` `thread-step::3` `thread-part::1` | Do you have questions for us? | What does a first week look like? |

Reviewing note 3 on the question side, the panel shows:

> **Turn 1** · Interviewer: Why do you want to join us? · You: Because I like building for
> customers.
>
> **Turn 2** (highlighted) · Interviewer: Tell me about a project you led. · You: Last year I led
> a migration…
>
> **Show the rest**

Part 1 of turn 2 is shown, because it comes before this card's part. Part 2 (this card's answer)
and turn 3 wait behind **Show the rest**. Note 4 is never listed, but on its card the button shows
the same conversation with all of turn 2's answer hidden until you show it.

## Watch out

> **⚠ A card's answer can still be one click away**
>
> - **Show the rest** reveals this card's answer on the question side. Open it after you have
>   tried to answer, not before.
> - **Show what comes after this card** shows the later parts of this card's turn and the later
>   turns, but never this card's own answer: on the question side it stays behind **Show the
>   rest**.

> **⚠ Keep it out of the way**
>
> - The button floats over the card without moving it. It never covers Anki's answer buttons, and
>   the top corners leave room for Anki's flag and mark star.
> - Grading Status' label starts in the top right corner, so this button starts top left. If you
>   move one of them, keep them in different corners.

## Settings

| Setting | What it does |
|---|---|
| **Thread tag prefix** | The start of the tag naming the conversation (default `thread::`). |
| **Turn tag prefix** | The start of the tag giving the turn number (default `thread-step::`). |
| **Part tag prefix** | The start of the tag giving the part number (default `thread-part::`). |
| **Question field** | The field holding the interviewer's question (default **Prompt**). |
| **Answer field** | The field holding your part of the answer (default **Answer**). |
| **Fallback answer field** | Read when the answer field is empty or missing (default **Back**). |
| **Position** | The corner of the card area the button sits in: top left (the default), top right, bottom right or bottom left. |
| **Show what comes after this card** | Off by default. On: the later parts of this card's turn and the later turns are shown without pressing **Show the rest**; this card's own answer still waits on the question side. |

Press **Save**; the button follows the new settings from the next card. A blank prefix or field
name reads as its default.

## When something looks wrong

| You see | What to do |
|---|---|
| No 💬 button | Check that **Conversation View** is on and that the card's note has a tag starting with the thread prefix (`thread::` by default), then show the next card: the button is drawn when a card is shown. |
| The panel says *Nothing to show yet* | No note of the thread has both a turn tag and a part tag. Add `thread-step::<number>` and `thread-part::<number>` to the notes that hold the answers. |
| A note is missing from the panel | It has no part tag, no turn tag, or a turn or part that is not a whole number (`thread-step::intro`). Notes without a part tag are left out on purpose. |
| The question or answer is empty | The note type uses other field names. Set **Question field**, **Answer field** and **Fallback answer field** in *Configure…*. |
| Two turns appear in the wrong order | Check their turn tags: each turn needs its own number. |
| Notes of another conversation appear | They carry the same thread tag. Give each conversation its own name after `thread::`. |
| The button covers part of your card | Move it to another corner with **Position**. |
| The panel says *This note no longer exists* | The note was deleted while its card was on screen. Show the next card. |
