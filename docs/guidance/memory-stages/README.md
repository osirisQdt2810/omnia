# Memory Stages

## How to use

Memory Stages asks a card as a choice, a hint or free recall, by how well you know it now. It
works with any [note type](../glossary/README.md#note-type).

You add a Phrasal Verbs note type and follow *give up*:

1. **Add the note type.** *Tools → Omnia* → **Memory Stages**. Type part of its name in **Search
   note types…** and press **Add**.
   - Click any setting's name on this page for its help panel.

   ![Memory Stages' page: the note type search box and its Add button](images/01-add.png)
2. **Give each card template a role.** The card where you type *give up* is **Truth (typed card)**:
   your memory of the note is read from it. *Other particles* is **Relation**.
   - **Core**: tests the note itself. **Not used**: left out.
   - Under **Answer overlay**, pick the **Answer field**: *Phrasal*. Memory Stages then asks the
     question in a panel under the card, with no [template](../glossary/README.md#card-template) editing.
   - Optional: a **Cue field** (your own hint) and a **Choices field** (your own wrong options;
     else other notes' answers).

   ![The roles (Truth, Relation), Formats these cards can show, and the Answer overlay with Answer field Phrasal](images/02-roles-overlay.png)
3. **Check it.** Each change saves as you make it: a message at the bottom says it was saved, with
   **Undo**. **Check of this note type** lists anything that looks wrong.
   - A setup that cannot work (no Truth or Core card type, a field the note type does not have)
     is not saved: a note at the top of the page says why. Fix it, and it saves.
   - A setup that only looks wrong is saved, and that note says what to look at.

   ![Check of this note type: No problems found](images/03-check.png)
4. **Day one: pick from four.** A new card is asked as a choice. A wrong pick turns red and the
   right one green; the card turns over a second later.
   - Graded from your click: right is Good (Hard after **Slow answer after**), wrong is Again.

   ![The question with four buttons: "take up" red, "give up" green](images/04-choice.png)
5. **After a break: a hint.** Your chance of recall has dropped under 90%: the panel shows
   *Hint g___ u_*. Recall it, press **Show answer**, and grade yourself.
   - Below **Cued question from recall** (75%), the card is a choice again.

   ![The question with the hint "g___ u_" and Show answer](images/05-cued.png)
6. **Once you know it: type it.** From **Free recall from recall** (90%), the panel is an empty
   box. Type the answer and press `Enter`.
   - Case and punctuation do not matter; spelling does. `Enter` on an empty box means "I don't
     know": Again.

   ![The question with an empty typing box and Check](images/06-produce.png)

Meanwhile *Other particles* stays locked ([suspended](../glossary/README.md#suspended)) until *give up* is secure. A few notes unlock
each day (**Words unlocked per day**), and **Unlocked cards go first** in your new cards.

## Watch out

- **Together with Auto Flip:** a choice or [typing box](../glossary/README.md#typing-box) holds the question until you answer. A hint
  does not wait: Auto Flip's timer turns it over, and nothing is [measured](../glossary/README.md#measured-grade). A spoken cue you mark
  yourself needs Auto Flip's *Semi-auto* mode.
- **Other graders:** Memory Stages grades after Typing Accuracy and Voice Answer, and on an overdue
  card Overdue Guard keeps its grade only from its [trust mark](../glossary/README.md#trust-mark). [Grading order](../glossary/README.md#grading-order): see [Grading Status](../grading-status/README.md).
- **Note types with their own quiz** (AnkiVocabulary, Learning Quiz): leave **Answer field** at
  *(none)*, or it asks twice.
- **Cloze** [note types](../glossary/README.md#note-type) get no panel: each cloze card hides a different part.
- **Relation** on a card that asks the answer like a Truth or Core card hides that card: give it
  **Core** instead.
- **Before you remove Omnia, switch Memory Stages off** and wait a few seconds. Otherwise its locked
  cards stay [suspended](../glossary/README.md#suspended).
- **A card you suspended yourself** is never touched.
- **Each check is one undo step**, named "Omnia: Memory Stages".
- **[FSRS](../glossary/README.md#fsrs-stability-and-retrievability)** makes it precise (*Deck options → Advanced → FSRS*). Without it, the [interval](../glossary/README.md#interval) stands in.
- **Your own card templates** can follow the stage too: see [For template authors](templates.md).

## When something looks wrong

| You see | What to do |
|---|---|
| Nothing is ever locked | Check that the [note type](../glossary/README.md#note-type) is listed, its relation [templates](../glossary/README.md#card-template) are **Relation**, and Memory Stages is on. A card you studied or [suspended](../glossary/README.md#suspended) is never locked. |
| Too many or too few relation cards unlock | Change **Words unlocked per day**, or the two **Unlock relations: …** thresholds (click a name for its help). |
| A note stays at "meaning" although you know it | Its Truth card was failed recently, or its [stability](../glossary/README.md#fsrs-stability-and-retrievability) is still low. Look at it in the Browser. |
| Cards you expected today are missing | The note is shaky today, so its relation cards wait until tomorrow. Search *is:buried* in the Browser. |
| An unlocked relation card never comes up | Check **Unlocked cards go first**. Your daily new-card limit still applies. |
| A locked card should be studied now | Unsuspend it in the Browser. Memory Stages does not suspend it again. |
| The answer panel does not appear | Check **Answer field**, **Draw the overlay** and the card type's **Overlay** switch, and that the note's answer [field](../glossary/README.md#field) is not empty. |
| The panel gives a hint instead of a choice | There were not three wrong options: fill a **Choices field**, or add more notes. |
| A typed answer is marked wrong although it is right | Only the answer field's text counts. Add the other spelling to the field, after a `;`. |
| A spoken cued card has no parts to mark | Auto Flip in *Auto* mode turns it over. Switch Auto Flip to *Semi-auto*, or pause it (`Ctrl+J`). |

## Where

- *Tools → Omnia* → **Memory Stages**, under **Reviewing**: its switch, [note types](../glossary/README.md#note-type), roles and
  thresholds.
- **Glossary**, at the top right of its page: every term it uses.
