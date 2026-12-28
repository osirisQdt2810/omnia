# Memory Stages

## How to use

Memory Stages asks each card the way your memory of it calls for, every time it comes up: **choice**
(four options) while it is new or shaky, a **cue** (the answer with letters hidden) in between, and
**type** (no help) once it has lasted. You tick which of these forms each card may use. Once a
card is strong, **Level 2** asks one of the note's other answers instead (a synonym, an antonym),
each climbing its own ladder. It reads the card's own [stability and
retrievability](../glossary/README.md#fsrs-stability-and-retrievability), so a break brings the
easier question back by itself. A card can also wait, locked, until another card of its
[note](../glossary/README.md#note) is secure. It works with any
[note type](../glossary/README.md#note-type), and never changes your
[card templates](../glossary/README.md#card-template).

You follow a small note type, *Basic+Example*, with the fields *Front*, *Back* and *Example*. Its
**Card 1** shows the word and its back the meaning; **Card 2** shows the meaning and asks for the
word. You want Card 2 to ask for *Front*, sometimes from the example sentence, and to open only
once Card 1 is known well.

1. **Add the note type.** *Tools → Omnia* → **Memory Stages**. Type part of its name in **Search
   note types…** and press **Add**. Each change saves as you make it, with **Undo** in the message
   that says so. Click any setting's name for its help. Each note type in the list has three
   buttons (point at one for its name): **On/Off** pauses Memory Stages on it (its row turns grey,
   its setup is kept), **Copy to…** copies its setup onto another note type (one with a setup of
   its own is replaced only after **Replace**), and **✕** takes it off the list, keeping its
   setup. Click its name to open its settings.

   ![Memory Stages' page: the note type search box and its Add button](images/01-add.png)

   ![The note types: Vocab+Audio switched off, greyer, its switch saying "Off here: turn on"](images/19-note-type-rows.png)
2. **Read the thresholds.** One line per kind (S: stability, R: recall): **Choice** when recall
   is below its mark (70% by default); **Type** from S ≥ 7 days · R ≥ 85%; a **cue** in between.
   **Cue score penalties** sit folded under them. Under **Unlocking**: **Secure** from S ≥ 21 days ·
   R ≥ 85%, **Notes unlocked per day**, **Card order** (step 4), and **Hold back below** and **Unlocked cards go first**
   (all note types). **Spoken answer at a choice: penalty** (all note types, 0% by default) is
   what an answer said at a choice, instead of clicked, loses. **Level 2 reward** (all note types,
   50% by default) is what an answer at a Level 2 round earns (step 16).

   ![The thresholds, one line per kind, and the Unlocking group](images/02-thresholds.png)
3. **Set Card 2.** Under the thresholds, each card template has a tab; click **Card 2**. Its panel
   has three sections, **Answer**, **Swaps** and **Advanced**, and every group folds under its
   title (**Title ›**). Under **Answer**, set **Answer field** to *Front*: the **Level 1** and
   **Level 2** tabs appear, each with its own **Forms**. On **Level 1** keep the three ticks:
   **Choice — pick from options** (with **Choices from** beside it), **Cue — answer from a hint**
   (with its **Hint**) and **Type — answer with no help**. Under **Swaps**, **Swap when** shows
   the Type line (S ≥ 7 days · R ≥ 85%) until you set your own; press **+ Add** beside **Front
   swaps** and choose *Back* → *Example*; keep **Swap share** at 70% and **hide the answer**.
   **Advanced** (folded) holds how the wrong options of a choice are picked. Card 1 asks nothing
   itself: leave its **Answer field** at *(none)*, and its **Answer** section shows nothing else.

   ![Card 2's panel: Answer with its Level 1 forms, Swaps with Swap when, Advanced](images/03-template-tabs.png)

   A swap can carry more than one field: click the arrow to turn **→** into **↔** (each field
   takes the other's place, so nothing shows or plays twice), and press **+** to link another pair
   that swaps with it, such as a sentence's audio. Any field may stand in for any other.

   ![Front swaps: Definition ↔ Example 1, with Definition (audio) ↔ Example 1 (audio) linked under it](images/18-swap-groups.png)
4. **Open Card 2 after Card 1.** In the note type's **Unlocking** group, under **Card order**, set
   Card 2 to *opens after Card 1*. Its tab now shows 🔒, and the line under the tabs reads *Opens
   when Card 1 is secure 🔒*, with the chain *Card 1 → Card 2*; Card 1's tab shows ● (always open).
   Once some notes have opened their Card 2, its tab shows 🔓 and how many (*3/40*); hold the
   pointer on a tab for its whole status. A tab with a red dot has a problem that stops a save.

   ![The tabs: Card 1 always open, Card 2 opens when Card 1 is secure](images/04-unlock-chain.png)
5. **Read the check.** The line at the top of the note type's settings says *✓ no problems*. A
   problem with one pair is shown in small text right under that pair, in its tab; an **Answer
   field** empty in some notes is said in small grey text right under it (those cards are not
   asked); the others stay at the top. A setup that cannot work is shown in red and not saved:
   asking Card 2 from *Front*, its own answer, is one.

   ![The check in red: the type form cannot ask from Front, the answer field itself](images/05-check-blocking.png)
6. **A new card: pick from four.** When Card 2 opens, its first reviews show four words under the
   card and hide the typing box. A click turns the card over, and Answer Grading's **Choice**
   section grades it: right is **Good** (Hard when slower than its slow limit), wrong is **Again**.

   ![Card 2 as a choice: four words, the typing box hidden](images/06-choice.png)
7. **A few reviews later: a cue.** The word is shown with letters hidden, such as `r e _ i _ _ e _ t`
   (fill blanks), the box beside it. Type the whole word there; Answer Grading grades it, less the
   cue's [penalty](terms.md#cue-penalty) (its help deduction).

   ![Card 2 as a cue: the box beside the letters](images/07-cue.png)
8. **Once you know it: type it.** No hint; type the word.

   ![Card 2 in the type form: only the typing box](images/08-type.png)
9. **Sometimes from the example.** About 7 reviews in 10, the type form asks from *Example* with
   the word hidden: *She was _________ after the loss.*

   ![Card 2 asking from the example, the word hidden](images/09-type-swap.png)
10. **Locked until then.** Until a note's Card 1 is secure, its Card 2 stays
    [suspended](../glossary/README.md#suspended) in the Browser. At most **Notes unlocked per day**
    (10 by default) open each day, the strongest first.

    ![The Browser: Card 2 of five notes suspended](images/10-locked-browser.png)
11. **See how it was graded.** On the answer side, Grading Status' panel ends with the grader and
    the cue's cost: *penalty (cue hint −5%) → Good by Answer Grading: 95%*.

    ![Grading Status on a cue: graded by Answer Grading, penalty (cue hint −5%) → 95% · Good](images/11-grading-status.png)
12. **Preview its journey.** In Card 2's tab, press **Preview**. A page covers the settings and
    shows a random card of yours exactly as reviewing shows it, starting as a new card. Its
    answer is at the top; the bar under it says the review, the day, S and R (*a new card* at the
    first review, which has neither yet), the form and what each side shows, and the line under
    that why (*A new card → choice*).

    ![The journey's first review: a new card, asked as a choice](images/12-journey-choice.png)
13. **Answer it.** Press **Flip** (what you picked or typed is shown right or wrong; nothing is
    graded or reviewed), then one of **Again**, **Hard**, **Good** or **Easy** under the card, or
    1–4, as in Anki. Each button shows how long that answer makes the card wait, from your deck's
    FSRS settings. The next review is the one your answer leads to, and a line says what it did:
    *Good → S = 2.3 d → up to cue*. Answered Good: the learning steps, a review some days later
    (*S < 7 days → cue*), then the type form, sometimes with a swap.

    ![Review 3, two days in: a cue, because S is under 7 days](images/13-journey-cue.png)
14. **Try a lapse, then another note.** **Again** on a review sends the card back to choice while
    it relearns (*Again → S = 1.5 d → back to choice*); only Again lowers the form. The bar says
    *secure* once the card would unlock the next card of its chain. **↶ Undo** (or Ctrl+Z) takes
    your last answer back. **Next note** starts another random note's journey (**Restart** replays
    this one when it is the template's only card). **← Back** (or Esc) brings the settings back as
    you left them.

    ![Review 4: the type form, asked from the example; its back offers the four grades](images/14-journey-swap.png)

15. **Ask the synonyms once a card is strong.** Your notes also have a *Synonyms* field (*tough;
    hardy*). In Card 2's tab, under **Answer**, click **Level 2**. Under **Entry**, keep **Level 2
    from** S ≥ 30 days · R ≥ 90%. Its **Forms** start as Level 1's ticks and are its own from then
    on. Under **Answers**, press **+ Add**, type the label *Synonym* and press Enter, then
    set its **Field** to *Synonyms*. Leave **Items** and **Answer part** at **Auto**: *tough; hardy*
    gives two items (with **Custom**, **Check** shows one note at a time: its field as **Input**,
    the items read as **Output**, and ↻ shows another). A **Sound field** plays each item's own clip on the back; **With no clip**
    says what plays without one (**Speak with TTS** or **No sound**). **Preview** shows a note's
    items as Level 2 reads them (🔊 plays one, ↻ shows another note); folded, the row reads
    *Synonyms · 2 items · no sound*. **Ladder** holds how the synonyms climb: **Move up after** 1
    right in a row and **Move down after** 1 miss; a miss at the Level-2 choice always sends that
    answer back to Level 1.

    ![Card 2's Level 2 tab: the entry, its own forms, the Synonym answer opened](images/15-level-two.png)
16. **A strong card: a synonym, as a choice first.** A card past the entry shows its question with
    a **Synonym** badge and four synonyms: one of this note's, and three of other notes' (never
    another of this note's). Right moves the synonyms up to a cue, then to typing, where any of the
    note's synonyms is right.

    ![Card 2 at Level 2: the Synonym badge and four synonyms](images/16-level-two-choice.png)
17. **The back names the item.** The back shows the card as usual and, under it, the synonym asked
    with its label, and plays only that item's clip.

    ![The back of a Level-2 card: the synonym asked, under its label](images/17-level-two-back.png)

### How the form is chosen

The card's memory calls for a form; the ticks under its level's **Forms** decide what is asked
(Level 1 and Level 2 each have their own). When the form
called for is not ticked, the next **harder** ticked form is used, else the nearest easier one.
With the defaults: **Choice** below R 70%, **Type** from S ≥ 7 days · R ≥ 85%, a **cue** between.

| # | The card | Ticked | Asked | Why |
|---|---|---|---|---|
| 1 | New | Choice, Cue, Type | Choice | A new card is a choice. |
| 2 | New | Cue, Type | Cue | Choice is not ticked: the next harder ticked form. |
| 3 | New | Type | Type | Neither easier form is ticked: typing, the next harder one. |
| 4 | S = 3 days, R = 90% | Choice, Cue, Type | Cue | Between choice and type. |
| 5 | S = 3 days, R = 90% | Choice, Type | Type | Cue is not ticked: the next harder one. |
| 6 | S = 3 days, R = 90% | Type | Type | The only form ticked. |
| 7 | S = 20 days, R = 92% | Choice, Cue, Type | Type | Past the type threshold. |
| 8 | S = 20 days, R = 92% | Choice | Choice | No harder form is ticked: the nearest easier one. |
| 9 | Any | none | Your template as written | No form ticked: Memory Stages asks nothing on the card. |
| 10 | S = 20 days, two months late (R = 60%) | Choice, Cue, Type | Choice | A break lowers R below 70%: easier again. |
| 11 | Pressed Again | Choice, Cue, Type | Choice | Relearning: back to choice. |
| 12 | A choice with only two other answers | Choice, Cue, Type | Cue | Too few wrong options: the next harder ticked form. |

Without FSRS, the card's interval stands in for its stability, so the same table holds, a little
less precisely.

### How Level 2 asks

| # | What happens | Result |
|---|---|---|
| 13 | A card is locked (waits for Card 1) | Nothing: a locked card is not reviewed. |
| 14 | The card reaches S ≥ 30 days and R ≥ 90% | Level 2: one of its note's answers, with its label. |
| 15 | The note leaves *Antonyms* empty, *Synonyms* filled | Only the synonyms are asked; with every answer empty, Level 1. |
| 16 | Right at a Level-2 choice (Move up after 1) | Next time a cue, then typing. |
| 17 | A miss at a Level-2 cue (Move down after 1) | Back to a choice; **Hard** with the default **Level 2 reward**. |
| 18 | A miss at the Level-2 choice | Back to Level 1 for that answer; right there, up to the choice again. |
| 19 | Synonyms at a cue, Antonyms at a choice | Each answer climbs its own ladder. |
| 20 | Again on the card, later strong again | Level 1 while it relearns; each answer comes back where it was. At typing, any item is right. |

How your answers are graded:

| You answer by | Graded |
|---|---|
| Clicking an option (choice) | By Answer Grading's **Choice** section: right **Good** (Hard when slow), wrong **Again**. Never Easy. |
| Typing (cue or type) | By Answer Grading's **Typing** section; at a cue, the score first loses the cue's penalty, so a cue is **Easy** only when **Easy from** is below 100% and you were close to perfect. |
| Saying it ([Voice Answer](../voice-answer/README.md)) | Typed into the box and graded as typing. Voice Answer also checks it by the card's key phrases (at a choice, less **Spoken answer at a choice: penalty**): the grader lower in Grading Status › **Grading order** decides. |
| Pressing a button, or Answer Grading off | Your button, as usual. |
| Any answer at Level 2 | Lifted by the **Level 2 reward** first (see below): missing a synonym says little about the word, so a miss there is Hard, not Again. |

At Level 2 every grader's score s becomes **R + (1 − R) × (1 − P) × s**: P is the cue's penalty
(0 at a choice or when typed), R the **Level 2 reward** (50% by default). The reward fills part of
what the score lacks, so the lowest score is R and a perfect answer stays 100%:

| Measured | At Level 2 (50%) | Added |
|---|---|---|
| 100% | 100% | 0 |
| 95% | 97.5% | +2.5 |
| 75% | 87.5% | +12.5 |
| 40% | 70% | +30 |
| 0% (a wrong click) | 50%: Hard | +50 |

A synonym typed at 92% with a fill-blanks cue (5%): 0.50 + 0.50 × 0.95 × 0.92 = 93.7%, Good.
Grading Status shows it as *penalty (cue hint −5%) · reward (Memory Stages Level 2 +50%) →
Answer Grading: 93.7% · Good*. Set the reward to 0% to grade Level 2 like Level 1.

## Watch out

- **Memory Stages grades nothing.** It asks; Answer Grading grades what you click or type, and
  Overdue Guard comes last: see the [grading order](../glossary/README.md#grading-order).
- **The journey is a simulation.** Its answers change nothing in your collection, and its waits
  are exact, with none of Anki's small random spread. Your own reviews follow your real answers.
- **Your templates are never changed.** Only Omnia's reviewer (and the preview you open from
  Memory Stages) shows the copy Memory Stages draws. AnkiMobile, AnkiDroid, AnkiWeb, the Browser's preview, Card Layout and the Previewer show
  your template as written.
- **Button labels do not change.** When the back plays Example 1's audio, a button labelled
  *Definition* plays it.
- **Swaps start at Swap when**, the note type's **Type** line unless you set your own. Before
  it, a card's front and back are as written, whatever its pairs; a card that asks nothing itself
  reaches it by the same test. A Level-2 round never swaps.
- **Enter at a choice** with no option picked compares an empty box: Answer Grading grades it as
  "I don't know".
- **Auto Flip** waits while a choice is on screen.
- **Overdue Guard** keeps a typed or spoken grade on an overdue card; a click is not one of its
  [trusted answers](../glossary/README.md#trusted-answers) by default, so an overdue click can become **Hard**.
- **A template with its own quiz** keeps it: Memory Stages does not ask on it, and Answer
  Grading's **Choice** section grades the quiz.
- **Level 2's Python rules stay on this computer.** Another computer reads those fields the Auto
  way until you check the rule there too. A rule that fails on a card is read the Auto way for it.
- **The ladder lives in each card.** It is saved with your answer, so Undo takes it back too; a
  card holds the place of up to five answers.
- **Study Path** may hold a whole note back first (IELTS, Interview Prep): its chain runs once the note
  opens, and a card Study Path holds stays suspended until both let it go.

## When something looks wrong

| What you see | Why, and what to do |
|---|---|
| No options, hint or box on a card | Its card template has no **Answer field** (the preview says *Form: none*), or its note type is not listed, or is switched off in the list (its row is grey). |
| The answer field says it is empty in some notes | Those notes leave it empty, so their cards are not asked. Fill it in those notes, or pick the field that holds the answer. |
| The check says the answer field holds ids | Its values look like note ids (*06-2883*): choices would offer them. Pick the field that holds the answer, or *(none)*. |
| A cue shows no hint | The answer has fewer than 3 letters: the box alone asks. |
| Fewer than four options | Fewer than three other answers to pick from: the card is asked as a cue instead. Fill **Choices from**, or add notes. |
| The example shows the word | **hide the answer** is off, or the word is written differently there; the check counts the notes where it is not found. |
| A card never opens | Its note has no card of the template it opens after, so it is open; or the cap of the day is spent: it opens on a later day. |
| The check is red | The change was not saved. Read the line, fix it, and it saves. The tab with the problem has a red dot. |
| Level 2 never asks | The card is under the entry (S and R), or the note leaves every answer empty; an item equal to the card's own answer is never asked. |
| A Level-2 choice shows fewer than four options | Fewer than three other notes' items: a cue is asked instead. |
| A Python rule shows a warning | Its code is not on this computer, or it failed: the field is read the Auto way. Press **Check** to see why. |
| Preview says there is no card yet | No note of the note type has a card of that template. Add a note first. |
| The check says answers are not graded | Answer Grading is off: switch it on, or your own press grades the card. |

## Where

*Tools → Omnia → Reviewing → Memory Stages*. Words used here: [Memory Stages terms](terms.md).
Setting up your own note type: [Set up a note type](setup.md).
