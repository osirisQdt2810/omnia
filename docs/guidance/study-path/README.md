# Study Path

## How to use

Study Path opens a course one step at a time: the lessons first, then what uses them, a few cards a
day, once the lessons of that topic are [secure](../memory-stages/terms.md#secure). It comes with
two samples, and you need only the one you study:

| | **IELTS (Academic)** | **Interview Prep** |
|---|---|---|
| **Learn** | the lessons of Listening, Reading, Writing and Speaking | Learning Quiz |
| **Practice** | none | Interview Speaking |
| **Mock** | the **Exam** cards | the **Mock** cards |
| A lesson is secure after | 7 days, recalled at 85 % | 3 days, recalled at 85 % |
| The next step opens at | 80 % of a section's lessons | 90 % of a topic's lessons, then 90 % of its practice |
| Opened a day, at most | 2 Exam cards | 3 practice notes, 1 Mock card |

1. **Install your course.** In *Tools → Omnia* → **Samples**, select **IELTS (Academic)** or **Interview
   Prep** and press **Install**, or **Update** when you have it: your notes and their history stay.
   Study Path is then on for the course's [note types](../glossary/README.md#note-type).
2. **Tag each note with its topic.** Give a lesson and the practice that uses it the same tag
   under `topic::`, as deep as you like. A tag holds every tag under it.
   - *IELTS:* the skill and the part, for example `topic::listening::p1` on the Part 1 lessons and on a
     Part 1 Exam. A whole test has the skill alone: `topic::listening`.
   - *Interview Prep:* track, then section, then technique, for example
     `topic::networking::naming::dns` on both.
3. **Study the lessons.** What comes next waits, [suspended](../glossary/README.md#suspended),
   until enough of its topic's lessons are secure (**A topic is learned at**): a lesson is secure
   once it has lasted some days (**A lesson is secure after**) and you still recall it
   (**…and still recalled at**). A few open a day (**Practice notes opened a day**, **Mock cards
   opened a day**), in the order the deck teaches them, and a short note at the bottom says what opened.
4. **Practise, then take the mock.** In IELTS an Exam card opens straight from the lessons. In
   Interview Prep a Mock card opens once 90 % of its topic's practice cards are secure (**A topic is
   practiced at**), after 7 days (**A practice card is secure after**). A card tagged with a wider topic
   waits for all of it: `topic::networking` waits for every section of the track.
5. **Read your map.** It sits in your course's pane, under its status: your streak and
   what opened today, the **Next unlock** (how many cards are still to secure, and **Study these**
   opens them in Browse), then two views. **Decks** is where to study: a card per track, its
   sections inside it, each stage deck (Learn → Interview → Mock, or 1 Learning → 2 Exam) with its cards **due** today,
   the **new** ones open to you and the **locked** ones still held. **Topics** is what you know:
   the topic tree (track → section → technique), each topic's status, the decks its cards live in
   and what it opens next. Pick a topic: its flow runs from its lessons to what
   they open, up to the section's and the track's Mock, green where secure and dashed where still
   waiting, and **Learn this → unlocks that** says it in numbers. **Steps and waiting notes…**
   lists its steps in order, **You are here**, and why its notes wait.
6. **Organise decks, if you like.** The decks of IELTS are named in its own guide, on its page. For
   Interview Prep, keep a deck per track, a deck per section inside it, and a
   stage deck in each section (`1 Learn`, `2 Interview`, `3 Mock`), plus `9 Track Mock` in the
   track for its whole-track Mock cards: for example
   `Interview::01 Networking::02 Naming::1 Learn`. The names are under **Topic tags and decks**,
   each picked from your decks; **Add deck…** adds a name you do not have yet.
   Press **Organise decks…**: it lists every move first, and **Move** puts each card in the stage
   deck of the section its topic tag names. A tag finds its deck by the deck's name, short forms
   too (`topic::web-dev::http-apis` finds `01 Web Development::02 HTTP and APIs`), or by the deck
   most of its cards are already in, so a deck you rename keeps its topic. Cards are moved, never
   made again: their history stays.
   Keep a sub-deck per topic under `1 Learn` (`1 Learn::03 Replication`) and each topic's
   interview practice goes beside it, under the same name: `2 Interview::03 Replication`. A
   question on several topics goes in `2 Interview::99 Cross-topic` of the section it is in;
   `3 Mock` stays one deck per section, and the follow-up questions of a mock interview stay
   beside their mock.

### Examples

**IELTS.** You add ten Part 1 lessons and two Part 1 Exam notes, all tagged `topic::listening::p1`. The
Exam notes wait. Around day 18 eight of the ten lessons are secure: the first Exam opens, and the
second the next day.

**Interview Prep.** You add three Learning Quiz notes tagged `topic::networking::naming::dns`, and an Interview
Speaking note *Walk me through what happens when you open a website* with the same tag. The
practice note waits. A few days later the three lessons are secure: the note at the bottom says
*Practice open: dns (+1)*, and its question cards arrive with your new cards.

## Watch out

- **A note you already started is never held back**, unless you turn on **Also hold back notes I
  started**.
- **A note that opened is never locked again**, even when a lesson slips later.
- **Your own suspensions are left alone**: Study Path unsuspends only the cards it held.
- **Memory Stages still runs inside a note**: Dictation opens after Fill in (IELTS), Full conversation
  after its Question cards (Interview Prep).
- **Turning Study Path off** for every note type unsuspends every card it held. Closing Anki or
  saving a setting keeps them held.
- **A topic tag no lesson carries holds nothing back**: the map lists it, so you can fix the
  spelling.
- **Without FSRS** a card's interval stands in for its stability.
- **Two computers** can each open the day's number before they sync.
- **Conversation View** shows the same locks on an interview conversation's steps: a step still
  held is dimmed with why, and a topic chip there opens this pane on that topic.
- **A course with a path of its own**: a sample bundle that brings its own Study Path settings
  keeps them, and its map, in its own pane; a setting you never changed there follows the
  sample's updates. On a topic none of its cards practises, its Mock cards wait for the lessons
  themselves.

## When something looks wrong

| You see | What to do |
|---|---|
| Practice notes or Exam cards never open | Their topic's lessons are not secure yet. Pick the topic under **Topics**: it says how many cards are still needed |
| One opened at once | Its topic has no lessons (check the tag spelling), or you had started it |
| The map says the path starts here | Install or update your course, and turn on its note types under **Study Path**, on the course's page |
| *Nothing on the path yet* | Turn on Study Path for the course's note types, on its page, and tag your notes `topic::…` |
| Cards are suspended and you do not know why | In Browse, search `has-cd:omsp is:suspended`: those wait for Study Path. Unsuspending one opens it |
| **Organise decks** left some cards | A card in a [filtered deck](../glossary/README.md#filtered-deck) waits until you study that deck; a card with no track needs a track deck, or a topic whose words that deck's name spells; a topic two decks of one name match is skipped |
| *Your decks changed since the preview* | Press **Organise decks…** again and check the new list |

## Where

- *Tools → Omnia* → **Samples** → **IELTS (Academic)** or **Interview Prep**: the course's map, and
  its Study Path settings on this page.
- Search for *Study Path* in *Tools → Omnia* finds it on each course's page.
- **Note types with settings of their own**, at the end of **Interview Prep**'s Study Path settings: a
  [note type](../glossary/README.md#note-type) you added to Study Path or gave a role before. Switch it
  off or change its role there.
