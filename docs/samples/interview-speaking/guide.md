# Interview Speaking study guide

## How to use

Practise answering job-interview questions out loud. One [note](../../guidance/glossary/README.md#note)
holds one question and makes up to four [cards](../../guidance/glossary/README.md#card), each from
its own [fields](../../guidance/glossary/README.md#field). Every card needs the **Prompt**:

| Card | What it asks | What you do | Made when the note has |
|---|---|---|---|
| **Ask** | an interviewer's question | pick the answer, fill its hidden phrases, or say all of it | **Answer**; **KeyPhrases** and **Options** make the hint and the choices |
| **Order** | the parts of the answer, shuffled | tap them in the order you would say them | **Parts** (the parts in the right order, split by \|\|) |
| **Shadow** | the answer, played aloud | repeat it with the same rhythm | **Answer audio** |
| **Run** | the question, with one cue per part | tell the whole answer in 60 to 120 seconds | **RunCues**; **KeyPhrases** (numbers to say), **FollowUps** |

You take today's mock interview:

1. **Set it up once.** In *Tools → Omnia* → **Samples**, select **Interview Speaking** and press
   **Install**. Add your questions and answers, or import a deck. Install sets up:
   - **Memory Stages:** asks the Ask card in a panel under it (**Answer field** Answer, **Key
     phrases** KeyPhrases, **Choices from** Options, **Group options by** Section, **Keep options
     apart by** Topic), and **Opens after** (Order after Ask, Shadow after Order, Run after Shadow).
     Without it, an Ask card shows only its question.
   - **Voice Answer:** **Model answer fields** Back, Say and **Key phrases field** KeyPhrases.
   - **Conversation View:** a 💬 button on notes tagged `thread::` shows the whole conversation.

   Then set **Auto Flip** to *Semi-auto*, **Overdue Guard** on, **Grading Status** with **Show the
   label**. **Typing Accuracy** has no effect: no card has a typing box.

   ![The Interview Speaking pane: installed, with Conversation View](images/01-install.png)
2. **Ask, new: pick the answer.** Study the deck's reviews, then **▶ Mock interview**. A new Ask
   card, or one under **Choice when recall is below** (70% by default), shows four answers: yours and
   three wrong ones from **Options** (else other notes' answers in the same **Section**, never the
   same **Topic**). Pick, then say it aloud. Right is Good, wrong is Again.
   - Make **▶ Mock interview** once: *Tools → Create Filtered Deck*, search
     `deck:Interview card:Ask (is:due OR is:new) -is:suspended`, limit **17**, order **Order due**; **Rebuild** it each day.

   ![An Ask card asked as a choice of four answers](images/02-ask-choice.png)
3. **Ask, half known: fill the gaps.** From 70%, each
   [key phrase](../../guidance/glossary/README.md#key-phrases) of the answer is hidden:
   *I enjoy my current team, but I want to o _ n   a   p _ _ _ _ _ t e _ d   t o   e _ d, and this
   role gives me that* (here in the first and last letter style).
   Say all of it, press **Show the missing parts**, untick each phrase you did not say, then
   **Done**: all said is Good, some is Hard, none is Again. Without key phrases: one chip, *I said it*.

   ![The answer shown: own a product unticked, end to end kept, and Done](images/03-ask-cued.png)
4. **Ask, known: say all of it.** From **Type from stability** (7 days by default) and **Type from
   recall** (85% by default), the panel reads *Say the answer out loud, then show it*. Answer,
   press **Show answer**, and grade yourself, or let Voice Answer grade the key phrases you said.

   ![A strong Ask card: say the answer out loud, then show it](images/04-ask-say.png)
5. **Order: tap the parts.** Once Ask is secure, the parts of its answer, shuffled and lettered.
   Say the order aloud as you tap: green is the right place, red is not; **reset** starts over.
   Once all are tapped, the card turns over and shows the right order. Memory Stages grades your
   taps: all in place is Good, some is Hard, none is Again.

   ![An Order card: two parts tapped, one in the right place](images/05-order.png)
6. **Shadow: repeat the model.** Once Order is secure, the answer plays, its text blurred. Say it
   twice with the same rhythm (**text** shows the words), press **Show answer**, say it once more
   and grade yourself: Again if you could not repeat it, Good with the right stress, Easy from sound.

   ![A Shadow card: the blurred text, the play button and text: hidden](images/06-shadow.png)
7. **Run, front: tell the whole story.** Once Shadow is secure, tell the answer from its cues while
   the timer runs, 60 to 120 seconds; hide them with **cues** once you can. Then **Show answer**.

   ![A Run card: four part cues and the timer](images/08-run.png)
8. **Run, back: check every part.** The parts, the numbers you must have said, and one follow-up:
   answer it aloud. Again if you missed a part, Hard over 2 minutes, Good in time, Easy fluent.

   ![A Run card's back: the parts, the number to say and a follow-up](images/09-run-back.png)
9. **See what waits.** Each card opens once the card before it in the note is
   [secure](../../guidance/memory-stages/terms.md#secure); in *Browse*, the waiting ones are suspended.

   ![Browse: one question note, its Order, Shadow and Run cards waiting](images/10-chain.png)

### Every card over the weeks

| Card | When it comes | Who grades it |
|---|---|---|
| **Ask** | new in ▶ Mock interview, then on its due days: four answers while weak, hidden phrases as it grows, all of it once strong | Memory Stages, from your pick or marks; you, when you say all of it |
| **Order** | once its Ask card is secure, then on its due days, always as taps | Memory Stages, from your taps |
| **Shadow** | once its Order card is secure, then on its due days | you, or Voice Answer |
| **Run** | once its Shadow card is secure, then on its due days | you, or Voice Answer |

An Ask card asks for all of it from **Type from stability** (7 days) and **Type from recall** (0.85),
hides the key phrases below, and offers four answers under **Choice when recall is below** (0.70) or
after an Again. **Grading Status** (after Edit) says who graded; a later step wins unless its row says not:

| Step | Who | What it does here |
|---|---|---|
| 0 | **Your button**, or **Auto Flip** | the starting grade |
| 1 | **Typing Accuracy** | nothing: no card has a typing box |
| 2 | **Voice Answer** | the share of key phrases you said, with **Grade speaking cards from coverage** on |
| 3 | **Memory Stages** | your pick and your taps; your marks yield to a measured speaking grade |
| 4 | **Overdue Guard** | lowers a late grade, unless measured at **Trust a measured grade from** (100% by default)<!-- setting: overdue_guard.trust_measured_from --> |

## Watch out

- **Auto Flip in *Auto* mode:** cue cards are not measured, and Order cards turn over before you
  finish tapping. Keep *Semi-auto* on a marking day.
- **Auto Flip's Good on a speaking card** is recorded even when you froze. Press **Again** or
  **Hard** before the ring ends; the first Enter stops the countdown.
- **Voice Answer on a hidden-phrase card:** with **Show the answer after transcribing** on, it
  turns the card over before you mark. On a choice or Order card, saying your pick is fine: it
  counts as a tap.
- **Voice Answer's grade:** with **Grade speaking cards from coverage** on, the key phrases you
  said grade the card: Good at **Good from** (80% by default)<!-- setting: voice_answer.good_from -->,
  Hard at **Hard from** (50% by default)<!-- setting: voice_answer.hard_from -->, Again below. A cue
  you mark yourself yields to it.
- **Measured grades** ([measured grade](../../guidance/glossary/README.md#measured-grade)): all
  right is Good, or Hard after **Slow quiz answer** (60 s by default)<!-- setting: word_mastery.slow_answer_ms -->.
  Some right is Hard, none is Again. Never Easy.
- **Grade yourself strictly** where nothing measures you (Shadow, Run, a whole answer): Again if
  you froze or read, Hard with long pauses or a missing phrase, Easy only when fluent.
- **The stage chip** on a card (*stage 1*, *stage 2*…) is the deck's own step, from its **Stage**
  field: it is not a Memory Stages stage.
- **Notes made before 1.6.0** fill one of **AskCard**, **OrderCard**, **ShadowCard** or
  **RunCard** and keep making that one card, as before: nothing merges them for you. A note with
  none of those fields makes its cards from its content.
- **Updating to 1.6.0 adds the Parts field**, so Anki asks for a full sync on the next sync.
  Sync your other devices first, then choose **Upload** on the computer you updated.
- **Long answers are graded part by part:** an Again on part 3 does not touch the others.

## When something looks wrong

| You see | What to do |
|---|---|
| The Ask card shows only its question | Memory Stages is off, or not set up for Interview Speaking: press **Update** in Samples. |
| A cue card got Good without asking for your marks | Auto Flip is in *Auto* mode. Switch to *Semi-auto*, or pause it with Ctrl+J. |
| An Order card turned over before you finished | In *Auto* mode, its question delay runs while you tap. |
| The card turned over before you marked | Voice Answer was recording on a hidden-phrase card. |
| The grade is not the button you pressed | A measured grade replaced it. **Grading Status** says who set it. |
| A card you answered well got Hard | It was late, and nothing measured it at **Trust a measured grade from** (100% by default)<!-- setting: overdue_guard.trust_measured_from -->: Overdue Guard. |
| Order, Shadow or Run cards never come | They wait for the card before them in the same note: study its Ask card until it is secure. Memory Stages' **Opens after** sets the order. |
| An old note makes only one card | It fills a marker field (**AskCard**, **OrderCard**…): such a note keeps its one card. |
| Anki asks to upload or download everything | The update added the Parts field. Choose **Upload** on the computer you updated. |
| A card shows a **verify** chip | Its fact is not confirmed yet. Check it and edit the note. |

## Where

- *Tools → Omnia* → **Samples** → **Interview Speaking**: install, update, Conversation View.
- *Tools → Omnia* → **Memory Stages**: this note type's fields, thresholds and **Opens after**.
- *Tools → Omnia* → **Auto Flip**: **Mode**.
- *Tools → Omnia* → **Voice Answer**: **Grade speaking cards from coverage**.
- *Tools → Create Filtered Deck*: the ▶ Mock interview deck.
