# AnkiVocabulary study guide

## How to use

Learn an English word's meaning, spelling and neighbours, one note per word.
You type the word; **Smart Notes** writes the rest: definition, examples, Vietnamese meaning,
audio. Each word makes three cards: **word2mean** (understand it), **mean2word** (type it) and
**wordweb** (its synonym, antonym and family). To practise speaking, use the
**Interview Speaking** sample.

You learn the word *resilient*:

1. **Set it up once.** In *Tools → Omnia* → **Samples**, select **AnkiVocabulary** and press
   **Install**. Then set Omnia's graders:
   - **Typing Accuracy:** on. It grades mean2word from how much of the word you typed right.
   - **Memory Stages:** on, with AnkiVocabulary in its note types and **Answer field** set to
     **(none)**. It picks each card's format and opens wordweb; the cards draw their own questions.
   - **Auto Flip:** *Auto* for word2mean, *Semi-auto* for mean2word and wordweb, and
     **Answer shown for** 1 second or more.
   - **Overdue Guard:** on. It lowers a late card's grade, and keeps a measured one only from its
     trust mark.
   - **Voice Answer:** not as a grader. On mean2word it can type what you say into the box.
   - **Grading Status:** label shown (**Show the label**). It names who grades the card.

   ![The AnkiVocabulary pane in Samples, with Install](images/01-install.png)
2. **Add the word.** In Anki's Add window, choose **AnkiVocabulary**, fill in only **Word** and
   press **✨** (Ctrl+Shift+G). **Smart Notes** fills every other field. Check **Word (pattern)**:
   Example 1 is written from it.

   ![Anki's Add window: an AnkiVocabulary note with only Word filled in, and ✨](images/02-add-word.png)
3. **Understand it on word2mean.** The word plays aloud. Say its meaning to yourself, then let
   the card flip. Read the block outlined in yellow: Memory Stages moves it from the definition to
   Example 1, then Example 2, as you learn the word.

   ![word2mean's back: the definition in the yellow block](images/03-word2mean.png)
4. **Pick the word on mean2word.** The same or the next day, mean2word shows the meaning. While
   the word is weak (a recall below 0.75), click one of four choices: the click types it for you.

   ![mean2word for a weak word: four choices under the box](images/04-mean2word-choice.png)
5. **Type it once you know it.** Type the word and press Enter. **Typing Accuracy** grades the
   share of letters you got right: 70% or more is Good, less is Hard. *resilent* has 8 of 9
   letters: 89%, Good.

   ![mean2word's back: resil-ent against resilient, Good by Typing Accuracy](images/05-mean2word.png)
6. **Link it on wordweb.** It opens by itself once mean2word has a stability of 21 days and a
   recall of 0.85, at most 10 words a day. Fill in ≈, ≠ and the family form: by clicking, from a
   hint, or by typing. A finished quiz flips the card and grades it.

   ![wordweb as a choice: the synonym, the antonym and the word family](images/06-wordweb.png)

## Watch out

- **mean2word without Typing Accuracy:** a wrong word is graded Good, and wordweb may open
  before you know the word.
- **Auto Flip:** its **Mode** is one setting for every deck. Switch it as you change decks, or keep
  *Auto* and give the mean2word and wordweb decks longer delays (deck gear →
  **Omnia: Auto-Flip…**). In *Auto* with a short delay, wordweb flips before you finish.
- **Answer shown for at 0 on mean2word:** Auto Flip grades before Typing Accuracy has measured.
- **wordweb's grade:** a finished choice or typing round that is all right is Good, or Hard if it
  took over 60 seconds. Some right is Hard, none is Again. A hint round, or an unfinished quiz, is
  graded by your button.
- **Who decides:** your button, or Auto Flip's Good, starts the grade. A measured grade replaces
  it: Typing Accuracy's on mean2word, the quiz's on wordweb. Overdue Guard comes last.
- **Overdue Guard:** a card at least **2 days** late, and late by at least **0.8** of its
  interval, gets Hard instead of an unmeasured Hard, Good or Easy, or a measured one under
  **100%**. Hard then waits at most **1.2×** its old interval. Again only with **Again when Hard
  would wait over** switched on.
- **After a long break:** cards step back to choices, then climb again as you review.
- **Deck options:** FSRS on, desired retention about 0.90. 10 to 20 new words a day: each one
  becomes three cards.

## When something looks wrong

| You see | What to do |
|---|---|
| A wrong word was graded Good on mean2word | Typing Accuracy is off, or **Answer shown for** is 0. |
| The grade is not the button you pressed | A measured grade replaced it. To grade typed cards yourself, set Typing Accuracy's bands (**Good band**…) to *No*. |
| wordweb got a plain Good, though you made mistakes | The card flipped before the quiz was finished. Use *Semi-auto*, or press Enter once to stop the countdown. |
| After a break, word2mean cards are recorded as Again | That is Overdue Guard on long intervals. With FSRS, set **Again when Hard would wait over** to *Never*. |
| A card keeps asking with choices | Its recall is below 0.75, or you answered it Again today. |
| wordweb never shows up | Memory Stages is off or AnkiVocabulary is not in its note types, or mean2word has not reached 21 days and 0.85 yet. |
| A rotated synonym is silent | Smart Notes has not made **Synonyms (audio)** for this note yet. |
| A number key on the question side did nothing | Keys 1 to 4 grade nothing before the card flips. |
| Samples says **Tools missing on this computer** | The note type came by sync, and tools do not sync. Press **Install tools**. |

## Where

- *Tools → Omnia* → **Samples** → **AnkiVocabulary**: install, update, **Install tools**.
- *Tools → Omnia* → **Memory Stages**: the note type's card roles and its thresholds.
- *Tools → Omnia* → **Smart Notes**: the rules that fill each field.
- The deck list → a deck's gear → **Omnia: Auto-Flip…**: one deck's delays.
