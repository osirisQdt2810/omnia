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

You do not install them one by one. Omnia is a single add-on, and every feature sits on one
settings page with its own switch. Turn on what helps you; everything else stays out of your way.

![Omnia's settings page: Reviewing, Grading, AI, Editing, Samples & study and Progress](docs/images/readme/settings-home.png)

## Get started in 3 steps

1. **Install it.** In Anki, open **Tools → Add-ons → Get Add-ons…**, paste the code
   **`726991726`**, press **OK**, and restart Anki.
2. **Open it.** Choose **Tools → Omnia**. You see the categories above.
3. **Switch on a feature.** Click a category, then flip the switch on a feature's card. It works
   at once, with no restart. **Configure…** on the same card opens its options.

![The Reviewing category: each feature has a Configure button and an on/off switch](docs/images/readme/settings-reviewing.png)

Most features start switched off, and a feature that is off does nothing at all. The AI features
also need a provider key or a local engine; see [Setting up AI](#setting-up-ai).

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

*AI category.* Making good cards takes longer than studying them. With Smart Notes you type the
word, and Omnia writes the rest: a definition, the pronunciation, example sentences, a
translation, a cloze sentence, audio of every part, and a picture.

![The Smart Notes window: one row per field, each with its prompt, provider and voice](docs/images/readme/smart-notes-window.png)

**How to use it**

1. Set up a provider once in [AI settings](#setting-up-ai).
2. In **Tools → Omnia → AI**, switch on **Smart Notes** and press **Configure…**.
3. Pick your note type and its **base field** (usually `Word`).
4. For each field you want filled, switch on **Generate** and write a short prompt, such as
   `One natural example sentence using {{Word}}.` Not sure what to write? **✨ Auto-prompt**
   drafts every prompt for you. Press **Save**.
5. Add a note with only the word, then press the **✨** button in the editor (or
   `Ctrl+Shift+G`). To fill many notes at once, select them in the Browser, right-click and
   choose **✨ Omnia · Generate Smart Fields**.

![The ✨ button in Anki's Add window](docs/images/readme/smart-notes-editor-button.png)

**Example.** You type `resilient` and press ✨. A few seconds later the note has the
pronunciation `/rɪˈzɪliənt/`, the definition *able to recover quickly from difficult
situations*, the example *Children are often more resilient than adults think*, the cloze
*Children are often more r_______ than adults think*, the translation, the audio of the word and
of the example, and a small picture.

Good to know:

- **Some fields cost nothing.** A cloze is made from your own example sentence without asking
  the AI, and the free voices (`edge_tts`, `google_translate`) need no key.
- **Natural voices on your own computer.** Kokoro (English, American and British accents),
  Piper and VietTTS (Vietnamese) run offline once installed from AI settings.
- **Your edits are safe.** A field you wrote yourself is not overwritten unless you ask.
- **See how your fields build on each other.** The **Dependencies** view draws every field as a
  node, and an arrow says which field is made first: the word leads to its definition, the
  example sentence to its audio, cloze and translation. Drag between two fields to add an arrow,
  and press **▶ Preview gen order** to watch the order the fields will be filled in.

  ![The Dependencies view: each field is a node, arrows show which fields it is made from](docs/images/smart-notes-graph.png)

Full guide: [Smart Notes](docs/guidance/smart-notes/README.md).

### Note clippers: send any word to Anki from wherever you read

*Companion apps.* Most new words do not turn up in Anki. They turn up in an article, a PDF, an
email, a video's subtitles. By the time you open Anki and type them in, the word and the sentence
it came from are gone. The clippers fix that: select the word where you found it and send it to
Anki in one click, with its sentence. Smart Notes then writes the rest of the card.

There are two, and they work the same way:

- **Omnia Web Clipper**: a Chrome extension for any web page.
- **Omnia Desktop Clipper**: an app for macOS, Windows and Linux. It works over any program on
  your computer (a PDF reader, Word, an e-book app), and it can even read text that you cannot
  select, such as words in a picture or a scanned page.

Double-click a word, or drag across a phrase. A small pill with three buttons appears next to it:

![The Web Clipper's pill under a selected word: add, look up (with a 1 badge) and fix](docs/images/readme/web-clipper-pill.png)

- **(+) Add**: sends the word to Anki as a new note, with the sentence it came from. Smart Notes
  fills in the definition, the audio, the picture and the rest.
- **🔍 Look up** (Word Lookup): *is this word already in my collection?* The button already
  answers before you click it: a small number means you have that many cards for the word, and a
  faded button means you have none yet. Click it to see the note itself, with every field, and to
  play its audio or open it in Anki.
- **🪄 Fix** (Phrase Check): *is this sentence right?* You get each mistake as its own small fix,
  the reason behind a **Why?** button, and then the whole phrase rewritten. **Copy** it, or
  **Save to Anki** to practise it later.

![Word Lookup: the note for "resilient" that is already in the collection, with its fields](docs/images/readme/web-clipper-lookup.png)

![Phrase Check: "I am agree with you" becomes "I agree with you", with the reason](docs/images/readme/web-clipper-fix.png)

The Desktop Clipper shows the same three buttons and the same panels, but over any program instead of
inside Chrome.

**How to use it**

1. In Anki, go to **Tools → Omnia → AI → Smart Notes → Configure… → ⚙ Options → Integrations**.
2. Press **Install app** next to the Desktop Clipper, or **Set up…** next to the Web Clipper,
   and follow the steps on screen. (The Web Clipper asks you to load it once in Chrome's
   extensions page; the page that opens shows you how.)
3. The **(+)** button adds notes through **AnkiConnect**, a free add-on: install it with
   **Tools → Add-ons → Get Add-ons…** and the code **`2055492159`**, then restart Anki. The Web
   Clipper also needs AnkiConnect to allow the extension; the steps are on the
   [Web Clipper's page](https://github.com/osirisQdt2810/omnia-web-clipper#ankiconnect-setup-required).
4. For the 🪄 button, switch on **Phrase Check** in **Tools → Omnia → AI**. Word Lookup is always
   on.
5. Keep Anki open while you read. Double-click a word or drag across a phrase, and pick a button.
   In the Desktop Clipper you can also press `Ctrl+Shift+A` (`Cmd+Shift+A` on a Mac) to capture
   what you selected, or `Ctrl+Shift+O` (`Cmd+Shift+O`) and draw a box around text on screen.

**Example.** You are reading an article and meet *resilient*. You double-click it, and the 🔍
button shows a **1**: you already have this word. One click shows you its card, so you check the
meaning and keep reading. A line later you meet *ubiquitous*. Its 🔍 button is faded, so you press
**(+)**: a new note arrives in Anki with the word and its sentence, and Smart Notes fills in the
definition, audio and picture. Later you write *I am agree with you* in a reply, select it and
press 🪄: it suggests *I agree with you*, and **Why?** explains that *agree* is already a verb, so it
needs no *am*.

Each clipper has its own page:
[Omnia Web Clipper](https://github.com/osirisQdt2810/omnia-web-clipper) ·
[Omnia Desktop Clipper](https://github.com/osirisQdt2810/omnia-desktop-clipper).
Full walkthrough: [the user guide](docs/guide.md#5-installing-the-clippers).

### Memory Stages: cards that ask the way your memory needs today

*Reviewing category.* Anki's interval says how long it waited last time, not how well you know
the card today. Come back after six weeks away and every card still looks "mature". Memory
Stages looks at your chance of remembering each card **right now** (from FSRS) and asks the
question in the format that fits:

| Your memory of the card | How it is asked |
|---|---|
| new, or shaky | **choice**: pick the answer from four buttons |
| getting there | **cued**: a hint, such as the first letters (`g___ u_`) |
| strong | **produce**: type the answer from memory |

It works on **any note type**, with no template editing: you pick the field to recall, and a
panel under the card asks the question. Your answer grades the card, so a wrong click is graded
Again even if you press Good afterwards.

![A Phrasal Verbs card asked as multiple choice; the wrong pick is red and the right answer green](docs/images/readme/memory-stages-overlay-choice.png)

**How to use it**

1. Turn on FSRS in Anki (**Deck options → Advanced → FSRS**). Memory Stages works without it,
   but less precisely.
2. In **Tools → Omnia → Reviewing**, switch on **Memory Stages** and press **Configure…**.
3. Search for your note type and press **Add**.
4. Give each card template a role. The card where you really produce the answer is **Truth**;
   other cards about the note itself are **Core**.
5. Under **Answer overlay**, choose the **Answer field** (the thing you must recall). Leave the
   other two at *(none)* to start. Press **Save**.

![Memory Stages settings: a Phrasal Verbs note type with its answer field set](docs/images/readme/memory-stages-settings.png)

**Example.** A *Phrasal Verbs* note shows the meaning *to stop trying to do something*, and you
must recall `give up`. On day one you get four buttons: *give up*, *give in*, *take up*,
*find out*. After a long break you get a hint, *g___ u_*. Once you know it well, you get an
empty box and type it yourself.

Memory Stages can also keep "extra" cards (synonyms, antonyms, word family) locked until you
know the main card well, and unlock a few each day.

Full guide: [Memory Stages](docs/guidance/memory-stages/README.md).

### Hands-free review that still grades you honestly

*Reviewing and Grading categories.* Three features work together:

- **Auto Flip** turns the card over and answers it for you on a timer, after the card's audio
  has finished. Good for listening practice, or for reviewing on the move.
- **Typing Accuracy** grades a typed card from how much you got right, so a near miss is not
  the same as a blank.
- **Grading Status** puts a small label in the corner of the card that tells you which feature
  will grade this card, and how.

![A typed answer with one missing letter, graded Good by Typing Accuracy; the label explains why](docs/images/readme/grading-status-typed-answer.png)

**How to use it**

1. In **Tools → Omnia → Reviewing**, switch on **Auto Flip**. Its **Configure…** sets how many
   seconds the question and the answer stay on screen.
2. Start reviewing and press **Ctrl+J** to start Auto Flip (it starts paused each time Anki
   opens). Press it again to pause.
3. In **Grading**, switch on **Typing Accuracy** for cards where you type the answer (for
   example Anki's *Basic (type in the answer)*). Grading Status is on already.
4. Hover over or click the label in the card's corner to see each feature's reason.

**Example.** The card asks for the word meaning *to make someone extremely interested*. You type
`fasinate`. That is 89% right, so Typing Accuracy grades it **Good**, whichever button you or
Auto Flip press. Type `fasc` instead and it is graded **Hard**.

Full guides: [Typing Accuracy](docs/guidance/typed-accuracy/README.md) ·
[Grading Status](docs/guidance/grading-status/README.md).

### Voice Answer: say the answer out loud

*Reviewing category.* Speaking is a different skill from recognising. Voice Answer lets you say
your answer instead of typing it. Your speech is turned into text **on your own computer**: no
account, no key, and nothing is sent anywhere.

- On a card with a typing box, your words go into the box and the card is answered, just as if
  you had typed them.
- On a speaking card, the back shows what you said under the model answer, with each key point
  you covered ✓ or missed ✗.

![After speaking: "You said:", 3 of 4 key phrases, and the one that was missed](docs/images/readme/voice-answer-speaking-card.png)

**How to use it**

1. Open [AI settings](#setting-up-ai) → **Native runtimes** and switch on
   **Speech recognition (faster-whisper, local)**. It installs once (about 250 MB).
2. In **Tools → Omnia → Reviewing**, switch on **Voice Answer**.
3. During review, press **Ctrl+Shift+R** (or click 🎤 in the card's corner), speak, and press it
   again. The first time, the speech model downloads; after that it works offline.
4. For speaking cards, add a `KeyPhrases` field to the note and list the points to cover,
   separated by `||`.

**Example.** The card asks *Describe your morning routine.* The key phrases are
`wake up || have breakfast || take the bus || listen to a podcast`. You say "I wake up around
seven, eat breakfast quickly and then I take the bus to work". The back shows **3/4 key phrases
(75%)**, with *listen to a podcast* marked as missed.

Full guide: [Voice Answer](docs/guidance/voice-answer/README.md).

### Sample Library: a ready-made vocabulary deck with a study guide

*Samples & study category.* Designing a good note type takes days. The Sample Library installs a
finished one in one click: its fields, its card designs, the Smart Notes setup that fills it,
and a guide that explains what each card is for and how to review it.

**AnkiVocabulary** is the first sample: an English vocabulary note type with three cards per
word. *word2mean* (hear the word, recall its meaning), *mean2word* (type the word from its
meaning) and *wordweb* (synonyms, antonyms and word family, unlocked once you know the word).

![The Sample Library with the AnkiVocabulary study guide](docs/images/readme/sample-library-ankivocabulary.png)

**How to use it**

1. In **Tools → Omnia → Samples & study**, press **Configure…** on **Sample Library**.
2. Select **AnkiVocabulary** and press **Install**. Read the summary and confirm.
3. Restart Anki, so Smart Notes picks up the sample's helper tools.
4. Switch on **Smart Notes** and **Memory Stages**, and set up a provider in
   [AI settings](#setting-up-ai).
5. Add a note with only the **Word** field, for example `thrive`, and press ✨.

Installing never deletes a field, a card type or a note. The guide can be read in English or
Vietnamese.

Full guide: [Sample Library](docs/guidance/sample-library/README.md).

### Cultivation: see your level grow

*Progress category.* Hundreds of reviews a week can still feel like standing still. Cultivation
turns them into a level you can watch: an estimate of how many English words you can actually
recall today, shown as a CEFR level (A1 to C2) and as a cultivation realm (Luyện Khí, Trúc Cơ,
Kim Đan, …). It goes up as you learn and slowly down if you stop. It only reads your
collection; it never changes a card.

![Cultivation: 15 words recalled so far, level A1, with today's gain and streak](docs/images/readme/cultivation-vocabulary.png)

**How to use it**

1. In **Tools → Omnia → Progress**, switch on **Cultivation**. Today becomes your start day.
2. Study as usual.
3. Press **Configure…** on its card to open the window: your level, today's change, your
   streak and a history chart.

**Example.** After your first session the window reads *A1 · Luyện Khí*, *15 words*,
*1,485 to go* until *A2 · Trúc Cơ* at 1,500 words. Each word counts by how likely you are to
recall it right now, so a word you typed from memory counts more than one you only recognised.

If you also practise coding problems, Cultivation can show a second level, a rating like
LeetCode's, from the companion `dsa-journey` repository.

Full guide: [Cultivation](docs/guidance/cultivation/README.md).

---

## Also included

- **Display Interval**: shows on the answer side when you will see the card again.
- **Overdue Guard**: a card you left for months cannot jump straight to a long interval with one
  lucky answer.
- **Audio Speed**: separate playback speeds for the front and the back of a card, with
  shortcuts.
- **Note Maintenance**: tidy text your notes already contain (remove IPA, reformat lists,
  find and replace), with a preview first. No AI, no network.
- **Sync**: copy the decks you choose straight from one of your computers to another, with
  their media and your Omnia settings, without AnkiWeb or export files.
  [Sync guide](docs/guidance/sync/README.md).

---

## Setting up AI

Smart Notes and Phrase Check need a language model, and the voice features need a voice. Every
AI feature shares one window: **Tools → Omnia → AI → AI settings** (top right).

![AI settings, Keys tab: one card per provider](docs/images/readme/ai-settings-keys.png)

1. **🔑 Keys**: fill in the card of the provider you use (for example a Gemini or OpenRouter
   API key) and press **Save**. Keys stay on this computer and are never synced.
2. **Text**, **Image**, **Sound**: choose the default model and voice. Type something under
   **Test playground** and press **Run test** to check it works.
3. **Native runtimes**: optional engines that run on your own computer, such as offline voices
   and speech recognition. Switch one on to install it, off to remove it.

![AI settings, Native runtimes tab: audio codec, speech recognition, Kokoro, Piper and VietTTS](docs/images/readme/ai-settings-native-runtimes.png)

Running models on a machine of your own instead of a paid service? See
[Self-hosted models](docs/guidance/local-server/README.md).

Full guide: [AI settings](docs/guidance/ai-settings/README.md).

---

## Reference

- **Install**: from AnkiWeb with the code `726991726` (above), or from an `.ankiaddon` file with
  **Tools → Add-ons → Install from file…**. Requires Anki 25.09 or newer on macOS, Windows or
  Linux. Details: [Reference → Install](docs/reference.md#install).
- **Where your settings live**: feature settings are stored in your collection and sync through
  AnkiWeb with it. API keys stay in a local file on each computer and never sync.
  Details: [Reference → Where your settings and data live](docs/reference.md#where-your-settings-and-data-live).
- **Every feature, step by step**: [the user guide](docs/guide.md) and the
  [feature guides](docs/guidance/README.md).
- **Something looks wrong?** Each feature guide ends with a *When it looks wrong* table. Omnia's
  log is in **Tools → Add-ons → Omnia → View Files → `user_files/omnia.log`**.
- **Report a bug or ask a question**: [GitHub issues](https://github.com/osirisQdt2810/omnia/issues).
- **For developers**: installing from source, the architecture and the coding standards are in
  [Reference → For developers](docs/reference.md#for-developers).
