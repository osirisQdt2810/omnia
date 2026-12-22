# Set up a note type for Memory Stages

## How to use

What each setting of a [note type](../glossary/README.md#note-type)'s block does. You set it once
per note type, and once per [card template](../glossary/README.md#card-template); none of it is a
field your notes need.

### The thresholds

One line per kind; S is the card's stability, R its [chance of recall](../glossary/README.md#fsrs-stability-and-retrievability).

| Setting | What it decides | Default |
|---|---|---|
| **Choice** when R < … | a card under it is asked as a **choice**; new, learning and relearning cards and cards failed today always are | 70% |
| **Type** from S ≥ … · R ≥ … | from both, the card is at the type level: **typed** with no hint, and its swaps may apply; below them (and above the choice mark) it gets a **cue** | 7 days, 85% |
| **Cue score penalties** | what a measured answer given with each hint style loses | first and last letter 3%, fill blanks 5%, first half 8%, scramble 10% |

Under **Unlocking**:

| Setting | What it decides | Default |
|---|---|---|
| **Secure** from S ≥ … · R ≥ … | a card is **secure**: the cards waiting for it open | 21 days, 85% |
| **Notes unlocked per day** | how many notes of this note type open a waiting card each day, the strongest first | 10 |
| **Hold back below** (all note types) | an opened card whose prerequisite reads under it, or which you just failed, waits a day | 80% |
| **Card order** | per card template, what it opens after: it stays locked in each note until that note's card of the chosen template is secure | *(always open)* |
| **Unlocked cards go first** (all note types) | an opened card moves to the front of the new cards | on |

### Each card template

Each card template has a tab under the thresholds: its name and its status (● always open, 🔒
waiting for the template it opens after, 🔓 open in some notes, with how many). Its panel has
three sections: **Answer** (the answer field and, once one is set, the **Level 1** and **Level 2**
tabs, each with its own **Forms**), **Swaps** and **Advanced** (folded). Its **Preview** button
shows a random card's journey (see the guide).

| Setting | What it does | Left at its default |
|---|---|---|
| **Answer field** | the [field](../glossary/README.md#field) the card asks you to recall, in one box: the template's own typing box, else one Memory Stages adds. Type the answer, or say it and Voice Answer types it in | *(none)*: the card asks nothing itself, the **Answer** section shows nothing else, and only its swaps apply |
| **Forms: Choice, Cue, Type** (per level) | the forms the card may be asked in at that level. A form called for but not ticked gives way to the next harder ticked one, else the nearest easier one; with none ticked the card is left to its template | all three ticked; Level 2 starts with Level 1's |
| **Choices from** (beside Choice) | a field with wrong options: a \|\| b \|\| c, one per line, or a list | other notes' answers |
| **Hint** (beside Cue) | how a cue hides the answer: fill blanks, first and last letter, first half, scramble, or **Random** (one per review, among those that suit the answer) | *Random* |
| **Advanced: Group options by** | a choice's wrong options come first from notes that share this field's value with the card, so they are harder to tell apart. *Topic*: a "Health" word gets other "Health" words first. Only options added from other notes are grouped: those written in **Choices from** stay as written | none |
| **Advanced: Keep options apart by** | a wrong option never shares this field's value with the card, so a near-right answer is never offered as wrong. *Word (family)*: "resilience" is never an option for "resilient". Only options added from other notes are kept apart: those written in **Choices from** stay as written | none |
| **Swaps: Swap when** S ≥ … · R ≥ … | from both, the card's swaps may apply; a new, learning or relearning card and a Level-2 round never swap. **Same as Type** follows the note type's **Type** line again | the **Type** line (7 days, 85%) |
| **Swap share** | the share of reviews past **Swap when** that swap: 70% use a pair's second field, 30% keep the first; before it the first is always used. The front and the back each decide on their own | 70% |
| **Front swaps** | groups: *field shown on the front* → *any other field*, whatever it holds; a review that swaps uses one group, picked at random with the same chance among those whose second field the note fills, with the answer hidden in text (**hide the answer**). You still answer the **Answer field**: a swap only changes the clue. Click the arrow to turn **→** (one way) into **↔** (both ways: each takes the other's place); **+** links another pair that swaps with the group (a sentence and its audio); **+ Add** a group; ✕ removes a linked pair, or on a group's own row the whole group with its linked pairs. Two kinds of content are said, and refused inside an HTML tag or a script | none |
| **Back swaps** | the same groups for the back: *a field the back shows* → *any other field*, often its audio; the answer field may only change places (↔) | none |

### Level 2

Once a card is strong, Level 2 asks one of the note's other answers instead. Its settings are in
five groups: **Entry**, **Forms**, **Answers**, **Ladder** and **Preview**.

| Setting | What it does | Left at its default |
|---|---|---|
| **Level 2 from** S ≥ … · R ≥ … | from both, the card is asked at Level 2; a lapse brings it back to Level 1 | 30 days, 90% |
| **Answers** (+ Add) | up to five labelled answers, each from a field; each Level-2 review picks one the note fills, with the same chance | none: the card stays at Level 1 |
| **Label** | shown as a badge on the card | — |
| **Field** | the field holding the answer's items (*tough; hardy*) | — |
| **Items** | how the field is split: **Auto** (a list's entries, else at `;` `\|` `·`, line breaks, commas outside parentheses), or **Custom**: a regular expression or your own Python class, checked on up to 20 notes first (**Check** shows one at a time: the field as **Input**, the items read as **Output**; ↻ for another) | Auto |
| **Answer part** | which part of each item is the answer: **Auto** (a leading word class dropped, cut at ` (` or `:`), or **Custom** as above | Auto |
| **Sound field** | a field with the items' clips: the back plays only the asked item's clip, matched by whole words in the file name | none |
| **With no clip** | **Speak with TTS** or **No sound** for an item without a clip | Speak with TTS |
| **Move up after** / **Move down after** | how many right answers (Good, Easy) or misses (Again, Hard) in a row move an answer up or down its ladder: Level 1 → choice → cue → type; a miss at the choice always sends it back to Level 1 | 1 / 1 |
| **Level 2 reward** (all note types, beside **Spoken answer at a choice: penalty**) | what an answer at Level 2 earns before it is graded: a score s becomes R + (1 − R) × s (after a cue's penalty), so a miss is Hard rather than Again and a perfect answer stays 100%; 0% grades Level 2 like Level 1 | 50% |

### What the check blocks

A problem with one pair is shown in small text under that pair, in its template's tab; what the
check says of the **Answer field** in small text right under it; the rest at the top of the note
type's settings. A tab with a problem that blocks has a red dot. A change that brings one of these
about is shown in red and not saved:

- a field or card template that the note type does not have;
- on the front, a pair that moves the **Answer field**; on the back, a one-way pair (→) to or
  from it: there the answer may only change places (↔), so the back still shows it;
- a field swapped in that holds another kind of content (text for audio, audio for an image)
  where its side uses the field it replaces inside an HTML tag or a script;
- a field swapped in, or the **Answer field**, that is empty in every note;
- a pair that breaks the card, or leaves its front blank, when it is tried on up to 20 of your
  notes (an error in the template's own script cannot be seen this way);
- cards that wait for each other in a loop.

Shown in amber, and saved: a field swapped in that holds another kind of content anywhere else,
a field swapped in that is empty in some notes (those notes keep the original), an
example where the answer is not found or still shows on the tried card, a pair's first field that
its side does not show, unreadable choices, an answer field whose values look like ids, a
template with its own quiz, and a cloze note type. An **Answer field** empty in some notes is
said in small grey text under it, and saved: the cards of those notes are not asked.

### The smallest note type that works

Make a note type *Basic+Example* with the fields *Front*, *Back* and *Example*, and two card
templates (*Tools → Manage Note Types* → **Cards…**):

- **Card 1:** front `{{Front}}`, back `{{FrontSide}}<hr id=answer>{{Back}}<br>{{Example}}`.
- **Card 2:** front `{{Back}}`, back `{{FrontSide}}<hr id=answer>{{Front}}`.

In Memory Stages add it, set Card 2's **Answer field** to *Front*, add the pair *Back* → *Example*
under **Front swaps**, and set its **Card order** to *opens after Card 1*. The check says *✓ no problems*.

## When something looks wrong

| What you see | Why, and what to do |
|---|---|
| A card asks nothing | Its card template has no **Answer field**, or no form is ticked. |
| Two typing boxes | The template's own box asks for another field; set the **Answer field** to the field its box asks for. |
| A note type you set up before shows its old roles' effect | It is read as before: a relation template opens after the truth template. Change any setting of the note type to save it in the new form. |
