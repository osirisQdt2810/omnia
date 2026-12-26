# Study Path

## How to use

Study Path opens your interview practice one step at a time: lessons first, practice once a
topic's lessons are [secure](../memory-stages/terms.md#secure), and the Mock card once its
practice is. It comes with the **Interview Prep** sample, for its two
[note types](../glossary/README.md#note-type).

1. **Install Interview Prep.** In *Tools → Omnia* → **Samples**, select **Interview Prep** and
   press **Install**. Have Learning Quiz or Interview Speaking already? Press **Update**: your
   notes and their history stay. Study Path is then on for both note types: **Learning Quiz**
   cards are the lessons (**Learn**), **Interview Speaking** cards are the practice
   (**Practice**), and its **Mock** card is the mock interview (**Mock**).
2. **Tag each note with its topic.** Give a lesson and the practice that uses it the same tag
   under `topic::`, as deep as you like: track, then section, then technique, for example
   `topic::networking::naming::dns` on both. A tag holds every tag under it:
   `topic::networking::naming` holds `topic::networking::naming::dns`.
3. **Study the lessons.** A practice note waits, [suspended](../glossary/README.md#suspended),
   until 90 % of its topic's lessons are secure (**A topic is learned at**): a lesson is secure
   once it has lasted 3 days (**A lesson is secure after**) and you still recall it at 85 %
   (**…and still recalled at**). Up to 3 practice notes open a day (**Practice notes opened a
   day**), in the order the deck teaches them, and a short note at the bottom says what opened.
4. **Practise, then take the mock.** A Mock card opens once 90 % of its topic's practice cards
   are secure (**A topic is practiced at**), after 7 days (**A practice card is secure after**),
   1 a day (**Mock cards opened a day**). Tag a Mock card with a section
   (`topic::networking::naming`) and it waits for every technique of that section; tag it with
   a track (`topic::networking`) and it waits for every section of the track.
5. **Read your map.** It sits in the **Interview Prep** pane, under its status: your streak and
   what opened today, the **Next unlock** (how many cards are still to secure, and **Study these**
   opens them in Browse), then two views. **Decks** is where to study: a card per track, its
   sections inside it, each stage deck (Learn → Interview → Mock) with its cards **due** today,
   the **new** ones open to you and the **locked** ones still held. **Topics** is what you know:
   the topic tree (track → section → technique), each topic's status, the decks its cards live in
   and what it opens next. Pick a topic: its flow runs from its lessons to the interview notes
   they open, then the section's and the track's Mock, green where secure and dashed where still
   waiting, and **Learn this → unlocks that** says it in numbers. **Steps and waiting notes…**
   lists its steps in order, **You are here**, and why its notes wait.
6. **Organise decks, if you like.** Keep a deck per track, a deck per section inside it, and a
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

### Example

You add three Learning Quiz notes tagged `topic::networking::naming::dns`, and an Interview
Speaking note *Walk me through what happens when you open a website* with the same tag. The
practice note waits. A few days later the three lessons are secure: the note at the bottom says
*Practice open: dns (+1)*, and its question cards arrive with your new cards.

## Watch out

- **A note you already started is never held back**, unless you turn on **Also hold back notes I
  started**.
- **A note that opened is never locked again**, even when a lesson slips later.
- **Your own suspensions are left alone**: Study Path unsuspends only the cards it held.
- **Memory Stages still runs inside an opened note**: Full conversation opens after its Question cards.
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
| Practice notes never open | Their topic's lessons are not secure yet. Pick the topic under **Topics**: it says how many cards are still needed |
| A practice note opened at once | Its topic has no lessons (check the tag spelling), or you had started it |
| The map says the path starts here | Install or update **Interview Prep**, and turn on its two note types under **Study Path** (**Learning: Learning Quiz**, **Interview practice: Interview Speaking**) |
| *Nothing on the path yet* | Turn on Study Path for the course's note types, on its page, and tag your notes `topic::…` |
| Cards are suspended and you do not know why | In Browse, search `has-cd:omsp is:suspended`: those wait for Study Path. Unsuspending one opens it |
| **Organise decks** left some cards | A card in a [filtered deck](../glossary/README.md#filtered-deck) waits until you study that deck; a card with no track needs a track deck, or a topic whose words that deck's name spells; a topic two decks of one name match is skipped |
| *Your decks changed since the preview* | Press **Organise decks…** again and check the new list |

## Where

- *Tools → Omnia* → **Samples** → **Interview Prep** or **IELTS (Academic)**: the course's map, and
  its Study Path settings under **Note type features**.
- Search for *Study Path* in *Tools → Omnia* finds it on each course's page.
- **Note types with settings of their own**, at the end of **Interview Prep**'s Study Path settings: a
  [note type](../glossary/README.md#note-type) you added to Study Path or gave a role before. Switch it
  off or change its role there.
