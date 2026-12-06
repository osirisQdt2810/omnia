# Voice Answer

Say the answer instead of typing it. Speaking is a different skill from recognising, and by
default your speech is recognised **on your own computer**: nothing is sent anywhere and there is
no key to set up.

![After speaking: "You said:", 3 of 4 key phrases, and the one that was missed](images/speaking-card.png)

## What it does

Press the record shortcut (or the 🎤 button after **Edit**, in Anki's bottom bar), speak, and
press it again. Or switch on **Auto (hands-free)** and press nothing: it listens when a question
appears and stops when you pause, like a voice chat (see *Answer hands-free*). Omnia turns your
speech into text, then:

- **On a card with a typing box**, it types your words into the box and answers the card, just
  as if you had typed them and pressed Enter. If Typing Accuracy is on, it grades the card from
  that answer exactly as it would a typed one.
- **On any other card** (a speaking card, such as an interview question), it shows the card's
  back with what you said under the model answer, and which of the card's key phrases you
  covered ✓ or missed ✗.
- **Optionally, it grades a speaking card** from the key phrases you covered (see *Grading*
  below). A cloud or self-hosted recognition service can be chosen instead of the local one.

**Use it on**

- Cards with a typing box, as another way to type: Typing Accuracy then grades your words.
- Speaking cards of any note type, answered in a language written with spaces between words. A
  note that lists key phrases is checked phrase by phrase, and with *Grade speaking cards from
  coverage* on, that score grades the card.

**Avoid it on** (for grading)

- Cards with a typing box: Voice Answer never grades them; they are always left to Typing Accuracy.
- Notes without key phrases: what you said is shown, and nothing is graded.
- Answers in Japanese, Chinese or Thai: they are shown with no score and no grade.
- Cards whose spoken cue you mark yourself in Memory Stages (*Answer mode: Say*, with Auto Flip
  in Semi-auto or paused): Memory Stages comes later, so your marks replace Voice Answer's grade.
  In Auto Flip's Auto mode the cue is not measured, and Voice Answer's grade stands.

## Where

- *Tools → Omnia* → **Voice Answer** in the sidebar, under **Reviewing**. Its switch is at the top
  right of its page, and its settings are below it.
- The speech runtime: *Tools → Omnia* → ⚙ **AI settings** → *Native runtimes*.
- In the reviewer: **Ctrl+Shift+R**, or the 🎤 button in Anki's bottom bar, right after **Edit**.
  Hover it to see the shortcut, in a tip above the bar. **Position** moves the button to a corner
  of the card area instead.
- The Pronunciation check, on the back of a card you answered by voice: the **🗣 Pronunciation
  check** button in the card, the **🗣** in the bottom bar right after the 🎤, or **Ctrl+Shift+K**.

## How to use

### Set it up, once

1. **Turn on the speech runtime.** Open *Tools → Omnia*, press the ⚙ button at the left of **AI** in
   the sidebar (**AI settings**), and switch on **Speech recognition (faster-whisper, local)** under *Native runtimes*.
   - Omnia sets up a small private environment for it (about 250 MB).
   - If your computer has no Python 3.10 or newer, Omnia downloads its own copy of Python during
     this step (25–70 MB, once).
2. **Switch on Voice Answer** in *Tools → Omnia* → **Reviewing**.
3. **Pick a model size** if you want another one (in one of the two places below):

   | Model | Good for |
   |---|---|
   | `small.en` (each computer's default) | a good balance for English |
   | `tiny`, `base` | faster, less accurate |
   | `medium`, `large-v3` | more accurate, slower |
   | a model without `.en` | another language: also set *Default language* |

   Models ending in `.en` understand English only and are better at it for their size.
   - **This computer's size:** *Settings → Speech recognition*.
   - **One size for Voice Answer on every computer you sync:** on Voice Answer's page, under
     *Recording*, pick `builtin::faster_whisper · <size>` in **Speech recognition model**.
   - Leave that row on *Omnia's default* to let each computer keep its own, which suits a slow
     laptop next to a fast desktop.
4. **Speak your first answer.** The first time, the model downloads into the speech runtime's own
   folder (from about 80 MB for `tiny` to about 3.1 GB for `large-v3`) and a progress window says
   so. Every file is checked against a fixed checksum before it is used. After that, everything
   works offline.
5. The first time you record, your system may ask whether Anki may use the microphone: allow it.

### Answer a card

| What you do | What happens |
|---|---|
| Press **Ctrl+Shift+R** (or click 🎤) | The button turns red: **Recording…** |
| Press it again | **Transcribing…**, then the result appears |
| Typing card | Your words fill the box and the card is answered |
| Speaking card | The back opens with **You said:**, the key phrases, and a score such as *2/3 key phrases (67%)* |

- A recording left running stops by itself after two minutes.
- Moving to another card while recording or transcribing throws that attempt away: a late result
  never lands on the next card.
- To check the transcript before answering, switch off **Show the answer after transcribing**:
  your words wait in the typing box (or on the button) until you press Enter or Show Answer
  yourself.
- For speaking cards, add a `KeyPhrases` field to the note and list the points to cover,
  separated by `||`.

### Answer hands-free (Auto mode)

Set **Mode** to **Auto (hands-free)**, under *Recording* in Voice Answer's settings. Each card is
then answered like a voice chat, without pressing anything:

| What happens | The 🎤 button says |
|---|---|
| A question appears. If it plays audio, Voice Answer waits until it has finished, so the microphone does not hear the card. | **Waiting…** |
| The microphone opens. Say your answer when you are ready. | **Listening…**, with a dashed red outline |
| You started speaking. Pauses to think are fine. | **Recording…**, red |
| You stopped for longer than *End after a pause of* (1.2 s by default). | **Transcribing…**, then the result, as after a press |
| You said nothing within *Wait for you to speak* (6 s by default). | **No answer** |

Hover the button to see, above the bar, what it is doing and which key stops it.

- **No answer** is an empty answer, and the review goes on: a speaking card opens its back with
  *No answer* under **You said:**; a card with a typing box is answered with the box empty. Nothing
  is sent to the speech recognition.
- **To stop early**, press the shortcut or the 🎤: what you said so far is transcribed.
- **To throw the answer away**, press **Esc**. Press the shortcut to answer by voice again.
- **Answering the card another way** stops listening on that card: pressing a button or a box on
  it (a choice in Memory Stages' answer panel, for example) or typing into a box. Showing the answer
  before you speak stops it too. Press the shortcut to answer by voice after all.
- **To hear the question again**, press **R**: listening waits while it plays, and starts again when
  it ends.
- **Auto Flip** does not turn the question over while you answer hands-free. Once the card is
  answered, its answer side is timed as usual.
- **Only some note types:** under **Fields per note type**, give a note type its own **Mode**:
  *Manual*, *Auto (hands-free)*, or *As set above* (the **Mode** under *Recording*). With **Mode**
  on *Manual*, only the note types you set to *Auto* listen.

**Tips**

- Use headphones: through speakers, the microphone can hear the card's audio, or another app.
- A quiet room works best. In a noisy one, set **Sensitivity** to *Low*.
- If it cuts you off while you are still thinking, raise **End after a pause of** (up to 3 s). If it
  waits too long after you finish, lower it.
- If it does not notice you speaking, set **Sensitivity** to *High*, or move closer to the
  microphone. If you need longer before you start, raise **Wait for you to speak**.

### Hands-free review

With Voice Answer and Auto Flip both in Auto mode you can review by speaking only:

1. In Voice Answer's settings, set **Mode** to **Auto (hands-free)**.
2. Switch on **Auto Flip** in its **Auto** mode, and press **Ctrl+J** in the reviewer to start it.
3. Optional: switch on **Grade speaking cards from coverage**, so what you say grades a speaking
   card.

Each card then goes: the question (and its audio), you answer aloud, your answer is checked and
the card turns over, Auto Flip grades it after the answer's delay, and the next card comes up.

| The card asks for | Say | What happens |
|---|---|---|
| A choice: Memory Stages' answer panel, a Learning Quiz choice, an Interview Speaking pick | the option's number ("two"), its letter ("B") or its words | it is picked as a tap would pick it, and measured the same way |
| A value: a Learning Quiz number | the value ("zero point two five", "one quarter", "1/4") | it is typed into the card's box and checked |
| An order: a Learning Quiz order, an Interview Speaking Order card | the numbers or letters in order ("three, one, two", "B, A, C") | the lines are tapped in that order |
| A typing box | the answer | it is typed into the box and the card is answered; a number is written the way the card writes it |
| A spoken answer | the answer | the back shows what you said and the key phrases you covered |

- Numbers, letters and "I don't know" are understood in English and in Vietnamese ("hai", "câu
  B", "không biết").
- "I don't know", "skip" or "zero" is not knowing: the card counts it as a miss.
- When it cannot place what you said (no such option, a line missing), it says how to answer and
  listens again, twice.
- Saying nothing in time is *No answer*: a miss on a quiz, and Again on a speaking card while
  coverage grading is on.
- Auto Flip waits while you answer and grades only the answer side. A card measured by what you
  said keeps that grade; Auto Flip's Good counts only where nothing was measured.
- **Ctrl+J** pauses Auto Flip; **Esc** drops the answer in progress.

### Using a cloud or self-hosted service instead

- Fill in the service's address and key in Omnia's provider settings file (`providers.toml`, the
  `[stt]` section, which has a commented example for OpenAI, Groq and a server of your own).
- Then choose it in *AI → Settings*:
  - on **Speech recognition**, as this computer's default;
  - or in **Speech recognition model** on Voice Answer's page (under **Remote (an endpoint)**),
    to use it on every computer you sync. Pick the service's model in its group (for example
    `whisper-1`).
- With these, your recording is sent to that service.

### Using a model on omnia-infer (your own server, or this computer)

omnia-infer (installed from *AI settings → Native runtimes*, or running on a server of yours) can
recognise speech with larger models than the builtin engine, which helps with one-letter and
one-number answers.

1. In *AI settings → 🔑 Keys*, on its card, open **Models & mode** and pick a **Speech model**
   (for example `whisper-small.en` on a CPU, `whisper-large-v3-turbo` on an NVIDIA GPU). It is
   downloaded on the server, with its progress on the card. A server on another machine needs its
   admin key for this.
2. Choose it like any engine, as **Remote** → **remote::omnia-infer (local)** (or your server's
   name) → the model:
   - on *AI settings → Speech recognition*, as this computer's default;
   - in **Re-check with**, to hear a recording again with it.
3. Your recording goes to that server; omnia-infer on this computer keeps it on this computer.
   Its words come with their timing and confidence, as with the builtin engine.

### Example

A speaking card asks *Describe your morning routine.* Its `KeyPhrases` field holds
`wake up || have breakfast || take the bus || listen to a podcast`. You press **Ctrl+Shift+R** and
say "I wake up around seven, eat breakfast quickly and then I take the bus to work". The back
shows **3/4 key phrases (75%)**, with *listen to a podcast* marked as missed.

## Pronunciation check: was it you or the model?

When a word you said is transcribed wrong, either you mispronounced it or the speech model did
not catch it (the default `small.en` is quick but not the most accurate). The **Pronunciation
check** helps you tell which.

**Open it**

1. Answer a card by voice. A recording in which nothing was heard, or whose transcription failed,
   is not kept, so it has no check.
2. Show the answer. The **🗣 Pronunciation check** button is in the card, right under what you
   said. On a card with a typing box it is under the comparison; on a quiz card you answered by
   voice, under the *Heard:* line at the top of the back.
3. Press it. Or press the **🗣** in Anki's bottom bar (right after the 🎤), or **Ctrl+Shift+K**
   (**Pronunciation check shortcut**). These two work on any back, even a long one or one whose
   template shows your answer itself, and bring the panel into view. They are dimmed until the
   back of a card you answered by voice is on screen.
4. Press the 🗣 or the shortcut again to close it.

- The panel works on the recording you just made.
- While it is open, Auto Flip waits: the card is not graded by its timer until you close it.
- After **Undo**, the check comes back for the card you undid, until the next card.

| Part of the panel | What it tells you |
|---|---|
| **▶ Replay what I said** | Your own recording, so you can hear what the model heard. |
| **What small.en heard** | Your answer word by word, as the model that graded it heard it. A word with a dotted underline was a word the model was unsure of; a wavy underline and a **?** mean it was close to guessing. Hover a word for its percentage. |
| **The expected answer, over what was heard** | The card's answer (the typing box's field, or the model answer Voice Answer compares with), word by word, with what was heard under each word. A word heard as another is marked **≠**, a word not heard shows **—**, and an extra word shows **+**. The line above counts how many words were heard as expected. |
| **🔊** beside a word, **🔊 Hear the expected answer** | That word, or the whole answer, in your default voice (set in *AI settings → Sound*). |
| **What it means** | One line per word that was not heard as expected: what was heard instead, and, once you have run the checks below, why. |
| **Re-check with** | Your same recording, heard again by a stronger model. **Builtin** runs a bigger size on this computer; **Remote** sends it to an endpoint (a cloud service, or one of your own from *AI settings → 🔑 Keys*) and the model you pick from its list. It starts on the model chosen in Voice Answer's settings. If the stronger model hears a word right, the first one was the weak link. |
| **Is it me or the model?** | A synthetic voice reads the expected answer, and the same model that graded you transcribes it. |

**How "Is it me or the model?" decides, for each word that was heard wrong:**

| The model, on the synthetic voice… | The verdict |
|---|---|
| also hears the word wrong | The word is hard for this model, not necessarily for you. Try a bigger model. |
| hears the word right | The model can hear this word, but not the way you said it: practise it. Press 🔊 to hear it, then compare with **▶ Replay what I said**. |

If a bigger model heard you right too, the verdict adds that you are close.

**Picking a bigger model**

- To try one once, choose it in **Re-check with** and press **Re-check**. A builtin size used for
  the first time downloads once (`medium.en` about 1.5 GB, `large-v3` about 3.1 GB); the list says
  how much. A remote endpoint downloads nothing here; its words show no confidence unless it sends
  them.
- To have the panel offer a particular model first, set **Re-check with** in Voice Answer's
  settings, under *Checking* (see *Choose the re-check model* below).
- If a bigger model keeps hearing you better, make it the one that grades your answers: in
  *AI settings → Speech recognition* (this computer) or **Speech recognition model** on Voice
  Answer's page (every computer you sync).
  Bigger models take longer to transcribe.

**Choose the re-check model**

In Voice Answer's settings, under *Checking*, **Re-check with** is always one model, picked from the
menu its button opens:

- **Builtin (on this computer)** → an engine → one of its sizes (`medium.en`, `large-v3`, each
  marked **CPU** or **GPU**).
- **Remote (an endpoint)** → a remote service (`remote::…`) or one of your own endpoints (added
  under *AI settings → 🔑 Keys*) → one of the speech models it offers. An endpoint's are asked of
  the endpoint when you open it: **Loading models…** while it answers, an omnia-infer marks each
  **CPU** or **GPU**. If it cannot be reached or has none, its menu says why, with a **Retry**
  entry.

If you never chose one, the setting shows the builtin size one up from the one this computer uses
to grade you (`small.en` → `medium.en`), and it is kept once you save the settings. A size you
chose before stays as it was. The choice follows you to every computer you sync.

**Good to know**

- The check never changes the card's grade, and it never helps the model while grading: your
  answer is always transcribed without being told the expected answer, so a mispronounced word
  is not hidden.
- Your recording is kept only in a temporary file on this computer, until the next card, the end
  of the review, or Anki closing. It is never saved in your collection and never synced.
- With a cloud or self-hosted speech service, the check sends the recording (and the synthetic
  voice) to that service again, and words show no confidence.

## Speaking cards: what is checked

Voice Answer works on every note type. It reads two things from the card's note:

- the **model answer**, what your words are compared with;
- the **key phrases**, the points a good answer covers, separated by `||` or written one per line.

**The model answer** comes from the first of these that names a field the note has:

1. The note type's own fields, set under **Fields per note type** (below).
2. The *Model answer fields* you set in an earlier version of Omnia, on a note type without its own
   fields. That setting is no longer shown, and is still used where you set it.
3. What the card shows:
   - on a cloze card, the text this card hides: the `c1` deletions on the first card, the `c2` ones
     on the second;
   - on any other card, the first field its back shows that its front does not and that holds
     text, not a picture: **Back** on a Basic card, **Front** on the reversed card of *Basic (and
     reversed card)*.
4. Otherwise `Back` and `Say`.

**The key phrases** come from the note type's own *Key phrases field* (*(none)* means none), else
the one you set in an earlier version, else a field named `KeyPhrases` (*Key Phrases* and
*key_phrases* count too), else there are none.

### Give a note type its own fields

1. In Voice Answer's settings, under **Note types**, type in *Add a note type…* and pick the note
   type.
2. **Model answer fields**: *Detect from the card* works it out as above. To choose instead, press
   *Add a field* and pick one or more; remove one with its ✕. Their text is joined in this order.
3. **Key phrases field**: pick the field, or *(none)* to compare with the model answer's words only.
4. **Language**: the language this note type's cards are answered in. *Default language* uses the
   one under the list.
5. That is all: each change is saved as you make it, and **Undo** in the message that appears
   takes the last one back.

A field the note type no longer has stays in its entry, marked *not in this note type*, and is
skipped until you change it. A note type that is not in this collection is marked ⚠ and kept as it
is. **Remove** takes a note type off the list.

A sample from the Sample Library can fill this in for its own note type when you install or
update it: Interview Speaking is listed with **Back** and **Say** as its model answer and
**KeyPhrases** as its key phrases. What you already chose for that note type is kept.

It works in any language written with spaces between words (English, Vietnamese, French …); set
*Default language*, or a note type's own *Language*, to the language you answer in. For Japanese, Chinese or Thai, which are written without
spaces, the key-phrase check cannot tell words apart: what you said is shown, with no score and no
grade.

The check comes in three tiers. Only the first is on by default.

| Tier | Setting | Needs | What it adds |
|---|---|---|---|
| Key phrases | always on | nothing | Each key phrase is ✓ when enough of its words were said (*Phrase match*, default 60%). In English, word forms count: *invest*, *invested*, *investing*. Without key phrases, the panel shows the share of the model answer's words you used. |
| Meaning | *Also check meaning (local model)* | the speech runtime; a ~90 MB model downloads once; English answers | Counts paraphrases: “over time” can cover “in the long run” (marked *in other words*), and shows how close your answer's meaning is to the model answer. Offline. |
| AI feedback | *Ask the AI for feedback* | Voice Answer's text model: Omnia's default, unless you choose one in **Text model**, right under the switch on its page | Lists the points you covered and missed, and one tip for next time. Sends your transcript and the model answer to that AI service; one request per answer. |

## Grading

By default Voice Answer never changes a grade on a speaking card: what you said is shown, and the
button you press grades the card.

Switch on **Grade speaking cards from coverage** to let the key-phrase score grade instead:

| Score | Grade |
|---|---|
| at or above *Good from* (default 0.8) | Good |
| at or above *Hard from* (default 0.5) | Hard |
| below *Hard from* | Again |

- Only cards whose note lists key phrases are graded; on any other card what you said is shown and
  your own press counts.
- It never grades Easy.
- Phrases accepted by the meaning check count as covered if that check has finished before you
  answer; the AI feedback never affects the grade.
- Cards with a typing box are always left to Typing Accuracy.
- With **Grading Status** on, its label says when Voice Answer will grade a card, and why.

An empty answer (**No answer**, in Auto mode) is graded **Again** while *Grade speaking cards from
coverage* is on, whether or not the note lists key phrases: nothing was said. With it off, you grade
the card yourself, as with any other answer.

## Card templates

- On the back of a speaking card, the result is also handed to the card's own template, so a
  template written for it can show what you said in its own way; when it does, Omnia's panel stays
  away.
- Any other template simply gets Omnia's panel under the answer.

## Watch out

> **⚠ Who decides the grade**
>
> Omnia's grading features act in a fixed order. Each one starts from the grade the one before
> it left, so **a later one wins**:
>
> - **0 · Your button**, or Auto Flip's **Good**: the starting grade.
> - **1 · Typing Accuracy**: a card with a typing box.
> - **2 · Voice Answer**: only with *Grade speaking cards from coverage* on, and never on a
>   card with a typing box.
> - **3 · Memory Stages**: a quiz score: a template's own quiz (such as the Interview Speaking
>   sample's Order card), or the answer panel's choice, typing box or self-marked spoken cue.
> - **4 · Overdue Guard**: last. It only lowers a grade that nothing measured (steps 1 to 3).
>
> *A later one wins:* you type a card's answer 89% right (Typing Accuracy: **Good**), and its
> template quiz scores 1 of 2 (Memory Stages: **Hard**). Memory Stages comes later, so
> **Hard** is recorded, whichever button you press. Overdue Guard leaves it alone, even on a
> late card.
>
> **Grading Status** shows this decision live, in Anki's bottom bar after Edit.

> **⚠ Before you speak**
>
> - The speech runtime is per computer: switch it on in *Settings → Native runtimes* on each
>   computer you review on. Switching it off there removes the models too.
> - A cloud or self-hosted service sends your recording to that service; the local engine sends
>   nothing.
> - In Manual mode, Auto Flip's timer keeps running while you record: pause it (Ctrl+J) or give
>   these cards a longer delay. In Auto mode it waits for your answer.

## Settings

The settings are grouped under **Recording**, **Note types**, **Checking** and **Grading**. Each
model sits beside the setting that uses it. A
setting that only matters while a switch is on (**Position**, **Meaning match**, **Good from**,
**Hard from**) is greyed until you turn that switch on, and the hands-free settings are greyed until
**Mode** is *Auto (hands-free)*; their values are kept. **Text model** is hidden until you turn on
**Ask the AI for feedback**.

| Setting | What it does |
|---|---|
| **Record shortcut** | The key that starts and stops a recording (default Ctrl+Shift+R). To change it, press **Change…**, then press the keys; **Esc** cancels and **Backspace** clears. A new shortcut takes effect from the next review session. |
| **Speech recognition model** | The speech recognition that transcribes your answers, on every computer you sync: **Omnia’s default** (what *AI → Settings* says on each computer), a builtin engine's size, or a remote service or endpoint and its model. Saved as soon as you pick it. |
| **Mode** | *Manual* (the default): press to start and again to stop. *Auto (hands-free)*: listens when a question appears and stops when you pause (see *Answer hands-free*). |
| **Wait for you to speak** | Auto only: how long it listens for you to start before the answer is *No answer* (default 6 s, from 2 to 30 s). |
| **End after a pause of** | Auto only: how long a pause has to be to end your answer (default 1.2 s, from 0.5 to 3 s). A shorter pause is hesitation, and your answer goes on. |
| **Longest answer** | Auto only: your answer is stopped and transcribed this long after you started speaking, pause or not (default 60 s, up to 90 s). |
| **Sensitivity** | Auto only: how loud you must speak for your answer to start. *Low* for a noisy room, *Medium* (the default), *High* for a quiet voice in a quiet room. |
| **Show the answer after transcribing** | On: the card is answered (or its back opened) as soon as your words are in. Off: they wait until you press Enter or Show Answer. |
| **Show the 🎤 button** / **Position** | The microphone button, and where it sits: **Bottom bar, after Edit** (the default) or a corner of the card area. Off: only the shortcut records. The 🗣 follows the 🎤: it is in the bottom bar only while the 🎤 is; otherwise use the button in the card or **Ctrl+Shift+K**. |
| **Fields per note type** | Each listed note type's model answer fields, key phrases field, language and mode (see *Give a note type its own fields* and *Answer hands-free*). A note type not in the list is worked out from its cards. |
| **Default language** | The language you answer in, on every note type that does not set its own, picked from the list. **Detect automatically** lets the model work it out, which is slower and guesses short answers wrong. The engine and its model size are chosen in *AI → Settings* (see *Set it up*). |
| **Phrase match** | How much of a key phrase must be said for a ✓ (default 60%). |
| **Also check meaning (local model)** / **Ask the AI for feedback** | The two optional check tiers. |
| **Text model** | Under **Ask the AI for feedback**, shown while it is on: the text model that writes the feedback, on every computer you sync: **Omnia’s default** or a remote service or endpoint and its model. Saved as soon as you pick it. |
| **Meaning match** | How close in meaning a missed phrase must be to count as said another way (default 0.6). |
| **Re-check with** | The model the Pronunciation check offers first to hear your recording again: a **Builtin** size or a **Remote** endpoint and its model (see *Choose the re-check model*). |
| **Pronunciation check shortcut** | The key that opens and closes the Pronunciation check on the back of a card you answered by voice, as the 🗣 in the bottom bar does (default Ctrl+Shift+K). Change it as the record shortcut. |
| **Grade speaking cards from coverage** / **Good from** / **Hard from** | Let the key-phrase score grade speaking cards (default 0.8 and 0.5). |

## When something looks wrong

| You see | What to do |
|---|---|
| *"… isn't installed — enable it in Tools → Omnia → AI → Settings → Native runtimes"* | The speech runtime is off (step 1 above), or Voice Answer is set to the local engine on a computer where it was never set up. The runtime is per computer. |
| *"Could not open the microphone"* | Check the system's microphone permission for Anki, and that an input device is connected. |
| *"Nothing was recorded"* | The recording was shorter than about a second. Speak a little longer before pressing the shortcut again. |
| *"Nothing was heard"* | The recording was silent, or too quiet; move closer to the microphone. |
| No 🎤 after **Edit** | In a very narrow window the 🎤 gives way to Anki's answer buttons, and below about 580 pixels Anki hides Edit itself. **Hide bottom bar during review** in Anki's preferences hides the whole bar until you move the pointer down to it. Widen the window, or pick a corner in **Position**. The shortcut works either way. |
| The shortcut does nothing | Another key (Anki's or an add-on's) already uses it, and Omnia showed a message naming it when you started reviewing. Pick another key in *Record shortcut*. The 🎤 button works either way. A new shortcut takes effect from the next review session. |
| The first transcription takes long | The model is downloading (the progress window says so). Later ones take a few seconds; a smaller model is faster. |
| The card flipped by itself while you were speaking | In Manual mode, Auto Flip's timer keeps running while you record. Pause it (Ctrl+J), give it a longer delay for these cards, or switch **Mode** to *Auto (hands-free)*, where it waits for your answer. |
| Auto mode cuts you off while you are still thinking | Raise **End after a pause of** (up to 3 s). |
| *No answer* although you spoke | It did not hear you start. Set **Sensitivity** to *High*, speak a little louder or closer to the microphone, or raise **Wait for you to speak**. |
| Auto mode records the card's own audio, or starts by itself | The microphone hears the speakers or the room. Use headphones; in a noisy room set **Sensitivity** to *Low*. |
| Auto mode keeps listening after you have finished | Background noise sounds like speech to it. Set **Sensitivity** to *Low* or move somewhere quieter; press the shortcut to stop now. It stops at **Longest answer** anyway. |
| *"No sound reached Omnia from the microphone"* | The microphone sent nothing. Check that it is connected, chosen as the system's input, and that Anki may use it. |
| *"Could not listen for your answer"* | The microphone could not be opened for listening; the message says why. Press the shortcut to try again, or set **Mode** back to *Manual*. |
| Listening stopped when you clicked on the card | Pressing a button or a box on the card answers it another way. Press the shortcut to answer by voice. |
| *"Didn't catch which one"* or *"Say every line's number"* | What you said named no option, or left out a line. Say the option's number or letter, or every number in order; in Auto mode it listens again by itself. |
| What you said is compared with the wrong text | Voice Answer picked another field than you meant, or follows the *Model answer fields* you set in an earlier version. Add the note type under **Fields per note type**: leave *Model answer fields* on *Detect from the card* to let each card say (a reversed card then uses its own side), or choose the fields (see *Speaking cards: what is checked*). |
| A key phrase you said is marked ✗ | The recogniser may have heard a different word (look at *You said:*, or open the **Pronunciation check**), or *Phrase match* is too strict. Lower it a little, or turn on the meaning check. |
| No **Pronunciation check** button | It appears only on the back of a card you answered by voice, until the next card (and again after **Undo**). A recording in which nothing was heard is not kept. If the back is long or its template draws your answer, press the **🗣** in the bottom bar or **Ctrl+Shift+K**. |
| The **🗣** in the bottom bar is dimmed | There is nothing to check on this card yet: answer it by voice, then show the answer. |
| *"No recording of this card is kept"* | The recording was let go when the card changed or the review ended. Answer the card by voice again. |
| **🔊** or *Is it me or the model?* shows an error about a voice | Set up a default voice in *AI settings → Sound*, and press **Run test** there to check it. |
| **Re-check** or the panel takes long the first time | That model size is downloading (the progress window says so). Later checks take seconds. |
