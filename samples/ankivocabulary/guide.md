# How to study with AnkiVocabulary

Every word you add becomes **three cards**. Each one trains a different skill, and they are
meant to be met in order: first understand the word, then produce it, then connect it to
other words.

> **Needs Word Mastery.** Everything below that follows your memory (the moving focus block,
> the choice / cued / typed formats, Word web unlocking on its own) needs the **Word Mastery**
> feature: switch it on in *Tools → Omnia* and tick **AnkiVocabulary** in its settings.
> Without it, Word -> Mean moves its focus by the card's interval, the other cards keep their
> plain format, and Word web cards arrive as ordinary new cards.

| Card | Skill | You… | Best reviewed with |
|---|---|---|---|
| **Word -> Mean** | Receptive | hear and read the word, then check its meaning | Auto Flip (hands-free) |
| **Mean->Word** | Productive (the honest test) | type the word from its meaning | Typing, Auto Flip semi-auto |
| **Word web** | Connections | recall a synonym, an antonym and a word-family form | Auto Flip |

## The three cards

### Word -> Mean: understand it

- The front plays the word. Say what it means to yourself, then let the card flip.
- The back shows everything about the word. **The block outlined in yellow is this showing's
  focus** and is the one read aloud. It moves forward as your memory of the word grows:
  **Definition** first, then **Example 1** (which uses the word's pattern), then
  **Example 2** (a new context).
- Made for hands-free review: with Auto Flip on, the card plays, flips and grades itself.

### Mean->Word: produce it

This is the card that tells the truth about a word, because you cannot recognise your way
through it.

- The front shows the **Vietnamese meaning** and the **definition with the word blanked out**,
  and reads both aloud. Type the word.
- **While the word is still weak** (new, or after a break) you get **four choices**; one
  click types the answer and flips, so the grade still comes from what you picked.
- **Once the word is strong**, the definition is replaced by **Example 1 with the word
  hidden**: you have to produce the word inside the pattern you will actually use it in.
- The back plays the word and its usage pattern.

### Word web: connect it

With Word Mastery on, the Word web card stays hidden at first. It **unlocks on its own once
Mean->Word is solid**:
memory stability of at least **21 days** and a current recall chance of at least **0.85**. At
most **10 new words unlock per day**, the strongest first, so your new-card queue never floods.

One card asks for three things:

- **≈** the closest synonym,
- **≠** the most opposite antonym,
- a **word-family form**, used in a sentence.

How you answer follows your memory: **choice** (click one of four) → **cued** (first letter and
the Vietnamese gloss; recall silently) → **typed** (type each word).

## Weak and strong, in numbers

With Word Mastery on, Omnia reads two numbers from Anki's FSRS scheduler for every card:

- **S, stability**: how many days the memory lasts.
- **R, recall**: the chance you would remember the card right now.

| Recall R right now | Question format |
|---|---|
| below 0.75 | choice: click one of four |
| 0.75 to 0.90 | cued: a hint, recall silently |
| 0.90 or more | typed: produce it yourself |

The Word -> Mean focus and the Mean->Word example step up in stages:

| Stage | Needs | Shows |
|---|---|---|
| Meaning | (start) | the definition |
| Usage | S ≥ 4 days and R ≥ 0.80 | Example 1, the word's pattern |
| Transfer | S ≥ 21 days and R ≥ 0.85 | Example 2 / the word hidden in Example 1 |

**After a long break nothing breaks**: as recall drops, cards step back to an easier format and
stage on their own, then climb again as you review.

## Daily routine

1. **New words: Word -> Mean first.** Review them hands-free with Auto Flip. Listen, read the
   outlined block, let it move on.
2. **The same or the next day: Mean->Word.** Type the word. Auto Flip in **semi-auto** mode
   lets you flip yourself and then grades for you.
3. **Later: Word web.** Nothing to schedule. With Word Mastery on, it unlocks by itself when
   Mean->Word shows the word is solid.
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
- **Auto Flip** (Tools → Omnia → Auto Flip): on for decks holding **Word -> Mean** and
  **Word web**, with question and answer delays of about 3 seconds and "wait for audio" on.
  For **Mean->Word** use **semi-auto**, together with **Typing Accuracy** so how well you typed
  becomes the grade.

Putting each card type in its own subdeck makes these per-deck settings easy: for example
*English::Receptive* for Word -> Mean and *English::Typing* for Mean->Word.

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
