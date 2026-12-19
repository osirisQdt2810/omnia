# Pronunciation check

## How to use

The Pronunciation check shows whether a misheard word was you or the speech model.

You answered a [speaking card](terms.md#speaking-card) by voice, and a word you said is marked wrong:

1. **Open the panel.** On the back, press **🗣 Pronunciation check** under what you said. The 🗣 in
   the bottom bar, or `Ctrl+Shift+K` (**Pronunciation check shortcut**), does the same. It opens as
   a panel on the right, beside the card.
   - Drag its left edge to make it wider or narrower; it keeps that width next time. **✕** or
     `Esc` closes it.
   - The row at the top: **▶ Replay mine** plays your own recording, **🔊 Hear the answer** says
     the answer in your default voice, **↺ Re-run on this audio** hears and weighs the same
     recording again from the start (after a model finished downloading, or omnia-infer came
     back), **↻ Try again** records you again (step 2), and **Listen to** switches between
     **Words** and **Sounds** (step 5).
   - The card under it is what the model heard. Its first line names the model, how sure it was
     overall and how long your recording is. Under **Heard** is the text it wrote: a dotted
     underline marks a word it was unsure of; a wavy one and **?** mean it nearly guessed. Point at
     a word to see how sure it was (*34% sure*); the **ⓘ** says what the lines mean.
   - **Fit to the answer** says how well your recording fits the answer (step 2).
   - **Each word of the answer** gets a box, with how sure the model was under it (*97%*). A
     **red** word was heard differently: under it, *heard "…"* (what the model heard) or *not
     heard*; its **🔊** says it. A word you said beyond the answer gets a dotted box: *extra
     word*, with the word under it. The pill beside the heading says how many words were heard
     right: **✓** all of them, **✗** not all.

   ![The Pronunciation check panel: the row of buttons, what the model heard, Fit to the answer, each word of the answer](images/p01-panel.png)
2. **See the fit, and try again.** **Fit to the answer** weighs your recording against the
   answer and against what the model wrote, and shows how well it fits the answer, from 0 to
   100%:

   | The bar | It says | What to do |
   |---|---|---|
   | 80% or more, green | **Sounds right** | Your recording supports the answer, even if the model wrote another word. |
   | 50 to 80%, orange | **Close — check the highlighted sound** | The letters that differ are highlighted: say that part more clearly. |
   | under 50%, red | **Sounds like something else** | Your recording fits the other word better: practise the word. |

   The line under the bar names the other word: *Your audio fits "pounce" 63% as well as
   "pounds"*. For a sentence with key phrases, each key phrase has its own bar. Without key phrases, a
   long answer has its own bar, then one per stretch heard otherwise (*felt* for *fell*). In **Sounds**
   mode, the sound heard otherwise is shown beside the share (*/s/*); point at it for the
   difference. The title names the **Scoring method**; the bands are only a display.

   **Try another hint level.** Under **Fit to the answer**, **Bias recognition** starts on your
   note type's level: **Off**, **Acoustic check**, **Light**, **Lead-in**, **Sound-alikes** or
   **Full**. Pick another to hear the same recording at that level, as grading would, with the
   note type's settings as they are now (its Context fields, Lead-in fields, Sound-alikes to mix
   in, acceptance and models): nothing is set in the panel. *Heard at Light: "…"* says what that
   level heard. Only the **Acoustic check** has bars; a level that hints also shows the words, the
   answer's own in green; a level being heard shows a spinner.
   - A level that cannot run on this card is marked with a red dot, and picking it shows a red
     line right under the picker naming what is missing: *Missing: a Scoring model…*, *Missing:
     Context fields…*, *Missing: Lead-in fields…*, *Missing: a one-word answer…*, or a speech
     model that reads no hint.
   - The line under it warns that hints and scoring work only with some models; **Which
     models? →** opens [the list](README.md#which-models-can-hint-and-score).

   ![Bias recognition under Fit to the answer on Light: a red line names the missing Context fields, then the warning with Which models?](images/p06-levels.png)

   Then listen and say it again without leaving the panel: **▶ Replay mine**, **🔊 Hear the
   answer**, then **↻ Try again**. Speak, and press **■ Stop**. Your new recording is heard and
   weighed the same way, and the bars update. The card keeps the grade of your first answer.

   **Fit to the answer** needs a **Scoring model** (*Voice Answer* → **Bias recognition** →
   **Acoustic check**, see [Bias recognition](README.md#bias-recognition)), or the note type's own
   ([A model per note type](README.md#a-model-per-note-type)). Without one, the card shows a line
   saying where to choose it.

   ![Fit to the answer on a word card: pounce heard as Pounds, 63%, the letters "ce" highlighted](images/p05-fit.png)
3. **Ask "Is it me or the model?"** It appears only when a word was missed. A synthetic voice reads
   the answer, and the same model transcribes it. **What it means** then gives one line per wrong word:

   | On the synthetic voice, the model… | Verdict |
   |---|---|
   | also hears the word wrong | The word is hard for this model. Try a bigger one. |
   | hears the word right | The model can hear it, but not the way you said it: practise it. |

   ![What it means: one verdict line per misheard word](images/p02-verdict.png)
4. **Re-check with another engine.** Open **› Re-check with**, pick a [provider](../glossary/README.md#provider) and model, and press
   **Re-check**: your same recording is heard again, in a new card under the others (the newest on
   top), with its own **Fit to the answer**. If the other one hears you right, the first was the
   weak link.
   - **Re-check with** starts on the model you last re-checked with here; the first time, on the
     model that heard your recording (the note type's own, when it has one). An engine you have
     not set up yet errors until you add its key or [endpoint](../glossary/README.md#endpoint).
   - A long name in a list ends in *…*: point at the list to read it whole.
   - **Hint the expected answer** (beside **Mode**, on by default) tells the speech model the
     answer the card expects before it hears your recording, as grading does. Untick it to hear
     what the model makes of your recording alone; your recording is heard again at once. The
     panel remembers it.

   ![Re-check with: Provider, Model, Mode, Hint the expected answer, and the re-check's own card](images/p03-recheck.png)
5. **Hear your sounds.** In the panel, set **Listen to** to **Sounds** and pick a **Sounds
   model** just below it. The panel remembers both, and adds a section with one card per word
   of the answer:
   - **should sound** is the word in sound symbols (IPA, such as */s ɜː v/*); **heard** is what the
     sounds model heard there.
   - A card with a red edge has differences, one line each: */ɜː/ heard as /oʊ/* (you made another
     sound), */f/ not heard*, or *extra /t/* (a sound you added).
   - *no reference sounds* marks a word with no known sounds (a name, a number): it is skipped.
   - **Is it me or the model?** also sends the synthetic voice to the sounds model: if it hears a
     difference on the synthetic voice too, the sounds model is the weak link for that word.
   - For an answer of one word, the sounds come first in the result, before the words heard: a
     word said alone is where a speech model guesses most, so its sounds are the fairer verdict.

   The sounds model is one that hears sounds rather than words, installed on a server of your own
   (see [Local server](../local-server/README.md#which-speech-models-to-install)). None yet: the
   link under the picker opens **🔑 Keys**, where you **⬇ Download** it in your server's **Speech
   model** list.

### Words vs Sounds: how the check works

1. **The shared steps.** You answer by voice and Voice Answer keeps your recording. The speech
   model turns it into words (for example *Stove*), and Voice Answer grades those words against
   the answer (*surf*). The sounds model plays no part in grading. On the back, the 🗣 or the
   shortcut opens the check, where **Listen to** offers **Words** or **Sounds**.
2. **Words.** The speech model's words are compared with the answer. A speech model (your note
   type's, or the one picked in **Re-check with**) returns words, each with how sure it was. Each
   word of the answer is compared, and a wrong one is shown in red: *surf → heard "Stove"*. You
   learn which word was wrong, not which sound.
3. **Sounds.** A phoneme model hears you sound by sound. Your recording and the answer's text go
   to the sounds model: wav2vec2 trained to write sounds rather than words (a phoneme CTC
   model), run as ONNX by omnia-infer on the CPU. It hears your recording as sounds, */s t ɑː
   f/*, without guessing words, and turns the answer into its expected sounds, */s ɜː f/*, from
   a pronunciation dictionary. The answer only gives the sounds to compare with: it never
   steers what the model hears, so a sounds model is never hinted. The two are lined up:

   ```
   standard: s – ɜː f
   you:      s t ɑː f
   ```

   The differences are named: an extra */t/* after */s/* (a pause that sounds like "st"), and
   */ɜː/ heard as /ɑː/* (a vowel too open). You learn exactly which sound to practise.

| | Speech model | Sounds model |
|---|---|---|
| Gives | words | sounds |
| Used for grading | yes | no |
| Where | Voice Answer, and **Words** here | **Sounds** here only |
| Answers | "Which word did you say?" | "How did you pronounce each sound?" |
| Hinted with the answer | while **Hint the expected answer** is ticked | never |

**Diagnostic only:** Sounds never changes the card's grade, and picking a sounds model never
replaces Voice Answer's speech model.

### In the playground

1. **Try it without a card.** *AI settings* → **Speech** → **Test playground**. Type
   what you mean to say in **Expected text (optional)**, then record or choose a file.

   ![AI settings, Speech: the Test playground with Expected text (optional)](images/p04-playground.png)

## Watch out

- **It never changes the grade.** Nothing you pick here (hint, Listen to, models) reaches the
  grade, and neither does a recording made with **↻ Try again**.
- **↻ Try again uses the microphone.** While Voice Answer is recording or transcribing an
  answer, it waits; the record shortcut stops a recording made in the panel.
- **Your recording is temporary.** It is kept on this computer until the next card, the end of the
  review, or Anki closing. It is never saved in your collection or synced.
- **Every speech engine is reached over the network.** It receives the recording again, and the
  synthetic voice too; some report no confidence per word.
- **Auto Flip** waits while the panel is open: the card is not graded by its timer.

## When something looks wrong

| You see | What to do |
|---|---|
| No **Pronunciation check** button | It shows only on the back of a card you answered by voice, until the next card. Use the 🗣 in the bottom bar or `Ctrl+Shift+K`. |
| The 🗣 in the bottom bar is dimmed | Nothing to check yet: answer the card by voice, then show the answer. |
| *"No recording of this card is kept"* | The recording was let go when the card changed. Answer the card by voice again. |
| **🔊** or *Is it me or the model?* shows a voice error | Set a default voice in *AI settings* → **Sound**, and press **Run test** there. |
| **Re-check** takes long the first time | That model size is downloading; a progress window says so. |
| No bar under **Fit to the answer**, only a line | No **Scoring model** is chosen. Pick one in *Voice Answer* → **Bias recognition** → **Acoustic check** (a Whisper model on omnia-infer 1.3 or newer). |
| *"Fit to the answer could not be weighed: …"* | The Scoring model could not run; the message says why. Start or update omnia-infer, or pick another Scoring model, then press **↺ Re-run on this audio**. |
| A red *Missing: …* line under **Bias recognition** | That level cannot run on this card: do what the line names (choose a Scoring model, the note type's Context fields, a speech model that reads a hint), or pick another level. |
| *"Hearing your take at …"* for long | The model is loading or downloading. Wait, or press **↺ Re-run on this audio** once it is ready. |
| **↻ Try again** says Voice Answer is using the microphone | Wait until the answer is transcribed, then press it again. |
| *"Re-check failed: …"* | The model picked in **Re-check with** could not run; the message says why. Pick another, or set it up in *AI settings*. |
| *"Choose a Sounds model…"* in the Sounds section | Pick one in **Sounds model**. None listed: press **Download a sounds model in AI settings → Keys**, then **⬇ Download** the sound recogniser in your server's **Speech model** list. |
| *"This server answered without sounds…"* | The server is older than 1.2, or the model picked hears words. Update the server, or pick the sound recogniser. |
| Many sounds marked on a word you are sure of | The sounds model can mishear too: press **Is it me or the model?**. A difference on the synthetic voice as well is the model's, not yours. |
| The panel covers the card | The window is too narrow for both. Widen the window, or drag the panel's edge to make it narrower. |

## Where

- On the back of a card you answered by voice: **🗣 Pronunciation check**, the 🗣 in the bottom bar,
  or `Ctrl+Shift+K`.
- In the panel itself: **▶ Replay mine**, **🔊 Hear the answer**, **↺ Re-run on this audio**,
  **↻ Try again** and **Listen to** (Words or Sounds) at the top; **Fit to the answer** in each
  card, with **Bias recognition** on your recording's card; **Re-check with** and
  **Hint the expected answer**, **Sounds model** and its link to *AI settings* → 🔑 **Keys**.
- The Scoring model for **Fit to the answer**: *Voice Answer* → **Bias recognition** → **Acoustic
  check** → **Scoring model**, or a note type's own under **Note types / cards**.
- *AI settings* → **Speech** → **Test playground**: the same panel, under a transcribed take.
