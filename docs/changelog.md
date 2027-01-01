# What's new in Omnia

## Unreleased

- **New: Translate.** Select a text in the browser or on the desktop, press the clipper's new translate button, and read it in
  your own language. Switch **Translate** on in *Tools → Omnia*, and update the clippers. Each clipper has its own language,
  Vietnamese to start with; the model is chosen on Translate's page, and a model made only for translation works too.
- **Fixed: with a Bluetooth headset, a card's audio could start four seconds late.** After a quiet card, a Mac let the headset
  stop just as the next audio began. With **Bluetooth headset** on *Wait for the switch*, Voice Answer now keeps it awake while
  you review, with the microphone closed and the sound at full quality.

- **Fixed: the usage tables in AI settings.** On **Sound**, the model and the voice now have a column each, and each of your own
  servers has its own rows and its own count. Pictures and sounds that came back are shown by size, numbers are easier to read, and
  what you use most comes first. What was counted before is kept.

- **Fixed: AnkiVocabulary, the word family table.** A word whose sound has only plain letters (*creek*, /krik/) showed the sound where
  its meaning belongs. Update the sample to have it.

- **Listen again at most.** Voice Answer listened again three times when it heard nothing. Under **When nothing is heard, listen
  again**, each note type or card now sets its own number; 0 is no limit.
- **Shortcuts: other add-ons keep their letters.** **Turn off letter shortcuts while reviewing** now turns off only the letters Anki
  itself uses, so *C* of an add-on that flips the card back works again.
- **A very small speech model: TinyASR.** With omnia-infer 1.9, *Speech to text* offers it for English, Spanish, Italian and
  Portuguese. It is quick on any processor and meant for whole sentences; for a single word, keep a Whisper model.
- **Fixed: Anki could stand still for 15 seconds on a Mac when the microphone gave no sound.** A headset with a loose plug was
  enough. Anki now stays usable, and only that answer is lost.

## New in 0.9.3

- **Several settings for one note type, each with a name.** Every row under **Note types / cards** has a new **List** icon: keep as
  many settings as you have ways to study it, name them, and press the one for today. Each feature keeps its own list.
- **Voice or keyboard, for each note type.** *Answer the items by* was one choice for the whole computer. A note type or a card now
  has its own, and the ⌨ / 🎙 button changes it there. So do **Wait for the card's audio** and **Show the countdown ring** (Auto Flip), and
  the step, the limits, **Remember** and **Show the new speed** (Audio Speed), and the label of **Grading Status**: its tab
  has a **Note types / cards** button too.
- **Wait before the next card.** On the **Advanced** tab: the card stays up to 5 seconds before
  Voice Answer goes to the next one, whatever moved it on (0 by default).
- **Fixed: a word said again a little softer was not heard.** With **Noise handling** on **AI**, Voice Answer waited for it to be as
  loud as in a noisy room even when the model was sure it was speech. It now takes it about 8 dB softer.
- **A tone, and nothing more.** Under *Say the result and the item*, **Read the item back** can now be turned off: a right word
  sounds the tone (or *Correct*) and the next card comes.
- **Round 1 has its own switch.** It is on the **Round 1** tab, as Round 2's is on its own; **Both rounds** holds only what they share.
- **Say a word to move on: say or type as many as you like.** Five synonyms at once were refused even when they were
  right. A list is now judged word by word: one right word moves the card on, as long as at least half of the list is on the card.
  Typed, each word shows green or red on its own, and one of the green ones, at random, is read back.
- **What you type has to be spelt right.** *fre* no longer passes for *free*: the tolerance of a spoken answer is for your voice only.
- **Answer a round while the card's audio plays.** A new switch on **Round 1** and on **Round 2**: say or type your
  synonym while the example is still playing. Omnia keeps quiet meanwhile, and the card moves on once its audio has ended. Off by default.
- **Type a new word, say an old one.** *Answer the items by* has a third way, **Auto**: the items are typed while you learn a
  card and up to the review you set (the first by default), and said after that. Each round has its own.
- **Typed Answers is now Shortcuts.** Any key can submit what you type: press *Default*, or the other button and the key you
  want. A new switch turns Anki's letter shortcuts off while you review, so a word typed before its box shows opens no window.
- **The Assistant answers any question about a language, however short.** *viable là gì*, *what is viable*, *viable vs
  feasible*, *cách dùng viable*, grammar terms, how to practise listening: it no longer refuses them, and over a card it no
  longer says that the note does not mention the word. A Vietnamese question about an English word gets a Vietnamese answer.

## New in 0.9.2

- **My films.** One picture for every film and podcast you have added; press it to go to its deck. It is beside
  **Add a film…** on the sample's page, and in the empty Add a film window. Scenes that were made and not added wait there too, until you close Anki.
- **Add a film and Add tapes: nothing is lost by closing the window too early.** Closing while they work now asks first, and
  once the scenes or tapes are added, Anki shows the deck they went to.
- **Large changes to your cards no longer end in an error.** Anki keeps thirty undo steps, so a move into more than thirty
  decks, for example, was done but told as failed. It is now simply done.
- **The Study Path guide speaks of both courses**, IELTS and Interview Prep: what opens what, after how many days, and how to
  tag the notes of each.
- **Dictation Notebook:** a tape with no line that can be read no longer raises an error.

## New in 0.9.1

- **A random voice from your own server.** In Smart Notes, a sound row that speaks with a model of your server offers
  **Random voice (Vietnamese)**, or another language, when the model has two or more voices of it. Each note gets one
  of them and keeps it, on every computer. Open *AI settings → Sound* once while the server runs, so that Omnia knows
  its voices.
- **Add a film looks like a cinema, and is easier to follow.** Drop a film or a podcast on the screen. Its pictures show
  the part you take, with two handles to drag, and each choice says what it means and how much it weighs. The scenes then come
  as a sheet of pictures: press one to play it in the window and read its lines, with the reason beside a line to look at.
- **Add tapes is now the cassette player and the notebook of its own cards.** Your decks stand on the notebook's lines, and a
  line that differs from the sound shows which words. **Complete older scenes** has a small cinema of its own.
- **Add a film has a shortcut**, ⇧⌘F (Ctrl+Shift+F on Windows and Linux), and its entry in Anki's Tools menu reads like
  Auto-Flip's: *Omnia · Add a film*.
- **Say a word to move on: each round is said or typed on its own.** Type a synonym in round 1, then say an antonym in
  round 2, or the other way round: only the way of the round being asked shows. What the two rounds share is on a tab of
  its own, **Both rounds**.
- **Movie Listening: a note whose lines cannot be read** no longer breaks the card's **Repeat** button and its *Quiz*,
  which now says how a line is written.
- **Hiding words on a card: no more error in the log** when other work on your collection happened at the same moment
  as Omnia marked the card templates.

## New in 0.9.0

- **Dictation Notebook, a new sample.** A picture, a cassette player and a notebook: hear a sentence, write its key
  phrase, and once you know the tape, every word. Each word is checked as you finish it, British or American, *he's* or
  *he is*. **Add tapes…** makes tapes from listening notes you have, and shows the lines whose text is not what the
  sound says. Your notes stay as they are.
- **Idea by Idea can grade a card by the share of its words**, all of them together, beside its weakest line.
- **Samples keep their own colours when Anki turns dark while it runs.** Faces and drawings no longer look like
  negatives. AnkiVocabulary looks as it did.
- **Add a film… with more than about thirty scenes** no longer ends in *They could not be added* although they were.
- **IELTS Listening and Reading: one card is a whole lesson.** It opens with its title, what is
  happening and what to do, then asks part by part, with the whole conversation or passage one
  click away. Listening has *Fill in* and *Dictation*; Reading has *Main idea*, *Find the sentence*
  and *True or False*; both have an *Exam* card laid out like the computer test.
- **Auto Flip can wait up to 15 minutes** (was 2), for a card that asks you to write.
- **IELTS Speaking: a card is a whole lesson, across the desk from the examiner.** A note is a topic, or a
  Part 2 card with its discussion. *Ask* has you answer in your own words, *Shadow* say a strong answer the
  same way, *Talk* do it as in the test, Part 2 on its own clock. Each part of the test has its three cards,
  and the (i) beside the title says how to study the one you are on. Your old cards stay as they are.
- **IELTS Writing: a card is a whole question.** A note is one essay question, or one Task 1 figure, and the
  question stays in view while you work on the parts of its answer. *Plan* them in a few words, write the key
  sentences on a *Frame*, *Fix* another student's, then *Draft* the whole text part by part; each opens the next.
  The card itself points out a part mostly copied from the question, figures in an overview and a part far too
  short, and grades such a part Hard at most. Press a figure to see it large. The Exam stays whole, and your old
  cards stay as they are.
- **Learning Quiz: a card is a round of a lesson.** Up to six questions, asked in order: pick an option,
  type a value, put lines in order, or answer in your own words. A teacher opens the round, every option says
  why it is right or wrong, and what you learned stays beside the next question. One wrong answer brings the
  whole round back. Your old Quiz and Self cards stay as they are.
- **Interview Speaking: a note is a whole conversation.** On a video call, each question is a card of its own,
  with who asks, the situation and what was said before in view. You answer part by part, see which facts you
  stated, and hear a strong answer. *Full conversation* asks every question in one go, once each is secure, and
  shows a question you did not catch when you ask it to. Your old Ask, Order, Shadow and Run cards stay as they are.
- **Memory Stages: a card can wait for a whole series.** Under **Card order**, card templates that differ only
  in their number can be waited for together: *opens after every Question card*. One you suspend is not waited for.
- **An update says when no card is made.** Before you update a sample, the summary no longer announces new cards
  for your notes when the new cards need fields your notes do not have yet.
- **A lesson card goes on where you were.** When Anki draws it again, or you leave for the deck list and come back,
  the parts you handed in and the words you were typing are still there, in the four IELTS skills, Learning Quiz and
  Interview Speaking. Their number keys pick, and what you type goes into the answer box even after a click beside
  it.
- **Teacher's Note.** On the Speaking, Writing and Interview cards and on Learning Quiz's open questions an AI model
  reads each answer: it ticks what the answer does, says one thing to fix and gives your own words back, better. You
  can change every tick. Without a model you tick them yourself. Each note type, and each card, can have a model of
  its own.
- **Lesson cards are yours to set.** For each note type, **Idea by Idea** lets you choose what grades the card (the
  lowest idea, the average, or the share right) and whether what the teacher says first plays every time. **Teacher's
  Note** can write in Vietnamese and name up to three things to fix. The limits that decide what you are told, such
  as when an answer is too short, are there too, under **Fine tuning**.
- **Movie Listening 2: say a line and see how close you were.** The film card has a new look and seven ways to work.
  *Shadowing* records your line and compares its words, sounds and pace with the actor's, then names one thing to
  improve. A line shows how each word is said, and in *Subtitles* a click on a word shows its meaning there. *Quiz*
  asks what the scene means, with a hint and the reason why. *Chat* talks about it with you in the Assistant's panel, and
  says your sentence better. Fill in can leave out up to three words. Press **Complete older scenes…** on the sample's
  page to give the scenes you have their IPA and questions. The note type gets three fields, so AnkiWeb asks once for a
  full sync.
- **Add a Film takes podcasts.** Pick a sound file: it is cut into parts at the end of a sentence, and its card shows
  a wave that fills as you listen. In Anki's Tools menu the entry now reads *Omnia: Add a film…*.
- **Target Band.** Set the IELTS band you aim for once, or one for each skill: the Exam cards say what it needs, and
  grade Writing and Speaking against it. It was 7.5 for everyone.
- **See what a sample uses, and where it is set.** A sample's page lists every feature it uses, on or off, with
  **Open**. Under a feature's settings, **Set in other features** shows what Voice Answer, Auto Flip and the others
  are set to for that note type, and takes you there. Each sample's page opens with two lines on what you do with
  it, and has a drawing of its own.
- **Voice Answer: speak as soon as ✓ or ✗ shows.** After a try on the back, the microphone opens with
  the mark while Omnia still tells the result or reads the word back; say the next word and it stops.
  It needs headphones. On the new **Advanced** tab of **On the answer** you can switch it off, and have right
  and wrong told by a **Short tone** instead of a voice.
- **Vietnamese voices on your own computer.** The local models gain VieNeu-TTS: 25 voices from the North, the Centre
  and the South, on Windows, macOS and Linux, with no graphics card. It takes the place of VietTTS; where you had
  chosen that one, Omnia uses the new one, with its own first voice. Press **Update** on the local models to get it.
- **Audio Speed leaves the Tools menu.** Its seven entries are gone; its shortcuts work as before.
- **Voice Answer's settings are easier to read.** Under **Grading**, and where you list the fields to say,
  everything is on one surface: a line, a heading and the indent say what belongs to what, with no box
  inside a box. Nothing you have set changes.
- **Interview Speaking: every conversation has its sound.** One with fewer than twelve questions gets its
  question and answer audio too; before, only its opening was made. Each interviewer has a voice of their own,
  and the strong answers are said by another.
- **Installing or updating a sample asks in one screen.** A first install of Interview Prep listed what was new
  in every version it ever had, and the question ran off a small screen. It now says only what it will create;
  an update lists the three newest versions and counts the rest.
- **Interview Speaking: Full conversation comes whichever questions you leave out.** With *Question 2* and
  *Question 3* both empty, its card was missing.
- **Interview Speaking says rates in words.** "5 TB/s" is said as "5 terabytes per second", "40 tok/s" as "40
  tokens per second" and "20 µs" as "20 microseconds". Only lines with such a unit, or with `===`, get a new
  clip, the next time their audio is made.
- **Smart Notes leaves no old sounds behind.** A sound or picture made again used to leave the old file in the media
  folder, unless a batch made it, and an update of a sample that Anki closed on left all its new ones. The old file
  now goes to Anki's media trash (*Tools → Check Media* can bring it back).
- **Smart Notes keeps the gaps of a quiz.** A gap written `___` in an AI answer was read as italics, so a
  word-family question showed its gap at the end of the sentence; and a quiz the model put in a code
  block asked nothing. Both are read as they are now. For notes made before, generate the quiz again.
- **An edit while reviewing never empties a field.** When a field made again after your edit comes back
  empty, the one you had stays.
- **AnkiVocabulary: a click in a box no longer changes the note.** With the *Edit Field During Review*
  add-on, clicking the synonyms, antonyms, word family or phrases could save the drawn table over your
  list. The box now shows the list while you edit it and saves only what you changed.
- **A voice for each note type.** On a note type's or a card's page, Voice Answer's **Sound model** (**On
  the answer**, **Sounds**) now has a menu of its own: provider, model, then voice. Every Sound menu
  also lists more English voices of Edge TTS, by country: American, British, Australian and others.
- **Voice Answer says when the microphone is too quiet.** After a question where nothing was heard, it
  tells how loud the microphone was when that is far below a voice: a loose plug or a mute switch.
- **Say a word to move on always waits for the card's audio.** Its box **while the audio plays** is gone;
  saying the answer again keeps its own.
- **IELTS Listening opens like the real test.** A narrator says who is speaking and what to do, a short
  silence follows, and the conversation plays whole, from its first line to its last. A phone call
  rings and sounds like a phone call, a lecture like its hall. *Full conversation* plays the whole
  recording and marks the line being said. For lessons you already have, clear their audio fields and
  generate them again.
- **Idea by Idea.** On those cards Auto Flip and Voice Answer work part by part with the settings you
  already have: they go on to the next part, and turn the card after the last. **Voice** and
  **Auto** switch them on the card itself. The lesson's grade is that of its weakest part.
- **Movie Listening: a new card.** The scene's title and what is going on, the film, then its lines running
  with the sound. Five modes, *Listen first* to *Fill in*, and you answer inside the line itself. Go from
  line to line with the buttons or the arrow keys; hold **R** to repeat one. **Voice** and **Auto** work
  line by line, and the card turns over at the end. The back suggests a button; you still grade the card.
  Films you added keep working.
- **Shadowing is part of the card now.** Press **Voice** on a film scene instead of *Say it*: the separate
  feature is gone, and your lines are heard with Voice Answer's own settings.
- **Add a Film names each scene** with the model that translates: a title and who is there. Switch it off
  under **Name each scene**.
- **Voice Answer: more words to say, judged more loosely.** When you say one more item in Round 1 or
  Round 2, another form of the word counts (*disturbed* for *disturb*), whatever **Reduce words to
  their stem** says. The card's own answer stays as strict as you set it.
- **Smart Notes: read the text in a picture.** A field can now be filled with the words on the
  picture in another field, for one note or many at once. Tick the tool **Text in a picture** on its
  row. It needs an omnia-infer with a Text-in-pictures model.
- **Each sample feature has its settings in one place.** A feature of one sample is on that sample's page:
  *Wordweb by voice* on AnkiVocabulary, *Add a Film* on Movie Listening, *Band Estimate* on IELTS (Academic).
  Each course has its own *Study Path* on its page. **Features** keeps the ones several samples use with
  the same settings: *Conversation View*, *Step-through* and *Idea by Idea*. A page that uses one of them
  has a button that opens it, and search opens each where it is. All you have set stays as it is.
- **The Assistant knows the lesson on your screen.** Asked about a card with several parts, it reads
  the whole lesson, which part you are on, what you answered and what you missed: ask it how to
  study this kind of exercise, or why an answer was wrong.
- **The back of a card no longer listens to a quiet room.** It now tells a voice from noise as the
  question does (*How noise is handled*, AI included), so a breath or a click opens no recording,
  and a speech model repeating itself (*chop chop chop*) is not taken for your answer.
- **Transcribing no longer hangs for ten seconds.** A speech model unsure of a sound gives its best guess once
  instead of trying up to six times.
- **Faster and surer transcripts when you think before you speak.** The wait before your first word is no
  longer sent to the speech model, which could stall on it for ten seconds.
- **AI noise handling hears soft words.** A word a little above the microphone's own hiss counts once
  the model is sure it is speech.
- **Voice Answer keeps every answer.** With a second Anki open on the same computer, closing it could
  delete the answer you were saying (*Nothing was recorded*). Recordings now have a folder of their own.
- **Nothing heard: it listens again at once.** The wait in between (3 s) is gone;
  **When nothing is heard, listen again** is now a switch.
- **Listening over the audio works with a wired headset on a USB adapter (Mac and
  Linux).** Omnia could not tell such an adapter from speakers, so it always waited for the audio
  to end.
- **Voice Answer: each note type and card can have its own model that detects speech**, as it could
  for its Speech model and Scoring model.
- **An endpoint's card only picks its models.** The *Try it on a picture…* row under the
  Text-in-pictures model is gone.
- **Add a Film: choose the deck films go under.** Pick it as **Deck new films go under**, in the
  feature's settings; without one, films still go under *Movie Listening*. A film you added before
  keeps its deck, even one you moved, and its new scenes join it there.
- **Smart Notes keeps a model's own thinking out of your notes.** A small model sometimes answers
  "Wait, the prompt asks for…" or "Please provide the word…". Omnia now asks it once more, and says
  so if that happens again, instead of saving it.
- **sb and sth are read in full.** Audio made for "attribute sth to sb" says "attribute something to
  someone"; the note keeps what you typed.

## New in 0.8.0

- **Learn from films: the Movie Listening sample.** Each card is one scene, with its lines in English
  and Vietnamese under it and the word being said marked. Five tabs work on the scene: *Subtitles*,
  *Shadowing*, *Dictation*, *Fill in* and *Listen first*. The cards work without Omnia.
- **Add a Film.** Choose a video you have and Omnia makes one deck of scenes from it. A subtitle is
  optional: a speech model can write the lines and a text model the Vietnamese. Every clip's sound is
  checked first, and a scene that fails is shown to you, not added.
- **Shadowing.** Say a film's line after the actor and see which words Voice Answer heard.
- **Voice Answer: AI tells speech from noise.** **How noise is handled** now has three tabs: *Standard*,
  *Robust* and *AI*. With *AI*, a small model on your omnia-infer decides what is speech, so a breath, a
  chair or chewing no longer starts an answer, and a word said a moment before **Listening…** is
  heard. It needs omnia-infer 1.7 and the model Silero VAD (2 MB). When it cannot be asked, Omnia
  listens as *Robust* and tells you why.
- **Voice Answer: Word list, a new Bias recognition level.** The speech model hears your answer knowing
  it is one of a few words, and the Acoustic check then weighs what it heard. It hears more single
  words right than any other level, and also accepts a few more words that only sound close. For
  one-word English answers, with a Whisper model; silence is still no answer.

## New in 0.7.0

- **Ask the Assistant about the card you are reviewing.** Press 💬 in Anki's bottom bar, or
  `Ctrl + Shift + E`: a panel opens beside the card. Pick a quick ask or type a question, select a
  word to ask about it, and save the answer into a field. Auto Flip and Voice Answer wait meanwhile.
- **Quick asks.** Write the questions you ask often once, with the note's own fields in them, and give
  each a shortcut or a note type. An answer you already had shows at once.
- **The Assistant knows the language you are studying.** Ask about a word, a nuance or a sentence;
  what it says about Omnia, Anki and your decks still names its source.
- **The samples come with quick asks.** AnkiVocabulary 1.15 adds four: compare synonyms, compare
  antonyms, when natives use it, quiz me. IELTS 1.2 and Interview Prep 1.5 bring their own for each
  skill, such as *Where the trap is*, *Be the examiner* and *Ask me a follow-up*.
- **Voice Answer: Word match listens to the sound too.** A word counts by its spelling and its sound
  weighed together, so *in so* no longer passes for *ensue*. Compare sounds by **IPA**, the default,
  with a **Weight of sound** you set, or by **Double Metaphone**, which accepts more.
- **Voice Answer checks the item you meant.** On a card with several answers, another form of a word
  (*disturbed* for *disturb*) is checked against that word, not against one that looks like it.
  **Reduce words to their stem** still decides whether the form counts as correct.
- **Voice Answer: silence is not an answer.** A breath or a knock that the speech model writes as
  *Thank you* no longer uses up a try, with the Acoustic check by sounds.
- **Text in pictures.** An omnia-infer endpoint can now have a model that reads the text in a
  picture: download it in the AI settings and try it on a picture. It reads English, and Vietnamese
  too on a Mac. No feature uses it yet.

## New in 0.6.0

- **Voice Answer, hands-free from front to back.** Say the answer again on the back, then say any
  item of the fields you choose (a synonym, an antonym) to move on; type the items instead when
  you cannot speak. The fields can hide while you recall, for as many seconds as you set. It can
  listen while the card's audio plays, says *Correct* or *Not quite* aloud, and one judgement now
  gives both the verdict and the grade.
- **Voice Answer, hears more.** Short words and the first word of an answer are caught, a silent
  microphone is said, noise handling is set per note type, and Bluetooth headsets have their own
  setting. The Pronunciation check scores by words or by sounds.
- **New samples.** *IELTS (Academic)*: Listening, Reading, Writing and Speaking, with a Study Path
  from learning to exam. *Interview Prep*: Learning Quiz and Interview Speaking as one bundle, with
  Study Path and a Mock card.
- **Step-through and Conversation View.** A long interview answer is asked, scored and played part
  by part; a conversation can be practised as a whole.
- **Memory Stages** has answer levels, swaps for any group of fields and a clearer settings page.
- **Settings.** Switch a feature off for one note type or card, copy its settings to another, and
  see every change saved at once. Rows that a switch controls appear under it, and each ⓘ explains
  what a setting does and why.
- **Auto Flip** gains *Semi-auto*: it flips the card and leaves the grade to you.
- **Smart Notes** can voice one clip per item, make a row for one kind of note only, and no longer
  makes a voice again when its text did not change.
- **AnkiVocabulary 1.9–1.14**: mean2word asks from the definition, word2mean moves on with a synonym,
  then an antonym, the relation boxes can hide while you recall, and every listed word has a speaker.
- **Round 2 in Voice Answer.** After one item, the back asks for one more from other fields.
- **Band Estimate.** On the IELTS Writing and Speaking Exam cards, an AI estimate of your band.
- **Typed Answers.** Submit what you type with Enter, Tab or Ctrl/⌘ + Enter.

## New in 0.5.0

- **Voice Answer, scored.** A spoken answer gets a graded score from 0 to 1 instead of a plain
  pass or fail, matching tolerates hesitations and self-corrections, and a single-word key
  phrase is no longer rescued by a near meaning. The Pronunciation check hears the sounds you
  made.
- **Voice Answer settings, reorganised.** Settings follow the order you meet them, are set per
  note type and per card, keep the advanced ones folded away, and grading is one switch.
- **Grading order: the last grader wins.** When several graders measure an answer, the last one
  in your order decides, and each card type can have its own order. Display Interval keeps
  Anki's time on a button a grader lowers.
- **Memory Stages journey preview** answers with Again/Hard/Good/Easy, and its same-day and
  sub-day waits match Anki.
- **Note type settings per card**, with full copies, and the check opens as a side panel.
- **Smart Notes**: one "Generate Smart Fields…" action, stricter synonym and antonym lists, image
  fields that chain the text model into the image model, and long jobs that stop cleanly when the
  profile closes.
- **AnkiVocabulary 1.7–1.8**: one Synonyms/Antonyms field with 3–5 weighted items, synonyms facing
  the antonyms, and one HTML5 audio field per clip that the templates play themselves.
- **Keys** installs models, Local models is a catalog showing each model's speed, and local
  models run on omnia-infer 1.1.

## New in 0.4.0

- **Memory Stages, redesigned.** Each card is asked as a choice, a cue or typed, worked out from
  how well it is remembered right now; at the typing stage it can ask from another field or play
  other audio, picked from lists you build per card template. Cards open in a chain, one after
  another, and a preview walks one note through its whole journey, review by review.
- **Answer Grading** (was Typing Accuracy) grades clicks and template quizzes too, with their own
  bands and a deduction for slow answers; one grader per answer, in an order you can change per
  note type.
- **Voice Answer per card**: tick the cards of a note type it should listen on, choose each
  card's key phrases, and decide whether word forms count as the same word. It listens a moment
  after the question's audio ends.
- **Settings per note type** for Auto Flip, Audio Speed, Voice Answer, Answer Grading and
  Overdue Guard: view a note type's values, then Edit only what should differ.
- **Clippers** have their own page: four switches per clipper, and Phrase Check works on any
  note type (a test panel, rules per note type, and "Fix phrases…" in the Browser).
- **Local models** (omnia-infer 0.13–0.14): each GPU can run its own process, and a gateway can
  place models on a second machine.

## New in 0.3.1

- **The Assistant's history, tidier.** The open conversation's title sits in the header beside
  icon buttons for the guide, a bookmark, History and a new conversation. History opens as a
  small list over the page, with a search box and a Bookmarked group; a bookmarked conversation
  is never removed to make room. The collection switches and the model are chips under the
  question box.
- **Local models take several requests at once** (omnia-infer 0.10): a model answers requests
  together up to its own limit instead of one by one, and a model on a card shared with a vLLM
  model is loaded instead of being refused.

## New in 0.3.0

- **Local models, simpler.** Every model you install is ready to use: it loads when a feature
  first asks for it and unloads when idle. Each model shows its real context window, and each
  endpoint card takes one key.
- **The Assistant holds a conversation.** It remembers what you said earlier, understands
  follow-up questions, keeps several saved conversations, and shows when it is thinking.
- **Overdue Guard trusts the answers you tick** (typed and spoken by default, choices optional)
  and caps Hard at a multiple of the old interval.
- **Voice Answer** grades by bands you can tune, and lets you pick the model that compares
  meanings.
- **Memory Stages and Note Maintenance save as you go**, with Undo, like every other pane.
- **Guides show every card.** Each sample and Memory Stages guide shows every card type with its
  own picture and how to study it; a number that comes from a setting says so, and shows your own
  value when you changed it. Each feature has its own Terms page, with pictures for hard terms.
- **Smart Notes** shows a readable preview of what a field will receive.
- **Fixes:** the local llama.cpp model starts without a hand-set path; Windows can install it;
  Auto-detect is a voice choice, not a provider.

## New in 0.2.0

- **A new settings window.** A sidebar lists every feature; each opens as its own pane with a
  live preview, its guide in tabs (English | Tiếng Việt), and changes that apply as you make them,
  with Undo. Every setting that is not obvious has an ⓘ that explains it.
- **Omnia Assistant.** Ask a question in plain words and get an answer grounded in Omnia's guides,
  your card templates and, if you allow it, your notes, with each source cited.
- **Voice Answer on any card.** Answer any card by voice, hands-free with
  Auto mode, and see a word-by-word **Pronunciation check** of what the speech model heard.
- **Local models with omnia-infer.** Install Omnia's local model server from Local models,
  then add it in Keys with the address and key it shows, like any other endpoint. Each model runs
  in a CPU or GPU mode, and each feature picks its own model in its own pane.
- **Samples** show a short note of what changed before you update one.
- **Sync** can set up Tailscale from its pane, so two computers on different networks can reach
  each other.
