# Set up a note type for Memory Stages

## How to use

What a [note type](../glossary/README.md#note-type) needs so Memory Stages works with it: a role for
each [card template](../glossary/README.md#card-template), and, for the answer overlay, which of
your [fields](../glossary/README.md#field) plays which part. Roles are not fields: you never add a
field called Core or Truth.

### What each role needs

| Role | Use it for | Its card template must have | Without the overlay on it |
|---|---|---|---|
| **Core** | a card that tests the note itself: meaning → word, word → meaning | nothing special. With the overlay on, the front only needs the prompt, such as `{{Meaning}}`: the panel asks | the template asks on its own; your button grades it, or Typing Accuracy when it has a typing box |
| **Truth (typed card)** | the card where you really recall the answer. The note's strength is read from it, and its Relation cards unlock from it | a typing box on its front, such as `{{type:Word}}`, or the overlay on it: either one measures your answer | with no typing box, in a deck Auto Flip grades, the check warns: a timer's Good says nothing about recall |
| **Relation** | a card about the note's neighbours: a synonym, other particles, a word family | a question of its own: not the answer field asked the same way a Core or Truth card asks it | its template asks, as always: the overlay is off on Relation cards unless you switch it on |
| **Not used** | anything else | nothing | left out of the note's strength, never locked |

- **At least one Core or Truth.** Without one, nothing says how well you know the note, and the page
  does not save.
- **When you add a note type**, a template with a typing box is offered as Truth, every other one as
  Core, none as Relation.
- **No Truth template**, or none reviewed yet: the weakest Core card speaks for the note.

### What each answer overlay setting does

| Setting | What it means | Required? | Left at *(none…)* |
|---|---|---|---|
| **Answer field** | the field you must recall; your pick or what you type is checked against it | yes, for the panel | *(none)*: no panel. Roles, stages and Relation cards still work |
| **Answer mode** | *Type*: the last format is a typing box. *Say*: you say the answer, and mark the parts of a hint you said | no | *Type* |
| **Cue field** | a field with a hint, such as an example sentence; the answer is hidden inside it | no | *(none: first letters, g___ u_)* |
| **Cue phrases field** | the answer's key phrases, split by \|\| or one per line; the hint is the answer with them hidden | no | *(none: the cue field)* |
| **Choices field** | your own wrong options: a \|\| b \|\| c, one per line, or a list | no | *(none: other notes' answers)* |
| **Group field** | a field such as *Section*: wrong options come from notes with the same value first | no | *(none: all notes alike)* |
| **Distinct field** | a field such as *Topic*: no wrong option comes from a note with the same value, whose answer may also be right | no | *(none: nothing kept out)* |
| **Draw the overlay** | the panel for this note type, on or off | no | on, once an answer field is chosen |
| **Overlay** (a column, per card template) | the panel on this template's cards | no | on for Core and Truth, off for Relation and Not used |
| **Formats these cards can show** | untick a format your cards cannot ask in; the nearest ticked one is asked instead | no | all three |

A choice needs three wrong options: when the choices field and other notes give fewer, the card
asks with a hint instead.

### The smallest note type that works

Make a note type *Vocab* with two fields, *Word* and *Meaning*, and one card template,
*Meaning → Word* (*Tools → Manage Note Types* → **Cards…**):

- **Front template:** `{{Meaning}}`
- **Back template:** `{{FrontSide}}<hr id=answer>{{Word}}`

In Memory Stages, add *Vocab*, give *Meaning → Word* the role **Core**, and set **Answer field** to
*Word*. **Check of this note type** says *No problems found*. Add a few notes: each new card asks with
four choices.

- **To make it Truth:** set its role to **Truth (typed card)**. For Typing Accuracy to measure it, add
  a typing box to its front: `{{Meaning}} {{type:Word}}`. The panel then gives the choices and the
  hint, and your typing box does the typing.
- **To add a Relation card:** add a field *Synonym* and a second card template, *Synonym*:
  front `{{Word}}: a word that means the same?`, back `{{FrontSide}}<hr id=answer>{{Synonym}}`.
  Give it the role **Relation**. It stays locked until *Meaning → Word* is secure.

## When something looks wrong

**Check of this note type** lists what looks wrong while you change it. A problem marked *Blocks* is
not saved (*Not saved — …*) until you fix it; any other is saved, with *Saved, but it looks
wrong — …*.

| The check says | Blocks? | What it means, and the fix |
|---|---|---|
| *No card type is Truth or Core, so the note's strength has nothing to be read from.* | Blocks | Give at least one card template the role Core or Truth. |
| *The answer field "…" is not a field of this note type.* | Blocks | The field was renamed or removed. Pick one of its fields, or *(none)*. |
| *The cue field "…" is not a field of this note type.* | Blocks | The same: pick another field, or *(none…)*. |
| *The cue phrases field "…" is not a field of this note type.* | Blocks | The same. |
| *The choices field "…" is not a field of this note type.* | Blocks | The same. |
| *The group field "…" is not a field of this note type.* | Blocks | The same. |
| *The distinct field "…" is not a field of this note type.* | Blocks | The same. |
| *"…" is both the group field and the distinct field, so the group is never used.* | Blocks | Choose a different field for one of them. |
| *The Truth card type "…" has no typing box, and Auto Flip grades its deck.* | Warns | Add `{{type:Field}}` to its front, switch its **Overlay** on, or turn Auto Flip off for that deck. |
| *The Relation card type "…" asks for the answer the same way as "…".* | Warns | It is a main card: give it Core or Truth, or make it ask something else. |
| *The answer field "…" is empty in …% of the notes checked …* | Warns | Those notes get no panel. Fill the field, or choose the field that holds the answer. |
| *The cue field is the answer field "…", so the hint would be the answer.* | Warns | The first letters are shown instead. Pick another cue field, or *(none…)*. |
| *None of the phrases in "…" is found in the answer in …% of the notes …* | Warns | Write each key phrase as it appears in the answer. |
| *The choices field "…" cannot be read in …% of the notes that fill it …* | Warns | Write the options as a \|\| b \|\| c, one per line, or a list. |
| *This is a cloze note type …* | Warns | One answer field cannot hold a different gap per card: switch **Draw the overlay** off. |
| *The card type "…" runs its own quiz and reports its score …* | Warns | The panel is not drawn on it. Nothing to fix; switch its **Overlay** off to quiet it. |
| *Answers are said aloud and Auto Flip, in its Auto mode, turns the questions of "…" over by itself.* | Warns | To mark the parts you said, switch Auto Flip to *Semi-auto*, or pause it (Ctrl+J). |
