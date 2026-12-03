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

Four Omnia features can set the grade (Again, Hard, Good or Easy) a card is answered with. They
act one after another, always in this order, and each either leaves the grade alone or
replaces it:

1. **Your button**, or **Auto Flip**, which presses **Good** for you once the answer side has
   been up for its delay.
2. **Typing Accuracy** replaces it with a grade read off how much of the word you typed was
   right. It acts only on a card with Anki's typing box: on AnkiVocabulary, mean2word.
3. **Memory Stages** replaces it with the score of the card's own quiz: the wordweb choice and
   typing rounds.
4. **Overdue Guard** lowers the grade of a card you answer very late, but only when nothing
   measured the answer. A grade from Typing Accuracy or a quiz score is left alone.

**Display Interval** only shows the interval the coming grade will give; it never changes it.

A measured grade (steps 2 and 3) replaces whatever was pressed: your own button, Again
included, or Auto Flip's Good. If both measured the same answer, the quiz score would win; no
AnkiVocabulary card does both.

### What decides each card's grade

| Card and round | Decided by | Grade |
|---|---|---|
| word2mean | your button, or Auto Flip's Good; Overdue Guard may lower it | what was pressed |
| mean2word, typed, Typing Accuracy on | Typing Accuracy | 70 % of the letters right or more: Good; less, or nothing typed: Hard |
| mean2word, choice round, Typing Accuracy on | Typing Accuracy: your click types the word | the right word: Good; a wrong word: usually Hard |
| mean2word, Typing Accuracy off | your button, or Auto Flip's Good; Overdue Guard may lower it | what was pressed, whatever you typed or clicked |
| wordweb, choice round finished | Memory Stages's quiz score | all right: Good, or Hard if it took over 60 seconds; some right: Hard; none right: Again |
| wordweb, typing round finished | Memory Stages's quiz score (Typing Accuracy plays no part) | as for the choice round |
| wordweb, cued round | your button, or Auto Flip's Good; Overdue Guard may lower it | what was pressed |
| wordweb, flipped before the quiz was finished | as for the cued round | what was pressed |

- **Typing Accuracy** is shown with its defaults: a pass mark of 0.70 and no Again or Easy
  band. If you open an Again band or an Easy band in its settings, those grades appear too.
- **Overdue Guard** counts a card as overdue when it is at least **2 days** late and the delay
  is at least **0.8** of its interval (a 10-day card reviewed 8 or more days late). Its grade
  then becomes **Hard**, or **Again** when even Hard would schedule it more than **7 days**
  away; an Again you pressed stays Again. A card with a long interval usually crosses the 7
  days, so Auto Flip's Good on a word2mean card after a break is usually recorded as Again.
- **The wordweb typing round** checks each box itself, word for word (capitals and extra
  spaces do not matter); Anki's typing box is not used, so Typing Accuracy never sees it.
- **mean2word's choice round** types the word you click into Anki's typing box and flips, so
  Typing Accuracy grades the click exactly like typing. A wrong word spelled almost like the
  right one can still reach the pass mark.

### Edge cases

- **The wordweb quiz flips by itself.** After your last answer it reports the score and flips:
  after about 1 second when everything was right, 2 seconds otherwise. The score then decides
  the grade, whichever button comes next.
- **Auto Flip flips before you finish.** In auto mode the question flips once its delay has run
  out (counted after the audio). An unfinished quiz reports nothing, and the card is graded
  like a cued round: Auto Flip's Good, which Overdue Guard may lower.
- **Enter stops Auto Flip's countdown, not a measurement.** The first Enter while the ring is
  counting cancels it; then you press a button, or Enter again for Good. If the card was
  measured, the measured grade still replaces your press: Easy after a perfect quiz is recorded
  as Good. To grade typed cards yourself, set that Typing Accuracy band to No.
- **A number key on the question side** (1 to 4 before the card has flipped) grades nothing,
  and leaves a reported score in place for the real answer.
- **Card Layout and the Previewer** run the same quiz, but a score sent from there is ignored:
  only the card on screen in the reviewer is graded.
- **A late score for another card is refused.** The quiz names its card; a score that arrives
  after you have moved on is not counted for the next card, and an unused score is forgotten
  when the next card appears.
- **Late cards with a measured grade.** Overdue Guard never touches a typed grade or a quiz
  score: a late card you answered right is recorded as right.
- **Typing Accuracy off.** mean2word is then graded by your button, so with Auto Flip every
  mean2word answer is Good, even a wrong word, and Overdue Guard may lower it.
- **An answer delay of 0 on mean2word.** Auto Flip grades before Typing Accuracy has measured
  the answer, so the card gets a plain Good. Keep the answer delay at 1 second or more.
- **A card you answered Again earlier today** is asked in the choice round until tomorrow, or
  until you recall it in a review. Overdue Guard leaves it alone, since it was just reviewed.
- **Slow answers.** The 60 seconds count from the moment the card appears, its audio included.
  Change them under Memory Stages → **Slow answer after**; a value you saved before is kept.
- **Undo** puts the card back as it was before you answered; its next answer is measured afresh
  (you redo the quiz or retype the word). Memory Stages still counts an Again you undid as a
  failure for the rest of the day, so the card keeps the choice round.
- **Memory Stages off.** wordweb shows only the cued round and mean2word always asks you to
  type; no quiz reports a score.

### What we recommend

- **Turn Typing Accuracy on for mean2word.** mean2word is the yardstick card: whether wordweb
  opens and how the whole word is rated come from its grades. Without Typing Accuracy a wrong
  answer is recorded as Good, and the word looks stronger than it is.
- **Give wordweb's quiz time.** Use Auto Flip's semi-auto mode, or a longer question delay, on
  the wordweb deck, so a choice or typing round is finished before the card flips.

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

## Speaking (coming soon)

Interview speaking practice (answer common interview questions out loud, then compare with a
model answer) is being prepared as its own sample. It will appear in this list when it is
ready.
