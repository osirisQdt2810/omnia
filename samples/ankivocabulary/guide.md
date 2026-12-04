# AnkiVocabulary study guide

## What it's for

This sample teaches English words well enough to understand them, use them and link them to
other words. You add a word; Smart Notes writes the rest of the note (definition, examples,
Vietnamese meaning, audio, a picture). For speaking practice, use the **Interview Speaking**
sample.

## How it works

One note is one word, and it makes three cards, meant to be met in this order:

| Card | Trains | You… |
|---|---|---|
| **word2mean** | understanding | hear and read the word, then recall its meaning |
| **mean2word** | producing | type the word from its meaning: the honest test |
| **wordweb** | connecting | recall a synonym, an antonym and a word-family form |

- **Memory Stages** follows how well you know each card. On mean2word and wordweb a weak card
  is a multiple choice, a medium one gives a hint, a strong one makes you type; on word2mean the
  focus moves from the definition to the examples. It also opens wordweb once you know the word.
- **mean2word judges the whole word.** You type it, so its grade cannot be bluffed.
- **Auto Flip** plays word2mean hands-free, and **Typing Accuracy** grades what you type on
  mean2word.

## How to study

1. **Once:** install the sample (Reference → Install and update), then set up grading as listed
   in Grading.
2. **Add a word** with an Omnia clipper, or add a note with only **Word** filled in. Smart Notes
   fills the rest. Check **Word (pattern)** first: Example 1 is written from it, and the
   picture from Example 1.
3. **Every day, reviews first, then new cards.** When reviews pile up, lower new cards per day
   rather than skip days.
4. **New words start on word2mean.** Listen, read the block outlined in yellow, let it flip.
5. **The same or the next day, mean2word.** Type the word, then flip.
6. **wordweb comes later by itself.** Nothing to schedule: it unlocks when mean2word is solid.

**On each card:**

- **word2mean:** say the meaning to yourself, then let the card flip and read the yellow block.
- **mean2word:** type the word; while it is weak, click one of four choices instead.
- **wordweb:** give ≈, ≠ and the family form, by clicking, from a hint, or by typing each one.

## Grading

Set Omnia's grading features up once for this note type:

| Feature | Setting | Why |
|---|---|---|
| **Typing Accuracy** | on | it grades mean2word from how much of the word you typed right |
| **Memory Stages** | on, AnkiVocabulary ticked; its answer overlay off (*Answer field*: **(none)**) | it picks each card's format, opens wordweb and grades wordweb's quizzes; the cards draw their own questions |
| **Auto Flip** | Auto for word2mean; Semi-auto for mean2word and wordweb; answer delay 1 second or more | word2mean is hands-free; the others need time for you to answer |
| **Overdue Guard** | on | it lowers a late card's grade only when nothing measured the answer |
| **Voice Answer** | not as a grader | these notes have no key phrases; on mean2word it can type what you say into the box |
| **Grading Status** | label shown | in Anki's bottom bar, after Edit: which feature will grade the card, and which one did |

Auto Flip's mode is one setting for every deck: switch it as you change decks, or keep Auto and
give the mean2word and wordweb decks longer delays (the deck's gear → **Omnia: Auto-Flip…**).

**Who decides.** The grade starts as your button, or Auto Flip's Good. A measured grade replaces
it, Again and Easy included: Typing Accuracy's on mean2word, the quiz score on wordweb. Overdue
Guard comes last and lowers only a grade nothing measured.

**Avoid:**

- **mean2word without Typing Accuracy:** a wrong word is graded Good, and wordweb may open
  before you know the word.
- **wordweb in Auto mode with a short question delay:** the card flips before you finish, and
  an unfinished quiz reports nothing.
- **An answer delay of 0 on mean2word:** Auto Flip grades before Typing Accuracy has measured.

## Reference

### Terms

- **S, stability (days):** roughly, how many days until your chance of recalling the card drops
  to 90%. It grows when you recall the card and shrinks when you forget it; time away does not
  lower it. FSRS keeps one S per card.
- **R, retrievability (0 to 1):** your chance of recalling the card right now. Near 1 just after
  a review, it falls day by day along your own forgetting curve, more slowly when S is high. A
  long break lowers R without changing S.
- **Format:** how a card asks: **choice** (pick one of four), **cued** (a hint, then recall
  silently) or **produce** (type it yourself).
- **Stage:** what word2mean's yellow-outlined **focus block** shows, and what mean2word's front
  asks from: **meaning**, **usage** or **transfer**.
- **Yardstick:** the card whose grades judge the whole word: mean2word. Until mean2word has been
  reviewed once, word2mean stands in.
- **Measured grade:** a grade set from what you did (your typing, a quiz score), not from a
  button.
- **≈ / ≠ line:** a synonym and an antonym with their Vietnamese gloss, under the word.

### The cards

| Card | Front | Back |
|---|---|---|
| **word2mean** | the word, read aloud, with its IPA, part of speech and picture | everything about the word; the focus block is read aloud |
| **mean2word** | Meaning (vi) and the definition with the word blanked out (Example 1 with the word hidden, once the word is strong), read aloud | the word and its usage pattern, read aloud, and the same back as word2mean |
| **wordweb** | ≈ the closest synonym, ≠ the most opposite antonym, a word-family form used in a sentence | the synonym table at the top, facing the antonyms; your note under Example 1 |

- **Several right answers on wordweb:** a blank that says *select all that fit* counts as right
  only if you tick every right word and none of the others; then press **✓ check**. When you
  finish, the card shows your score, reports it to Omnia and flips by itself.
- **Synonyms and antonyms rotate.** Each day the ≈ and ≠ words are picked from the note's lists:
  one word from last time, by chance up to two more you met earlier, and a 55 % chance of a new
  one, at most four in all; closer words come up a little more often. On wordweb these are the
  words that count as right.
- **Buttons on the back:** **Audio**, **Definition**, **E.g1** and **E.g2** play that clip
  again. **VI**, **Pattern** and **≈≠** (word2mean) are toggles: while on, the back also reads the
  Vietnamese meaning, the usage pattern, or the ≈ and ≠ words, until Anki closes. **📝 Note** is
  your own note (editing it during review needs the "Edit Field During Review" add-on).

### Fields

- **Word** is the first field: Anki checks duplicates on it, and it is all you need to fill in.
- **Definition**, **Meaning (vi)**, **Example 1**, **Example 2**, **Word (pattern)**, **Word
  (family)**, **Synonyms**, **Antonyms**, **Note**, **Image** and the rest are written by Smart
  Notes. **Word (quiz)** holds the choices for mean2word and wordweb.
- **Relations are fields of the same note:** *Synonyms* and *Antonyms* hold the lists;
  *Relation (synonym)*, *Relation (antonym)* and *Relation (family)* hold the pair saved for this
  word, each with its Vietnamese gloss and audio.
- **Audio sits next to the text it speaks:** *Word (audio)*, *Definition (audio)*, *Example 1
  (audio)* and so on. A rotated synonym or antonym plays from one shared file per word, made by
  Smart Notes' rule for **Synonyms (audio)** (its *relation-audio-pack* tool).

### How Omnia measures memory

The format follows the R of the card on screen. New cards and cards still being learned always
get **choice**.

| R right now | Memory | Format |
|---|---|---|
| below 0.75 | weak | **choice** |
| 0.75 to 0.90 | medium | **cued** |
| 0.90 or more | strong | **produce** |

The stage is earned by S and R together:

| Stage | Needs | word2mean focus | mean2word front |
|---|---|---|---|
| **meaning** | (the start) | the definition | the definition, word blanked out |
| **usage** | S of 4 days or more **and** R of 0.80 or more | Example 1, which uses the word's pattern | the definition, word blanked out |
| **transfer** | S of 21 days or more **and** R of 0.85 or more | Example 2, a new context | Example 1 with the word hidden |

- To move **up** a stage, R has to clear the bar by **0.03**; to move **down**, it has to fall
  0.03 below it, so a card at a threshold does not flip back and forth.
- A card you answered Again today counts as **meaning** and gets **choice** until tomorrow, or
  until you recall it in a review.
- **wordweb unlocks** once mean2word has S of 21 days or more and R of 0.85 or more. At most
  **10 new words unlock per day**, the strongest first. After that, wordweb is **held back for
  the day** when mean2word's R falls below 0.80 or you just failed mean2word; nothing is
  rescheduled.

**Worked example.** A word whose mean2word card has **S = 30 days**:

| When | R | Format | Stage | wordweb |
|---|---|---|---|---|
| reviewed yesterday | about 0.99 | produce | transfer | open |
| 2 months away | about 0.85 | cued | transfer if it showed transfer last time, otherwise usage | still open |
| 6 months away | about 0.74 | choice | meaning | held back for the day |

S stays 30 days in all three rows: the break changed only R. These values assume a fairly flat
forgetting curve (an FSRS decay of about 0.15). On a steeper one (decay 0.5, the older FSRS
default, also assumed for a card with no decay value) R is about 0.82 after two months and 0.64
after six. After a long break nothing breaks: cards step back to easier formats, then climb
again as you review.

**Every number is a starting value.** Change them in Memory Stages' settings, which also hold
this note type's card roles (word2mean and mean2word are core cards, mean2word is the yardstick,
wordweb is the relation card). Study with the defaults for a few weeks first. If transfer feels
too hard, raise its stability (say from 21 to 30 days); if words you know well keep getting
choices, lower the cued threshold.

### How your answers are graded

Several features can set the grade, in a fixed order; a later one replaces the grade before it,
except Overdue Guard, which only lowers a grade nothing measured.

| Step | Who | On AnkiVocabulary | What it does |
|---|---|---|---|
| 0 | **Your button**, or **Auto Flip** | every card | the starting grade: your button, or Good when Auto Flip's answer countdown runs out |
| 1 | **Typing Accuracy** | mean2word | replaces it with a grade from how much of the word you typed right |
| 2 | **Voice Answer** | none: on mean2word it types what you say into the box | on other note types, grades from the key phrases you said, when its coverage grading is on |
| 3 | **Memory Stages** | wordweb's choice and typing rounds | replaces it with the quiz score |
| 4 | **Overdue Guard** | a late card whose grade nothing measured | lowers Hard, Good or Easy to Hard, or to Again; never raises a grade |

- **word2mean:** your button, or Auto Flip's Good. To grade it yourself, press Enter once while
  the ring is counting, then your button.
- **mean2word (Typing Accuracy):** right letters divided by all the letters (right, wrong and
  missing). With its defaults, 70 % or more is **Good**; less, or nothing typed, is **Hard**;
  there is no Again or Easy band until you open one. *resilent* for *resilient* is 8 of 9, 89 %:
  Good; *resil* is 5 of 9: Hard. A click in the choice round types the word into the box, so it
  is graded like typing.
- **wordweb (Memory Stages):** after a finished choice or typing round, all right is Good, or
  Hard if it took over 60 seconds (counted from when the card appeared, audio included); some
  right is Hard; none is Again. A cued round, or a quiz not finished before the card flipped, is
  graded by your button or Auto Flip's Good. The typing round checks its own boxes, word for word
  (capitals and extra spaces do not matter).
- **Overdue Guard:** a card is overdue when it is at least **2 days** late and the delay is at
  least **0.8** of its interval. Its Hard, Good or Easy then becomes Hard, or Again when even
  Hard would schedule it more than **7 days** away. A 30-day card answered 30 days late with Good
  becomes Again; a 10-day card 7 days late is not overdue (0.7).

The numbers are each feature's defaults: change them in Typing Accuracy's settings, Memory
Stages' **Slow answer after**, and Overdue Guard's *Late by at least*, *And at least* and *Again
when Hard would wait over*.

### Deck options

- **FSRS on**, desired retention about **0.90**: the formats follow FSRS stability and recall.
- **New cards per day: 10 to 20.** Each new word becomes three cards over the following weeks.
- **One subdeck per card**, such as *English::word2mean*, *English::mean2word* and
  *English::wordweb*, so each can have its own Auto Flip delays. For word2mean, about 3 seconds
  on each side with **Wait for the card's audio** on.

### When something looks wrong

- **A wrong word was graded Good on mean2word.** Typing Accuracy is off, or the answer delay is
  0.
- **The grade is not the button I pressed.** A measured grade replaces your press: Easy after a
  perfect answer is recorded as Good. To grade typed cards yourself, set that Typing Accuracy
  band to No.
- **wordweb got a plain Good though I made mistakes.** The card flipped before the quiz was
  finished: use Semi-auto or a longer question delay, or press Enter once to stop the countdown.
- **After a break, word2mean cards are recorded as Again.** That is Overdue Guard on long
  intervals. With FSRS, consider setting *Again when Hard would wait over* to *Never*.
- **A card keeps asking with choices.** Its R is below 0.75, or you answered it Again today (an
  Again you undid still counts for the day).
- **wordweb never shows up.** Memory Stages is off or AnkiVocabulary is not ticked in it, or
  mean2word has not reached S of 21 days and R of 0.85 yet. Without Memory Stages, wordweb
  arrives as an ordinary new card in its cued round only.
- **A rotated synonym is silent.** Smart Notes' rule for **Synonyms (audio)** has not run for
  this note yet; the saved relation words keep their own audio.
- **A number key on the question side did nothing.** 1 to 4 before the card flips grade
  nothing; a reported score stays for the real answer.
- **A score from Card Layout or the Previewer was ignored.** Only the card on screen in the
  reviewer is graded, and a score that arrives after you moved on is not given to the next card.

### Install and update

*Tools → Omnia* → **Samples**, select **AnkiVocabulary** and press **Install**. It creates the
note type (its fields, three card templates and styling), its Smart Notes rules and tools, and
its card roles in Memory Stages. Installing never deletes a field, a card type or a note.

- **Update available:** press **Update** to bring the card templates, styling and Smart Notes
  rules to this version; your fields and notes are kept.
- **In your collection:** a note type of this name already has every field and card type.
  Press **Update**, or **Mark as installed** to record it without changing anything.
- **Tools missing on this computer:** the note type arrived by sync, but tools are files and do
  not sync. Press **Install tools**.
