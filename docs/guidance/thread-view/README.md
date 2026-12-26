# Conversation View

## How to use

An interviewer rarely stops at one question: they go deeper, step by step. Conversation View
shows the whole conversation around a card, Q1 → A1 → Q2 → A2 …, and lets you practise it aloud
from start to end. It serves the question cards made with **Interview Speaking** before version 2.0, one
[note](../glossary/README.md#note) a question, and its **Mock** cards. A note of version 2.0 holds the whole
conversation itself, on its own cards.

1. **Write a conversation.** Give the main question and each deeper question after it a note of
   its own, with its own answer, and tag them alike:

   | Tag | Means |
   |---|---|
   | `thread::caching-intro` | the conversation they belong to |
   | `thread-step::2` | the step: the interviewer's question number |

   The notes may sit in different decks: the conversation is found by its tag. A note outside any
   conversation whose **FollowUps** lists the next questions (`Why? || What if it fails?`) gets a
   conversation of its own, too.
2. **Review a card of it.** A 💬 button sits at the right end of the card's top row.

   ![An Interview Speaking card with the 💬 button at the end of its top row](images/02-button.png)
3. **Click 💬.** The panel lists every step, questions and answers, to the end. This card's step
   is highlighted, and on the question side its own answer waits behind **Show the rest**. Each
   step shows a dot (grey **new**, amber **learning**, green **secure**) and its **R**, how well
   you recall it now, and the **Hire bar** or **Strong-hire bar** its note is tagged with
   (`bar::hire`, `bar::strong-hire`). A question no note answers yet says *No model answer yet*.

   ![The conversation: three steps, the second highlighted, its answer behind Show the rest](images/03-panel.png)
4. **Follow a topic.** With **Interview Prep**'s Study Path on, each step shows its topic chips;
   a chip opens the Interview Prep pane on that topic. A step Study Path still holds is dimmed
   with 🔒 and why (*Opens when its topics are learned: caching (3 more cards secure)*), its
   answer still shown; **Open the Learn deck** shows that topic's lessons in Browse.

   ![A locked step, dimmed, with its reason and Open the Learn deck](images/04-locked.png)
5. **Practise the whole conversation.** Press **▶ Practise the whole conversation**. The
   interviewer asks the first question; answer aloud. [Voice Answer](../voice-answer/README.md)
   listens and ends on a pause (or press **I'm done**), shows what you said and which key phrases
   you missed, and the next question appears. At the end, **How it went** lists each step's missed
   key phrases and slow starts (more than 5 seconds before you spoke). Nothing is graded, and no
   card's schedule changes.

   ![Practising: the question, what you said, the key phrases missed, the next question](images/05-practise.png)
6. **A mock interview.** On a Mock card, 💬 shows the scenario, its rubric with a box per point
   to tick after you answered (counted, never saved), and its pushbacks: the deeper questions of
   its conversation, each with its model answer.

   ![A mock interview: the scenario, the rubric to tick, the pushbacks](images/06-mock.png)
7. **Close it** with ✕, Esc, or a click outside the panel.

### Settings

They are on **Features → Conversation View**, each with an ⓘ:

- **Show what comes after this card** (on): the whole conversation at once. Off: the steps after
  this card wait behind **Show the rest**.
- **Hide answers of steps I haven't reached** (off): the answers of steps you have not studied
  yet (new, or held by Study Path) wait behind **Show the rest**; their questions stay.
- **Where the 💬 button sits**: in the card (the slot at the end of its top row), or a corner.
- Per note type: **Field with the question** (Prompt), **Field with your answer** (Answer),
  **Field with the follow-ups** (FollowUps), **Key phrases field** (KeyPhrases), **Field marking a
  mock interview** (MockCard) and **Field with the rubric** (Back).

![Features, Conversation View: Interview Speaking listed, with its fields](images/01-features.png)

### Add it to another sample's note type

1. **Type the note type in Add a note type…** under the list on **Features**, and pick it. Only
   the note types of installed samples are offered.
2. **Pick its fields** on the right. The button follows from the next card.

## Watch out

- **Show the rest reveals this card's answer** on the question side. Try to answer first.
- **A long answer split over notes** (`thread-part::1`, `thread-part::2` on notes of one step)
  is listed part by part; a note of that step without a part tag is a practice variant and is
  not listed, but its card still shows the button.
- **Steps go in number order:** 2 comes before 10, and 02 is the same as 2.
- **Practising needs Voice Answer** to listen. With it off, show the model answer yourself and
  tick the key phrases you said.
- **Fields show as plain text.** Formatting, images and sounds are left out.
- **Corners:** if Grading Status or Voice Answer sits in a corner too, give each its own corner.
- **A card template of your own** can keep a place for the button: add
  `<span class="omnia-slot" data-omnia="thread_view"></span>` where it should sit.

## When something looks wrong

| You see | What to do |
|---|---|
| No 💬 button | Check it is on for the [note type](../glossary/README.md#note-type), and the note has a `thread::` tag or a filled **FollowUps**. Then show the next card |
| *Nothing to show yet…* | No note of the conversation has a step tag. Add `thread-step::1`, `thread-step::2`… |
| A note is missing from the panel | It has no step tag, a step that is not a number, or its step has part tags and it has none |
| The question or answer is empty | The note type uses other [field](../glossary/README.md#field) names. Pick them on **Features** |
| No dots' colours, no chips, no 🔒 | Study Path is off: the dots then say only new or learning |
| **Practise** asks you to tick | Voice Answer is off. Turn it on to answer aloud |
| Notes of another conversation appear | They share the thread tag. Give each conversation its own name |
| *This note no longer exists.* | The note was deleted. Show the next card |

## Where

- Tools → Omnia → **Features** (right of **Samples & study**) → **Conversation View**.
  The page of each sample that uses it has a button that opens it.
