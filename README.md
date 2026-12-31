<div align="center">

# Omnia

**Speak your answers. Let AI fill your notes. Study with note types made for the job.**

[![CI](https://github.com/osirisQdt2810/omnia/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/osirisQdt2810/omnia/actions/workflows/ci.yml)
[![Anki](https://img.shields.io/badge/Anki-25.09%2B-brightgreen)](https://apps.ankiweb.net/)
[![platforms](https://img.shields.io/badge/platforms-macOS%20|%20Windows%20|%20Linux-lightgrey)](docs/reference.md#install)
[![AnkiWeb](https://img.shields.io/badge/AnkiWeb-726991726-blue)](https://ankiweb.net/shared/info/726991726)

</div>

One Anki add-on, many study features. Switch on the ones you want from one settings page; the rest
cost you nothing. English and Tiếng Việt.

- [Samples: beautiful note types, ready to study](#samples-beautiful-note-types-ready-to-study)
- [Voice Answer: say it instead of typing it](#voice-answer-say-it-instead-of-typing-it)
- [Smart Notes: type one word, get the whole note](#smart-notes-type-one-word-get-the-whole-note)
- [Omnia Assistant: just ask](#omnia-assistant-just-ask)
- [Memory Stages: cards that grow with your memory](#memory-stages-cards-that-grow-with-your-memory)
- [Grades you earned](#grades-you-earned)
- [Sync: only the decks you choose](#sync-only-the-decks-you-choose)
- [Cultivation: see your level grow](#cultivation-see-your-level-grow)
- [Everything else](#everything-else)

## Get started in 3 steps

1. **Install it.** In Anki, open **Tools → Add-ons → Get Add-ons…**, paste the code
   **`726991726`**, press **OK**, and restart Anki.
2. **Open it.** Choose **Tools → Omnia**. Every feature is listed in the sidebar, and the overview
   shows how each one is set up.
3. **Switch on a feature.** Flip its switch on the overview. It works at once, with no restart.
   Pick the feature to open its page: its options, the **(i)** beside its name that explains it,
   and **Guide** for its full guide.

Most features start switched off, and a feature that is off does nothing at all. The AI features
also need a provider key or a local engine: see [Setting up AI](#setting-up-ai).

---

## Samples: beautiful note types, ready to study

![Four sample cards: AnkiVocabulary, and IELTS Reading, Writing and Speaking](docs/images/ankiweb/samples.png)

Install one in a click. Fields, templates, styling, AI prompts and a study guide come with it, and
an update never deletes your fields or notes.

### AnkiVocabulary

A word from meaning to usage, with synonyms, word family, examples and audio.

| The word and all it means | Its synonym, its opposite, its family |
|---|---|
| ![The back of a vocabulary card: meaning, pattern, examples, synonyms and opposites](docs/samples/ankivocabulary/images/03-word2mean.png) | ![A card that asks for a synonym, an opposite and a word of the family](docs/samples/ankivocabulary/images/08-wordweb-cued.png) |

### IELTS (Academic)

Listening, Reading, Writing and Speaking, from single skills to exam cards on the clock. An exam
card opens once its skill is solid.

| Listening | Reading | Speaking |
|---|---|---|
| ![A Listening lesson: a form filled in while the conversation plays](docs/samples/ielts/images/02-fill-in.png) | ![A Reading lesson: the sentence that says the same is marked in the passage](docs/samples/ielts/images/06-find-the-sentence.png) | ![A Speaking lesson: the examiner asks, and the card listens to the answer](docs/samples/ielts/images/20-talk-1.png) |

### Movie Listening

A film or podcast you have, cut into scenes. Say a line after the actor and see how close you were:
its words, its sounds and its pace, and the one thing to improve first.

![A film's line said after the actor: 82%, with the words, sounds and pace compared, and what to improve first](docs/images/ankiweb/movie-listening.png)

- **Subtitles**: read along; click a word for its meaning in that line.
- **Dictation** and **Fill in**: write what you hear.
- **Quiz**: a few questions on what people mean, with a hint and the reason why.
- **Chat**: talk about the scene with the Assistant, and see your sentence said better.

Recording a line, a word's meaning and Chat need Omnia on a computer. The rest works on AnkiDroid and AnkiMobile too.

### Dictation Notebook

A picture hangs over a cassette player; the tape says a few short sentences, and you write them in the
notebook beside it. At first only the key phrases are blank. Once a tape is *Good*, it asks for every word.

![A picture over a cassette player, and a notebook with two finished lines, a wrong word in red and blanks still to fill](docs/images/ankiweb/dictation-notebook.png)

- **Word by word**: a wrong word turns red and says what is wrong with it, never the word itself.
- **What counts**: *he's* and *he is*, *2* and *two*, *harbour* and *harbor* are the same; a missing *-s* is not.
- **Add tapes…**: makes tapes from listening notes you have, and shows where their text and sound differ.

It plays on AnkiDroid and AnkiMobile too, without Omnia.

**[The Sample Library's guide →](docs/guidance/sample-library/README.md)**

## Voice Answer: say it instead of typing it

![Voice Answer listening, the key phrases found in an answer, and the pronunciation check](docs/images/ankiweb/voice-answer.png)

- **Hands-free.** It listens when the card opens, tells you *Correct* or *Not quite*, and moves on.
- **Works on any card.** Short answers are matched word by word, by spelling and by sound; long ones
  by the key phrases you covered.
- **Keeps you talking.** Before the next card, say a synonym, then an antonym, while the fields stay
  hidden.
- **Pronunciation check.** See which words were heard and which were not.

Use a cloud speech model, or a free one on your own computer.

**[Full guide →](docs/guidance/voice-answer/README.md)**

## Smart Notes: type one word, get the whole note

![The dependency graph: Word leads to Definition, Example, Synonyms, Picture and audio](docs/images/ankiweb/smart-notes.png)

Definitions, examples, translations, pictures and audio, written by the AI model you choose.

- **You draw the order.** In the dependency graph, each field waits for the ones it reads, so the
  example fits the definition and the audio reads the example.
- **AI only when needed.** Free tools, such as hiding a word in its own sentence, run first.
- **One note or a thousand.** Fill notes as you add them, or select them in the Browser.

**[Full guide →](docs/guidance/smart-notes/README.md)**

### Capture words where you read

![The web clipper: looking a word up, and Phrase Check correcting a sentence](docs/images/ankiweb/clippers.png)

Select a word in the browser or on the desktop: the **clippers** say whether you already have it and
send it to Anki, where Smart Notes fills the rest. Select a sentence, and **Phrase Check** lists each
mistake with its reason, or **Translate** shows it in your own language.

**Full guides →** [Clippers](docs/guidance/clippers/README.md) · [Phrase Check](docs/guidance/phrase-check/README.md)
· [Translate](docs/guidance/translate/README.md)

## Omnia Assistant: just ask

![The Assistant answering a question, with numbered sources](docs/images/ankiweb/assistant.png)

*"Which words do I keep forgetting?" "How do these two features work together?"* It reads Omnia's
guides and, if you allow it, your decks and cards. Those answers show their sources, and it never
changes anything.

**Ask while you review.** One key opens it beside the card. Select a word, or press a saved question
such as *How do these synonyms differ?*, and read the answer without leaving the card.

**[Full guide →](docs/guidance/assistant/README.md)**

## Memory Stages: cards that grow with your memory

![The same card as four options, then a hint, then a typing box](docs/images/ankiweb/memory-stages.png)

A new card asks you to pick the answer, later to recall it from a hint, and at last to type it.
Omnia chooses from how well you remember the card right now. Cards of a note can also open in order:
word, then meaning, then usage.

**[Full guide →](docs/guidance/memory-stages/README.md)**

## Grades you earned

![Grade bands, a typed answer graded Good, a spoken one graded Hard, and a late card kept close](docs/images/ankiweb/grading.png)

Pressing *Good* out of habit makes you forget. Omnia sets the grade from what you really did.

- **Typed or picked**: Answer Grading sets the grade from how much you got right and, for a choice,
  how fast.
- **Spoken**: Voice Answer grades what you said, by the words or key phrases you covered, how soon
  you started and how much you hesitated.
- **Your bands**: you decide what counts as Hard, Good or Easy.
- **Overdue Guard**: one lucky *Good* on a card you left for weeks no longer sends it months away.
- **Always explained**: a label shows the grade you are about to get, and why.

**Full guides →** [Answer Grading](docs/guidance/answer-grading/README.md) ·
[Overdue Guard](docs/guidance/overdue-guard/README.md) · [Grading Status](docs/guidance/grading-status/README.md)

## Sync: only the decks you choose

![Sync: the other computer's ID and code, then the list of its decks](docs/images/ankiweb/sync.png)

Copy decks, media, note types and Omnia settings straight from one computer to another: no export
file, no cloud. Type an ID and a code, pick, copy. A backup is made first, and API keys never travel.

**[Full guide →](docs/guidance/sync/README.md)**

## Cultivation: see your level grow

![Cultivation: 15 words recalled so far, level A1, with today's gain and streak](docs/guidance/cultivation/images/vocabulary.png)

Your reviews become a level you can watch: how many English words you can recall today, as a CEFR
level (A1 to C2) and a cultivation realm. It only reads your collection.

**[Full guide →](docs/guidance/cultivation/README.md)**

## Everything else

- **Auto Flip**: turns cards and answers for you after a delay, once the audio ends.
  [Guide](docs/guidance/auto-flip/README.md)
- **Audio Speed**: plays audio faster or slower, set apart for front and back.
  [Guide](docs/guidance/audio-speed/README.md)
- **Display Interval**: shows when the card comes back, on the answer side.
  [Guide](docs/guidance/display-interval/README.md)
- **Note Maintenance**: cleans up fields in bulk, and shows every change before it is made.
  [Guide](docs/guidance/note-maintenance/README.md)

The samples bring features of their own, such as Study Path, Idea by Idea and Band Estimate. All of
them are in [the feature guides](docs/guidance/README.md).

---

## Setting up AI

Smart Notes, Phrase Check and Translate need a language model, and the voice features need a voice. Every AI
feature shares one window: **Tools → Omnia → AI → Settings** (top right).

![Settings, Keys tab: one card per provider](docs/guidance/ai-settings/images/keys.png)

No cloud account? **Local models → omnia-infer (local) → Install** puts a small language model on
this computer, on the CPU or the GPU.

**[Full guide →](docs/guidance/ai-settings/README.md)** · Running models on a machine of your own?
See [Self-hosted models](docs/guidance/local-server/README.md).

---

## Reference

- **Install**: from AnkiWeb with the code `726991726`, or from an `.ankiaddon` file. Anki 25.09 or
  newer, on macOS, Windows or Linux. [Details](docs/reference.md#install).
- **Your settings and keys**: feature settings sync with your collection; API keys stay on each
  computer. [Details](docs/reference.md#where-your-settings-and-data-live).
- **Every guide**: [the feature guides](docs/guidance/README.md) (the same pages open in Omnia from
  each card's **(i)** → **Details →**).
- **Something looks wrong?** Each guide ends with a *When something looks wrong* table. Omnia's
  log: **Tools → Add-ons → Omnia → View Files → `user_files/omnia.log`**.
- **Bugs and questions**: [GitHub issues](https://github.com/osirisQdt2810/omnia/issues).
- **For developers**: [Reference → For developers](docs/reference.md#for-developers).
