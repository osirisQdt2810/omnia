# Idea by Idea

## How to use

A lesson card holds a whole lesson: five gaps of one conversation, say, or the seven paragraphs of
one text. You answer one idea at a time. Idea by Idea makes Omnia's reviewing features work on each
idea the way they work on a whole card. It comes with the **IELTS (Academic)**, **Interview Prep**,
**Movie Listening** and **Dictation Notebook** samples; in Learning Quiz an idea is a question, on a film
scene or a tape a line.

1. **Review a lesson card.** The first idea is asked and its audio plays. Type or pick your answer
   and press Enter. You see whether it was right, and Enter goes on to the next idea.
2. **Switch on what you want, on the card itself:**
   - **Voice** is [Voice Answer](../voice-answer/README.md) for this card: when an idea's audio ends,
     the microphone opens (hands-free), or waits for your press. A narrator who opens the lesson is
     part of the first idea's audio, so nothing listens or counts down until the idea has been heard.
   - **Auto** is [Auto Flip](../auto-flip/README.md) for this card: when the question's time is up,
     what is in the box is judged and the answer shows; when the answer's time is up, the next idea
     is asked. The seconds left stand in the switch.
3. **Go on to the end.** After the last idea the card turns over and shows the whole lesson, with
   each idea's grade on top.
4. **The card gets its lowest idea's grade,** unless you choose otherwise ([Settings](#settings)). Each idea is graded as a card is: a typed or picked
   answer by [Answer Grading](../answer-grading/README.md), a spoken one by Voice Answer when **Grade
   spoken answers** is on.

On a film scene you grade the card yourself: with dozens of lines, the lowest one would nearly always
say Again. Its back suggests a button instead.

Example: a booking form with *Name*, *Day* and *Time*. You type *Harlow* ✓, say *Saturday* ✓, and
run out of time on the last one ✗. The top of the back reads `Name Good · Day Good · Time Again →
Again`, and the lesson comes back soon.

The two switches are the same settings as in Voice Answer and Auto Flip under **Note types / cards**,
so a change in one place shows in the other. How long an idea waits, whether a wrong answer is said
again and what moves on by itself are set there too.

### Settings

*Tools → Omnia* → **Features** (right of **Samples & study**) → **Idea by Idea**. Pick a
[note type](../glossary/README.md#note-type) on the left; each has its own:

- **What grades the card.** Example: five gaps, four right (Good) and one wrong (Again).
  - **The lowest idea** (at first): Again. One idea missed brings the whole lesson back.
  - **The average**: Good. A slip among good answers passes.
  - **The share right**: 80% right, graded by [Answer Grading](../answer-grading/README.md)'s marks for a
    choice: Good from 80%, so Good; three of five would not be.
  - **The share of words**: for lines you write down. All the words of the card count together, so one word
    missed in four short lines is 15 of 16, 94%, and not a line failed. [Dictation
    Notebook](../sample-library/README.md) starts with it.
- **Play the opening**: when what the teacher, examiner or narrator says first plays by itself: **Every
  time**, **First time only**, or **When I press play**. When it does not play, its words stay on the card
  for a moment, and `R` plays it.
- **Fine tuning**, where a note type's cards count something themselves:
  - **Too short under** (Speaking's Part 2, Writing): under this share of the usual length an answer is Hard at
    most. Lower it if you are told so too often.
  - **Counts as copied from** (Writing): from this share of your words taken from the question, it is Hard at most.
  - **Suggest Good from** and **Suggest Hard from** (Movie Listening): which button the back suggests.

![Idea by Idea's settings for one note type: what grades the card, and when the opening plays](images/01-settings.png)

**Set in other features**, folded under the form, lists what decides the rest: how long a question waits, how the
microphone opens, how close an answer must be. Each line says what it is now for this note type; **Open**
takes you to that setting.

![The settings of other features that act on this note type, with what each is now and Open](images/02-elsewhere.png)

## Watch out

- **An answered idea is locked** until the card is shown again. You can look at it and replay it.
- **Every time starts at the first idea,** also when the card comes back after Again.
  Only a lesson you leave half way, for the deck list or another card, goes on where you were.
- **While a question is asked, the keys are the card's:** a number picks, a letter goes into the answer
  box. Anki's own, such as E to edit, work again once it is answered; its buttons always do.
- **With both Voice and Auto on, whichever is done first goes on.** Give Auto Flip's front enough
  time to speak, or switch Auto off.
- **On a card that asks for your own words** (the IELTS Speaking lessons, an open question of
  Learning Quiz) no key can judge you:
  [Teacher's Note](../teacher-note/README.md) ticks each answer, or you do. The ticks give its grade.
- **Speaking does not check your spelling.** The IELTS test does: type the answers when you want to
  practise that.
- **Turned over early,** the ideas you did not answer count as Again, once at least one idea was
  graded.
- **When nothing grades your answers** (Answer Grading off, or spoken answers not graded), the button
  you press grades the card.
- **Voice Answer's “Also check meaning”, AI feedback and *Show the answer after transcribing* off**
  do not act on a single idea: what you say is judged at once.

## When something looks wrong

| You see | What to do |
|---|---|
| No **Voice** switch on the card | Turn on **Work idea by idea** for its note type, or update the sample |
| “Voice Answer is off” or “Auto Flip is off” when you press a switch | Turn that feature on in *Tools → Omnia* → **Reviewing** |
| **Auto** is off again after you restart Anki | Auto Flip starts paused each time: press **Auto**, or `Ctrl+J` |
| The time ends before you have spoken | Lengthen Auto Flip's question delay for this card in **Note types / cards** |
| The card keeps coming back | [Grading Status](../grading-status/README.md) names the idea that decided the grade |

## Where

- The **Voice** and **Auto** switches at the top of a lesson card or a film scene.
- *Tools → Omnia* → **Features** (right of **Samples & study**) → **Idea by Idea**: **Work idea
  by idea**, on or off for each [note type](../glossary/README.md#note-type).
  The page of each sample that uses it lists it, with **Open**.
