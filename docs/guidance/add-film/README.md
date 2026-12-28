# Add a Film

## How to use

Turn a video or a podcast you have into a deck of scenes to study. Only the file is needed:
a subtitle is optional. Every clip's sound is checked before anything is added. It comes with the **Movie
Listening** sample, and each scene is a [note](../glossary/README.md#note) of its
[note type](../glossary/README.md#note-type).

1. **Install the sample once.** *Tools → Omnia* → **Samples** → **Movie Listening** → **Install**.
2. **Choose the models**, on the same pane, under **Add a Film**: the **Model that hears the film** and the
   **Model that translates**, which also names the scenes. With an English and a Vietnamese subtitle you
   need neither, and the scenes then only have a number. The questions for [Quiz and Chat](../scene-quiz/README.md) are
   written too, by the model chosen under **Scene Quiz**.
3. **Press Add a film…** there, or *Omnia · Add a film* in Anki's *Tools* menu. The first time, press **Install** on the
   screen: Omnia needs its audio codec to read films.
4. **Drop the film on the screen,** or press **Choose a file**. Omnia shows what is in it and chooses for you:
   - **Name:** click it to change it. The deck is called the same.
   - **The strip:** drag its two ends to take a part, or click a time and type one, like *12:30*. **Try 5 minutes first** picks a
     short part to begin with.
   - **English lines:** the subtitle beside the film or inside it. With none, or if you prefer, *A model listens* and
     writes them. **A file…** takes a subtitle from anywhere; you can also drop it on the window.
   - **Vietnamese:** a subtitle, or *A model translates*, or *No Vietnamese*.
   - **Picture:** *Small video*, *Clearer video* or *Sound only*, each with the most it will weigh.

   At the bottom stands about how many scenes there will be, and their deck.

   ![A film chosen: its stills, the part to make, and where its lines come from](images/01-choose.png)
5. **Press Make the scenes.** You see the scene it is at, and can use Anki meanwhile. A whole film takes 10 minutes or more, longer
   with a slow model.
6. **Look at the scenes.** ✓ will be added. **!** will be added too, and has something to look at: **To look at** shows only
   those. An empty ring is left out, because it failed the sound check. Click the mark to change it.
7. **Press a scene to play it.** Its lines stand beside it, with the reason on each line to look at. Press a line to hear it from there.

   ![The scenes made; two of them have lines to look at](images/02-review.png)
8. **Press Add scenes.** The film is now a deck of its own: *Movie Listening::(its name)*, or under the deck you
   chose in the settings below. One Undo takes it all back.

### My films

**My films…** beside **Add a film…** on the sample's page, or **My films** in the empty Add a film window, shows every film and podcast you have added,
one picture each: how many scenes, how long, and how many you have studied.

- **Press a picture** to go straight to its deck.
- **A dashed frame** is a film whose scenes are made and not added yet, because its window was closed before the last step.
  Press it to look and add, or **Throw away**. It waits until you close Anki.

Example: you close the window at step 6 to answer the phone. Open **My films**, press the dashed frame, and go on.

### A podcast

Choose its sound file: *mp3*, *m4a*, *m4b*, *wav*, *ogg*, *opus* or *flac*. The steps are the same, and the window
speaks of an episode and its parts:

- **There is no picture to choose.** The window and the card show a wave in its place, which fills as you listen.
- **It is cut where a sentence ends,** into parts of about 35 to 75 seconds: people in a podcast talk on with hardly
  a pause.
- **A transcript helps.** An *.srt* or *.vtt* file beside it, with the same name, is used as a subtitle is.

Example: a 30-minute episode gives about 40 cards and 9 MB.

![The window with a podcast: an episode, no picture to choose, and Make the parts](images/03-podcast.png)

![A podcast's card: the wave stands for the picture](images/04-podcast-card.png)

### What the sound check looks at

| What it finds | What happens |
|---|---|
| No sound in the clip, or silence under most lines | the scene is left out |
| The subtitle is early or late by the same time everywhere | its times are put right, and you are told |
| Most words of the subtitle are not heard: another film, cut or language | the scene is left out |
| A line that is not heard as written, or has no sound under it | **!** and the reason on that line |
| A model's line that looks made up: the same line again and again, *Thank you* when nobody speaks, too many words, a line it was unsure of | **!** and the reason on that line |

The words are compared only when a speech model is set.

### Settings

They are on the page of the sample: *Tools → Omnia* → **Samples** → **Movie Listening** → **Add a Film**:

- **Model that hears the film** (Omnia's default speech model). Whisper and Parakeet models time each word.
- **Model that translates** (Omnia's default text model).
- **Picture of a new film** (*Small video*).
- **Deck new films go under** (*Movie Listening*). Pick any deck, or **Add deck…** to make one. A film you
  added before stays in the deck it is in, and its new scenes go there too.
- **Compare a subtitle with the sound** (on).
- **Name each scene** (on): a title and one sentence on what is going on, at the top of its card.
- **Add films to this note type** (on).

## Watch out

- **Size.** A whole film is about 70 to 180 MB as a small video, 20 to 30 MB as sound only. All of it syncs to
  AnkiWeb and your other devices.
- **A model can mishear.** Correct a line in Anki's editor: the **Lines** field has one row a line.
- **Music can hide a made-up line.** The check hears loudness, not meaning. Trust your ears.
- **A cloud model is sent the film's sound.** A model on your own computer keeps it there.
- **Use films you may use**, for yourself only. Omnia does not download films or subtitles.
- **Subtitles that are pictures** (from a DVD or Blu-ray) cannot be read: let a speech model listen.

## When something looks wrong

| You see | What to do |
|---|---|
| *Writing the lines needs a speech model* | Press **Choose a model…** beside it, or take a subtitle with **A file…** |
| *No spoken line was found* | Pick another **Sound track**, or another source for the **English lines**. |
| *The speech model hears …, not English* | The sound track is a dubbed one: pick the English one. |
| Many scenes left out | The subtitle is for another release: choose *A model listens*. |
| *It cannot be played here* | Press **Play it in your own player** beside it. |
| *The clips were not compared with the subtitle* | No speech model is set: only the sound was checked. |
| The film is nowhere in Anki | Scenes are saved only when you press **Add … scenes** on the last step. Open **My films**: a dashed frame is a film not added yet. |
| Scenes you added before are not added again | They stay as you left them. Delete them first to make them anew. |

## Where

- *Tools* → **Omnia · Add a film** (⇧⌘F, or Ctrl+Shift+F on Windows and Linux)
- *Tools → Omnia* → **Samples** → **Movie Listening** → **Add a film…**, with the settings of
  **Add a Film** below it.

Pictures: *Tears of Steel*, (CC) Blender Foundation | mango.blender.org (CC BY 3.0); an episode of VOA Learning English (public domain).
