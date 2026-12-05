# Assistant

The Assistant answers questions about Omnia's features and about Anki, from the guides that come
with Omnia, and says which guide each answer comes from.

## What it does

- **Answers from Omnia's guides.** Ask how a feature works, where a setting is, or what happens
  when two features meet ("What happens if I use Memory Stages together with Auto Flip?"). Each
  part of the answer carries a numbered source; press it to read that part of the guide.
- **Knows your setup, if you let it.** With **Use my setup** on, the question goes out with the
  list of features you have switched on and their simple settings, so "why is my card graded
  Hard?" is answered for your setup. **What is sent** shows exactly what that is.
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
  2. **omnia-llm (local)**, if it is installed under *AI settings → Native runtimes* and you
     have not stopped it;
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
5. Ask a follow-up: a short question such as "and in Auto mode?" is read with your previous one.
6. **Clear the thread** starts over.

To ask by voice, press the microphone, ask your question, and pause: it stops by itself after
a moment of silence (or press the microphone again). The words appear in the box; correct a
misheard word, then press **Enter**.

### Example

You ask: *What happens if I use Memory Stages together with Auto Flip?*

The answer explains, with sources numbered 1 and 2, that Auto Flip waits while a choice or a
typing box of the answer panel waits for you, and that a spoken cue depends on Auto Flip's mode.
Pressing **1** opens the Memory Stages guide on its *Watch out* tab, at the part about Auto
Flip.

## Watch out

> **⚠ What the Assistant can and cannot do**
>
> - It reads Omnia's guides only. It never reads your notes, decks or review history, and it
>   cannot change a setting for you.
> - A part of an answer without a source is removed before you see it. You may see text appear
>   and then go when the answer ends: the note *Parts without a source were removed* says so.
> - With a local model (omnia-llm), it answers only from the guides. With a cloud model, a
>   question about Anki itself may get a paragraph marked *General Anki knowledge — not from
>   Omnia's guides*. Either way, a question about Anki gets links to Anki's own manual.
> - A key, an e-mail address or a long number pasted into a question is removed before the
>   question is read, and the answer says so.
> - The conversation lasts while the Omnia window is open. Closing the window forgets it.

## Settings

| Setting | What it does |
|---|---|
| **Use my setup** | On: a question goes out with the features you have switched on, the grading order, and their settings that are switches, numbers, choices, shortcuts or colours. Never decks, note types, fields, text you wrote, keys, endpoint addresses or card content. Off: nothing about your setup is sent. |
| **What is sent** | Shows exactly what **Use my setup** adds to a question right now. |
| **Model** | The text model that answers, and the speech recognition the microphone uses: **Omnia’s default**, or an engine or endpoint and its model, saved as soon as you pick it. Left alone, the Assistant picks as described in *Where*. |

## When something looks wrong

| You see | What to do |
|---|---|
| *Set up a model in AI settings* | No model can answer yet. Press **Open AI settings** and install **omnia-llm (local)** under Native runtimes, or add a key for a provider; then press **Choose a model** to pick it under **Model**. A model chosen on another computer whose endpoint this one lacks says the same: choose another under **Model**. |
| *omnia-llm is stopped — press Restart* | You stopped the local model. Press **Restart** on its row in *AI settings → Native runtimes*, or choose another model for the Assistant under **Model**. |
| *The model could not be reached* | The provider did not answer (no internet, a key that expired, a busy server). The sections the Assistant found are offered below; try again later. |
| *I can only help with Omnia and Anki* for a real Omnia question | Name the feature in the question ("in Auto Flip, …"), or ask it a little more fully. |
| *Omnia's guides don't say* | The guides do not cover it. Open the sections offered under the message, or ask about the feature's settings directly. |
| The first answer from the local model is slow | omnia-llm loads its model on the first question after it starts. Later answers come faster. |
| The microphone says it cannot open | Check that a microphone is connected and that Anki may use it (on macOS: *System Settings → Privacy & Security → Microphone*). |
| A spoken question comes out wrong | Speak a little closer to the microphone, then correct the words in the box before sending. |
