# Omnia — All-in-One Toolkit

One Anki add-on, many independent feature plugins. Tick a plugin on in the settings dialog and
that feature turns on; leave it off and it costs you nothing.

Open it from **Tools → Omnia**.

## What's in it

| Plugin | What it does |
|---|---|
| **Auto Flip** | Advances question → answer → grade after a delay you choose, waiting for the card's audio to finish first. |
| **Answer Grading** | Grades the answer you give: a typed card Again/Hard/Good/Easy from how accurately you typed it, and an option you click or a template's own quiz from the share you got right and how long it took. Typing and Choice stats on the Statistics screen. |
| **Voice Answer** | Say the answer instead of typing it: speech is recognised on your own computer (offline, free) and goes into the typing box so Answer Grading grades it, or is shown on the back with the key phrases you covered. Optional meaning check and AI feedback. |
| **Display Interval** | Shows the next interval on the answer side — and reflects the grade your typing is about to produce, not an ungraded Good. |
| **Memory Stages** | Works with any note type: each card is asked as a choice, a cue (a hint with the answer's letters partly shown) or typed, from how well it is remembered right now; at the typing stage it can ask from another field (an example instead of the definition) or play other audio. Cards open in a chain (word → meaning → usage), each when the one before is secure. Answer Grading grades what you click, type or say. |
| **Overdue Guard** | Caps the grade on a card you left sitting for months, so one lucky answer does not send it away for a year. |
| **Grading Status** | A small label in the reviewer's bottom bar, after Edit, naming the features that will change this card's grade, and on the answer side the grade it is about to get and why. |
| **Conversation View** | For interview decks that spread one conversation over many notes: a 💬 button on the card opens the whole conversation step by step — each question and its model answer, the current step highlighted, how well you know each step — with the card's own answer hidden until you ask for it. Practise the whole conversation aloud with Voice Answer and see the key phrases you missed; a mock interview shows its scenario, rubric and pushbacks. Comes with the Interview Speaking sample; turn it on for any other note type in the Sample Library. |
| **Step-through** | For long interview answers: the card asks one part at a time on its front — pick it, from a cue, typed or said — reveals each part with its score and its own audio clip, then grades the card from its parts, weighted by their length; the back shows the answer part by part with what you said and the key phrases you missed. Works without Omnia too (the arrow key walks the parts). Comes with the Interview Speaking sample. |
| **Study Path** | For interview prep across two note types: practice notes open once their topic's lessons are secure and the Mock card once the practice is, a few a day, with a map of every track and topic, the next unlock, your streak, and a dry-run Organise decks that moves cards into their stage decks, practice beside its topic's lessons. Comes with the Interview Prep sample. |
| **Wordweb by voice** | For the AnkiVocabulary sample's wordweb card: after the definition plays, it asks the synonym, the opposite and the word family aloud, one blank after another, hears each word you say with Voice Answer, and grades the card from what you said. Comes with the AnkiVocabulary sample. |
| **Band Estimate** | For the IELTS Writing and Speaking samples' Exam cards: after you rate yourself, an AI model estimates your band for each criterion, says why, and names up to three things to fix. Speaking is heard with Voice Answer and gets no Pronunciation band. An estimate, not an official score; it never grades the card. Comes with the IELTS (Academic) sample. |
| **Typed Answers** | Choose the key that submits an answer you type: Enter, Tab or Ctrl/⌘+Enter, in every box an answer is typed in. |
| **Word Sound** | A small speaker beside any word a card template asks for: tap it to hear the word. A sound that does not exist yet is made with your default voice and kept for every other card. The AnkiVocabulary sample's word lists use it. |
| **Audio Speed** | Separate playback speeds for the front and the back, with shortcuts to nudge either side. |
| **Note Maintenance** | Batch, deterministic clean-up of text your notes already contain — strip IPA, reformat synonyms, find-and-replace across fields — with a diff preview before anything is written. No AI, no network. |
| **Smart Notes** | Fills note fields with an LLM or TTS — definitions, examples, cloze, images, audio — with a dependency graph so each field waits for what it reads. |
| **Word Lookup** | Answers "is this word already in my collection?" for the companion web and desktop clippers. |
| **Phrase Check** | Corrects a phrase you select in a clipper: every mistake as its own card with its own reason, then the sentence rewritten with the changes marked. |
| **Cultivation** | Your English level as CEFR (A1–C2) from what your Anki cards show you can recall, named as a cultivation realm, rising with practice and falling with neglect. Read-only on your collection. |
| **Sample Library** | Ready-made note types — fields, card templates, styling and their Smart Notes setup — installed in one click, each with a guide to how its cards are meant to be studied. Never deletes a field or a note. Always there: Samples in the settings' sidebar lists every sample, and a sample's own features (Conversation View) are turned on per note type in its pane, or added to any installed sample's note type from Features. |

## New in 0.5.0

- **Voice Answer, scored.** A spoken answer gets a graded score from 0 to 1 instead of a plain
  pass or fail, matching tolerates hesitations and self-corrections, and a single-word key
  phrase is no longer rescued by a near meaning. The Pronunciation check hears the sounds you
  made.
- **Voice Answer settings, reorganised.** Settings follow the order you meet them, are set per
  note type and per card, keep the advanced ones folded away, and grading is one switch.
- **Grading order: the last grader wins.** When several graders measure an answer, the last one
  in your order decides, and each card type can have its own order. Display Interval keeps
  Anki's time on a button a grader lowers.
- **Memory Stages journey preview** answers with Again/Hard/Good/Easy, and its same-day and
  sub-day waits match Anki.
- **Note type settings per card**, with full copies, and the check opens as a side panel.
- **Smart Notes**: one "Generate Smart Fields…" action, stricter synonym and antonym lists, image
  fields that chain the text model into the image model, and long jobs that stop cleanly when the
  profile closes.
- **AnkiVocabulary 1.7–1.8**: one Synonyms/Antonyms field with 3–5 weighted items, synonyms facing
  the antonyms, and one HTML5 audio field per clip that the templates play themselves.
- **Keys** installs models, Local models is a catalog showing each model's speed, and local
  models run on omnia-infer 1.1.

## New in 0.4.0

- **Memory Stages, redesigned.** Each card is asked as a choice, a cue or typed, worked out from
  how well it is remembered right now; at the typing stage it can ask from another field or play
  other audio, picked from lists you build per card template. Cards open in a chain, one after
  another, and a preview walks one note through its whole journey, review by review.
- **Answer Grading** (was Typing Accuracy) grades clicks and template quizzes too, with their own
  bands and a deduction for slow answers; one grader per answer, in an order you can change per
  note type.
- **Voice Answer per card**: tick the cards of a note type it should listen on, choose each
  card's key phrases, and decide whether word forms count as the same word. It listens a moment
  after the question's audio ends.
- **Settings per note type** for Auto Flip, Audio Speed, Voice Answer, Answer Grading and
  Overdue Guard: view a note type's values, then Edit only what should differ.
- **Clippers** have their own page: four switches per clipper, and Phrase Check works on any
  note type (a test panel, rules per note type, and "Fix phrases…" in the Browser).
- **Local models** (omnia-infer 0.13–0.14): each GPU can run its own process, and a gateway can
  place models on a second machine.

## New in 0.3.1

- **The Assistant's history, tidier.** The open conversation's title sits in the header beside
  icon buttons for the guide, a bookmark, History and a new conversation. History opens as a
  small list over the page, with a search box and a Bookmarked group; a bookmarked conversation
  is never removed to make room. The collection switches and the model are chips under the
  question box.
- **Local models take several requests at once** (omnia-infer 0.10): a model answers requests
  together up to its own limit instead of one by one, and a model on a card shared with a vLLM
  model is loaded instead of being refused.

## New in 0.3.0

- **Local models, simpler.** Every model you install is ready to use: it loads when a feature
  first asks for it and unloads when idle. Each model shows its real context window, and each
  endpoint card takes one key.
- **The Assistant holds a conversation.** It remembers what you said earlier, understands
  follow-up questions, keeps several saved conversations, and shows when it is thinking.
- **Overdue Guard trusts the answers you tick** (typed and spoken by default, choices optional)
  and caps Hard at a multiple of the old interval.
- **Voice Answer** grades by bands you can tune, and lets you pick the model that compares
  meanings.
- **Memory Stages and Note Maintenance save as you go**, with Undo, like every other pane.
- **Guides show every card.** Each sample and Memory Stages guide shows every card type with its
  own picture and how to study it; a number that comes from a setting says so, and shows your own
  value when you changed it. Each feature has its own Terms page, with pictures for hard terms.
- **Smart Notes** shows a readable preview of what a field will receive.
- **Fixes:** the local llama.cpp model starts without a hand-set path; Windows can install it;
  Auto-detect is a voice choice, not a provider.

## New in 0.2.0

- **A new settings window.** A sidebar lists every feature; each opens as its own pane with a
  live preview, its guide in tabs (English | Tiếng Việt), and changes that apply as you make them,
  with Undo. Every setting that is not obvious has an ⓘ that explains it.
- **Omnia Assistant.** Ask a question in plain words and get an answer grounded in Omnia's guides,
  your card templates and, if you allow it, your notes, with each source cited.
- **Voice Answer on any card.** Answer any card by voice, hands-free with
  Auto mode, and see a word-by-word **Pronunciation check** of what the speech model heard.
- **Local models with omnia-infer.** Install Omnia's local model server from Local models,
  then add it in Keys with the address and key it shows, like any other endpoint. Each model runs
  in a CPU or GPU mode, and each feature picks its own model in its own pane.
- **Samples** show a short note of what changed before you update one.
- **Sync** can set up Tailscale from its pane, so two computers on different networks can reach
  each other.

## Sync — two computers, a few decks, no export files

**New in 0.1.0.** If you study on a laptop and a desktop, you already know the problem: AnkiWeb
syncs everything or nothing, and a large collection is not something you want on both machines.

Omnia copies **the decks you choose** from one computer to the other, over your own network, with
their media, their note types and your Omnia settings. No export file, no USB stick, no cloud in
between.

It works the way you would expect a remote-desktop tool to. Each computer shows an **ID** and an
**access code** — two short numbers. Type the other machine's two numbers into yours and it lists
what that machine holds: its deck tree with card counts, its note types, its configured features.
Pick what you want and press Copy.

- **It runs in the background.** Close the window and carry on studying. The Sync button fills up
  as it goes, and hovering it tells you how far along and roughly how long is left.
- **Nothing is copied over quietly.** Before it starts, you are told which decks and note types
  already exist on this computer — and which note types have the same name but *different fields*,
  which is the one case where something you already have could change. You choose what happens to
  a note that exists on both machines: leave yours alone, or replace it.
- **A backup is taken first**, into Anki's own backup folder, so it appears in Anki's own restore
  list.
- **The other machine is read-only.** It can be asked what it has and asked for a copy; nothing
  you send it can change anything on it.
- **Nothing is shared until you switch it on.** A fresh profile shares nothing and is not even
  given an access code until you open the panel. Five wrong codes and a machine stops answering
  for a minute.
- **API keys never travel.**

## Smart Notes, briefly

A field is filled by an ordered **chain of tools**, and the model is the last resort rather than
the first. `cloze` hides a word in its own example sentence for free; `cloze_audio` speaks that
sentence with the answer replaced by silence or a beep, and never speaks the answer; `ai` runs
only when the free tools decline. You can also describe a tool in plain words and have one
written for you — you read the code and run it before it is ever saved.

Providers: OpenAI, Anthropic, Gemini (API and Vertex), DeepSeek, Groq, OpenRouter, Ollama for
text; Google, OpenAI, ElevenLabs and a bundled offline voice for speech.

## Phrase Check — what is wrong with this sentence, and why

Select a phrase anywhere you are reading or writing, press the wand in the clipper, and Omnia
answers with a **list** of small fixes rather than a corrected paragraph. Each one is its own
card — what you wrote, what to write instead, and an Explanation button with the reason — and
below them the whole phrase rewritten with the changed words marked.

That shape is deliberate. "Your sentence should be X" teaches nothing, and one paragraph
explaining six unrelated problems is read by nobody.

Two registers, because the same sentence is wrong in different ways depending on whether it is
being said or written: *"I ain't got none"* is a mistake in an essay and ordinary in
conversation. The panel asks, and you can switch without losing your place.

Answers are remembered, so coming back to a phrase costs nothing. Nothing is written to your
collection — it only reads what you selected.

## Companion clippers

Two optional browser/desktop helpers capture a word and its sentence from anything you are
reading and send it to Anki, where Smart Notes fills the rest of the card in. They ask Word
Lookup first, so you can see whether the word is already in your collection before you add it
again — and the same selection can go to Phrase Check instead, if what you want is not "do I
have this?" but "is this right?".

## Requires

Anki 25.09 or newer. Nothing to install separately — third-party dependencies ship inside the
add-on, and the offline voice downloads itself on first use.

## Source, issues, and the full documentation

<https://github.com/osirisQdt2810/omnia>
