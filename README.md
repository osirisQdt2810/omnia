<div align="center">

# Omnia

**One Anki add-on, many study features. Switch on the ones you want from one settings page.**

[![CI](https://github.com/osirisQdt2810/omnia/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/osirisQdt2810/omnia/actions/workflows/ci.yml)
[![Anki](https://img.shields.io/badge/Anki-25.09%2B-brightgreen)](https://apps.ankiweb.net/)
[![platforms](https://img.shields.io/badge/platforms-macOS%20|%20Windows%20|%20Linux-lightgrey)](docs/reference.md#install)
[![AnkiWeb](https://img.shields.io/badge/AnkiWeb-726991726-blue)](https://ankiweb.net/shared/info/726991726)

</div>

## What Omnia is

Omnia adds study features to Anki: cards that fill themselves in from one word, questions that
change with how well you remember a card, hands-free review that still grades you honestly,
answers you can say out loud, and more.

It is a single add-on. Every feature sits on one settings page with its own switch: turn on what
helps you, and everything else stays out of your way.

![Omnia's settings: the sidebar lists every feature; the overview shows how each one is set up](docs/guidance/images/settings-home.png)

## Get started in 3 steps

1. **Install it.** In Anki, open **Tools → Add-ons → Get Add-ons…**, paste the code
   **`726991726`**, press **OK**, and restart Anki.
2. **Open it.** Choose **Tools → Omnia**. Every feature is listed in the sidebar, and the overview
   shows how each one is set up.
3. **Switch on a feature.** Flip its switch on the overview. It works at once, with no restart.
   Pick the feature to open its page: its options, the **(i)** beside its name that explains it,
   and **Guide** for its full guide.

![A feature's page: its switch at the top, its options below](docs/guidance/auto-flip/images/01-pane.png)

Most features start switched off, and a feature that is off does nothing at all. The AI features
also need a provider key or a local engine: see [Setting up AI](#setting-up-ai).

---

## The standout features

- [Smart Notes: a whole card from one word](#smart-notes-a-whole-card-from-one-word)
- [Note clippers: send any word to Anki from wherever you read](#note-clippers-send-any-word-to-anki-from-wherever-you-read)
- [Memory Stages: cards that ask the way your memory needs today](#memory-stages-cards-that-ask-the-way-your-memory-needs-today)
- [Hands-free review that still grades you honestly](#hands-free-review-that-still-grades-you-honestly)
- [Voice Answer: say the answer out loud](#voice-answer-say-the-answer-out-loud)
- [Sample Library: a ready-made vocabulary deck with a study guide](#sample-library-a-ready-made-vocabulary-deck-with-a-study-guide)
- [Cultivation: see your level grow](#cultivation-see-your-level-grow)

### Smart Notes: a whole card from one word

*AI category.* Type the word and press ✨: Omnia writes the rest of the card, from the definition,
pronunciation, examples, translation and cloze to the audio of every part and a picture.

![The Smart Notes window: one row per field, each with its prompt, provider and voice](docs/guidance/smart-notes/images/window.png)

**[Full guide →](docs/guidance/smart-notes/README.md)**

### Note clippers: send any word to Anki from wherever you read

*Companion apps.* Select a word in a web page, a PDF or any other app, and one click sends it to
Anki with the sentence it came from. The same small pill tells you whether the word is already in
your collection, and fixes a sentence you wrote.

![The Web Clipper's pill under a selected word: add, look up (with a 1 badge) and fix](docs/guidance/clippers/images/pill.png)

**[Full guide →](docs/guidance/clippers/README.md)**

### Memory Stages: cards that ask the way your memory needs today

*Reviewing category.* Each card is asked the way your memory of it needs right now: four choices
while it is shaky, a hint as it gets stronger, typed with no help once you know it, sometimes from
an example sentence with the word hidden. A card can wait until another card of its note is
secure. It works on any note type, with no template editing.

![A vocabulary card asked as a choice of four words, its typing box hidden](docs/guidance/memory-stages/images/06-choice.png)

**[Full guide →](docs/guidance/memory-stages/README.md)**

### Hands-free review that still grades you honestly

*Reviewing and Grading categories.* **Auto Flip** turns cards over and answers them on a timer,
**Answer Grading** grades a typed answer by how much of it was right, and **Grading Status**
shows in Anki's bottom bar, after Edit, which feature decides the grade, and why.

![A typed answer with one missing letter, graded Good by Answer Grading; the label explains why](docs/guidance/answer-grading/images/03-graded.png)

**Full guides →** [Auto Flip](docs/guidance/auto-flip/README.md) ·
[Answer Grading](docs/guidance/answer-grading/README.md) ·
[Grading Status](docs/guidance/grading-status/README.md)

### Voice Answer: say the answer out loud

*Reviewing category.* Say your answer instead of typing it. Your speech is recognised on your own
computer, and on a speaking card the back shows which key points you covered and which you
missed.

![After speaking: "You said:", 3 of 4 key phrases, and the one that was missed](docs/guidance/voice-answer/images/05-result.png)

**[Full guide →](docs/guidance/voice-answer/README.md)**

### Sample Library: a ready-made vocabulary deck with a study guide

*Samples, under Samples & study in the sidebar of Omnia's settings.* Install a finished
note type in one click: its fields, its card designs, the Smart Notes setup that fills it, and a
guide to studying with it. The first sample, AnkiVocabulary, has three cards per English word.
**Features**, beside it, adds the note type features that several samples use (Conversation View) to
the note types of the samples you installed.

![A sample's pane in Omnia's settings: its status, its buttons and its note type features](docs/guidance/sample-library/images/02-pane.png)

**[Full guide →](docs/guidance/sample-library/README.md)**

### Cultivation: see your level grow

*Progress category.* Your reviews become a level you can watch: how many English words you can
recall today, as a CEFR level (A1 to C2) and a cultivation realm. It only reads your collection.

![Cultivation: 15 words recalled so far, level A1, with today's gain and streak](docs/guidance/cultivation/images/vocabulary.png)

**[Full guide →](docs/guidance/cultivation/README.md)**

---

## Also included

- **Display Interval**: shows on the answer side when you will see the card again.
  [Guide](docs/guidance/display-interval/README.md)
- **Overdue Guard**: a card you left for months cannot jump straight to a long interval with one
  lucky answer. [Guide](docs/guidance/overdue-guard/README.md)
- **Audio Speed**: separate playback speeds for the front and the back of a card, with shortcuts.
  [Guide](docs/guidance/audio-speed/README.md)
- **Note Maintenance**: tidy text your notes already contain, with a preview first. No AI, no
  network. [Guide](docs/guidance/note-maintenance/README.md)
- **Sync**: copy the decks you choose straight from one of your computers to another, without
  AnkiWeb or export files. [Guide](docs/guidance/sync/README.md)
- **Assistant**: ask how Omnia's features work, or how they combine, and get an answer from these
  guides that says where it comes from; type the question or say it. While reviewing, press 💬 to ask
  about the card on screen: compare its synonyms, hear when natives use it, be quizzed.
  [Guide](docs/guidance/assistant/README.md)

---

## Setting up AI

Smart Notes and Phrase Check need a language model, and the voice features need a voice. Every AI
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
