# Set up a note type for Memory Stages

## How to use

What each setting of a [note type](../glossary/README.md#note-type)'s block does. You set it once
per note type, and once per [card template](../glossary/README.md#card-template); none of it is a
field your notes need.

### The thresholds

| Setting | What it decides | Default |
|---|---|---|
| **Choice when recall is below** | a card whose [chance of recall](../glossary/README.md#fsrs-stability-and-retrievability) is under it is asked as a **choice**; new, learning and relearning cards and cards failed today always are | 70% |
| **Type from stability** and **Type from recall** | from both, the card is **typed** with no hint; below them (and above the choice mark) it gets a **cue** | 7 days, 85% |
| **Secure from stability** and **Secure from recall** | a card is **secure**: the cards waiting for it open, and its back plays the strong audio | 21 days, 85% |
| **Notes unlocked per day** | how many notes of this note type open a waiting card each day, the strongest first | 10 |
| **Middle audio from stability** and **Middle audio from recall** | from both, a card's back plays the middle audio | 4 days, 80% |
| **Cue penalties** | what a measured answer given with each hint style loses | first and last letter 3%, fill blanks 5%, first half 8%, scramble 10% |

### Each card template

| Setting | What it does | Left at its default |
|---|---|---|
| **Answer field** | the [field](../glossary/README.md#field) the card asks you to recall | *(none)*: the card asks nothing itself; only **Back audio** applies |
| **Answer by** | *Typing*: a typing box asks (one is added if the template has none). *Saying*: no box; a cue hides the key phrases and you mark what you said | *Typing* |
| **Choices from** | a field with wrong options: a \|\| b \|\| c, one per line, or a list | other notes' answers |
| **Hint** | how a cue hides the answer: fill blanks, first and last letter, first half, scramble, or **Random** (one per review, among those that suit the answer) | *Random* |
| **Key phrases** | for a spoken answer: the phrases a cue hides | none |
| **At type, ask from** | in the type form, ask from another field some of the time, with the answer hidden: *Back* → *Example*, a share of the reviews, **hide the answer** | none |
| **Advanced: Group options by / Keep options apart by** | wrong options come from notes with the same group first, never from one sharing the "apart" value | none |
| **Back audio** (no answer field) | the fields whose audio the back plays: weak, middle, strong | none |
| **Opens after** | the card stays locked in each note until that note's card of the chosen template is secure | *(always open)* |

### What the check blocks

A change that brings one of these about is shown in red and not saved:

- a field or card template that the note type does not have;
- asking from the answer field itself (**At type, ask from** → the **Answer field**);
- a field swapped in that holds another kind of content (text for audio, audio for an image);
- a field swapped in that is empty in every note;
- a spoken answer whose back does not show the answer field;
- cards that wait for each other in a loop.

Shown in amber, and saved: a field empty in some notes (those notes keep the original), an
example where the answer is not found, a field only used in a typing box or a condition, unreadable
choices, key phrases not found in the answer, a template with its own quiz, a cloze note type, and
spoken answers under Auto Flip's Auto mode.

### The smallest note type that works

Make a note type *Basic+Example* with the fields *Front*, *Back* and *Example*, and two card
templates (*Tools → Manage Note Types* → **Cards…**):

- **Card 1:** front `{{Front}}`, back `{{FrontSide}}<hr id=answer>{{Back}}<br>{{Example}}`.
- **Card 2:** front `{{Back}}`, back `{{FrontSide}}<hr id=answer>{{Front}}`.

In Memory Stages add it, set Card 2's **Answer field** to *Front*, **At type, ask from** *Back* →
*Example*, and **Opens after** *Card 1*. The check says *✓ no problems*.

## When something looks wrong

| What you see | Why, and what to do |
|---|---|
| A card asks nothing | Its card template has no **Answer field**. |
| Two typing boxes | The template's own box asks for another field; set the **Answer field** to the field its box asks for. |
| A note type you set up before shows its old roles' effect | It is read as before: a relation template opens after the truth template. Change any setting of the note type to save it in the new form. |
