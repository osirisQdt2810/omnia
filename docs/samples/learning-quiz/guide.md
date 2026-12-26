# Learning Quiz study guide

## How to use

Learn a technical subject lesson by lesson. A [note](../../guidance/glossary/README.md#note) is one **round**: up to six
questions of a lesson, asked in order. It makes one [card](../../guidance/glossary/README.md#card), **Lesson**, which
shows the title and the situation, has a teacher open the round, and then asks question by question.
One wrong answer brings the whole round back.

You study the first lesson of a Python subject:

1. **Set it up once.** In *Tools → Omnia* → **Samples**, select **Interview Prep** (it brings
   **Learning Quiz** with Interview Speaking) and press **Install**. Install sets up:
   - **Idea by Idea:** on. Voice, Auto and the grade then work question by question.
   - **Teacher's Note:** on, for answers in your own words. It needs a text model; without one you
     tick them yourself.
   - **Answer Grading:** a right pick, value or order is Good, a wrong one Again; an answer in your
     own words by its ticks. No question is too slow.
   - **Voice Answer** and **Auto Flip:** ready, and off until you press **Voice** or **Auto** on the card.

   The rest is yours: **Overdue Guard** on, **Grading Status** with its label shown, and **Learning
   Quiz** left out of **Memory Stages**. Run Smart Notes on new notes: **Opening audio** is the teacher's
   voice. Give each lesson its own deck, numbered so A→Z is learning order, with a preset like this:

   | Option | Value |
   |---|---|
   | New cards/day | 999 in the preset; your daily number (such as 2) as *This deck* on the subject's top deck |
   | Insertion order | Sequential |
   | New card gather order | Deck |
   | New card sort order | Order gathered |
   | FSRS | on, desired retention 0.90 |

   ![The Learning Quiz pane in Samples, installed](images/01-install.png)
2. **Open a round.** Read the title and the situation. The teacher opens it, then the first question
   comes by itself; Enter skips to it. The **(i)** beside the title says how to study the card.

   ![The card as it opens: title, situation, what you will know, and the teacher's words](images/02-opening.png)
3. **Pick.** Answer in your head, then click an option, press its number or say it; **0** is *I don't
   know*. Every option then says why it is right or wrong, and the line to keep stays at the left.
   Enter goes on. **Larger** shows a picture or long code large; Esc closes it.

   ![A wrong pick: both options marked, a reason under each](images/03-pick.png)
4. **Type one value.** Work it out, line by line if it is code, then type it: 0.25,
   .25, 1/4 and 25% are the same.

   ![Code and a box for one value](images/04-value.png)
5. **Put the lines in order.** Tap the first one first. **Start over** clears them; the last tap is
   your answer.

   ![Four lines, two of them tapped](images/05-order.png)
6. **Answer in your own words,** typed or with Voice on; or press **I said it aloud** and tick it
   yourself. The note ticks the facts you stated, says what to fix and shows your answer completed. Click a tick to change it: your ticks count.

   ![An answer in the learner's words: three facts, two ticked, and the teacher's note](images/06-own-words.png)
7. **Read the result.** The card turns over: the grade, then every question with your answer beside the
   right one. Click a question to see all of it again. All right, the round comes back after some days, then
   weeks, its options in another order; with a wrong answer, the whole round comes back the same day.

   ![The back: the grade, and each answer beside the right one](images/07-result.png)

### Write a round

Fill **Track** (the subject), **Module** (`03 Dictionaries`), **Round** (`1/2`), **Title**, **Context** (the
situation, one sentence), **Opening** (what the teacher says, sentences split by `||`) and **Ideas**:

```text
    ## Looking up | You look up one name among 100,000. What does a dictionary do?
    * Works out the name's place and looks there
    because: The place comes from the name itself.
    - Reads the names one by one until the right one turns up
    why: The work does not grow with the number of names.
    ## Writing twice | What does this print?
    ```
    ages = {"Ana": 31}
    print(len(ages))
    ```
    answer: 1
    ## What can be a key | Why can a list not be a key?
    say: A key's place comes from its hash. A list can change, so its hash would change too.
    check: The place comes from the hash
    check: A list can change
```

| Line | What it is |
|---|---|
| `## name \| question` | opens a question; the name stands in the list at the left |
| `*` and `-` | the right option, and another one; `because:` under each says why |
| `answer:` | the value, as shown. `value:` the bare number when it has words around it, `near:` how far off still counts (`5%` or `0.5`), `also:` other spellings split by `\|\|` |
| `1.` `2.` `3.` | lines to put in order, written in the right one |
| `say:` and `check:` | a full answer, and each key fact it states |
| `why:` and `recap:` | why the answer is right, and the one line to keep |
| lines between two of three backticks, and `step: name \| text` | code, and a worked step (`?` for its text leaves it out). Say “line 7” in the question or an option, and the code shows its line numbers |
| `figure: 1`, `after: 2` | pictures of the **Figures** field, by their place: with the question, with the answer |
| `before:` and `linked: yes` | above the first `##`: what an earlier round taught, and that each question uses the one before it (the card then says so) |

## Watch out

- **The round gets its lowest question's grade.** All right is Good; an answer in your own words with
  some of its facts is Hard; a wrong one, or *I don't know*, is Again.
- **An answered question is locked** until the round comes back. You can look at it, never answer it twice.
- **An answer in your own words with no ticks leaves the grade to you.** Tick it, on the back too, or press
  a button yourself.
- **Voice on a quiz:** say an option's words or its number, a value, or the lines' numbers in order;
  say “done” to go on. A value it cannot read is asked again.
- **Overdue Guard** lowers Good to Hard on a late round, unless you tick **Choice** under its
  **Trusted answers**.
- **Your old Quiz and Self cards** stay as they were and are reviewed as before. New notes do not make
  them.
- **Without Omnia** (a phone, a preview) the card works by hand, and its top line says which button to press.

## When something looks wrong

| You see | What to do |
|---|---|
| A line in yellow or red under the title | It names what the note lacks: a title, a right option, a `say:` line |
| “No audio yet” | Run Smart Notes on the note: **Opening audio** |
| “Opening audio has not one clip for each sentence” | You changed **Opening**: clear **Opening audio** and generate it again |
| A right value is marked wrong | Widen `near:`, or add your spelling to `also:` |
| The answer in your own words is never ticked | No text model is set up, or Teacher's Note is off: see its [guide](../../guidance/teacher-note/README.md) |
| No **Voice** switch on the card | Turn on **Idea by Idea** for Learning Quiz under *Tools → Omnia* → **Features** |
| The number keys do nothing | Click the card once so it has the keyboard |

## Where

- *Tools → Omnia* → **Samples** → **Interview Prep**: install or update the note type (with
  Interview Speaking).
- *Tools → Omnia* → **Features**: [Idea by Idea](../../guidance/idea-by-idea/README.md) and
  [Teacher's Note](../../guidance/teacher-note/README.md), each with a switch for Learning Quiz.
- **💬** in Anki's bottom bar while reviewing: **How should I study this?**, **Why was my answer
  wrong?**, **Explain it simply** or **Quiz me further**, about the question on screen. They need a text
  model; edit them in the [Assistant](../../guidance/assistant/README.md) under **Quick asks**.
