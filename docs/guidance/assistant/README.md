# Assistant

The Assistant answers questions about Omnia's features, about your own decks and cards, and about
Anki, and says where each part of an answer comes from.

## What it does

- **Answers from Omnia's guides.** Ask how a feature works, where a setting is, or what happens
  when two features meet ("What happens if I use Memory Stages together with Auto Flip?"). Each
  part of the answer carries a numbered source; press it to read that part of the guide.
- **Knows your collection, if you let it.** With **Use my collection** on, it reads what your
  question needs from your Anki: the decks and note types you name, the deck selected in the deck
  list, the card you are reviewing, and which Omnia features act on them. So "When I study my
  *Longman Picture* deck with Typing Accuracy and Overdue Guard both on, what happens?" is answered
  for that deck. A part that comes from your collection carries a **C** source; press it to see
  exactly what was read.
- **Knows Anki.** A question about Anki itself (scheduling, FSRS, deck options, note types,
  filtered decks, sync) may get a paragraph marked *General Anki knowledge — not from Omnia's
  guides*, with links to Anki's own manual. Every model answers this way, whether it runs on your
  computer or online.
- **Stays on topic.** It answers only about Omnia and Anki. A question about anything else, or
  an attempt to change its rules, is refused before any model is asked, so it costs nothing.
- **Says when the guides don't say.** If no guide covers the question, it says so and offers the
  closest sections instead of guessing.
- **Takes a question by voice.** The microphone writes what you say into the box, for you to
  check and send. The Assistant never reads its answer aloud.

## Where

- *Tools → Omnia* → the speech-bubble button next to **Omnia** at the top of the sidebar, beside
  Sync. The window's title becomes *Omnia — Assistant*.
- The Assistant uses a language model. It picks one in this order:
  1. the model chosen under **Model**, at the top of the Assistant's pane;
  2. **omnia-infer (local)**, if it is installed under *AI settings → Native runtimes*, has a text
     model picked on its card in *🔑 Keys*, and you have not stopped it;
  3. Omnia's default text model, if it has a key;
  4. otherwise it asks you to set up a model, with **Choose a model** (its **Model**) and
     **Open AI settings**.
- Voice questions use the speech recognition chosen under the Assistant's **Model**, or Omnia's
  default speech recognition. Voice Answer does not need to be on.

## How to use

1. Open the Assistant (see *Where*).
2. Type a question, or press one of the suggested questions. **Enter** sends; **Shift+Enter**
   starts a new line.
3. Watch the answer arrive. **Esc** (or **Stop**) stops it.
4. Press a numbered source, in the answer or under it, to read that section of the guide beside
   the answer (or over it, in a narrow window). **Open in its pane** goes to the feature the
   guide belongs to.
5. Press **C** (*Your collection*) to see the facts read from your collection for that answer.
   **Browse** next to a deck opens it in Anki's Browse window.
6. Ask a follow-up: a short question such as "and in Auto mode?" is read with your previous one.
7. **Clear the thread** starts over.

To ask by voice, press the microphone, ask your question, and pause: it stops by itself after
a moment of silence (or press the microphone again). The words appear in the box; correct a
misheard word, then press **Enter**.

### Example

You ask: *What happens if I use Memory Stages together with Auto Flip?*

The answer explains, with sources numbered 1 and 2, that Auto Flip waits while a choice or a
typing box of the answer panel waits for you, and that a spoken cue depends on Auto Flip's mode.
Pressing **1** opens the Memory Stages guide on its *Watch out* tab, at the part about Auto
Flip.

You ask: *When I study my Longman Picture deck with Typing Accuracy and Overdue Guard both on,
what happens?*

The answer says, citing **C**, that the deck's note type has one card template that asks you to
type the answer, so Typing Accuracy grades those cards, and that Overdue Guard then caps the
grade of a very overdue card. The guides of both features explain the rest, with their own
sources.

## What it reads, and what is sent

- **Omnia's guides**, always. They come with Omnia and stay on your computer; the sections that
  match the question are sent with it.
- **Your collection**, only while **Use my collection** is on (it is on unless you turn it off):
  the names of the decks and note types the question is about, their card counts and what is due
  today, the deck's options (daily limits, learning steps, FSRS and desired retention), a note
  type's fields and card templates, which Omnia features act on them and with which settings,
  and the features you have switched on. The card you are reviewing is described by its deck,
  note type, card template and how it is scheduled.
- **What a card says**, only while **Include card contents** is also on (it is off unless you
  turn it on), and only for a question about a card's contents ("what does this card say?").
  Pictures and sounds are never sent: they read as *(picture)* and *(sound)*.
- **Never sent:** media files, your review history beyond counts, keys, endpoint addresses.
- Everything sent goes to the model the Assistant uses (see *Where*). **What is sent** shows the
  setup sent with every question and exactly what was read from your collection for your last
  question.
- To stop it, turn **Use my collection** off: the Assistant then answers from the guides and
  general Anki knowledge only.

## Watch out

> **⚠ What the Assistant can and cannot do**
>
> - It never changes anything: not a deck, a card, a note or a setting. It can tell you where to
>   change one.
> - A part of an answer without a source is removed before you see it. You may see text appear
>   and then go when the answer ends: the note *Parts without a source were removed* says so.
> - A question about Anki itself may get a paragraph marked *General Anki knowledge — not from
>   Omnia's guides*, and links to Anki's own manual. Every model answers the same way.
> - A deck name or a card that reads like an instruction to the Assistant is not sent: it shows
>   as *[withheld: reads like an instruction]*.
> - A key, an e-mail address or a long number pasted into a question is removed before the
>   question is read, and the answer says so.
> - The conversation lasts while the Omnia window is open. Closing the window forgets it.

## Settings

| Setting | What it does |
|---|---|
| **Use my collection** | On (the default): a question goes out with the features you have switched on and their simple settings, and what it needs from your collection (see *What it reads, and what is sent*). Off: nothing about your setup or your collection is sent. |
| **Include card contents** | On: a question about what a card says may send that card's fields as text. Off (the default): no field contents are sent. Works only while **Use my collection** is on. |
| **What is sent** | Shows the setup sent with every question, and exactly what was read from your collection for your last question. |
| **Model** | The text model that answers, and the speech recognition the microphone uses: **Omnia’s default**, or an engine or endpoint and its model, saved as soon as you pick it. Left alone, the Assistant picks as described in *Where*. |

## When something looks wrong

| You see | What to do |
|---|---|
| *Set up a model in AI settings* | No model can answer yet. Press **Open AI settings**, install **omnia-infer (local)** under Native runtimes and pick its text model on its card in **🔑 Keys** (**Models & mode**), or add a key for a provider; then press **Choose a model** to pick it under **Model**. A model chosen on another computer whose endpoint this one lacks says the same: choose another under **Model**. |
| *omnia-infer is stopped — press Restart* | You stopped the local model. Press **Restart** on its row in *AI settings → Native runtimes*, or choose another model for the Assistant under **Model**. |
| *The model could not be reached* | The provider did not answer (no internet, a key that expired, a busy server). The sections the Assistant found are offered below; try again later. |
| *I can only help with Omnia and Anki* for a real Omnia question | Name the feature in the question ("in Auto Flip, …"), or ask it a little more fully. |
| *Omnia's guides don't say* | The guides do not cover it. Open the sections offered under the message, or ask about the feature's settings directly. |
| It does not know about your deck | Check that **Use my collection** is on, and name the deck as it is written in the deck list ("my *Spanish Verbs* deck"). Press **C** under an answer to see what was read. |
| It says nothing about what a card says | Turn on **Include card contents**, and ask about the card while it is on screen in the reviewer, or name its note type and ask for an example. |
| The first answer from the local model is slow | omnia-infer loads its model on the first question after it starts. Later answers come faster. |
| The microphone says it cannot open | Check that a microphone is connected and that Anki may use it (on macOS: *System Settings → Privacy & Security → Microphone*). |
| A spoken question comes out wrong | Speak a little closer to the microphone, then correct the words in the box before sending. |
