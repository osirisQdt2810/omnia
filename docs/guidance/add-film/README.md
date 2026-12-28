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
3. **Press Add a film…** there, or *Omnia · Add a film* in Anki's *Tools* menu. The first time, press **Install** in the window:
   Omnia needs its audio codec to read films.
4. **Press Choose a video or podcast…** Omnia reads what is in it and fills the rest in:
   - **English lines:** the subtitle beside the film or inside it. With none, or if you prefer, *A speech
     model listens* and writes them.
   - **Vietnamese lines:** a subtitle, or *A text model translates*, or *None*.
   - **Picture:** *Small video*, *Clearer video* or *Sound only*.
   - **Part:** leave it empty for the whole film, or try 5 minutes first: *12:30* to *17:30*.

   ![The Add a film window: a film with no subtitle, so a speech model listens](images/01-choose.png)
5. **Press Make the scenes.** You can use Anki meanwhile. A whole film takes 10 minutes or more, longer with a slow model.
6. **Look at the scenes.** ✓ is fine. ⚠ has lines to look at, listed under it. ✗ failed the sound check and
   is not ticked. Double-click a scene to hear its clip.

   ![The scenes made, each with what the sound check found](images/02-review.png)
7. **Press Add scenes.** The film is now a deck of its own: *Movie Listening::(its name)*, or under the deck you
   chose in the settings below. One Undo takes it all back.

### A podcast

Choose its sound file: *mp3*, *m4a*, *m4b*, *wav*, *ogg*, *opus* or *flac*. The steps are the same, and the window
speaks of an episode and its parts:

- **There is no picture to choose.** The card shows a wave in its place, which fills as you listen.
- **It is cut where a sentence ends,** into parts of about 35 to 75 seconds: people in a podcast talk on with hardly
  a pause.
- **A transcript helps.** An *.srt* or *.vtt* file beside it, with the same name, is used as a subtitle is.

Example: a 30-minute episode gives about 40 cards and 9 MB.

![The window with a podcast: an episode, no picture to choose, and Make the parts](images/03-podcast.png)

![A podcast's card: the wave stands for the picture](images/04-podcast-card.png)

### What the sound check looks at

| What it finds | What happens |
|---|---|
| No sound in the clip, or silence under most lines | ✗ the scene is not ticked |
| The subtitle is early or late by the same time everywhere | its times are put right, and you are told |
| Most words of the subtitle are not heard: another film, cut or language | ✗ |
| A line that is not heard as written, or has no sound under it | ⚠ on that line |
| A model's line that looks made up: the same line again and again, *Thank you* when nobody speaks, too many words, a line it was unsure of | ⚠ on that line |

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
| *Writing the lines needs a speech model* | Set one in [AI settings](../ai-settings/README.md), or choose a subtitle file. |
| *No spoken line was found* | Pick another **Sound track**, or another source for the **English lines**. |
| *The speech model hears …, not English* | The sound track is a dubbed one: pick the English one. |
| Many scenes with ✗ | The subtitle is for another release: choose *A speech model listens*. |
| *The clips were not compared with the subtitle* | No speech model is set: only the sound was checked. |
| Scenes you added before are not added again | They stay as you left them. Delete them first to make them anew. |

## Where

- *Tools* → **Omnia · Add a film** (⇧⌘F, or Ctrl+Shift+F on Windows and Linux)
- *Tools → Omnia* → **Samples** → **Movie Listening** → **Add a film…**, with the settings of
  **Add a Film** below it.

Picture: *Tears of Steel*, (CC) Blender Foundation | mango.blender.org (CC BY 3.0).
