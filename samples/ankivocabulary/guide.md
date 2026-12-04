# How to study with AnkiVocabulary

Every word you add becomes **three cards**. Each one trains a different skill, and they are
meant to be met in order: first understand the word, then produce it, then connect it to
other words.

> **Needs Memory Stages.** Everything below that follows your memory (the moving focus block,
> the choice / cued / typed formats, wordweb unlocking on its own) needs the **Memory Stages**
> feature: switch it on in *Tools → Omnia* and tick **AnkiVocabulary** in its settings.
> Without it, word2mean moves its focus by the card's interval, the other cards keep their
> plain format, and wordweb cards arrive as ordinary new cards.

| Card | Skill | You… | Best reviewed with |
|---|---|---|---|
| **word2mean** | Receptive | hear and read the word, then check its meaning | Auto Flip (hands-free) |
| **mean2word** | Productive (the honest test) | type the word from its meaning | Typing, Auto Flip semi-auto |
| **wordweb** | Connections | recall a synonym, an antonym and a word-family form | Auto Flip |

## Grading tips

Set Omnia's grading features up once for this note type. The short version is here; *Which
graders to turn on for this note type* has the detail, card by card.

- **Typing Accuracy: on.** It grades mean2word from how much of the word you typed was right, and
  mean2word is the yardstick for the whole word. Without it, your button or Auto Flip's Good
  grades mean2word, whatever you typed.
- **Memory Stages: on, with AnkiVocabulary ticked in its settings.** It picks each card's format,
  opens wordweb once mean2word shows the word is solid, and grades wordweb's choice and typing
  rounds from their score. Leave its answer overlay off for this note type (its *Answer field* at
  **(none)**): the cards draw their own questions.
- **Auto Flip: Auto for word2mean, Semi-auto for mean2word and wordweb.** The mode is one setting
  for every deck: switch to Semi-auto while you study mean2word and wordweb, or keep Auto and give
  those decks longer delays (the deck's gear → **Omnia: Auto-Flip…**). Keep the answer delay at 1
  second or more.
- **Overdue Guard: on.** It lowers a late card's grade only when nothing measured the answer:
  word2mean, and wordweb's cued rounds or unfinished quizzes.
- **Voice Answer: not as a grader.** These notes list no key phrases, so it grades nothing here.
  On mean2word it can type what you say into the box, and Typing Accuracy grades that.
- **Grading Status: label shown.** By default it sits in Anki's bottom bar, after Edit. It says
  which feature will grade the card and, on the back, which one did.

### Who decides the grade

The grade starts as your button, or Auto Flip's Good. A measured grade replaces it, Again and Easy
included: Typing Accuracy's on mean2word, the quiz score on wordweb. Overdue Guard comes last and
lowers only a grade nothing measured. The full order is in *Who decides, in order*.

### Traps to avoid

- **mean2word without Typing Accuracy.** With Auto Flip, a wrong word is then graded Good, the
  word looks stronger than it is, and its wordweb card may open before you know the word.
- **wordweb in Auto mode with a short question delay.** The card flips before you finish the quiz;
  an unfinished quiz reports nothing, and the card gets a plain Good.
- **An answer delay of 0 on mean2word.** Auto Flip grades before Typing Accuracy has measured the
  answer, and the card gets a plain Good.

## How a note is organized

**One note is one word.** Anki makes three cards from it, one per card template: word2mean,
mean2word and wordweb. The three cards read the same fields, so a field you fix once is fixed on
all three.

| Card | Its front uses | Its back uses |
|---|---|---|
| **word2mean** | Word, with its IPA, part of speech, audio and picture | the whole word: Definition, Example 1 and Example 2 with their Vietnamese, Meaning (vi), Word (pattern), Word (family), the synonyms and antonyms, Note |
| **mean2word** | Meaning (vi), the definition with the word blanked out (or Example 1 with the word hidden, once the word is strong), the picture, and Word (quiz) for the choices | the same whole-word back as word2mean |
| **wordweb** | Word, the relation fields, the Synonyms and Antonyms lists, and Word (quiz) | the whole-word back, with the synonym table on top |

- **Relations are fields of the same note, not notes of their own.** *Synonyms* and *Antonyms*
  hold the lists; *Relation (synonym)*, *Relation (antonym)* and *Relation (family)* hold the
  pair saved for this word, each with its Vietnamese gloss and audio. The ≈ and ≠ words you see
  are picked from the lists and rotate from day to day (see *Synonyms and antonyms that rotate*).
- **Audio sits next to the text it speaks:** *Word (audio)*, *Definition (audio)*, *Example 1
  (audio)* and so on, made by Smart Notes. The rotating synonyms and antonyms use one shared file
  per word, reused by every note that lists that word.

**Example: the note for "resilient".**

- **word2mean** plays *resilient*; you think "kiên cường, mau hồi phục", and the back shows the
  definition, then (as the word grows stronger) Example 1, then Example 2.
- **mean2word** shows "kiên cường, mau hồi phục" and the definition with the word blanked out; you
  type *resilient*.
- **wordweb** asks for a synonym (*tough*), an antonym (*fragile*) and a family form used in a
  sentence (*resilience*).

## The three cards

### word2mean: understand it

- The front plays the word. Say what it means to yourself, then let the card flip.
- The back shows everything about the word. **The block outlined in yellow is this showing's
  focus** and is the one read aloud. It moves forward as your memory of the word grows:
  **Definition** first, then **Example 1** (which uses the word's pattern), then
  **Example 2** (a new context).
- Made for hands-free review: with Auto Flip on, the card plays, flips and grades itself.
- Under the word, the **≈ / ≠ line** shows a synonym and an antonym with their Vietnamese gloss
  (see *Synonyms and antonyms that rotate* below). The **≈≠** button reads them aloud too.

### mean2word: produce it

This is the card that tells the truth about a word, because you cannot recognise your way
through it.

- The front shows the **Vietnamese meaning** and the **definition with the word blanked out**,
  and reads both aloud. Type the word.
- **While the word is still weak** (new, or after a break) you get **four choices**; one
  click types the answer and flips, so the grade still comes from what you picked.
- **Once the word is strong**, the definition is replaced by **Example 1 with the word
  hidden**: you have to produce the word inside the pattern you will actually use it in.
- The back plays the word and its usage pattern, and shows the same ≈ / ≠ line as word2mean.

### wordweb: connect it

With Memory Stages on, the wordweb card stays hidden at first. It **unlocks on its own once
mean2word is solid**:
memory stability of at least **21 days** and a current recall chance of at least **0.85**. At
most **10 new words unlock per day**, the strongest first, so your new-card queue never floods.

One card asks for three things:

- **≈** the closest synonym,
- **≠** the most opposite antonym,
- a **word-family form**, used in a sentence.

How you answer follows your memory: **choice** (click the right option) → **cued** (first letter
and the Vietnamese gloss; recall silently) → **typed** (type each word in its own box).

- **Several right answers.** When a blank has more than one word that fits, it says *select all
  that fit*: tick every one of them, then press **✓ check**. The blank counts as right only if
  you ticked all the right words and none of the others.
- **When you finish**, the card shows how many you got right, reports it to Omnia and flips by
  itself (see *How your answers are graded*).
- **The back** puts the synonym table at the top left, facing the antonyms, and your note under
  Example 1.

### Synonyms and antonyms that rotate

The ≈ and ≠ words are not always the same two. Each day they are picked from the note's
synonym and antonym lists in a random walk that overlaps with the last one: **one word from last
time**, by chance **up to two more** words you met earlier, and a **55 % chance of a new word**,
at most four in all. Closer words come up a little more often. On wordweb these are the words
that count as right, which is why a blank can have several right answers.

A rotated word is played from a shared audio file, one per word, made by Smart Notes' rule for
the **Synonyms (audio)** field (its *relation-audio-pack* tool). It voices every synonym and
antonym of the note once and reuses a file another note already made. Until it has run for a
note, a rotated word stays silent; the synonym and antonym saved in the note's own relation
fields keep their own audio either way.

## How Omnia measures memory

With Memory Stages on, Omnia reads two numbers that Anki's FSRS scheduler keeps for **every
card**, and uses them to decide how each card asks and what it shows.

### S, stability (in days)

Roughly: **how many days until your chance of recalling the word drops to 90%**.

- It **grows** each time you recall the card correctly, and **shrinks** when you forget it.
- FSRS keeps it for each card separately: your word2mean card and your mean2word card for the
  same word have their own S.
- It changes only when you review. Time away does not lower it.

### R, retrievability (0 to 1)

Your **chance of recalling the word right now**.

- Just after a review R is close to 1.
- It then falls, day by day, along **your own forgetting curve** (FSRS learns its shape from
  your reviews). The higher S is, the slower R falls.
- A long break **lowers R without changing S**. That is how Omnia notices a break: a word you
  knew well but have not seen for months has a high S and a low R, and the cards step back to
  easier formats until you have reviewed it again.

### Which card is the yardstick

**mean2word is the yardstick for the word as a whole.** It is the card you type, so its grade
is honest. word2mean and wordweb are usually reviewed with Auto Flip, which presses Good for
you; their numbers say how often the card was shown, not whether you remembered it, and would
make the word look stronger than it is.

- Whether a word's **wordweb** card opens, and whether it is held back after a break, is
  decided by **mean2word**. Until mean2word has been reviewed for the first time, word2mean
  stands in.
- Each card's **own** question format and focus (below) follow that card's own S and R.

### Weak, medium, strong: the question format

The format follows the R of the card on screen:

| R right now | Memory | Format | What you do |
|---|---|---|---|
| below 0.75 | weak | **choice** | click one of four; you see at once whether it was right |
| 0.75 to 0.90 | medium | **cued** | a hint, then recall silently |
| 0.90 or more | strong | **produce** | produce it yourself (type it) |

New cards and cards you are still learning always get **choice**: there is nothing to recall
yet.

What that looks like on each card:

- **mean2word:** choice shows four words, and one click types the answer and flips, so the
  grade still comes from what you picked. Cued and produce both ask you to type the word; the
  Vietnamese meaning on the front is the hint.
- **wordweb:** choice shows options for each relation (tick every one that fits when several
  do); cued shows the first letter and the Vietnamese gloss, and you recall silently; produce
  asks you to type each word.

### The stage: what the yellow-outlined focus shows

The stage is earned by S and R **together**:

| Stage | Needs | word2mean focus | mean2word front |
|---|---|---|---|
| **meaning** | (the start) | the definition | the definition, word blanked out |
| **usage** | S of 4 days or more **and** R of 0.80 or more | Example 1, which uses the word's pattern | the definition, word blanked out |
| **transfer** | S of 21 days or more **and** R of 0.85 or more | Example 2, a new context | Example 1 with the word hidden |

- **No flip-flopping.** R falls a little every day and jumps back at each review, so a card
  sitting right at a threshold would switch back and forth. To move **up** a stage, R has to
  clear the bar by **0.03**; to move **down**, it has to fall 0.03 below it.
- **A card you answered Again today counts as meaning** until tomorrow (or until you recall it
  correctly in a review), whatever its numbers say.

### When wordweb opens

- A word's wordweb card **unlocks** once its mean2word card has **S of 21 days or more and R of
  0.85 or more**.
- At most **10 new words unlock per day**, the strongest first, so your new-card queue never
  floods.
- After it has opened, it is **held back for the day** when mean2word's R falls **below 0.80**
  (typically after a break) or you just failed mean2word. It comes back tomorrow;
  nothing is rescheduled.

### Worked example: one word, three moments

Take a word whose mean2word card has **S = 30 days**:

| When | R | Memory | Format | Stage | wordweb |
|---|---|---|---|---|---|
| reviewed yesterday | about 0.99 | strong | produce: type it | transfer | open |
| 2 months away | about 0.85 | medium | cued | at the transfer bar: stays transfer if it showed transfer last time, otherwise usage | still open |
| 6 months away | about 0.74 | weak | choice | meaning | held back for the day |

S is 30 days in all three rows: the break changed only R. Review the word again and R jumps
back near 1, and S grows.

These R values assume your forgetting curve is fairly flat (an FSRS decay of about 0.15). On
a steeper curve (decay 0.5, the older FSRS default, which Omnia also assumes for a card that
carries no decay value) R falls faster: about 0.82 after two months and 0.64 after six.

**After a long break nothing breaks**: as R drops, cards step back to an easier format and
stage on their own, then climb again as you review.

### Every number can be changed

All the numbers above are Memory Stages's defaults: **starting values**, not rules. Change them
in Omnia's settings (*Tools → Omnia*) → **Memory Stages** → **Configure…**, which also holds the
card roles of each note type (for AnkiVocabulary: word2mean and mean2word are core cards,
mean2word is the yardstick, wordweb is the relation card).

Study with the defaults for a few weeks, then tune. For example, if transfer cards feel too
hard, raise the transfer stability (say from 21 to 30 days) so a word stays longer at usage;
if words you know well keep getting multiple choice, lower the cued threshold.

## How your answers are graded

### In short

- **word2mean**: your button, or Auto Flip's Good.
- **mean2word**: Typing Accuracy, when it is on; otherwise your button.
- **wordweb**: the quiz score, once you finish a choice or typing round; otherwise your button.
- **A measured grade** (from your typing or a quiz) replaces whatever button was pressed.
- **Overdue Guard** lowers a late card's grade, but only when nothing measured the answer.

### Who decides, in order

Several Omnia features can set the grade (Again, Hard, Good or Easy). They act in a fixed order,
and **a later one replaces the grade before it**, with one exception: Overdue Guard only lowers a
grade that nothing measured.

| Step | Who | On AnkiVocabulary | What it does |
|---|---|---|---|
| 0 | **Your button**, or **Auto Flip** | every card | the starting grade: the button you press, or Good when Auto Flip's answer countdown runs out |
| 1 | **Typing Accuracy** | mean2word, the card with Anki's typing box | replaces it with a grade read off how much of the word you typed was right |
| 2 | **Voice Answer** | none: on mean2word it types what you say into the box, and Typing Accuracy grades it | on other note types, replaces it with a grade from the key phrases you said, when its coverage grading is on |
| 3 | **Memory Stages** | wordweb's choice and typing rounds | replaces it with the quiz score |
| 4 | **Overdue Guard** | any late card whose grade nothing measured | lowers Hard, Good or Easy to Hard, or to Again; never raises a grade |

- **A measured grade** (steps 1 to 3) replaces whatever was pressed: your own button, Again
  included, or Auto Flip's Good. If two measured the same answer, the later one would win; no
  AnkiVocabulary card is measured twice.
- **Example:** on a wordweb quiz you press Easy, but the quiz scored 1 of 2: **Hard** is recorded.
  Overdue Guard does not touch it, even if the card is late.
- **Display Interval** only shows the interval the coming grade will give; it never changes it.

**Grading Status** shows this decision live, in Anki's bottom bar after Edit: on the question side,
which features will act; on the answer side, the grade the card is about to get and who decided it, such
as *→ Good by Typing Accuracy*, *→ Hard by Overdue Guard* or *→ your press stands*.

### word2mean

**What decides the grade:** your button, or Auto Flip's Good. Nothing measures this card, so
Overdue Guard may lower its grade when it is late.

**Example:** you review it hands-free and let it flip and grade itself: Good, every time. You did
not know the meaning and pressed Again before the ring ran out: Again.

**Edge cases:**

- **After a break,** Auto Flip's Good on a late word2mean card is usually recorded as Again: a card
  with a long interval is overdue, and even Hard would schedule it more than 7 days away (see
  *Overdue Guard* below).
- **To grade it yourself,** press Enter once while the ring is counting, then press your button.

### mean2word

**What decides the grade:** with Typing Accuracy on, how much of the word you typed was right
(see *Typing Accuracy* below for the default bands). The choice round types the word you click
into Anki's typing box and flips, so Typing Accuracy grades the click exactly like typing. With
Typing Accuracy off, your button or Auto Flip's Good decides, whatever you typed or clicked.

**Example** (Typing Accuracy on, its defaults):

| You typed or clicked | Letters right | Grade |
|---|---|---|
| *resilient* | all 9 | Good |
| *resilent* | 8 of 9 (89 %) | Good |
| *resil* | 5 of 9 (56 %) | Hard |
| nothing | none | Hard |
| a wrong word in the choice round | usually under 70 % | usually Hard |

**Edge cases:**

- **A wrong word spelled almost like the right one** can still reach the pass mark.
- **Your button does not change a measured grade:** Easy after a perfect answer is recorded as
  Good. To grade typed cards yourself, set that Typing Accuracy band to No.
- **Typing Accuracy off:** with Auto Flip every mean2word answer is Good, even a wrong word, and
  Overdue Guard may lower it.
- **An answer delay of 0:** Auto Flip grades before Typing Accuracy has measured the answer, so
  the card gets a plain Good. Keep the answer delay at 1 second or more.
- **A late card answered right** is recorded as right: Overdue Guard never touches a typed grade.

### wordweb

**What decides the grade:** when you finish a **choice** or **typing** round, Memory Stages's
quiz score: all right is Good, or Hard if it took over 60 seconds; some right is Hard; none right
is Again. A **cued** round, or a card flipped before the quiz was finished, is graded by your
button or Auto Flip's Good, and Overdue Guard may lower it.

**Example** (the note for *resilient*, three blanks: ≈, ≠ and the family form):

| What happened | Score | Grade |
|---|---|---|
| The ≈ blank has two right words, *tough* and *hardy*; you tick *tough* and *fragile*. ≠ and the family form are right. | 2 of 3 | Hard |
| Nothing right | 0 of 3 | Again |
| All three right, in 70 seconds | 3 of 3, slow | Hard |
| All three right, in 25 seconds | 3 of 3 | Good |

In the first row the ≈ blank counts as wrong: a blank with several right words is right only when
you tick all of them and none of the others.

**Edge cases:**

- **The quiz flips by itself.** After your last answer it reports the score and flips: after about
  1 second when everything was right, 2 seconds otherwise. The score then decides the grade,
  whichever button comes next.
- **Auto Flip flips before you finish.** In auto mode the question flips once its delay has run
  out (counted after the audio). An unfinished quiz reports nothing, and the card is graded like a
  cued round.
- **Slow answers.** The 60 seconds count from the moment the card appears, its audio included.
  Change them under Memory Stages → **Slow answer after**; a value you saved before is kept.
- **The typing round** checks each box itself, word for word (capitals and extra spaces do not
  matter); Anki's typing box is not used, so Typing Accuracy never sees it.
- **A late score for another card is refused.** The quiz names its card; a score that arrives
  after you have moved on is not counted for the next card, and an unused score is forgotten when
  the next card appears.
- **Card Layout and the Previewer** run the same quiz, but a score sent from there is ignored: only
  the card on screen in the reviewer is graded.

### Overdue Guard

It lowers the grade of a card you answer very late, because a long delay suggests the memory has
faded. With its defaults:

- A card is **overdue** when it is at least **2 days** late **and** the delay is at least **0.8**
  of its interval.
- Its Hard, Good or Easy then becomes **Hard**, or **Again** when even Hard would schedule it more
  than **7 days** away. An Again you pressed stays Again.
- It never touches a measured grade: a typed grade or a quiz score is left alone.

| Interval | Days late | Delay ÷ interval | Good becomes |
|---|---|---|---|
| 10 days | 7 | 0.7 | Good: not overdue |
| 2 days | 2 | 1.0 | Hard: Hard schedules it a few days away |
| 30 days | 30 | 1.0 | Again: Hard would still wait weeks |

The numbers (*Late by at least*, *And at least*, *Again when Hard would wait over*) can be changed
on Overdue Guard's page in Omnia's settings.

### Typing Accuracy

It grades a card with Anki's typing box from how much of the word you typed was right: the right
letters divided by all the letters (right, wrong and missing). With its defaults:

- **70 % or more** of the letters right (the pass mark, 0.70): **Good**.
- **Less, or nothing typed:** **Hard**.
- No Again band and no Easy band. Open one in its settings and those grades appear too; set a band
  to No and your own press stands for that band.

**Example:** *resilent* for *resilient* is 8 of 9 letters, 89 %: Good. *resil* is 5 of 9, 56 %:
Hard.

The numbers (the pass mark and the bands) can be changed in Typing Accuracy's **Configure…**.

### Edge cases

- **Enter stops Auto Flip's countdown, not a measurement.** The first Enter while the ring is
  counting cancels it; then you press a button, or Enter again for Good. If the card was measured,
  the measured grade still replaces your press.
- **A number key on the question side** (1 to 4 before the card has flipped) grades nothing, and
  leaves a reported score in place for the real answer.
- **Undo** puts the card back as it was before you answered; its next answer is measured afresh
  (you redo the quiz or retype the word). Memory Stages still counts an Again you undid as a
  failure for the rest of the day, so the card keeps the choice round.
- **A card you answered Again earlier today** is asked in the choice round until tomorrow, or until
  you recall it in a review. Overdue Guard leaves it alone, since it was just reviewed.
- **Memory Stages off.** wordweb shows only the cued round and mean2word always asks you to type;
  no quiz reports a score.

### What we recommend

- **Turn Typing Accuracy on for mean2word.** mean2word is the yardstick card: whether wordweb
  opens and how the whole word is rated come from its grades. Without Typing Accuracy a wrong
  answer is recorded as Good, and the word looks stronger than it is.
- **Give wordweb's quiz time.** Use Auto Flip's semi-auto mode, or a longer question delay, on
  the wordweb deck, so a choice or typing round is finished before the card flips.

## Which graders to turn on for this note type

Each Omnia grading feature, card by card. **Use**: switch it on for this card. **Avoid**: leave it
off here, or it would decide nothing useful. A dash means the feature never acts on that card.

| Feature | word2mean | mean2word | wordweb |
|---|---|---|---|
| **Typing Accuracy** | – no typing box | **Use**: the yardstick | – its typing round has its own boxes |
| **Memory Stages** | **Use** | **Use** | **Use**: its quizzes grade it |
| **Auto Flip** | **Use**, *Auto* mode | **Use**, *Semi-auto* | **Use**, *Semi-auto* (avoid *Auto* with a short question delay) |
| **Overdue Guard** | **Use** | – a typed grade is never touched | **Use**: only cued rounds and unfinished quizzes |
| **Voice Answer** | **Avoid** for grading | only to say the word into the box | **Avoid** for grading |

**Typing Accuracy**

- **Use it for mean2word.** It is the yardstick card: whether wordweb opens and how the whole word
  is rated come from its grades. Without Typing Accuracy a wrong answer is recorded as Good, and the
  word looks stronger than it is.
- With its defaults, 70 % or more of the letters right (the pass mark, 0.70) is **Good**; less, or
  nothing typed, is **Hard**.
- The choice round types the word you click into Anki's typing box, so the click is graded exactly
  like typing: a wrong word usually falls under 70 % and is Hard.
- It never sees word2mean (no typing box) or wordweb's typing round (its boxes are not Anki's).

**Memory Stages**

- **Use it for all three cards.** It picks each card's format (choice, cued, typed), unlocks wordweb
  once mean2word shows the word is solid, and grades wordweb's choice and typing rounds from their
  score.
- Leave its **answer overlay** off for this note type (its answer field at (none)): the templates
  already draw their own options, and a second question would ask twice.
- Without it, wordweb shows only the cued round, mean2word always asks you to type, and no quiz
  reports a score.

**Auto Flip** (*Mode* is one setting for every deck)

- **word2mean: Auto.** Hands-free, about 3 seconds on each side, **Wait for the card's audio** on.
- **mean2word: Semi-auto.** You turn the card over once you have typed; the answer delay then runs
  and Typing Accuracy's grade replaces Auto Flip's Good. Keep the answer delay at 1 second or more:
  at 0, Auto Flip grades before Typing Accuracy has measured the answer, and the card gets a plain
  Good.
- **wordweb: Semi-auto, or a longer question delay.** In *Auto* mode with a 3-second question delay,
  the card flips before a choice or typing round is finished; an unfinished quiz reports nothing,
  and the card gets Auto Flip's plain Good (which Overdue Guard may lower). Pressing Enter once
  stops the countdown too.
- Since the mode is shared, switch to *Semi-auto* while you study mean2word and wordweb, or keep
  *Auto* and give those decks longer delays (the deck's gear menu → **Omnia: Auto-Flip…**).

**Overdue Guard**

- **Use it.** It lowers the grade of a late card only when nothing measured the answer: word2mean,
  and wordweb's cued rounds or unfinished quizzes.
- A mean2word typed grade and a wordweb quiz score are never touched, however late the card is.
- After a break, Auto Flip's Good on a late word2mean card is usually recorded as Again. With FSRS,
  consider switching **Again when Hard would wait over** off (*Never*).

**Voice Answer**

- **Avoid it as a grader here.** AnkiVocabulary notes list no key phrases, so its coverage grading
  never applies, and it never grades a card with a typing box.
- On mean2word it can still be a way to answer: it types what you say into the box, and Typing
  Accuracy grades it.
- For speaking practice, use the **Interview Speaking** sample (see *Speaking* below).

## Daily routine

1. **New words: word2mean first.** Review them hands-free with Auto Flip. Listen, read the
   outlined block, let it move on.
2. **The same or the next day: mean2word.** Type the word. Auto Flip in **semi-auto** mode
   lets you flip yourself and then grades for you.
3. **Later: wordweb.** Nothing to schedule. With Memory Stages on, it unlocks by itself when
   mean2word shows the word is solid.
4. Do your reviews before your new cards. When the review pile grows, lower new cards per day
   rather than skipping days.

### The buttons on the back

- **Audio, Pattern, Definition, E.g1, E.g2**: play that clip again.
- **VI**: a toggle. While it is on, the back also reads the Vietnamese meaning after its own
  clips. Remembered until Anki closes.
- **Pattern**: the same kind of toggle, for the word's usage pattern; switching it on plays it
  once.
- **≈≠** (word2mean): the same kind of toggle; while it is on, the back also reads the ≈ synonym
  and the ≠ antonym before the Vietnamese meaning.
- **📝 Note**: your own note on the word. Empty, it folds into a button; editing it during
  review needs the "Edit Field During Review" add-on.

## Recommended deck options

- **FSRS: on.** The card formats above are driven by FSRS stability and recall.
- **Desired retention: about 0.90.**
- **New cards per day: 10 to 20.** Each new word becomes three cards over the following weeks.
- **Auto Flip** (Tools → Omnia → Auto Flip): on for decks holding **word2mean** and
  **wordweb**, with question and answer delays of about 3 seconds and "wait for audio" on.
  For **mean2word** use **semi-auto**, together with **Typing Accuracy** so how well you typed
  becomes the grade. On **wordweb**, a 3-second question delay is too short for a choice or
  typing round: use semi-auto there too, or press Enter once to stop the countdown.

Putting each card type in its own subdeck, named after it, makes these per-deck settings easy:
for example *English::word2mean*, *English::mean2word* and *English::wordweb*.

## Adding new words

1. Capture a word with the Omnia web or desktop clipper, or add a note with just the **Word**
   field filled in.
2. Smart Notes generates the rest. Check the **usage pattern first**: Example 1 is written to
   use it, and the picture is drawn from Example 1, so a good pattern makes everything after
   it better.
3. Correct anything that reads wrong, then regenerate the fields that depend on it.

## Speaking

Interview speaking practice (answer common interview questions out loud, then compare with a
model answer) is its own sample: select **Interview Speaking** in this list to install it and
read its study guide. It runs on Memory Stages too: an answer you know poorly is a multiple choice, a better
known one is said from a hint with its key phrases hidden, and a strong one is said in full.
