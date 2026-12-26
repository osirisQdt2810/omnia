# Step-through

## How to use

A long interview answer is hard to say in one go, and impossible to pick from four whole
paragraphs. Step-through asks it one part at a time, on the front of the card: answer a part,
reveal it with its score, then the next. It serves the **Ask** cards made with **Interview Speaking**
before version 2.0, which stay in your collection. The cards of version 2.0 ask an answer part by part
themselves ([Idea by Idea](../idea-by-idea/README.md)) and need none of this.

A note is stepped when its **Parts** [field](../glossary/README.md#field) holds two parts or more,
split by `||`, or, without Parts, when its **Answer** runs past 40 words (it is then cut into
groups of sentences). A short answer is asked whole, as before.

1. **Write the parts.** One point per part, with its short example, each part after the first
   opening with the connector that links it to the one before:

   `Without a cache, every read hits the database, so p99 climbs to 300 ms. || The catch is
   staleness: a cached price can be minutes old. || That's why, at checkout, we read the price
   from the database.`

   Add **KeyPhrases** (`p99 || staleness || checkout`): each part is graded by the key phrases it
   holds.
2. **Review the Ask card.** Under the question, dots show how many parts there are and which one
   is asked. Part 1 is asked the way [Memory Stages](../memory-stages/README.md) asks the card
   now: a choice between four short parts while it is weak, a cue (how each sentence starts) and
   a box as it grows, a box alone once it is strong. Without Memory Stages, say it aloud.

   ![The Ask card: part 1 of 3 asked as a choice, the other parts waiting](images/01-ask-part.png)
3. **Reveal it.** Press → or N, click **Next part ›**, or Enter (with Omnia). Say “next” (or
   “done”) with [Voice Answer](../voice-answer/README.md) on: what you say is that part's answer.
   The part's model answer appears with its score (✓ 80% or more, ◐ from 50%, ✗ below), its clip
   from **Parts audio** plays, and the next part is asked under it.

   ![Part 1 revealed with its score, part 2 asked with a cue and a box](images/02-revealed.png)
4. **After the last part** the card's score shows: each part's score, weighted by its words, then
   the grade, `① 100% · ② 80% · ③ 0% → 64% · Hard`. Only now does Enter turn the card over.
   [Grading Status](../grading-status/README.md) shows the same line.

   ![Every part in: the card's score and its grade](images/03-done.png)
5. **The back** shows the answer as one text, part by part, each with its mark and ▶ for its clip,
   the key phrases you said (green) and missed (red); **What you said** lists each part, and the
   follow-ups open 💬.

   ![The back: the parts with their marks, the key phrases, What you said](images/04-back.png)

**Show all** reveals every part at once: the parts you had not answered count 0.

### Settings

They are on **Features → Step-through**, each with an ⓘ:

- **Word that moves on** (next): said at the end of a part, it reveals it. “done” always works.
- **Remember weak parts** (off): each part's last score is kept on the card, and the weakest part
  is asked one form easier next time (a box becomes a cue, a cue a choice).
- Per note type: **Step through long answers** (on for Interview Speaking), **Field with the answer's parts**
  (Parts), **Field with the whole answer** (Answer), **Key phrases field** (KeyPhrases).

![Features, Step-through: Interview Speaking with its fields](images/05-features.png)

## Watch out

- **Without Omnia** (AnkiDroid, AnkiMobile): → / N and **Next part ›** still walk the parts and
  play their clips; nothing is scored, and Enter turns the card over at once.
- **Said without the microphone** a part is not scored: it is left out of the card's score. With
  no part scored, the button you press stands.
- **Turning the card early** (**Show answer**) counts the parts not reached as 0.
- **Parts audio** holds one clip per part, in the order of Parts: Smart Notes makes it (its row
  is set to **One clip per item (split by ||)**). A clip missing simply plays nothing.
- **A choice needs other notes** with parts: with too few, the part is asked as a cue instead.
- **A card template of your own** steps only when its front holds the step container
  (`data-omnia-step`), as those Ask cards do.

## When something looks wrong

| You see | What to do |
|---|---|
| A long answer is asked whole | Check **Parts** holds two parts split by `||`, and its Format is not a gap (cloze, number) or a pick |
| Every part is said, never a choice or a box | Memory Stages is off, or not set up for the note type: press **Update** in Samples |
| No score after a part | Nothing measured it: say it with Voice Answer on, or let Memory Stages ask it |
| Enter turns the card over at once | Omnia is off, or the feature is off for this [note type](../glossary/README.md#note-type) |
| No clip plays | **Parts audio** is empty: generate it with Smart Notes |

## Where

- Tools → Omnia → **Features** (right of **Samples & study**) → **Step-through**.
  The page of each sample that uses it has a button that opens it.
