# Conversation View

## How to use

Conversation View shows the whole interview conversation around a card, turn by turn.
It comes with the **Interview Speaking** sample, and it is on for that sample's [note type](../glossary/README.md#note-type).

You practise a mock interview whose answers are split over several cards.

1. **Open Features → Conversation View.** The Interview Speaking note type is listed with **Show
   the button** ticked. Its **Question field** is Prompt and its **Answer field** is Answer.
   **Fallback answer field** (Back) is read when Answer is empty.
   ![Features, Conversation View: Interview Speaking listed, with Show the button and its fields](images/01-features.png)
2. **Tag the notes of one conversation.** Three tags place a note in it:

   | Tag | Means |
   |---|---|
   | `thread::mock-01` | the conversation |
   | `thread-step::2` | the turn: the interviewer's question number |
   | `thread-part::1` | which part of your answer this note holds |

   Other tag names? Change **Thread tag prefix**, **Turn tag prefix** or **Part tag prefix**.
3. **Review a card of the conversation.** A 💬 button sits at the right end of the card's top
   row. **Position** can put it in a corner instead.
   ![An Interview Speaking card with the 💬 button at the end of its top row](images/02-button.png)
4. **Click 💬.** The panel lists each question and your answer, turn by turn. This card's turn is
   highlighted. Its answer and the later turns wait behind **Show the rest**.
   **Show what comes after this card** shows the later turns at once.
   ![The conversation panel: turn 1, turn 2 highlighted, and Show the rest](images/03-panel.png)
5. **Close it** with ✕, Esc, or a click outside the panel.

### Add it to a note type of your own

1. **Type the note type in Add a note type…** under the list on **Features**, and pick it.
   Only the note types of installed samples are offered there. A sample's own pane offers every
   note type.
2. **Pick its question and answer fields** on the right. The button follows from the next card.

## Watch out

- **Show the rest reveals this card's answer** on the question side. Try to answer first.
- **Only notes with a part tag are listed.** A "say the whole answer" card of the same turn is
  not listed, but its card still shows the button.
- **Turns and parts go in number order:** 2 comes before 10, and 02 is the same as 2.
- **Fields show as plain text.** Formatting, images and sounds are left out.
- **Corners:** if Grading Status or Voice Answer sits in a corner too, give each its own corner.
- **Interview Speaking 1.1.0 or later** keeps a place for the button in the card. Older cards show
  it top left: update the sample.
- **A card template of your own** can keep a place too: add
  `<span class="omnia-slot" data-omnia="thread_view"></span>` where the button should sit.

## When something looks wrong

| You see | What to do |
|---|---|
| No 💬 button | Check it is on for the [note type](../glossary/README.md#note-type), and the note has a `thread::` tag. Then show the next card |
| The button is gone from your own note type after an update | It now runs per note type. Add your note type on **Features** |
| The button is gone from Interview Speaking cards | An earlier version switched it off. Tick **Show the button** |
| *Nothing to show yet…* | No note has both a turn tag and a part tag. Add them to the answer notes |
| A note is missing from the panel | It has no part tag, no turn tag, or a turn that is not a number |
| The question or answer is empty | The note type uses other [field](../glossary/README.md#field) names. Pick its **Question field** and **Answer field** |
| Notes of another conversation appear | They share the thread tag. Give each conversation its own name |
| The button covers part of your card | Set **Position** to **In the card (else top left)**, or another corner |
| *This note no longer exists.* | The note was deleted. Show the next card |

## Where

- Tools → Omnia → **Features** (right of **Samples & study**) → **Conversation View**.
- The same settings: Tools → Omnia → **Samples** → **Interview Speaking** → **Note type features**.
