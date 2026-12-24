# AnkiVocabulary study guide

## How to use

Learn an English word's meaning, spelling and neighbours. You type the word; **Smart Notes**
fills every other [field](../../guidance/glossary/README.md#field) of the
[note](../../guidance/glossary/README.md#note). To practise speaking: the **Interview Speaking** sample.

One note makes up to three [cards](../../guidance/glossary/README.md#card):

| Card | What it asks | What you do | Needs fields |
|---|---|---|---|
| **word2mean** | the word, read aloud: what does it mean? | recall the meaning, let it turn over | **Word** (every note); the back shows **Definition**, **Example 1**, **Example 2**, **Synonyms** and **Antonyms** (3 to 5 words each, closest first), and **Etymology** when it is filled |
| **mean2word** | the meaning: which word? | click one of four words, or type it | **Word** (every note); the front shows **Definition (cloze)** with **Meaning (vi)** below it; the four words come from **Word (quiz)** |
| **wordweb** | its synonym ≈, antonym ≠ and word family | fill each blank | made only when **Synonyms** is filled; ≠ needs **Antonyms**, the family row **Relation (family)** |

On word2mean's and mean2word's backs, **Synonyms** face **Antonyms** at the top, **Word (family)** is a
table under Example 1, **Phrasal Verb** one bottom right, the **Note** under it (empty: 📝 Note). The ≈ / ≠
word changes each review: closer words more often, one shown often a little less; a new card shows the closest.
🔊 beside a listed word says it; Omnia makes a missing sound once, with your default voice, and keeps it.

You learn the word *resilient*:

1. **Set it up once.** In *Tools → Omnia* → **Samples**, select **AnkiVocabulary** and press
   **Install**. Then set Omnia's graders:
   - **Answer Grading:** on. It grades mean2word from how much of the word you typed right, or
     from your click on a choice, and wordweb's quiz.
   - **Memory Stages:** on. Install sets AnkiVocabulary up in it: mean2word asks for **Word**,
     word2mean's back sometimes plays an example once you know the word, and each card opens after
     the one before.
   - **Auto Flip:** *Auto* for word2mean, *Semi-auto: move on only* for mean2word and wordweb, **Answer shown
     for** 1 second or more.
   - **Overdue Guard:** on. **Grading Status:** **Show the label**, to see who graded a card.
   - **Voice Answer:** optional. Install sets mean2word up for it, with **Key phrases field** Word
     and **Reduce words to their stem** off: say the word, and only the word itself counts. It
     sets word2mean up too, with **Say a word to move on**: its back moves on when you say “done”
     or any word of **Synonyms** or **Antonyms**, and its front records only when you press 🎤.
     With its **Grade spoken answers** on, Grading Status › **Grading order** decides whether Answer
     Grading (spelling) or Voice Answer (the word you said) grades it.

   ![The AnkiVocabulary pane in Samples, with Install](images/01-install.png)
2. **Add the word.** In Anki's Add window, choose **AnkiVocabulary**, fill in only **Word** and
   press **✨** (Ctrl+Shift+G). Check **Word (pattern)**: Example 1 is written from it.

   ![Anki's Add window: an AnkiVocabulary note with only Word filled in, and ✨](images/02-add-word.png)
3. **word2mean: hear it, recall the meaning.** The front shows *resilient* and plays it. Recall its
   meaning; Auto Flip turns the card over. The back plays the **Definition**. Once you know the
   word well enough to type it (from 7 days' stability and 85% recall),
   [Memory Stages](../../guidance/memory-stages/README.md) has it play **Example 1** or
   **Example 2** instead, one at random, about 7 times in 10 (**Swap share**). Nothing measures
   this card: Auto Flip's Good, or your button, is its grade.

   ![word2mean's back: the definition, its audio buttons and the examples](images/03-word2mean.png)
4. **mean2word, while weak: pick the word.** It opens once word2mean is secure (21 days and
   85%), at most **Notes unlocked per day** (10 by default) a day. The front shows the definition with the Vietnamese
   meaning below it, and reads the definition, then the meaning; while the card is new or shaky, four words from **Word (quiz)** show under it and the
   box is hidden. Click one: Answer Grading grades it, right is Good (Hard if slower than 10
   seconds), wrong is Again, and the card turns over.

   ![mean2word as a choice: the definition with its Vietnamese below it, four words, the typing box hidden](images/04-mean2word-choice.png)
5. **mean2word, a few reviews later: fill in the hint.** The word shows with letters hidden in a
   style Memory Stages picks each time, such as `r e _ i _ _ e _ t`. Type the whole word.
   **Answer Grading** grades the share of letters right, less the hint's **Help deduction** (5% for
   fill blanks).

   ![mean2word as a cue: the definition with its Vietnamese below it, the hint below the typing box](images/05-mean2word-cue.png)
6. **mean2word, once it holds: type it.** From 7 days' stability and 85% recall, no hint. Type the word, press
   Enter: Good from **Pass mark** (70% by default)<!-- setting: answer_grading.threshold -->, Hard below. *resilent* has 8 of 9 letters: 89%, Good.

   ![mean2word's back: resil-ent against resilient, Good by Answer Grading](images/06-mean2word.png)
7. **mean2word, from the example.** About 7 times in 10 the type form asks from **Example 1** with
   the word hidden: *Children are often more r_ _ _ _ _ _ _t to change than adults.* The **Definition**
   button plays Example 1 then.

   ![mean2word from Example 1, the word hidden, the Vietnamese below it, and the box](images/07-mean2word-swap.png)
8. **wordweb: recall from a hint.** It stays [suspended](../../guidance/glossary/README.md#suspended)
   until mean2word is secure. The front plays the definition; each blank shows its first letter
   and the Vietnamese gloss. Recall the word silently (click a blank to see it), then grade yourself.

   ![wordweb as a hint: t____, f______ and r__________](images/08-wordweb-cued.png)
9. **Locked cards wait.** In the Browser, a note's mean2word and wordweb stay suspended until the
   card before them is secure.

   ![The Browser: mean2word and wordweb suspended for a new word](images/09-wordweb-locked.png)

### One word over the weeks

| When (Good each time) | word2mean | mean2word | wordweb |
|---|---|---|---|
| Day 1, new | Definition | locked | locked |
| About day 30 (word2mean secure) | often Example 1 or 2 | opens: four words | locked |
| A few reviews later | often Example 1 or 2 | a hint, then type it | locked |
| About two months on (mean2word secure) | often Example 1 or 2 | type it, often from Example 1 | opens: hints |
| After a long break (a weak recall) | Definition | four words | held back each day mean2word is under **Hold back below** (0.80 by default)<!-- setting: memory_stage.hold_below --> |

The days follow your answers. An Again puts that card back on the first row until it is relearned.

## Watch out

- **mean2word without Answer Grading:** neither a typed word nor a click is measured, so your
  button decides.
- **Auto Flip:** its **How cards are flipped** is one setting for every deck. Switch it as you change decks, or keep
  *Auto* and give the mean2word and wordweb decks longer delays (deck gear →
  **Omnia: Auto-Flip…**). In *Auto* with a short delay, wordweb flips before you finish.
- **Answer shown for at 0 on mean2word:** Auto Flip grades before Answer Grading has measured.
- **wordweb's grade:** it asks as a hint, so your button (or Auto Flip's Good) grades it. A
  template's own finished quiz is graded by Answer Grading's **Choice** section: the share right,
  80 % or more Good, from 50 % Hard, less Again; slower than **Slower than** (10 s a question by
  default)<!-- setting: answer_grading.choice_slow_seconds --> loses the **Deduction for a slow answer**.
- **Who decides:** your button, or Auto Flip's Good, starts the grade. Answer Grading's
  [measured grade](../../guidance/glossary/README.md#measured-grade) replaces it, from your click on
  a choice or what you typed on mean2word. Overdue Guard comes last.
- **Overdue Guard:** a card late by **And at least** (2 days by default)<!-- setting: overdue_guard.min_days --> and by
  **Late by at least** (0.8 of its interval by default)<!-- setting: overdue_guard.ratio --> gets Hard instead of an unmeasured
  Hard, Good or Easy, or a measured one from an answer not ticked under **Trusted answers** (a
  click on a choice or a quiz, by default)<!-- setting: overdue_guard.trust_choice -->.
  Hard then waits at most **Late Hard waits at most** (1.2× by default)<!-- setting: overdue_guard.hard_cap_factor --> its old
  interval. Again only with **Again when Hard would wait over** switched on.
- **Sound:** the cards play their own sound in every Anki app, with or without Omnia; **R** plays
  the side again. An app that blocks sound until a tap (often AnkiMobile and AnkiWeb on the first
  card) outlines the first ▶: tap anywhere. An audio field looks empty in the editor; the sound is
  still in it. After 5 quiet seconds a short silence plays first, so Bluetooth headphones wake up.
- **Turn a sound on or off:** on word2mean's back, **Definition**, **E.g1**, **E.g2**, **Pattern**,
  **≈**, **≠** and **VI** are switches: filled = the autoplay reads it, outlined = it is skipped
  (even when Memory Stages picks that example). Switching one on plays it once.
- **Pauses and the chip draw:** the ⓘ after a ≈ / ≠ word shows each word's chance. To change them,
  edit the Settings block at the top of the card's script (**Manage Note Types → Cards**); a Sample
  Library Update replaces your edits.
- **Deck options:** FSRS on, desired retention about 0.90; 10 to 20 new words a day (three cards each).

## When something looks wrong

| You see | What to do |
|---|---|
| A wrong word was graded Good on mean2word | Answer Grading is off, or **Answer shown for** is 0. |
| The grade is not the button you pressed | A measured grade replaced it. To grade typed cards yourself, set Answer Grading's bands (**Good band**…) to *No*. |
| wordweb got a plain Good, though you made mistakes | Its hints are not scored: your button grades it, and Auto Flip's Good lands if you do not press one. Use *Semi-auto: flip only* (the answer side then waits for your press), press Hard or Again yourself, or answer it by voice with [Wordweb by voice](../../guidance/wordweb-by-voice/README.md): it needs Voice Answer on, the wordweb card switched off in Voice Answer › **Note types / cards** (its **On/Off** icon; Install leaves it off), and **Relation (family cloze audio)** generated with Smart Notes for the word family's sentence. |
| After a break, word2mean cards are recorded as Again | That is Overdue Guard on long intervals. With FSRS, set **Again when Hard would wait over** to *Never*. |
| A card keeps asking with choices | Its recall is below **Choice when recall is below** (0.70 by default), or you answered it Again today. |
| mean2word or wordweb never shows up | Memory Stages is off or AnkiVocabulary is not in its note types; the card before it is not secure yet (21 days' stability and 0.85 recall by default); the day's **Notes unlocked per day** are spent; or, for wordweb, **Synonyms** is empty. |
| A word has no ≠ antonym, or a list has only 1 or 2 words | Only those fit this sense: a list holds 3 to 5 words when that many truly fit, and stays empty when none does (most concrete nouns have no opposite). |
| A card, or a rotated synonym, is silent | Smart Notes has not made that audio field (**Synonyms (audio)** for a rotated synonym) yet; or the deck's *Don't play audio automatically* is on: press ▶ or **R**. For the 🔊 beside a word: check the default voice in *Tools → Omnia* → the ⚙ by **AI**, and your connection; on a phone, press it once in Anki on your computer, then sync. |
| A number key on the question side did nothing | Keys 1 to 4 grade nothing before the card flips. |
| Samples says **Tools missing on this computer** | The note type came by sync, and tools do not sync. Press **Install tools**. |

## Where

- *Tools → Omnia* → **Samples** → **AnkiVocabulary**: install, update, **Install tools**.
- *Tools → Omnia* → **Memory Stages**: the note type's thresholds and each card's setup.
- *Tools → Omnia* → **Smart Notes**: the rules that fill each field.
- The deck list → a deck's gear → **Omnia: Auto-Flip…**: one deck's delays.
- **💬** in Anki's bottom bar while reviewing: **Compare synonyms**, **Compare antonyms**, **When
  natives use it** or **Quiz me**, asked about the word on the card. They need a text model; change
  them in the [Assistant](../../guidance/assistant/README.md) under **Quick asks**.
