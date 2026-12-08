# AnkiVocabulary study guide

## How to use

Learn an English word's meaning, spelling and neighbours. You type the word; **Smart Notes**
fills every other [field](../../guidance/glossary/README.md#field) of the
[note](../../guidance/glossary/README.md#note). To practise speaking, use the
**Interview Speaking** sample.

One note makes up to three [cards](../../guidance/glossary/README.md#card):

| Card | What it asks | What you do | Needs fields |
|---|---|---|---|
| **word2mean** | the word, read aloud: what does it mean? | recall the meaning, let it turn over | **Word** (every note); the back shows **Definition**, **Example 1**, **Example 2** |
| **mean2word** | the meaning: which word? | click one of four words, or type it | **Word** (every note); the front shows **Meaning (vi)**, **Definition (cloze)**; the four words come from **Word (quiz)** |
| **wordweb** | its synonym ≈, antonym ≠ and word family | fill each blank | made only when **Relation (synonym)** is filled; ≠ needs **Relation (antonym)**, the family row **Relation (family)** |

You learn the word *resilient*:

1. **Set it up once.** In *Tools → Omnia* → **Samples**, select **AnkiVocabulary** and press
   **Install**. Then set Omnia's graders:
   - **Typing Accuracy:** on. It grades mean2word from how much of the word you typed right.
   - **Memory Stages:** on. Install adds AnkiVocabulary to it, with **Answer field** at **(none)**:
     the cards ask their own questions; Memory Stages tells them how.
   - **Auto Flip:** *Auto* for word2mean, *Semi-auto* for mean2word and wordweb, **Answer shown
     for** 1 second or more.
   - **Overdue Guard:** on. **Grading Status:** **Show the label**, to see who graded a card.
   - **Voice Answer:** not as a grader. On mean2word it can type what you say into the box.

   ![The AnkiVocabulary pane in Samples, with Install](images/01-install.png)
2. **Add the word.** In Anki's Add window, choose **AnkiVocabulary**, fill in only **Word** and
   press **✨** (Ctrl+Shift+G). Check **Word (pattern)**: Example 1 is written from it.

   ![Anki's Add window: an AnkiVocabulary note with only Word filled in, and ✨](images/02-add-word.png)
3. **word2mean: hear it, recall the meaning.** The front shows *resilient* and plays it. Recall its
   meaning; Auto Flip turns the card over. Read the yellow block on the back.
   [Memory Stages](../../guidance/memory-stages/README.md) moves it as you learn: the **Definition**
   at first; **Example 1** from **Usage stage: stability at least** (4 days by default)<!-- setting: word_mastery.usage_stability_days -->
   and **Usage stage: recall at least** (0.80 by default)<!-- setting: word_mastery.usage_retrievability -->; **Example 2** from
   **Transfer stage: stability at least** (21 days by default)<!-- setting: word_mastery.transfer_stability_days --> and
   **Transfer stage: recall at least** (0.85 by default)<!-- setting: word_mastery.transfer_retrievability -->. Nothing measures
   this card: Auto Flip's Good, or your button, is its grade.

   ![word2mean's back: the definition in the yellow block](images/03-word2mean.png)
4. **mean2word, while weak: pick the word.** The front shows the definition, then the Vietnamese
   meaning. A new card, or one under **Cued question from recall** (0.75 by default)<!-- setting: word_mastery.cued_from -->,
   adds four words: click one and it is typed into the box for you, and the card turns over.

   ![mean2word for a weak word: four choices under the box](images/04-mean2word-choice.png)
5. **mean2word, once it holds: type it.** Above that recall the choices are gone. Type the word,
   press Enter. **Typing Accuracy** grades the share of letters right: Good from **Pass mark** (70% by default)<!-- setting: typed_accuracy.threshold -->,
   Hard below. *resilent* has 8 of 9 letters: 89%, Good. This card says how well you know the word.

   ![mean2word's back: resil-ent against resilient, Good by Typing Accuracy](images/05-mean2word.png)
6. **mean2word, well known: the word in a sentence.** At the transfer stage (step 3), Example 1
   replaces the definition, with the word hidden: *more r_ _ _ _ _ _ _t to change*.

   ![mean2word well known: Example 1 with the word hidden, and the box](images/06-mean2word-transfer.png)
7. **wordweb, while weak: pick each word.** It stays [suspended](../../guidance/glossary/README.md#suspended)
   until mean2word reaches **Unlock relations: word stability at least** (21 days by default)<!-- setting: word_mastery.unlock_stability_days -->
   and **Unlock relations: word recall at least** (0.85 by default)<!-- setting: word_mastery.unlock_retrievability -->, then comes with your
   next new cards, **Words unlocked per day** (10 by default)<!-- setting: word_mastery.daily_unlock_cap -->. Each blank gives four
   options: click or press 1 to 4. The finished quiz grades the card and turns it over.

   ![wordweb as a choice: the synonym, the antonym and the word family](images/07-wordweb.png)
8. **wordweb, once it holds: recall from a hint.** Once its own recall passes the mark of step 4,
   each blank shows its first letter. Recall the word silently; click a blank to see it. Nothing
   is measured: turn the card over and grade yourself.

   ![wordweb as a hint: t____, f______ and r__________](images/08-wordweb-cued.png)
9. **wordweb, well known: type each word.** From **Free recall from recall** (0.90 by default)<!-- setting: word_mastery.produce_from -->,
   each blank is a box. Type the word, press Enter, then the next. The finished quiz grades it.

   ![wordweb as boxes: t…, f… and a noun to type](images/09-wordweb-produce.png)

### One word over the weeks

| When (Good each time) | word2mean | mean2word | wordweb |
|---|---|---|---|
| Day 1, new | Definition | four words | locked |
| First reviews | Definition | type it | locked |
| About day 10 (usage stage) | Example 1 | type it | opens right after the review that unlocks it (step 7) |
| About day 30 (transfer stage) | Example 2 | Example 1, word hidden | four options while new, then hints, then boxes |
| After a long break (a weak recall) | Definition | four words | held back each day mean2word is under **Hold relations back below recall** (0.80 by default)<!-- setting: word_mastery.hold_below --> |

The days follow your answers. An Again puts that card back on the first row until it is relearned.

## Watch out

- **mean2word without Typing Accuracy:** a wrong word is graded Good, and wordweb may open
  before you know the word.
- **Auto Flip:** its **Mode** is one setting for every deck. Switch it as you change decks, or keep
  *Auto* and give the mean2word and wordweb decks longer delays (deck gear →
  **Omnia: Auto-Flip…**). In *Auto* with a short delay, wordweb flips before you finish.
- **Answer shown for at 0 on mean2word:** Auto Flip grades before Typing Accuracy has measured.
- **wordweb's grade** is a [quiz score](../../guidance/memory-stages/terms.md#quiz-score): all right is
  Good, or Hard after **Slow answer after** (60 s by default)<!-- setting: word_mastery.slow_answer_ms -->. Some right is Hard, none is Again. A hint round, or an
  unfinished quiz, is graded by your button.
- **Who decides:** your button, or Auto Flip's Good, starts the grade. A
  [measured grade](../../guidance/glossary/README.md#measured-grade) replaces it: Typing Accuracy's
  on mean2word, the quiz's on wordweb. Overdue Guard comes last.
- **Overdue Guard:** a card late by **And at least** (2 days by default)<!-- setting: overdue_guard.min_days --> and by
  **Late by at least** (0.8 of its interval by default)<!-- setting: overdue_guard.ratio --> gets Hard instead of an unmeasured
  Hard, Good or Easy, or a measured one under **Trust a measured grade from** (100% by default)<!-- setting: overdue_guard.trust_measured_from -->.
  Hard then waits at most **Late Hard waits at most** (1.2× by default)<!-- setting: overdue_guard.hard_cap_factor --> its old
  interval. Again only with **Again when Hard would wait over** switched on.
- **Deck options:** FSRS on, desired retention about 0.90. 10 to 20 new words a day: each one
  becomes three cards.

## When something looks wrong

| You see | What to do |
|---|---|
| A wrong word was graded Good on mean2word | Typing Accuracy is off, or **Answer shown for** is 0. |
| The grade is not the button you pressed | A measured grade replaced it. To grade typed cards yourself, set Typing Accuracy's bands (**Good band**…) to *No*. |
| wordweb got a plain Good, though you made mistakes | The card flipped before the quiz was finished. Use *Semi-auto*, or press Enter once to stop the countdown. |
| After a break, word2mean cards are recorded as Again | That is Overdue Guard on long intervals. With FSRS, set **Again when Hard would wait over** to *Never*. |
| A card keeps asking with choices | Its recall is below **Cued question from recall** (0.75 by default)<!-- setting: word_mastery.cued_from -->, or you answered it Again today. |
| wordweb never shows up | Memory Stages is off or AnkiVocabulary is not in its note types, mean2word has not reached **Unlock relations: word stability at least** (21 days by default)<!-- setting: word_mastery.unlock_stability_days --> and **Unlock relations: word recall at least** (0.85 by default)<!-- setting: word_mastery.unlock_retrievability --> yet, or **Relation (synonym)** is empty. |
| A rotated synonym is silent | Smart Notes has not made **Synonyms (audio)** for this note yet. |
| A number key on the question side did nothing | Keys 1 to 4 grade nothing before the card flips. |
| Samples says **Tools missing on this computer** | The note type came by sync, and tools do not sync. Press **Install tools**. |

## Where

- *Tools → Omnia* → **Samples** → **AnkiVocabulary**: install, update, **Install tools**.
- *Tools → Omnia* → **Memory Stages**: the note type's card roles and its thresholds.
- *Tools → Omnia* → **Smart Notes**: the rules that fill each field.
- The deck list → a deck's gear → **Omnia: Auto-Flip…**: one deck's delays.
