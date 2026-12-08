# Memory Stages

## How to use

Memory Stages asks each card as a choice, a hint or free recall, by how well you remember it right
now: four choices while your chance of recall is under 75%, a hint up to 90%, a typing box from 90%.
A shaky card goes back to the easier question by itself. It works with any
[note type](../glossary/README.md#note-type) you add.

For each note type you set two separate things:

| What you set | What it is | Example |
|---|---|---|
| **A role for each card template** | what that [card template](../glossary/README.md#card-template) is for. A role is not a field: your note type needs no field called Core or Truth. | *Meaning → Word* is **Truth** |
| **The answer overlay's fields** (optional) | which of **your own** [fields](../glossary/README.md#field) holds the answer, and the hint or wrong options if you have them. Memory Stages then draws the question in a panel under the card. | **Answer field**: *Word* |

You set up a simple vocabulary note type, *Vocab*, with the fields *Word*, *Meaning* and *Synonym*,
and two card templates: *Meaning → Word* (front `{{Meaning}}`) and *Synonym*. You follow *resilient*:

1. **Add the note type.** *Tools → Omnia* → **Memory Stages**. Type part of its name in **Search
   note types…** and press **Add**. Click any setting's name on this page for its help.

   ![Memory Stages' page: the note type search box and its Add button](images/01-add.png)
2. **Give each card template a role.** *Meaning → Word* asks for the word: make it **Truth (typed
   card)**, the card your memory of the note is read from. *Synonym* asks about the word's
   neighbours: make it **Relation**. What each role needs: [Set up a note type](setup.md).

   ![Card templates and their roles: Meaning → Word as Truth, Synonym as Relation](images/02-roles.png)
3. **Pick the answer field.** Under **Answer overlay**, set **Answer field** to *Word*. Leave the
   other pickers at *(none…)* for now: each one says, in its brackets, what it does without a field.

   ![The Answer overlay with Answer field Word, the others at (none…)](images/03-overlay.png)
4. **Read the check.** Each change saves as you make it, with **Undo** in the message that says so.
   **Check of this note type** says what looks wrong; here it reads *No problems found*.
   - A setup that cannot work is not saved: the note under the page's header says why
     (*Not saved — …*). Fix it, and it saves.
   - One that only looks wrong is saved, and the note says what to look at.

   ![Check of this note type: No problems found](images/04-check.png)
5. **Day one: pick from four.** A new card asks as a choice: *Word* and three other notes' words. A
   wrong pick turns red and the right one green; the card turns over a second later. Right is
   Good (Hard after **Slow answer after**, 60 s), wrong is Again.

   ![The question with four buttons: a wrong pick red, "resilient" green](images/05-choice.png)
6. **A few reviews later: a hint.** Your chance of recall is between 75% and 90%
   (**Cued question from recall**): the panel shows the first letters, *r________*. Recall it, press
   **Show answer**, grade yourself.

   ![The question with the hint "r________" and Show answer](images/06-cued.png)
7. **Once you know it: type it.** From 90% (**Free recall from recall**), the panel is an empty box.
   Type the word and press `Enter`. Case and punctuation do not matter; spelling does. `Enter` on
   an empty box means "I don't know": Again.

   ![The question with an empty typing box and Check](images/07-produce.png)

### One card over the weeks

| When (Good each time) | Chance of recall | The panel asks | You |
|---|---|---|---|
| Day 1, and while learning | new | four choices | click one |
| First reviews | 75% to 90% | a hint | recall, **Show answer**, grade yourself |
| Later reviews | 90% or more | a typing box | type the word, `Enter` |
| After a break | under 75% | four choices again | click one |

On its due day a card sits near 90%. An Again brings the choices back until it is relearned.
Memory Stages also tells the card template a [stage](terms.md#stage): *meaning* at first, *usage* from 4 days'
[stability](../glossary/README.md#fsrs-stability-and-retrievability) and 80%, *transfer* from 21 days
and 85%. Your own template can follow it ([For template authors](templates.md)).

A **Relation** card of the note stays [suspended](../glossary/README.md#suspended) until the Truth
card reaches 21 days and 85%. Then a few notes a day unlock (**Words unlocked per day**, 10), and
**Unlocked cards go first** in your new cards. On a day the note is shaky (under 80%, or failed
today), its relation cards wait until tomorrow.

## Watch out

- **Together with Auto Flip:** a choice or [typing box](../glossary/README.md#typing-box) holds the
  question until you answer. A hint does not wait: Auto Flip's timer turns it over, and nothing is
  [measured](../glossary/README.md#measured-grade). A spoken cue you mark yourself needs Auto Flip's
  *Semi-auto* mode.
- **Other graders:** Memory Stages grades after Typing Accuracy and Voice Answer, and on an overdue
  card Overdue Guard keeps its grade only from its [trust mark](../glossary/README.md#trust-mark).
  [Grading order](../glossary/README.md#grading-order): see [Grading Status](../grading-status/README.md).
- **Note types with their own quiz** (AnkiVocabulary, Learning Quiz): leave **Answer field** at
  *(none)*, or it asks twice.
- **Cloze** [note types](../glossary/README.md#note-type) get no panel: each cloze card hides a
  different part.
- **Relation** on a card that asks the answer like a Truth or Core card hides that card: give it
  **Core** instead.
- **Before you remove Omnia, switch Memory Stages off** and wait a few seconds. Otherwise its locked
  cards stay [suspended](../glossary/README.md#suspended).
- **A card you suspended yourself** is never touched.
- **[FSRS](../glossary/README.md#fsrs-stability-and-retrievability)** makes it precise (*Deck
  options → Advanced → FSRS*). Without it, the [interval](../glossary/README.md#interval) stands in.
- **Your own card templates** can follow the stage too: see [For template authors](templates.md).

## When something looks wrong

| You see | What to do |
|---|---|
| The page will not save: *Not saved — …* | The check found a problem the setup cannot work with. Its fix is in [Set up a note type](setup.md#when-something-looks-wrong). |
| Nothing is ever locked | Check that the [note type](../glossary/README.md#note-type) is listed, its relation [templates](../glossary/README.md#card-template) are **Relation**, and Memory Stages is on. A card you studied or [suspended](../glossary/README.md#suspended) is never locked. |
| Too many or too few relation cards unlock | Change **Words unlocked per day**, or the two **Unlock relations: …** thresholds (click a name for its help). |
| A note stays at "meaning" although you know it | Its Truth card was failed recently, or its [stability](../glossary/README.md#fsrs-stability-and-retrievability) is still low. Look at it in the Browser. |
| Cards you expected today are missing | The note is shaky today, so its relation cards wait until tomorrow. Search *is:buried* in the Browser. |
| An unlocked relation card never comes up | Check **Unlocked cards go first**. Your daily new-card limit still applies. |
| A locked card should be studied now | Unsuspend it in the Browser. Memory Stages does not suspend it again. |
| The answer panel does not appear | Check **Answer field**, **Draw the overlay** and the card type's **Overlay** switch, and that the note's answer [field](../glossary/README.md#field) is not empty. |
| The panel gives a hint instead of a choice | There were not three wrong options: fill a **Choices field**, or add more notes. |
| A typed answer is marked wrong although it is right | Only the answer field's text counts. Add the other spelling to the field, after a `;`. |

## Where

- *Tools → Omnia* → **Memory Stages**, under **Reviewing**: its switch, [note types](../glossary/README.md#note-type), roles and
  thresholds.
- [Set up a note type](setup.md): what each role and field needs, and what the check says.
- [Memory Stages terms](terms.md): every word it uses (roles, stages, question formats, the answer
  overlay, locking). **Terms**, at the top right of its page, opens them with the way back to the
  page. Words it shares with Anki and other features are in the shared [glossary](../glossary/README.md).
