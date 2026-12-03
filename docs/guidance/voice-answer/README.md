# Voice Answer

Say the answer instead of typing it. Press the record shortcut (or the 🎤 button in the
bottom-left corner of the card), speak, and press it again. Omnia turns your speech into text,
then:

- **on a card with a typing box**, it types your words into the box and answers the card, just
  as if you had typed them and pressed Enter. If Typing Accuracy is on, it grades the card from
  that answer exactly as it would a typed one;
- **on any other card** (a speaking card, such as an interview question), it shows the card's
  back with what you said under the model answer, and which of the card's key phrases you
  covered ✓ or missed ✗.

By default your speech is recognised **on your own computer**: nothing is sent anywhere and
there is no key to set up. A cloud or self-hosted service can be chosen instead.

## Where

*Tools → Omnia* → the **Voice Answer** tile (under *Reviewing*) → switch it on → *Configure…*.

## Set it up

1. **Turn on the speech runtime, once.** Open *Tools → Omnia*, press **AI settings** in the AI section, and switch on
   **Speech recognition (faster-whisper, local)** under *Native runtimes*. Omnia sets up a small
   private environment for it (about 250 MB). This needs Python 3.10 or newer installed on your
   computer; if Omnia cannot find one, it says so.
2. **Pick a model size** if you want another one. Out of the box each computer uses `small.en`,
   a good balance for English. Smaller models (`tiny`, `base`) are faster and less accurate;
   bigger ones (`medium`, `large-v3`) are more accurate and slower. Models ending in `.en`
   understand English only and are better at it for their size; for another language, choose
   one without `.en` and set *Language*. Each computer's own size is set in
   *AI settings → Speech recognition*. To pick one for Voice Answer on every computer you sync,
   use *AI settings → Per feature*: on Voice Answer's card, set **Speech recognition** to
   `faster_whisper` and choose the size. Leave that row on *Omnia's default* to let each computer
   keep its own, which suits a slow laptop next to a fast desktop.
3. **Speak your first answer.** The first time, the model downloads into the speech runtime's
   own folder (from about 80 MB for `tiny` to about 3.1 GB for `large-v3`) and a progress window
   says so. Every file is checked against a fixed checksum before it is used. After that,
   everything works offline. Switching the runtime off in *AI settings → Native runtimes* removes the models too.

The first time you record, your system may ask whether Anki may use the microphone: allow it.

### Using a cloud or self-hosted service instead

Fill in the service's address and key in Omnia's provider settings file (`providers.toml`, the
`[stt]` section, which has a commented example for OpenAI, Groq and a server of your own). Then
choose it in *AI settings*: on **Speech recognition** as this computer's default, or under
**Per feature** on Voice Answer's card to use it on every computer you sync, typing the
service's model name (for example `whisper-1`). With these, your recording is sent to that
service.

## Use it

| What you do | What happens |
|---|---|
| Press **Ctrl+Shift+R** (or click 🎤) | The button turns red: **Recording…** |
| Press it again | **Transcribing…**, then the result appears |
| Typing card | Your words fill the box and the card is answered |
| Speaking card | The back opens with **You said:**, the key phrases, and a score such as *2/3 key phrases (67%)* |

A recording left running stops by itself after two minutes. Moving to another card while
recording or transcribing throws that attempt away: a late result never lands on the next card.

If you would rather check the transcript before answering, switch off **Show the answer after
transcribing**: your words wait in the typing box (or on the button) until you press Enter or
Show Answer yourself.

## Speaking cards: what is checked

Voice Answer reads two things from the note:

- the **model answer**, from the fields named in *Model answer fields* (default `Back, Say`;
  fields a note does not have are skipped);
- the **key phrases**, from *Key phrases field* (default `KeyPhrases`), separated by `||` or
  written one per line.

A note type that names its fields differently can be given its own field names in Voice
Answer's configuration; the two settings above apply to every other note type.

The check comes in three tiers. Only the first is on by default.

It works in any language written with spaces between words (English, Vietnamese, French …); set
*Language* to the language you answer in. For Japanese, Chinese or Thai, which are written
without spaces, the key-phrase check cannot tell words apart: what you said is shown, with no
score and no grade.

| Tier | Setting | Needs | What it adds |
|---|---|---|---|
| Key phrases | always on | nothing | Each key phrase is ✓ when enough of its words were said (*Phrase match*, default 60%). In English, word forms count: *invest*, *invested*, *investing*. Without key phrases, the panel shows the share of the model answer's words you used. |
| Meaning | *Also check meaning (local model)* | the speech runtime; a ~90 MB model downloads once; English answers | Counts paraphrases: “over time” can cover “in the long run” (marked *in other words*), and shows how close your answer's meaning is to the model answer. Offline. |
| AI feedback | *Ask the AI for feedback* | Voice Answer's text model: Omnia's default, unless you choose one under AI settings → Per feature | Lists the points you covered and missed, and one tip for next time. Sends your transcript and the model answer to that AI service; one request per answer. |

## Grading

By default Voice Answer never changes a grade on a speaking card: what you said is shown, and the
button you press grades the card.

Switch on **Grade speaking cards from coverage** to let the key-phrase score grade instead:

| Score | Grade |
|---|---|
| at or above *Good from* (default 0.8) | Good |
| at or above *Hard from* (default 0.5) | Hard |
| below *Hard from* | Again |

Only cards whose note lists key phrases are graded; on any other card what you said is shown and
your own press counts. It never grades Easy. Phrases accepted by the meaning check count as
covered if that check has finished before you answer; the AI feedback never affects the grade. Cards with a typing box are
always left to Typing Accuracy. With **Grading Status** on, its label says when Voice Answer will
grade a card, and why.

## Card templates

On the back of a speaking card, the result is also handed to the card's own template, so a
template written for it can show what you said in its own way; when it does, Omnia's panel stays
away. Any other template simply gets Omnia's panel under the answer.

## When something looks wrong

- **“… isn't installed — enable it in Tools → Omnia → AI → AI settings → Native runtimes”**: the speech runtime is
  off (step 1 above), or Voice Answer is set to the local engine on a computer where it was never
  set up. The runtime is per computer.
- **“Could not open the microphone”**: check the system's microphone permission for Anki, and that
  an input device is connected.
- **“Nothing was recorded”**: the recording was shorter than about a second. Speak a little longer
  before pressing the shortcut again.
- **“Nothing was heard”**: the recording was silent, or too quiet; move closer to the microphone.
- **The shortcut does nothing**: another key (Anki's or an add-on's) already uses it, and Omnia
  showed a message naming it when you started reviewing. Pick another key in *Record shortcut*.
  The 🎤 button works either way. A new shortcut takes effect from the next review session.
- **The first transcription takes long**: the model is downloading (the progress window says so).
  Later ones take a few seconds; a smaller model is faster.
- **The card flipped by itself while I was speaking**: Auto Flip's timer keeps running while you
  record. Pause it (Ctrl+J) or give it a longer delay for these cards.
- **A key phrase I said is marked ✗**: the recogniser may have heard a different word (look at
  *You said:*), or *Phrase match* is too strict. Lower it a little, or turn on the meaning check.
