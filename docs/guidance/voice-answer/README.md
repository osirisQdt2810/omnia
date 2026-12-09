# Voice Answer

## How to use

Voice Answer lets you say your answer instead of typing it. Speech recognition is reached over the
network — a cloud key or one of your own [endpoints](../glossary/README.md#endpoint) — and has no default until you pick one.

You study a [speaking card](terms.md#speaking-card):

1. **Set up speech recognition, once.** *Tools → Omnia* → the ⚙ at the left of **AI** (**AI
   settings**) → **Speech** → pick a **[Provider](../glossary/README.md#provider)** (OpenAI, Groq, or your own
   [omnia-infer](../glossary/README.md#omnia-infer)) and enter its key on **🔑 Keys**: see [AI settings](../ai-settings/README.md).
2. **Switch Voice Answer on.** **Speech model** stays on **[Omnia’s default](../glossary/README.md#omnias-default)** unless you
   give it its own under **Model**.

   ![Voice Answer's page: Record shortcut, Speech model and Mode](images/02-pane.png)
3. **Meet the card.** It asks *Describe your morning routine.* Its **KeyPhrases** [field](../glossary/README.md#field) lists the
   points to cover, separated by `||`: *wake up || have breakfast || take the bus || listen to a
   podcast*.
   - Another field name? Add the [note type](../glossary/README.md#note-type) under **Fields per note type** and pick its **Key
     phrases field**, **Model answer fields** and **Language**.

   ![The question side: the bar reads Edit, 🎤, 🗣 and the Grading Status label](images/03-question.png)
4. **Speak.** Press `Ctrl+Shift+R` (`Cmd+Shift+R` on macOS), or the 🎤 after **Edit**. The button
   turns red: **Recording…**. Say your answer.
   - The first time, your system may ask whether Anki may use the microphone: allow it.
   - On your own omnia-infer, install the speech model on its card in **🔑 Keys** first (its [weights](../glossary/README.md#weights)
     download then), so the first answer does not wait for the download.

   ![The 🎤 button reads "Recording…" in red](images/04-recording.png)
5. **Stop and read the result.** Press the shortcut again. The card turns over: **You said:**,
   *3/4 key phrases (75%)*, and the missed phrase with ✗.
   - With **Grade speaking cards from coverage** on, the **Grade bands** track sets the grade from
     the share of [key phrases](../glossary/README.md#key-phrases) you said, not an AI model: Again below **Hard from** (50%), Hard
     from there, Good from **Good from** (80%), Easy from **Easy from** (95%). Every band always
     grades; drag a mark to move it. 75% is in the Hard band: the label reads *→ Hard by Voice
     Answer*.
   - **Show the answer after transcribing** off lets you check your words before the card turns.

   ![The back: You said, 3/4 key phrases (75%), "listen to a podcast" missed](images/05-result.png)
6. **Check a misheard word.** Press **🗣 Pronunciation check** under what you said. It tells you
   whether a wrong word was you or the speech model: see [Pronunciation check](pronunciation-check.md).

   ![The 🗣 Pronunciation check button](images/06-pronunciation-button.png)

### Answer hands-free

1. **Set Mode to Auto (hands-free).** It listens when a question appears, and stops when you pause
   for **End after a pause of** (1.2 s).

   ![Voice Answer's page with Mode set to Auto (hands-free)](images/07-mode-auto.png)
2. **Just speak.** The 🎤 reads **Listening…** with a dashed outline. In a noisy room, set
   **Sensitivity** to *Low*.
   - On a quiz card, say the option's number, its letter or its words.

   ![The 🎤 button reads "Listening…" with a dashed red outline](images/08-listening.png)

## Watch out

- **Auto Flip:** in *Manual* mode its timer keeps running while you record. Pause it with
  `Ctrl+J`, or use *Auto (hands-free)*, which holds Auto Flip until you have answered.
- **Typing cards** are never graded by Voice Answer: your words go into the box, and Typing
  Accuracy grades them.
- **Memory Stages** comes later: a spoken cue you mark yourself yields to this grade. On an
  overdue card, Overdue Guard keeps a [coverage](terms.md#coverage) grade only from its [trust mark](../glossary/README.md#trust-mark). [Grading order](../glossary/README.md#grading-order): see [Grading Status](../grading-status/README.md).
- **Without key phrases** nothing is graded. Japanese, Chinese or Thai answers get no score.
- **Your recording goes to the speech-recognition provider you picked:** a cloud one, or your
  own [endpoint](../glossary/README.md#endpoint) (on this computer, [omnia-infer](../glossary/README.md#omnia-infer) keeps it here).
- **The meaning check needs a Sentence embedding model:** turn on **Also check meaning**, then pick
  one in **Sentence embedding model** just below it ([Omnia’s default](../glossary/README.md#omnias-default) until you do). It lists the
  models installed on your [endpoints](../glossary/README.md#endpoint): install one on the endpoint's card in **🔑 Keys** first.
- **Endpoints and keys are per computer.** Add them on each computer you review on.
- **A narrow window** or Anki's **Hide bottom bar during review** hides the 🎤. Pick a corner in
  **Position**. The 🗣 is in the bar only while the 🎤 is.
- **In Auto mode, use headphones:** through speakers the microphone hears the card's audio.

## When something looks wrong

| You see | What to do |
|---|---|
| *"… now runs in omnia-infer: install it …"* | A choice from an older version named the deleted local engine. Pick a speech-recognition model (step 1). |
| *"No sentence-embedding model is chosen"* | Pick one in **Sentence embedding model**, just below **Also check meaning** on Voice Answer's page. It lists none? Install one on your [omnia-infer](../glossary/README.md#omnia-infer) [endpoint](../glossary/README.md#endpoint)'s card in **🔑 Keys**. Or turn the meaning check off. |
| *"Could not open the microphone"* | Check the system's microphone permission for Anki, and that a microphone is connected. |
| *"Nothing was heard"* | The recording was silent or too quiet. Move closer to the microphone. |
| No 🎤 after **Edit** | The window is too narrow, or the bar is hidden. Widen it, or pick a corner in **Position**. The shortcut works either way. |
| The shortcut does nothing | Another key already uses it; Omnia named it when you started reviewing. Pick another **Record shortcut**. |
| The card flipped by itself while you spoke | Auto Flip is timing it in *Manual* mode. Pause it (`Ctrl+J`) or switch **Mode** to *Auto (hands-free)*. |
| *No answer* although you spoke | It did not hear you start. Set **Sensitivity** to *High*, or raise **Wait for you to speak**. |
| What you said is compared with the wrong text | Add the [note type](../glossary/README.md#note-type) under **Fields per note type** and choose its **Model answer fields**. |
| A [key phrase](../glossary/README.md#key-phrases) you said is marked ✗ | The model may have misheard: open the **Pronunciation check**. Or lower **Phrase match** a little. |
| The first transcription takes long | Your own server is loading the model. Later ones take seconds. |

## Where

- *Tools → Omnia* → **Voice Answer**, under **Reviewing**: its switch and settings.
- **Note types** beside **Guide**: [a note type's own](../glossary/README.md#note-type-settings) grading;
  its answer fields stay under **Fields per note type**.
- *Tools → Omnia* → ⚙ **AI settings** → **Speech**: [Omnia's default](../glossary/README.md#omnias-default) speech model; **🔑 Keys**: your [endpoints](../glossary/README.md#endpoint) and their models.
- In the reviewer: `Ctrl+Shift+R`, or the 🎤 after **Edit**.
- [Voice Answer terms](terms.md): the words only it uses; the ones it shares are in the
  [glossary](../glossary/README.md).
