# Cultivation

Hundreds of reviews a week can still feel like standing still. Cultivation turns them into a level
you can watch grow, named on a scale you already know and as a cultivation realm.

![Cultivation: 15 words recalled so far, level A1, with today's gain and streak](images/vocabulary.png)

## What it does

- **A level that moves every day:** your **English** level from your Anki vocabulary. It is a
  number that rises with real practice and falls when you stop.
- **Named twice:** as a CEFR level (A1 to C2), and as a cultivation realm (Luyện Khí, Trúc Cơ,
  Kim Đan, …).
- **Reads only.** It reads your whole collection. Cultivation never changes a card, a note or a
  deck.
- **Counts from your start day.** Only what happens from your start day on counts. On the first
  day the level starts from scratch. **Start over** sets the start day to today again, and
  **Counting since** moves it to any day up to today.

## Where

- *Tools → Omnia* → **Cultivation** in the sidebar, under **Progress**: its switch at the top right
  of its page, and, while it is on, your level below it, with two tabs and **Refresh**.

| Tab | What it shows |
|---|---|
| **Overview** | your level, today's change, streak, lifetime and the history chart |
| **How it counts** | the start day, whether suspended cards count, **Start over**, and what raises or lowers the score |

## How to use

1. *Tools → Omnia* → **Cultivation** in the sidebar → switch it on. That day becomes your start
   day.
2. There is nothing else to set: every deck counts, and Cultivation works out by itself which field
   holds each note's word and how much each card type proves.
3. If the vocabulary card warns that some cards have no FSRS memory state, turn FSRS on in *Deck
   options → FSRS* and press *Optimize*.
4. Study as usual, and open Cultivation's page to see your level, today's change, your streak and
   the history chart.

### Example

After your first vocabulary session (steps 1 to 4 above) the page reads *A1 · Luyện Khí*,
*15 words*, *1,485 to go* until *A2 · Trúc Cơ* at 1,500 words.

- Each word counts by how likely you are to recall it right now.
- A word you typed from memory counts more than one you only recognised (see the
  weights in *The levels*).

## The levels

| Realm | English (words) | CEFR |
|---|---|---|
| Luyện Khí | below 1,500 | A1 |
| Trúc Cơ | 1,500 | A2 |
| Kim Đan | 2,500 | B1 |
| Nguyên Anh | 3,250 | B2 |
| Hóa Thần | 3,750 | C1 |
| Luyện Hư | 4,500 | C2 |
| Hợp Thể | 8,000 | C2+ |
| Đại Thừa | 14,000 | C2+ |
| Chân Tiên | 17,000 | C2+ |

There is no exam and no waiting period. The level is whatever your number reaches today, so it can
go down as well as up.

### English: words you can actually recall

For every card, Cultivation asks how likely you are to recall it right now, using the same memory
model as Anki's FSRS scheduler. That likelihood is weighted by how strong the card's evidence is:

| Card type | Weight |
|---|---|
| Typing the word | 1.0 |
| Recalling the English word | 0.9 |
| Recalling the meaning of a word you see | 0.8 |
| Recognising a word among options | 0.6 |

- **A word's strength is its best card**, and your number is the sum over your words.
- **The unit is "words you know"**, which is why the levels sit at published vocabulary-size bands:
  the CEFR bands from Milton's vocabulary-size research, then 8,000, 14,000 and 17,000 words (an
  educated native speaker).
- **A word counts once you review it on or after the start day.** Words you knew before the start
  come back into the count as soon as you review them again.
- **Forgetting lowers the number on its own:** a word you stop reviewing slowly fades out of it.
- **Today** is what today's reviews added, measured against where your cards stood at the start of
  the day, so overnight forgetting does not count against it. **Lifetime** adds up every gain and
  never goes down.

## Watch out

> **⚠ What the number means**
>
> - Vocabulary is only one part of a CEFR level. Grammar, listening and speaking are not measured
>   here.
> - Every deck counts, so studying a non-English deck moves the English number too.
> - Without FSRS, Cultivation can only estimate memory from the card's interval, which is much
>   rougher.
> - Nothing before your start day counts until you review it again.

## Settings

All three are on Cultivation's page, *How it counts* tab. The first two are saved as soon as you
change them, and the level is worked out again.

| Setting | What it does |
|---|---|
| **Counting since** | The start day, picked in a calendar. Only reviews from this day on count. Pick an earlier day to count older history too; a day after today is not accepted. |
| **Count suspended and buried cards** | On at first: those cards still fade from memory, so they still count. Switch it off to leave them out. |
| **Start over from today** | Sets the start day to today and forgets the recorded days. Your cards are not touched. |

The card weights, the retention band and the level thresholds are judgement calls kept with
Omnia's settings; they have no control in the Omnia window.

## When something looks wrong

| You see | What to do |
|---|---|
| English is 0 right after switching on | Expected: nothing is counted before your first review on the start day. Review some cards. |
| Vocabulary moves when you study a non-English deck | Expected: every deck counts, so any study moves it. |
| The page shows "undefined" right after an update | Restart Anki: it loads the add-on's code only at startup. |
| Today shows a dash | This is the first day recorded since the start. It fills in tomorrow. |
| **Counting since** goes back to the day it showed | The day you picked is after today. Pick today or an earlier day. |
