# Conversation View

Conversation View puts a small 💬 button on cards that belong to an interview *thread*. A click
opens the whole conversation so far: each question of the interviewer, then your answer, turn by
turn, with the turn of the card you are reviewing highlighted.

It comes with the **Interview Speaking** sample: it is on for that sample's note type as soon as
the sample is installed, and you can add it to other note types from **Features**, beside
**Samples & study** in Omnia's settings.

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
  From version 1.1.0 its cards keep a place for the button at the right end of their top row;
  update the sample in the Sample Library to get it.
- A note type of your own that holds such a conversation: turn Conversation View on for it (see
  *Turn it on for a note type* below).

**Avoid it on**

- Nothing: it only shows on the note types it is on for, and there only on cards whose note has
  a thread tag.

## Where

- *Tools → Omnia* → **Features**, at the right of the **Samples & study** heading in the sidebar →
  the **Conversation View** tab. Its settings are there, with every note type it is added to;
  **Guide** shows this guide.
- The same settings are in a sample's pane: *Tools → Omnia* → **Samples** → **Interview
  Speaking** → **Note type features** → **Conversation View**.
- It has no switch of its own among the features: it is on or off per note type.
- In the reviewer: a 💬 button **in the card**, where the card's template keeps a place for it,
  level with that row (on Interview Speaking cards, the right end of the top row of chips). On a
  card whose template keeps no place, it sits in the top left corner. **Position** can put it in
  a corner on every card instead.
- To keep a place on a card template of your own, add this where the button should sit:
  `<span class="omnia-slot" data-omnia="thread_view"></span>`.

## Turn it on for a note type

On the **Conversation View** tab of **Features** (and under **Note type features** in a sample's
pane), Conversation View lists the note types it is added to:

- The **Interview Speaking** note type is listed once that sample is installed, with **Show the
  button** ticked. Untick it to hide the button there.
- To use it on another note type, type its name in **Add a note type…** under the list and pick
  it. It is added with **Show the button** ticked. On **Features**, only the note types of the
  samples you installed are offered; a sample's pane offers every note type.
- Select a note type in the list to see its settings on the right: **Show the button**, and which
  of that note type's fields hold the question and the answer (picked from its own fields).
- **Remove** on a note type's settings forgets them. The Interview Speaking note type then goes
  back to its default: on.

A change is saved as you make it; the button follows from the next card.

## How to use

1. Tag the notes of one conversation (see *How the tags work* below).
2. Review as usual. On a card of the thread, click **💬**.
3. Read the conversation. The highlighted turn is the one this card is about, and the panel
   scrolls to it.
4. Press **Show the rest** to see what the card is hiding; press **Hide the rest** to hide it
   again.
5. Close the panel with **✕**, the **Esc** key, or a click anywhere outside it.

If the panel is open when you show the answer, it stays open and now shows this card's answer.

### Example

An interview with three turns, the second answer split in two, tagged as *How the tags work*
explains:

| Note | Tags | Prompt | Answer |
|---|---|---|---|
| 1 | `thread::mock-01` `thread-step::1` `thread-part::1` | Why do you want to join us? | Because I like building for customers. |
| 2 | `thread::mock-01` `thread-step::2` `thread-part::1` | Tell me about a project you led. | Last year I led a migration… |
| 3 | `thread::mock-01` `thread-step::2` `thread-part::2` | Tell me about a project you led. | In the end we cut costs by a third. |
| 4 | `thread::mock-01` `thread-step::2` | Tell me about a project you led. | (the whole answer, to say in one go) |
| 5 | `thread::mock-01` `thread-step::3` `thread-part::1` | Do you have questions for us? | What does a first week look like? |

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

## How the tags work

Three tags place a note in a conversation:

| Tag | Means | Example |
|---|---|---|
| `thread::<name>` | the conversation the note belongs to | `thread::mock-01` |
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
  Answer is empty), unless you picked other fields for the note's note type. A thread may mix
  note types: each note is read with its own note type's fields. Fields are shown as plain text:
  formatting, images and sounds are left out.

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
> - In the card, the button is part of the card's row, and its panel opens below it, over the
>   rest of the card.
> - In a corner, it floats over the card without moving it. It never covers Anki's answer buttons,
>   and the top corners leave room for Anki's flag and mark star.
> - On a card without a place for it, the button sits top left, clear of the top right corner
>   where an earlier version put Grading Status' label. If you move Grading Status or Voice Answer
>   to a corner, keep them in different corners.

## Settings

For each note type in the list:

| Setting | What it does |
|---|---|
| **Show the button** | Show the 💬 button on this note type's cards that are in a thread. |
| **Question field** | The field holding the interviewer's question (default **Prompt**). |
| **Answer field** | The field holding your part of the answer (default **Answer**). |
| **Fallback answer field** | Read when the answer field is empty or missing (default **Back**). |

A field the note type no longer has (renamed or deleted) stays selected and is marked; pick one of
its fields instead.

For every note type, below the list:

| Setting | What it does |
|---|---|
| **Thread tag prefix** | The start of the tag naming the conversation (default `thread::`). |
| **Turn tag prefix** | The start of the tag giving the turn number (default `thread-step::`). |
| **Part tag prefix** | The start of the tag giving the part number (default `thread-part::`). |
| **Position** | Where the button sits: **In the card (else top left)** (the default): where the card's template keeps a place for it, and the top left corner on other cards. Or always a corner of the card area: top right, top left, bottom right or bottom left. A corner chosen in an earlier version of Omnia is kept. |
| **Show what comes after this card** | Off by default. On: the later parts of this card's turn and the later turns are shown without pressing **Show the rest**; this card's own answer still waits on the question side. |

Press **Save**; the button follows the new settings from the next card. A blank prefix or field
name reads as its default.

## When something looks wrong

| You see | What to do |
|---|---|
| No 💬 button | Check that Conversation View is on for the card's note type (**Interview Speaking** in the sidebar → **Note type features**) and that the card's note has a tag starting with the thread prefix (`thread::` by default), then show the next card: the button is drawn when a card is shown. |
| The button is gone from a note type of your own after updating Omnia | Conversation View now runs per note type. Add your note type under **Note type features**: it is saved as you add it. |
| The button is gone from Interview Speaking cards | Conversation View was switched off in an earlier version of Omnia, and that choice is kept. Tick **Show the button** for the Interview Speaking note type. |
| The panel says *Nothing to show yet* | No note of the thread has both a turn tag and a part tag. Add `thread-step::<number>` and `thread-part::<number>` to the notes that hold the answers. |
| A note is missing from the panel | It has no part tag, no turn tag, or a turn or part that is not a whole number (`thread-step::intro`). Notes without a part tag are left out on purpose. |
| The question or answer is empty | The note type uses other field names. Select it under **Note type features** and pick its **Question field**, **Answer field** and **Fallback answer field**. |
| Two turns appear in the wrong order | Check their turn tags: each turn needs its own number. |
| Notes of another conversation appear | They carry the same thread tag. Give each conversation its own name after `thread::`. |
| The button covers part of your card | Set **Position** to **In the card (else top left)**, or move it to another corner. |
| The button is in a corner of an Interview Speaking card | The note type still has the templates of version 1.0.0. Update the sample in the Sample Library. If it is still in a corner, check that **Position** is **In the card (else top left)**: a corner chosen in an earlier version of Omnia is kept. |
| The panel says *This note no longer exists* | The note was deleted while its card was on screen. Show the next card. |
