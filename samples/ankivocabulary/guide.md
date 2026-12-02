# How to study with AnkiVocabulary

Every word you add becomes **three cards**. Each one trains a different skill, and they are
meant to be met in order: first understand the word, then produce it, then connect it to
other words.

> **Needs Word Mastery.** Everything below that follows your memory (the moving focus block,
> the choice / cued / typed formats, wordweb unlocking on its own) needs the **Word Mastery**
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

### mean2word: produce it

This is the card that tells the truth about a word, because you cannot recognise your way
through it.

- The front shows the **Vietnamese meaning** and the **definition with the word blanked out**,
  and reads both aloud. Type the word.
- **While the word is still weak** (new, or after a break) you get **four choices**; one
  click types the answer and flips, so the grade still comes from what you picked.
- **Once the word is strong**, the definition is replaced by **Example 1 with the word
  hidden**: you have to produce the word inside the pattern you will actually use it in.
- The back plays the word and its usage pattern.

### wordweb: connect it

With Word Mastery on, the wordweb card stays hidden at first. It **unlocks on its own once
mean2word is solid**:
memory stability of at least **21 days** and a current recall chance of at least **0.85**. At
most **10 new words unlock per day**, the strongest first, so your new-card queue never floods.

One card asks for three things:

- **≈** the closest synonym,
- **≠** the most opposite antonym,
- a **word-family form**, used in a sentence.

How you answer follows your memory: **choice** (click one of four) → **cued** (first letter and
the Vietnamese gloss; recall silently) → **typed** (type each word).

## How Omnia measures memory

With Word Mastery on, Omnia reads two numbers that Anki's FSRS scheduler keeps for **every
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
- **wordweb:** choice shows four options for each relation; cued shows the first letter and the
  Vietnamese gloss, and you recall silently; produce asks you to type each word.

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

All the numbers above are Word Mastery's defaults: **starting values**, not rules. Change them
in Omnia's settings (*Tools → Omnia*) → **Word Mastery** → **Configure…**, which also holds the
card roles of each note type (for AnkiVocabulary: word2mean and mean2word are core cards,
mean2word is the yardstick, wordweb is the relation card).

Study with the defaults for a few weeks, then tune. For example, if transfer cards feel too
hard, raise the transfer stability (say from 21 to 30 days) so a word stays longer at usage;
if words you know well keep getting multiple choice, lower the cued threshold.

## Daily routine

1. **New words: word2mean first.** Review them hands-free with Auto Flip. Listen, read the
   outlined block, let it move on.
2. **The same or the next day: mean2word.** Type the word. Auto Flip in **semi-auto** mode
   lets you flip yourself and then grades for you.
3. **Later: wordweb.** Nothing to schedule. With Word Mastery on, it unlocks by itself when
   mean2word shows the word is solid.
4. Do your reviews before your new cards. When the review pile grows, lower new cards per day
   rather than skipping days.

### The buttons on the back

- **Audio, Pattern, Definition, E.g1, E.g2**: play that clip again.
- **VI**: a toggle. While it is on, the back also reads the Vietnamese meaning after its own
  clips. Remembered until Anki closes.
- **Pattern**: the same kind of toggle, for the word's usage pattern; switching it on plays it
  once.
- **📝 Note**: your own note on the word. Empty, it folds into a button; editing it during
  review needs the "Edit Field During Review" add-on.

## Recommended deck options

- **FSRS: on.** The card formats above are driven by FSRS stability and recall.
- **Desired retention: about 0.90.**
- **New cards per day: 10 to 20.** Each new word becomes three cards over the following weeks.
- **Auto Flip** (Tools → Omnia → Auto Flip): on for decks holding **word2mean** and
  **wordweb**, with question and answer delays of about 3 seconds and "wait for audio" on.
  For **mean2word** use **semi-auto**, together with **Typing Accuracy** so how well you typed
  becomes the grade.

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
