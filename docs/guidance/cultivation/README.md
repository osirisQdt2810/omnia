# Cultivation

Hundreds of reviews a week can still feel like standing still. Cultivation turns them into a level
you can watch grow, named on a scale you already know and as a cultivation realm.

![Cultivation: 15 words recalled so far, level A1, with today's gain and streak](images/vocabulary.png)

## What it does

- **Two levels that move every day:** your **English** level from your Anki vocabulary, and your
  **DSA** level from your `dsa-journey` repository. Each is a number that rises with real practice
  and falls when you stop.
- **Named twice:** English as a CEFR level (A1 to C2), DSA as a rating tier like LeetCode's, and
  both as a cultivation realm (Luyện Khí, Trúc Cơ, Kim Đan, …).
- **Reads only.**
  - **Vocabulary** reads your whole collection. Cultivation never changes a card, a note or a deck.
  - **DSA** reads a small file that `dsa-journey` writes every time you run its `/commit-progress`
    command.
- **Counts from your start day.** Only what happens from your start day on counts. On the first
  day both levels start from scratch, and **Start over** sets the start day to today again.

## Where

- *Tools → Omnia* → **Cultivation** in the sidebar, under **Progress**: its switch, at the top
  right of its page.
- **Open Cultivation…** on that page: the window itself, with the start day, the DSA file location
  and whether suspended cards count.

| Tab | What it shows |
|---|---|
| **Overview** | both levels, today's change, streak, lifetime and the history chart |
| **DSA** | open debts and your latest solutions, each with the problem's rating and how much it moved yours |
| **How it counts** | the start day with **Start over**, and what raises or lowers each score |

## How to use

1. *Tools → Omnia* → **Cultivation** in the sidebar → switch it on. That day becomes your start
   day.
2. There is nothing else to set: every deck counts, and Cultivation works out by itself which field
   holds each note's word and how much each card type proves.
3. If the vocabulary card warns that some cards have no FSRS memory state, turn FSRS on in *Deck
   options → FSRS* and press *Optimize*.
4. Study as usual, and open the window to see your level, today's change, your streak and the
   history chart.

### DSA

Nothing to do in Anki. In `dsa-journey`, run `/commit-progress` as usual. When it commits a new
solution, it asks three questions about it:

| Question | Answers |
|---|---|
| status | `self` (alone), `hint`, `editorial` (read it, then wrote it yourself), `copied` |
| time | minutes until accepted, or until you gave up |
| wa | wrong submissions before it was accepted |

- These answers are what make the rating honest. A solution without them still counts, but as a
  weaker signal.
- When the command finishes it updates the DSA file, and an open Cultivation window picks up the
  change within a few seconds.

## Example

After your first session the window reads *A1 · Luyện Khí*, *15 words*, *1,485 to go* until
*A2 · Trúc Cơ* at 1,500 words.

- Each word counts by how likely you are to recall it right now.
- A word you typed from memory counts more than one you only recognised (see the weights below).

## The levels

| Realm | English (words) | CEFR | DSA (rating) | Tier |
|---|---|---|---|---|
| Luyện Khí | below 1,500 | A1 | below 1,200 | Newbie |
| Trúc Cơ | 1,500 | A2 | 1,200 | Pupil |
| Kim Đan | 2,500 | B1 | 1,400 | Specialist |
| Nguyên Anh | 3,250 | B2 | 1,600 | Expert |
| Hóa Thần | 3,750 | C1 | 1,900 | Candidate Master |
| Luyện Hư | 4,500 | C2 | 2,100 | Master |
| Hợp Thể | 8,000 | C2+ | 2,400 | Grandmaster |
| Đại Thừa | 14,000 | C2+ | 2,600 | International Grandmaster |
| Chân Tiên | 17,000 | C2+ | 3,000 | Legendary Grandmaster |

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

### DSA: a rating, like on LeetCode

- Each solution is a game against the problem. The problem's difficulty comes from published
  LeetCode contest ratings; problems without one count as 1200 (Easy), 1600 (Medium) or 2000
  (Hard).
- Solving a hard problem alone raises your rating a lot, and needing help on an easy one lowers it
  a little.
- You start at 1500, LeetCode's own starting rating.
- After a week with no attempts the rating slowly drifts down, but it never loses more than half of
  what you ever gained.
- Copying a solution opens a **debt**. It closes when you solve the same problem again yourself, at
  least a week later.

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

| Setting | What it does |
|---|---|
| **Counting since** (in the Cultivation window) | The start day. Set it to an earlier day to count older history too. |
| **DSA feed file** (in the Cultivation window) | Where the DSA file is. It lives in a `.omnia/cultivation` folder in your home folder; if you move it, set this to the new place, and point dsa-journey at the same file. |
| Suspended cards (in the Cultivation window) | Whether suspended cards count. |
| **initial rating** (in the add-on's settings file) | If you have a LeetCode contest rating, set it here so your DSA rating starts in the right place. |
| The add-on's settings file | The card weights, the solution-status scores, the time limits for a "fast" solve, the rating drift and the level thresholds are all in the feature's section. The weights and the drift are judgement calls marked [HEURISTIC] there. |

## When something looks wrong

| You see | What to do |
|---|---|
| English is 0 right after switching on | Expected: nothing is counted before your first review on the start day. Review some cards. |
| DSA says **No feed yet** | Run `/commit-progress` in dsa-journey once. Check that **DSA feed file** points where the repository writes. |
| DSA rating barely moves | Your solutions have no `status`, so each counts at half weight. Answer the three questions at commit time. |
| Vocabulary moves when you study a non-English deck | Expected: every deck counts, so any study moves it. |
| The window shows "undefined" right after an update | Restart Anki: it loads the add-on's code only at startup. |
| Today shows a dash | This is the first day recorded since the start. It fills in tomorrow. |
