# Voice Answer

## How to use

Voice Answer lets you say your answer instead of typing it. By default your speech is recognised
on your own computer.

You study a speaking card:

1. **Install the speech engine, once per computer.** *Tools → Omnia* → the ⚙ at the left of **AI**
   (**AI settings**) → **Native runtimes** → switch on **Speech recognition (faster-whisper,
   local)**.
   - It downloads about 250 MB. Without Python 3.10 or newer, Omnia also downloads its own Python
     (25–70 MB).

   ![AI settings, Native runtimes: the Speech recognition (faster-whisper, local) row](images/01-runtime.png)
2. **Switch Voice Answer on.** **Speech recognition model** stays on **Omnia's default**: each
   computer's own size, `small.en` out of the box.
   - A cloud service or omnia-infer is picked here too: see [AI settings](../ai-settings/README.md).

   ![Voice Answer's page: Record shortcut, Speech recognition model and Mode](images/02-pane.png)
3. **Meet the card.** It asks *Describe your morning routine.* Its **KeyPhrases** field lists the
   points to cover, separated by `||`: *wake up || have breakfast || take the bus || listen to a
   podcast*.
   - Another field name? Add the note type under **Fields per note type** and pick its **Key
     phrases field**, **Model answer fields** and **Language**.

   ![The question side: the bar reads Edit, 🎤, 🗣 and the Grading Status label](images/03-question.png)
4. **Speak.** Press `Ctrl+Shift+R` (`Cmd+Shift+R` on macOS), or the 🎤 after **Edit**. The button
   turns red: **Recording…**. Say your answer.
   - The first time, your system may ask whether Anki may use the microphone: allow it.
   - The first answer downloads the model: about 80 MB (`tiny`) to 3.1 GB (`large-v3`).

   ![The 🎤 button reads "Recording…" in red](images/04-recording.png)
5. **Stop and read the result.** Press the shortcut again. The card turns over: **You said:**,
   *3/4 key phrases (75%)*, and the missed phrase with ✗.
   - With **Grade speaking cards from coverage** on, 75% is under **Good from** (`0.8`) but over
     **Hard from** (`0.5`): the label reads *→ Hard by Voice Answer*.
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
- **Memory Stages** comes later: a spoken cue you mark yourself replaces this grade. Overdue Guard
  leaves a coverage grade alone. Grading order: see [Grading Status](../grading-status/README.md).
- **Without key phrases** nothing is graded. Japanese, Chinese or Thai answers get no score.
- **A cloud engine** receives your recording. The local engine sends nothing.
- **The engine is per computer.** Switch it on on each computer; switching it off removes the
  models too.
- **A narrow window** or Anki's **Hide bottom bar during review** hides the 🎤. Pick a corner in
  **Position**. The 🗣 is in the bar only while the 🎤 is.
- **In Auto mode, use headphones:** through speakers the microphone hears the card's audio.

## When something looks wrong

| You see | What to do |
|---|---|
| *"… isn't installed — enable it in …Native runtimes"* | Switch on the speech engine (step 1) on this computer. |
| *"Could not open the microphone"* | Check the system's microphone permission for Anki, and that a microphone is connected. |
| *"Nothing was heard"* | The recording was silent or too quiet. Move closer to the microphone. |
| No 🎤 after **Edit** | The window is too narrow, or the bar is hidden. Widen it, or pick a corner in **Position**. The shortcut works either way. |
| The shortcut does nothing | Another key already uses it; Omnia named it when you started reviewing. Pick another **Record shortcut**. |
| The card flipped by itself while you spoke | Auto Flip is timing it in *Manual* mode. Pause it (`Ctrl+J`) or switch **Mode** to *Auto (hands-free)*. |
| *No answer* although you spoke | It did not hear you start. Set **Sensitivity** to *High*, or raise **Wait for you to speak**. |
| What you said is compared with the wrong text | Add the note type under **Fields per note type** and choose its **Model answer fields**. |
| A key phrase you said is marked ✗ | The model may have misheard: open the **Pronunciation check**. Or lower **Phrase match** a little. |
| The first transcription takes long | The model is downloading; a progress window says so. Later ones take seconds. |

## Where

- *Tools → Omnia* → **Voice Answer**, under **Reviewing**: its switch and settings.
- *Tools → Omnia* → ⚙ **AI settings** → **Native runtimes**: the speech engine.
- In the reviewer: `Ctrl+Shift+R`, or the 🎤 after **Edit**.
