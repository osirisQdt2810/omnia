# Answer Grading

## How to use

Answer Grading grades the answer you give on a card, in two sections. **Typing** grades a typed
answer by how much of it was right: a near miss is not graded like a blank. **Choice** grades an
option you click, or a card's own quiz, by the share you got right and how long it took.

### Typing

You study a vocabulary card that asks you to type the word:

1. **Switch it on.** Its page shows **Grade bands for typed answers** under **Typing**: one track with three marks,
   **Again below**, **Pass mark** and **Easy from**. Out of the box, a score under `0.70` is Hard
   and the rest is Good.
   - Drag a mark, or click it and use the arrow keys. Its value shows above it.
   - Click a band to switch it to **No**: your own button then counts in that band.

   ![Answer Grading's page: the Grade bands track, Hard below 0.7 and Good above](images/01-bands.png)
2. **Type your answer.** The card asks for *to make someone extremely interested*. You type
   `fasinate` and press `Enter`. Only a card with Anki's own [typing box](../glossary/README.md#typing-box) is graded.

   ![The question side: "fasinate" typed in Anki's typing box](images/02-typing.png)
3. **Read the grade.** The answer side shows Anki's comparison. The label after **Edit** reads
   *→ Good by Answer Grading*; its panel says *89% typed correctly* and ends with *→ Good by
   Answer Grading: 89%*.
   - Press any answer button: Good is recorded.

   ![The answer side: Anki's comparison, and the panel "measured: Good, 89% typed correctly"](images/03-graded.png)
4. **Optional: add an Easy band.** Drag the hollow handle at the right end of the track in to
   `0.95`. On the word `necessary`:

   | You type | Score | Grade |
   |---|---|---|
   | `necessary` | 1.00 | Easy |
   | `necesary` | 0.89 | Good |
   | `nesry` | 0.56 | Hard |

   ![The Grade bands track with an Easy band from 0.95](images/04-easy-band.png)

### Choice

5. **Click an option, or answer a card's quiz.** A [Memory Stages](../memory-stages/README.md)
   choice, or a card template that runs its own quiz, tells Answer Grading how many items you got
   right, out of how many, and how long it took. **Grade bands for choices** turn the share right into a
   grade: from `0.80` Good, from `0.50` Hard, below that Again. Never Easy: picking shows you
   recognise the answer, not that you can produce it.
6. **Mind the time.** An answer slower than **Slower than** (10 s a question by default)<!-- setting: answer_grading.choice_slow_seconds -->
   loses the **Deduction for a slow answer** (25% by default)<!-- setting: answer_grading.choice_slow_penalty -->: its share × 0.75.

   | You answer | Share | Score | Grade |
   |---|---|---|---|
   | the right option in 4 s | 1/1 | 1.00 | Good |
   | the right option in 14 s | 1/1 | 0.75 | Hard |
   | a wrong option | 0/1 | 0.00 | Again |
   | a 4-question quiz, 3 right in 30 s | 3/4 | 0.75 | Hard |
   | the same quiz in 50 s (over 4 × 10 s) | 3/4 | 0.56 | Hard |

### Who grades a spoken answer

- On a card with a typing box, including a Memory Stages choice, your words go into the box. The
  **Typing** section checks them letter by letter; Voice Answer also checks them, by the card's key
  phrases.
- The grader lower in Grading Status › **Grading order** decides. Voice Answer is lower by
  default. Move Answer Grading down to let the typed score decide, for example when spelling
  should count.
- A click on an option, or a tap in a template's quiz, is graded by the **Choice** section.
- A card with no box and no options is graded by Voice Answer alone, from the key phrases you said.

### Penalties and rewards

Before a score meets the bands, Memory Stages may adjust it for the question it asked:

- A hint (a Memory Stages cue) costs its [help deduction](../glossary/README.md#help-deduction)
  on a typed answer: typed perfectly with fill blanks (5%), the score is 0.95. A click never pays
  one.
- A [Level 2](../memory-stages/terms.md#level-2) round earns its
  [Level 2 reward](../glossary/README.md#level-2-reward) (50% by default) on a typed answer and on
  a click: the score s becomes 0.50 + 0.50 × s. A wrong click (0) is 0.50, Hard; a slow right one
  (0.75) is 0.875, Good; a perfect answer stays 1.00.
- With both, the penalty comes first: typed at 0.92 with a 5% hint at Level 2, 0.50 + 0.50 × 0.95
  × 0.92 = 0.937, Good.

Grading Status lists each one before the grade: *penalty (cue hint −5%) · reward (Memory Stages
Level 2 +50%) → Answer Grading: 93.7% · Good*.

## Watch out

- **Your button does not count** on a [measured](../glossary/README.md#measured-grade) card: the band's grade replaces it, Auto Flip's
  Good included. Easy after a perfect answer is Good while there is no Easy band.
- **Other graders:** when two graders measured the same answer, the one lower in Grading Status'
  [grading order](../glossary/README.md#grading-order) replaces the other's grade (Voice Answer by default). On an overdue card, Overdue
  Guard keeps a typed grade (a [trusted answer](../glossary/README.md#trusted-answers)); a choice's Good or Easy becomes Hard
  unless you tick **Choices and quizzes keep their grade** there.
- **Only Anki's own typing box counts.** A template's own boxes are not seen. The box Memory
  Stages adds is Anki's own. A box Memory Stages fills with your click is not graded as typing.
- **A card asked in steps** (a lesson card, [Idea by Idea](../idea-by-idea/README.md)) has each answer
  graded by these bands, its own boxes included; the card gets the lowest grade.
- **Auto Flip:** in *Auto* mode it turns the card over while you type. An **Answer shown for** of
  `0` may grade before the score arrives.
- **An empty answer** scores 0: it falls in the lowest band (Hard out of the box).
- **The typed score is not "letters right".** When you are wrong, Anki shows two lines. Every
  marked character on both counts, except spaces, hyphens and apostrophes: *lobsterpot* typed
  for *lobster pot*, or *pom pom* for *pom-pom*, is right.
- **Letter case counts** (on by default): *thursday* typed for *Thursday* has a wrong letter. Switch
  it off for a note type or a card where only the spelling matters; Anki still marks the case
  on the card.
- **A quiz under half right is Again**, and each question has its own 10 s: a 1-in-3 quiz scores
  0.33.

## When something looks wrong

| You see | What to do |
|---|---|
| No grade is chosen | The card has no Anki [typing box](../glossary/README.md#typing-box), or that band is switched to **No**. |
| Always **Hard** | The answer was empty, or **Pass mark** is higher than you think: check the value above its mark. |
| Never **Again** | There is no Again band: **Again below** is `0`. |
| Never **Easy** | **Easy from** reads *off*, or is above what you reach (`1.00` needs a perfect answer). A choice is never Easy. |
| A right click got **Hard** | It took longer than **Slower than** a question: set it higher, or to *Never*. |
| A click or a quiz changed nothing | Answer Grading is off, or the quiz asked nothing this time (a hint round): your button grades. |
| Grades changed after syncing | A device on an older Omnia saved its own settings: update Omnia there too. |

## Where

- *Tools → Omnia* → **Answer Grading**, under **Grading**: its switch, **Typing** and **Choice**.
- **Note types / cards** beside **Guide** on that page: [a note type's or a card's own](../glossary/README.md#note-type-settings) bands and slow limit.
- **Show the statistics panel** adds an Answer Grading panel to Anki's *Statistics* screen: a **Typing** tab and a
  **Choice** tab (how often you picked right, the median time, by note type).
- *Tools → Omnia* → ⚙ at the left of **Grading** → the **Grading Status** tab → **Grading order**:
  which grader decides.
