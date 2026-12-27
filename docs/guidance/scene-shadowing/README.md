# Shadowing

## How to use

Say a line of the film after the actor, and see how close you were. It works on the **Movie Listening** sample's
[card](../glossary/README.md#card), in the mode **Shadowing**, on a computer with Omnia.

1. **Turn on Voice Answer** once: *Tools → Omnia* → **Reviewing** → **Voice Answer**. Its microphone and its speech
   model hear you.
2. **Open a scene and choose Shadowing.** The line plays; each word stands over the way it is said.

   ![A line of the scene with IPA under each word, and the microphone](images/01-your-turn.png)
3. **Press the microphone and say the line.** It stops by itself when you pause, or when you press again.
4. **Read the result**, do the one thing under **Improve this first**, and press **Record again**.

   ![A result: 82%, with completeness, sounds and pace, what to improve first, and the original beside your take](images/02-result.png)
5. **Press Next** when you are happy with it. Your last recording is the one that counts.

### What the result says

| Part | What it is |
|---|---|
| **Completeness** | How many words of the line were heard: *10 of 11 words* |
| **Sounds** | How many sounds of those words were heard as they should sound: *~32 of 34*. Only with a model that hears sounds |
| **Pace** | Your time beside the actor's, and pauses the actor does not make |
| The number | The average of these, never more than Completeness |

In the line, green words were heard, red ones were not, and a dotted one had a sound heard as another: *θ → t*.
On the strip under the film a line said well is green, one that came close is amber, and one hardly said is red.
Under the line, **Original** and **You** have a block for each word, on one scale. A dashed box is a pause of yours. Press ▶ to hear
either.

Example: *You stopped 0.7 s before “takes”. Say “the boat takes two” in one go.*

### Hear your sounds too

Under **Model that hears sounds**, pick *wav2vec2-phonemes-large* on an omnia-infer server of yours
([how to get one](../local-server/README.md)). Without it, the card leaves **Sounds** out.

### Settings

- **Record my lines in Shadowing** (on).
- **Show IPA under the line** (on). A button on the card shows and hides it too.
- **Show how each line went** (on). Off, you only record and listen to yourself.
- **A line is said well from** (*85%*). Under it the card suggests **Record again**, from it on **Next**.
- **How much Pace counts** (*In full*, as the other parts), half, or shown only.
- **Check my sounds too** (on) and **Model that hears sounds** (none until you choose one).

## Watch out

- **It is not a mark for pronunciation.** Models hear you, and they can be wrong; **Sounds** therefore has a ~. It never
  grades the card.
- **IPA is American, as in a dictionary.** An actor may say a word another way.
- **Your recording is not kept.** It is deleted at the next recording, the next line, or the end of the card. It only goes to
  the models you chose.
- **Pace compares your time and your pauses with the actor's.** Its limits were set with computer voices. If it feels too
  strict, let it count less.
- **With Voice on**, you need not press anything: the line is heard when it is your turn, then measured, and the card waits
  until you have read the result.
- **On AnkiDroid and AnkiMobile** there is no Record: the card leaves you a pause to say the line.

## When something looks wrong

| You see | What to do |
|---|---|
| *To record your line, turn on Voice Answer in Omnia* | Turn it on, then open the card again |
| *Nothing was heard* | Speak closer, or pick another microphone in [Voice Answer](../voice-answer/README.md) |
| No **Pace** | The speech model gives no word times, or the scene has none: a Whisper or Parakeet model gives them |
| *Sounds: no answer* | The sounds model did not answer: test it in [AI settings](../ai-settings/README.md) |
| The first result takes long | A model of your own is still starting: opening Shadowing wakes it, which takes about ten seconds |

## Where

- The card of the **Movie Listening** sample → **Shadowing**.
- *Tools → Omnia* → **Samples** → **Movie Listening** → **Shadowing**.
