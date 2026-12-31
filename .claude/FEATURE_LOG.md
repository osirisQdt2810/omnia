# Feature Log

Per-feature record of **large** changes, so anyone can see what was done and why
without re-reading the whole diff. Newest entries at the top.

One entry per large feature/change (a new feature plugin, a new provider, a change to a
shared seam). Skip tiny edits, typo fixes, and pure docs — those belong in `JOURNAL.md`
(daily) or nowhere.

Format for each entry:

```
## YYYY-MM-DD — <Feature / change title>

**What:** <1–3 sentences: what now exists or changed>
**Why:** <the goal / problem it solves>
**Files:** <key files added/modified — paths>
**How to verify:** <exact command(s) or steps to confirm it works>
**Notes / rollback:** <gotchas, follow-ups, how to undo if needed>
```

## 2026-12-31 — Translate: a selection in your own language, from the clippers

- **What:** a fourth provider kind, translation (ADR-176), and the Translate feature over it; `POST /translate` and `translate` in `GET /features` for both clippers, with a switch per clipper on the Clippers page.
- **Why:** reading a sentence, not only a word, without leaving the page; and models made only for translation are small and quick.
- **Files:** `core/intelligence/providers/translate/`, `hub/builder.py` (`translator`), `core/intelligence/answers/`, `core/language/names/`, `plugins/intelligence/translate/`, `plugins/general/word_lookup/{server,sources}/`, `gui/shell/clippers/`.
- **How to verify:** `pytest tests/core/intelligence/providers tests/core/intelligence/answers tests/plugins/intelligence tests/plugins/general/word_lookup tests/gui/shell/clippers`; turn Translate on, select a sentence, press the translate button.
- **Notes / rollback:** off by default. Remembered translations are in `user_files/.translate_cache.json`; Phrase Check's file and keys are unchanged.

## 2026-12-29 — Shortcuts: any key submits, and Anki's letters off while reviewing

- **What:** Typed Answers renamed Shortcuts; the submit key is recorded (Default or any key); a switch turns Anki's letter shortcuts off during a review (ADR-172).
- **Why:** a word typed before its box shows opened Add, the browser and more.
- **Files:** `plugins/reviewing/settings/answer_key/`, `gui/reviewing/settings/answer_key/web/submit.js`, `core/system/anki_compat/reviewer.py` (`turn_off_letter_shortcuts`), the settings' shortcut control and recorder.
- **How to verify:** `pytest tests/plugins/reviewing/settings tests/core/system/anki_compat/test_reviewer.py`; turn it on, review, press *a*.
- **Notes / rollback:** `submit_key` stored by name (`tab`) is still read; `letters_off` is new, off by default.

## 2026-12-29 — Say a word to move on: over the card's audio, Auto, and typing that has to be right

- **What:** each round may be answered while the card's audio plays (ADR-170), what Omnia would say passing in silence; a third way, Auto, types a young card and says an old one (ADR-171); typed items are exact, each word of a typed list has its colour and one of the right ones is read back at random.
- **Why:** seconds of waiting on a long example, switching by hand card by card, and *fre* passing for *free*.
- **Files:** `plugins/reviewing/voice_answer/{cards/answer_way,listening/moving_on,listening/answer_side/setup.py,panel}`, `core/intelligence/speech/audio/clip_length.py`, `core/system/anki_compat/cards.py` (`card_reviews`).
- **How to verify:** `pytest tests/plugins/reviewing/voice_answer`; on a card with synonyms, turn both switches on, type *a, b* while its example plays.
- **Notes / rollback:** new keys, off by default (`done_over_audio`, `done2_over_audio`, `done_typed_reviews`, `done2_typed_reviews`); an older build reads the way `auto` as Voice.

## 2026-12-28 — The windows that make notes: a cinema, and a cassette player

- **What:** Add a film, Add tapes and Complete older scenes are web windows now. Add a film opens as a screen to drop a file on, shows the film's stills with two handles for the part, and ends on a sheet of scenes, each played in the window beside its lines. Add tapes is the player and notebook of its cards.
- **Why:** the windows were bare forms: empty lists before a film was chosen, and a table at the end that said little of a scene.
- **Files:** `gui/shell/kit/maker/` (what the three share), `gui/samples/sample/movie_listening/{add_film,quiz}/`, `gui/samples/sample/dictation_notebook/add_tapes/`; stills and waves in `core/system/native_runtimes/audio_codec/film/`; `scripts/dev/guide_shots/`.
- **How to verify:** `pytest tests/gui/samples tests/plugins/samples tests/core/system tests/scripts/dev`; then Tools → Omnia · Add a film with any film, up to Look and add.
- **Notes / rollback:** the making of scenes and tapes is as it was. A clip the web view cannot play opens in the computer's own player. The pictures of the guides are near their limit of 15 MB in all.

## 2026-12-28 — Dictation Notebook: a tape written into a notebook

- **What:** a new sample, one card a tape: a picture over a cassette player, and a notebook in which the key phrases are written, or every word once the tape was Good. Two features: Tape & Notebook (its settings) and Add Tapes (tapes from listening notes the learner has: lines found by pauses, text compared with the sound, key phrases chosen). Idea by Idea gains *The share of words*. Samples with a dark look of their own keep it when Anki turns dark while it runs. Add a Film no longer fails beyond about thirty scenes.
- **Why:** dictation needs a reason to look at each small word without failing a tape for one; and the learner's old listening questions were worth more than one listen.
- **Files:** `plugins/samples/sample/dictation_notebook/{tape,add_tapes}/`, `gui/samples/sample/dictation_notebook/add_tapes/`; `docs/samples/dictation-notebook/`, `docs/samples/shared/notebook/`; `plugins/samples/library/cards/`; `shared_features/lesson_walk` (`grade_by = words`, `got`), `sample/page_facts.py`; `anki_compat` (`card_answers`, `card_styling`, `set_forced_dark`, `add_notes`).
- **How to verify:** `pytest tests/plugins/samples tests/gui/samples tests/core`; then Samples → Dictation Notebook → Install, Add tapes…, and write one; turn the theme dark with a card on screen.
- **Notes / rollback:** ADR-165. New note type only; no full sync. The tapes use the old notes' own media files.

## 2026-12-28 — Movie Listening 2: a line is measured, asked about and talked about

- **What:** the film card has a new look and seven modes. Shadowing records the line and shows completeness, sounds, pace and one thing to improve; words have IPA and a meaning in their line; Fill in leaves out up to three words; Quiz asks what a scene means; Chat talks about it in the Assistant's panel. Four features with their settings (Scene Player, Shadowing, Scene Quiz, Scene Chat). *Complete older scenes…* gives earlier notes the three new fields.
- **Why:** the card trained hearing words; it said nothing of how a line was spoken, whether the scene was understood, or how to say it oneself.
- **Files:** `plugins/samples/sample/movie_listening/{player,shadowing,quiz,chat,scene}/`, `sample/page_facts.py`; `gui/samples/sample/movie_listening/quiz/`; `docs/samples/shared/movie/`, `docs/samples/movie-listening/sample.md`; core: `intelligence/speech/{listening,pronunciation}`, `intelligence/assistant/answering/talk/`, `language/notes/tables/`, `STTProvider.warm`; `assistant_panel` opens on a talk.
- **How to verify:** `pytest tests/plugins/samples tests/plugins/intelligence tests/core/intelligence`; then a film scene: Shadowing → say a line; Quiz; Chat; Samples → Movie Listening → Complete older scenes….
- **Notes / rollback:** ADR-164. Three new fields mean one full sync. Answers of a chat and recordings are never kept. Pace was tuned on synthetic voices; its weight is a setting.

## 2026-12-27 — Target Band, podcasts in Add a Film, and calmer settings pages

- **What:** Target Band sets the IELTS band the Exam cards measure against, once or per skill. Add a Film takes a sound file: an episode is cut into parts at the end of a sentence, and its card draws a wave. Pages that set up note types are two frames deep at most; a sample's page opens with a written `intro`; nine more features have a face, which shows the page's own numbers as they change. Omnia keeps three entries in Anki's Tools menu, each saying it is Omnia's.
- **Why:** 7.5 was fixed for everyone; the card could play sound alone but nothing made such a deck properly; frames in frames and a wall of text hid what the pages are for.
- **Files:** `plugins/samples/sample/ielts/target_band/`; `sample/movie_listening/add_film/{making,scenes,translating}/`, `gui/samples/sample/movie_listening/add_film/wording.py`; `gui/shell/settings/faces/`, `gui/shell/settings/web/{04-leads.js,04-map.js,06-samples.js}`; `docs/samples/*/sample.md`.
- **How to verify:** `pytest tests/gui/shell/settings tests/plugins/samples tests/architecture/test_tools_menu.py`; then Add a Film with an mp3, and move Voice Answer's threshold.
- **Notes / rollback:** ADR-163. A podcast's clip says so in its element (`data-kind="podcast"`), so no field was added; clips made earlier as *Sound only* stay a film's. The four IELTS notes and Movie Listening need their sample update to show the change on their cards.

## 2026-12-27 — Settings for the sample features, and what is set elsewhere

- **What:** Idea by Idea sets what grades a card (lowest, average, share) and when its opening plays; Teacher's Note its language and how many things it names; the shares that decide what a learner is told are settings under Fine tuning. A sample feature declares the settings of other features it leans on (`elsewhere`), and its form lists them folded, value now and **Open**. A sample's page lists every feature it uses, from the declarations. Samples and the two lesson features have a drawing and hue of their own.
- **Why:** both features had an on/off or a model only, and nothing on their pages said that timing, listening and marks were set elsewhere.
- **Files:** `plugins/samples/sample/{elsewhere,feature}.py`, `shared_features/{lesson_walk,teacher_note}/`; `gui/samples/library/leads/`, `gui/shell/settings/faces/`; `gui/shell/settings/web/{04-leads.js,leads.css,04-map.js,06-samples.js}`; `docs/samples/*/face.svg`, `docs/samples/shared/lesson/lesson.js`.
- **How to verify:** `pytest tests/gui/samples tests/gui/shell/settings/test_leads_script.py tests/plugins/samples`; then Omnia → Features → Idea by Idea → a note type → Set in other features → Open.
- **Notes / rollback:** ADR-163. No stored setting changes meaning; unknown values read as the default. A setting renamed in a plugin fails `test_settings.py` until its declaration follows.

## 2026-12-27 — Interview Speaking 2.0.1: what was said stays in view, and a series waits for no suspended card

- **What:** the interviewer's words before a question stay above it, in the conversation and in what a model is told, and Replay says them; *Full conversation* writes a question down on request, after a redraw, or when it cannot be heard; an emptied Question field is passed over by the cards and by the audio tool; the answer box stays in sight in a small window. A card that waits for a numbered series no longer waits for one the learner suspended (all of them suspended, or a single prerequisite: as before). A lesson's pictures are drawn by `LessonFigure.pictures`.
- **Why:** the review of 2.0.0: a question made no sense without the words before it, and one empty field or one suspended card stopped all that came after.
- **Files:** `docs/samples/shared/lesson/{interview,figure,playing,desk,quiz}/`, `docs/samples/{interview-speaking,interview-prep}/`, `memory_stage/relations/{sweep,chain}.py`, `study_path/web/page.js`.
- **How to verify:** `pytest tests/plugins/samples/library/test_interview_lessons.py tests/plugins/reviewing/memory_stage/relations`; then *Full conversation* by hand, and a note with its *Question 2* emptied.
- **Notes / rollback:** the front of *Full conversation* holds its markup twice, for a note whose second question is *Question 2* or, that one emptied, *Question 3*: Anki has no "or" between fields. With both emptied the note has no such card.

## 2026-12-27 — Interview Speaking 2.0.0: a note is a whole conversation

- **What:** a note holds a conversation on a video call and makes a card for each question (*Question 1* to *Question 12*), answered part by part, then *Full conversation*, every question in one go. The facts of each part are ticked by Teacher's Note or the learner; the lowest part (question) grades the card. Interview Prep 1.7.0 carries it. Memory Stages can wait for a numbered series (`"Question *"`), and a sample's update no longer announces cards that no existing note gets.
- **Why:** one question a note, in up to four cards, came with no interviewer, no situation and nothing of what was said before.
- **Files:** `docs/samples/shared/lesson/{interview/,places/call-*.svg,free/free.js,desk/desk.js}`, `docs/samples/{interview-speaking,interview-prep}/`; `memory_stage/relations/{chain,gate,sweep}.py`, `gui/reviewing/memory_stage/web/02-note-type.js`; `samples/library/install/{note_type,installer}.py`.
- **How to verify:** `pytest tests/plugins/samples tests/plugins/reviewing/memory_stage tests/gui`; `python -m scripts.dev.sample_blocks --check`; then a Question card by hand, with Voice, and with Auto.
- **Notes / rollback:** ADR-162. 21 fields and 13 templates are added, so the next sync is a full one; the Ask, Order, Shadow and Run templates and their styling stay in installed collections, and are no longer shipped. No shipped card is stepped through any more: Step-through serves those cards, and the pictures of its guide and of Conversation View's cannot be taken again from the sample as it is (their shot lists fill fields it no longer has). Both can go once no collection keeps such cards.

## 2026-12-27 — The keyboard of the lesson cards is the card's while a question is asked

- **What:** `lesson/keys/keys.js` (taken out of `lesson.js`) owns the keys of every lesson card: a number picks, Enter and Space are the main button, R replays, any other sign goes into the box on screen wherever the focus was. It has Anki's typing keys held (`focus {held}`, `hold_reviewer_typing_keys`) while a question is asked, a box holds words or something is open over the card, on either side, and only while the page has the keyboard.
- **Why:** Anki's shortcuts take 1 to 4, Space and letters before the page, so the numbers printed beside options did nothing, and a value typed beside its box was taken for commands.
- **Also:** "I don't know" said at a pick or an open question of facts is no answer at once; a wrong typed word is Again, whatever share of its letters matched.
- **How to verify:** `pytest tests/plugins/samples/library/test_lesson_study.py`; then 2 on a pick of Learning Quiz and on a Main idea card, in Anki.
- **Notes / rollback:** Anki's E, M, *, - and the like rest while a question is asked; its buttons and Ctrl keys do not.

## 2026-12-26 — Learning Quiz 2.0.0: a note is a round of a lesson

- **What:** one card, *Lesson*, asks up to six questions of a lesson: a pick (each option with its reason), a typed value, an order of lines, or an open question whose key facts are ticked by Teacher's Note or the learner. The lowest question grades the card. Interview Prep 1.6.0 carries it. `lesson_walk` learnt two kinds of answer (`number`, `order`) and checks that are `facts`; `teacher_note` has its second sample, so its settings moved to the Features pane.
- **Why:** 13 formats asked one by one had no lesson around them: no situation, no link to the question before, codes and counters on the card.
- **Files:** `docs/samples/shared/lesson/{quiz/,playing/player.js,lesson.js}`, `docs/samples/{learning-quiz,interview-prep}/`; `shared_features/lesson_walk/{marking/idea.py,reviewer/{judge,steps,answers}.py}`, `shared_features/teacher_note/asking/request.py`; `scripts/dev/sample_blocks.py`.
- **How to verify:** `pytest tests/plugins/samples tests/gui/samples`; `python -m scripts.dev.sample_blocks --check`; then a Lesson card by hand, with Voice, and with Auto.
- **Notes / rollback:** ADR-161. 7 fields and 1 template are added, so the next sync is a full one; the Quiz and Self templates and their styling stay in installed collections. The fields only those cards read are no longer created on a fresh install.

## 2026-12-26 — IELTS Writing 2.0.0: one question, planned, framed, fixed and drafted part by part

- **What:** a note is one question (a Task 1 figure or a Task 2 essay) and makes Plan, Frame, Fix and Draft for its task; the question stays in view. Answers are written (`written`, `paragraphs` in `lesson.js`: an empty box is no answer, Ctrl+Enter checks a paragraph), ticked by Teacher's Note or the learner. Fix's corrections are data (`fix: old -> new | why`), drawn as the teacher's pen. The figure is as wide as its sheet and opens large (`writing/figure.js`, on `LessonStudy.show`). The page counts what needs no judge (copied words, figures in an overview, length): such a part is Hard at most, on the page and in `lesson_walk` (`short`, `unmet`, the `count` op). A lesson card drawn again or left half way goes on, for every skill: `lesson/attempt/attempt.js` keeps the marks and every box, `LessonReviewer.leave` keeps the walk by showing. Study Path's Exam waits for Plan cards. The Exam card is unchanged.
- **Why:** 240 sentence frames, each on a topic of its own, had no essay around them, and a draft was one empty box for 40 minutes.
- **Files:** `docs/samples/shared/lesson/writing/`, `docs/samples/ielts-writing/`; two blocks taken out of Listening and Speaking for every skill: `lesson/playing/playlist.js` (clips and silences one after another) and `lesson/desk/` (the opening, the two columns); `teacher_note/asking/request.py`.
- **How to verify:** `pytest tests/plugins/samples`; `python -m scripts.dev.sample_blocks --check`; then a Plan 1 and a Draft 2 card, with and without a text model.
- **Notes / rollback:** follows ADR-159, no new decision. 6 fields and 8 templates are added, so the next sync is a full one; the old four templates stay in installed collections and make nothing for lesson notes. A lesson note leaves `Frame`, `Weak` and `Outline` empty. Auto Flip's question time goes up to 900 s for Draft (300 and 480 s).

## 2026-12-26 — IELTS Speaking 2.0.0: lessons of free answers, and Teacher's Note

- **What:** a note is a whole lesson (a topic, or a Part 2 card with its Part 3) and makes Ask, Shadow and Talk for each part. Free answers are ticked against checks by a text model or by the learner; the ticks grade them, the lowest question grades the card. New sample feature `teacher_note`, with a model per note type and card (`card_map` settings control). New sample tool `speaking-audio`. The Exam card is unchanged.
- **Why:** single questions with key phrases to tick off taught reciting; learners need a situation, a reaction to what they said, and the test's own order.
- **Files:** `docs/samples/shared/lesson/{text.js,free/,study/,speaking/,places/}`, `docs/samples/ielts-speaking/`; `shared_features/lesson_walk/{marking/words.py,reviewer/{judge,answers,held}.py}`, `shared_features/teacher_note/`; `core/intelligence/providers/llm/judging.py`, `core/reviewer/ease_pipeline/marks.py` (`share`), `core/reviewer/side.py`; `gui/shell/settings/form/controls/note_type_map.py`.
- **How to verify:** `pytest tests/plugins/samples tests/gui/shell/settings`; `python -m scripts.dev.sample_blocks --check`; then an Ask 1 card with Voice on, with and without a text model.
- **Notes / rollback:** ADR-159. 13 fields and 9 templates are added, so the next sync is a full one; old templates stay in installed collections and make nothing for lesson notes.

## 2026-12-26 — Each sample feature is drawn in one place

- **What:** the Features pane keeps only the features samples share (Conversation View, Step-through, Idea by Idea). Each course's Study Path is on that course's page. Wordweb by voice is on AnkiVocabulary's page, Add a Film on Movie Listening's, Band Estimate on IELTS's (a list of its two note types, nothing to add or remove). A page that uses a feature drawn elsewhere has a row that opens it, and search opens a feature on the page that draws it. A bundle's members are drawn inside it: set in on its page, under it in the sidebar, its name in their breadcrumb.
- **Why:** the packages already said who owns a feature; the interface showed every feature twice, on the Features pane and on each sample's page.
- **Files:** `gui/samples/library/{places,feature_settings,features_pane,pane}.py`, `gui/shell/settings/page/{entries,search,sidebar,panes}.py`, `web/{01-page,04-map,06-samples,06-search}.js`; CONVENTIONS "One structure for the feature, its code and its interface".
- **How to verify:** `pytest tests/gui/samples tests/gui/shell/settings`; then Tools → Omnia → Features, and the pages of AnkiVocabulary, IELTS and Movie Listening.
- **Notes / rollback:** ADR-158 (amends ADR-054, ADR-128). Nothing stored changes, so reverting the commits brings the former pages back with every value. Interview Prep's page edits the `[study_path]` section as before, and lists the note types of no course that have an entry there.

## 2026-12-26 — A voice for each note type and card

- **What:** Voice Answer's Sound model can be a note type's or card's own, with its voice picked in the same menu (`own_sound_*`). A settings field for a sound model keeps a voice (`voice_key`). Pickers offer Edge's English voices by country.
- **Why:** one voice for every note type does not fit an exam, a film and a word list alike.
- **Files:** `core/components/config/{fields,schema}.py`, `core/intelligence/speech/word_sound/`, `core/intelligence/providers/tts/{voices,edge/more_voices}.py`, `gui/shell/settings/{form,note_types}/`, `voice_answer/listening/items_aloud/`.
- **How to verify:** `pytest tests/core/intelligence/speech tests/gui/shell/settings tests/plugins/reviewing/voice_answer`; pick a voice on a note type's Sounds tab and say an item.
- **Notes / rollback:** ADR-157. Choosing "Same as every note type" goes back; the files made in the other voice stay in the media folder.

## 2026-12-26 — Voice Answer: speak as soon as ✓ or ✗ shows

- **What:** after a try on the back the microphone opens with the mark, while the result is told and the word read back; the learner's speech stops the reading. An Advanced sub-tab holds the switch and "How right and wrong are told" (a voice, or a short tone). "Say a word to move on" always waits for the card's own audio, and its box "while the audio plays" is gone.
- **Why:** the microphone stayed shut for up to four seconds after the mark, so a word said at once was lost and said again.
- **Files:** `voice_answer/listening/{audio_gate,moving_on/{reading,overlap,listener,speaker}}.py`, `cards/after_try/`, `feedback/verdict/clips.py`, `scripts/dev/tones.py`; `ItemBlocks` moved to `cards/item_marks/`, the typing bar's page state to `panel/typing_bar.py`.
- **How to verify:** `pytest tests/plugins/reviewing/voice_answer`; with headphones, say an item of round 1 and, while it is read back, one of round 2.
- **Notes / rollback:** ADR-156 (amends ADR-140). Switching "Speak as soon as ✓ or ✗ shows" off gives the former waits. A stored `done_overlap` is ignored.

## 2026-12-26 — Movie Listening 1.1.0: the running lines, answered line by line

- **What:** the scene card is rebuilt (title and situation, film, five modes, running lines, the answer inside the current line). A line is a step: `lesson_walk` serves it too, now in `shared_features/`. The `shadowing` feature is gone: Voice on the card does its work. Add a Film names each scene (`Scene` = `3 / 24 | title | situation`; the fields are unchanged).
- **Why:** one tab per task and a separate microphone were hard to follow; a card has to say at once where the learner is.
- **Files:** `docs/samples/movie-listening/`, `plugins/samples/sample/shared_features/lesson_walk/` (exercises of one card, `grade: "learner"`), `core/reviewer/side.py` (`timed_only`), `auto_flip/reviewer/runtime.py` (`leave_grade`), `movie_listening/add_film/translating/namer.py`; `tests/plugins/samples/library/test_movie_listening_card.py`.
- **How to verify:** `pytest tests/plugins/samples`; then a film scene with Voice and Auto on.
- **Notes / rollback:** ADR-155. Notes made before need no change. A stored `[shadowing]` section stays unread.

## 2026-12-26 — IELTS Listening 2.1.0: it opens and sounds like the test

- **What:** a narrator reads the situation and the task, 2.5 s of silence follow, and the conversation plays from its first line to its last, idea by idea. A call rings and has the sound of the line, a lecture its hall. Dictation hears each part, then its sentence. *Full conversation* plays the whole recording and marks the line said. Our own exams run as the test does.
- **Why:** lessons opened in the middle of a talk with half of its lines silent.
- **Files:** `docs/samples/shared/lesson/{recording,sound,listening,lesson}.js`, `docs/samples/ielts-listening/` (templates, `dialogue-audio`), the shared `ielts-audio` block; ADR-154.
- **How to verify:** `pytest tests/plugins/samples`; `python -m scripts.dev.sample_blocks --check`; then a Fill in card with Voice on: nothing listens before the first part has been heard.
- **Notes / rollback:** no new field, no full sync. Older audio still plays; clear a note's audio fields and generate again for the narrator. IELTS Reading 2.0.1 and Speaking 1.2.2 carry the same shared blocks.

## 2026-12-26 — The Assistant knows the lesson on the screen

- **What:** asked about a card, the Assistant reads the whole note (16,000 characters, shared fairly among its fields), and on a card asked in steps where the learner is, what they answered and what was right. How to study what is on the card, and why an answer was wrong, are questions about the card.
- **Why:** a lesson was cut to 1,500 characters a field, and "why was I wrong?" was answered from Omnia's guides.
- **Files:** `core/intelligence/assistant/collection/card_on_screen.py`, `answering/prompting/`, `guard/lexicon.py`; `CardSteps.progress` in `core/reviewer/side.py`.
- **How to verify:** `pytest tests/core/intelligence/assistant tests/plugins/intelligence/assistant_panel`; on an IELTS lesson, answer one part wrong and ask why.
- **Notes / rollback:** extends ADR-146 and ADR-152. Answers remembered before are asked again.

## 2026-12-26 — IELTS Listening and Reading 2.0.0: one note is a lesson

- **What:** five new cards ask a whole lesson idea by idea; both Exam cards are redesigned; the script, style and scenes the cards share have one source.
- **Why:** a card opened on a fragment of a lesson, with no title and no context.
- **Files:** `docs/samples/ielts-listening`, `docs/samples/ielts-reading`, `docs/samples/shared/lesson/`, `scripts/dev/sample_blocks.py`, `docs/samples/ielts/` (guide, pictures).
- **How to verify:** `pytest tests/plugins/samples`; `python -m scripts.dev.sample_blocks --check`; `python -m scripts.dev.guide_shots samples-ielts`.
- **Notes / rollback:** ADR-153. Updating an installed copy changes the note types: a full sync. Old cards stay.

## 2026-12-26 — Cards asked in steps: Idea by Idea

- **What:** a card whose question is a run of steps is timed, heard, said again and moved on from step by step, by Auto Flip's and Voice Answer's own settings. `lesson_walk` (Idea by Idea) asks the IELTS lesson cards so and grades the card at its lowest idea. The card's Voice and Auto switches change those features' stored setting for its template.
- **Why:** one note now holds a whole lesson, and the reviewing features assumed one answer per card.
- **Files:** `core/reviewer/side.py` (`CardSteps`, what turning means), `core/components/config/note_types/card_switch.py`, `core/reviewer/ease_pipeline/marks.py` and `answer_grading/scoring/given.py` (one given answer graded), `auto_flip/`, `voice_answer/listening/lent/steps.py`, `plugins/samples/sample/ielts/lesson_walk/`; `tests/architecture/test_base_plugins_generic.py`.
- **How to verify:** `pytest tests/plugins/samples/sample/ielts/lesson_walk tests/plugins/reviewing tests/plugins/grading tests/architecture/test_base_plugins_generic.py`; then a lesson card with Voice and Auto on.
- **Notes / rollback:** new section `[lesson_walk]` (on or off per note type only). With both on, whichever is done first turns the step: Auto Flip is not held on a stepped card. Nothing changes on any other card.

## 2026-12-26 — Smart Notes: the text in a picture fills a field

- **What:** a built-in tool, `picture_text` (**Text in a picture**): a text field gets the words read off the pictures in another field, through `ProviderHub.page_reader()` (ADR-148's first use). For one note, a batch and every other Smart Notes entry point.
- **Why:** the text-in-pictures model had no feature behind it.
- **Files:** `plugins/intelligence/smart_notes/toolbox/picture_text/`; the import in `engine/tools/__init__.py`; `NO_MODEL` exported by `providers/infer/ocr`.
- **How to verify:** `pytest tests/plugins/intelligence/smart_notes/toolbox/picture_text`; then a text row → Tools → Text in a picture → Field with the picture, and ✨ on a note with a PNG.
- **Notes / rollback:** the model is the endpoint card's, so no AI need is declared. Every picture problem is an error, not a decline: a declined follower is cleared. An older build skips the tool as unknown.

## 2026-12-26 — Movie Listening: films as decks of scenes

- **What:** a new sample, `movie-listening`: one card per scene (Subtitles, Shadowing, Dictation, Fill in, Listen first). Add a Film (Tools, and the sample's pane) turns one video into one deck: lines from a subtitle or a speech model, Vietnamese from a subtitle or a text model, clips cut with PyAV, a sound check, a review, one undo step. Shadowing says which words of a repeated line were heard.
- **Why:** learning to listen from films the learner likes, without preparing cards by hand.
- **Files:** `docs/samples/movie-listening/`, `plugins/samples/sample/movie_listening/{add_film,shadowing}/`, `gui/samples/sample/movie_listening/`, `core/system/native_runtimes/audio_codec/film/`, `SampleFeature.button`; ADR-151.
- **How to verify:** `pytest tests/plugins/samples tests/gui/samples tests/core/system/native_runtimes`; with `av` installed, `pytest -m integration tests/core/system/native_runtimes/audio_codec/film`; then Samples → Movie Listening → Install → Add a film….
- **Notes / rollback:** new sections `[add_film]` and `[shadowing]`; an older build ignores them, and the cards work without Omnia.

## 2026-12-26 — Voice Answer: Bias recognition Word list

- **What:** a seventh level: a one-word English answer sent among three everyday words, then the Acoustic check; silence never comes back as the answer. On the back the items' list is sent as before, with the same guard and check.
- **Why:** 25 of 27 measured takes right against 20 with the Acoustic check alone; more near misses pass (9 of 72 against 5).
- **Files:** `plugins/reviewing/voice_answer/listening/recognition/{among_words/,echo.py,hint.py,strength.py}`, `listening/{answer_side/setup.py,moving_on/reader.py}`, `feedback/fit/levels.py`, `requires="key=a|b"` in `core/components/config/fields.py` and `gui/shell/settings/form/`; ADR-150.
- **How to verify:** `pytest tests/plugins/reviewing/voice_answer tests/gui/shell/settings`; then Bias recognition → Word list.
- **Notes / rollback:** stored id `word_list`; an older build reads it as Full.

## 2026-12-25 — Voice Answer: AI tells speech from noise (Silero VAD over omnia-infer)

- **What:** How noise is handled as tabs (Standard, Robust, AI). AI follows each listen with a voice-activity model over omnia-infer 1.7's `WebSocket /v1/audio/activity`; Robust takes over whenever it cannot be asked. The `vad` model kind on an endpoint's card and in Local models.
- **Why:** a breath, a chair or chewing started an answer: of 60 kept wordless takes Robust starts 48, AI 2.
- **Files:** `core/intelligence/providers/{stt/voice_activity.py,infer/voice_activity/}`, `core/intelligence/speech/listening/{activity/neural/,turn/detector.py,runtime/turn_listener.py}`, `providers/hub/`, `plugins/reviewing/voice_answer/{listening/input_fields.py,reviewer/listening_model.py}`; ADR-149.
- **How to verify:** `pytest tests/core/intelligence/speech tests/core/intelligence/providers tests/plugins/reviewing/voice_answer`; then the AI tab, with omnia-infer 1.7 and Silero VAD.
- **Notes / rollback:** the stored value stays `neural`; new endpoint keys `vad_model`, `vad_mode`. Omnia's omnia-infer pin must become the release that has the route; before that the mode listens as Robust.

## 2026-12-25 — Text in pictures: omnia-infer's OCR in Omnia

- **What:** the `ocr` model kind on an endpoint's card (Text-in-pictures model: Download, Remove, "Try it on a picture…") and in Local models, and `ProviderHub.page_reader()`, a typed client of `POST /v1/ocr`. No feature uses it yet.
- **Why:** omnia-infer 1.6 serves it; Omnia could neither install the model nor call it.
- **Files:** `core/intelligence/providers/infer/ocr/`, `providers/hub/{builder,provider_configs}.py`, `native_runtimes/omnia_infer/report/`, `gui/intelligence/settings/controllers/picture_test.py`, `web/05-picture-test.js`; ADR-148.
- **How to verify:** `pytest tests/core/intelligence/providers tests/gui/intelligence/settings tests/core/system/native_runtimes`; then 🔑 Keys → the omnia-infer card → Text-in-pictures model.
- **Notes / rollback:** new endpoint keys `ocr_model`, `ocr_mode`; an older build ignores them.

## 2026-12-25 — Voice Answer: Word match scores sound for real, by IPA or Double Metaphone

- **What:** a pair's score is its spelling and its sound weighed together, never lifted to the threshold. Under Word match, two tabs choose how sounds are compared: IPA (default, from a shipped pronouncing dictionary, with a **Weight of sound**, 60%) or Double Metaphone (half and half).
  The Acoustic check by sounds counts a near vowel as near, and says which sounds were too far apart when it refuses.
- **Why:** "in so" passed for *ensue* at any threshold, and a British *ensue* was refused by its vowels.
- **Files:** `voice_answer/matching/sounds/`, `matching/tokens/`, `cards/match_fields.py`, `core/intelligence/speech/pronunciation/dictionary/`, `scripts/dev/pronunciations.py`, `gui/shell/settings/web/03-controls.js`; ADR-147.
- **How to verify:** `pytest tests/plugins/reviewing/voice_answer tests/core/intelligence/speech tests/gui/shell/settings`; in the settings, Voice Answer → Grading → Answer match.
- **Notes / rollback:** new keys `word_sound` and `word_sound_share`; an older build ignores them.

## 2026-12-25 — Ask the Assistant about the card on screen

- **What:** a panel in the reviewer (💬 after Edit, `Ctrl+Shift+E`): quick asks, typed or spoken questions and the selection, about the card, answered in the interface language; an answer is remembered on the computer and can be saved into a field. The Assistant's scope now holds the language being studied, from the model's own knowledge. While the panel is open nothing moves the card (`ReadingPause`).
- **Why:** a question about a word had to leave the review, and the Assistant refused it.
- **Files:** `plugins/intelligence/assistant_panel/`, `gui/intelligence/assistant_panel/`, `core/intelligence/assistant/answering/quick_asks/`, `gui/shell/assistant/quick_asks/`, `core/reviewer/{keys,reading_pause.py}`, `plugins/samples/library/catalog/presets/quick_asks.py`; AnkiVocabulary 1.15.0; ADR-146.
- **How to verify:** `pytest tests/plugins/intelligence tests/gui/intelligence tests/gui/shell/assistant tests/core/intelligence/assistant tests/core/reviewer tests/plugins/samples`; then in Anki, press 💬 on a card.
- **Notes / rollback:** turn off *Button while reviewing* and clear its key in the Assistant's Quick asks. `docs/ankiweb.md` needs an *Assistant panel* row.

## 2026-12-24 — IELTS: an AI band estimate on the Exam backs

- **What:** a sample feature, `band_estimate`: under the learner's own ratings on a Writing or Speaking Exam, a text model's band for each criterion with a reason, an overall computed in code, and up to three faults quoted from the learner's words. A Speaking test is heard while it is taken, through Voice Answer's new `SpokenPractice.hold`.
- **Why:** rating oneself alone gives no second opinion. It never grades the card (ADR-023).
- **Files:** `plugins/samples/sample/ielts/band_estimate/`, `gui/samples/sample/ielts/band_estimate/`, `voice_answer/feedback/practice.py`, `gui/samples/library/` (a sample feature's model picker keeps its provider and offers the learner's own endpoints), the IELTS samples 1.1.0; ADR-145.
- **How to verify:** `pytest tests/plugins/samples tests/gui/samples tests/plugins/reviewing/voice_answer/feedback`; `python -m scripts.dev.guide_shots --guides band-estimate`.
- **Notes / rollback:** switch it off per note type in Features → Band Estimate; without Omnia the slot stays empty.

## 2026-12-24 — Typed Answers: another key than Enter submits; Hide is per round and set in the field

- **What:** (1) a Reviewing setting, `answer_key`: Enter, Tab or Ctrl/⌘+Enter submits in every box an answer is typed in. (2) Voice Answer's Hide folds only the fields of the round that asks. (3) What hides with a field is chosen in that field's card and stored in its table (`hide_with`); the separate row and its `template_blocks` kind are gone.
- **Why:** a learner's key of choice; a round hiding another round's fields was not what the tick says; a separate row could not fold with its field.
- **Files:** `plugins/reviewing/settings/answer_key/`, `gui/reviewing/settings/answer_key/`, `gui/shell/settings/web/04-hide-with.js`, `voice_answer/listening/moving_on/`; ADR-142, ADR-143, ADR-144.
- **How to verify:** `pytest tests/plugins/reviewing tests/gui/shell/settings`; in Anki, pick Tab and answer a typing card.
- **Notes / rollback:** `done_hide_with` / `done2_hide_with` (one day old, never released) are not read any more.

## 2026-12-24 — Voice Answer: Round 2, one more item before the next card

- **What:** an optional second round of "Say a word to move on", from other fields, with its own tries, Hide and "done" switch, on a new "Round 2" sub-tab.
- **Why:** to practise two things on one card, one after the other.
- **Files:** `plugins/reviewing/voice_answer/cards/second_round/`, `listening/answer_side/plan.py`, `listening/moving_on/{reader,listener,item_blocks}.py`; ADR-143.
- **How to verify:** `pytest tests/plugins/reviewing/voice_answer/listening/moving_on/test_listener_rounds.py`; in Anki, list Synonyms in round 1 and Antonyms in round 2, then say one of each.
- **Notes / rollback:** off by default; the new keys are `done2_*`.

## 2026-12-24 — A speaker beside every listed word, one sound per word, Hide for any note type

- **What:** (1) every word's sound is one file, `_omnia_tts_<text>.mp3`, found or made by `core/intelligence/speech/word_sound/`; the `_ow-` name is gone. (2) `word_sound`, an always-on facility: a card template asks for a word's sound (`say`) and plays it. (3) AnkiVocabulary 1.14.0 shows 🔊 beside each word of its Synonyms, Antonyms, Word (family) and Phrasal Verb lists. (4) Voice Answer's Hide works on any note type with nothing to do in the template: Omnia marks the listed fields itself and again when a template is replaced, and "Hide with it", in each field, picks what else hides with each field (AnkiVocabulary presets its ≈ / ≠ lines).
- **Why:** the words in a list could not be heard, the same word was made twice under two names, and Hide worked only for templates marked by hand.
- **Files:** `core/intelligence/speech/word_sound/`, `plugins/reviewing/word_sound/`, `core/language/notes/template_marks/`, `plugins/reviewing/voice_answer/cards/item_marks/`, `plugins/reviewing/voice_answer/listening/{items_aloud,moving_on}/`, `gui/shell/settings/`, `docs/samples/ankivocabulary/sample.md`; ADR-142.
- **How to verify:** `pytest tests/core/intelligence/speech/word_sound tests/plugins/reviewing tests/plugins/samples tests/gui/shell/settings`; in Anki, turn an AnkiVocabulary card and press 🔊 beside a synonym.
- **Notes / rollback:** a collection with `_ow-` files needs them renamed once (or **Synonyms (audio)** made again).

## 2026-12-24 — Voice Answer: the first word is caught, nothing talks over the card, one step at a time on the back

- **Amended (ADR-141):** the detector half of (1) was taken back; the 🎤 says *Listening…* only once a word would be heard.
- **What:** (1) speech that begins while the room is still being measured starts the turn (the calibration is gone through again, a talked-over one takes its quietest frame as the floor), and a listen over the question's audio goes on past its end. (2) A template play that is held back counts as busy, and the page is held while a clip of Omnia's plays, so the prompt asking for an item never overlaps the card. (3) The back asks for one thing at a time: only a wrong answer is asked for again, the hover says only "Try 2 of 3", a right one is never asked for twice, and "Keep practising…" became "Stay on the card after saying it right" (same key). (4) "Hide them until moved on" folds the item fields when the items step's bar shows, not at the flip, and opens them after 5 seconds. (5) Answer panel Off sends no AI feedback request. (6) The guide shows how a spoken answer is judged and graded as one block with worked examples.
- **Why:** reported while studying: an answer had to be said twice, prompts overlapped the card, and the back asked again for an answer already said right.
- **Files:** `core/intelligence/speech/listening/{turn/detector,noise/floor,activity/activity,activity/robust/voice_score}.py`, `core/reviewer/{media_watch.py,web/media_watch.js}`, `plugins/reviewing/voice_answer/listening/{hands_free,answer_side/again,answer_side/plan,items_aloud/setup,moving_on/listener,moving_on/speaker}.py`, `docs/guidance/voice-answer/README{,.vi}.md`; ADR-139.
- **How to verify:** `pytest tests/core/intelligence/speech tests/core/reviewer tests/plugins/reviewing/voice_answer`; in Anki with headphones and "Listen while the card's audio plays" on, say the answer the moment the card shows: one try is enough.
- **Notes / rollback:** no stored key changes. Revert the commits to go back.

## 2026-12-24 — Voice Answer: one judgement for verdict and grade; clearer Your answer rules; note-type form autosave; hide item fields (PR #500)

**What:**
- One `Judgement` (ADR-138) drives the verdict, Say it again, early accept, the items and the grade. Items go through the card's own pipeline (best item, acoustic check, judgement).
- The Your answer tab reads as two rules, with "Keep practising after saying it right".
- The note-type / card form autosaves; Save and Discard are gone.
- "Hide them until moved on" folds `data-omnia-field` blocks while items are awaited (AnkiVocabulary 1.13.1).
- Child rows are drawn under their parent.
- The ask prompt respects the overlap tick.
- Word match defaults to 0.9.

**Why:** the maintainer hit disagreeing verdicts and grades, and loose item matches ("mention" for "mansion"), while studying.

**Where:** `matching/judging/`, `listening/moving_on/item_match.py`, `item_blocks.py`, `listening/items_aloud/`, the settings form JS, and the guide tab "From what you said to right or wrong".

## 2026-12-23 — Assistant: follow-up directives re-answer the last question; the reply's language follows the current message (TODO 85)

- **What:** a message that asks for the last answer again, done differently ("answer in Vietnamese", "translate to English", "answer the question you were asked", "shorter", "simpler", "give an example", and the VI forms) is a follow-up directive. `answering/directives/` reads the common phrasings deterministically (`DirectiveReader`: once the languages named and the directive phrases are taken out, only courtesy words may be left, so a real question is never one), before the guard's small-talk/out-of-scope replies and never over an injection; the rest are caught by the existing rewrite call, which may now answer `REDO [SHORTER|LONGER|SIMPLER|EXAMPLE]` (a closed set; `QueryRewriter.rewrite` returns a `Rewrite(query, directive)`). A directive re-answers the previous in-scope question in one call (`WorkflowTurn`), searched with that question, carrying every passage its answer cited (in the answer's language), under the guard's verdict on that question, with a fixed English instruction before "Answer in …" (`PromptBuilder.build(directive=)`), never the learner's words. With no earlier question, `SmallTalk.nothing_to_redo` says so in the message's language. The answer's language: a language the CURRENT message asks for (`LanguageRequest`: a verb of answering before it, or a directive-only message), else the message's own language; nothing sticky. `AssistantReply.redo_of` (saved in the conversation JSON) makes a redone turn read as the question it answered, so two directives in a row redo the same question.
- **Why:** after "What does Audio Speed do?", "trả lời cho tôi bằng tiếng việt" was answered as its own question: the guard passed it in scope on its own words, retrieval found the Assistant's guide, and the model greeted the learner; "trả lời về câu hỏi bạn vừa hỏi ấy" got the same.
- **Files:** `core/intelligence/assistant/answering/directives/{__init__,reader,language_request}.py`, `answering/{query_rewriter,small_talk,answerer,__init__}.py`, `answering/one_call/workflow_turn.py`, `answering/prompting/builder.py`, `assistant/{service,grounding,reply,conversation_record}.py`, `scripts/evaluation/{eval_set,guard_eval,answer_eval}.py`, `tests/core/intelligence/assistant/guard/eval_set.json` (group `followup`, with `history`), `docs/guidance/assistant/README{,.vi}.md`.
- **How to verify:** `pytest tests/core/intelligence/assistant tests/scripts/evaluation`; `python -m scripts.evaluation.assistant_eval` (gate "every follow-up directive read as one": 4/4); in Anki, ask "What does Audio Speed do?", then "trả lời cho tôi bằng tiếng việt" (the same answer in Vietnamese, same sources), then "translate to English".
- **Notes / rollback:** a directive always answers in one call, even on a tool-calling model (its sources are the last answer's, plus what the question retrieves). Revert the commit to remove it; a saved `redo_of` is then ignored.

## 2026-12-23 — Settings form: a view's sub-tabs; Voice Answer's "On the answer" in three (TODO 82, 83)

- **What:** a view of a form's view switch may split into sub-tabs: `Views(..., subtabs={view: {name: SubTab(label, switch=)}})` and `Field(..., subtab="<name>")` (none: the first tab). The page draws them as a segmented control under the switch's row while that view shows (`05-views.js`, which also holds `linkViews` now); another tab's rows are set aside (`data-subtab-off`), a tab whose switch is off is dimmed, the tab picked is remembered per viewer (`localStorage`, try/except), a row whose switch is on another tab is greyed with a line naming the switch to turn on first (`data-across-off`), and search switches to a row's view and tab before scrolling to it. A note type's Reset keeps the view it was on. Voice Answer's "On the answer": **Your answer** (verdict, Move on when it was right, Say it again), **Move on by voice** (Say a word to move on and every row under it, Speak aloud; dimmed by `done_enabled`) and **Sounds** (Make missing sounds with TTS and the Sound model row, now placed after it; dimmed by `done_aloud`). No stored key or value changes.
- **Also:** `FeatureModels.place` puts a row placed after a field ahead of one placed before the next field; `OverlapLine` and `ONLY_WITH_HEADPHONES` moved to `listening/answer_side/overlap.py` (fields.py stays under 1000 lines); ADR-136.
- **Why:** the "On the answer" view had about 25 rows in one column.
- **Files:** `core/components/config/{fields,schema,__init__}.py`, `gui/shell/settings/form/{fields.py,controls/feature_models.py}`, `gui/shell/settings/web/{05-form,05-views,06-search,06-note-types}.js`, `gui/shell/settings/{document.py,web/page.css}`, `plugins/reviewing/voice_answer/{__init__,config}.py`, `listening/answer_side/{fields,overlap,__init__}.py`, `docs/guidance/voice-answer/README{,.vi}.md`.
- **How to verify:** `pytest tests/gui/shell/settings/test_subtabs_script.py tests/gui/shell/settings/form/test_fields.py tests/plugins/reviewing/voice_answer/test_config.py`; in Anki, Voice Answer → Listening → On the answer: three tabs, Move on by voice and Sounds dimmed until their switches are on; reopen the window and the tab picked is still open.
- **Notes / rollback:** display only; revert the commit to get the single column back. The guide's "On the answer" screenshots predate the tabs.

## 2026-12-23 — Voice Answer: tries at the items, then the answer is given

- **What:** "Tries at most" for "Say a word to move on" (`done_tries`, 3, 0 = no limit, per note type and card; the row right under "Fields whose items move on", ⓘ). Every take with words that names no item and is not "done" (`Outcome.missed`, spoken or typed in the Keyboard bar) is a try, counted per back by `BackListener` (reset as a back shows); silences and no-word takes never count. At the limit `DoneSetup.after_misses` turns the miss into `Outcome(move_on, item=<first item>, revealed=True)` with the tooltip "… The answer is “X”." The listener then moves on exactly as after a right item, but marked ✗; with "Say the result and the item" on it plays `AloudSetup.giving(item)`: a pause, "The answer is" (`items_aloud.wording.ANSWER_IS`, made by the prompt's TTS, English like the prompt and the verdict clips), the pause, the item's own sound (the existing item-sound path), the pause; no "Incorrect" (`BackSpeaker.result` says nothing for a revealed outcome). Typed, the reply's comparison is against that first item and the card moves on after `TYPED_RIGHT_MS` (or after the clips).
- **Why:** an item the learner cannot recall should not keep them on the card until the idle limit.
- **Files:** `plugins/reviewing/voice_answer/config.py`, `listening/answer_side/{fields,setup,cue}.py`, `listening/items_aloud/{setup,wording}.py`, `listening/moving_on/{listener,speaker}.py`, `samples/library/catalog/presets/keys.py`, `docs/guidance/voice-answer/README{,.vi}.md`.
- **How to verify:** `pytest tests/plugins/reviewing/voice_answer/listening tests/plugins/reviewing/voice_answer/test_config.py`; in Anki, a word2mean back with Synonyms listed: say three wrong words: "The answer is", the first synonym's sound, next card.
- **Notes / rollback:** the default 3 applies to every note type with items from now on (0 restores listening until an item or "done"). Revert the commit to remove it; a stored `done_tries` is then ignored (ADR-010).

## 2026-12-23 — Voice Answer: answer while the question's audio plays (TODO 79)

- **What:** a per-note-type / per-card switch "Listen while the card's audio plays" (`question_overlap`, off), a child of "How recording starts" shown only under Auto on the question's tab (beside "Start listening after"), with an ⓘ. On and gated like the back's "while the audio plays" (headphones, no Bluetooth profile switch: `HeadsetSession.private_output`, read as each question shows only when the switch is on), `HandsFreeController` listens as the question shows, over its audio (never stopped; nothing said). The first take with words is THE answer: judged silently (`TakeFeedback.judged`, ✓/✗ on the 🎤; no mark for a card its own page answers), listening stops, and its delivery (`_deliver`) is held until the gate says the audio ended (R meanwhile is audio playing; showing the answer by hand delivers it there; Esc drops it; a press does nothing). A take with no words (a silence, a noise, a NO_SPEECH timeout) listens on at once, never counted. A listen opened over the audio that heard nothing stands down at the audio's end and today's flow runs (Start listening after, then listen). R during an over-audio-capable question keeps the listen. Early accept works inside the take. An answer begun over the audio has latency 0.
- **Form:** a switch's `status_from` line now greys the switch (`data-unavailable`, `05-form.js`, `page.css`), the line under the row saying why (the same `OverlapLine` reasons as the back's tick box); it can still be switched.
- **Room made:** `llm_feedback`'s declaration moved to `cards/note_type_fields.LLM_FEEDBACK` (config.py under 1000 lines).
- **Why:** with headphones, a learner who knows the answer should not wait for the question's audio to end.
- **Files:** `plugins/reviewing/voice_answer/{__init__,config}.py`, `listening/hands_free.py`, `listening/answer_side/fields.py`, `feedback/take.py`, `reviewer/headset.py`, `cards/note_type_fields.py`, `samples/library/catalog/presets/keys.py`, `core/components/config/fields.py`, `gui/shell/settings/web/{05-form.js,page.css}`, `docs/guidance/voice-answer/README{,.vi}.md`.
- **How to verify:** `pytest tests/plugins/reviewing/voice_answer/listening/test_hands_free_overlap.py tests/plugins/reviewing/voice_answer/test_config.py tests/gui/shell/settings/test_panel_script.py`; in Anki with headphones and another microphone, Auto on a card with question audio, switch it on: say the answer during the audio, see ✓, and the card flips when the audio ends.
- **Notes / rollback:** revert the feature commit; a stored `question_overlap` is then ignored (ADR-010).

## 2026-12-23 — Voice Answer: type the items instead of saying them (TODO 78)

- **What:** a per-machine "Answer the items by: Voice | Keyboard" (`done_answer_by`, two tabs right after "Mode on the answer", stored in `machine.toml` like the microphone) and its key `answer_by_shortcut` (Ctrl+Shift+V). A ⌨/🎙 button after the 🎤 in Anki's bottom bar (`panel/answer_by.AnswerBy`, order 12) and the key flip it at once, store it, and restart a listen or bar in progress the other way (`BackListener.switched`). With Keyboard, wherever the back would listen for "done"/the items (after the audio, or over it with `done_overlap`, no headphones needed; Manual on the press), it shows a typing bar under the card (`panel/typing_bar.TypingBar`, `gui/reviewing/voice_answer/web/typed.{js,css}`) and opens no microphone. Enter (`typed` op) is one take judged by the same cue (`cue.outcome`, tolerant `said_any`), so "Correct" + the item's sound + move on, "Incorrect" + another try and "done" work unchanged; a right item with nothing to say shows for `TYPED_RIGHT_MS` first. The reply carries Anki's own `col.compare_answer` HTML against the closest item by edit distance (`DoneSetup.closest`), ids renamed to classes so Answer Grading's `#typeans` stays the card's own. Say it again stays spoken.
- **Keys kept from Anki:** while the bar is focused (its focus/blur send `typed_focus`), `anki_compat.hold_reviewer_typing_keys(True)` switches off Anki's reviewer `QShortcut`s with no Ctrl/Alt/Meta (Space, Enter, digits, letters), so they reach the box; Omnia's modified keys stay on. Esc blurs the bar (keys back); any reset of the back (move on, card change, cancel, disable) removes the bar and releases the keys. The bar's keydown stops propagation, and Voice Answer's card WATCH ignores keys from it (Esc there no longer cancels).
- **Room made:** `_greyed` moved to `HintAvailability.greyed`, `legacy_ai_choices` body to `VoiceAnswerSettings.former_speech_choice` (plugin `__init__` at 996 lines).
- **Why:** the learner reviews in an office where speaking is not possible; the office/home switch had to be one click.
- **Files:** `core/system/anki_compat/{reviewer,__init__}.py`, `plugins/reviewing/voice_answer/{__init__,config}.py`, `listening/answer_side/{fields,setup}.py`, `listening/moving_on/listener.py`, `listening/recognition/strength.py`, `panel/{answer_by,typing_bar,__init__}.py`, `reviewer/{typed_ops,bridge,keys,__init__}.py`, `gui/reviewing/voice_answer/web/{typed.js,typed.css,voice.js}`, `docs/guidance/voice-answer/README{,.vi}.md`.
- **How to verify:** `pytest tests/plugins/reviewing/voice_answer tests/core/system/anki_compat/test_reviewer.py tests/core/components/config/test_config.py`; in Anki, with "Say a word to move on" and items on a note type, click ⌨, show a back: the bar appears after the audio; type a wrong item + Enter (red/green comparison, bar emptied), then a right one (moves on); press 1 or Space in the bar (no grade, no flip); Esc then Space (Anki answers).
- **Notes / rollback:** QtWebEngine may already give a focused input its text keys; the hold makes it deterministic. Revert the feature commit to remove it; stored `done_answer_by` is then ignored (ADR-010).

## 2026-12-23 — Voice Answer: early accept for short answers (B1); the back's listener split out (TODO 16)

- **What:** a hands-free take on a short answer ends as soon as it is right, at a short pause, instead of after the full "End after a pause of". While the take records, the turn detector reports each pause of `SHORT_PAUSE_MS` (300 ms) after speech (`turn.events.PAUSED`, opt-in through `Endpointing.pause_ms`, never a setting), and the core `InterimPass` (`core/intelligence/speech/listening/pipelines/hands_free/interim.py`) transcribes the WHOLE take so far (the live listener's chunks, kept downmixed by `LiveCapture`, as a WAV) off the main thread. The surface's `accepts` reads it; only an accepted one ends the take. **Question:** accepted = the same first-tier check and matching strategy as the final take, then `VerdictJudge` says Correct (`HandsFreeController._right`); the take then ends, the recorder's whole recording is kept for the Pronunciation check (the take so far if the recorder fails), and that hearing is delivered (typed / shown / scored) as any take, never transcribed again. **Back:** accepted = the cue's new `accepts(text)` (Say it again: right, or once practising, what moves on; "done": the word or an item), side-effect free (no try counted); the take ends and is judged by `cue.outcome` as ever, so TODO 77's over-the-audio path holds it until the audio ends. Anything not accepted changes nothing: the take goes on and is judged as today.
- **Scope and cost guard:** only a short answer (`matching.checker.short_answer`: no key phrases, one target of at most `MAX_TARGET_TOKENS` words on one line; the back's cue `short`), not a card its own page answers (a choice, an order), and the question's controller only on the question side. At most one interim at a time (a pause while one runs is skipped, across takes); only on a speech model whose last transcription (whole take or interim, timed by `TranscriptionSpeed`, keyed by the card's speech pin) took ≤ `FAST_TRANSCRIPTION_S` (0.5 s): a slow/remote model, or one never timed (the first take after Anki starts), is never asked. One log line per early accept.
- **TODO 16 (first commit, no behaviour change):** `answer_side/listener.py` (965 lines) moved to its own sibling package `listening/moving_on/` (`answer_side/` sits at the 5-level depth limit, so it cannot hold subpackages): `listener.BackListener` (the flow), `reader.BackReader` (plan, action, cue, items), `speaker.BackSpeaker` (clips, Auto Flip's hold), `take.BackTake` (record, listen, transcribe). `answer_side/` keeps the pure plan, settings and cues.
- **Why:** the learner's B1 design: a vocabulary answer should not wait a second after it is said right; a wrong one must never be cut short.
- **Files:** `core/intelligence/speech/listening/{endpointing.py,turn/{events,detector,__init__}.py,pipelines/{__init__,hands_free/{__init__,listen,interim}.py,streaming_dictation/capture.py}}`, `plugins/reviewing/voice_answer/{__init__.py,listening/{controller,hands_free}.py,listening/moving_on/*,listening/answer_side/{cue,setup,again}.py,matching/checker.py}`, `docs/guidance/voice-answer/README{,.vi}.md`.
- **How to verify:** `pytest tests/core/intelligence/speech/listening tests/plugins/reviewing/voice_answer`; in Anki, hands-free on a word card with a local speech model: answer once (it times the model), then on the next card say the word and stop: it is checked about 0.3 s later. Say a wrong word, pause, then the right one: only the right one ends it.
- **Notes / rollback:** reverting the feature commit restores today's end-pause behaviour; the split is independent. `HandsFreePipeline.listen(interim=…)` takes the audio callback while armed (no `on_audio` alongside).

## 2026-12-23 — Voice Answer: say it again while the back's audio plays (TODO 77); a tick box on a switch's row

- **What:** "Say it again when it was wrong" and "Say a word to move on" each carry an inline tick box **while the audio plays** (`say_again_overlap`, on by default; `done_overlap`, off), per note type and per card. Ticked, and when this computer's sound goes to headphones the microphone cannot hear, that listen starts as the back shows, over its audio, which is never stopped or cut; nothing of Omnia's plays over it. While the audio plays a miss shows ✗ + what was heard on the 🎤 (tooltip as before) and counts as a try, and it listens on at once; a take that ends the listen (right, out of tries, an item) shows its mark and what follows waits for the audio to end (`BackListener._pending`), then goes on as it would have: saying it again drops its own clip ("Correct", "Not quite", never replayed), the items say theirs then ("Correct", the item's sound) and the ask-once prompt is asked then. Speaking over the audio is optional: a listen that has heard nothing as the audio ends (a silence, or a take with no words, never a try) stands down and the back goes on exactly as today (Start listening after, any prompt, listening); a take with speech at that moment is finished and judged normally. R while it listens is "audio playing" again (the take is kept). The front side is unchanged.
- **The gate** (decided as each back shows, never by filtering transcripts): `HeadsetProbe.listen_over(microphone, kept_open)` → `Headphones.kind` (the default output: the Mac's data source `hdpn`/`ispk`; a worn name — headphone, headset, earbud, AirPods, Hands-Free, A2DP; a speaker/HDMI/DisplayPort name; Bluetooth transport or `bluez_` id → headphones; built-in/HDMI/DP transport → speakers; else unknown) and `Headphones.blocker` (headphones AND (the mic is another device OR Keep the mic open)). Speakers, unknown, or one Bluetooth headset opened per take → no overlap; devices unreadable → no overlap. `HeadsetSession.private_output()` asks it; `BackListener(private_output=…)` reads it only when a box would act.
- **The form capability:** `Field(..., companion="<bool key>")` on a switch draws that bool as a tick box just before the switch with its own words and ⓘ, only while the switch is on (`linkRequires`, as an inline number), saved under its own key (`extra`); its `status_from` line greys it (`unavailable`) with the reason under the row (still tickable). The note-type form draws the same (read-only in view mode via `.omnia-ctl`, inert); its row owns the companion for reset/marking (`NoteTypePanel.owned_keys`); Save follows its `change` on `document`.
- **Why:** the learner's own design: with headphones, saying the answer again need not wait for the back's audio.
- **Files:** `core/intelligence/speech/audio/headset/{headphones,probe,coreaudio,__init__}.py`, `core/components/config/{fields,schema}.py`, `gui/shell/settings/{form/fields.py,note_types/panel.py,web/03-controls.js,web/05-form.js,web/page.css}`, `plugins/reviewing/voice_answer/{__init__,config}.py`, `.../listening/answer_side/{fields,plan,listener}.py`, `.../feedback/take.py`, `.../reviewer/headset.py`, `plugins/samples/library/catalog/presets/keys.py`, `docs/guidance/voice-answer/README{,.vi}.md`, ADR-134.
- **How to verify:** `pytest tests/plugins/reviewing/voice_answer/listening/answer_side tests/core/intelligence/speech/audio/headset tests/gui/shell/settings`; in Anki with wired headphones (built-in mic), Say it again on: answer wrong, then say the answer while the back's audio plays: ✓ shows, nothing is said over the audio, the next step starts when it ends. With speakers the box is greyed: "Sound goes to speakers — it listens after the audio".
- **Notes / rollback:** Windows/Linux headphone detection is by device names only (best effort; an unknown output never overlaps). A Bluetooth speaker whose name lacks "speaker" reads as headphones. `listener.py` is now ~970 lines (limit 1000): the next change to it should split `answer_side/` first. New keys (ADR-010): reverting removes them; an older build ignores them.

## 2026-12-23 — Bluetooth headset: Wait for the switch waits until the headset is back, on its own; Off is gone

- **What:** the **Bluetooth headset** row is two tabs, *Wait for the switch* (the new default) | *Keep the mic open*: *Off* is gone, since Wait does nothing without a shared headset or a seen switch (any other stored value, an earlier `off`, reads as Wait through a validator; nothing is rewritten). Without a shared headset the session subscribes only its three side hooks (they start a session) and installs nothing: no player wrap, no `av_player_*` hooks (`AudioSettle.install` subscribes those now), no page script; with one, the wrap adds nothing until a switch is seen. *Wait for the switch* has no setting any more: after the take's microphone closes, `AudioSettle` holds the next audio until the speakers are **seen back** in their music profile, plus a fixed 0.3 s margin (`switch.MARGIN_S`), at most 5 minutes (`switch.CAP_S`). No switch seen (the output never left its music profile): no wait at all. Output unreadable: a fixed 0.8 s (`switch.FALLBACK_S`), logged once. *Keep the mic open*'s one switch waits the same way toward the call profile (given 2 s to begin, `switch.OPEN_WINDOW_S`). New pure pieces in `core/intelligence/speech/audio/headset/`: `speakers.OutputProfile`/`OutputState` (module named `speakers`, not `profile`, which shadows the stdlib) (MUSIC/CALL/ELSEWHERE from what the output was while the mic was closed) and `switch.ProfileSwitch` (the timeline: seen over + margin, cap, open window, fallback); `CoreAudio.default_output()` (default output UID + nominal sample rate, frameworks loaded once; ~0.07 ms a read); `HeadsetProbe.output()` (CoreAudio rate on macOS; Qt default output + listed outputs on Windows/Linux). Detection per platform: macOS nominal rate (44.1/48 kHz music, 8/16/24 kHz call); Windows the "Headphones (X Stereo)" endpoint back as the default (or back in the list); Linux the `bluez` sink back from `headset_head_unit` to `a2dp_sink`.
- **How the hold ends:** the poll (25 ms, a one-shot Qt timer re-armed on the main thread) sees the switch over, the margin passes, and the hold ends at once: the silence in front of Anki's clips (now one 5-minute file, 8 kHz mono) is cut — taken out of `av_player`'s queue, or stopped when it is the clip playing (`anki_compat.drop_audio`; `AudioSettle` tracks it through `av_player_will_play`/`did_end_playing`), so the next clip starts and the hands-free gate / Auto Flip hear one clip end as before. The template's HTML5 plays are held by name (`MediaWatch.hold_script(s, "audio_settle")`) and released by name; the media watcher now keeps one hold per holder and lets the plays go once every holder has released, so the settle's release never frees the verdict's own hold early.
- **Measured on a Mac with a WH-1000XM4 as mic and output:** music 44.1 kHz stereo, call 16 kHz mono; mic close → rate back 2.32–2.37 s over 5 runs (2.24–2.25 s with a silence playing through the switch: the hold does not slow it); a clip started right at the change reached the device as fast as at rest (0.24 s to running vs 0.23–0.39 s). The old fixed 0.8 s ended ~1.5 s before this headset was back.
- **Why:** the learner picked an automatic wait: no number to tune, no early release, no extra wait, and never a long silence when nothing switched.
- **Files:** `core/intelligence/speech/audio/headset/{__init__,coreaudio,probe,speakers,switch,settle,shared}.py`, `core/system/anki_compat/{__init__,reviewer}.py`, `core/reviewer/{media_watch.py,web/media_watch.js}`, `plugins/reviewing/voice_answer/{config.py,listening/input_fields.py,reviewer/headset.py}`, `docs/guidance/voice-answer/README{,.vi}.md`.
- **How to verify:** `pytest tests/core/intelligence/speech/audio/headset tests/plugins/reviewing/voice_answer tests/core/reviewer/test_media_watch.py tests/core/system/anki_compat`; in Anki with a Bluetooth headset as mic and output, *Wait for the switch*, verdict on: "Correct" starts ~2.6 s after the take (back + margin), whole.
- **Notes / rollback:** the old wait's stored key is simply ignored (no migration). The shared-headset check still runs once per session.

## 2026-12-23 — Voice Answer: Bluetooth headset (Off | Wait for the switch | Keep the mic open)

- **What:** a per-machine **Bluetooth headset** row right under **Microphone** (segmented tabs, Off by default) and a muted line saying whether the microphone and the speakers are one Bluetooth headset now. New shared pieces: `core/intelligence/speech/audio/headset/` — `SharedHeadset` (pure: macOS CoreAudio transport + UID address, Linux `bluez_*` ids, Windows "Hands-Free"/"Stereo" names), `CoreAudio` (stdlib `ctypes`, macOS only), `HeadsetProbe` (Qt `QMediaDevices`), `AudioSettle` (the hold); `anki_compat.wrap_audio_play` (ONE wrap of the player's `play_tags`, owners chained, failures logged and passed through); `on_close` on `MicRecorder`/`LiveMicInput`; `ConfigField.status_from` (a row's muted line, read from the form's values each time it is drawn); the media watcher's hold never shortens a running one. Voice Answer's `reviewer/headset.HeadsetSession` runs it per review session (first side → `reviewer_will_end` or disable).
- **Why:** TODO 65: a headset that is both mic and output switches to its call profile when the mic opens and back when it closes, cutting the start of whatever plays right after a take ("Correct", the back's audio). The learner reviews away from the desk, so the built-in mic is not an option.
- **How the wait is wired:** the take's microphone closing (`on_close`) arms `AudioSettle`; every `av_player.play_tags` call then gets a silence for what is left of the wait in front (a new list; the card's cached tags untouched), so the verdict, the side's own sounds, items-aloud clips, lent turns and anything waiting on the card's audio (hands-free gate, Auto Flip's `wait_for_audio`) wait with it; the verdict announcer puts that silence in its own front (`AudioSettle.lead_in`) so its bookkeeping stays exact; the template's own HTML5 audio is held by `MediaWatch.hold_script` through a dynamic provider (`voice_answer.headset`), dropped before the next side is drawn. Keep the mic open: one `LiveMicInput` dropping its frames, opened at the session's first side (the first card's audio waits through that one switch), reopened up to 3 times if Qt stops it, closed on leave.
- **Also:** td:6b6f47de — the verdict's held template plays are now dropped on `reviewer_will_play_question_sounds` (before the next question is drawn), so that side's own plays are never dropped with them.
- **Files:** `core/intelligence/speech/audio/{headset/,live_input.py,recorder.py}`, `core/system/anki_compat/reviewer.py`, `core/components/config/{fields,schema}.py`, `core/reviewer/{media_watch.py,web/media_watch.js}`, `gui/shell/settings/{form/fields.py,web/05-form.js,web/page.css}`, `plugins/reviewing/voice_answer/{__init__,config}.py`, `.../listening/input_fields.py`, `.../reviewer/headset.py`, `.../feedback/verdict/announcer.py`, `docs/guidance/voice-answer/README{,.vi}.md`.
- **How to verify:** `pytest tests/core/intelligence/speech/audio tests/plugins/reviewing/voice_answer tests/gui/shell/settings tests/core/system/anki_compat`; in Anki with a Bluetooth headset as mic and output: Voice Answer → Listening shows the headset line; pick *Wait for the switch*, answer a card with the verdict on: "Correct" is heard whole.
- **Notes / rollback:** Off (then the default) subscribed nothing and wrapped nothing; Off was removed later the same day (entry above). Detection runs once per session (a headset connected mid-session counts from the next one); the settings line is read when the form is drawn, not live on a device change. The guide picture of the Listening rows was not retaken. Key `bluetooth_headset` lives in `machine.toml`; reverting the commits removes it (an older build ignores it). *Wait for the switch* first waited a fixed time set by hand; it now waits on its own (entry above).

## 2026-12-23 — Speech uploads made small: mono 16 kHz FLAC without the silence; scoring on the speech model's endpoint

- **What:** every take the STT provider (`OpenAICompatibleSTT._post`) or the transcript scorer (`InferScorer.weigh`) uploads goes through `TakeUpload` (`core/intelligence/providers/stt/upload/`, pure stdlib): the silence before and after the speech is cut (`SpeechEdges`, 0.6 s / 0.5 s margins measured on Whisper), the take is downmixed and resampled to 16 kHz (`Resampler`, windowed sinc) and encoded as lossless FLAC (`FlacEncoder`, fixed predictors + Rice). `PreparedTake.restore` moves the reply's word, segment and phoneme timings and its duration back to the take's own time. A server that refuses FLAC while the same take as WAV passes is sent WAV from then on (`FlacSupport`). Voice Answer: with no Scoring model chosen (By words), the speech model scores too when its endpoint's omnia-infer catalog, already read for a model picker, lists it under `score` and it has not refused to score since (`HintAids.scoring_by_default` → `ProviderHub.can_score` → `EndpointModelLister.catalog_scores` + `ScoreSupport`; never a request on the Qt thread, so no catalog read this session means no default); the scorer shares the FLAC → WAV fallback (`TakeUpload.send`), which retries as WAV only for a refusal of the audio itself; a Scoring model on another endpoint than the speech model is logged once per pair (`HintAids.endpoints_apart`, `CardReader._aids_of`); the field help and the guide say what that costs.
- **Why:** Voice Answer took 7-48 s per take while the server's whisper-large-v3 decodes in 0.25-0.4 s. The wait was the upload: Anki's Mac recorder writes 44.1 kHz WAV (a 3.7 s take is 333 KB) with the wait before the word and the end-of-speech silence, over a tunnel that carried 20-30 KB/s (25% packet loss on the path). The same take now goes as 16 KB: 7.9 s median → 1.6 s over the real tunnel.
- **Files:** `core/intelligence/providers/stt/upload/{take,edges,resampler,flac}.py`, `core/intelligence/providers/stt/openai_compatible/api.py`, `core/intelligence/providers/infer/hearing/scorer.py`, `plugins/reviewing/voice_answer/listening/{card_reader.py,recognition/{aids,fields}.py,recognition/acoustic/acoustic_check.py}`, `docs/guidance/voice-answer/README{,.vi}.md`, tests mirrored (`tests/core/intelligence/providers/stt/upload/flac_reader.py` decodes the FLAC subset and checks every CRC).
- **How to verify:** `pytest tests/core/intelligence/providers/stt tests/core/intelligence/providers/infer/hearing tests/plugins/reviewing/voice_answer -q`; the log line `stt: <model> heard <n> KB flac (recorded <m> KB, …) in <s> s` per take.
- **Notes / rollback:** the Acoustic check's scores move a little with the silence cut (the scores are per token or per phoneme means); verdicts on the test takes did not change. Revert the two commits to undo.

## 2026-12-23 — Voice Answer back side: Mode first as tabs, ask once, nothing plays after the card moves on

- **What:** "Say a word to move on" now opens with **Mode on the answer** as Manual | Auto tabs (the existing `segmented` control; its explanations moved to the row's ⓘ), Start listening after under Auto only, then End after a pause / How loud / Turn the mic off, then the items rows. "Ask for an item aloud" asks once per back (re-listens keep only the 0.5 s guard). The listener starts nothing unless its card is still shown on its back (`_here()`), `cancel()` stops the back's own clip, and the plugin cancels the back on `reviewer_will_play_question_sounds`, so a prompt made late never plays over the next question. A checked back take shows the heard word ✓/✗ instead of "Transcribing…".
- **Why:** maintainer feedback while studying with #486: mode belongs first; the prompt repeated after every miss; it once played over the next card's definition; the label stuck.
- **Files:** `plugins/reviewing/voice_answer/{config.py,__init__.py,listening/answer_side/,listening/items_aloud/}`, `docs/guidance/voice-answer/` (+ pictures 17, 18).
- **How to verify:** `pytest tests/plugins/reviewing/voice_answer tests/gui/shell/settings`; in Anki: Voice Answer → On the answer shows Mode tabs first; answer a back by voice and press a key while the prompt is still being made — nothing plays on the next card.
- **Notes / rollback:** stored keys unchanged; reverting restores the old order and behaviour.

## 2026-12-23 — Memory Stages' id renamed: `word_mastery` → `memory_stage` (ADR-131)

- **What:** the feature the learner sees as Memory Stages now has the id `memory_stage` everywhere: `plugins/reviewing/memory_stage/` and `gui/reviewing/memory_stage/` (tests mirror them), `MemoryStagePlugin` / `MemoryStageSettings` / `MemoryStageDialog` / `MemoryStageEntry`, `@register("memory_stage")`, its config section and `[plugins]` entry, `omnia:memory_stage:<op>`, the `memory_stage.forms` capability, the card-hold owner, the Sample Library's `MEMORY_STAGE_SECTION` link and `InstallReport.memory_stage_written`, the UI-language first guess (`UiLanguage.LEGACY`), the guides' `<!-- setting: memory_stage.… -->` markers, the example configs and the guide-shot lists. R8 then flagged `memory_stage/stages` and `stages/memory.py`, so the package that works out how a card is asked is `asking/` (`recall.py`, `forms/asker.py`). The six samples with the manifest block (AnkiVocabulary 1.12.1, IELTS Listening 1.0.2 / Reading 1.0.1 / Speaking 1.0.3 / Writing 1.0.1, Interview Speaking 1.14.1) carry the `memory_stage` key, and the two bundles holding them bump too (IELTS 1.0.3, Interview Prep 1.4.1), all written through `SampleDocument` with an EN/VI "nothing to do" note.
- **Why:** TODO 59: the code said `word_mastery` in about 230 files while the learner has read "Memory Stages" since 2026-12-03. Omnia is experimental with one user, so ADR-131 lifts ADR-010's never-rename rule for this one rename.
- **Files:** `plugins/reviewing/memory_stage/**`, `gui/reviewing/memory_stage/**`, `plugins/samples/library/{catalog/{declarations,manifest,folder,document,__init__},install/{coordinator,ledger,installer,note_type}}.py`, `gui/shell/settings/{categories.py,ops/pane_pages.py}`, `core/language/i18n/ui_setting.py`, `plugins/samples/sample/interview_speaking/step_through/reviewer/walk.py`, `config/{features,omnia}.example.toml`, `docs/guidance/memory-stages/terms*.md`, `docs/samples/{ankivocabulary,ielts,ielts-*,interview-prep,interview-speaking}/`, `scripts/dev/guide_shots/{examples,lists}/*.json`, tests throughout.
- **How to verify:** `scripts/dev/run_tests.sh`; `git grep -n word_mastery -- src tests scripts docs/samples config` prints nothing.
- **Notes / rollback:** no alias, no `former_ids`, no migration ships: a machine running this build before its data is moved shows Memory Stages off and not set up. The learner's data (`omnia:config:omnia` `plugins.word_mastery`, `omnia:config:features` `word_mastery`, any other `omnia:*` key) is moved once per machine by a private script with Anki closed. Unchanged on purpose: the custom-data keys `omwl`/`omws`, the overlay's `omw-` classes and `#omnia-mastery-overlay`, `user_files/memory_stages` (the rules folder), the guide folder `memory-stages`. Revert the rename commits to undo.

## 2026-12-23 — Smart Notes: a row may apply to one kind of note only; narrowed Generate keeps other fields' status; IELTS Speaking Exam shows model answers

- **What:** a Smart Notes row may name `applies_when` (a field the note must fill); on notes that leave it empty the row is not generated, not blocked, not counted (engine `NoteRun.next_dispatch`, `judges_whole_note`, review/clipper auto-generation, clipper regeneration, transfer remap, the Fields table picker "Every note" / "Only notes with {field}"). A narrowed Browser Generate judges only its fields, so it no longer clears `blocked`/`failed` tags of fields it did not run (`BatchGenerator(full_settings=…)`, `NotePlan.whole_note`). IELTS Listening 1.0.1 / Speaking 1.0.2 / bundle 1.0.2: audio rows apply only to their kind of note. IELTS Speaking 1.0.1 / bundle 1.0.1 (#487): the Speaking Exam back folds **Model answers** (examiner line → model part, KeyPhrases marked, ▶ per part).
- **Why:** the live IELTS import left `omnia::gen::blocked` on every Listening note and 260 Speaking notes (rows that do not apply), and a one-field Generate wiped real status tags on 183 AnkiVocabulary notes; the SX model answers were invisible.
- **Files:** `plugins/intelligence/smart_notes/{config.py,engine/,generation/batch/,generation/browser/,clippers/,transfer/remap.py}`, `gui/intelligence/smart_notes/web/`, `docs/samples/ielts{,-listening,-speaking}/`, Smart Notes + IELTS guides.
- **How to verify:** `pytest tests/plugins/intelligence/smart_notes tests/gui/intelligence/smart_notes tests/plugins/samples`; in Anki: Sample Library → Update IELTS, then Browser `tag:omnia::gen::blocked` → Generate (Don't overwrite) clears the stale tags.
- **Notes / rollback:** `applies_when` is optional and left out of saved settings while unset, so reverting the code leaves rows as before (every row applies to every note); IELTS rows then tag `blocked` again on notes they do not apply to — harmless.

## 2026-12-23 — Voice Answer: spoken item move-on (ask for an item aloud, say the result and the item)

- **What:** under the say-an-item rows, per note type and card, **Speak aloud with the items** (`done_aloud`) with two children: **Ask for an item aloud** (`done_aloud_ask`, its wait `done_aloud_ask_pause_seconds`, 0.3 s, drawn on the same row) says "Say a synonym, or an antonym, or done, to move on" before each listen (fixed 0.5 s → the prompt at speed 1.1 → the wait → listen; built from the names of the fields the note has items in, "or done" only while the word is accepted; not before the quiet re-listen after a silence); **Say the result and the item** (`done_aloud_result`) says "Correct" → 0.2 s → the item's own sound → 0.2 s → move on (Auto Flip held meanwhile), or "Incorrect" then today's rule. An item's sound is the media file `_omnia_tts_<item>.mp3` (one Omnia-wide name: NFC, lowercase, whitespace → `_`, Anki's forbidden characters dropped, cut at 120 bytes); missing, **Make missing sounds with TTS** (`done_aloud_make_sounds`) speaks it with Voice Answer's new `tts` AI need (the Sound model row: the first under Speak aloud with the items) and writes it under exactly that name, else it is skipped. The prompt is made once per wording and voice under `user_files/voice_answer/`. New package `listening/items_aloud/` (`ItemPrompt`, `ItemSound`, `AloudSetup` + `Step`, `AloudClips`); the back's listener plays the steps through its existing gate-driven wait (`_await_audio`/`_settle`/`_after_audio`), one take token cancelling everything. The settings form lets a switch lead an `inline_with` row (the number drawn before the switch, hidden while it is off), and a model row placed in a view of a view switch takes that view.
- **Why:** TODO 58: hands-free, eyes-free review of word cards (synonyms, antonyms): hear what to say, hear the word said back.
- **Files:** `plugins/reviewing/voice_answer/listening/items_aloud/*`, `listening/answer_side/{fields,setup,cue,again,plan,listener}.py`, `config.py`, `__init__.py` (tts need, wiring), `reviewer/{bridge,check_ops}.py` (the check's ops moved out to keep the plugin module under 1000 lines); `gui/shell/settings/form/fields.py`, `web/05-form.js`, `form/controls/feature_models.py`; `core/components/config/{fields,schema}.py` (docs); Voice Answer guide (EN/VI).
- **How to verify:** `pytest tests/plugins/reviewing/voice_answer tests/gui/shell/settings tests/architecture`; in Anki: a word note type with Synonyms/Antonyms in Fields whose items move on, the three switches on, review a card in Auto.
- **Notes / rollback:** new keys only (ADR-010): an older build ignores them. A TTS provider that returns WAV (omnia-infer) is still written under the `.mp3` name (players sniff the content). Item sounds are made on demand (not ahead of the card). Turning `done_aloud` off restores today's behaviour exactly.

## 2026-12-22 — IELTS (Academic): four members, their bundle and Study Path, its guide, and the graders it needed

- **What:** `docs/samples/ielts` 1.0.0, a bundle of four members installed and updated together, each one note type with frozen fields: **Reading** (Gist, Spot, Judge, Exam), **Listening** (Catch, Echo, Exam; ships the Smart Notes tool `dialogue-audio`, a Script voiced line by line in Edge voices by speaker and accent), **Writing** (Frame, Fix, Plan, Draft with Memory Stages' Prompt → Twin swap, Exam with a rubric) and **Speaking** (Ask, Shadow, Talk, Exam, on Interview Speaking's Step-through and Conversation View by declaration). The Exam notes' fields are read by a pure package, `plugins/samples/sample/ielts/exam_markup` (`QuestionSheet`, `AnswerKey`, `Script`, `Cues`; `MarkupError(line, message)`; relative imports so content tools load it as a top-level package), with a JavaScript twin in the templates (`ielts-markup`) tested on the same golden corpus (`corpus_{sheet,answers,script,cues}.json`). Blocks every member copies byte for byte between `/* <name>:begin */` and `/* <name>:end */` (`ielts-kit`, `ielts-shell`, `ielts-markup`, `ielts-paper`, `ielts-audio` and the styles) are pinned identical by a test. A sample manifest presets any per-note-type setting through one `settings` key (ADR-129: per feature, cards, `"*"`, `off`; checked with each feature's model on install; the `voice_answer` key is gone), and its `word_mastery` block may set the entry thresholds. The bundle runs Study Path on its own `defaults` (secure at 7 days and 85%, learned at 80%, two Exam cards a day, `IELTS` tracks with `1 Learning` / `2 Exam` stage decks, no practice deck) and `card_roles` (each member's Exam is the mock), so its path is learn → mock on `sample:ielts`. Its guide has one tab per member and a member's pane opens the bundle's guide on its own tab (ADR-130); EN and VI, 17 pictures from the shot harness, which now installs a bundle as the library does. Answer Grading gains a per-note-type **Letter case counts** (`case_sensitive`, on by default; `answer.js` also reports a caseless measure), and a back that runs a quiz is said to be waited for. Memory Stages reads an answer field that lists items (`a || b`, an HTML list: `AutoSplitter.listed`) as one answer shown `a · b`, hinted item by item, its choice's options whole sets.
- **Why:** IELTS phase 1 (Academic, band 7.5 in three months): the public part is the note types and features only, the notes stay private. The graders' changes came from building the members (Anki's case-sensitive comparison failed "thursday" at a pass mark of 1.0; Voice Answer's transcript typed into Ask's box was compared with KeyPhrases; the waiting wording assumed every quiz is on the front; Ask's cue printed KeyPhrases' `||`).
- **Files:** `docs/samples/ielts{,-reading,-listening,-writing,-speaking}/` (manifests, templates, the IELTS guide and its images), `plugins/samples/sample/ielts/exam_markup/`; `library/catalog/presets/`, `library/install/{coordinator,ledger}.py`, `catalog/manifest.py`; `gui/samples/library/pane.py` (`_guide_of`); `plugins/grading/answer_grading/{config,__init__}.py`, `scoring/choice.py`, `gui/grading/answer_grading/web/answer.js`; `core/language/notes/items/splitting/auto/separators.py` (`listed`), `word_mastery/{quiz/text,overlay/pools,overlay/rounds,stages/levels}`; `scripts/dev/guide_shots/`; ADR-129, ADR-130; tests `tests/plugins/samples/library/test_ielts_*.py`, `test_bundled_samples.py`, `tests/plugins/samples/sample/ielts/exam_markup/`.
- **How to verify:** `pytest tests/plugins/samples tests/gui/samples tests/plugins/grading/answer_grading tests/gui/grading tests/plugins/reviewing/word_mastery tests/scripts/dev/guide_shots`; install IELTS from the Sample Library in a scratch profile and review one card of each kind.
- **Notes / rollback:** presets reach only unfilled scopes, so a scope set by hand before installing keeps its values. A change to a shared block must be copied to every member (the shared-blocks test fails otherwise). Not affiliated with or endorsed by the IELTS partners; no notes ship.

## 2026-12-22 — Memory Stages page: row icons (On/Off, Copy to, ✕), warnings in place, one rule sample at a time

- **What:** Memory Stages' note type list rows carry the Note types popover's icon buttons, now kit components shared by both (`gui/shell/kit/web/row-action.*`: `omniaRowAction`, `OMNIA_ROW_ICONS`; `copy-picker.*`: `OmniaCopyPicker`, the "Copy to…" popover with its "Replace …?"). On/Off on a listed note type stores `running = false` in its own entry (ADR-126's semantics in Memory Stages' own map, since its `enabled` already means "listed"): the setup is kept, `NoteTypeMap.setups()` skips it, so no form, no unlocking (its locked cards are strays of the next full sweep). A feature with its own note type page (`own_note_type_page`) has no header Note types button any more (`NoteTypeListing.badge` → None; `window.omniaOpenNoteTypes` is gone). The block drops its title and "Copy this setup to…". The answer field's emptiness has codes of its own (`answer_empty_all` blocks, `answer_empty_some`), drawn as small text under the answer field picker (`SetupWarning.row`, `shown_in_place`), while a swapped-in field's stays under its pair. The card-order legend reads words then icon. The shared rule editor's Check shows one sample at a time (Input, Output, ↻): `RuleCheck` answers `samples: [{input, output}]` instead of preformatted lines.
- **Why:** the maintainer's UI fixes for the Memory Stages page (its own list duplicated the header button; copy lived in a dropdown; an empty answer field was said at the top with the swaps' wording; the check's lines were truncated).
- **Files:** kit `assets.py`, `web/{row-action,copy-picker,note-type-list,item-rule}.*`; settings `web/06-note-types.js`, `note-types.css`, `04-item-sources.js`, `document.py`, `page/{panes,entries}.py`, `note_types/listing.py`, `dialog.py`, `form/controls/item_rules.py`; word_mastery `config.py`, `stages/setup_checks.py`, `gui/reviewing/word_mastery/{form,page}.py`, `web/0[1-5]-*.js`, `page.css`, `help/{en,vi}.py`; memory-stages + glossary guides (EN/VI) and their shots.
- **How to verify:** `pytest tests/gui/reviewing/word_mastery tests/plugins/reviewing/word_mastery tests/gui/shell/kit tests/gui/shell/settings tests/gui/test_web_bundles_lint.py` (the Memory Stages bundle is linted now too).
- **Notes / rollback:** an older build reads `running = false` as on (upgrade every machine together). Note Maintenance's list ✕ is the kit icon too. Other findings about one setting (ids in the answer field, unreadable choices) still show at the top of the block.

## 2026-12-22 — Study Path per bundle: a bundle's own settings, map and two-stage path

- **What:** a bundle may declare `features.<id>.defaults`, its own feature-wide defaults; once installed, its members' note types run with them under `[<feature>].bundles.<bundle id>` (generic: `FeatureScope.bundles` / `bundle_of`, `FeatureDeclarations.settings_owner`). Study Path runs one path per settings group (default path = Interview Prep's, unchanged; one per bundle with its own settings: thresholds, caps, stage decks, day counter under `unlock_counters.<id>`, map pane `sample:<id>`). A path where nothing practices is learn → mock (`PathGate(mock_waits_on=LEARN)`); on a bundle's path a topic no practice card reaches keeps its Mock on its lessons (`mock_falls_back_to_lessons`). Every path is swept in one op, one undo step (`SweepRound`). A bundle's pane edits its own block and draws its own path's map.
- **Why:** IELTS (phase 1, PR 2) needs its own thresholds and deck names, and its Exam cards wait on lessons with no practice note type; Interview Prep had to stay as it is.
- **Files:** `library/catalog/{declarations,manifest}.py` (`SampleFeatureDecl.defaults`), `sample/{declarations,scope}.py` (`bundle_defaults`, `own_defaults`, `settings_owner`, `FeatureScope.bundles`, `FeatureScopeResolver.readable_defaults`, `merged_bundles`), `study_path/{bundles,service,config}.py`, `rules/{gate,planner}.py`, `sweep/{job,reader,round,runner}.py`, `report/{builder,flow}.py`; `gui/samples/library/{feature_settings,pane}.py`, `gui/shell/settings/ops/{pane_pages,samples}.py`, `study_path/{page.py,web/page.js}`; ADR-128; study-path guide (EN/VI).
- **How to verify:** `pytest tests/plugins/samples tests/gui/samples tests/gui/shell/settings/test_dialog_samples.py`; the manifest shape: `"features": {"study_path": {"defaults": {...}, "members": {"<member>": {"role": "learn", "card_roles": {"Exam": "mock"}}}}}`.
- **Notes / rollback:** no bundle declares defaults yet (IELTS lands in PR 2), so nothing changes for a learner today. The Features pane still edits only the shared settings; a bundle form still shows the practice fields a two-stage path ignores.

## 2026-12-22 — A feature may run only on the note types it lists (`run_unlisted`)

- **What:** a per-feature switch at the foot of **Note types / cards**, "Run on other note types" (`run_unlisted`, default on). Off: a note type with no stored scope, and its cards, are off; stored scopes follow their own switch.
- **Why:** after ADR-126 a learner whose Voice Answer `answer_by_voice` was false feature-wide (an allow-list) had Voice Answer on every unlisted note type.
- **Files:** core `note_types/{overrides,resolver,switches}.py`, `manager.py`, `repository/facade.py` (`drop_section_keys`); settings `note_types/{ops,listing}.py` (`unlisted` op, taken-card guard, Undo), `ops/config.py`, `06-note-types.js`, `note-types.css`; glossary + voice-answer guides.
- **How to verify:** Voice Answer with a stored feature-wide `answer_by_voice=false` starts with `run_unlisted=false` and the key gone; a Basic card is not listened to.
- **Notes / rollback:** a taken card may now be switched off (only switching it on is refused).

## 2026-12-22 — A note type or card may be switched off; note-type rows are icons; Answer by voice retired

- **What:** every feature with per-note-type settings can be switched off for one note type or one card from **Note types / cards**: the settings are kept, the feature does not run there. Rows show Edit, On/Off, Copy to and ✕ as icons (names on hover); an off row is greyer. Voice Answer's per-scope `answer_by_voice` becomes this switch.
- **Why:** the maintainer wanted one way to keep a scope's settings while pausing a feature on it, the same in every feature, instead of Voice Answer's own setting.
- **Files:** core `note_types/{overrides,resolver,switches}.py`, `plugin.py` (`former_scope_switch`), `manager.py` (`_adopt_scope_switches`), `ease_pipeline/status/description.py` (`off_here`); Auto Flip, Audio Speed, Answer Grading, Overdue Guard, Voice Answer (`card_reader.runs_on`, lent provider); samples `declarations.switches()` + ledger; settings `note_types/{listing,ops}.py` (`enable`, taken-card guard incl. remove and Undo), `06-note-types.js`, `note-types.css`, `panes.py`; glossary term + shot 18.
- **How to verify:** switch a note type off in Auto Flip's Note types / cards: no timer on its cards, Grading Status says "off here"; Voice Answer: a stored `answer_by_voice=false` becomes the switch at startup and the key is gone.
- **Notes / rollback:** upgrade every machine together: an older build reads a switched-off scope as on. A feature-wide `answer_by_voice=false` is not translated (logged). The startup adoption is one-way: it drops each scope's `answer_by_voice` key, so rolling back does not bring those values back; set them again by hand in the older build's Voice Answer note type settings, or restore a collection backup taken before the upgrade.

## 2026-12-22 — Voice Answer: say any item of chosen fields to move on; item extraction is a core seam

**What:** A field's items (`ExtractionRule`, `ItemReader` (+`in_folder`), `ItemSource` ({field, items, answer_part}), splitting/, answer_part/, custom_rules/ with one `RuleGuard`) moved from Memory Stages to `core/language/notes/items/`; custom rules import only the frozen paths `omnia.core.language.notes.items.{splitting,answer_part}` and `notes.text`, and the old plugin paths are refused with a message naming the new one. A config field kind `item_sources` (`ConfigField.rules_folder`), drawn by `itemSourcesControl` on note-type pages, with `item-rule` / `item-preview` note-type ops (`ItemSourceOps`); the rule editor is one kit piece (`omniaItemRule`) shared with Memory Stages' Level 2. Voice Answer: `done_enabled` retitled **Say a word to move on**; `done_items` (scoped only) + `done_word_too` let the learner move on from the back by saying any item of chosen fields; `DoneSetup.with_items` / `move_on_line` is the one source of the back's move-on wording, and `AnswerChecker.said_any` matches loosely.
**Why:** Moving on by voice was limited to one word; the items a field holds were already read by Memory Stages, so the reading became a core seam both features use (ADR-125).
**Files:** `src/omnia/core/language/notes/items/`, `src/omnia/gui/shell/settings/note_types/item_sources.py`, `src/omnia/gui/shell/settings/web/04-item-sources.js`, `src/omnia/gui/shell/kit/web/item-rule.{js,css}`, `src/omnia/plugins/reviewing/voice_answer/listening/answer_side/`, `docs/guidance/voice-answer/`.
**How to verify:** `pytest tests/core/language/notes/items tests/gui/shell/settings/note_types tests/plugins/reviewing/voice_answer -q`; in Anki, open Voice Answer › Note types, pick fields under **Say a word to move on**, then say one of a card's items on its back.
**Notes / rollback:** Items are heard in their guessed language; with "done" also accepted and items not English, the provider detects the language. Late rule-check replies are dropped. Rolling back restores the old plugin import paths, so custom rules written against the new paths stop loading.

## 2026-12-21 — Memory Stages swaps: groups of any kind, one way or both ways, linked pairs

- A swap is a group (`SwapPair`): its pair (`SwapLink`, `both` = ↔) and the pairs linked to it (`with`), swapped together whenever the group is drawn. Stored `{from, to, both, with}` in `front_swaps` / `back_swaps` (the back's list is no longer audio-only; `back_audio_swaps` is read when `back_swaps` is absent).
- No more implied companions: a group stored before `with` (no key) keeps swapping its `<from> (x)` fields at runtime (`implied`), and the settings page writes them out as linked pairs, so saving stores them explicitly. AnkiVocabulary 1.11.0 ships its groups written out.
- `FieldSwap.of_group` builds one mapping (reverse added for ↔); `TemplateRewriter.swap` replaces every pair at once, so A ↔ B exchanges places.
- Any kind may stand in for any other: `kind_differs` warns; `kind_in_markup` blocks when the side uses a replaced field inside an HTML tag or a `<script>` (`TemplateRewriter.markup_fields`). Findings name the row (group or linked pair) they are about.
- Page: the arrow is a toggle (→ / ↔), + links a pair (drawn one level in, findings in its column).

## 2026-12-21 — Copy a note type's / card's settings to another; Say it again: keep practising

**What:** A new pure `ScopeCopy` (`core/components/config/note_types/copying.py`) stores one scope's own settings (a card's over its note type's) as another scope's full copy through `NoteTypeOverrides.with_entry`; a target with its own is replaced only when asked. The shared Note types panel (every feature with per-note-type settings: Voice Answer, Answer Grading, Auto Flip, Audio Speed, Overdue Guard) gains `note-type` `targets` / `copy` ops and a **Copy to…** banner button (view mode, stored scope) with an inline "Replace?" question, Undo in the toast, and a note when a copied field setting names a field the target lacks. Grading Status' order page: `order_copy` (**Copy this order to**). Memory Stages: `copy` (**Copy this setup to…**), the whole setup after the same setup check on the target (a blocking finding writes nothing). Voice Answer: **Keep practising when it is right** (`say_again_practise`): a right try says "Correct" and keeps listening; "done" moves on, misses after it are no tries.
**Why:** Setting up several note types or cards alike meant entering every value again by hand.
**Files:** `src/omnia/core/components/config/note_types/copying.py`, `src/omnia/gui/shell/settings/note_types/ops.py`, `src/omnia/gui/shell/settings/web/06-note-types.js`, `src/omnia/gui/grading/settings/grading_status/page.py`, `src/omnia/gui/reviewing/word_mastery/form.py`, `src/omnia/plugins/reviewing/voice_answer/listening/answer_side/again.py`.
**How to verify:** `pytest tests/core/components/config/note_types/test_copying.py tests/gui/shell/settings/note_types/test_ops.py tests/gui/reviewing/word_mastery tests/gui/grading/settings/grading_status -q`; in Anki, save a note type's settings, press **Copy to…**, pick another, and see its page show the copied values (Undo takes them back).
**Notes / rollback:** New ops and one new Voice Answer key only; stored settings keep their shape, so reverting the commit leaves copies as ordinary per-note-type settings.

## 2026-12-20 — Auto Flip's wait-for-audio tracks a clip actually playing, not just av_player's queue (TODO 44)

- `av_player` pops a clip off its own queue the instant it starts playing, so `anki_compat.audio_still_playing()` (which reads that queue) already reports "nothing queued" while the LAST clip of a side — e.g. the spoken verdict's pause, then the card's own answer audio — is still audibly sounding. Auto Flip's `on_audio_end` reads the queue at the right moment (a clip just truly ended) and was fine; `on_media_idle` (the HTML5-media watcher's report, fired at an unrelated time) was not, and could arm the side — flipping or grading it — one clip early.
- `AudioWait` now tracks a clip's own start/end the same way Voice Answer's `QuestionAudioGate` already does (`on_clip_started`, subscribed to `av_player_will_play`), so every query of `playing()` agrees with what is actually still sounding.
- Regression tests in `tests/plugins/reviewing/auto_flip/test_auto_flip.py` and a new `tests/plugins/reviewing/voice_answer/feedback/verdict/test_verdict_audio_wait.py` (correct/incorrect/no-answer verdicts, autoplay on/off, the "done" listener).

## 2026-12-17 — Sample templates: one Settings block per side, per-clip sound switches, odds tips (AnkiVocabulary 1.8.2–1.8.3, Interview Speaking 1.9.1, Learning Quiz 1.3.1)
- AnkiVocabulary chip draw DECAY 1/2 (was 2/3), REPEAT 0.05 (PR #422).
- Every scripted template side starts with one `CFG` Settings block holding its tunables (DECAY, REPEAT, gaps, delays); new 0.5 s pause word/pattern → definition/example (PR #423).
- word2mean back: Definition / Example 1 / Example 2 are on/off switches like Pattern and ≈/≠ (localStorage, per device); a switched-off clip is skipped even when Memory Stages swaps it in.
- ⓘ odds tip on every weighted rotation (≈/≠ chips; Interview Speaking Run follow-up, now seeded by card + review). A 2000-review replay test confirms the draw matches the formula (word 1 settles near 36 % because REPEAT grows with each showing).
- All template-only: cards keep working without Omnia.

## 2026-12-21 — Answer wordweb by voice (AnkiVocabulary 1.10.0) through a core SpokenAnswers seam; a toggle's children disappear and nest by depth (ADR-124, TODO 51–52)

**What:** A new sample feature, Wordweb by voice (`wordweb_voice`), asks the AnkiVocabulary wordweb front's blanks aloud (≈ "Synonym, starts with S", ≠ "Opposite, starts with O", then the word family's sentence with a beep), hears each one through Voice Answer, moves on at once after a wrong one, and grades the card from the mean of the blanks' spoken scores by Voice Answer's grade bands. The listening is lent through a new core seam, `core/reviewer/spoken_answer` (`SpokenAnswers` ABC, `ExpectedAnswer`, `SpokenOutcome`, service `spoken_answers`), which Voice Answer provides (`listening/lent/`: `LentAnswers`, `LentTurn`, `ClipQueue`); the sample consumes it, imports no plugin, and says "needs Voice Answer switched on" when it is absent. Mutual exclusion: `core/components/services/taken_cards` (`TakenCards`) refuses Voice Answer's Note types / cards for AnkiVocabulary › wordweb while the feature is on, and `SampleFeature.refusal` refuses switching the feature on while Voice Answer answers that card by voice (the pane is redrawn as stored, with the reason). AnkiVocabulary 1.10.0: the wordweb front autoplays the definition, carries `data-omnia-wordweb` and a `window.wwVoice` page contract; a new field Relation (family cloze audio) made by the sample's `user:family-cloze-audio` tool (cloze_audio with the gap as the cloze); 53 bundled prompt clips (Edge TTS, `docs/samples/ankivocabulary/prompts/`). Settings everywhere (TODO 52): `dim_when_off` and greyed child rows are gone, each child row is indented one level deeper than its parent (`markDepths`, `--omnia-depth`), and the sample features' per-note-type entries make every setting a child of the entry's toggle.
**Why:** TODO 51 and 52 (maintainer decisions 21/12): eyes-free wordweb practice without duplicating Voice Answer, and one settings UI rule.
**Files:** `src/omnia/core/reviewer/spoken_answer/`, `src/omnia/core/components/services/taken_cards.py`, `src/omnia/plugins/reviewing/voice_answer/listening/lent/`, `src/omnia/plugins/samples/sample/ankivocabulary/wordweb_voice/`, `src/omnia/plugins/samples/sample/feature.py`, `src/omnia/gui/samples/library/{feature_settings,pane}.py`, `src/omnia/gui/shell/settings/{ops/samples.py,note_types/ops.py,web/05-form.js,web/page.css,web/06-samples.js,web/06-sample-features.js}`, `docs/samples/ankivocabulary/`, `docs/guidance/wordweb-by-voice/`.
**How to verify:** `scripts/dev/run_tests.sh`; in Anki: Voice Answer on with Answer by voice off for AnkiVocabulary › wordweb, Samples → AnkiVocabulary → Answer wordweb by voice on, generate Relation (family cloze audio), review a wordweb card.
**Notes / rollback:** New keys only (`[wordweb_voice] note_types`); the field is added by the sample's Update. Turning the feature off restores Voice Answer's card settings. `ConfigField.dim_when_off` is removed (no field used it).

## 2026-12-21 — Move on by voice after the spoken verdict; Auto Flip "Semi-auto: flip only"; Voice Answer's five sections (ADR-123, TODO 47–49)

**What:** Voice Answer's back moves on by itself after a right answer (`move_on_when_right`) or listens for the answer again after a wrong one until it is right (`say_again_when_wrong`, `say_again_tries`), through one `BackListener` (`listening/answer_side/`, renamed from `listening/done/`) running `Cue`s ("done", `SayAgain`) under a `BackPlan`. Auto Flip gains `semi_auto_flip`. Voice Answer's form is five sentence-case sections with Grading's four sub-groups; a Key phrases field of "None" hides the key-phrase rows on that note type's page. The template's own HTML5 audio waits for the spoken verdict and its pause (the shared media watcher's hold). AnkiVocabulary 1.9.0: mean2word's question no longer shows or reads the Vietnamese meaning.
**Why:** TODO 47, 48, 49 (maintainer-approved answers Q1–Q9); a reported overlap of the verdict and a template's own audio; a sample request.
**Files:** `src/omnia/plugins/reviewing/voice_answer/{__init__.py,config.py,cards/{sections,note_type_fields,score_setup,match_fields}.py,listening/answer_side/**,feedback/verdict/{announcer,clips}.py,reviewer/{bridge,microphone}.py,matching/answer_source.py}`, `src/omnia/plugins/reviewing/auto_flip/{config.py,__init__.py,reviewer/runtime.py,timing/delays.py}`, `src/omnia/core/components/config/{fields,schema}.py`, `src/omnia/core/intelligence/providers/presets.py`, `src/omnia/core/reviewer/{media_watch.py,web/media_watch.js}`, `src/omnia/gui/shell/settings/{form/{fields,panel}.py,form/choices/field.py,form/controls/feature_models.py,note_types/panel.py,web/{05-form.js,page.css}}`, `docs/samples/ankivocabulary/**`, guides EN/VI.
**How to verify:** `scripts/dev/run_tests.sh`; in Anki: Voice Answer → After answering → Move on when it was right / Say it again when it was wrong, answer a card by voice right and wrong; Auto Flip → How cards are flipped → Semi-auto: flip only.
**Notes / rollback:** New keys only (`move_on_when_right`, `say_again_when_wrong`, `say_again_tries`, Auto Flip `mode = semi_auto_flip`, `key_phrases_field = "{none}"`); no migration. Revert the PR to undo.

## 2026-12-20 — Structured ⓘ explanations everywhere, clearer setting titles, the spoken verdict, one result per Pronunciation check level (ADR-121)

**What:** `core/language/i18n/help.Help` builds every setting's explanation as titled sections of bullets (What it is · What it's for · Formula · Example · Details · Watch out; VI Là gì · Để làm gì · Công thức · Ví dụ · Chi tiết · Lưu ý); the shared ⓘ (`info-marker.js`/`.css`) draws them with bold, slightly larger titles in both themes. All ~180 Field descriptions (every plugin, sample feature, Note Maintenance task, Smart Notes tool param) plus the AI settings' field infos, the model rows, the Smart Notes options, the sample roles and Overdue Guard's estimate were converted. Short setting titles were renamed ("Grace" → "Grace period before speed counts", "Slow score" → "Score for a slow answer", …); Voice Answer's Spoken score sits right before Grading. Inline number rows wrap. The Pronunciation check shows only the picked level's result. Voice Answer can say the verdict as the answer shows (`say_verdict`, `verdict_pause_seconds`, `verdict_when_correct`), with bundled clips prepended through `reviewer_will_play_answer_sounds`.
**Why:** TODO 38, 41, 42, 43.
**Files:** `src/omnia/core/language/i18n/help.py`, `src/omnia/gui/shell/kit/web/info-marker.{js,css}`, `src/omnia/gui/shell/settings/web/{05-form.js,page.css}`, every plugin `config.py` and field module, `src/omnia/plugins/reviewing/voice_answer/{cards/spoken_verdict.py,feedback/verdict/**,feedback/fit/{levels,card}.py,feedback/pronunciation.py}`, `src/omnia/gui/reviewing/voice_answer/web/verdict/*.mp3`, `src/omnia/gui/shell/kit/web/pronunciation-panel.{js,css}`, `tests/architecture/test_field_{help,titles}.py`, guides EN/VI.
**How to verify:** `pytest tests/architecture/test_field_help.py tests/architecture/test_field_titles.py tests/plugins/reviewing/voice_answer tests/gui/shell -q`. In Anki: hover any ⓘ in Tools → Omnia; turn on Voice Answer → After answering → Say the verdict when the answer shows, answer a card wrongly by voice and hear the verdict before the answer audio.
**Notes / rollback:** New keys only (`say_verdict`, `verdict_pause_seconds`, `verdict_when_correct`); titles changed, stored keys did not.

## 2026-12-20 — The Assistant's microphone transcribes live: words while speaking, a final pass after (ADR-120, omnia-infer 1.5.0)

**What:** A `StreamingSTTProvider` beside `STTProvider` (`providers/stt/streaming.py`), omnia-infer's `InferStreamingSTT` over `WebSocket /v1/audio/stream` (`providers/infer/streaming/`: transcriber, utterance threads, stream support), `ProviderHub.streaming_stt()`, and a `StreamingDictationPipeline` beside `DictationPipeline` (`listening/pipelines/streaming_dictation/`: take + `LiveCapture`) fed by the live listener's new `on_audio` tap and `speech/audio/downmix.Downmix`. The composer's `ComposerMic` (moved to `gui/shell/assistant/voice/`) takes a live or a whole turn per `LiveTranscription`'s decision; the box shows tentative grey words replaced by the final; Esc ends a live question keeping its words. `[assistant] live_transcription` (default on) is a switch in the Model section; speech pickers mark live models "live in the Assistant". Vendored client and runtime pin at omnia-infer 1.5.0.
**Why:** TODO 40: the learner waited with an empty box until a spoken question was transcribed whole. Voice Answer stays offline.
**Files:** `src/omnia/core/intelligence/providers/{stt/streaming.py,infer/streaming/**,hub/builder.py,endpoints/model_listing.py}`, `src/omnia/core/intelligence/speech/{audio/downmix.py,listening/pipelines/streaming_dictation/**,listening/runtime/turn_listener.py,listening/pipelines/hands_free/listen.py}`, `src/omnia/core/intelligence/assistant/settings.py`, `src/omnia/gui/shell/assistant/{voice/**,page.py,session.py,web/*}`, `src/omnia/core/system/native_runtimes/omnia_infer/spec.py`, `vendor/universal/omnia_infer/**`, guides EN/VI.
**How to verify:** `pytest tests/core/intelligence/speech tests/core/intelligence/providers tests/gui/shell/assistant -q`. In Anki, with Parakeet TDT 0.6B v2 (GPU) installed on the Mac's omnia-infer and picked as the Assistant's speech model: press the microphone, speak; grey words appear, then turn black after the pause.
**Notes / rollback:** New key `[assistant] live_transcription` (raw, default on; no migration). Turning the switch off restores the whole-recording flow; reverting the PR removes the feature.

## 2026-12-19 — Acoustic check: aligned-stretch candidates for a long answer without key phrases (ADR-119)

**What:** The Acoustic check's candidates now come from `CandidateSource`s (`listening/candidate_sources/`: `WholeAnswerSource`, `KeyPhraseSource`, `AlignedStretchSource`), composed by `AcousticCandidates` (public API unchanged). A long answer without key phrases is aligned with the transcript using the matcher's aligner (`PhraseAlignment.pairs`, new). Each run of words heard otherwise (1–4 answer words, ≥ `MIN_LIKENESS`) becomes a candidate spliced in place. Words the learner left out are never inserted. At most `MAX_CANDIDATES` candidates are kept, the likeliest first, under the same ratio rule for By words and By sounds. Fit to the answer shows one meter per stretch.
**Why:** TODO 39: the whole answer, the only candidate before, always lost because it put back the words the learner never said.
**Files:** `src/omnia/plugins/reviewing/voice_answer/listening/candidate_sources/**`, `.../listening/recognition/acoustic/{candidates,acoustic_check,__init__}.py`, `.../matching/strategies/phrase/{phrase_alignment,__init__}.py`, `.../feedback/fit/{targets,scoring}.py`, guides EN/VI.
**How to verify:** `pytest tests/plugins/reviewing/voice_answer -q`. In Anki: a long card with no key phrases, Acoustic check, say it with one word slightly off and one left out.
**Notes / rollback:** No config change. Revert the PR to undo.

## 2026-12-19 — Phoneme acoustic check: a Scoring method picker under one ratio rule; sounds first; one Grading Status line; hesitation row; stricter self-correction (ADR-118, omnia-infer 1.4.0)

**What:** omnia-infer 1.4.0 scores candidates on the wav2vec2 phoneme model (`/v1/audio/score`, CTC forced alignment per phoneme, `heard` + per-row `phonemes`). Omnia pins 1.4.0. A per-note-type **Scoring method** picker [By words | By sounds] sits above its method's Scoring model (Whisper models, or the phoneme model; `ScoreSheet`, `HintAids.sheet`). Both methods share the Acoustic check's ratio rule (the answer replaces what was heard when P(answer)/P(heard) ≥ **Accept when the answer is at least**, now 85% by default; by sounds: "Heard “Pounds.” → “Pounce.” by sounds"), and the graders grade the result as usual. Hint strength's ⓘ and Fit to the answer name the method. The Pronunciation check draws the Sounds section first for a one-word answer. Grading Status keeps every grader's row, drops the answer-side header and the summary lines, and ends with one line: "→ <Ease> by <who decided>: N%". Hesitation is one Grading row with a new long-pause knob, built on chained `inline_with`. The phrase strategy's restart, insertion and cue rules follow TODO 36 (cue positions from the cleaner, a bare "no" cue, a comma restart).
**Why:** TODO 31, 35, 36, 37. The learner's "pounce" was "Pounds" to every Whisper model (15 % by Whisper's score); the phoneme model heard /p aʊ n s/, which scores 3.4× "pounds".
**Files:** `3rdparty/omnia-infer` (v1.4.0), `src/omnia/core/intelligence/providers/infer/hearing/{score_sheet,scorer}.py`, `src/omnia/plugins/reviewing/voice_answer/listening/recognition/{aids,hint,fields}.py`, `.../recognition/acoustic/acoustic_check.py`, `.../cards/scoring_form.py`, `.../feedback/fit/{card,report,scoring,levels}.py`, `.../matching/{tokens/cleaner,strategies/strategy,strategies/phrase/phrase_alignment,checker}.py`, `.../matching/score/{hesitation,options,model,self_correction}.py`, `.../cards/{score_setup,match_fields,sections}.py`, `src/omnia/plugins/grading/settings/grading_status/pill/label.py`, `src/omnia/gui/grading/settings/grading_status/web/pill.js`, `src/omnia/core/intelligence/speech/pronunciation/check/report.py`, `src/omnia/gui/shell/kit/web/pronunciation-panel.js`, `src/omnia/gui/shell/settings/{form/fields.py,web/05-form.js}`, spec + vendored client, guides EN/VI.
**How to verify:** `scripts/dev/run_tests.sh -k "not Real"`. In Anki: Hint strength = Acoustic check, Scoring method = By sounds, Scoring model = wav2vec2-phonemes-large; say "pounce" → "Heard “Pounds.” → “Pounce.” by sounds".
**Notes / rollback:** New keys `scoring_method`, `sounds_scoring_*`, `own_sounds_scoring_*`, `hesitation_long_pause_seconds` (older builds ignore them). Revert the PR; omnia-infer 1.4 is additive.

## 2026-12-19 — Listening: a silent microphone says so, prompt echo guard, headset noise gates, SNR-aware Robust, live meter, listen again (ADR-117)

**What:** (1) A microphone that sends only exact digital silence for `DEAD_INPUT_MS` (now 2.5 s, past a Bluetooth headset's ~1.2 s profile switch) raises `SilentInput(device)`; Voice Answer stops with "<mic> sends no sound to this computer" and a notice with **Use <built-in mic>** (one click, per machine) and **How to fix** (guide), instead of falling back to press-to-stop; **Check level…** under the Microphone picker opens a level check (generic `Field(action_label=…)` → `field-action` op → `Component.field_action`). (2) A prompted transcript that repeats its prompt (6 prompt words in a row, or 60 % in order, the answer's own words left out) is thrown away and the take heard again without the prompt (`PromptEcho`). (3) Exact-zero frames inside a candidate start neither confirm nor drop it (up to `ZERO_GAP_MS`) and never teach the floor; a listen that reaches its start timeout with ≥ 600 ms at the start level and a peak 12 dB over it ends as `TURN_ENDED(LOUD_AT_TIMEOUT)` and is transcribed; Robust judges colour after taking out the room's learnt colour by the frame's SNR (`RoomColour`) and asks a voice to move at most half its height over the floor; the listening chip shows a five-dot level meter and why the answer has not started (`LevelMeter` → `TurnHooks.on_meter` → `MeterChip`). (4) Leading "…"/"...." is stripped by `TranscriptCleaner` (matched and shown). (5) New per-note-type row **When nothing is heard, listen again after** (default 3 s, 0 = Stop, at most 3 tries per card; any key/click, Esc or showing the answer cancels); the old row is now **When still nothing is heard**.
**Why:** TODO 33/34: a Bluetooth headset mic sending only zeros fell back to "Recording…" by itself; Whisper echoed Light's prompt and it was graded; loud speech over a headset's noise gate and a far voice over a fan never started a turn; "…. mat" was matched with the dots; a silent listen needed a press to try again.
**Files:** `src/omnia/core/intelligence/speech/listening/{endpointing.py,noise/floor.py,turn/{detector,events}.py,activity/{activity.py,robust/{room_colour,voice_score}.py},runtime/{turn_listener,meter,input_check}.py,pipelines/hands_free/{listen,rearm}.py}`, `src/omnia/core/intelligence/speech/audio/{devices,live_input}.py`, `src/omnia/core/{plugin.py,components/config/{fields,schema}.py}`, `src/omnia/gui/shell/settings/{dialog.py,ops/config.py,form/{fields,kinds}.py,web/05-form.js,web/page.css}`, `src/omnia/gui/reviewing/voice_answer/{silent_notice,level_check}.py`, `src/omnia/plugins/reviewing/voice_answer/{__init__.py,config.py,listening/{hands_free,input_fields,spoken_typing}.py,listening/recognition/{echo,hint}.py,panel/meter_chip.py,cards/after_transcribing.py}`, `docs/guidance/voice-answer/README{,.vi}.md`.
**How to verify:** `pytest tests/core/intelligence/speech tests/plugins/reviewing/voice_answer tests/gui -q`; in Anki: Auto mode, pick a headset mic held by a phone → the notice; Voice Answer → Microphone → **Check level…**; say nothing on a card → *Nothing heard*, listens again after 3 s.
**Notes / rollback:** New key `listen_again_seconds` only (an older build ignores it). Defaults change for Auto mode: an empty listen now listens again up to 3 times before the empty answer. Revert the PR to undo.

## 2026-12-19 — Voice Answer: Hint strength Lead-in (ADR-116)

**What:** A sixth Hint strength level, **Lead-in**, between Light and Sound-alikes: the prompt is an example sentence from the card's **Lead-in fields** (child row; blank = Example / Example N / Sentence / Context by name, Prompt / Question for a sentence answer) cut right before the answer's first occurrence (word forms, case-insensitive, HTML stripped), no "…". No sentence holding the answer → heard as Light, and the result says why. It appears in Fit to the answer's picker (red line when no Lead-in field has text), the Hint strength ⓘ and the "Which models?" table; the < 15 % retry-without-prompt applies.
**Why:** TODO 32: whisper-large-v3 heard a learner's "pounce" as "Pounds" at every level and as "pounce." after "The cat was hiding in the bushes, ready to".
**Files:** `src/omnia/plugins/reviewing/voice_answer/listening/recognition/{lead_in/,strength.py,hint.py,fields.py,light/masking.py}`, `src/omnia/plugins/reviewing/voice_answer/{config.py,listening/card_reader.py}`, `docs/guidance/voice-answer/{README,pronunciation-check}{,.vi}.md`.
**How to verify:** `pytest tests/plugins/reviewing/voice_answer tests/gui -q`; in Anki: a vocabulary note type → Hint strength Lead-in, answer a card by voice, open 🗣 and pick Lead-in under Fit to the answer.
**Notes / rollback:** New key only, no migration (an older build reads `lead_in` as Full). Revert the PR to undo.

## 2026-12-19 — The card's own speech model everywhere: greyed Hint strength levels, Conversation View practice, Re-check with (ADR-115 follow-up)

**What:** A note type's or card's own speech model now also greys Hint strength's levels on its own page (`Component.scope_schema(repo, values)`, a new hook whose default is `config_schema`; Voice Answer judges `HintAvailability` against the scope's `speech_choice()`), hears Conversation View's spoken practice (`SpokenPractice.of(pin=…)`: the card on screen's `speech_pin`), and is where **Re-check with** starts before any pick (`RecheckChoice.stored(heard_with=…)`). Step-through's parts were already heard by it (they are the controller's takes); a test now pins that. Guide: cloud models "send the prompt, but cannot tell whether the model reads it".
**Why:** TODO 25: ADR-115's listed gaps (greyed levels and lent practice read the shared model; the re-check started on the shared model although the card's own had heard the take).
**Files:** `src/omnia/core/plugin.py`, `src/omnia/gui/shell/settings/note_types/ops.py`, `src/omnia/plugins/reviewing/voice_answer/{__init__.py,listening/recognition/strength.py,feedback/{practice,pronunciation,recheck_choice,recheck_picker}.py,feedback/fit/card.py}`, `docs/guidance/voice-answer/{README,pronunciation-check}{,.vi}.md`.
**How to verify:** `pytest tests/core/test_plugin.py tests/gui/shell/settings/note_types tests/plugins/reviewing/voice_answer -q`; in Anki: give a note type Parakeet as its Speech model, open its page: Light/Sound-alikes/Full greyed; answer one of its cards by voice and open 🗣: Re-check with shows that model.
**Notes / rollback:** No stored keys change. Revert the PR to undo.

## 2026-12-19 — Models per note type; Pronunciation check: Re-run on this audio, Fit to the answer's level picker (ADR-115)

**What:** A note type or card may pick its own **Speech model** and **Scoring model** (Voice Answer): stand-in rows (`ConfigField.stands_in_for`) drawn on its page in place of the shared rows, blank = "Same as every note type — …", stored with provider and mode; the question's take, "done" and the Pronunciation check are heard by the card's speech model and the Acoustic check / Fit to the answer weigh with its Scoring model. The Pronunciation check gains **↺ Re-run on this audio** (between Hear the answer and Try again) and, in Fit to the answer, a segmented **Hint strength** picker [Off · Acoustic check · Light · Sound-alikes · Full] that hears the same take at each level from the note type's current settings, a red line naming what a level lacks (`RecognitionHint.missing`), and a warning with **Which models? →** (also on Hint strength's ⓘ, `ConfigField.guide_label`) to the new guide section listing which models read a prompt and score. Guide: Words vs Sounds explained (word transcript vs wav2vec2 phoneme CTC on omnia-infer, never hinted).
**Why:** TODO 24 (a–e): easy and hard note types need different models; the check could not re-run a take or try another hint level on it, and nothing said which models hints and scoring need.
**Files:** `src/omnia/core/components/config/{fields,schema}.py`, `src/omnia/gui/shell/settings/{form/panel.py,form/fields.py,note_types/panel.py,note_types/ops.py}`, `src/omnia/plugins/reviewing/voice_answer/{config.py,__init__.py,listening/card_reader.py,listening/controller.py,listening/done/listener.py,listening/recognition/}`, `src/omnia/plugins/reviewing/voice_answer/feedback/{pronunciation.py,fit/levels.py,fit/card.py,fit/retake.py}`, `src/omnia/gui/shell/kit/web/pronunciation-panel.{js,css}`, `docs/guidance/voice-answer/`, `tests/architecture/test_per_note_type_fields.py`.
**How to verify:** `pytest tests/plugins/reviewing/voice_answer tests/gui tests/architecture -q`; in Anki: Voice Answer → Note types / cards → a note type → Customise: Speech model / Scoring model read "Same as every note type — …"; answer a card by voice, open 🗣, pick another level under Fit to the answer, press ↺ Re-run on this audio.
**Notes / rollback:** No migration: existing scopes get blank own models (follow the shared choice). Different models per note type can make omnia-infer swap models. Revert the PR to undo.

## 2026-12-19 — Step-through: long interview answers asked and graded part by part (ADR-114; Interview Speaking 1.13.0, Interview Prep 1.3.0)

**What:** New sample feature `step_through` (Interview Speaking): an answer with Parts (or an Answer over 40 words) is asked one part at a time on the Ask front, each part in Memory Stages' current form (choice among the same part of other notes, cue, box, or said), revealed with its score (✓ ◐ ✗) and its own clip, then the card's score weighted by words (`① 100% · ② 80% → 90% · Good`) graded through the ease pipeline; the back shows the answer part by part with marks, key phrases said/missed, What you said, follow-ups linking 💬, Source. New field **Parts audio** + Smart Notes TTS **One clip per item (split by ||)**; Order tiles drop pure sequence connectors; Shadow part by part; Conversation View numbers a note's parts ①②③; optional Remember weak parts; glass/motion polish of the template; the Pronunciation check's "Listen to" never wraps.
**Why:** TODO 22/22b: a four-point answer could only be picked, cued and graded as one block.
**Files:** `src/omnia/plugins/samples/sample/interview_speaking/step_through/`, `src/omnia/core/reviewer/answer_events.py` (QuestionAskers), `src/omnia/core/system/anki_compat/reviewer.py` (Enter chain), `src/omnia/core/reviewer/voice_input/{expectation,seam}.py` (until words, again, latency), `src/omnia/plugins/reviewing/word_mastery/stages/forms/decision.py`, `src/omnia/plugins/reviewing/voice_answer/{__init__.py,feedback/practice.py,listening/}`, `src/omnia/plugins/intelligence/smart_notes/{config.py,engine/,generation/batch/materializer.py}`, `src/omnia/gui/intelligence/smart_notes/`, `docs/samples/interview-speaking/`, `docs/guidance/step-through/`.
**How to verify:** `pytest tests/plugins/samples tests/core/reviewer tests/plugins/reviewing -q`; `python -m scripts.dev.guide_shots --guides step-through samples/interview-speaking`; in Anki update Interview Prep, generate Parts audio with Smart Notes, review an Ask card with Parts.
**Notes / rollback:** Parts audio of existing notes is generated later with Smart Notes. Turning the feature off for the note type restores whole-answer asking. Revert the PR to undo.

## 2026-12-19 — Pronunciation check redesign on the settings kit, Fit to the answer, ↻ Try again

**What:** The reviewer's Pronunciation check panel is drawn with the settings kit (the tokens of `tokens.css`, now also set on the reviewer's side panel through `assets.scoped_tokens`): header → one action bar (▶ Replay mine · 🔊 Hear the answer · ↻ Try again, then Listen to [Words | Sounds] as a segmented control) → one result card per hearing (model · confidence · length; what was heard as text with doubt marks tight to the letters and a tooltip above the word; the answer word by word in an aligned chip grid with how sure the model was; a ✓ / ✗ status pill) → What it means → a folded "Re-check with" (two-column grid of full-width selects with ellipsis + tooltips, the hint as a switch) → each re-check's result as the same card, newest first (`CheckState.earlier`/`rechecked()`). New **Fit to the answer** on every card (`feedback/fit/`): the take weighed by Voice Answer's Scoring model (`POST /v1/audio/score`, the Acoustic check's candidates), P(answer) ÷ P(heard) banded ≥ 80 % Sounds right / 50–80 % Close / < 50 % Sounds like something else, naming the competitor, one meter per key phrase of a long answer, the differing letters marked and in Sounds mode the first sound heard otherwise; one hint line when no Scoring model is chosen. **↻ Try again** records a new take inside the panel (Voice Answer's microphone, press again or the record key to stop); it is heard and weighed like the first, the grade untouched.
**Why:** TODO 19: the panel's rhythm, label sizes, oversized ⓘ, covering tooltip and cramped re-check row; and the learner's question "did I say it right?" needed the acoustic evidence in the panel, with the listen → say → see loop on one row.
**Files:** `src/omnia/gui/shell/kit/web/{pronunciation-panel.js,pronunciation-panel.css,speech-words.js,speech-words.css}`, `src/omnia/gui/shell/kit/assets.py`, `src/omnia/gui/reviewing/voice_answer/web/{pronunciation.js,pronunciation.css}`, `src/omnia/core/intelligence/speech/pronunciation/{check/report.py,payload.py}`, `src/omnia/plugins/reviewing/voice_answer/{__init__.py,feedback/pronunciation.py,feedback/fit/,listening/recognition/acoustic/candidates.py,panel/pronunciation_view.py}`, `scripts/dev/guide_shots/` (canned Scoring model, `fit` and `retake` steps), `docs/guidance/voice-answer/{pronunciation-check,README}{,.vi}.md` + pictures.
**How to verify:** `pytest tests/plugins/reviewing/voice_answer tests/gui/shell/kit tests/core/intelligence/speech -q`; `python -m scripts.dev.guide_shots --guides voice-answer`; in Anki pick a Scoring model, answer a card by voice, open 🗣, read Fit to the answer, press ↻ Try again.
**Notes / rollback:** Diagnostic only, as before. `AcousticCandidates` now exposes `Candidate`, `rated()`, `says()` and `long` for the fit (the Acoustic check's verdicts are unchanged). Revert the PR to undo.

## 2026-12-18 — Voice Answer: Hint strength (Off | Acoustic check | Light | Sound-alikes | Full) (ADR-113)

**What:** "Bias recognition toward the expected answer" becomes **Hint strength**, five levels by increasing hint, one per listen, each a `RecognitionHint` subpackage under `listening/recognition/`. Light sends the card's Context fields with the answer masked; Sound-alikes the one-word answer among omnia-infer's neighbours; Full the answer as written; the Acoustic check sends no prompt and then scores what was heard against the answer with a Scoring model (omnia-infer 1.3 `POST /v1/audio/score`), accepting the answer at **Accept when the answer is at least** (50 %), marked "accepted by acoustic check" in the result, the 🎤's line and the Pronunciation check. New core pieces: model kind `score` (picker lists only models that score), `ProviderHub.transcript_scorer()` / `sound_alikes()`, `providers/infer/hearing/` (`InferScorer`, `InferSoundAlikes`), `Field(segmented=True)`. omnia-infer pinned at v1.3.0.
**Why:** TODO 20: a word said alone is heard as a commoner word ("pounce" → "Pounds."), and the only remedy, the full hint, leans toward the answer even when it was said wrong.
**Files:** `src/omnia/plugins/reviewing/voice_answer/{config.py,__init__.py,listening/{card_reader.py,controller.py,voice_result.py,recognition/,done/},feedback/pronunciation.py}`, `src/omnia/core/intelligence/providers/{infer/hearing/,hub/builder.py,endpoints/model_listing.py,hub/views/model_list_request.py}`, `src/omnia/core/components/config/{fields.py,schema.py}`, `src/omnia/gui/shell/{settings/form/kinds.py,settings/form/choices/model.py,settings/web/page.css,kit/web/pronunciation-panel.js}`, `src/omnia/core/system/native_runtimes/omnia_infer/{spec.py,report/capabilities.py}`, `vendor/universal/omnia_infer/`, `docs/guidance/voice-answer/README{,.vi}.md`.
**How to verify:** `pytest tests/plugins/reviewing/voice_answer tests/core/intelligence/providers -q`; in Anki, Voice Answer → Hint strength → Acoustic check → pick a Whisper Scoring model, answer a one-word card, read the result line.
**Notes / rollback:** `bias_recognition` is read once (on → Full, off → Off) and stays an off-form key. The Scoring model is global (ADR-090). Guide screenshots of the new rows are not taken yet. Revert the PR to undo.

## 2026-12-18 — Voice Answer: compound words, noise handling per note type, segmented-tab children (PR #441)
- Matching pairs a span of 1–3 heard words with a span of 1–3 answer words, scored on the joined text (spaces, hyphens and apostrophes ignored) with the usual phonetic scorer: "lobsterpot" ⇄ "lobster pot", "pom-pom" ⇄ "pom pom"; a span never beats an exact one-to-one alignment; typed grading ignores space/hyphen differences.
- Noise handling moved from per machine to per note type (ADR-109 follow-up); the Microphone stays per machine.
- Every row of a segmented control's tab is drawn as its child (Voice Answer Mode › On the answer, Memory Stages levels).

## 2026-12-18 — Ease pipeline: penalties and rewards per grader; Memory Stages Level 2 reward (ADR-112)

**What:** Features declare `Adjustment`s (a `HelpPenalty` or a `DifficultyReward`, limited to some `GradeSource`s) for the showing on screen; each grader passes its own score through `EasePipeline.adjust(card, source, score)` (`s'' = R + (1 − R)(1 − P)·s`) and grades the result by its own bands. Memory Stages declares the cue penalty (typed, spoken), the spoken-at-choice penalty (spoken only) and the new **Level 2 reward** (50 %, every source); its "A miss here grades as" setting and `miss_rule` are gone. Grading Status lists each grader's adjustments before its final score. `fold.py` and `status.py` became packages.
**Why:** TODO 9j: one general penalty + reward mechanism for every grader instead of a help number each grader multiplied in, and a Level-2 miss rule that overrode the button.
**Files:** `src/omnia/core/reviewer/ease_pipeline/{seam.py,adjustments/,fold/,status/}`, `src/omnia/plugins/grading/answer_grading/{__init__.py,scoring/choice.py,staging/grades.py}`, `src/omnia/plugins/reviewing/voice_answer/{__init__.py,matching/grading.py,matching/score/}`, `src/omnia/plugins/reviewing/word_mastery/{__init__.py,config.py,overlay/rounds.py,stages/levels/level_two/}`, `src/omnia/plugins/grading/settings/grading_status/pill/label.py`, `src/omnia/gui/reviewing/word_mastery/{fields.py,form.py,help/,level_two/edit.py,web/04-level-two.js}`, `docs/guidance/{answer-grading,voice-answer,grading-status,memory-stages,glossary}`.
**How to verify:** `pytest tests -m "not live_endpoint" -q`; `pytest tests/core/reviewer/ease_pipeline -q` (formula properties, source filtering, the worked examples).
**Notes / rollback:** A stored `miss_grade` is ignored; no migration. Guide screenshots showing the old "Help deduction" line need a reshoot. Revert the PR to undo.

## 2026-12-18 — Conversation View v2, Organise per topic, Memory Stages template sections (ADR-111)

**What:** Conversation View reads a conversation through `ConversationSource` (thread notes by tag, or one note's FollowUps), shows the full transcript with each step's status dot, R, Study Path lock and reason, and topic chips (opening the Interview Prep pane on the topic), and practises the whole conversation aloud through Voice Answer's published `SpokenPractice` (missed key phrases and slow starts summed up; nothing graded). Mock cards show the scenario, a rubric to tick and the pushbacks. Study Path's Organise decks puts practice in `2 Interview::<topic sub-deck>` (multi-topic: `99 Cross-topic`). Memory Stages' template panel is Answer (per-level form ticks) / Swaps (Swap when, linked to Type by default) / Advanced; the Level-2 choice-miss switch is gone; an id-like answer field is warned about.
**Why:** TODO 9h and 9a: practise interview conversations as an interviewer runs them, and keep Interview decks beside their lessons.
**Files:** `src/omnia/plugins/samples/sample/interview_speaking/conversation_view/{sources,transcript,reviewer}`, `src/omnia/gui/samples/sample/interview_speaking/conversation_view/web/thread.{js,css}`, `src/omnia/plugins/reviewing/voice_answer/feedback/practice.py`, `src/omnia/plugins/samples/sample/interview_prep/study_path/{decks/subdecks.py,decks/organiser.py,report/notes.py,service.py}`, `src/omnia/plugins/reviewing/word_mastery/stages/{template_spec.py,plan.py,setup_checks.py,levels/level_two}`, `src/omnia/gui/reviewing/word_mastery/{web/0*.js,level_two/edit.py,note_type_edit.py}`, `src/omnia/__init__.py` (settings window service), `docs/guidance/{thread-view,memory-stages,study-path}`.
**How to verify:** `pytest tests -m "not live_endpoint" -q`; `python -m scripts.dev.guide_shots --guides thread-view memory-stages`.
**Notes / rollback:** Interview Speaking 1.12.0, Interview Prep 1.2.0. No stored key renamed; `choice_miss_to_level_one` is ignored when read. Revert the PR to undo.

## 2026-12-18 — Memory Stages: form ticks, Level 2 answers, settings redesign; interface modules named by concept (ADR-110)

**What:** Each card template ticks the forms it may be asked in (fallback: next harder ticked form, else nearest easier; none = the template as written). A strong card (S ≥ 30 d, R ≥ 90 % by default) reaches Level 2: one of the note's labelled answers (targets: field, Items and Answer part read Auto / Regex / Python, Sound field, TTS fallback), each with its own ladder in the card's custom data (`omwv`); a Level-2 miss is graded Hard by default through an ease rule. Settings page: folding `Title ›` groups, `[Level 1 | Level 2]` per template, Forms ticks with inline options, Card order in Unlocking, targets with a checked custom-rule editor and a live preview. The 17 `contract.py` modules are renamed for their concept; architecture tests find interfaces by their ABC.
**Why:** Let the learner switch forms off and practise a note's other answers (synonyms, antonyms) once its own answer is known (TODO 9g).
**Files:** `src/omnia/plugins/reviewing/word_mastery/{stages/forms,stages/levels,stages/plan.py,extraction,overlay/{rounds,pools}.py,rendering}`, `src/omnia/gui/reviewing/word_mastery/{level_two,web/0*.js,form.py,note_type_edit.py,page.py,help}`, `src/omnia/core/reviewer/answer_events.py` (`AcceptedAnswers`), `src/omnia/core/system/user_code/`, `src/omnia/core/system/anki_compat/reviewer.py` (`stage_answer_custom_data`), Voice Answer `listening/{controller,card_reader}.py`, `tests/architecture/interfaces.py`, `docs/guidance/memory-stages/*`.
**How to verify:** `pytest tests -m "not live_endpoint" -q`; `python -m scripts.dev.guide_shots --guides memory-stages --themes light` (shots 15–17 show Level 2).
**Notes / rollback:** No stored key renamed; a setup without the new keys asks exactly as before (checked on a live setup copy). Revert the PR to undo; ladders left in cards' custom data are ignored by older builds.

## 2026-12-18 — Every implementation of an interface is its own subpackage (R17, ADR-109 rule applied everywhere)

**What:** The listening package's shape (ADR-109) applied to every package with an abstract class and flat implementations: the package holds only `contract.py`, `registry.py` and shared modules; each implementation is `<impl>/` with an `__init__` exporting the class. Moved: TTS `edge/ google_cloud/ google_translate/ openai_compatible/` (beside `tts/contract.py`; `tts/vendors/` dropped), STT `openai_compatible/`, pronunciation `modes/{sounds,words}/`, answering `{agentic,one_call}/`, retrieval `lexical/` (+ `bm25`), transport `{stdlib,throttled}/`, config storage `loader.py` split into `contract`, `toml_io`, `backends`, `files/`, `collection/`, matching `strategies/{exact,phrase,tolerant,word}/`, note maintenance one subpackage per task, Smart Notes batching `contract` + `solo/` + `chunked/` + `wave_dispatch`, and `toolbox/{ai,contributed}/`. `base.py` contracts renamed `contract.py` (llm, tts, stt, native runtimes, assistant tools, maintenance tasks, samples), except ADR-039's frozen `engine/tools/base.py`.
**Why:** One rule for the whole tree (TODO 9f): a new implementation is one subpackage and a registration, and shared code never sits beside per-item code.
**Files:** the packages above under `src/omnia/`, their mirrored tests, `tests/architecture/test_implementations.py` (new R17), `tests/architecture/test_package_shape.py` (the `vendors` depth exception removed: ADR-109's contract allowance covers it), `.claude/CONVENTIONS.md`, `.claude/RECIPES.md`.
**How to verify:** `pytest tests -m "not live_endpoint" -q`; `pytest tests/architecture/test_implementations.py -q` (run against the old tree it lists the 19 classes this PR moved).
**Notes / rollback:** No behaviour change: persisted ids, config keys, provider registry names, pycmd namespaces and the ADR-039 user-tool paths (`toolbox.ai` is now a package at the same path) are untouched. Revert the PR to undo.

## 2026-12-18 — Listening pipeline: stages + implementation subpackages; noise handling; microphone (ADR-109)

**What:** `core/intelligence/speech/listening/` is now `endpointing.py` + `features/` (frames, levels, spectrum) + `noise/` (`NoiseFloorTracker`) + `activity/` (`VoiceActivity`; `standard/` `EnergyGate`, `robust/` `VoiceScore`, `neural/` `ModelGate`) + `turn/` (`TurnDetector`) + `pipelines/` (`HandsFreePipeline` + `Rearm`, `DictationPipeline` was `SpokenTurn`) + `runtime/` (`TurnListener`). Voice Answer gains **Microphone** (dropdown, system default) and **Noise handling** `[ Standard | Robust | Neural ]` (Voice strictness; voice-activity model + Speech threshold, Neural greyed until omnia-infer serves a VAD), all per machine via `Field(per_machine=True)` → `machine.toml`.
**Why:** A constant fan or hiss kept hands-free listens open until the maximum; a Bluetooth headset switched to call mode on the default microphone; three surfaces repeated the same listen-and-watch code.
**Files:** `src/omnia/core/intelligence/speech/listening/**`, `src/omnia/core/intelligence/speech/audio/{devices,live_input,recorder}.py`, `src/omnia/core/components/config/{fields,schema}.py`, `src/omnia/core/components/config/repository/facade.py`, `src/omnia/gui/shell/settings/{form/fields.py,form/kinds.py,web/03-controls.js,web/page.css}`, `src/omnia/gui/shell/sync/{sharing/export,pull/apply}.py`, `src/omnia/plugins/reviewing/voice_answer/{__init__,config}.py`, `src/omnia/plugins/reviewing/voice_answer/listening/{machine_fields,hands_free}.py`, `.../listening/done/listener.py` (`done/idle.py` removed), `tests/architecture/test_package_shape.py`, `docs/guidance/voice-answer/README*.md`.
**How to verify:** `pytest tests -m "not live_endpoint" -q`; `pytest tests/core/intelligence/speech/listening/turn -q` (speech then hiss/hum: Robust ends on time, Standard stays open).
**Notes / rollback:** Defaults are byte-for-byte the old detector. New keys only (ADR-010). Revert the PR to undo.

## 2026-12-18 — Samples split into library/ and sample/<name>/ (ADR-108)

**What:** `plugins/samples/sample_library/` became `plugins/samples/library/` (catalog, install, publishing: the generic Sample Library) and `plugins/samples/sample/` (the shared sample-feature base/registry/scope/declarations/host) with one subpackage per sample that has Python: `interview_prep/study_path/` (feature + engine) and `interview_speaking/{conversation_view,merge}/`. Thread View is Conversation View in code. `gui/samples/` and the tests mirror it.
**Why:** The maintainer's hierarchy rule: shared modules above per-item subpackages, never mixed at one level.
**Files:** `src/omnia/plugins/samples/{library,sample}/`, `src/omnia/gui/samples/{library,sample}/`, `tests/plugins/samples/`, `tests/gui/samples/`, `tests/architecture/{test_package_shape,test_names,test_gui_tree,test_layering}.py`.
**How to verify:** `pytest tests -m "not live_endpoint" -q`.
**Notes / rollback:** No persisted id changed (`sample_library`, `thread_view`, `study_path`, `sample_library.guides`). Pure move: revert the PR.

## 2026-12-18 — Interview Speaking audio rows (1.11.0, Interview Prep 1.1.0); Organise decks finds decks by name or cards

**What:** Interview Speaking ships `smart_notes.json`: tts rows Prompt audio ← `{{Prompt}}` and Answer audio ← `{{Answer}}` (language `en`, provider/voice blank = the learner's speech provider, `[sound:]` tags because the templates rely on Anki's `.replay-button`, not an `<audio>` player). Study Path's Organise decks maps topic segments to groups with `decks/topic_map.TopicDeckMap` (name via `decks/likeness.NameLikeness`: words, word starts, short forms, initials; plus the overlap of the topic's cards with the group's), one group per segment best first, name breaks ties, equal ties ambiguous. `DeckLayout.groups_for_topic`/`matched` removed.
**Why:** The speaking sample's audio fields could not be generated, so no note got a Shadow card; Organise decks only matched equal slugs, so short tags (`classic-ds`) never found decks named in full, and a renamed deck lost its topic.
**Files:** `docs/samples/interview-speaking/{smart_notes.json,sample.md}`, `docs/samples/interview-prep/sample.md`, `src/omnia/plugins/samples/sample_library/study_path/decks/{likeness,topic_map,organiser,layout}.py`.
**How to verify:** `pytest tests/plugins/samples/sample_library/test_interview_audio_rows.py tests/plugins/samples/sample_library/study_path/decks -q`.
**Notes / rollback:** No setup or stored config: the map is recomputed on every dry run. A tag no deck name spells, with its cards not mostly in one deck, still falls back to the card's own group.

## 2026-12-18 — Interview Prep pane: deck pickers, two genuinely different map views, the topic flow, member roles

**What:** A deck setting is never free text: a new `subdeck` field kind and the kit's deck picker (`gui/shell/kit/web/deck-picker.js`, `DeckCreator`) with **Add deck…**, used by every deck setting (Study Path's tracks and stage decks, each clipper's save deck); `tests/architecture/test_deck_settings.py` fails on a deck-named text field. The Study path map's **Decks** view is now where to study (due / new / locked per stage deck and group) and **Topics** what you know (status, decks, what opens next, and the picked topic's dependency flow + worked "learn this → unlocks that", `report/flow.py`), drawn with the kit's `OmniaFlowView` (`flow-graph.js`, whose `omniaFlow` geometry Smart Notes' field graph now uses too). The bundle pane puts its status first and lists members as role ⓘ: note type (`member_roles` in the manifest); its Study Path form shows one switch per member and no "For every note type" scope. Every sample feature setting row has an ⓘ with an example (tested). The Interview Prep guide gains "Your learning journey" (diagram, timeline, how many cards at once).
**Why:** Typed deck names failed silently; the two map tabs showed the same tree; the pane buried its status under the map and its settings under a scope that does not apply to a fixed bundle.
**Files:** `gui/shell/kit/{deck_creator.py,web/deck-picker.*,web/flow-graph.*}`, `gui/shell/settings/{form/kinds.py,form/fields.py,form/choices/collection.py,web/03-controls.js,web/06-samples.js}`, `gui/samples/sample_library/{pane.py,feature_settings.py}`, `plugins/samples/sample_library/study_path/report/{flow.py,lanes.py,builder.py}`, `gui/samples/study_path/web/*`, `docs/samples/interview-prep/*`.
**How to verify:** `pytest tests/architecture/test_deck_settings.py tests/gui/shell/kit tests/gui/samples tests/plugins/samples -q`; in Anki open Samples → Interview Prep: status on top, the map's Decks vs Topics, a stage deck picked from a dropdown.
**Notes / rollback:** `card_roles`/roles stay fixed by the manifest on the bundle pane; a member's own pane keeps the full per-note-type form. A sub-deck's Add deck… only keeps the name (Organise decks makes it per section).

## 2026-12-17 — Interview Prep bundle, Study Path as its sample feature, the card holds seam, the Mock card (ADR-107)

**What:** (1) Bundle samples: a manifest's `members` makes a sample that installs others; Interview Prep 1.0.0 bundles Learning Quiz and Interview Speaking. One Install / Update (a chain of collection ops, one backup, one conflicts dialog), an aggregated status, adoption of members installed alone on the first Update; members show "part of Interview Prep" and no buttons. (2) Study Path, an ADR-040 sample feature declared by the bundle per member (learn / practice / Mock → mock): practice opens once its topics are learned, the Mock once practiced, with daily caps; topic tags and deck groups at ANY depth (`topic::<track>::<section>::<technique>`, `Interview::NN Track::NN Section::{1 Learn, 2 Interview, 3 Mock}` + `9 Track Mock`); a group is through only when every child is. Locks are custom-data marks (`omsp`), released only when the feature is off everywhere (`SampleFeature.idle`). (3) `CardHolds` (core services): owners declare their suspend mark; Memory Stages respects others'. (4) The sample pane's embedded-frame slot; the Study path map (today strip, next unlock, nested Decks view, Topics tree, drawers, Organise decks with a fingerprint-checked dry run). (5) Interview Speaking 1.10.0: the Mock card (`MockCard`: countdown, rubric, one seeded follow-up).
**Why:** Study the course in order: lessons, then practice, then a timed mock, without hand-suspending cards.
**Files:** `src/omnia/core/components/services/card_holds.py`, `core/system/anki_compat/collection.py` (`move_cards_to_decks`), `plugins/reviewing/word_mastery/relations/{sweep,sweeper}.py`, `plugins/samples/sample_library/{catalog,install,features}/…`, `plugins/samples/sample_library/study_path/{topics,rules,sweep,report,decks}/`, `plugins/samples/sample_library/features/study_path/`, `gui/samples/study_path/` (+ `web/`), `gui/samples/sample_library/{pane,actions}.py`, `gui/shell/settings/{page,ops,web}/…`, `docs/samples/{interview-prep,interview-speaking}/`, `docs/guidance/study-path/`, `config/features.example.toml`; tests mirror each.
**How to verify:** `pytest tests/plugins/samples tests/gui/samples tests/core/components/services tests/plugins/reviewing/word_mastery -q`; in Anki, Samples → Interview Prep → Install (or Update when both members are installed): the map shows under the header; tag notes `topic::…` and watch practice open as lessons become secure.
**Notes / rollback:** New config keys only (ADR-010). Switching Study Path off on every note type unsuspends what it held. Deferred: guide screenshots for Interview Prep and Study Path, strict per-topic order, a reviewer hint on lesson cards.

## 2026-12-17 — Voice Answer: say "done" on the answer side to move on (ADR-106)

**What:** On the back of a card whose **Say “done” to move on** is on (`done_enabled`, scoped per note type → card), Voice Answer listens for the word "done" and answers the card as Enter / Space does (`ReviewerBridge.answer_default` → `anki_compat.reviewer_default_ease`, Good, through the ease pipeline; a measured spoken grade still replaces it by the Grading order). Never graded, no `VoiceResult`, not kept for the Pronunciation check. Auto starts after all of the back's audio (the side audio gate now also takes `reviewer_will_play_answer_sounds`, and the media watcher is injected on the answer side) + `done_listen_after_seconds`; Manual on the first press of the 🎤 / record shortcut on the back. It keeps listening until "done" (miss → tooltip + listen again; silence → quiet re-arm; internal 3 s take cap and 10 s re-arm window), and stops only on "done", an answer (key / Auto Flip), a card or side change, switched off, or `done_idle_minutes` (5) of no speech. The Pronunciation check's open panel pauses it (`PronunciationCheck(on_panel=…)`); closing resumes it. Settings: the Mode row carries a view switch **On the question | On the answer** — a new generic form-kit feature: `Views` on the lead field and `view="<lead>=<view>"` on rows (`ConfigField.views/view`, `field_payloads` → `views` / `view` + `viewValue`, 05-form.js `linkViews`, `data-view-off` / `data-view-away` in page.css); nothing stored. The gate takes several subscribers (the question's controller and the "done" listener share one recorder, one turn listener and one 🎤).
**Why:** Hands-free review still needed Enter on every back.
**Files:** `src/omnia/plugins/reviewing/voice_answer/listening/done/{__init__,fields,idle,listener,setup,word}.py` (new), `voice_answer/{__init__,config}.py`, `voice_answer/listening/{__init__,audio_gate}.py`, `voice_answer/feedback/pronunciation.py`, `voice_answer/reviewer/bridge.py`, `src/omnia/core/system/anki_compat/{__init__,reviewer}.py`, `src/omnia/core/components/config/{__init__,fields,schema}.py`, `src/omnia/gui/shell/settings/{form/fields.py,web/05-form.js,web/page.css}`, the Voice Answer guide (EN/VI), tests under `tests/plugins/reviewing/voice_answer/` (`listening/done/`, `test_hands_free_review.py`, `test_voice_plugin.py`, `test_config.py`), `tests/gui/shell/settings/{test_panel_script.py,form/test_fields.py}`.
**How to verify:** `pytest tests/plugins/reviewing/voice_answer tests/gui/shell/settings -q`; in Anki, Voice Answer → Mode → **On the answer** → turn on **Say “done” to move on**; review a card, show its back, wait for its audio, say "done": the card is answered Good (or its measured grade).
**Notes / rollback:** New keys only (ADR-010): an older build ignores them. Off by default. Remove by turning the switch off; the code is isolated in `listening/done/` plus the plugin wiring.

## 2026-12-17 — Voice Answer settings polish: field settings only per scope, stem under Word match, no "grades these cards", no by_card map

**What:** `Field(..., scoped_only=True)` (`ConfigField.scoped_only`): a per-note-type setting with no feature-wide value. `NoteTypeSettings` never reads its section value (the base holds the field default); the feature's own page draws it as a `scope_note` row ("Pick a note type / card under Note types / cards to choose its fields"), saving nothing; only the Note types / cards editor (`panel_payload(for_scope=True)`) offers the note type's own fields. Voice Answer's Model answer fields and Key phrases field are scoped-only, both blank by default: blank = the existing auto-detect (cloze hidden text, else the first field the back shows that the front doesn't; key phrases: a field named like "KeyPhrases", else none); the `Back, Say` fallback (`LEGACY_ANSWER_FIELDS`) and the `KeyPhrases` default are gone. "Reduce words to their stem" moves into Word match, right under it (both matchings). The child switch "Voice Answer grades these cards" (`grades`) is removed: "Grade spoken answers" per scope decides. The unused `by_card` note-type-map machinery from #419 (`CardSetups`, 04-cards.js, its CSS/tests) is removed. Kit: a folded collapsible group keeps the same heading → description gap as when open (`data-help` on a group with a line; page.css drops the foot only without one).
**Why:** The maintainer asked that fields, which are a note type's own, have no global value, that stemming sit where words are compared, that one switch decide grading, and that dead code go.
**Files:** `src/omnia/core/components/config/{fields,schema}.py`, `core/components/config/note_types/{__init__,resolver}.py` (card_setups.py deleted), `core/plugin.py`, `src/omnia/gui/shell/settings/{form/{panel,fields,kinds}.py,form/controls/note_type_map.py,note_types/panel.py,document.py,web/{04-map,05-form,05-apply}.js,web/page.css}` (04-cards.js deleted), `src/omnia/plugins/reviewing/voice_answer/{__init__,config}.py`, `voice_answer/cards/note_type_fields.py`, `voice_answer/matching/{answer_source,reference}.py`, `voice_answer/listening/card_reader.py`, the Voice Answer guide (EN/VI), `config/features.example.toml`, tests (`tests/gui/shell/settings/map_settings.py` replaces `card_map.py`).
**How to verify:** `pytest tests/plugins/reviewing/voice_answer tests/gui/shell tests/core/components/config -q`; in Anki, Voice Answer's page shows the two field rows as a pointer line; Note types / cards → a note type → Customise lists its own fields.
**Notes / rollback:** No back-compat: a stored global `answer_fields` / `key_phrases_field` / `grades` is kept as an unknown key and read by nothing; a scope that had `grades = false` should turn "Grade spoken answers" off instead.

## 2026-12-17 — Voice Answer settings v2: the whole block per note type → card, reordered by the flow; a 3-row Spoken score; no Position; correctness without key phrases

**What:** Voice Answer's pane gets the shared **Note types / cards** button (the button every per-note-type feature shares is renamed from "Note types"): every per-card setting is flagged `per_note_type` — the card fields that used to live in the "Fields per note type" map (`answer_by_voice` (new: off on a note type + on for one card = only that card), `answer_fields`, `key_phrases_field`, `stem`, Advanced › `grades` / `submit_after_transcribing` / `on_silence`), the language, the Recording timings and mode, Recognition, Checking, Answer matching (Word match is now always shown, near the top), Grading and its bands, and the Spoken score; only the two shortcuts, the 🎤 switch, the model choices and the off-form picks stay global. The plugin resolves per card through `NoteTypeSettings` (card > note type > global): `CardReader.settings(card)` / a `ModelAnswerResolver` per scope (`derived`), `AnswerChecker.using(settings)`, the hands-free `Endpointing` and "Start listening after" per card, `CoverageGrader` per scope; the transformer is registered when any scope grades. The `note_types` map, `NoteTypeFields`, the `position` setting and its corner code path are gone (the 🎤 always sits after Edit; hidden = shortcut only). The Spoken score is three rows in a collapsible "Spoken score ›" group inside Grading — Grace (`grace_seconds` + per extra phrase), Slow score, Hesitation (`hesitation_cost` "each, at most" `hesitation_cap`, one row; 0 = off); `graded_correctness`, `phrase_credit_floor` (now the constant 0.34), `score_speed`, `score_hesitation`, `self_correction_per_phrase` are removed with their code paths. Kit: `Group(within=<section>)` draws a group inside the section before it (`ConfigField.within`, 05-form.js `placeRow`); a scope with nothing of its own says "<name> uses <parent>'s settings" / "uses the default settings" with **Customise**; view mode makes an inline second number read-only too; field pickers get the note type's fields in note-type mode (`panel_payload(note_fields=…)`) and every note type's on a feature page (`CollectionChoices.all_fields`). The Sample Library presets Voice Answer through `NoteTypeScopeLink` (the override map by note type id; naming cards = note type off + those cards on) instead of the `note_types` map. `describe_target` tells the Assistant a note type's and its cards' own values.
**Order:** the form follows a take, each group with one line of role (`Group(description=…)` → `ConfigField.section_help`, drawn under the heading; `Group(info=…)` → an ⓘ on that line): **Listening & recognition** (shortcut, 🎤, Answer by voice, language, mode and its timings, recognition; the speech model row at its end) → **Word match** (one row, used by both matchings and the score) → **Answer matching ›** (collapsible: model answer fields, strategy, sentence match, tries, extra words) → **Key phrase matching ›** (collapsible: key phrases field, phrase match, stem, meaning check) → **Grading** (Grade spoken answers, grades these cards, self-correction penalty → per extra try, **Spoken score ›** nested with the formula in its ⓘ, then the grade bands back in Grading) → **After answering** (show the answer → when nothing is heard, the Pronunciation check shortcut, **Advanced ›** nested: AI feedback). Kit: `placeRow` returns to the parent section after a nested group. Headings live in `voice_answer/cards/sections.py`.
**Correctness (ADR line, amends ADR-095/103; maintainer-approved):** with key phrases, correctness = max(A, B): A = the mean of the key-phrase scores, B = the accepted short answer's strategy score (`attempt.score`, which already counts a missing word: the old `coverage ×` factor paid for it twice; 0 when not accepted). Without key phrases, correctness = B and the card IS graded when its answer is one target (≤ `MAX_TARGET_TOKENS` = 15 words; `checker.target_words`); a longer answer without key phrases stays ungraded. Grading Status says "answer match 91%" (`CoverageReport.answer_match`, `grade_score`). Whether Voice Answer grades never depends on a typing box (`CardReader.grades`).
**Why:** The maintainer wanted Voice Answer to use the same scoped editor as Audio Speed for the whole block, with one entry point, a simpler Spoken score, the settings in the order an answer flows, and short answers without key phrases graded.
**Files:** `src/omnia/plugins/reviewing/voice_answer/{__init__,config}.py`, `voice_answer/cards/{note_type_fields,score_setup,match_fields,after_transcribing}.py`, `voice_answer/matching/{answer_source,checker,grading}.py`, `voice_answer/matching/score/{correctness,model,options,self_correction}.py`, `voice_answer/listening/{card_reader,controller,hands_free}.py`, `voice_answer/feedback/tiers.py`, `src/omnia/core/components/config/{fields,schema}.py`, `src/omnia/gui/shell/settings/{form/{panel,fields}.py,form/choices/collection.py,ops/config.py,note_types/ops.py,page/panes.py,web/{05-form,06-note-types}.js,web/page.css}`, `src/omnia/plugins/samples/sample_library/{catalog/declarations.py,install/{ledger,coordinator}.py}`, the Voice Answer guide (EN/VI) and the guides naming the button, `config/features.example.toml`, tests (`tests/plugins/reviewing/voice_answer/listening/test_card_reader.py` pins the precedence; `tests/gui/shell/settings/card_map.py` is the per-card map stand-in for the kit's map tests).
**How to verify:** `pytest tests/plugins/reviewing/voice_answer tests/gui/shell tests/plugins/samples tests/architecture -q`; in Anki, Voice Answer → **Note types / cards** → add a note type → **Customise** → turn **Answer by voice** off → add one of its cards → on → Save; only that card records.
**Notes / rollback:** No back-compat (experimental): a stored `note_types` map, `position` and the removed score switches are kept as unknown keys and read by nothing; a learner's per-note-type Voice Answer setup must be redone in Note types / cards. The `by_card` note-type-map machinery (`CardSetups`, 04-cards.js) has no shipped user now; it stays as kit capability. ADR needed (supersedes ADR-098's "Voice Answer drops the Note types button" and ADR-103's "settings are global"). The guide's old 03-cards screenshot is removed; no new screenshot of the scoped editor yet.

## 2026-12-16 — Grading order: the last measuring grader wins; per-card-type orders (ADR-104)

**What:** The ease pipeline's fold calls every grader in order and a grader that measured replaces the grade so far, so the lowest measuring grader in the Grading order decides (was: the first, with later graders skipped); rules fold as before. `EaseDecision.graded` is the last measurement, `EaseDecision.replaced_by(step)` names who replaced one, and Grading Status' score rows say "(replaced by Voice Answer)". A card template may have its own order (`grading_status.template_overrides`, resolved template → note type → global by `EasePipeline.set_order_overrides(..., by_template)`); the Grading order page's "Order for" is now the kit's styled choice menu (`gui/shell/kit/web/choice-menu.*`) listing note types and their card types, with "Uses <parent>'s order" + Customise and a scope-only Reset.
**Why:** The maintainer reads the order as a pipeline (2 overrides 1, 3 overrides 2); some note types need a different decider per card type; the native select was white in dark mode.
**Files:** `src/omnia/core/reviewer/ease_pipeline/{fold,seam,__init__}.py`, `src/omnia/plugins/grading/settings/grading_status/{__init__,config}.py`, `.../pill/label.py`, `.../ordering/grader_order.py`, `src/omnia/gui/grading/settings/grading_status/{page.py,web/order.*}`, `src/omnia/gui/shell/kit/{assets.py,web/choice-menu.*}`, guides (grading-status, answer-grading, voice-answer, memory-stages, glossary, interview-speaking sample; EN/VI).
**How to verify:** `pytest tests/core/reviewer/ease_pipeline tests/plugins/grading/settings/grading_status tests/gui/grading -q`; in Anki, a typed card with Voice Answer on: the panel shows Answer Grading's row "(replaced by Voice Answer)".
**Notes / rollback:** Default priorities unchanged, so Voice Answer now decides typed-and-spoken answers by default; move Answer Grading below it to restore the old outcome.

## 2026-12-16 — Voice Answer: a graded (0–1) spoken score

**What:** "Grade spoken answers" bands a continuous spoken score instead of covered ÷ phrases: `score = correctness × speed × (1 − hesitation) × (1 − self-correction)` (× the declared help), in the new pure package `plugins/reviewing/voice_answer/matching/score/`: one class per factor (`Correctness`, `SpeedFactor`, `HesitationFactor`, `SelfCorrectionFactor`) composed by `ScoreModel`, fed a `SpokenAnswer` (whole transcript, language, stemming, latency, optional word timings), returning a `SpokenScore`. **Correctness:** each key phrase is lined up with the cleaned transcript on its own (a weighted in-order alignment: words in the phrase's order, others allowed between, phrases in any order, a pair only at ≥ Word match); its score is the paired `FuzzyPhoneticScorer` similarities summed ÷ its words, 0 under `phrase_credit_floor` (0.34), 1.0 when Tier 2 found its meaning (`PhraseResult.meant`; Tier 2 now checks every phrase and keeps the matching verdict); the mean over phrases, lifted by an accepted short answer (`coverage × score`). **Speed:** 1.0 within `grace_seconds` (2 s) + `grace_per_extra_phrase_seconds` (0.5 s) per extra phrase, linear to `slow_floor` (0.75) at "Wait for you to speak"; latency = the hands-free listen's speech onset (`TurnEvent.at_ms` → `VoiceResult.latency_s`); Manual mode is untimed. **Hesitation:** fillers + long pauses (> 1.2 s from word timings when given, else each interior `…`) + stretched sounds; one free per key phrase, then `hesitation_cost` 5% each, at most `hesitation_cap` 15%. **Self-correction:** per key phrase (default) the penalty ÷ phrases, never above the set penalty; off = the old whole-score penalty. **Homophones:** `matching/tokens/homophones.Homophones` lists ~75 short English groups (there/their, time/thyme, site/sight…) that Metaphone's 3-sound minimum cannot lift; such a pair scores `SAME_WORD` (0.9); `MIN_CODE` unchanged. Settings: a "Spoken score" group under Grading, global only, each ⓘ with an example linking the guide; the two grace numbers share one row ("Grace before speed counts: [2.0] s + [0.5] s per extra key phrase") through a new generic form option, `Field(inline_with="<number key>", inline_joiner=Text(...))` (`ConfigField.inline_with`/`inline_joiner`; the payload folds the partner into the lead's `inline`, the page draws both inputs and saves both through `extra`). Grading Status shows the breakdown ("correct 100% × speed 0.88 × hesitation −5% = 83% → Good"); the fold record gains `MeasuredEase.raw_label` / `EaseStep.raw_label` ("correct 100% − speed 12.5% = 87.5% → Good").
**Why:** A one-word key phrase scored 0 or 100%: only Again or Easy. Speed, fluency and partial recall should move the grade.
**Files:** `src/omnia/plugins/reviewing/voice_answer/matching/{score/,grading.py,coverage.py,semantic.py,tokens/{homophones,similarity}.py}`, `voice_answer/{config.py,cards/score_setup.py,listening/{controller,hands_free,voice_result}.py,__init__.py}`, `src/omnia/core/reviewer/ease_pipeline/fold.py`, `src/omnia/core/components/config/{fields,schema}.py` + `src/omnia/gui/shell/settings/{form/fields.py,web/05-form.js,web/page.css}` (inline numbers), the Voice Answer guide (EN/VI, "How the spoken score is worked out", with worked examples pinned by `tests/.../matching/score/test_guide_examples.py`).
**How to verify:** `pytest tests/plugins/reviewing/voice_answer tests/core/reviewer/ease_pipeline -q`.
**Notes / rollback:** Switching off Partial credit, Count answer speed, Count hesitation and Self-correction per key phrase gives the old grades. The reviewer's transcription carries no word timings yet, so pauses come from the `…` Whisper writes. A stemmed word form now earns 90%, not 100%. Short homophones are accepted as the answer word by the matching strategies too (0.9 ≥ the default Word match).

## 2026-12-16 — AnkiVocabulary 1.8.0: one HTML5 `<audio>` field per clip; templates play their own audio (ADR-102)

**What:** Each of AnkiVocabulary's 11 `X (audio)` + `X (audio filename)` pairs is one field holding `<audio src="f.mp3" preload="none"></audio>` (49 → 38 fields). Every side plays its fields' elements through one `#dynPlayer` with no Omnia (silent lead-in after 5 s idle for Bluetooth, ▶ marked when autoplay is blocked, `r`/`R` replays); `core/reviewer/template_replay.TemplateReplay` maps Anki's replay (R/F5) to the template's `window.omniaReplay` when a side has no av tags. `core/language/notes/audio_tag.AudioTag` writes/reads the form; `FieldKind`, Smart Notes provenance and a new tts row option `audio_tag="html5"` use it. The Sample Library's `field_removals` gain `"carry": "html5_audio"` (`AudioCarry`: notes converted before the filename field is removed, idempotent), `FieldRenameSeed` renames retired fields in a stored Memory Stages entry, and the dialog takes an Anki backup (`anki_compat.backup_collection`, shared with Sync) before any update that removes fields.
**Why:** Two copies of every clip drifted and cost 11 fields; the cards should play on every Anki client without Omnia.
**Files:** `src/omnia/core/language/notes/{audio_tag,field_kind}.py`, `src/omnia/core/reviewer/{template_replay,web_injector}.py`, `src/omnia/core/system/anki_compat/collection.py`, `src/omnia/plugins/intelligence/smart_notes/{config.py,engine/rules.py,generation/batch/materializer.py,generation/records/provenance.py}`, `src/omnia/plugins/samples/sample_library/{install/{retired_fields,installer,ledger,coordinator}.py,catalog/{declarations,manifest}.py}`, `src/omnia/gui/samples/sample_library/actions.py`, `docs/samples/ankivocabulary/*`, `tests/smoke/run_smoke.py`.
**How to verify:** `pytest tests/core/language/notes tests/core/reviewer/test_template_replay.py tests/plugins/samples -q`; `QT_QPA_PLATFORM=offscreen "<AnkiProgramFiles>/.venv/bin/python" tests/smoke/run_smoke.py` (step "AnkiVocabulary 1.8.0 audio update + Check Media").
**Notes / rollback:** The update is a schema change: full sync (Upload), and Anki clears undo on it, so the backup is the way back. Without Omnia, desktop R does nothing on these cards (▶ works).

## 2026-12-16 — AnkiVocabulary 1.7.0: one Synonyms/Antonyms field, 3–5 items, fewer fields; samples retire fields safely

**What:** The Sample Library can now retire fields on update: a manifest's `field_renames` (`{"from", "to"}`) and `field_removals` (`{"field", "into"?}`) become `RetiredFields` (`install/retired_fields.py`). `SampleInstaller._update` runs, in ONE undo step: carry (a leaving field hands its content to its successor on every note where that one is empty or shows the same text, via `col.update_notes`) → remove → rename (Anki cannot rename onto a used name) → add; the plan names every rename/removal and asks for the full-sync Upload; the Smart Notes merge drops the retired fields' rows. AnkiVocabulary 1.7.0 uses it: `Synonyms (explained)`/`Antonyms (explained)` become `Synonyms`/`Antonyms` (plain lists removed, their content kept where the explained list was empty); `Meaning (vi, formatted)` merges into `Meaning (vi)` (the card bolds the main meaning in JS); `Meaning (vi, primary)`, `Meaning (vi, detailed)` and the four `Relation (synonym|antonym[, vi])` fields go (the cards derive them from the lists; a new `user:speak-first-item` tts tool voices the first item); `Etymology` added; 57 → 49 fields. Prompts ask for 3–5 explained items, closest first, empty instead of a placeholder; `ListSanitiser` drops placeholders and caps at 5; `RelationList` is the one list parser.
**Why:** Two lists per relation drifted apart and doubled the AI cost; intermediate fields cluttered the editor; models wrote "No antonyms found".
**Files:** `src/omnia/plugins/samples/sample_library/{install/{retired_fields,installer,note_type,smart_notes_entry}.py,catalog/{manifest,folder}.py}`, `src/omnia/gui/samples/sample_library/{pane,update_notes}.py`, `src/omnia/plugins/intelligence/smart_notes/engine/lists/{relations,sanitiser}.py`, `docs/samples/ankivocabulary/{sample.md,smart_notes.json,guide*.md}`; tests incl. `tests/plugins/samples/sample_library/test_templates_without_omnia.py` (every sample card runs with no `pycmd` and no Omnia JS; every `pycmd(` follows a `typeof pycmd` check) and the rule-names-real-fields / DAG-order checks in `test_bundled_samples.py`.
**How to verify:** `pytest tests/plugins/samples tests/plugins/intelligence/smart_notes/engine/lists -q`; in a scratch Anki with 1.6.1 installed, update the sample and check the plan text, then Undo.
**Notes / rollback:** The update is a schema change (full sync: Upload). Audio pairs (`X (audio)` + `X (audio filename)`) stay: templates need the bare file name for their JS players and Check Media needs the `[sound:]` tag. `Relation (synonym|antonym audio)` are now only the ▶ gate/fallback (the cards play `_ow-<word>.mp3`); a follow-up may drop them.

## 2026-12-16 — Keys is the one place models are installed; Local models is a catalog; one Pronunciation check, two pages

**What:** (1) The AI settings speech playground's Pronunciation check gets the reviewer's controls (Words/Sounds, the sounds model, "Hint the expected answer", a link to 🔑 Keys) from the same shared classes, moved to `core/intelligence/speech/pronunciation/check/` (`CheckOptions`, `ModelPick`, `SoundsPicker`, `TakeListener`); Voice Answer only remembers the picks (`StoredCheckOptions`). (2) `TakeListener` keeps each part of a take (the words by model + prompt, the sounds by model + expected text) for the take's life: switching Words↔Sounds back is instant (was about 5 s), a mode not heard yet says so at once and is heard off the Qt thread, and once Words is shown the picked sounds model is asked ahead; each part's time is logged ("heard the sounds with … in N ms", "… from the window's results in 0 ms"). (3) The Keys card's Speech list shows phoneme models (wav2vec2 "Sound recogniser", marked Sounds model), downloadable and removable there but never pickable as the speech model (sent as kind `phonemes`, written onto no card field); the Sounds section links to Keys. (4) Every model row on an omnia-infer card has ONE button per model and mode: **Download** (runtime prepared first when missing, then weights; one bar under the row, `DownloadShare`; one size, its ⓘ "Runtime faster_whisper 120 MB + weights 2.5 GB" from an admin key's `diagnostics` listing) or **Remove** (per mode, planned by `RuntimeUsage`/`RemovalPlan` from each mode's engine: files only when no other mode keeps them, the runtime only when no other installed model uses its engine, else that mode's engine record; the confirm says what is freed). Pick + Save no longer downloads. Local models → Models is a read-only catalog (sizes, licence, language, CPU/GPU badges, "Installed (CPU, GPU)"), its prepare/remove/cancel ops and job polling removed.
**Why:** Two places installed models, and the playground lacked the check's modes; switching modes re-heard the take every time; a sounds model could not be downloaded anywhere.
**Files:** `core/intelligence/speech/pronunciation/check/{options,sounds_picker,listener}.py`, `core/system/native_runtimes/omnia_infer/report/{runtime_usage,capabilities,job,reasons,model_row,model_family,library}.py`, `core/intelligence/providers/infer/admin/client.py` (`catalog(engines=)`, `usage`), `gui/intelligence/settings/controllers/{installs/download.py,installs/removal.py,model_library.py,speech/}`, `gui/intelligence/settings/web/{02-speech-test,03-keys,04-model-library,05-installed-models}.js`, `gui/shell/kit/web/{model-list,pronunciation-panel}.*`, `plugins/reviewing/voice_answer/{__init__.py,feedback/}`, guides (omnia-infer, AI settings, local server, glossary, Pronunciation check; EN/VI), `o03-models` screenshots.
**How to verify:** `pytest tests/core/system/native_runtimes/omnia_infer/report tests/core/intelligence/speech/pronunciation/check tests/gui/intelligence/settings tests/plugins/reviewing/voice_answer -q`.
**Notes / rollback:** omnia-infer removes a model's files for every mode at once, so a mode whose other mode keeps the files frees nothing on disk (the mode is un-installed by dropping its engine record); a mode whose files and runtime are both still used cannot be removed alone. `pending_pick` entries now carry the two sizes (7 fields; older entries are dropped, no migration). Engine names appear only in the Keys card's ⓘ (pickers never ask for `diagnostics`). Revert the PR to restore Prepare on Local models and pick + Save downloads.

## 2026-12-16 — Voice Answer settings cleanup (PR #408)

**What:** Fewer Voice Answer settings. "Show the answer after transcribing" + its child "When nothing is heard" moved to the per-note-type card setup only (Advanced, now a collapsible `Group(collapsible=True)` header); the prompt template, retry switch, retry floor (fixed 0.15), "Use for grading" and "What to send" are gone (the prompt is always the whole expected answer, word or sentence); "Override answer matching" per note type is gone; the self-correction penalty and "Per extra try" live once, under Grading. Pronunciation-check-only settings ("Hint the expected answer", Words/Sounds, the sounds model) moved into the check window, remembered off the form. "Start listening after" steps 0.25 from 0. Grade bands can put Easy at exactly 100% ("100% only"), compared float-safely. Phoneme-only models can never be picked or resolved as an STT model. The Pronunciation check guide explains Words vs Sounds (EN/VI).
**Why:** The settings page had grown duplicated and confusing options; check-only options belong to the check window.
**Files:** `src/omnia/plugins/reviewing/voice_answer/{config.py,listening/recognition/,cards/,feedback/}`, `src/omnia/gui/shell/settings/` (collapsible group; the generic reset button removed), the grade-band control and graders, `docs/guidance/` (Voice Answer, Pronunciation check).
**How to verify:** `pytest tests/plugins/reviewing/voice_answer tests/gui/shell/settings tests/architecture/test_dependent_fields.py -q`.
**Notes / rollback:** Removed keys are dropped without migration (experimental). Revert the PR to restore the settings.

## 2026-12-16 — Five speech-model families (omnia-infer 1.2.0) and the Pronunciation check's Sounds mode

**What:** omnia-infer 1.2.0 puts every speech backend behind one `Recogniser` ABC and adds three engines: `parakeet_mlx` (Parakeet TDT v2/v3 on the Apple GPU), `sherpa_onnx` (Parakeet int8 and Moonshine tiny/base on the CPU) and `wav2vec2_onnx` (an IPA phoneme recogniser); Distil-Whisper large-v3 / medium.en / small.en are catalog entries on the existing whisper engines. The transcription API gains additive fields (`reference_text`, `phonemes`, `reference_phonemes`, `phoneme_inventory`) and model listings a `capabilities` field; every variant has a measured `needs_mib` (peak RSS × 1.15) checked by a fit-check script, and the placement counts CPU-mode models instead of treating all RAM as GPU room. Omnia (PR #407) bumps the pin, sends `prompt` only to models that advertise it, and gives the Pronunciation check a **Sounds** mode (`check_listens_to`: Words | Sounds) that aligns your phonemes against the reference and names the sounds that differ (ADR-101).
**Why:** Whisper guesses a common word for an isolated word; Parakeet/Moonshine hallucinate less, and a phoneme model shows which sound was off instead of which word was heard.
**Files:** omnia-infer `src/omnia_infer/inference/engines/` (recognisers), `inference/catalog/entries/`, `deploy/deps/manifest.toml`; Omnia `core/intelligence/providers/stt/`, `core/intelligence/speech/pronunciation/`, `core/system/native_runtimes/omnia_infer/spec.py`, the Voice Answer and local-server guides (EN/VI), `.claude/DECISIONS.md` (ADR-101).
**How to verify:** `pytest tests/core/intelligence/speech tests/core/intelligence/providers/stt -q`; in omnia-infer the bench and `--check-fit` scripts.
**Notes / rollback:** Canary-1B-flash was dropped (no public int8 export). The prompt is advertised only by whisper models where the bench showed it helps (Distil medium.en/large-v3 got worse with it). Recommended: Voice Answer `whisper-small.en` GPU with the prompt; 8 GB Mac `distil-whisper-small.en` CPU; Sounds mode `wav2vec2-phonemes-large` CPU. The AI-settings playground still checks words only. Roll back by pinning omnia-infer 1.1.3.

## 2026-12-15 — Speech recognition biased toward the expected answer

**What:** `STTProvider.with_prompt(prompt)` (a new method, ADR-016; the default returns the provider unchanged) returns a provider whose every transcription carries a prompt; `OpenAICompatibleSTT` sends it as the OpenAI protocol's `prompt` form field (OpenAI, Groq, omnia-infer: faster-whisper's and MLX whisper's `initial_prompt`), and `RuntimeWakingSTTProvider` forwards it. Voice Answer's `RecognitionHint` (`listening/recognition/hint.py`) builds the prompt per card from a new **Recognition** settings section (`listening/recognition/fields.py`, assigned in `config.py`): `bias_recognition` (master switch), `recognition_content` (answer / answer + a word's example (default) / also whole sentence answers), `recognition_template` (`{answer}`, `{example}`, `{language}`; resettable), `recognition_retry` + `recognition_floor` (0.15: a weak or empty prompted transcript is heard again plainly and the better one kept), `recognition_in_grading` / `recognition_in_check`. A word's prompt stays within 200 characters, a sentence's within 450 (Whisper's 223-token window). The Pronunciation check gets its prompt with the take (`on_take` / `keep(..., prompt)`, `RecognitionHint.check_prompt`) and sends it for the take, the re-check and the probe. The generic settings form gained `Field(..., resettable=True)` (a "Reset to default" button beside a text field). Two more Voice Answer settings ride along: `ignore_speech_case` (Recognition, on: a spoken answer typed into a box takes the card's casing where letters match and loses an end mark . ! ? the card's answer lacks; `SpokenTyping(tidy=)`) and the per-card `on_silence` (Fields per note type › Advanced, `cards/nothing_heard.py`: show the answer anyway (default) or stay on the question when a hands-free take heard nothing; a wrong answer still flips).
**Why:** Isolated words have no context, so Whisper guesses a more common word ("surf" heard as "Stove" by every model tried); a prompt can also make it return nothing, hence the retry.

Later in the same PR: (1) repair-aware matching on every path — strategies report `MatchResult.kept` (the best attempt of each target word, in order; `WordScan` keeps a better later try), the checker turns it into `said`, and `VoiceResult.taken` shows and types only that, keeping the raw transcript as `heard` (a "heard: …" note); (2) per-card answer matching (`cards/match_setup.py`, `MatchSetup`: strategy, tries, sentence match, self-corrected grade, new `repair_step`, all behind "Override answer matching") and "Voice Answer grades this note type" under Advanced; (3) "When nothing is heard" (`on_silence`) is the child of "Show the answer after transcribing", globally and per card (`cards/after_transcribing.py`); (4) the generic settings form HIDES a dependent field while its switch is off (nested chains included), `Field(dim_when_off=True)` opting back into greying; (5) "Start listening after" steps by 0.25 s; `listening/card_reader.py` (`CardReader`) reads what a card expects for the controller.

Then: "Re-check with" is gone (the Pronunciation check window remembers its last pick, `check_*` off-form keys, else the take's model); every Answer matching setting has an ⓘ with an example, and the strategy / word-match ⓘ links ("See how →", `ConfigField.guide`) to the guide's "How Tolerant lines your words up" table (pinned by a `PhraseAlignment` test); "Word match (spelling + sound)" (`word_match`, via `MatchLimits.word_match`; the scorer lifts SOUND_ALIKE/SAME_WORD to the threshold); the self-corrected grade cap and repair step became a "Self-correction penalty" (default 25%: a full answer → 75%, Hard) with "Per extra try", combined with the declared help by `AnswerPenalties.combined` (spoken scores now pay the help too); `MeasuredEase`/`EaseStep` carry `raw` + `deductions` and `GraderStatus.bands`, so Grading Status lists each grader's score ("100% − self-correction 25% = 75% → Hard"), each rule's change, and the bands as the row tip. `requires` also accepts `"key!=value"` and a number switch (0 = off).
**Files:** `src/omnia/core/intelligence/providers/{stt/base.py,stt/openai_compatible.py,endpoints/waking_stt.py}`, `src/omnia/core/components/config/{fields.py,schema.py}`, `src/omnia/gui/shell/settings/{form/fields.py,web/05-form.js,web/page.css}`, `src/omnia/core/intelligence/speech/pronunciation/check/report.py`, `src/omnia/plugins/reviewing/voice_answer/{config.py,listening/{controller.py,hands_free.py,spoken_typing.py},listening/recognition/,cards/,feedback/{pronunciation.py,recheck_picker.py},matching/grading.py}`, the Voice Answer guide (EN/VI).
**How to verify:** `pytest tests/plugins/reviewing/voice_answer tests/core/intelligence/providers/stt tests/core/intelligence/providers/endpoints/test_waking_stt.py tests/gui/shell/settings -q`.
**Notes / rollback:** omnia-infer already forwarded `prompt`, so no runtime release was needed. The log names the expected word only (a sentence answer is logged as its word count). Turn off **Bias recognition toward the expected answer** to transcribe without a hint. `RecheckPicker` and `CoverageGrader.BANDS` were split out, and the Recognition fields declared in their own module, only to keep modules under the 600-line limit.

## 2026-12-15 — Voice Answer: hesitation-tolerant matching, pluggable strategies

**What:** A short answer (one line of at most 15 words: a word, a phrase, a sentence) is looked for in the transcript by a pluggable matching strategy (`matching/strategies/`): `MatchStrategy` (`match(MatchRequest) -> MatchResult`, verdict fluent / self_corrected / fail / ambiguous), registered by id in `STRATEGIES` and picked by the new `match_strategy` setting. `TolerantMatch` (default) scans a word try by try (`WordScan`) or aligns a phrase semi-globally (`PhraseAlignment`), forgives fillers, repair cues, stutters, wrong tries and restarts (self-corrected), and makes over-long spraying, too many tries or a competing answer a guess; `ExactMatch` keeps today's behaviour. They share `matching/tokens/` (`DisfluencyCleaner`, `FuzzyPhoneticScorer`: Levenshtein + word forms + Double Metaphone, vendored `metaphone` 0.6). The verdict rides on `CoverageReport.attempt`; `CoverageGrader` caps a self-corrected answer at `self_corrected_grade` (Hard/Good), makes a guess Again, and lifts a fluent near-miss to the strategy's coverage; Grading Status and the answer panel show a "Self-corrected" note.
**Why:** Beginners say "X1, X2, X" or restart a sentence: that should count, one step lower; listing answers until one lands should not.
**Files:** `src/omnia/plugins/reviewing/voice_answer/matching/{strategies/,tokens/,coverage.py,checker.py (`AnswerChecker.attempt` picks the target and runs the strategy),grading.py}`, `voice_answer/config.py`, `gui/reviewing/voice_answer/web/voice.js`, `vendor/universal/metaphone/`, `requirements/requirements-vendor.txt`, the Voice Answer guide (EN/VI), `.claude/RECIPES.md` (adding a matching strategy).
**How to verify:** `pytest tests/plugins/reviewing/voice_answer -q` (the contract tests run every registered strategy).
**Notes / rollback:** Grading changes only where Voice Answer already grades (cards with key phrases, ADR-095). Competitors are a request input; Voice Answer's own path supplies none yet (a choice page resolves its options itself, and `SpokenChoice` already refuses several options). Set `match_strategy = "exact"` to get the old grades back; revert the PR to drop the packages.

## 2026-12-15 — Synonym/antonym quality: list clean-up option, followers follow a made source

**What:** A Smart Notes row option `list_cleanup` (`config.ListCleanup`: `head_field`, `exclude_field`) cleans a generated `<ul><li>` list in `NoteRun._apply` — on the single-note and the batched route alike — with the pure `engine/lists/sanitiser.py` (`ListSanitiser`): the head word, its simple variants and phrases built on it, repeats, and the words of another list are dropped. A `recompute` follower now re-runs when a source it follows was MADE this run (dispatched for itself, whatever came of it), not only when it changed. AnkiVocabulary 1.6.1 rewrites the Synonyms/Antonyms prompts (part of speech, the definition's sense only, true synonyms/opposites only, nothing when there is no opposite, morphological opposite first, Antonyms read `{{Synonyms}}`) and sets the option on both rows.
**Why:** An audit of regenerated notes found chips disagreeing with their list's first entry (the list's remake failed or came out the same, so the stale chip was never re-picked while its `vi` twin followed the explained row), head words in their own lists, antonyms repeating synonyms, merely related or other-sense relations.
**Files:** `src/omnia/plugins/intelligence/smart_notes/{config.py,engine/note_run.py,engine/rules.py,engine/lists/}`, `src/omnia/gui/intelligence/smart_notes/payload.py`, `docs/samples/ankivocabulary/{smart_notes.json,sample.md,guide*.md}`.
**How to verify:** `pytest tests/plugins/intelligence/smart_notes/engine tests/plugins/samples/sample_library/test_ankivocabulary_relations.py -q`.
**Notes / rollback:** The option is pruned from the synced blob while unset, so older devices see no new key unless a row uses it (and then keep it: `PersistedModel` allows extras). A media result with no materializer is reported but no longer counted as a change.

## 2026-12-15 — One "Generate Smart Fields…", a profile-close shutdown seam, progress notices

**What:** The Browser has one Smart Notes action, "✨ Omnia · Generate Smart Fields…": a dialog picks the fields (all ticked) and the overwrite (none / ours only / not ours / anything, starting on the settings), then the resumable chunked job runs it (`generation/browser/`: `GenerateJob`, `GenerateJobStore`, `GenerateJobRunner`, `GenerateMenu`). The old batch action, `BrowserBatch`, the modal/background surfaces and the `batch_in_background` option are gone. A new `core/system/concurrency/shutdown.py` (`SHUTDOWN`) is called first on `profile_will_close`: phrase-check batches, endpoint model listing, model downloads, the Assistant's answer and every `NoteAccess` main-thread hop stop at their next safe point. The derived-field refresh stops at the next note on close, aborts once (one log line) when the collection is gone, and is re-run at the next profile load (`derived/pending.py`). `core/system/concurrency/notifier.py` (`ProgressNotifier`) shows English start / every-100-notes / end tooltips with generated and failed counts and an ETA; failed note ids are logged once as an `nid:` search.
**Why:** Two Browser actions did nearly the same thing; long `without_collection()` ops kept Anki from quitting (a refresh pass hung Anki for hours with `col` None); a long run gave no sign of life.
**Files:** `src/omnia/plugins/intelligence/smart_notes/generation/{browser/,derived/{refresher,pending}.py,regen/note_access.py,batch/{summary,write_back,generator}.py,progress.py}`, `src/omnia/gui/intelligence/smart_notes/generate/dialog.py`, `src/omnia/core/system/concurrency/{shutdown,notifier}.py`, `src/omnia/__init__.py`, phrase_check `batch/action.py`, AI settings `controllers/{endpoints,installs/download}.py`, `gui/shell/assistant/answer_worker.py`, the Smart Notes guide, AnkiVocabulary 1.6.0 notes.
**How to verify:** `pytest tests/core/system/concurrency tests/plugins/intelligence/smart_notes tests/plugins/intelligence/phrase_check tests/gui/intelligence/settings tests/gui/shell/assistant -q`.
**Notes / rollback:** The job file keeps its name (`user_files/smart_notes/rerun-job.json`); a job the old "Regenerate fields…" saved resumes unchanged (overwrite the picked fields under the settings' scope, other fields on their own switch). Throughput: a batch cohort is `workers × notes_per_call` (`SmartNotesSettings.wave_width`), so a wave hands every worker a K-note call (it was the wider of the two, leaving ~2 calls in flight); the job's chunk is `max(50, 2 × wave_width)`. The `05-batch` screenshot now shows the dialog. Pipeline: a chunk's write still waits while the learner reviews, but the next chunks keep generating (generation pauses once `MAX_QUEUED_NOTES` = 2,000 unwritten notes are queued, a threshold one chunk can overshoot); `remaining` advances once a chunk's batch callback has run, so a crash repeats the chunks not yet handed to it and a normal close writes them first, but a note whose collection write failed is reported among the failed ids and needs a manual re-run (it is not retried on resume). An unusable multi-note answer pins that field to single-note calls for the rest of the run (one planner per run: a resumed job starts a fresh one), instead of a halved retry per cohort.

## 2026-12-14 — Review gate: reviewer hierarchy, Cubic on demand, precision guards, one adjudication per finding

**What:** `review_gate` is now an OOP reviewer hierarchy: `ReviewSource` (template method `review()` = fetch → parse → normalise → conclude) with `HostedBotSource` (`CubicSource`, `CodeRabbitSource`, `ClaudeSource`), `ModelSource` (OpenRouter, Groq, Gemini) and `OffSource`, each self-registered by chain id (`@register`, discovered). New `cubic` entry: asks Cubic on demand, waits for its review of the head, maps P0–P3, keeps confidence (≤ 4 never blocks), dedupes summary violations against threads, and its Critical/Major findings block only once verified and confirmed by a second provider. Precision guards for the models: quoted evidence checked against the file, missing-symbol/no-tests claims grepped, cross-confirmation before blocking, file context + facts preamble at temperature 0, per-source precision footer. Adjudications are one reply per finding, keyed on the code and replies (reused across heads, edited not reposted), worded by outcome, with model text escaped. Default chain `cubic,coderabbit,openrouter,groq,gemini,off`.
**Why:** The free models raised mostly false positives (#392: 6 of 6 Critical/Major false; a hallucinated regex on #393); adjudication comments were reposted on every push and garbled by unescaped HTML; Cubic is now called on demand; adding a reviewer should be one subclass.
**Files:** `.github/actions/review-gate/review_gate/{sources/{base,registry,off,threads}.py,sources/hosted/{base,claude}.py,sources/hosted/{cubic,coderabbit}/,sources/models/,findings/,adjudication/,publish/,verdict/}`, `.github/actions/review-gate/fixtures/cubic/`, `.github/actions/tech-debt/tech_debt/collect.py` (`TechDebtExporter`, Cubic threads), `.github/workflows/reusable-pr-review.yml`, `tests/scripts/ci/review_gate/` (mirrors the new tree).
**How to verify:** `pytest tests/scripts/ci tests/architecture -q`; a PR's gate report names the chain entries tried and the Precision footer.
**Notes / rollback:** Whether Cubic answers a request posted by `github-actions[bot]` is reported in the PR; if it does not, the entry falls through (fixes: a fine-grained PAT for that one comment, or Cubic's open-time auto-review). Revert the PR to restore the flat package.

## 2026-12-14 — Smart Notes: derived fields follow their source; AnkiVocabulary 1.6.0 ranking

**What:** A generic opt-in `FieldDep.recompute` flag: when a run changes a source field, a filled dependent with the flag is remade (written only if different, cleared if the source no longer yields anything). AnkiVocabulary 1.6.0 uses it for its relation, audio-filename and relation-TTS rows; ranks synonyms and antonyms by substitutability in the note's sentence, closest first (antonyms now picked first); never lists the head word. Applying the sample update runs a background, undoable pass over existing notes (no LLM). The Browser gets "✨ Omnia · Regenerate fields…" for resumable, chunked full re-runs.
**Why:** The closest-synonym chip showed a word picked from an older Synonyms list, because filled fields were never recomputed when their source changed.
**Files:** `src/omnia/plugins/intelligence/smart_notes/engine/…` (FieldDep.recompute, cascade), sample-update refresh pass, Browser regenerate action, `docs/samples/ankivocabulary/{smart_notes.json,sample.md,guide*.md}`; PR #392.
**How to verify:** `pytest tests/plugins/intelligence/smart_notes -q`; in Anki, Sample Library → AnkiVocabulary → Update → tooltip "updated N field(s) on M note(s)"; the ≈ chip shows the first Synonyms entry.
**Notes / rollback:** `Word (quiz)` and explained rows never follow automatically (no silent LLM spend). Undo the refresh with Anki's Undo; revert PR #392 to drop the flag.

## 2026-12-14 — omnia-infer 1.1 pinned: speeds, prepare from the card, native pieces (this PR)

**What:** Omnia's runtime pin moved to omnia-infer 1.1.0. What reaches the learner and the operator:
- **Per-machine speeds:** each text model in `GET /admin/models` carries an estimated speed for this machine before any download, measured after a prepare. With the vendored client at 1.1.0, the endpoint card's "about N tokens/s here" / "measured N tokens/s here" from #387 now shows.
- **Prepare from the card** (#387): the card prepares a missing runtime before it downloads, after a confirm.
- **vllm-metal on the Mac:** Qwen3 4B on a Mac's GPU now prefers vllm-metal (macOS 15+). It batches several answers at once, but a cold start takes about 25 s against llama.cpp's 5 s, and a Mac that served the model on llama.cpp must prepare for GPU again (about 520 MB + 2.3 GB), or keep llama.cpp with `[backends] "text.gpu" = ["llamacpp"]` in the runtime home's `config.toml`.
- **Rust KV keys:** a server's `[kv]` extra installs `omnia-infer-kv` (abi3 wheels on PyPI) for the KV keys and prefix index. A desktop never installs it.
- **Go gateway workers:** a server with `[gateway] workers = N` can run `worker = "go"`, which is several times the Python workers' throughput.
- **Per-platform kit:** each release attaches `omnia-infer-<version>-<os>-<arch>.zip` + `SHA256SUMS`, and the runtime fetches native pieces (the gateway worker, the extension wheels) from its platform's kit.

The vendored client gains the optional `speed` field and nothing is removed. The omnia-infer guide gains a Watch out line on the Mac's engine change (EN + VI).
**Why:** every omnia-infer install follows the newest tag, and the card's speeds need the 1.1 client.
**Files:** `src/omnia/core/system/native_runtimes/omnia_infer/spec.py`, `scripts/packaging/contract_vendor.py`, `vendor/universal/omnia_infer/**` + `omnia_infer.manifest.json`, `3rdparty/omnia-infer`, `tests/core/system/native_runtimes/omnia_infer/test_spec.py` + `report/test_capabilities.py` (speed set through `dataclasses.replace` now that the field exists), `docs/guidance/ai-settings/omnia-infer{,.vi}.md`.
**How to verify:** `pytest tests/core/system/native_runtimes/omnia_infer tests/scripts/packaging -vv`; in Anki, Native runtimes → Update, then the local gateway's `/health` reports `1.1.0` and the Keys card shows a speed on each text model.
**Notes / rollback:** revert the pin commit, run `python -m scripts.packaging.contract_vendor`, then Update the runtime. To stay on llama.cpp on a Mac's GPU, set `[backends] "text.gpu" = ["llamacpp"]` in the runtime home's `config.toml`.

---

## 2026-12-14 — Free model reviewers in the review gate: `gemini`, `groq`, `openrouter` (this PR)

**What:** Three new review-chain entries, one per free provider, speak the OpenAI-compatible chat API and review the PR head: the diff is split per file/hunk into chunks that fit each provider, skipped files (lock, vendored, generated, golden/fixture, binary) are named, and the answer is strict JSON findings (path, a real diff line, Critical/Major/Minor/Trivial, title, body) validated by a per-provider parser with one retry. The first entry that can review posts ONE PR review per head (inline threads + a summary naming provider and model); a re-run on the same head reuses it, a later head reviews only files changed since. Unresolved Critical/Major model threads block like CodeRabbit's; Minor/Trivial go to the Tech debt issue with their source. Each entry falls through on its own (no key, 429/quota/token limit, 5xx, timeout, malformed output twice) with its reason in the gate report. Auto-merge now rechecks the blocking threads right before merging (td:543d36db), and a Tech debt run whose comments would not be read back keeps the issue body (td:1e5cc0fb). Cubic's comments are ignored.
**Why:** CodeRabbit's quota ran out, Gemini Code Assist's consumer app and GitHub Models are gone, so `coderabbit,off` approved PRs with no review.
**Files:** `.github/actions/review-gate/review_gate/llm/` (`diff/`, `prompt`, `chat`, `findings`, `review`, `thread`, `source`, `providers/{gemini,groq,openrouter}`), `review_gate/{__main__,chain,outcome,pull_request,recheck}.py`, `.github/actions/review-gate/action.yml`, `.github/workflows/{reusable-pr-review,pr-pipeline}.yml`, `.github/actions/tech-debt/tech_debt/{collect,__main__}.py`, `tests/scripts/ci/review_gate/llm/`.
**How to verify:** `pytest tests/scripts/ci -q`; on a PR, the gate comment's Chain lists `gemini` (or the entry that answered) and the PR carries a review "Gemini review of `<sha>`" with inline findings.
**Notes / rollback:** set `REVIEW_CHAIN=coderabbit,off` on a repo to switch the model entries off without a code change; revert this PR to remove them. Defaults: `gemini-3.5-flash`, `openai/gpt-oss-120b`, `nvidia/nemotron-3-ultra-550b-a55b:free` (override with `REVIEW_MODELS`).

---

## 2026-12-15 — Prepare + Download from the endpoint card, per-machine speeds (omnia-infer 1.1 Part 2)

**What:** The AI settings endpoint card can prepare a model's runtime and download it in one Save (one confirmation on a remote server), and each text model row shows its speed on that machine (estimated before download, measured after prepare). omnia-infer 1.1 D40 provides the estimates and calibration.
**Why:** A remote model was unusable until its operator prepared the runtime; learners could not tell which models run fast enough on their machine.
**Files:** `src/omnia/core/system/native_runtimes/omnia_infer/report/{capabilities,reasons}.py`, `core/intelligence/providers/infer/admin/client.py`, `gui/intelligence/settings/.../controllers/installs/download.py`, `web/05-installed-models.js`, `docs/guidance/ai-settings/omnia-infer{,.vi}.md`; ADR-100; PR #387 (omnia-infer #70).
**How to verify:** `pytest tests/gui/intelligence/settings/test_model_downloads.py tests/core/system/native_runtimes -q`; in Anki, AI settings → an omnia-infer endpoint card → pick a not-prepared model → Save.
**Notes / rollback:** Speeds appear only after the vendored client pin moves to 1.1.0. `pending_pick` entries gained a fifth field (`phase`); four-field entries still read. Revert PR #387 to undo.

---

## 2026-12-14 — omnia-infer 1.0 pinned: a stable contract and rolling upgrades (this PR)

**What:** Omnia's runtime pin moved to omnia-infer 1.0.0. HTTP `/v1` (routes and error codes), the client, the CLI, the config keys, the metrics and the wire contracts are now frozen: they change only additively until a 2.0, and a compatibility checker (`contracts/http/v1/` plus `tests/contracts/test_http_compat.py`) fails any release that removes or changes what 1.0 served. A multi-worker gateway can be recycled one worker at a time (`POST /admin/gateway/recycle`), and a node agent told to stop drains first (its requests move to copies elsewhere, `agent --drain-seconds`), so a cluster upgrades with no failed request. On Windows, a crashed gateway worker no longer leaves the shared socket dead: the supervisor binds it again and restarts every worker on it (single acceptor; more workers add no throughput there). The vendored client is unchanged apart from its version, no new HTTP error code reaches it, so no new EN/VI words and no guide change.
**Why:** every omnia-infer install (server, Omnia's pin, the Mac runtime) follows the newest tag; 1.0 is the stability promise Omnia's client can rely on.
**Files:** `src/omnia/core/system/native_runtimes/omnia_infer/spec.py`, `scripts/packaging/contract_vendor.py`, `vendor/universal/omnia_infer/__init__.py` + `omnia_infer.manifest.json`, `3rdparty/omnia-infer`, `tests/core/system/native_runtimes/omnia_infer/test_spec.py`.
**How to verify:** `pytest tests/core/system/native_runtimes/omnia_infer tests/scripts/packaging -vv`; in Anki, Native runtimes → Update, then the local gateway's `/health` reports `1.0.0` and a prepared model answers.
**Notes / rollback:** revert the pin commit, run `python -m scripts.packaging.contract_vendor`, then Update the runtime. A desktop `serve` behaves as in 0.20 (its own agents stop with no drain).

## 2026-12-14 — CI review series #378/#382/#383/#384: the shared gate, the Tech debt issue, trusted item comments (this PR)

**What:** This entry sums up the series; the entries below give each step's detail.
- **The shared review gate reads review-body findings** (#378, #383). It blocks on a Critical/Major in any CodeRabbit body layout (outside diff, the per-severity sections, the architecture lists) until a later review drops it, and its report lists what is still open.
- **One report per head** (#384). Each head SHA gets its own gate comment (`<!-- omnia-review-gate head=<sha> -->`). A rerun edits that comment, and older heads are hidden as outdated.
- **The Tech debt issue** (#378, #384). Every non-blocking finding becomes an item, with one comment per merged PR (`<!-- tech-debt-pr=N -->`, split when it would pass GitHub's limit). The issue body is an index of those comments. A finding whose item was already ticked comes back on a newer PR as a recurrence with a new id. `Fixes td:<id>` ticks an item, and a removed file marks it obsolete.
- **The touched-debt reminder** (#382). A sticky PR comment lists the open items in the PR's changed files, each with its `Fixes td:<id>` line.
- **Trusted item comments** (this PR). The ledger reads `tech-debt-pr` comments from the bot or from anyone whose `author_association` is OWNER, MEMBER or COLLABORATOR, and ignores everyone else's.
**Why:** findings below Major were lost at merge, and Majors in review bodies were approved silently. The other three repos' item comments were posted by a local migration under the owner's login, so only the bot's comments would have been read.
**Files:** `.github/actions/{review-gate,tech-debt}/`, `.github/workflows/{pr-pipeline,reusable-pr-review}.yml`, `scripts/dev/tech_debt_touched.py`, tests under `tests/scripts/ci/`.
**How to verify:** `pytest tests/scripts/ci -q`.
**Notes / rollback:** the workflow's `GITHUB_TOKEN` (`issues: write`) may PATCH any issue comment in its repo; GitHub's app permission table lists only "Issues: write", with no author check. So a person's item comment is ticked where it is and never copied. The three callers pin the action by SHA and are bumped in small PRs. Rollback: revert, and the ledger trusts only the bot and the repo owner's login again.

---

## 2026-12-14 — The gate reads every review-body finding and counts what is open

**What:** The review gate now reads the rest of CodeRabbit's review-body layouts. One is a large review's "Major/Minor/Nitpick comments: N" sections, where CodeRabbit keeps only Critical findings inline. The others are the file-less "Advisory architecture findings" list and the "Architecture review" rows. A Critical/Major entry in any of them blocks until a later review no longer lists it. A body entry that a CodeRabbit thread already holds (same path and title) counts as that thread, but a resolved thread never clears a Critical/Major that the newest body still lists. The gate report gains an "Open findings" line: Critical/Major counts by place (threads or review body), plus the non-blocking counts. The Tech debt collector picks up those Minor/Trivial/Nitpick entries with their real severity; architecture items are listed as "(no file)". Without a verdict file, a Claude shard verdict can now come only from a comment by `claude[bot]` written after the review step started (the comment id is still attached for the marker board), and Claude notes count only from `claude[bot]`. A full Claude review resets the shard's earlier notes; only a delta review keeps notes on files it did not list.
**Why:** The gate approved omnia-infer #65 while its review body listed 21 Majors, and its report did not show what remained open.
**Files:** `.github/actions/review-gate/review_gate/{coderabbit/{review_body,reading,tally,thread},outcome,report}.py`, `fixtures/{severity_sections_major,architecture_major}.json`, `.github/actions/tech-debt/tech_debt/{collect,claude_notes,item,__main__}.py`, `.github/workflows/reusable-pr-review.yml`, `scripts/dev/tech_debt_touched.py`.
**How to verify:** `pytest tests/scripts/ci -q` (the recorded #65 and #382 bodies).
**Notes / rollback:** a merged PR whose newest body still lists a Major stays BLOCKING if re-run. Rollback: revert the PR, and the gate goes back to reading only the outside-diff layouts.

---

## 2026-12-14 — Tech debt: section labels, thread/body dedupe, the PR's touched-debt comment

**What:** CodeRabbit body-only findings with no severity are labelled `Outside diff (no severity)` or `Actionable (no severity)` (never `Unlabelled`), and a body entry with a CodeRabbit thread of the same path and title, resolved or not, is dropped. The review gate lists those severity-less entries as non-blocking notes on its report. A new `--mode touched` of the action keeps one sticky PR comment (`<!-- tech-debt-touched -->`) listing the open items in the PR's changed files with `Fixes td:<id>` lines; `python -m scripts.dev.tech_debt_touched` prints the same list locally. A Claude delta review no longer drops earlier notes on files it did not review.
**Why:** "Unlabelled" told the reader nothing and duplicated threads; a new PR did not learn which debt sat in the files it changed.
**Files:** `.github/actions/tech-debt/{action.yml,tech_debt/{collect,touched,github,ledger,claude_notes,__main__}.py,fixtures/current_reviews.json}`, `.github/actions/review-gate/review_gate/{coderabbit/{review_body,reading,thread},outcome,report}.py`, `.github/workflows/pr-pipeline.yml`, `scripts/dev/tech_debt_touched.py`, tests under `tests/scripts/{ci,dev}/`.
**How to verify:** `pytest tests/scripts/ci tests/scripts/dev -q`; `python -m scripts.dev.tech_debt_touched` on a branch.
**Notes / rollback:** the existing issues' `Unlabelled` items were rewritten once by a local run (ids unchanged: the id hashes source, path and title only). Rollback: revert the PR; old items keep their new labels harmlessly.

---

## 2026-12-13 — The shared Tech debt issue; the gate reads review-body findings (this PR)

**What:** A shared composite action `.github/actions/tech-debt` (its `tech_debt` package) runs after every merged PR in all four repos. It adds the PR's open non-blocking findings (CodeRabbit Minor/Trivial/Nitpick threads, the findings its review bodies list outside any thread, the Claude review's non-blocking notes) to one pinned issue per repo titled "Tech debt", as checklist lines with a stable `td:<id>`. It ticks the items a merged PR names with `Fixes td:<id>`, and the open items whose file is gone. The review gate now also blocks on a Critical/Major finding listed only in the newest CodeRabbit review body ("Outside diff"), until a review of a later commit no longer lists it.
Alongside, the test matrix and coverage shared by `ci.yml` (main) and `pr-pipeline.yml` (PRs) moved into one `reusable-tests.yml`, and `pr-review.yml` became `reusable-pr-review.yml` (shared workflows carry the `reusable-` prefix; the other repos' SHA pins keep the old path working until they bump) (lint only on PR changes, the badge only on main, coverage still not a gate).
**Why:** Minor findings were lost at merge, and an outside-diff Major could be approved silently because only threads were judged.
**Files:** `.github/actions/tech-debt/{action.yml,tech_debt/*,fixtures/*}`, `.github/workflows/{reusable-tests,reusable-pr-review,tech-debt-caller,ci,pr-pipeline}.yml`, `.github/actions/review-gate/review_gate/coderabbit/{review_body,reading,poller,severity,thread}.py`, `review_gate/pull_request.py`, `tests/scripts/ci/{tech_debt,review_gate}/`, `.github/pull_request_template.md`, `.claude/WORKFLOW.md`.
**How to verify:** `pytest tests/scripts/ci -q`; locally, `PYTHONPATH=.github/actions/tech-debt:.github/actions/review-gate python3 -m tech_debt --repo <owner/name> --seed 50 --dry-run` prints the issue body it would write.
**Notes / rollback:** a merge by the pipeline's GITHUB_TOKEN fires no `closed` event, so the pipeline runs the action after its Auto-merge and `tech-debt-caller.yml` covers a merge by a person. CodeRabbit's current layout puts no severity on outside-diff entries; those are kept as `Unlabelled` debt and do not block. Rollback: revert the PR; the issue stays as a plain checklist.

## 2026-12-13 — omnia-infer 0.20 pinned: Whisper on the Mac GPU (this PR)

**What:** Omnia's runtime pin moved to omnia-infer 0.20.0. Every Whisper model now runs on Apple silicon's GPU in GPU mode (the `mlx_whisper` engine, its own env and an MLX variant per Whisper id); on an M4, Whisper medium answers a 3.4 s recording in 1.9 s instead of 7.3 s. The model ids, `/v1` and the vendored client are unchanged (only its version moved), and no new HTTP error code reaches the client, so no new EN/VI words.
**Why:** every omnia-infer install (server, Omnia's pin, the Mac runtime) follows the newest tag; this one makes GPU mode real for speech on a Mac.
**Files:** `src/omnia/core/system/native_runtimes/omnia_infer/spec.py`, `scripts/packaging/contract_vendor.py`, `vendor/universal/omnia_infer/__init__.py` + `omnia_infer.manifest.json`, `3rdparty/omnia-infer`, `tests/core/system/native_runtimes/omnia_infer/test_spec.py`.
**How to verify:** `pytest tests/core/system/native_runtimes/omnia_infer tests/scripts/packaging -vv`; in Anki, Native runtimes → Update, prepare a Whisper model in GPU mode, then a spoken answer is transcribed.
**Notes / rollback:** revert the pin commit, run `python -m scripts.packaging.contract_vendor`, then Update the runtime. Which speech model and mode Omnia uses is unchanged.

## 2026-12-13 — Note type settings as full copies with card scopes; hands-free and re-check fixes; the check as a side panel (this PR)

**What:** A saved note type keeps every per-note-type value (ADR-098), and a card template may have its own copy under its note type (card > note type > feature, a deck's own Auto Flip row still on top). A startup completion freezes existing partial overrides at what they read today. The Note types popover nests cards under their note type, counts values that differ from the default now, and Save pins the defaults right after adding. Voice Answer loses its Note types button. Hands-free listening opens the device's own format and falls back to press-to-stop when the live stream is dead or silent (ADR-099). A re-check that names an endpoint alone uses Omnia's default speech model. The Pronunciation check opens in a resizable right-side panel (a kit asset), its width remembered.
**Why:** saved note types silently followed later default edits; counts meant stored keys; learners asked for per-card settings; hands-free could deliver an empty answer (graded Again) when the live reader heard nothing; the re-check said "no speech model chosen" beside a transcript that model had made.
**Files:** `src/omnia/core/components/config/note_types/{overrides,resolver,completion}.py`, `src/omnia/core/manager.py`, `src/omnia/gui/shell/settings/note_types/*`, `src/omnia/gui/shell/settings/web/{04-map,06-note-types}.js`, `note-types.css`, `src/omnia/plugins/reviewing/{audio_speed,voice_answer}/…`, `src/omnia/core/intelligence/speech/{audio/live_input,listening/*}.py`, `src/omnia/plugins/reviewing/voice_answer/listening/hands_free.py`, `src/omnia/core/intelligence/providers/hub/{provider_configs,builder}.py`, `src/omnia/gui/shell/kit/web/side-drawer.*`, `pronunciation-panel.*`, `src/omnia/gui/reviewing/voice_answer/web/pronunciation.*`, guides under `docs/guidance/`.
**How to verify:** `pytest tests/core/components/config/note_types tests/gui/shell/settings tests/core/intelligence/speech tests/plugins/reviewing tests/core/intelligence/providers/hub -q`; in Anki, Auto Flip → Note types → add "Name › card", Save; Voice Answer in Auto mode answers or switches to press to stop; the 🗣 check opens on the right and keeps a dragged width.
**Notes / rollback:** the completion only adds keys (back up the config before the first start on a profile); reverting leaves full copies in place, which an older build reads as overrides. Hands-free on the maintainer's microphone still needs live verification: read the `listen ended:` log line.

## 2026-12-12 — omnia-infer 0.19 pinned: the router tokenizer (this PR)

**What:** Omnia's runtime pin moved to omnia-infer 0.19.0. For a vLLM model with several replicas and KV events, the router now tokenizes prompts itself (the model's own tokenizer and chat template, in a few spawn lanes) instead of asking a replica's `/tokenize` before each request. It is opt-in: it needs the server-only `[kv]` extra and `kv_events`; a desktop never takes it. The vendored client was re-vendored and only its version moved; no new HTTP error code reaches the client, so no new EN/VI words.
**Why:** every omnia-infer install (server, Omnia's pin, the Mac runtime) follows the newest tag; without `[kv]`/`kv_events` the gateway and the wire behave as before.
**Files:** `src/omnia/core/system/native_runtimes/omnia_infer/spec.py`, `scripts/packaging/contract_vendor.py`, `vendor/universal/omnia_infer/__init__.py` + `omnia_infer.manifest.json`, `3rdparty/omnia-infer`, `tests/core/system/native_runtimes/omnia_infer/test_spec.py`.
**How to verify:** `pytest tests/core/system/native_runtimes/omnia_infer tests/scripts/packaging -vv`; in Anki, Local models → Update, then a chat with a local model answers.
**Notes / rollback:** revert the pin commit, run `python -m scripts.packaging.contract_vendor`, then Update the runtime.

## 2026-12-12 — omnia-infer 0.17–0.18 pinned: cache-aware routing, multi-process gateway workers (#372, this PR)

**What:** Omnia's runtime pin moved through two omnia-infer releases. 0.17.0 adds cache-aware routing for a vLLM model with several replicas: the router reads KV events to send a prompt to the replica already holding its prefix (`[engines.vllm] kv_events`, opt-in, off by default). 0.18.0 adds multi-process gateway workers (`[gateway] workers`, opt-in): several gateway processes share one port under a supervisor; the default of one worker serves exactly as 0.17 did. The vendored client was re-vendored at each step and only its version moved; no new HTTP error code reaches the client, so no new EN/VI words.
**Why:** every omnia-infer install (server, Omnia's pin, the Mac runtime) follows the newest tag; without `kv_events`/`workers` the gateway and the wire behave as before.
**Files:** `src/omnia/core/system/native_runtimes/omnia_infer/spec.py`, `scripts/packaging/contract_vendor.py`, `vendor/universal/omnia_infer/__init__.py` + `omnia_infer.manifest.json`, `3rdparty/omnia-infer`, `tests/core/system/native_runtimes/omnia_infer/test_spec.py`.
**How to verify:** `pytest tests/core/system/native_runtimes/omnia_infer tests/scripts/packaging -vv`; in Anki, Local models → Update, then a chat with a local model answers.
**Notes / rollback:** the tag archive's sha256 is pinned in both `spec.py` and `contract_vendor.py` (a test keeps them in step). Roll back by reverting the pin commit and running `python -m scripts.packaging.contract_vendor`, then Update the runtime.

## 2026-12-11 — omnia-infer 0.14–0.16 pinned: remote agents, route table, tenancy (#365, #367, this PR)

**What:** Omnia's runtime pin moved through three omnia-infer releases in one day. 0.14.0 lets a gateway place models on other machines' agents over TLS (`[nodes]`, opt-in); 0.15.0 routes from a route table the coordinator publishes (admin `GET /admin/routes`), with the same routing decisions; 0.16.0 adds tenancy (`[tenants]`, opt-in: fair turns per tenant, per-tenant limits, scoped tokens, admin `/admin/tenants`) and the new error code `429 rate_limited` with `Retry-After`. The vendored client was re-vendored at each step; 0.16's client knows `rate_limited`, so Omnia gives it its own EN/VI words.
**Why:** every omnia-infer install (server, Omnia's pin, the Mac runtime) follows the newest tag; without `[nodes]`/`[tenants]` plain `serve` and the wire behave as before.
**Files:** `src/omnia/core/system/native_runtimes/omnia_infer/{spec.py,report/reasons.py}`, `scripts/packaging/contract_vendor.py`, `vendor/universal/omnia_infer/**` + `omnia_infer.manifest.json`, `3rdparty/omnia-infer`, `tests/core/system/native_runtimes/omnia_infer/{test_spec.py,report/test_reasons.py}`.
**How to verify:** `pytest tests/core/system/native_runtimes/omnia_infer tests/scripts/packaging -vv`; in Anki, Local models → Update, then a chat with a local model answers.
**Notes / rollback:** the tag archive's sha256 is pinned in both `spec.py` and `contract_vendor.py` (a test keeps them in step). Roll back by reverting the pin commit and running `python -m scripts.packaging.contract_vendor`, then Update the runtime.

## 2026-12-11 — Journey preview: Anki's same-day Hard and sub-day waits with no steps (follow-up to #369)

**What:** The journey preview's FSRS now matches fsrs-rs where py-fsrs differs: a same-day (short-term) answer keeps stability from falling only for Good and Easy, so Hard may lower it (default preset, Good then Hard: S 2.3065 → 1.3334). With no learning or relearning steps, an Again, Hard or Good whose unrounded FSRS interval is under half a day keeps the card (re)learning for that long (a new card's Again: 0.212 days = 305 minutes) instead of graduating at one day, as Anki's rslib `states/{learning,relearning,review}.rs` do; Easy and intervals of half a day or more still graduate in whole days. Anki allows these short waits only when the preset's own parameters hold `w17 > 0` and `w18 > 0` (none for an unoptimised preset), read into `Scheduling.short_term`; `FsrsModel.days()` gives the unrounded interval.
**Why:** CodeRabbit's two Minor findings on #369: both were real gaps against Anki 25.09 (fsrs-rs 5.2.0).
**Files:** `src/omnia/gui/reviewing/word_mastery/journey/{fsrs,scheduler}.py`, `tests/gui/reviewing/word_mastery/journey/{test_fsrs,test_scheduler}.py`.
**How to verify:** `pytest tests/gui/reviewing/word_mastery/journey -vv`.
**Notes / rollback:** Anki's opt-in "short-term with steps" toggle is not modelled (off by default): with steps, steps decide. On a learning card Anki floors Easy at Good's rounded interval + 1 even when Good stays on a step; the preview floors it only when Good graduates.

## 2026-12-11 — Memory Stages: an interactive journey preview, answered with Again/Hard/Good/Easy (#369)

**What:** A card template's journey preview is answered with Anki's four grade buttons on its back (keys 1–4), each labelled with how long it makes the card wait; the grade decides the next simulated review, and Undo steps back. `journey/fsrs.py` is FSRS-6 for all four grades (first answer, same-day short-term step, recall with the Hard penalty and Easy bonus, lapse, damped and mean-reverted difficulty; FSRS-5/4.5 sets filled); the new pure `journey/scheduler.py` `CardScheduler` is Anki's scheduler for one simulated card (learning/relearning steps, lapses, intervals kept in order, no fuzz); `journey/simulation.py` builds each review from the one before (a lapse lowers the form, otherwise it holds) and `journey/caption.py` says what each answer did. Also: the save warning is one line over the page, and a swap pair's finding stays under that pair.
**Why:** the preview only walked a Good streak, so it could not show lapses or Hard/Easy; the maintainer asked for Anki's own buttons with the grade deciding the path.
**Files:** `src/omnia/gui/reviewing/word_mastery/journey/{fsrs,scheduler,simulation,caption,preview,view}.py`, `src/omnia/gui/reviewing/word_mastery/form.py`, `src/omnia/gui/shell/settings/web/page.css`, `docs/guidance/memory-stages/*`, `tests/gui/reviewing/word_mastery/journey/*`.
**How to verify:** `pytest tests/gui/reviewing/word_mastery -vv`; in Anki, Memory Stages → a template tab → Preview → Flip, then answer with the grade buttons and Undo.
**Notes / rollback:** pure simulation: it never reads or writes the card's schedule. The short-term Hard rule and sub-day waits were corrected in the follow-up above.

## 2026-12-11 — One shared PR review for every repo: pr-review.yml, the review gate action, REVIEW_CHAIN

**What:** The PR-description check, the Claude review (scope, shards, combine) and the CodeRabbit review gate are ONE reusable workflow, `.github/workflows/pr-review.yml` (`workflow_call`), that omnia, omnia-infer and the two clippers call beside their own tests; it returns one `verdict` and each repo's Auto-merge reads it with explicit results. The gate is a composite action (`.github/actions/review-gate/`) around the `review_gate` package: for the head it blocks at once on a CodeRabbit review skipped or paused by configuration (a check skipped as "No files to review" counts as reviewed: the open threads decide), blocks while a Critical/Major CodeRabbit thread is unresolved (Minor never blocks) (outdated ones too), approves once none is, and falls through the repo variable `REVIEW_CHAIN` (e.g. `coderabbit,off`) only when CodeRabbit is unavailable with nothing open. `REVIEW_CHAIN` is the only review switch (`CLAUDE_REVIEW` is gone); `claude.yml` is callable for the other repos' `@claude` mentions.
**Why:** four drifting copies of the review jobs, the paused Claude review, and a merge gate that must never merge an unreviewed head.
**Files:** `.github/workflows/{pr-review,pr-pipeline,claude}.yml`, `.github/actions/review-gate/{action.yml,review_gate/**,fixtures/*.json}`, `scripts/ci/{review_shards,review_plan,review_marker,marker_board}.py`, `.coderabbit.yaml`, `tests/scripts/ci/**`.
**How to verify:** `pytest tests/scripts tests/architecture`; `actionlint .github/workflows/*.yml`; a PR's "Review / Review gate" comment names its verdict, source and open findings.
**Notes / rollback:** callers pin `osirisQdt2810/omnia/.github/workflows/pr-review.yml@<sha>` and pass `tools-ref` = the same sha; bump both to take a change. Shard ids are `[A-Za-z0-9_-]`; a marker records the shard areas' digest, so changing a repo's areas re-reviews its shards in full once. Re-run a blocked gate by toggling the `automerge` label.

## 2026-12-10 — Memory Stages: template tabs, grouped settings, a learning-journey preview; kit dropdowns over everything; clipper install reasons (ADR-097)

**What:** Memory Stages' card templates are tabs (name + status icon ● / 🔓 *open/all* / 🔒; the sentence in the tooltip and, for the selected tab, on a line under the strip with the unlock chain; a red dot on a tab whose setup blocks; the strip scrolls sideways with faded edges, never wraps; the tab is remembered per note type across Undo and a language switch). A tab's settings are in groups: Asking, Swaps at the Type level, Unlocking, Advanced (folded); the two Advanced options have new EN/VI help with examples. The old Card/Form/side preview box and Anki's previewer window are replaced by **Preview** in the tab: a native page covers the settings window (`FrameHost.cover`, implemented by `WebDialog.cover`) with a card webview set up as Anki's previewer's (`anki_compat.card_webview` / `show_card_side`), showing one random note's card review after simulated review (FSRS-6 Good streak from the preset's parameters, desired retention, maximum interval and learning steps; each review planned by the plugin's own `ShowPlanner`; forward only; ends at the first swapped Type, else Type, else 12 reviews; then another note), with an info bar and a one-line reason, Flip (typed/picked answer compared as Anki compares it) and Next. Separately, every kit dropdown list opens on `<body>` in fixed position and flips up near the window's foot; and a failed clipper install now logs its traceback and says its reason, with commands run in a child environment (no PYTHONPATH/PYTHONHOME, Homebrew/MacPorts on PATH, no git prompt, tools resolved to full paths: "needs git").
**Why:** the maintainer's batch: clearer template setup, a preview that shows how a real card travels, the Language list cut off in Voice Answer's per-card form, and two Upgrade presses that logged "NoneType: None".
**Files:** `gui/reviewing/word_mastery/{page,form,inspector,dialog}.py`, `gui/reviewing/word_mastery/journey/{fsrs,simulation,caption,preview,view}.py`, `gui/reviewing/word_mastery/web/page.{js,css}`, `gui/reviewing/word_mastery/help/{en,vi}.py`, `plugins/reviewing/word_mastery/overlay/preview.py`, `core/system/anki_compat/{ui,cards,__init__}.py`, `gui/shell/kit/{web_dialog.py,embedded/{page,frames}.py}`, `gui/shell/settings/dialog.py`, `gui/shell/settings/web/{03-controls,04-cards,04-map,05-form}.js`, `page.css`, `plugins/intelligence/smart_notes/clippers/install/commands.py`, `gui/shell/clippers/installs.py`, `core/system/native_runtimes/venvs/{process,__init__}.py`, `docs/guidance/memory-stages/*`, `scripts/dev/guide_shots/{lists/memory-stages.json,shot_list/schema.py,driver/{director.py,surfaces/settings.py}}`.
**How to verify:** `pytest tests/gui/reviewing/word_mastery tests/plugins/reviewing/word_mastery tests/gui/shell tests/core/system/anki_compat tests/plugins/intelligence/smart_notes/clippers`; `python -m scripts.dev.guide_shots --guides memory-stages` (scratch Anki): 03/04 show the tabs, 12–14 the journey (choice, cue, type with a swap).
**Notes / rollback:** `open_card_previewer` / `previewer_show_card` / `previewer_turn_over` are gone (no caller left). The journey is a simulation: it never reads or writes the card's schedule. The clipper failures' root cause could not be read back (the traceback was the thing being lost); both candidate causes (inherited interpreter variables, a Dock-started Anki's minimal PATH) are handled and the next failure will say its reason. The guide-shots director now seeds `random` per picture.

## 2026-12-10 — Memory Stages: one answer box, inline cue box, trial render, preview in Anki's previewer; Voice Answer card rows (ADR-096)

**What:** Memory Stages' **Answer by** and **Key phrases** are gone: a card with an answer field is answered in one box (its own `{{type:}}` or the added one), and a cue draws that box inline, mirroring keystrokes into the real `#typeans`. The setup check renders each front/back swap pair on up to 20 notes through the reviewer's template copy (a broken render or blank front blocks; the answer left showing warns), and a review showing whose swap breaks is drawn without it. Findings about one pair show under that pair. The settings page's preview is one box per note type (Card / Form / Front side / Back side) that opens a random card in Anki's own previewer with a forced plan. Interview Speaking 1.9.0 drops the removed keys. Voice Answer's per-card rows now lay out like the rest of the form (label and help left, control right); a refused save clears the toast it would have left; the Auto-mode text names "Start listening after"; the dead 0.4 s floor is gone.
**Why:** the maintainer's review of the Memory Stages page and its follow-up decisions (ADR-096), and the #359 review leftovers.
**Files:** `plugins/reviewing/word_mastery/{overlay/{builder,answer,preview},rendering/{renderer,outcome},stages/{render_trial,setup_checks,template_spec},quiz/cues}.py`, `gui/reviewing/word_mastery/{form,inspector,page,note_type_edit,fields}.py`, `gui/reviewing/word_mastery/web/{page,overlay}.{js,css}`, `gui/reviewing/word_mastery/help/{en,vi}.py`, `core/system/anki_compat/{cards,ui}.py`, `gui/shell/settings/web/{04-map,05-apply}.js`, `page.css`, `plugins/reviewing/voice_answer/{config,listening/hands_free}.py`, `plugins/samples/sample_library/catalog/declarations.py`, `docs/guidance/memory-stages/*`, `docs/samples/interview-speaking/*`, `scripts/dev/guide_shots/lists/{memory-stages,samples-interview-speaking,voice-answer}.json`.
**How to verify:** `pytest tests/plugins/reviewing/word_mastery tests/gui/reviewing/word_mastery tests/gui/shell/settings tests/plugins/samples`; in a scratch Anki, Memory Stages → Preview → Open in Anki's preview shows the chosen form and swap; a cue shows its box on the hint line.
**Notes / rollback:** stored `answer_mode` / `cue_phrases_field` stay stored and are ignored; reverting restores them. The previewer subclass relies on aqt's `MultiCardPreviewer` (25.09); a different shape makes the preview say it could not open.

## 2026-12-10 — Voice Answer per card: ticked cards, required key phrases, stemming switch, every card shape (ADR-095)

**What:** Voice Answer's "Fields per note type" is now per note type × card template: the note type's name opens a tick list (All cards or each template), ticked cards are chips with their own setup (✕ unticks, Undo restores), and a card without a **Key phrases field** is marked incomplete and never graded. A new per-card **Reduce words to their stem** switch. Voice Answer runs only on ticked cards of a configured note type. It grades every card shape it heard an answer on (covered key phrases ÷ phrases, its own bands, no help penalty), typing-box and Memory Stages choice cards included; the grading order decides against Answer Grading. "Grade speaking cards from coverage" → **Grade spoken answers**. Tier 2 reads every language when the chosen sentence-embedding model is multilingual. AnkiVocabulary 1.5.0 (mean2word: Word, stem off) and Interview Speaking 1.8.0 (All cards) preset it. Hands-free gets **Start listening after** (1 s default, 1–10 s) instead of a fixed 0.4 s, and the help says headphones are not normally needed.
**Why:** the maintainer's PR 2 of the grading redesign: each card says what it is graded on, and speech is measured everywhere.
**Files:** `core/components/config/note_types/card_setups.py`, `core/components/config/{fields,schema}.py`, `core/plugin.py`, `core/intelligence/providers/hub/builder.py`, `gui/shell/settings/form/controls/note_type_map.py`, `gui/shell/settings/form/{fields.py,choices/collection.py}`, `gui/shell/settings/web/{04-cards,04-map,05-apply}.js`, `page.css`, `document.py`, `plugins/reviewing/voice_answer/{__init__,config}.py`, `matching/{answer_source,checker,coverage,grading,reference,semantic}.py`, `listening/{controller,hands_free,voice_result}.py`, `feedback/tiers.py`, `reviewer/bridge.py`, `plugins/samples/sample_library/catalog/{declarations,folder}.py`, `gui/grading/settings/grading_status/page.py`, `docs/samples/{ankivocabulary,interview-speaking}/*`, `docs/guidance/{voice-answer,answer-grading,grading-status,memory-stages}/*`, `scripts/dev/guide_shots/lists/voice-answer.json`.
**How to verify:** `pytest tests/plugins/reviewing/voice_answer tests/gui/shell/settings tests/plugins/samples tests/core/components/config`; in a scratch profile with AnkiVocabulary installed, Voice Answer's map shows the chip mean2word; saying the word on mean2word measures 100%, a near form 0%.
**Notes / rollback:** an old entry reads as All cards and keeps its top-level keys; reverting this build leaves `cards` as an unknown key. omnia-infer does not serve a multilingual MiniLM yet (only the Omnia side recognises one).

---

## 2026-12-10 — One grader per answer: Answer Grading (was Typing Accuracy), core answer events, a help penalty, trusted sources (ADR-094)

**What:** the ease pipeline (now a package, `core/reviewer/ease_pipeline/`) folds the **first measured grade** and skips later graders; rules (Overdue Guard) fold at their own position; every measured grade carries its source (typed/choice/spoken). Grading Status gets a **Grading order** page (drag, ↑/↓, per note type, a warning when a rule precedes a grader) and lines "Graded by …" and "Help deduction". New core seams: `AnswerEvents` (`ctx.answers`; templates send `omnia:answer:quiz:…`) and the help penalty (`declare_penalty`). Typing Accuracy is renamed **Answer Grading** (`answer_grading`) with a one-way migration of its section, note-type overrides, enabled flag and stats table; it gains a **Choice** section (clicks and quizzes: Again/Hard/Good by share right, a per-question slow deduction) with its own stats tab. Memory Stages grades nothing (self-mark panel removed; a click publishes an event; a cue or a spoken choice declares a penalty; `choice_spoken_penalty`). Overdue Guard trusts by source (`trust_typed`/`trust_spoken`/`trust_choice`). Samples: Learning Quiz 1.3.0, Interview Speaking 1.7.0, AnkiVocabulary 1.4.0 send the new message.
**Why:** each plugin owns its own scale; a later grader can no longer overwrite an earlier measurement, and the learner sees and chooses who decides.
**Files:** `core/reviewer/ease_pipeline/{sources,showing,penalties,fold,status,seam}.py`, `core/reviewer/answer_events.py`, `core/{plugin,manager}.py`, `core/components/config/repository/{section_rename,facade}.py`, `plugins/grading/answer_grading/**`, `gui/grading/answer_grading/**`, `plugins/reviewing/word_mastery/{__init__,config}.py` + `overlay/`, `bridges/auto_flip.py`, `stages/setup_checks.py`, `plugins/grading/overdue_guard/{config,__init__}.py` + `detection/`, `plugins/grading/settings/grading_status/{config,__init__}.py` + `pill/`, `ordering/`, `gui/grading/settings/grading_status/{page.py,web/order.*}`, `plugins/reviewing/voice_answer/__init__.py`, `docs/samples/{learning-quiz,interview-speaking,ankivocabulary}/*`, `docs/guidance/{answer-grading,memory-stages,overdue-guard,grading-status,glossary,voice-answer,auto-flip}/*`.
**How to verify:** `scripts/dev/run_tests.sh`; a scratch profile seeded with an old `[typed_accuracy]` section, overrides and stats rows: after start `[answer_grading]` holds them, the old section is gone and the stats rows are under `answer_grading_typed_log`; a slow right click gives Hard by Answer Grading (a choice); a Learning Quiz card is graded with Memory Stages off; a typed answer at a cue shows the help deduction in Grading Status.
**Notes / rollback:** upgrade every synced machine together (an older Omnia does not read `[answer_grading]`). Removed: `trust_measured_from`, `slow_answer_ms`, `omnia:word_mastery:score`, the self-mark panel, `add_score_adjuster`. Voice Answer only adapts here; its redesign (every card shape, per-template config, required key phrases, stemming) is the follow-up PR.

---

## 2026-12-10 — Memory Stages: swap lists per side, thresholds one line per kind, an Unlocking group (ADR-093)

**What:** each card template has two add-able swap lists at the Type level: **Front: ask from** (`front_swaps`, a field the front shows → a field of the same kind, never the answer field) and **Back: play audio** (`back_audio_swaps`, audio on the back → another audio field), one shared **Swap share** (70 %). At the Type level each side picks one pair whose target the note fills, seeded by card id + reps + side. The weak/middle/strong back-audio tier and its thresholds are gone. Thresholds are one line per kind (Choice; Type S·R; Secure S·R); an **Unlocking** group holds Secure, notes per day, Hold back below and Unlocked cards go first. The vertical "Back audio" label is fixed. AnkiVocabulary 1.3.0 uses the lists.
**Why:** the maintainer asked for any number of swaps on any field or audio the card actually shows, one rule for both sides, and a tidier settings page.
**Files:** `plugins/reviewing/word_mastery/stages/{swap_choices,template_spec,legacy_entry,forms,setup_checks}.py`, `rendering/{renderer,rewrite}.py`, `overlay/builder.py`, `gui/reviewing/word_mastery/{fields,form,note_type_edit,inspector}.py`, `web/page.{js,css}`, `help/{en,vi}.py`, `plugins/samples/sample_library/catalog/declarations.py`, `docs/samples/ankivocabulary/*`, `docs/guidance/memory-stages/*`.
**How to verify:** `pytest tests/plugins/reviewing/word_mastery tests/gui/reviewing/word_mastery tests/plugins/samples`; open Memory Stages on a scratch profile: + Add offers only fields the side shows.
**Notes / rollback:** old `swap_from/swap_to` and `back_audio` are read one way into the lists; an old `back_audio` that named text fields is flagged by the check until re-picked.

---

## 2026-12-10 — Interview Speaking 1.6.0: one note per question, and a merge for old notes

**What:** an Interview Speaking note holds one question and makes up to four cards from its content: Ask (Prompt + Answer), Order (the new **Parts** field), Shadow (Answer audio), Run (RunCues), opening one after another through Memory Stages' chain (Order after Ask, Shadow after Order, Run after Shadow). A note made before 1.6.0 (one marker field filled: AskCard, OrderCard, ShadowCard or RunCard) keeps making exactly its one card. Each front holds its body twice, once per branch of its gate: `{{#XCard}}…{{/XCard}}` (the old path, exactly as before) and "no marker AND the content"; only real note fields decide card generation (a `{{#Card}}` section counts from Anki 26.9 on, so it is not used). Checked on Anki 25.09 and 26.11. A sample-library tool, `interview_merge` (`InterviewMergePlan` pure, `InterviewMerge` glue), folds an old Order/Shadow/Run note into the Ask note of its question (same Prompt, else Topic plus StoryID/Beat): dry run first; applying fills Parts/Answer audio/RunCues, clears the target's AskCard, suspends and tags the old notes `omnia::merged` (never deletes), as one undo step.
**Why:** one question spread over four notes made the chain impossible and duplicated the question; the maintainer asked that existing notes never lose a card.
**Files:** `docs/samples/interview-speaking/{sample,guide,guide.vi}.md` + `images/`, `plugins/samples/sample_library/interview_merge/{plan,applier}.py`, `scripts/dev/guide_shots/lists/samples-interview-speaking.json`, tests `tests/plugins/samples/sample_library/{test_interview_one_note.py,interview_merge/}`.
**How to verify:** `pytest tests/plugins/samples`; the merge dry run on a scratch collection (never a real profile): build one with the 1.5.0 sample and old-shape notes, update to 1.6.0 (every old note keeps exactly its card), then `InterviewMerge(col).dry_run()` / `.apply()` and one `col.undo()` restores everything.
**Notes / rollback:** adding Parts is a schema change: the learner's next sync is a full sync (Upload). The merge has no menu entry: it is run by hand from Anki's Debug Console, and only after the maintainer approves it for their own collection. Conversation View reads tags and Prompt/Answer/Back, never the markers, so it needs no change.

---

## 2026-12-10 — Memory Stages: `window.omniaMastery` removed; a preview strip per template (PR 2 of 2)

**What:** card templates now read only core's `window.omniaCard`: Memory Stages no longer publishes `window.omniaMastery` or the `omnia:mastery` event. Each asking card template's row on the settings page has a preview strip: a sample note of the note type, asked as a choice, a cue, typed, and typed from the swapped field, on the block's current edit (`OverlayBuilder.preview`, the page's `preview` op).
**Why:** PR 1 moved the shipped samples to `window.omniaCard`, so the identity-only bridge had no reader left; the preview lets a learner see a setup before reviewing.
**Files:** `plugins/reviewing/word_mastery/{__init__,bridges/template,overlay/builder}.py`, `gui/reviewing/word_mastery/{form,page,inspector}.py`, `web/page.{js,css}`, `docs/guidance/memory-stages/README{,.vi}.md` (step 12 and its picture), `scripts/dev/guide_shots/lists/memory-stages.json`.
**How to verify:** `pytest tests/plugins/reviewing/word_mastery tests/gui/reviewing/word_mastery`; open Memory Stages on a scratch profile with AnkiVocabulary installed: the mean2word row shows **Preview** with four words, the cue, and Example 1 with the word hidden.
**Notes / rollback:** a hand-written template that still reads `window.omniaMastery` falls back to its own logic; `window.omniaCard` carries `card_id` and `reps`.

---

## 2026-12-10 — Memory Stages: answer forms per card, a template copy, cue penalties, an unlock chain (PR 1 of 2)

**What:** Memory Stages asks each card as its own memory calls for — **choice** (new/shaky, R < 70 %), **cue** (a hint in the template's style: fill blanks, first and last letter, first half, scramble, or Random), **type** (S ≥ 7 d and R ≥ 85 %, sometimes from another field with the answer hidden) — set up per note type and per card template on a rewritten settings page (thresholds, cue penalties, one row per template, its "opens after", a live check line). The reviewer's card is drawn from an in-memory copy of its template (fields swapped, a typing box added, back audio by strength); the stored template is never written. A clicked choice grades Good/Again in Python; a cue answer loses its style's penalty through a new pipeline score adjuster; a card can wait for another card of its note (secure: S ≥ 21 d, R ≥ 85 %; 10 notes a day per note type). Core gives every card `window.omniaCard = {card_id, reps}`. Old note-type entries are translated on read.
**Why:** the stage/format/role design needed sample JavaScript to act on it, graded a clicked choice letter by letter, and tied relation cards to a "truth" card; the approved redesign makes the form follow each card's S/R with one mechanism.
**Files:** `core/reviewer/{ease_pipeline,card_facts,web_injector}.py`, `core/system/anki_compat/cards.py`, `core/language/notes/field_kind.py`, `plugins/reviewing/word_mastery/` (`stages/{forms,template_spec,legacy_entry,setup_checks}`, `quiz/hints.py`, `rendering/`, `overlay/`, `relations/{chain,gate,sweep,sweeper,schedule}`, `config.py`, `__init__.py`), `plugins/grading/typed_accuracy/__init__.py`, `plugins/reviewing/voice_answer/{__init__,matching/grading}.py`, `gui/reviewing/word_mastery/` (page, form, fields, help), `docs/guidance/memory-stages/terms{,.vi}.md`, ADR-091, ADR-092.
**How to verify:** `pytest tests/plugins/reviewing/word_mastery tests/core/reviewer tests/plugins/grading`; on a scratch profile, a Basic+Example note type with Card 2 asking for Front (swap Back → Example, opens after Card 1): Card 2 is locked until Card 1 is secure; a new Card 2 shows four options and no box; S 3 d shows a hint; S 10 d types from the Example with the word masked; the stored `qfmt` is unchanged.
**Notes / rollback:** the shipped samples move here too (CI review: `main` must not carry guides naming settings that no longer exist): AnkiVocabulary 1.2.0, Learning Quiz 1.2.2 and Interview Speaking 1.5.0 read `window.omniaCard` and declare the new `templates` shape (`WordMasteryEntry`); the Memory Stages guides (EN/VI), the glossary and the guides that named roles or stages are rewritten, with new pictures. PR 2 removes `window.omniaMastery` (kept here with identity keys only) and adds the preview strip. Revert the PR to restore the stages; the stored settings of both shapes are kept.
## 2026-12-10 — Phrase Check on note types: test panel, rules, "Fix phrases…", Smart Notes tool

**What:** Phrase Check's pane draws, under its settings form, **Try a sentence** (one sentence through the clippers' own check service, off the main thread, its fixes and the marked rewrite drawn like the clipper panel) and **Rules on note types** (note type · source field → dest field; write the corrected text or the text with its changes marked; Skip or Overwrite a filled dest; add, edit, delete with validation). The Browser's **🪄 Omnia · Fix phrases…** (Notes menu and right-click) runs the rules on the selected notes: read, checked off every Anki thread with a cancellable progress window, written as one named undo step, then a changed / skipped / failed summary. **Use as a Smart Notes tool** publishes a **Phrase fix** tool Smart Notes offers in its tool picker, pre-filled from the rules.
**Why:** Phrase Check was a plugin reached only from the clippers; learners keep their own sentences in notes and wanted them checked where they are.
**Files:** `plugins/intelligence/phrase_check/{fixing,batch}/`, `__init__.py`, `config.py`; `gui/intelligence/phrase_check/` (page, playground, rules_editor, `web/`); `core/components/services/registry.py` (`provided`); `plugins/intelligence/smart_notes/engine/tools/{contributed,registry}.py`; `gui/intelligence/smart_notes/{page.py,web/09-tools.js}`; `gui/shell/settings/{dialog.py,ops/,page/,web/}` (a page under a form); `docs/guidance/phrase-check/`; `scripts/dev/guide_shots/lists/phrase-check.json`; ADR-089.
**How to verify:** Tools → Omnia → Phrase Check → Try a sentence → Run test; add a rule; Browser → select notes → right-click → Omnia · Fix phrases… → Edit → Undo; turn on Use as a Smart Notes tool → Smart Notes → a field's Tools lists Phrase fix. `pytest tests/plugins/intelligence/phrase_check tests/gui/intelligence/phrase_check tests/plugins/intelligence/smart_notes/engine/tools/test_contributed.py tests/gui/shell/settings/test_dialog_page_under_form.py`.
**Notes / rollback:** the rules are stored in `[phrase_check].rules` (a list of tables, synced with the collection). The clipper endpoints and the save deck / note type rows are untouched. A cancelled run still writes the notes it finished, as the same one undo step.

---

## 2026-12-10 — Settings per note type (ADR-090)

**What:** Auto Flip, Audio Speed, Voice Answer, Typing Accuracy and Overdue Guard each have a **Note types** button beside **Guide**: a popover of the note types with settings of their own, and a note-type mode that edits only the settings a note type may differ in (marked ● when they do, Reset to default, Save for this note type, Discard, Back to default, one Undo step). The features read those settings per card: delays and mode, speeds, coverage grading and its marks, grade bands, the overdue rule and Hard cap. Memory Stages gets only the contract (`own_note_type_page`, `window.omniaOpenNoteTypes()`).
**Why:** one value per feature did not fit collections whose note types need different timing or grading.
**Files:** `core/components/config/note_types/` (`NoteTypeOverrides`, `NoteTypeSettings`), `core/components/config/{fields,schema}.py` (`per_note_type`), `core/plugin.py` (`own_note_type_page`), `core/system/anki_compat/{cards,collection}.py`, the five plugins' `config.py` / `__init__.py` (+ `overdue_guard/scheduling/rescheduler.py`, `voice_answer/matching/grading.py`), `gui/shell/settings/note_types/` (listing, panel, ops), `gui/shell/settings/{dialog,document}.py`, `page/{entries,panes,markup}.py`, `form/undo.py`, `ops/panes.py` (window title moved here to keep `dialog.py` under 600 lines), `web/06-note-types.js`, `web/note-types.css`, `web/07-panel.js`, `docs/guidance/glossary` (Note type settings) and the five guides.
**How to verify:** Tools → Omnia → Typing Accuracy → **Note types** → Add a note type → raise the pass mark → **Save for this note type**; review a typing card of that note type and check that Grading Status shows the new pass mark. `pytest tests/core/components/config/note_types tests/gui/shell/settings/note_types tests/gui/shell/settings/test_note_types_script.py tests/architecture/test_per_note_type_fields.py`.
**Notes / rollback:** stored under `<feature>.note_type_overrides` in `features.toml` (collection-backed, synced; older builds keep it). Removing the feature code leaves the key inert. Follow-ups: Voice Answer's other thresholds per note type (needs the controller to take per-card settings), Memory Stages' own page wiring.

---

## 2026-12-10 — AI Features → Clippers: two panels, four switches per clipper, `/features`

**What:** the AI heading in the sidebar has a **Features** button (the Samples one, reused): it opens the **AI features** pane (`ai:features`), whose one tab is the **Clippers** page (a `FeaturePage`, scissors icon, no switch); Clippers is no longer a heading or category of its own. The page is a slim connection-service strip and two symmetric panels side by side (Web | Desktop, stacked when narrow), each with four switches: 🔍 Look words up (Lookup settings… under it), (+) New notes with Smart Notes (auto-generate box, Smart Notes-off link), ↻ Regenerate from the lookup panel (only on while both of those are; disabled with a tooltip otherwise, and switched off with either), 🪄 Fix a phrase (the per-clipper save deck and note type under it, Phrase Check-off link). Word Lookup stores them per clipper (`WordLookupSettings.features: {client: ClipperFeatures}`) and serves them at `GET /features?client=…`; `/check/save` takes the clipper's `client` and saves to its own deck and note type. Phrase Check's pane no longer shows its save deck / note type: they stay on its model as the fallback, so the values saved there are both clippers' first ones (empty per-clipper values defer to them).
**Why:** the maintainer wanted Clippers inside the AI category's features, and each clipper's buttons chosen per clipper (with the save target per clipper) rather than read-only status lines.
**Files:** `gui/shell/settings/page/{entries,sidebar,panes,overview,search}.py` (`FeaturePage`, `CLIPPERS`, `AI_FEATURES_PANE`, `FEATURE_PAGES`, `CategoryModel.pages/pages_pane/features_pane`; `page_only` and the Clippers category removed), `gui/shell/settings/{categories,document,dialog}.py`, `ops/{panes,pane_pages}.py`, `web/{06-search.js,page.css}`; `gui/shell/clippers/{switches.py (new),page.py,payload.py,web/*}`; `plugins/general/word_lookup/{config.py,__init__.py,server/{handler,listener}.py,sources/phrase_check.py}`; `plugins/intelligence/phrase_check/{__init__,config}.py`, `saving/library.py`; `docs/guidance/{clippers,phrase-check,smart-notes}`, `docs/guide.md`; shot list `clippers.json`.
**How to verify:** Tools → Omnia → AI heading → **Features** → Clippers; switch Look words up off and see Regenerate go off and grey out; `curl 'http://127.0.0.1:8766/features?client=web_clipper'`; `pytest tests/gui/shell/clippers tests/gui/shell/settings tests/plugins/general/word_lookup tests/plugins/intelligence/phrase_check`.
**Notes / rollback:** the clippers obey the switches from their own PRs (omnia-web-clipper, omnia-desktop-clipper `feat/feature-flags`); a clipper that cannot reach `/features` (an older Omnia) shows every button, and an older clipper ignores the switches. The server does not refuse a request for a switched-off button: the switches decide what the clipper shows. One framed page per Features pane for now (a `ponytail:` note in `panes.py`): a second AI feature page needs a frame per tab.

---

## 2026-12-09 — Clippers page; "Native runtimes" is "Local models"

**What:** a top-level **Clippers** page in the settings window, on the same level as the AI settings (a heading of its own with a scissors icon, no switch; one row on the overview): installing or updating each clipper (moved out of Smart Notes → Options → Integrations, which is gone), the connection service (Word Lookup: running or not, its port, applied at once with the same port-in-use handling), each clipper's **Lookup settings…** (the existing dialog, now without the port), what each clipper can use (Smart Notes, its regenerate switch, Phrase Check: read-only with links to their panes) and Smart Notes' clipper toggles (per-clipper auto-generate, discard an unfilled clip). Smart Notes Options → Advanced links to it. The AI settings tab "Native runtimes" is called "Local models" (VI "Model trên máy") everywhere on screen and in the guides.
**Why:** the maintainer could not find Word Lookup: the clipper hub was buried in one feature's options although Word Lookup and Phrase Check do not depend on Smart Notes; "Native runtimes" did not say what the tab is for.
**Files:** `gui/shell/clippers/` (page, document, payload, service, installs; `web/`), `gui/shell/settings/page/{entries,sidebar,overview,search,panes}.py` (`CLIPPERS`, `PaneLook.title/terms`, `CategoryModel.page_only`), `gui/shell/settings/categories.py`, `gui/shell/settings/ops/pane_pages.py`, `gui/intelligence/smart_notes/` (Integrations tab removed, `open_clippers`), `gui/general/word_lookup/dialog.py` + `plugins/general/word_lookup/config.py` (`store_profile` no longer writes the port), every "Native runtimes" string, `docs/guidance/{clippers,smart-notes,phrase-check,ai-settings,glossary,…}`, `tests/architecture/test_local_models_wording.py`.
**How to verify:** Tools → Omnia → **Clippers** (under AI); change the port and press Apply; Lookup settings… on a card; Smart Notes → ⚙ Options → Advanced → Open Clippers ↗; `pytest tests/gui/shell/clippers tests/architecture/test_local_models_wording.py`.
**Notes / rollback:** the clipper installer stays in `plugins/intelligence/smart_notes/clippers/install` (reused, not moved). The pane id is `settings:Clippers` (a category with no feature). The guide shot fakes the service as running on 8766, since a developer's own Anki usually holds that port.

---

## 2026-12-09 — Assistant header icons, History popover, bookmarks (PR #334)

**What:** the Assistant's header shows the open conversation's title and icon buttons (Guide, Bookmark, History, New conversation); History is a popover with search (case- and accent-insensitive), rows with a short "how long ago", and a folded Bookmarked group; a bookmarked conversation is never pruned by the newest-50 rule; the collection switches and the model move to chips under the question box.
**Why:** the inline Conversations section pushed the open conversation down and read as a second page.
**Files:** `core/intelligence/assistant/conversation_record.py` (`bookmarked`), `conversation_store.py` (pruning), `gui/shell/assistant/history/listing.py` (`HistoryListing`), `gui/shell/assistant/web/03-history.js`, `page.html`/`page.css`, `docs/guidance/assistant/`.
**How to verify:** Assistant → ask a question → 🔖 → 🕘 shows it under Bookmarked; type in the search box; Esc closes.

---

## 2026-12-09 — omnia-infer 0.10.0 pinned (PR #333)

**What:** Omnia pins omnia-infer 0.10.0: engines take requests up to their own slots, vLLM is placed at its real share of the card (no more `engine_busy` for a llama.cpp model beside an idle vLLM one), and a server with several GPUs may run a second replica; the vendored client gains the additive `WorkerStatus.replicas`.
**Why:** the self-hosted gemma endpoint was refused while a vLLM model held the card.
**Files:** `core/system/native_runtimes/omnia_infer/spec.py`, `scripts/packaging/contract_vendor.py`, `vendor/universal/omnia_infer/`.
**How to verify:** Native runtimes → Update; a local model answers; on the server, a gemma request after a vLLM one returns 200.

---

## 2026-12-09 — Releases come from version tags (PR #324)

**What:** `release.yml` runs on a pushed `v<x.y.z>` tag (or by hand with a tag): it refuses a tag not on main, builds `omnia.ankiaddon` with the tag as its version, creates one GitHub release whose notes list every PR since the previous `v*` tag, then uploads that same file to AnkiWeb. The per-commit `build-*` pre-releases (224 of them) and `ankiweb.yml` are gone; auto-merge no longer starts a release.
**Why:** a release should bundle many PRs, not one per commit.
**Files:** `.github/workflows/release.yml`, `.github/workflows/pr-pipeline.yml`, `.claude/WORKFLOW.md` ("How to cut a release"), `docs/ankiweb.md` ("New in x.y.z" is the listing text).
**How to verify:** tag `vX.Y.Z` on main and push it → one release with the PR list, then the AnkiWeb upload job.

---

## 2026-12-09 — The Assistant holds real conversations (PR #317, ADR-088)

**What:** earlier turns go to the model as chat messages sized to 40% of its window; a follow-up is rewritten into a standalone search query before retrieval; conversations are saved in the add-on's `user_files/assistant/conversations/` (newest 50) with New conversation and a Conversations list.
**Why:** the lexical follow-up detection missed follow-ups, and the single per-window thread was lost on close.
**Files:** `core/intelligence/assistant/answering/` (`ChatHistory`, `QueryRewriter`, `ModelChat`), `core/intelligence/assistant/` (`ConversationRecord`, `ConversationStore`), `gui/shell/assistant/`, `docs/guidance/assistant/`.
**How to verify:** ask "how does Voice Answer work", then "and is that step used for grading?" → answered about Voice Answer; close and reopen → the conversation is in the list.
**Notes / rollback:** conversations may hold note text, so they are never synced.

---

## 2026-12-09 — Guides show your own value; Smart Notes preview is readable; omnia-infer 0.8.4 (PRs #310, #326, #329)

**What:** the guide reader adds "(yours: X)" after a setting's default when you changed it (`core/language/guides/defaults.py` `GuideDefaults`, glue `gui/shell/guides/your_values.py`); Smart Notes' preview row shows readable text instead of raw HTML (#310); Omnia pins omnia-infer 0.8.4, whose managed llama.cpp build starts without a hand-set binary path and installs on Windows (#329).
**Why:** defaults quoted in guides did not match the learner's own setup; raw HTML in the preview was unreadable; a local llama.cpp model failed with `FileNotFoundError` once legacy hand `[[models]]` entries were removed.
**Files:** `core/language/guides/defaults.py`, `gui/shell/guides/`, `gui/intelligence/smart_notes/` preview, `core/system/native_runtimes/omnia_infer/spec.py`, `vendor/universal/omnia_infer/`.
**How to verify:** set Memory Stages' cued threshold to 80% → its guide reads "(75% by default) (yours: 80%)"; Native runtimes → Update → a local model answers.

---

## 2026-12-09 — Every card a guide lists is shown and taught; defaults name their setting (PR #322)

**What:** Interview Speaking, Learning Quiz, AnkiVocabulary and Memory Stages guides give every card type its own picture and study step (EN+VI), and each timeline covers all cards. A number that comes from a setting reads "**Setting** (N by default)" followed by a hidden `<!-- setting: <component>.<field> -->` marker. The in-app guide reader and the Assistant's guide index drop HTML comments (one `COMMENT` pattern in `core/language/guides/sections.py`).
**Why:** the guides only walked through one card of a multi-card note, and quoted defaults as if they were fixed.
**Files:** `docs/samples/*/guide(.vi).md`, `docs/guidance/memory-stages/README(.vi).md`, `gui/shell/guides/markdown.py`, `core/intelligence/assistant/knowledge/sources/guides.py`, `tests/docs/test_setting_markers.py`.
**How to verify:** `pytest tests/docs/test_setting_markers.py`; open Interview Speaking's guide → nine steps cover Ask, Order, Shadow and Run.
**Notes / rollback:** follow-ups — show "(yours: X)" from the markers; mark the defaults in `memory-stages/{terms,templates}.md`; `setup_checks.relation_cards` flags a Relation front `{{Word}}` beside a Core Word → Meaning card (likely false positive).

---

## 2026-12-09 — Privacy guards for public repos (PRs #321, #323)

**What:** fixtures and examples use neutral stand-ins; `tests/architecture/test_no_private_data.py` scans every tracked text file for home folders, IPv4 addresses, e-mail addresses and tunnel hosts that are not stand-ins (exceptions in `private_data_allowlist.txt`, with a ratchet); the local `private-denylist` pre-commit hook (`scripts/dev/private_denylist.py`) checks added lines and the commit message against the git-ignored `archive/private-denylist.txt`. #323 removed the published hash list of private words (unsalted hashes of short words are reversible).
**Why:** every repo is public; the privacy rule in CLAUDE.md needs a guard.
**Files:** `tests/architecture/test_no_private_data.py`, `tests/architecture/private_data_allowlist.txt`, `scripts/dev/private_denylist.py`, `.pre-commit-config.yaml`, `.claude/WORKFLOW.md`.
**How to verify:** `pytest tests/architecture/test_no_private_data.py`; `pre-commit install` then commit a line with a listed word → blocked.
**Notes / rollback:** the hook passes when the local list is missing (CI, other machines). omnia-infer carries the same guard (its PR #37).

---

## 2026-12-08 — One feature's terms on its own page (PRs #318, #319)

**What:** terms used by one feature only live in that feature's `terms.md` (opened from its guide's Terms link); shared terms stay in the glossary; every term is three blocks (What it is / picture / Example) and hard terms have pictures; one viewer with a back stack; term links resolve across pages (`FrameHost.show_guide_link`, `GuideSource.key_of`).
**Why:** two different terms panels confused the learner; one feature's terms buried in a long shared glossary.
**Files:** `docs/guidance/*/terms(.vi).md`, `docs/guidance/glossary/`, `gui/shell/guides/`, `core/language/guides/`.
**How to verify:** Memory Stages → Guide → Terms → its own page; a link to a shared term opens the glossary entry; Back returns.

---

## 2026-12-08 — omnia-infer v0.8.3 pinned: per-model context window, slots, KV cache type (PR #320)

**What:** Omnia pins omnia-infer 0.8.3, whose `[context."<id>"]` table sets `ctx_size`, `parallel` and `kv_cache_type` per model, with KV-aware placement from the GGUF header; `/v1/models` reports the per-request window Omnia budgets against (ADR-083).
**Why:** the default 8K window truncated the Assistant's context.
**Files:** `core/system/native_runtimes/omnia_infer/` (pin + sha256), vendored client.
**How to verify:** Keys & models → the model's row shows its real window.
**Notes / rollback:** a hand `[[models]]` entry shadows the catalog entry and its `[context]` table; remove legacy hand entries.

---

## 2026-12-08 — Sample and Memory Stages guides rewritten around cards and their mechanism; study-guide links work (PR #316)

**What:** each sample guide has a cards-per-note table (Card | asks | you do | needs fields), one step + picture per card, and a timeline; Memory Stages' README separates template roles from the overlay's field mapping with a worked *Vocab* setup, and a new `setup.md` lists what each role needs, the smallest passing note type and all 17 setup findings (8 block a save); the page intro says a role is not a field; links from a sample guide to feature guides/glossary open (`GuideCatalog.follow_beside`); guide-shots can study named templates and un-dims the reviewer before a shot.
**Why:** the maintainer could not tell from the guides how many cards a note makes, what each needs, or how to set up a new note type.
**Files:** `docs/samples/*/guide(.vi).md`, `docs/guidance/memory-stages/{README,setup}(.vi).md`, `core/language/guides/` (catalog), `gui/shell/settings/ops/guides.py`, `scripts/dev/guide_shots/`, `gui/reviewing/word_mastery/help/{en,vi}.py`, `plugins/reviewing/word_mastery/__init__.py`.
**How to verify:** open a sample's guide, click a glossary term → it opens; Memory Stages → Guide → Set up a note type.

---

## 2026-12-08 — Framed panes save like every other pane: auto-save + Undo (PR #315)

**What:** Memory Stages and Note Maintenance drop their Save/Revert bar: `kit/web/auto-save.js` (`omniaAutoSave`) saves the page's whole edit on change (text debounced 500 ms, flushed on blur/Ctrl+S/close); the frame bridge's `omniaHost.saved/refused` drive the window's "Saved · Undo" toast and refusal callout; Undo goes through the shared `undo-config` (`before_write` remembers what a save replaced). Memory Stages' setup check blocks a save only for `no_main`, the `*_missing` field codes and `group_is_distinct` (`SetupWarning.blocks`); other findings save with a warning. The unsaved-page guard no longer holds these panes.
**Why:** two save models side by side confused the learner.
**Files:** `gui/shell/kit/web/auto-save.js`, `gui/shell/kit/embedded/{frames,page}.py`, `gui/shell/settings/{web/06-embed.js,web/07-panel.js,ops/config.py,ops/pane_pages.py,page/panes.py}`, `gui/reviewing/word_mastery/`, `gui/editing/note_maintenance/`, `plugins/reviewing/word_mastery/stages/setup_checks.py`, guides.
**How to verify:** change a Memory Stages role → "Saved · Undo"; Undo restores it; remove the Core role → "Not saved — …".
**Notes / rollback:** unused help strings (save_check_*, save_anyway, go_back) go with the glossary unification.

---

## 2026-12-08 — Guide images re-shot; glossary terms in three blocks; one passage per term (PR #314)

**What:** stale images re-shot (ai-settings, local-server, smart-notes, typed-accuracy, voice-answer, overdue-guard, grading-status, display-interval); every glossary term is **What it is** / picture / **Example**, with 8 new pictures; the Assistant's guide chunker keeps a `###` term in one passage (continuation pieces repeat its heading).
**Why:** pictures showed removed UI; terms were hard to understand without an example and a picture.
**Files:** `docs/guidance/**/images/`, `docs/guidance/glossary/`, `scripts/dev/guide_shots/`, `core/intelligence/assistant/knowledge/sources/guides.py`.
**How to verify:** `pytest tests/docs tests/scripts tests/core/intelligence/assistant -q`.
**Notes / rollback:** non-blocking review nits recorded in archive/plans/progress.log.

---

## 2026-12-08 — Assistant follow-ups lean on the thread (PR #311; ADR-086)

**What:** follow-up detection (`answering/follow_up.py`: `FollowUp`, `ThreadFocus`); on-topic ranking and half-weight thread words in retrieval; up to 3 cited passages carried through the `SourceLedger`; trimmed history; the prompt and `search_code` push code search before NO_ANSWER; any reply with no visible text is OFFLINE.
**Why:** a follow-up that did not name its feature retrieved the wrong guides and ended as "the guides don't say".
**Files:** `core/intelligence/assistant/answering/{follow_up,agentic,one_call,turn}.py`, `answering/prompting/{budget,builder,conversation,source_ledger}.py`, `knowledge/retrieval/{bm25,lexical,picker}.py`, `knowledge/knowledge_base.py`, `tools/knowledge/{search_code,search_guides}.py`, `gui/shell/assistant/session.py`, `docs/guidance/assistant/`.
**How to verify:** `pytest tests/core/intelligence/assistant/answering/test_how_it_works.py tests/core/intelligence/assistant/answering/test_follow_up.py -q`.
**Notes / rollback:** lexical detection; see ADR-086.

---

## 2026-12-08 — Auto-detect is a voice, not a Sound provider (PR #312; ADR-087)

**What:** Sound model pickers no longer offer Auto-detect; it is a Voice-level option (Smart Notes field voice, Omnia's default Sound voice via `[tts].auto_detect_voice`); old `provider == "auto_voices"` choices read as default + Auto-detect voice; the Sound tile shows "Voice: Auto-detect (…)".
**Why:** Auto-detect picks a voice per language; listing it as a provider confused the model picker.
**Files:** `core/intelligence/providers/presets.py`, `hub/{builder,views/model_sources,views/accounts}.py`, `core/components/config/{models.py,repository/provider_writer.py}`, `gui/shell/kit/web/{model-source,model-menu}.js`, `gui/intelligence/settings/web/02-account.js`, `gui/intelligence/smart_notes/web/{03-render,12-window}.js`, `plugins/intelligence/smart_notes/engine/{generators,voice/voice_pick,account}.py`.
**How to verify:** Smart Notes → Models these fields use → Sound: no Auto-detect entry; a field's Voice offers "Auto-detect (per language)".
**Notes / rollback:** older builds fail an `auto_voices` voice loudly.

---

## 2026-12-08 — One API key per endpoint card (PR #309; ADR-085)

**What:** the "Admin key (optional)" field is gone; the card's API key is used for every call and its status line says what the server lets that key do (`can_manage`); a stored admin-only key is read as the API key.
**Why:** the endpoint already knows a key's scope; a second field was redundant.
**Files:** `core/intelligence/providers/hub/views/accounts.py`, `core/components/config/models.py`, `core/intelligence/providers/endpoints/model_listing.py`, `gui/intelligence/settings/controllers/installs/card.py`, `gui/intelligence/settings/web/05-installed-models.js`, `core/system/native_runtimes/omnia_infer/report/reasons.py`, `docs/guidance/{ai-settings,local-server}/`.
**How to verify:** 🔑 Keys → an endpoint card shows one key and "This key can …"; Download/🗑 only with a managing key.
**Notes / rollback:** the local-server 05-model-rows shot lacks its download-progress line (follow-up in the re-shoot PR).

---

## 2026-12-08 — Overdue Guard: trust mark for measured grades, Hard cap instead of a faked lapse (PR #305; ADR-084)

**What:** measured grades carry their score; on an overdue card a measured Good/Easy below the trust mark (default 100%) becomes Hard, never Again; Hard on an overdue card is capped to old interval × 1.2 (optional day ceiling) via Set due date ("N!"), keeping the review log's grade; Force Again is off by default (on → 7 days); Display Interval shows "1mo → 12d" / "→ Hard 12d"; Grading Status reports the real outcome; the settings grade path gains a Measured example; `yields_to_measured` removed; guide + glossary (old/new interval, late review bonus, trust mark, Hard cap, Force Again).
**Why:** FSRS's late-review bonus inflated intervals of overdue cards graded Good by a lenient measurement or a press, and Force Again wrote false lapses.
**Files:** `core/reviewer/ease_pipeline.py`, `core/system/anki_compat/cards.py` (`reschedule_answered_card`), `plugins/grading/overdue_guard/{config.py,__init__.py,detection/,scheduling/}`, `plugins/grading/settings/display_interval/`, `plugins/grading/typed_accuracy/`, `plugins/reviewing/voice_answer/`, Memory Stages' grader, `gui/grading/overdue_guard/web/preview.js`, `docs/guidance/{overdue-guard,glossary,grading-status}/`.
**How to verify:** `pytest tests/plugins/grading tests/core/reviewer -q`; in Anki, an overdue card shows "→ Hard 12d" on Good and the Hard button's capped wait; after answering Hard, Card info shows the capped due date and the review log keeps Hard.
**Notes / rollback:** retake screenshots (overdue-guard, grading-status 04-panel, display-interval 03-overdue). Follow-ups: GraderStatus hashability, credit when a transformer passes a measured grade through, reuse the undo helper and note the filtered-deck effect.

---

## 2026-12-08 — LLM answer budgets from each model's real context window (PR #302, omnia-infer 0.8.2 + pin #303; ADR-083)

**What:** `LLMProvider.context_window(model)` reads the model's window (omnia-infer `context_tokens`, vLLM `max_model_len`, llama.cpp `/props`, OpenRouter, Gemini limits, a published table for OpenAI/Vertex), cached per process; the Assistant's answer budget is `min(window − prompt − 1000, max output, 8192)` (floor 500) and its passage budgets scale with the window.
**Why:** a flat assumed 8192 window starved large-window models and overflowed small ones.
**Files:** `core/intelligence/providers/llm/{context_window,window_cache,base}.py`, `core/intelligence/providers/llm/openai_compatible/{served_window,api}.py`, `core/intelligence/providers/llm/gemini/{api,vertex}.py`, `core/intelligence/assistant/agent/{policy,loop}.py`, `core/intelligence/assistant/answering/{agentic,one_call,turn}.py`, `core/intelligence/assistant/answering/prompting/budget.py`.
**How to verify:** `pytest tests/core/intelligence/providers/llm tests/core/intelligence/assistant -q`.
**Notes / rollback:** unknown windows keep ADR-081's 8192 assumption; the one-call answer stays at 500 tokens.

---

## 2026-12-08 — Voice Answer's meaning check chooses its own Sentence embedding model (PR #300; ADR-082)

**What:** `"embeddings"` is a feature AI kind; Voice Answer shows an embeddings picker under "Also check meaning" (retitled, "(local model)" dropped), installed endpoint models only, defaulting to `[embeddings]`; the hub's embedder follows the choice and its mode header; removal in 🔑 Keys falls it back.
**Why:** the meaning check was hard-wired to the global embedding choice and the model will change.
**Files:** `core/intelligence/providers/presets.py`, `core/intelligence/providers/hub/{provider_configs,builder}.py`, `core/intelligence/providers/hub/views/model_list_request.py`, `gui/shell/settings/form/choices/model.py`, `gui/shell/settings/form/controls/feature_models.py`, `plugins/reviewing/voice_answer/{__init__,config}.py`, `docs/guidance/voice-answer/README(.vi).md`.
**How to verify:** Voice Answer → turn on Also check meaning → a Sentence embedding model row appears; pick an endpoint model; answer a card with a paraphrase.
**Notes / rollback:** additive preset kind; an older build keeps `[embeddings]`.

---

## 2026-12-08 — The Assistant explains how things work from code; answer budget; thinking-only replies fail loudly (PR #298; ADR-081)

**What:** the agent's answer budget follows the conversation (500..3000 tokens of an assumed 8192 window) instead of a flat 500; a length-stopped stream with only reasoning raises `ProviderError`; the support check reads a cited text as Vietnamese only at ≥10% accented words; a tool result that repeats a section already in the prompt is sent as a reference; the prompt answers what the sources cover and explains "how it works" from code and guides with citations; fallback suggestions are de-duplicated.
**Why:** a reasoning model spent the whole 500-token cap thinking and the Assistant answered "Omnia's guides don't say" to a question its code answers.
**Files:** `core/intelligence/assistant/agent/{policy,loop}.py`, `core/intelligence/assistant/answering/{agentic,grounding}.py`, `core/intelligence/assistant/answering/prompting/{builder,source_ledger}.py`, `core/intelligence/assistant/guard/support_check.py`, `core/intelligence/assistant/service.py`, `core/intelligence/providers/llm/openai_compatible/stream_decoder.py`.
**How to verify:** `pytest tests/core/intelligence/assistant/answering/test_how_it_works.py -q`; in Anki ask the Assistant how Voice Answer grades: a cited answer, not "the guides don't say".
**Notes / rollback:** the 8192 window is an assumption until each model's real context window is read (follow-up).

---

## 2026-12-08 — Installed models: omnia-infer 0.8 (no selection, on-demand loading, GPU packing) + Omnia Keys download/remove (infer PR #33, Omnia PR #294; ADR-080)

**What:** omnia-infer 0.8.0 serves every installed model on demand (no selection), mode by the `X-Omnia-Mode` header, packing models onto at most `max_gpus` GPUs with bounded offload and FIFO draining waits. Omnia's 🔑 Keys card downloads ("⬇ Download · size") and removes (a 🗑 on each installed row of the open list) models; every other picker lists installed models only; Sound is Provider → Model → Voice; removal falls back every place that used the model (`ModelUsages` + `Component.model_places`/`without_model`).
**Why:** pickers offered models the server would not serve, two features could not use two models of one kind, and nothing removed unneeded weights.
**Files:** omnia-infer `server/services/installed_models.py`, `inference/serving/{model_manager.py,replicas/,scheduling/placement.py}`, `client/schemas/values.py`; Omnia `core/intelligence/providers/endpoints/model_usages.py`, `core/plugin.py` (hooks), `core/intelligence/providers/presets.py` (`ModelPlace`, `AIChoice.voice`), `gui/intelligence/settings/controllers/installs/{download,removal}.py`, `gui/intelligence/settings/web/05-installed-models.js`, `gui/shell/kit/web/{popup-layer,model-list}.js`, `plugins/intelligence/smart_notes/engine/models/pins.py`, `core/system/native_runtimes/omnia_infer/spec.py` (pin 0.8.0).
**How to verify:** `pytest tests/core/intelligence/providers/endpoints tests/gui/intelligence/settings tests/i18n/test_installed_wording.py -q`; live: Native runtimes → Update to 0.8.0, Keys → pick a Download entry → Save; open the list → 🗑 on an installed row → the confirm lists the places.
**Notes / rollback:** guide screenshots (ai-settings, local-server, smart-notes) still show the old UI — re-shoot. A self-hosted server upgraded from 0.7 must replace `[devices] single_device` with `max_gpus` in its config.

---

## 2026-12-08 — The EN|VI switch keeps the reader's place, inner tabs included; a way back from linked terms; an unsaved-page guard (PR #290 + follow-up `fix/lang-switch-inner-tabs`)

**What:** #290: a guide page a link led to (a glossary term) has its own title and a back button to the exact previous place (page, tab, scroll), through a shared navigation stack (`OmniaGuideTabs.trail()`) used by the settings panes, the Assistant's reader and the native guide window. The EN|VI switch hands the page's place (pane, settings tab, scroll, open guide with its stack) to Python (`set-language` → `window.__OMNIA_PLACE`), which draws the new page there; guide pages are fetched anew (`guide-page` op). A pane whose framed page holds unsaved changes (`omniaUnsaved()`) is not left by the sidebar, search, Escape or a page link ("Save your changes first"). Follow-up: the place also carries the framed page's own place through an optional protocol on the framed document's `window`: `omniaPlace()` returns anything JSON carries, `omniaRestorePlace(place)` gets it back once the redrawn frame has loaded, and the shell scrolls the frame's document back (retrying briefly while a tab's data arrives). Implemented by the AI settings (subtab, Models kind and family sizes), Smart Notes (Options open, on its tab), Cultivation (Overview / How it counts) and the Assistant (the reader's page, tab, scroll and way back, asked for anew in the new language). A page without the hooks is only scrolled back.
**Why:** after a language switch the learner landed on the first inner tab (AI settings → Text, Native runtimes → Models' first kind) or lost the guide/term they were reading.
**Files:** `gui/shell/settings/web/{01-page,06-embed,06-guide,07-panel}.js`, `gui/shell/settings/{dialog,document}.py`, `gui/shell/settings/ops/guides.py`, `gui/shell/guides/{dialog,view}.py`, `gui/shell/guides/web/tabs.js`, `gui/shell/kit/embedded/page.py` (the hook contract), `gui/intelligence/settings/web/06-init.js`, `gui/intelligence/smart_notes/web/05-handlers.js`, `gui/progress/cultivation/web/page.js`, `gui/shell/assistant/web/03-reader.js`.
**How to verify:** `pytest tests/gui/shell/settings/test_language_switch_panes.py tests/gui/intelligence/settings/test_place_script.py tests/gui/intelligence/smart_notes/test_options_place_script.py tests/gui/progress/cultivation/test_page_script.py tests/gui/shell/assistant/test_assistant_script.py -q`; in Anki open AI settings → Keys (or Native runtimes → a Models kind), switch EN|VI, it stays there.
**Notes / rollback:** no inner tab discards edits today (AI defaults are drafted per kind, Smart Notes' Options tabs are one form, Cultivation saves as it changes), so inner-tab switches are not guarded; a future page whose tab switch would drop edits must check `omniaUnsaved()` itself. The standalone `AiSettingsDialog` is modal, so the settings window cannot be relanguaged while it is open; it does not keep its tab. A page that adds inner tabs should implement the two hooks.

---

## 2026-12-08 — Shared guide glossary; terms link from every guide; Grading Status "applies to" (PR #289)

**What:** A Terms guide (`docs/guidance/glossary/`, EN+VI, 28 terms) grouped by origin and topic, one tab per topic ("Anki · Notes and cards", "Omnia · Grading" …), one heading per term; the first mention of a term in each guide section links to it and the viewer opens the right tab scrolled to the term. Grading Status's "Which feature wins" (under Watch out) gains an Applies-to column; its panel is opaque and reads "steps aside: measured grade".
**Why:** terms (typing box, measured grade, key phrases …) were explained once per plugin or not at all; the grading order confused the maintainer.
**Files:** `docs/guidance/glossary/**`, every `docs/guidance/**/README(.vi).md`, `core/language/guides/`, `gui/shell/guides/{markdown.py,dialog.py,web/tabs.js}`, `plugins/grading/settings/grading_status/`.
**How to verify:** `scripts/dev/run_tests.sh`; open any guide, click a linked term.
**Notes / rollback:** supersedes #285 (closed).

---

## 2026-12-08 — Voice Answer grades Again/Hard/Good/Easy from one band track (PR #288)

**What:** Coverage grading uses the shared `Bands` control with four fixed bands (no "No" toggle; Typing Accuracy keeps its toggles); defaults Hard 50%, Good 80%, Easy 95%; out-of-order cutoffs are reordered on load.
**Why:** the maintainer wanted the same control as Typing Accuracy, every band always grading.
**Files:** `plugins/reviewing/voice_answer/{config.py,matching/grading.py}`, `core/components/config/fields.py` (`Band` without a toggle).
**How to verify:** `pytest tests/plugins/reviewing/voice_answer tests/core/components/config`.
**Notes / rollback:** new key `easy_from` (additive).

---

## 2026-12-08 — Prepared per engine × mode; weights dir in user_files/models (omnia-infer 0.7.5, PR #287)

**What:** omnia-infer 0.7.5 derives "prepared" from the engine's install for a mode, so every size of a family is ready after one Prepare; weights move to a configurable `--models-dir`. Omnia passes `<add-on>/user_files/models` (a symlink to the repo's git-ignored `models/` on a dev install), puts Prepare/Remove on the family card, and Keys lists every ready size ("Ready" / "downloads N MB"), re-reading after a job.
**Why:** each Whisper size needed its own no-op Prepare and Keys showed only individually prepared sizes; checkpoints should sit where the maintainer controls them.
**Files:** omnia-infer `server/services/admin/library.py`, `core/home/`; Omnia `core/system/native_runtimes/omnia_infer/{spec.py,report/,control/}`, `gui/intelligence/settings/`, `scripts/packaging/install_addon.py`, `.gitignore`.
**How to verify:** `scripts/dev/run_tests.sh`; Native runtimes → Prepare Whisper once, Keys lists all sizes.
**Notes / rollback:** an existing local install needs **Update** (0.7.5 for `--models-dir`).

---

## 2026-12-08 — Model menus in a top layer; Smart Notes Sound row (PR #286)

**What:** The cascading model menu renders in a body-level layer above sticky headers and shows only "Loading models…" while fetching; Smart Notes' Model section gains a Sound row (inherit uses it; Auto-detect per language is an option); summary tiles name one provider.
**Why:** the field table's header covered submenus; Smart Notes made audio with no Sound choice.
**Files:** `gui/shell/kit/web/model-menu.js` + CSS, `gui/intelligence/smart_notes/`, `core/intelligence/providers/presets.py`.
**How to verify:** `scripts/dev/run_tests.sh`.
**Notes / rollback:** additive config.

---

## 2026-12-08 — Model pickers refresh on open; no "(saved)"; four model kinds; GPU loaded vs selected (PR #282)

**What:** Every model picker (the shared `model-source.js`/`model-menu.js` pair and the Keys card's own lists) refetches on open instead of offering a "Retry" beside the list — a provider's submenu, a feature's model select, or a Keys card's model row all call `OmniaModelChoice.refresh()` the moment they open (pointer, focus or keys), debounced to one in-flight request per picker and none within 2 s; loading/empty/error rows are muted (`--fg-muted`, disabled), never a red error row. A stored choice the provider no longer lists is never shown as a fake "name (saved)" entry: Python resolves it the same way the hub does (`LegacyChoiceTranslator.of_kind`) to the endpoint that now runs it, or to Omnia's default. omnia-infer's Keys row distinguishes GPU **loaded** from merely **selected** ("GPU idle — nothing loaded" / "On GPU now: …"; "Selected: … · loaded now: …"), since a selected model may have been idle-stopped. The four model kinds are named Text / Image / Sound (TTS) / Speech (STT) consistently across the AI settings tab, feature model rows, Voice Answer's tips and Smart Notes' tiles.
**Why:** a dropdown showing "This endpoint lists no speech-recognition model." read like a choice next to "Retry"; a deleted engine's stale "faster_whisper (saved)" sat beside a red error with nothing to do about it; "Stop GPU now" was offered for a model that was only selected, not actually loaded, so it did nothing.
**Files:** `src/omnia/gui/shell/kit/web/{model-source.js,model-menu.js}`, `gui/shell/settings/form/choices/model.py`, `core/intelligence/providers/infer/legacy_choices.py` (`LegacyChoiceTranslator.of_kind`), `gui/shell/settings/form/controls/feature_models.py`, `gui/intelligence/settings/controllers/{account,endpoint_setup}.py`, `gui/intelligence/settings/web/{01-bridge.js,03-keys.js}`, `core/system/native_runtimes/omnia_infer/report/{selection,capabilities}.py` (`gpu_loaded`), `core/intelligence/providers/hub/views/accounts.py`, `gui/intelligence/smart_notes/*` tile naming, guides (AI settings, omnia-infer, local server, Voice Answer, Pronunciation check).
**How to verify:** `scripts/dev/run_tests.sh`; `pytest tests/gui/shell/kit/test_model_source_script.py tests/gui/shell/kit/test_model_menu_script.py tests/gui/intelligence/settings/test_endpoint_models.py tests/gui/intelligence/settings/test_endpoint_setup.py tests/gui/shell/settings/form/choices -q`.
**Notes / rollback:** additive/display-only — a stored legacy choice is rewritten only when the learner picks again, never by this change. The Native runtimes → Models page's own kind tab still said "Speech recognition" after this PR (a different surface, `core/system/native_runtimes/omnia_infer/report/library.py`'s `GROUPS`); fixed separately. Guide screenshots still show the old tab name until re-shot.

---

## 2026-12-08 — Native runtimes → Models page: family cards with a size picker, no "All"/"Prepared only"; "Sentence embedding" (PR #281)

**What:** The Models page shows one kind at a time (no "All" tab) as a `tablist` of spaced pill tabs; models that differ only by size (Qwen3 1.7B/4B, Whisper tiny…large-v3-turbo) group into one family card with a segmented size control (`radiogroup`, roving focus/arrows) instead of a run of near-identical rows; picking a size swaps the card's size, licence, chips, state and Prepare/Remove/Retry in place, and the pick survives a poll. The default size opened is the prepared one (the in-use one first), else the recommended one, else the smallest. The "Prepared only" filter is gone — the page only prepares environments, and each size's own dot already shows what is prepared. "Sentence vectors" is renamed "Sentence embedding" everywhere a learner reads it (kind tab, Keys card row, Voice Answer's tips, the embedder's errors). Needs omnia-infer 0.7.3 (`family`/`size_label` on `/admin/models`); an older server still works, one card per model.
**Why:** the kind tab bar looked cramped and the "All" tab added little; a family of near-identical size variants was a long scroll of duplicate-looking cards; "Sentence vectors" didn't match the rest of the kind naming.
**Files:** `3rdparty/omnia-infer` (pin 0.7.3), `core/system/native_runtimes/omnia_infer/spec.py`, `scripts/packaging/contract_vendor.py`, `core/system/native_runtimes/omnia_infer/report/{model_family.py (new),library.py,library_row.py}`, `gui/intelligence/settings/web/04-model-library.js` + CSS (design tokens for the pill tabs and segmented control), rename sweep for "Sentence embedding" across `core/intelligence/providers/*`, `plugins/reviewing/voice_answer`, guides (`ai-settings/omnia-infer`, `ai-settings/README`, `local-server/README`, `voice-answer/README`).
**How to verify:** `scripts/dev/run_tests.sh`; `pytest tests/core/system/native_runtimes/omnia_infer/report/test_model_family.py tests/core/system/native_runtimes/omnia_infer/report/test_library.py tests/gui/intelligence/settings/test_model_library.py -q`.
**Notes / rollback:** no persisted key changes (`embeddings` kind id unchanged; the page's own localStorage filter keeps only `kind`, an old stored `prepared_only` is ignored). Rollback = revert the PR and the omnia-infer pin; against omnia-infer < 0.7.3 everything still works, degraded to one card per model.

---

## 2026-12-07 — CI review: mechanical-file filter and shard chunking (PR #279)

**What:** `scripts/ci/mechanical_diff.py` (`MechanicalDiff`) classifies a PR's diff into mechanical (a pure rename, or a Python hunk where every changed line is blank, part of an import statement, or a comment/docstring line that differs from its counterpart only in module-path tokens) versus review (everything else: added/deleted/binary files, mode changes, non-Python hunks, any real code change). `scripts/ci/pr_changes.py` (`PullRequestChanges`) finds the PR's base and reads the full diff with rename detection. `scripts/ci/review_shards.py` marks each shard file's mechanical files under a "do NOT review" section (verified instead by `test_import_paths`/`test_docstring_refs`/`test_path_references` and the full suite) and splits any shard with more than 60 review files into `<shard>-1`, `<shard>-2`, … chunks, cut in sorted path order.
**Why:** a 2184-file package-refactor PR (#276) held shards of 722/582/523 files — too many for one review job to read in 75 minutes, so every round reviewed a different subset and the review never converged; roughly two thirds of those files were mechanical renames/import fixes already covered by the architecture tests.
**Files:** `scripts/ci/{mechanical_diff.py,pr_changes.py,review_shards.py}` (no `.github/workflows/*` edit — the workflow still only passes file names).
**How to verify:** `scripts/dev/run_tests.sh`; `pytest tests/scripts/ci -q` (classification, chunk boundaries at 60/61/120/121, per-chunk marker modes, the CLI contract).
**Notes / rollback:** the CLI arguments and JSON shape (`shards`/`review`/`modes`) are unchanged; shard files are now sorted by path instead of API order. The chunk cut is positional (documented trade-off): adding/dropping a review file shifts only the chunks after it.

---

## 2026-12-07 — Package hierarchy: core in six groups, plugins and gui by what the code does (ADR-078, ADR-079)

**What:** `src/omnia` is regrouped without behaviour changes. The core root holds `__init__`/`plugin`/`manager`/`registry` and six groups: `components/` (sections, services, config, logs), `language/` (i18n, notes [was `lang`], guides), `system/` (anki_compat, concurrency, network with `transport/`, native_runtimes), `intelligence/` (providers, the Assistant with its agent, speech: audio, listening, pronunciation), `reviewer/`, `sync/`. Native runtimes are classes registered by name (`NativeRuntime`, `VenvRuntime`, `AudioCodecRuntime`, `OmniaInferRuntime`). Every plugin root holds exactly `__init__.py` + `config.py`; the rest sits in subpackages named for what it does (`timing/`, `matching/`, `stages/`, `scoring/`, `planning/`, `checking/`, `catalog/`, `search/`, …), and Smart Notes moved to `plugins/intelligence/smart_notes/` (`engine/`, `toolbox/`, `authoring/`, `generation/`, `clippers/`, `transfer/`). `gui/` mirrors the sections (`gui/<section>/<feature>/`) plus `gui/shell/` (`kit/`, `settings/`, `guides/`, `assistant/`, `sync/`); 23 web assets renamed (`page.*`, `tabs.*`, `stats.*`). The user-tool import surface moved with it (ADR-078, revised): `ImportGuard.ALLOWED_MODULES` admits only the new prefixes and refuses any other import, old or new, with the same message; nothing rewrites a saved tool, a sample tool, or a transfer bundle's tool — the sample tools and the tool author's example were edited by hand to the new paths.
**Why:** 19 flat core subpackages, `domain/services/integration/ui` layers repeated in every plugin, and a flat gui of 20 folders made code hard to find; the layout is now checkable (rules R1–R21 in `tests/architecture/`) instead of a convention.
**Files:** every module under `src/omnia/{core,plugins,gui}` (moves, `git mv`), `core/system/native_runtimes/{base,registry,managed}.py` (new), `gui/shell/settings/form/previews.py` (anchors by dotted path), `tests/architecture/` (new rules, `source_tree.py` indexes `scripts/`, `test_path_references.py` new: every path-like docstring/comment reference under `src/omnia`, `docs/`, `.claude/*.md` and `tests/` resolves), the mirrored `tests/` tree, `docs/samples/*/sample.md` (tool imports, hand-edited to the new paths), `scripts/{evaluation,dev/guide_shots}`.
**How to verify:** `scripts/dev/run_tests.sh`; `pytest tests/architecture -q` (no allowlist left); `pytest tests/plugins/intelligence/smart_notes/toolbox/user/test_guard.py tests/architecture/test_import_paths.py -q` (the user-tool surface).
**Notes / rollback:** No persisted name changed (component ids, config sections, `pycmd` routes, sample ids, provider and runtime names). Logger names derived from `__name__` changed. A dev `install_addon --copy` over an old copy leaves stale folders; reinstall clean, and restart Anki after pulling. Rollback = revert the PR; a tool written against an old path needs its import fixed by hand (ADR-078), same as before this entry's first draft.

---

## 2026-12-07 — Switch-over to omnia-infer 0.6: one provider family, no local engines, no Builtin/Remote (ADR-071 to ADR-076)

**What:** Every model Omnia can use now runs in omnia-infer 0.6 over HTTP — `core/providers/infer/` (transport, client factory, TTS, embedder, voices, admin, legacy-choice translation) wraps the vendored `omnia_infer_client` for TTS, embeddings and the admin surface (model library reads, prepare/remove, pick via `PUT /admin/selection`; no 0.5 server support). The three 0.5 local engines (`faster_whisper`, piper/Kokoro/viet-tts, the speech sidecar) are deleted; `InferTTSProvider` is the one in-process TTS path for any `custom:<label>` endpoint. `ModelSources`/`ProviderLabels`/`EndpointKinds` (new) replace the old Builtin/Remote split with one ordered provider list, each named by itself with a quiet kind hint ("omnia-infer · this computer"); the shared pickers (`model-source.js`, `model-menu.js`, `feature-models.js`) lost the level accordingly. Speech recognition starts with no default (D5: `STTSettings.provider` defaults to `""`; Groq joins OpenAI as a cloud option); a stored `faster_whisper` choice is translated like any other legacy choice. An endpoint's missing model now says "downloads N MB" (its own reported size) instead of the bare "not downloaded yet", wherever the server knows the size.
**Why:** 0.5 ran local models two ways — inside Omnia's own process/venv sidecars, and over HTTP to the learner's own omnia-infer — duplicating download, device-detection and process-management code that omnia-infer 0.6 now does once, properly, behind one typed `/admin` + `/v1` API.
**Files:** `requirements/requirements-vendor.txt`, `vendor/universal/omnia_infer_client/`, `core/runtime/omnia_infer/spec.py` (pin: 0.6.4), `core/providers/infer/` (new), `core/providers/{base,embedding,stt/__init__,stt/openai_compatible,tts/__init__,tts/voices}.py`, `core/providers/endpoints/{openai_family,waking_stt,model_listing}.py`, `core/providers/views/{model_sources,provider_labels,endpoint_kinds(new),accounts,__init__}.py`, `core/config/models.py` (`STTSettings`, `GroqSTTSettings`, `EmbeddingSettings`), `core/config/repository/{config_repository,provider_writer}.py`, `core/providers/hub/{hub,provider_configs}.py`, `gui/ai_settings/{catalog_inputs,web/01-bridge.js,web/02-account.js,controllers/speech/speech_test}.py`, `gui/settings/controls/model_choices.py`, `gui/smart_notes/web/02-catalog.js`, `gui/web/{model-source.js,model-menu.js}`, `plugins/reviewing/voice_answer/{__init__,config,domain/recheck_choice,services/pronunciation}.py`, deleted: `core/providers/stt/faster_whisper.py`, `core/providers/tts/local/`, `core/runtime/speech/`, `models/piper/`, plus every test file mirroring the above (`tests/architecture/test_no_locality.py` new).
**How to verify:** `scripts/dev/run_tests.sh`; `pytest tests/core/providers/infer tests/core/providers/views tests/gui/test_{model_source,model_menu,feature_models}_script.py tests/gui/ai_settings tests/gui/settings tests/architecture/test_no_locality.py -q`.
**Notes / rollback:** Native runtimes → Models (`ModelLibraryController`, `04-model-library.js`, `ModelLibraryView`) ships here; Keys picks send one `PUT /admin/selection` on Save. No 0.5 server support at all (no `/setup` fallback): a pre-0.6 server gets one plain message. Rollback = revert the PR; the learner's saved choices are translated on read, never rewritten on disk by the translator.

---

## 2026-12-06 — The Assistant becomes a tool-calling agent; `core/agent` seam (ADR-070)

**What:** A generic ReAct agent in `core/agent/` (Tool, ToolRegistry with a read-only policy, AgentPolicy, AgentTrace, AgentLoop) and tool calling in the provider layer (`supports_tools`, `chat_with_tools`, `stream_chat_with_tools`) for the OpenAI-compatible family (streamed) and Gemini (function calling). The Assistant answers as an agent inside its guards: a small guide pack, then read-only tools (`search_guides`, `search_code`, `list_decks`, `deck_stats`, `get_templates`, `search_notes`, `get_note`), then the audit over every source, tool results included; providers without tools keep the one-call answer. The pane shows a dimmed step line while tools run; "What is sent" is removed; "Include card contents" became "Let the Assistant read my cards" (same key, on by default). Answers follow the question's language; small talk gets a short reply with no model call.
**Why:** Retrieval chose what the model could know, so a missed page meant a wrong answer, and the learner's own words and schedules were out of reach.
**Files:** `core/agent/`, `core/providers/llm/{chat.py,base.py,gemini.py,gemini_tool_wire.py,openai_compatible/}`, `core/providers/{endpoints/waking.py,usage/recording.py}`, `core/assistant/{service/,tools/,prompting/source_ledger.py,grounding.py,settings.py,reply.py}`, `core/assistant/guard/scope_guard.py`, `core/assistant/collection/{collection_view,anki_view,collection_context,name_resolver}.py`, `core/anki_compat/cards.py`, `core/lang/language_guess.py`, `gui/assistant/{session,page,answer_view}.py` + `web/`, `scripts/evaluation/agent/`, `docs/guidance/assistant/`.
**How to verify:** `pytest tests/core/agent tests/core/assistant tests/gui/assistant tests/core/providers -q`; `python -m scripts.evaluation.assistant_eval --agent` (scripted: 10/10 answered, every truth stated); with an endpoint: `--agent --base-url … --model …`.
**Notes / rollback:** `AssistantService.create(agent=False)` restores the one-call answer everywhere. The guide's pictures were re-shot; the harness's canned model calls no tools, so they show the one-call answer (no step line).
## 2026-12-06 — omnia-infer adds no endpoint; its row shows the address and key (ADR-068, PR #265)

**What:** Installing omnia-infer no longer registers "omnia-infer (local)" in 🔑 Keys. Once installed, its row on Native
runtimes shows the address it serves on and its key (masked, Show, Copy) and "Add it in 🔑 Keys as an endpoint to use it";
the learner adds the endpoint like any server. An endpoint is recognised as this computer's omnia-infer by its address
(loopback host + the runtime's port; Uninstall forgets the port), so it is still woken before each call and the Assistant
still finds it. The key lives in the secrets store (`runtime.omnia_infer.api_key`), stored as soon as install adopts it,
and survives Uninstall; after every start (and on New key) endpoints holding that key are re-pointed at its
address. The endpoint an older build registered is left as an ordinary endpoint (its key copied to the runtime first);
the learner deletes it in Keys. The `endpoint_catalog` op (refresh after
an install) is gone again.
**Why:** a learner who had added their own endpoint for the server saw it twice in every picker.
**Files:** `src/omnia/core/runtime/omnia_infer/{runtime_key,served_endpoints}.py`,
`core/runtime/omnia_infer/service/{runtime,activation,messages,row_state}.py` (`endpoint_link.py` removed),
`core/runtime/wakers.py` (`endpoint_waker`, `ServingWaker`), `core/providers/{hub/hub,endpoints/model_listing,views/accounts}.py`,
`core/assistant/model_chooser.py`, `core/config/repository/config_repository.py` (`secret`, `store_secret`),
`gui/ai_settings/{controllers/{omnia_infer,endpoint_setup}.py,web/{03-keys,04-omnia-infer}.js}`, guides
`docs/guidance/{ai-settings,local-server,assistant}/**`, `scripts/dev/guide_shots/{driver/fakes/{runtimes,services}.py,lists/ai-settings.json}`.
**How to verify:** `scripts/dev/run_tests.sh`; `pytest tests/core/runtime/omnia_infer -q`; in Anki, Native runtimes →
omnia-infer → Install: 🔑 Keys is unchanged, the row shows Address/API key; add an endpoint with them and its card says
"This is this computer's omnia-infer".
**Notes / rollback:** additive storage only (one secrets file). Reverting brings back the registration: an older build
relinks the endpoint carrying `runtime`, or creates a new one if the learner deleted it.

## 2026-12-06 — Assistant grounding: every named guide, code, templates and notes; no vanishing answers (ADR-069)

**What:** The Assistant picks passages pool by pool (guides, Omnia's code and the companion repositories', the learner's card templates and notes), each named feature's guide and code first, within a budget sized to omnia-infer 0.5's 8,192-token request; passages come in the answer's language. The streamed text is a dimmed draft; when the audit removes it all, the pane says the answer couldn't be matched to its sources (`UNMATCHED`), not that the guides don't say. Citations name their kind (guide, `path:symbol`, `note type › card › side`, note → Open in Browse).
**Why:** A learner's question naming three features reached the model with one passage (VI-rate token estimate, one passage per section), the draft streamed then vanished, and a second answer was only an echo of the collection block's first line.
**Files:** `core/assistant/grounding.py`, `core/assistant/knowledge/{topics.py,code/}`, `core/assistant/retrieval/picker.py`, `core/assistant/knowledge_base.py`, `core/assistant/collection/index/`, `core/assistant/guard/answer_audit.py`, `core/assistant/prompting/{budget,prompt_builder}.py`, `core/anki_compat/collection.py`, `gui/assistant/{answer_view,session,page}.py` + `web/`, `scripts/packaging/knowledge_bundle.py`, `.github/workflows/{release,ankiweb}.yml`, `docs/guidance/assistant/`.
**How to verify:** `pytest tests/core/assistant tests/gui/assistant tests/scripts/packaging -q`; `python -m scripts.packaging.knowledge_bundle` writes `build/knowledge/subrepos.json.gz` (~320 KB) with the submodules checked out.
**Notes / rollback:** Code index ≈2 s / ≈40 MB per open window; the Assistant's own modules are excluded from it. Notes are read only with "Include card contents". Reverting the PR restores guide-only retrieval; the bundle file is then ignored.

## 2026-12-06 — Sample updates say what changed (PR #263)

**What:** A sample manifest carries an optional `changes` list (per version, EN+VI bullets). When a sample shows "Update available", its pane lists what is new since the installed version (newest 3, older ones counted), one line on what an update keeps, and a full-sync warning only when the update adds a field or card type; the Update confirmation repeats it; the Samples list row shows "New in <version>: …".
**Why:** An update replaces the note type's templates and styling; learners need to see what changes, and that their notes, cards and history stay, before pressing Update.
**Files:** `plugins/samples/sample_library/domain/catalog/changes.py`, `gui/sample_library/update_notes.py`, `gui/sample_library/{pane,actions}.py`, `gui/settings/web/06-samples.js`, `docs/samples/*/sample.md` (`changes`), CONVENTIONS "Samples".
**How to verify:** `pytest tests/plugins/samples tests/gui/sample_library -q`; bump a sample's version without a `changes` entry → `TestEveryVersionSaysWhatChanged` fails.
**Notes / rollback:** `changes` is optional and `manifest_version` stays 1, so older Omnia ignores it. Every version bump must add its bullets (guard test).

## 2026-12-06 — Per-model CPU/GPU mode, and the omnia-infer 0.5.0 pin (ADR-067)

**What:** On an omnia-infer endpoint card in 🔑 Keys each model row (Text, Image, Speech) is the server's catalog for the
row's mode beside a CPU | GPU control; a pick (a model, or the other mode) sends `PUT /setup` with that kind's
`{model, mode}` (0.5) or the older form (0.4), with the job's progress and Cancel under the rows. The "Models & mode"
section is gone. A use-only key sees the catalog with only what is served to pick, and is told to paste an admin key; a
model-free server says "No model chosen yet — pick one per row"; a hand-added card for this computer's omnia-infer says it
is the same server. The GPU row is blurred and disabled while no model of the card runs on the GPU, and Stop frees only the
GPU's models on a 0.5 server. Omnia's default cards are Provider | Model | Mode; the feature panes' cascading menu is
Remote ▸ endpoint ▸ CPU | GPU ▸ model (no mode badge on the endpoint). A choice in a mode the server is not serving asks
the server to load it there when the card's key is an admin key, else says what it runs ("ask its admin or pick CPU").
Stored additively: `text_mode` / `image_mode` / `stt_mode` on the card, `[stt].endpoint_mode`, `mode` in `[ai_presets]`
choices and Voice Answer's `recheck_mode`. The local runtime is pinned to omnia-infer 0.5.0 (`spec.py` VERSION + sha256,
the `3rdparty/omnia-infer` submodule at tag v0.5.0): an install or Restart from Omnia now runs the per-model server.
**Why:** the maintainer wants each model to run where it is chosen (speech on CPU beside text on GPU on one server); a
server-wide mode forced every model to move together, and a model-free install's card read "0 models" as if it could run
nothing.
**Files:** `src/omnia/core/runtime/omnia_infer/{spec.py,report/{selection,capabilities,setup_job}.py}`, `3rdparty/omnia-infer`;
`src/omnia/core/providers/endpoints/{mode_switch,model_listing,server_control}.py`;
`src/omnia/core/providers/{presets.py,views/{accounts,model_list_request,model_sources}.py}`;
`src/omnia/core/config/{models,fields,schema}.py`, `core/config/repository/{config_repository,provider_writer}.py`;
`src/omnia/gui/ai_settings/{controllers/{endpoint_setup,endpoints,defaults}.py,web/{02-account,03-keys,04-omnia-infer}.js,web/page.css}`;
`src/omnia/gui/web/{model-source,model-menu,feature-models}.{js,css}`; `src/omnia/gui/settings/{controls/*,form/config_panel/fields.py,web/05-form.js}`;
`src/omnia/plugins/reviewing/voice_answer/config.py`; guides `docs/guidance/{ai-settings,local-server}/**`;
`scripts/dev/guide_shots/{driver/fakes/server.py,lists/{ai-settings,local-server}.json}`.
**How to verify:** `pytest tests/ -q`; `python -m scripts.dev.guide_shots --guides ai-settings local-server` (Anki's
interpreter); in Anki, 🔑 Keys → an omnia-infer card: press GPU on one row, CPU on another.
**Notes / rollback:** 0.5 reports `selection.choices` (each kind's `{model, mode, runs_on, viable}`) and `selection.on_gpu`
beside the 0.4 keys; `ServedSelection` reads both shapes, so a remote 0.4 server keeps working (one mode for the whole
server, the old swap question). `viable:false` is a hint ("not recommended on CPU (slow)"), never hidden. Requests stay OpenAI-compatible (model id only): a choice refused at pick
time keeps its mode, and the server runs the model where it is served. Rollback: revert the PR; stored `*_mode` keys are
ignored by older builds (ADR-010).

## 2026-12-06 — Pre-release fixes from the end-to-end test (PR #259)

**What:** Note Maintenance preview no longer crashes on PyQt 6.9 (`QTimer.singleShot` context overload banned by an architecture
test); `ProviderOffer` offers only providers that can be set up, with `display_names` labels (`remote::Gemini (Vertex)`);
`ShortcutLabel` renders ⌘/Ctrl per platform everywhere; providers report `is_set_up()` (a fresh profile shows "not set up", no
credit fetch); AI settings refresh their catalogs after Keys saves; Guide buttons on AI settings/Sync/Samples; Cultivation set up
while off; Sync and Word Lookup ports editable, a taken port is a one-line warning; `run_after` timers have a parent; VI sample
summaries; Voice Answer keeps no take without an answer to check.
**Why:** defects found installing the built add-on on a fresh profile, the way a learner will after the AnkiWeb release.
**Files:** `core/providers/views/provider_offer.py`, `core/i18n/shortcuts.py`, `core/anki_compat/*`, `gui/ai_settings/**`,
`gui/note_maintenance/preview_dialog.py`, `gui/sync/page.py`, word_lookup port control, `tests/architecture/test_qt_calls.py`.
**How to verify:** `pytest tests/ -q`; real-Qt smoke `tests/smoke/run_smoke.py` (note_maintenance step resizes the preview).
**Notes / rollback:** additive config only (`[sync] port` per machine already existed; sample `summaries.vi` optional).

---

## 2026-12-06 — Learner-first guides, pictured by the harness (ADR-066)

**What:** Every in-app guide (20 feature and Omnia guides, their sub-pages, the index and the three sample study guides; EN + VI)
follows ADR-066's template: How to use (what it does, one worked flow, one picture per step, settings named inline), Watch out,
When something looks wrong, Where. The pictures come from the scratch-Anki harness, now able to shoot Anki's main window, Add
window and Browser, dialogs and message boxes, the Assistant answering, the Pronunciation check's later states, the Sync pane,
runtimes and omnia-infer from canned state, and FSRS-forged memories. The guide reader draws a picture's `.dark` sibling in the
dark theme; guides ship light pictures only (the 15 MB budget). Note Maintenance's field-map help no longer shows raw markup.
**Why:** guides were long topic dumps a learner could not act on; pictures went stale with every UI change.
**Files:** `docs/guidance/**`, `docs/samples/*/guide*.md` and their `images/`; `scripts/dev/guide_shots/**` (surfaces, fakes,
`examples/`, `lists/`); `src/omnia/core/guides/catalog.py` + `src/omnia/gui/guides/tabs.py` (dark siblings);
`src/omnia/plugins/editing/note_maintenance/tasks/builtin/{strip_ipa,extract_audio_file_name}.py`; `.claude/WORKFLOW.md`.
**How to verify:** `pytest tests/ -q`; `python -m scripts.dev.guide_shots --check`; `python -m scripts.dev.guide_shots`
(needs Anki's interpreter); open any guide in Tools → Omnia.
**Notes / rollback:** re-shoot after a UI change (`--guides <slug> --publish`); a shot that needs the real network, a second
computer's package (Sync's copy step) or a real download is out of reach by design: nothing in a shot leaves the machine.

---

## 2026-12-06 — Guide screenshot harness (PR #256, ADR-066)

**What:** `python -m scripts.dev.guide_shots` renders settings panes, guides, sample panes and the real reviewer (Voice Answer,
Pronunciation check, Auto Flip, overdue cards…) in a scratch Anki (own base folder, synthetic collection, Anki's interpreter,
offscreen) from per-guide JSON shot lists; canned STT/TTS/LLM; deterministic, size-capped, privacy-checked PNGs; `--publish`.
**Why:** the user-first guide rewrite needs one screenshot per step, reproducible after every UI change, never from a real profile.
**Files:** `scripts/dev/guide_shots/**`, `tests/scripts/dev/guide_shots/**`, `.claude/WORKFLOW.md`; `tests/smoke/capture_screens.py` removed.
**How to verify:** `python -m scripts.dev.guide_shots --check`; `python -m scripts.dev.guide_shots --guides voice-answer`.
**Notes / rollback:** needs Anki's interpreter (`--anki-python` / `OMNIA_ANKI_PYTHON`); CI runs only the schema/size tests.

---

## 2026-12-06 — ⓘ info markers on settings fields

**What:** A setting whose help says more than its row's line gets an **ⓘ** after its name; hover, focus or click shows
the whole explanation in a tooltip laid over the page (Esc / a second click / a click elsewhere closes it; one open at
a time; `aria-label` "About “…”", `aria-describedby`, `aria-expanded`). Decided in Python from the schema's help
(`config_panel.HelpText`: `help` = first sentence, `info` = the whole text when there is more), so every plugin's form,
sample features and Note Maintenance get it generically; "Show more" is gone. The same shared marker
(`gui/web/info-marker.{js,css}`) is used by the AI settings Keys rows (`accounts.FIELD_INFO`, Models & mode, GPU) and
Smart Notes' options (their pointer-only `title`s become markers via `omniaInfoFromTitles`). Four long Voice Answer help
lines were rewritten to a short first sentence.
**Why:** non-obvious settings explained on demand, keyboard-accessible, without turning rows into paragraphs.
**Files:** `gui/web/info-marker.{js,css}`, `gui/assets.py`, `gui/settings/form/config_panel/{help_text,fields}.py`,
`gui/settings/web/{05-form.js,settings.css}`, `gui/settings/controls/feature_models.py`, `gui/note_maintenance/**`,
`gui/ai_settings/{html.py,web/03-keys.js,web/04-omnia-infer.js}`, `core/providers/views/accounts.py`,
`gui/smart_notes/{html.py,web/05-handlers.js,web/07-init.js}`, `plugins/reviewing/voice_answer/config.py`, guides.
**How to verify:** `pytest tests/gui/test_info_marker_script.py tests/gui/settings/form/test_help_text.py -q`; by hand: a
feature pane → point at an ⓘ; Tab to it, Esc.
**Notes / rollback:** stored values unchanged; the field payload's `help` is now the first sentence only (`info` carries
the rest), so a page drawing `field_payload` must show `info` to keep the full text.

---

## 2026-12-06 — Pronunciation check everywhere (ADR-064)

**What:** Voice Answer's answer side (the "You said" panel and the Pronunciation check's button/panel) is drawn inside Anki's
own render queue (`VoiceView.after_render` → `_queueAction`, try/catch so a throw never stops the next card). The check's
box sits under the "You said" panel, else a new "Heard:" line (choice/Order cards answered through the voice input seam),
else the typing comparison, else after `<hr id=answer>`. A second bottom-bar button, the 🗣 (`voice_answer.pron`, order 15),
dimmed until the back of a card with a kept take is on screen, and a **Pronunciation check shortcut** (`check_shortcut`,
default Ctrl+Shift+K) toggle the panel and scroll it in. The open panel holds Auto Flip's answer timer
(`hold_answer`/`release_answer` on `auto_flip.runtime`). A take is kept only when its transcription heard something; the
take waits one question so Undo restores the check. The Speech recognition playground gains an **Expected text** box and the
same check, drawn by one shared panel (`gui/web/pronunciation-panel.js`) from `core/pronunciation/check/` (`CheckState`,
`Heard`, `CheckReport`, `CheckVoice`). The bottom-bar seam lets a plugin declare further named buttons and a disabled look.
**Why:** On any back with an image or an `@import` stylesheet Anki swaps `#qa` 200–800 ms after `reviewer_did_show_answer`,
so the button was wiped and never redrawn; a long back, a template drawing its own result, a page-answered quiz card or Auto
mode left no reliable way to open the check, and the playground could not test pronunciation against a chosen text.
**Files:** `core/reviewer/bottom_bar/{bar_button,bar_event,bottom_bar}.py`, `bottom_bar/web/bar.{js,css}`,
`core/pronunciation/check/`, `gui/web/pronunciation-panel.{js,css}`, `gui/assets.py`, `gui/voice_answer/web/*`,
`plugins/reviewing/voice_answer/{__init__,config}.py`, `voice_answer/services/{pronunciation,controller}.py`,
`voice_answer/integration/{reviewer,shortcuts}.py`, `voice_answer/ui/{view,pronunciation_view,check_button}.py`,
`plugins/reviewing/auto_flip/{__init__,runtime}.py`, `gui/ai_settings/controllers/speech/` (moved `speech_test.py` +
`speech_check.py`), `gui/ai_settings/{html.py,web/02-speech-test.js,web/page.html,web/page.css}`, guides (voice-answer,
ai-settings; EN + VI), `tests/smoke/run_smoke.py` (real-Chromium step).
**How to verify:** `pytest tests/plugins/reviewing/voice_answer tests/plugins/reviewing/auto_flip tests/core/reviewer/bottom_bar
tests/core/pronunciation tests/gui/ai_settings -q`; with Anki's interpreter, `QT_QPA_PLATFORM=offscreen <anki python>
tests/smoke/run_smoke.py` → step "voice_answer · panel + Pronunciation check survive a back with an image" OK.
**Notes / rollback:** `check_shortcut` is a new key (ADR-010: older builds ignore it). The 🗣 is in the bar whatever the 🎤's
Position. Revert the feature commit to roll back; the `controllers/speech/` move is its own refactor commit.

---

## 2026-12-06 — Cascading model picker; two-select AI defaults; no reload buttons; mode-switch swap

**What:** Every feature-pane model row (Voice Answer, Phrase Check, Smart Notes, the Assistant) is ONE button that opens a
cascading menu: Omnia's default / Builtin ▸ engine ▸ model / Remote ▸ endpoint ▸ model, each model with its CPU/GPU badge and
the catalog's "not recommended on CPU" warning, each endpoint with its server's mode once known; an endpoint's list loads when
its submenu opens, with "Loading models…" and an inline Retry entry. WAI-ARIA menu button (roles, aria-expanded/checked,
arrows, Enter/Space, Esc, Home/End, typeahead, Tab). The AI settings defaults (and every other full picker) are exactly two
selects, Provider + Model. No ↻ anywhere: Keys' model fields are lists filled when the card is drawn (Retry entry on
failure), the Sound tab fetches its voices on first show, Models & mode offers "Try again" only beside a failure. Switching
an omnia-infer's mode swaps selected models that are `viable:false` there for that mode's default, after a confirm. omnia-infer
pinned to v0.4.2.
**Why:** one compact, keyboard-accessible way to pick a model where the setting is; models always from the source's list.
**Files:** `gui/web/model-source.{js,css}` (`OmniaModelChoice`, `OmniaModelSelects`), `gui/web/model-menu.{js,css}`
(`OmniaModelMenu`), `gui/assets.py`, `core/providers/endpoints/model_listing.py` (`ModelFacts`, `mode`),
`core/providers/views/model_sources.py`, `gui/ai_settings/web/{02-account,03-keys,04-omnia-infer}.js`,
`gui/ai_settings/controllers/defaults.py`, `core/runtime/omnia_infer/spec.py`, guides (ai-settings, voice-answer, local-server).
**How to verify:** `pytest tests/gui/test_model_menu_script.py tests/gui/test_model_source_script.py tests/gui/ai_settings -q`;
by hand: a Voice Answer model row → open → Remote → an omnia-infer → models with badges; AI settings → Text → two selects.
**Notes / rollback:** stored values unchanged (ADR-010); `ModelSources.labels()` drops `source`/`engine`/`endpoint`/`refresh`
and adds `provider`/`mode`/`pick_model`. Reverting restores the one-select compact layout.

---

## 2026-12-06 — Package layout v2: sections, components, SRP splits, scripts by job (PRs #250 + #251, ADR-062, ADR-063)

**What:** A behaviour-preserving restructure in two PRs. The `core` root is now the plugin framework only (`manager`,
`plugin`, `registry`); loose core modules became packages that keep their import path through `__init__` re-exports
(`anki_compat/`, `i18n/`, `services/`, `core/network/http/`, `core/providers/hub/`, `core/runtime/omnia_infer/service/`, …;
`ai_presets` → `core/providers/presets`, form descriptors → `core/config/fields`). The plugin system gains `Component`,
`SectionSetting`, `SectionFacility` and `Section` + `@register_section` (`core/sections/`); Display Interval and Grading Status
are Grading's section settings, Sample Library and Word Lookup are facilities; one `COMPONENT_REGISTRY`;
`PluginManager.plugins()` = features only, `components()` / `component(id)` = every kind. `plugins/` follows the settings
sections (`plugins/<section>/<plugin>/`, Smart Notes kept at `plugins/smart_notes`). God classes split into collaborators
(`ProviderHub` → `ProviderConfigs`/`ProviderCache`/`AutoVoiceMap`; `OmniaInferRuntime` → `SetupTracker`/`GatewayProbe`/
`RuntimeLogs`; `ConfigRepository`, `SettingsDialog`, `VoiceController`, the Auto Flip / Word Mastery / Smart Notes plugin
classes, …). `scripts/` is a package by job (`packaging/`, `release/`, `dev/`, `evaluation/`), one class per tool, run as
`python -m scripts.<group>.<tool>`. New architecture tests: core-root allowlist, sections, plugin `__init__` holds only its
component, tightened layering, wide-package docstrings, test tree mirrors source, `OVER_LIMIT` empty, 600-line ratchet
(33 long modules → 3 recorded exemptions).
**Why:** The tree had grown flat and uneven, so it no longer explained the code; four "plugins" were really section settings
or shared facilities; the package rules held only where someone remembered them. Last structural step before the AnkiWeb
release. Shared seams touched: the plugin system, `core/network/http`, `core/providers/hub`, `core/runtime` (`native_runtime`,
`omnia_infer/service`).
**Files:** `src/omnia/core/{registry,plugin,manager}.py`, `src/omnia/core/sections/**`, `src/omnia/core/{anki_compat,i18n,
services}/**`, `src/omnia/core/network/http/**`, `src/omnia/core/providers/{hub,presets.py,usage}`, `src/omnia/core/config/
{fields.py,repository/**}`, `src/omnia/core/runtime/{native_runtime,omnia_infer/service}/**`, `src/omnia/plugins/**` (every
plugin moved), `src/omnia/gui/settings/{form,controllers,page/overview}/**`, `scripts/**`, `tests/architecture/**`, tests
moved to mirror the source, CI/publish workflows, `.claude/WORKFLOW.md`, `docs/reference.md`. 791 + 138 files changed.
**How to verify:** `pytest tests/ -q -m "not llm and not integration and not live_endpoint"` (10173 passed, 53 skipped);
`pytest tests/architecture -q`; `pre-commit run --all-files`; `python -m scripts.packaging.build_addon` (non-source members
byte-identical to the pre-refactor build); `tests/smoke/run_smoke.py` and `tests/smoke/capture_screens.py` match the old `main`.
**Notes / rollback:** No persisted name changed (component ids, config sections, `enabled` keys, `pycmd` ops, sample ids,
the ADR-039 surface), so an older Omnia syncing with this one sees nothing different. Internal import paths moved with no
shims: rebase any open branch onto the new paths. Code that looks up a setting or facility must use
`PluginManager.component(id)`, since `plugins()` no longer returns them. `plugins/__init__.py`'s import block is the
registration order (alphabetical by id) and is fenced off from isort. Rollback = revert the two merge commits (no data
migration to undo).

---

## 2026-12-05 — omnia-infer 0.4 in Omnia (PR #247, ADR-061)

**What:** omnia-llm renamed omnia-infer (pin v0.4.1, submodule 30ebe94) with an ADR-010 migration (config fallback, endpoint
relabel + `former_labels`, safe `native_envs` move with rollback and token restore). Model-free install. Models & mode in Keys
for local and remote omnia-infer (progress, Cancel, admin key, EN/VI error codes, visible CPU | GPU, no fallbacks). Speech
recognition through the endpoint with word timings. Every model picker lists from the endpoint (compact and full layouts).
**Why:** install only installs and serves; models chosen when needed; never type a model name.
**Files:** `core/runtime/omnia_infer/**` (incl. `report/`, `LegacyOmniaLlmMigration`), `core/providers/endpoints/**`
(`EndpointModelLister`, `ModelListRequest`, `RuntimeWakingSTTProvider`), `gui/ai_settings/**` (`EndpointSetupController`),
`gui/web/model-source.js`, `3rdparty/omnia-infer`.
**How to verify:** `pytest tests/core/runtime tests/core/providers tests/gui/ai_settings -q`; by hand: Native runtimes → Install
(no model) → Keys → Models & mode → pick a CPU text model → chat.
**Notes / rollback:** endpoints without a speech model now ask to pick one in Keys (no silent `whisper-1`).

---

## 2026-12-05 — A feature's model sits beside the setting that uses it; no trailing Model section

**What:** The generic settings form no longer appends a **Model** section (`aiModels`). An `AINeed` now says where its model
goes on the form: `requires="<bool key>"` makes it that switch's dependent row, hidden (not greyed) while the switch is off;
`after="<key>"` places it after that field, in its group. `FeatureModels.place()` inserts one `ai_model` row per need into the
form's field payloads; `05-form.js` draws it (`aiModelControl`, no reader, saved at once through `save-ai-choice`, toast
"Saved"). Voice Answer: speech model after **Record shortcut**, text model under **Ask the AI for feedback**; Phrase Check: one
**Model** row after **Explain in**. Every model picker on a form (and in Smart Notes' / the Assistant's Model section) is the
shared control's new **compact** layout: one select (Omnia's default with what it resolves to, builtin engines' models and
remote providers in optgroups), on the row's line, a remote model box beside it; under the label only at ≤760 px. The full
layout no longer offers **Builtin** for a kind with no builtin engine. The select style moved into `model-source.css` (tokens,
system-colour fallbacks), so every host draws it alike. Storage unchanged: `[ai_presets].<owner>.<kind>`.
**Why:** The section repeated what the form already said (Voice Answer's AI feedback pointed at it; "Re-check with" sat inline
above it), and its boxed three-select pickers were unstyled outside the form.
**Files:** `core/ai_presets.py` (`AINeed.after` / `requires`), `gui/settings/controls/feature_models.py` (`place`),
`gui/settings/{dialog.py,html.py,config_panel.py,web/05-form.js,web/07-panel.js,web/settings.css}`,
`gui/web/{model-source.js,model-source.css,feature-models.js,feature-models.css}`, `plugins/{voice_answer,phrase_check}`,
guides (ai-settings, voice-answer, phrase-check; EN + VI).
**How to verify:** `pytest tests/gui/settings tests/gui/test_model_source_script.py tests/gui/test_feature_models_script.py
tests/plugins/test_ai_needs.py -q`; open Voice Answer's pane: no Model heading, the text model appears under AI feedback only
while it is on.
**Notes / rollback:** A new AI feature with a settings form must declare `after` or `requires` on each need (pinned by
`tests/plugins/test_ai_needs.py`). Revert the branch to restore the section; stored choices are untouched either way.

---

## 2026-12-05 — Each AI feature chooses its model in its own pane; AI settings' Per feature tab removed

**What:** AI settings lose the Per feature tab (its page, controller, ops `presets_data` / `set_preset` /
`open_feature_guide`, CSS, the baked `__AI_PRESETS`, `accounts.feature_preset_cards`). Each AI consumer's own pane shows a
**Model** section instead: one `omniaModelSource` per declared `AINeed` with "Omnia's default — <what it resolves to>" first,
saved at once into the unchanged `[ai_presets].<owner>.<kind>` keys. One payload builder (`FeatureModels`) and one page widget
(`omniaFeatureModels`) serve three hosts: the generic settings form (Voice Answer, Phrase Check; `aiModels` + `save-ai-choice`),
Smart Notes' page (**Change** beside the models hero; `save_ai_choice`, chips refresh from `in_use`) and the Assistant's pane
(**Model** in its header, lazily read with `models`; its setup reply offers **Choose a model**).
**Why:** Single responsibility: a feature's model is part of that feature, found where its other settings are; AI settings keep
only what is shared (providers, keys, Omnia's defaults, runtimes).
**Files:** `gui/settings/controls/feature_models.py` (new), `gui/web/feature-models.{js,css}` (new),
`gui/settings/{dialog.py,html.py,web/07-panel.js}`, `gui/smart_notes/{html.py,dialogs/context.py,
dialogs/controllers/ai_settings_link.py,web/12-window.js}`, `gui/assistant/{page.py,html.py,web/03-models.js}`,
`gui/ai_settings/**` (tab removed), `core/providers/views/accounts.py`, `core/labels.py`, guides (ai-settings, assistant,
phrase-check, smart-notes, voice-answer; EN + VI).
**How to verify:** `pytest tests/gui/settings tests/gui/smart_notes tests/gui/assistant tests/gui/ai_settings
tests/gui/test_feature_models_script.py -q`; in Anki: Voice Answer's pane → Model → pick a size → `features.toml`
`[ai_presets.voice_answer.stt]` holds it.
**Notes / rollback:** no stored key changed (ADR-010): older builds still read and write the same `[ai_presets]` entries;
the legacy Phrase Check `model` / Voice Answer `speech_provider`+`local_model` stay hidden and translated on read (ADR-024).
`omniaModelSource` gained `source()` (a blank pair under Remote is not Omnia's default). A category settings tab (`settings_section`) does not
draw a Model section yet: none of them declares AI needs.

---

## 2026-12-05 — The Assistant reads the learner's collection; one behaviour for every model (ADR-058, amends ADR-047)

**What:** With "Use my collection" on (the old "Use my setup" switch, key `share_setup` kept), a
question is answered with read-only, size-bounded facts from the learner's own collection: the
decks and note types it names (fuzzy, accents folded) or the selected deck, today's due counts,
cards by state, the options preset's basics (limits, steps, FSRS, desired retention), a note
type's fields and templates (which ask `{{type:}}`), the card under review, and which switched-on
features act there and how. Features say how through a new pure seam method,
`FeaturePlugin.describe_target(repo, FeatureTarget)`: Auto Flip its per-deck row, Typing Accuracy
the typing templates, Memory Stages its roles, Voice Answer its note-type entry (the base class
reads any `note_type_map` generically), the Sample Library the sample a note type came from and
its sample features. The grading order comes from `PluginManager.grader_order()`. Card field
contents only with the new "Include card contents" switch (`include_cards`, default off) AND a
question about a card's contents; pictures and sounds become words, never files. The facts are a
`<collection>` data block, cited `[C]`, drawn as a chip that opens them in the reader with a
Browse button per deck; "What is sent" shows exactly the facts the last question was sent with.
Every name and card text is JSON-quoted and withheld when `InjectionDetector` flags it. The
local/cloud split is gone: one `ContextBudget` and the same rules (general-Anki `[ANKI]`
paragraphs included) for every model; `ModelPick.local` only drives the pane's "starting the
local model" line.
**Why:** Learners ask about their own decks ("my Longman Picture deck with Typing Accuracy and
Overdue Guard on — what happens?") and the Assistant could only answer from the guides; and a
local model was barred from general Anki knowledge, so the same question got a different kind
of answer depending on where the model ran.
**Files:** `core/assistant/collection/` (new: `collection_view`, `anki_view`, `name_resolver`,
`applicability`, `snapshot`, `snapshot_builder`, `collection_context`), `core/anki_compat.py`
(deck tree, presets, card states, note type rows, `query_collection_and_wait`, `open_browser`),
`core/plugin.py` (`FeatureTarget`, `describe_target`), `core/assistant/{service,reply,settings}.py`,
`core/assistant/prompting/{budget,prompt_builder,reply_parser}.py`,
`core/assistant/guard/{scope_guard,answer_audit}.py`, `gui/assistant/{session,page,answer_view}.py`
+ `web/`, `plugins/{auto_flip,typed_accuracy,word_mastery,sample_library}`,
`scripts/assistant_eval.py` (`--collection`: a synthetic throwaway collection),
`tests/core/assistant/guard/eval_set.json` (156 items), `docs/guidance/assistant/` (EN + VI).
**How to verify:** `pytest tests/core/assistant tests/gui/assistant tests/plugins -q`;
`python scripts/assistant_eval.py` (guard gates, exit 0); with Anki's own interpreter
`scripts/assistant_eval.py --collection [--json]` prints the facts each question is sent, from a
synthetic collection built in a temporary folder.
**Notes / rollback:** Reads go through `QueryOp` on the collection thread from the answer's
worker (15 s timeout; a failure costs the facts, not the answer). Smart Notes, Phrase Check and
other plugins without a `describe_target` are listed by id only. Also fixes two tests broken by
the #242/#243 merge race (`test_language_switch_panes`: moved `GuideCatalog`, shared sender).
Rollback: revert the PR; `[assistant] include_cards` is then an unknown key, kept (ADR-010).

---

## 2026-12-05 — One model-choice control: `model_source`, `builtin::`/`remote::` labels, Pronunciation check, STT playground (ADR-057)

**What:** A `model_source` schema kind and `omniaModelSource` page control (Builtin / Remote → explicit model, optional "Omnia's
default"), `ProviderLabels` (`builtin::`/`remote::`), `ModelSources`; AI settings defaults (Text, Image, Sound, Speech
recognition) converted; an endpoint can be the speech default (`[stt].endpoint_model`). Speech recognition playground (record or
file, word confidence, Compare with). Voice Answer's Pronunciation check (replay, word confidence, alignment to the expected
answer, Hear it, re-check with an explicit model, "is it me or the model?"). `STTProvider.transcribe_detailed()` with word data.
**Why:** One way to pick a model everywhere; tell mispronunciation from a weak model.
**Files:** `core/providers/views/{provider_labels,model_sources}.py`, `core/providers/stt/**`, `core/pronunciation/**`,
`gui/web/model-source.js`, `gui/settings/controls/model_choices.py`, `gui/ai_settings/**`, `plugins/voice_answer/**`
(`domain/recheck_choice.py`). PRs #240, #244.
**How to verify:** `pytest tests/core/providers tests/core/pronunciation tests/gui/ai_settings tests/plugins/voice_answer -q`.
**Notes / rollback:** additive keys only (`voice_answer.recheck_provider`, `[stt].endpoint_model`); stored provider ids unchanged.

---

## 2026-12-05 — The Omnia Assistant: a guarded, cited helper beside Sync, with voice questions (ADR-047, ADR-048, ADR-050)

**What:** A pane of the whole add-on (`omnia:assistant`), opened from a button on the sidebar's
Omnia row next to Sync; not a plugin (no card, no switch, no sidebar item). It answers questions
about Omnia and Anki from the bundled guides and the samples' study guides, streams the answer,
cites every paragraph (`[S1]` a guide section, `[F]` the registry's facts sheet) with chips that
open the cited section on its tab in an in-pane reader, and refuses anything else. Three guard
layers: a local pre-filter (redaction, EN/VI injection patterns on normalised text, off-task
requests, `ScopeGuard` from coverage, BM25 score and an Omnia/Anki lexicon), a strict system
prompt with a per-session canary, and an audit after the stream (canary → withdrawn, sentinels,
invented markers stripped, uncited or unsupported paragraphs dropped by `SupportCheck`,
`[ANKI]` general knowledge only on a cloud model, links only to Anki's manual). The model comes
from `AssistantModelChooser`: the stored Per feature choice → a running managed omnia-llm →
Omnia's default text provider → a "Set up a model" state; omnia-llm stopped by the learner is a
"press Restart" state, never woken. The composer has a microphone (STT only; the Assistant never
speaks) that writes one spoken question into the box.
Seams this rides on, landed earlier and logged here as the plan asked: streaming as a new
provider method (`LLMProvider.stream_text`, SSE in `OpenAICompatibleProvider`, usage recorded
once; #224) and non-plugin AI consumers with a Per feature preset (`OMNIA_AI_CONSUMERS`,
`PluginManager.provider_view`, `grader_order`; #226). This PR adds the `stt` need to the
`assistant` consumer and a one-time retry without `stream_options` for a strict server.
**Why:** Learners asked how features combine; the answers were spread over ~40 guides. A general
chatbot would answer anything and invent Anki facts; this one answers only from Omnia's own
guides, says where, and says when they don't cover it.
**Files:** `core/guides/` (catalog moved from `gui/guides`, `GuideSections`), `core/assistant/`
(`knowledge/`, `retrieval/`, `guard/`, `prompting/`, `knowledge_base.py`, `model_chooser.py`,
`service.py`, `reply.py`, `settings.py`), `core/speech_input/` (Voice Answer's endpointing and
turn listener moved down, plus `SpokenTurn`), `gui/assistant/` (page, session, worker, view,
reader, mic, html + `web/`), `gui/web/bridge.js` + `assets.with_sender` (one bridge sender for
every page), `gui/guides/web/guide_tabs.{js,css}` (`OmniaGuideTabs`),
`gui/settings/page/entries.py` (`ASSISTANT`), `gui/settings/dialog.py` (window-lived
`AssistantSession`), `plugins/sample_library/services/guide_shelf.py` (the
`"sample_library.guides"` capability), `scripts/assistant_eval.py`,
`tests/core/assistant/guard/eval_set.json`, `docs/guidance/assistant/` (EN + VI).
**How to verify:** `pytest tests/core/assistant tests/core/guides tests/core/speech_input
tests/gui/assistant -q`; `python scripts/assistant_eval.py` (guard gates on the 121-item set; exit
0); against a local model `python scripts/assistant_eval.py --base-url <omnia-llm /v1>
--api-key-env VAR --model <id>`. By hand: Tools → Omnia → the speech bubble beside Sync; ask
"What happens if I use Memory Stages together with Auto Flip?", press a source chip, press Esc
while it streams, switch EN | VI mid-thread (the thread stays).
**Notes / rollback:** New persisted names (ADR-010): `[assistant].share_setup` (features.toml,
synced), `[ai_presets].assistant.text` / `.stt`, the capability `sample_library.guides`; the pane
id `omnia:assistant` is profile-local. The guard thresholds and the evidence behind them are in
`ScopeGuard`'s docstring; coverage barely separates in-scope from out-of-scope on these guides,
so the lexicon and the BM25 score carry the decision. Voice Answer keeps its own controller over
the moved listening modules (it also waits for the card's audio and holds Auto Flip); moving it
onto `SpokenTurn` is a follow-up. Rollback: remove `ASSISTANT` from `OMNIA_PANES` (the pane and
its button go; nothing else reads the Assistant).

---

## 2026-12-05 — Speech diagnostics: word-level transcription, a speech playground, Voice Answer's Pronunciation check

**What:** A new additive STT method, `STTProvider.transcribe_detailed` (ADR-016: a new method,
not a new keyword), returns the transcript word by word with timing and probability; the local
faster-whisper server answers the OpenAI way (`response_format=verbose_json` +
`timestamp_granularities[]=word`) with `words`/`segments`/`duration`/`model` (additive keys; the
old reply is unchanged); any OpenAI-compatible endpoint is asked the same, a 400 falls back to the
plain reply (words, no timing). Every model choice goes through ONE reusable two-source control,
`gui/web/model-source.js` fed by `core/providers/views.ModelSources`: **Builtin** (a model Omnia
runs on this computer, its offered sizes) or **Remote** (cloud providers and the user's own
endpoints, `hub.endpoints()`; `hub.stt(provider="custom:<label>")` builds an OpenAI-compatible
engine from the endpoint's address/key). Providers are shown `builtin::<name>` / `remote::<name>`
by one formatter, `ProviderLabels(registry).label(name)` (+ `.locality()`, `.ordered()`), from the
new class metadata `ProviderBase.locality` (`builtin` on faster-whisper, piper, kokoro, viettts);
display only, stored ids unchanged. The pure
`core/pronunciation` package (tokens, a weighted word alignment, confidence bands, the "is it me or
the model?" judge, worded page rows, the temp-file `TakeFile`) serves two views: a **Test
playground** on AI settings → Speech recognition (record with Anki's recorder or pick a file,
words tinted by confidence with markings and tooltips, compare with another local size side by
side), and Voice Answer's **Pronunciation check** on the answer side (replay the take, the take
heard word by word, the expected answer aligned against it, re-check with a bigger model, 🔊 hear
a word or the answer via TTS, and the probe that has TTS read the expected answer to the same
model). New setting `voice_answer.recheck_model` ("" = the next size up; ADR-010 additive).
**Why:** A learner answering by voice could not tell whether a word transcribed wrong was his
pronunciation or the model (`small.en`) being too weak, nor hear his own take or the correct
pronunciation.
**Files:** `core/providers/stt/{base,faster_whisper,openai_compatible}.py`,
`core/runtime/speech/server/speech_server.py`, `core/pronunciation/**`,
`core/providers/views/{provider_labels,model_sources}.py`, `core/providers/hub.py`,
`gui/web/speech-words.{js,css}` (shared word drawing), `gui/web/model-source.{js,css}` (the
two-source control), `gui/ai_settings/controllers/speech_test.py`,
`gui/ai_settings/web/02-speech-test.js`, `plugins/voice_answer/services/pronunciation.py`,
`plugins/voice_answer/ui/pronunciation_view.py`, `gui/voice_answer/web/pronunciation.{js,css}`,
guides `voice-answer` and `ai-settings` (EN + VI).
**How to verify:** `pytest tests/core/pronunciation tests/core/providers/stt
tests/core/runtime/speech tests/gui/ai_settings tests/plugins/voice_answer -q`. By hand: AI settings
→ Speech recognition → Record → Transcribe → Compare with; answer a card by voice → 🗣 Pronunciation
check on the back.
**Notes / rollback:** Diagnostic only: grading still calls `transcribe` with no prompt or hotwords,
and nothing in the check reaches a result or the ease pipeline (a test pins the grade). The take is
the learner's voice: it lives in the temp folder only, deleted on the next question, review end,
disable or profile close. Cloud providers give no word probabilities (words show untinted).
Follow-up: apply `ProviderLabels` and the two-source control to every other provider picker
(Text, Image, Sound, Speech recognition, Per feature, Smart Notes). Rollback: revert the PR;
`recheck_model` is then an unknown key older builds ignore.

---

## 2026-12-05 — Samples: one sidebar item with the open sample nested, and a central Features pane

**What:** The Samples & study section of the settings sidebar lists ONE item, **Samples**, whose
pane (`samples:library`) lists every sample with its status and the button its status points at;
the sample opened from it (or from search, a guide link, "Open in its pane") is nested under
Samples, marked while open, kept while other panes are open, and carried through the EN | VI
redraw (`set-language` sends `sample`; `build_settings_html(open_sample=)`). A labelled
**Features** pill at the right end of the section heading opens `samples:features`: every sample
feature (ADR-040) as a tab with its shared settings, then the note types it is added to with their
own settings; **Add a note type…** there offers only the note types of samples the library
installed (`SampleLibrary.installed_note_types`). It saves with the same `save-sample-feature` /
`undo-sample-feature` ops as a sample's pane. A sample's pane now lists the features on its
installed note type — declared ones plus any added from the Features pane
(`FeatureDeclarations.features_on`). Search finds Samples, every sample (hidden ones included), the
Features pane and each feature's tab.
**Why:** The sidebar grew one item per sample and would keep growing with the library; the sample
features had no single place to be added to another installed sample's note type.
**Files:** `gui/settings/page/{entries,sidebar,panes,search}.py`, `gui/settings/html.py`,
`gui/settings/dialog.py`, `gui/settings/web/{01-page,04-map,06-search,06-samples,06-sample-features,07-panel}.js`,
`settings.css`, `gui/sample_library/{features_pane,feature_settings,pane}.py`,
`plugins/sample_library/{services/library,features/declarations}.py`, sample-library and
thread-view guides (EN + VI), the sidebar column of every guide picture.
**How to verify:** `pytest tests/gui/settings tests/gui/sample_library tests/plugins/sample_library -q`;
in Anki: Tools → Omnia → Samples → open a sample (it nests under Samples) → Features → add an
installed sample's note type → its sample pane lists the feature.
**Notes / rollback:** No stored key added or renamed: "feature F on note type N" was already
`[F].note_types[N]`; the Features pane writes that entry and the sample pane now reads it too.
`04-map.js` now reports a note type removed after being added in the same session (Python forgets
only stored entries), so an add-then-remove within one session no longer leaves the entry stored.

---

## 2026-12-05 — Everything opens inside the Omnia window: embedded panes, sample panes, web Memory Stages / Note Maintenance (ADR-053)

**What:** The settings window is responsive and nothing in it opens another window. AI settings, Sync,
Cultivation and Smart Notes are drawn in a same-origin frame of their pane (`gui/settings/embedded`,
the `embed` op relay); guides read as tabs inside their pane with one EN | VI switch; each sample is
its own sidebar item under Samples & study with a pane (status + Install/Update/Install tools, its
note-type features with Undo, its guide as tabs); Memory Stages and Note Maintenance moved from Qt
dialogs to web pages in their panes with an explicit Save bar. The ↗ window markers and the
window plumbing (`WindowAction`, `CATEGORY_ACTIONS`, `data-action`) are gone; the Sample Library
dialog, its Qt features panel, the Qt note-type map editor, `config_form` and `field_combos` were
removed with their last users.
**Why:** One window and one sidebar (maintainer decisions 8–15): the learner never hunts for a
second window, and the layout fits any window size.
**Files:** `src/omnia/gui/settings/**` (shell, `embedded/`, `page/entries.py`, dialog panes),
`src/omnia/gui/sync/**`, `gui/cultivation/**`, `gui/smart_notes/**`, `gui/samples/**` (sample panes),
`gui/word_mastery/**`, `gui/note_maintenance/**`, guides EN + VI and their pictures. PRs #207, #211,
#213, #215, #217, #219, #222, #232, #235.
**How to verify:** `pytest tests/gui -q` (incl. `TestNoPaneOpensAWindow`, the embedded frame tests,
the page-script tests in node); the isolated real-Qt smoke `tests/smoke/run_smoke.py` on a throwaway
collection. By hand: Tools → Omnia, open every sidebar item at 760 px and full width.
**Notes / rollback:** No stored key changed (ADR-010); save rules of Memory Stages / Note
Maintenance were ported test for test so untouched values are written back as stored. Open review
notes were collected into a follow-up fix PR. `recommended` is still parsed from sample manifests
but nothing reads it (the guide's Grading section holds those facts).

---

## 2026-12-05 — omnia-llm as Omnia's managed local model runtime (ADR-049)

**What:** AI settings → Native runtimes gets an **omnia-llm (local)** row. **Install** (no question
asked, off the Qt thread, cancellable) builds the venv (standalone Python when none fits),
pip-installs omnia-llm **v0.3.0** pinned by URL + SHA-256, runs `capabilities`, `init --mode cpu`
with the recommended model, lets omnia-llm fetch its pinned llama.cpp build and model into
`<venv>/home`, hands it a key Omnia generates on stdin (`token adopt --stdin`), serves it at once
(`serve --mode --exit-with-stdin`, loopback, a port fixed per machine) and registers it as the
endpoint `custom:omnia-llm (local)` with `runtime = "omnia_llm"` and the key in the secrets store.
The row then shows the address and key with Copy, Restart/Stop, New key, Show log (key masked)
and Uninstall, its buttons from the pure `OmniaLlmSetup` state machine. An endpoint card's GPU row
gains Mode (CPU | GPU) and the recommended models per mode from `/capabilities` (switchable only
on the managed endpoint). `RuntimeWakingLLMProvider` wakes the gateway before each call to that
endpoint. The `3rdparty/omnia-llm` submodule moves to the v0.3.0 tag, the release that brought
Windows support, `capabilities`/`/capabilities` and the managed mode (`init`, `engines fetch`,
`models fetch`, `token adopt --stdin`, `serve --mode --exit-with-stdin`).
**Why:** A local model lets the AI features (and the coming Assistant) work without a cloud key, on
macOS, Windows and Ubuntu, with nothing compiled in the add-on.
**Files:** `src/omnia/core/runtime/omnia_llm/**` (spec, settings, capabilities, setup_state,
endpoint_link, service, `tools/` cli/installer/leftover_engine/ports), `src/omnia/core/runtime/wakers.py`,
`src/omnia/core/providers/endpoints/waking.py`, `hub.py` (wrap), `server_control.py`
(`capabilities()`), `core/config/models.py` (`CustomEndpointLLMSettings.runtime`), `repository.py`
(`omnia_llm` → `machine.toml`), `native_runtime.py` (`run_tool` cancel + home, placeholder check,
`ensure_running(port=)`, cancel-aware Python download), `src/omnia/__init__.py` (profile-open hook),
`gui/ai_settings/controllers/omnia_llm.py`, `gui/ai_settings/web/04-omnia-llm.js`, guides
`docs/guidance/ai-settings/README(.vi).md`, `docs/guidance/local-server/README.md`.
**How to verify:** `pytest tests/core/runtime tests/core/providers/endpoints tests/gui/ai_settings -q`.
By hand: Native runtimes → omnia-llm (local) → Install → Running; Text → Run test with the
endpoint; Stop → Run test says "press Restart"; Restart; Uninstall.
**Notes / rollback:** Lifecycle (ADR-049): only the learner's Stop writes `desired = stopped`;
`status()` never touches the process; `desired = running` + no gateway → the first request or the
profile opening starts it; quitting Anki changes nothing. New persisted names (ADR-010):
`machine.toml [omnia_llm]` (`port`, `mode`, `model`, `desired`), `[llm.custom.<label>].runtime`,
the runtime name `omnia_llm`, the endpoint label "omnia-llm (local)", the token name `omnia`. A
leftover engine a killed gateway left (macOS/Linux) is stopped only when its command line is this
home's binary, else `init` gives the engine a new port. `native_runtime.py` is still ~1350 lines;
the `process_runner.py` split stays deferred. G7 hands-on: macOS done in the PR; Windows and
Ubuntu are the main session's. Rollback = revert the PR (the endpoint, if registered, stays an
ordinary endpoint the learner can remove).

---

## 2026-12-05 — Sync: a "Set up Tailscale" row in the Sync pane

**What:** The Sync pane's *This computer* card gains a Tailscale row with one line of state and one
action: **not installed** → *Install Tailscale* (Windows: the official `tailscale-setup-<ver>.exe`;
macOS: the standalone `Tailscale-<ver>-macos.pkg`; Linux: opens the official install page, since
there is no installer file), **installed, not connected** → *Open Tailscale* plus the sign-in hint
(same account on both), **connected** → "your ID works from any network". Every state but
connected says it is not needed on the same network; *Check again* re-detects. When a detection
finds a different best address while sharing is on (Tailscale connected after the ID was built),
the ID is rebuilt from the addresses that detection found and the card says why.
**Why:** Sync dials the other computer directly, so two computers on different networks need a mesh
network; learners hit "did not answer in time" and had to read networking docs to get past it.
**Files:** `src/omnia/core/sync/tailscale/` (new: `detector.py` — `TailscaleDetector`/`TailscaleStatus`
from file checks + the existing `reachability` probe, no subprocess; `installer.py` —
`TailscaleInstaller` resolves `pkgs.tailscale.com/stable/?mode=json`, the `.sha256` beside the file
and its `HEAD` Content-Length into a `RemoteAsset`, downloaded via `PinnedDownloader`),
`src/omnia/gui/sync/tailscale/` (new: `row.py` pure HTML, `helper.py` glue: background detection,
download under the progress dialog, `open_local_path`/`open_external_url`), `gui/sync/page.py`
(ops `mesh-check`/`mesh-install`/`mesh-open`, `shown()` re-detects, ID refresh), `gui/sync/html.py`,
`web/sync.js|css`, `docs/guidance/sync/README.md` + `README.vi.md`; tests under
`tests/core/sync/tailscale/` and `tests/gui/sync/tailscale/`.
**How to verify:** `pytest tests/core/sync/tailscale tests/gui/sync -q`. By hand on a spare profile:
Tools → Omnia → Sync; the row reads the state; on a machine without Tailscale, *Install Tailscale*
downloads (progress dialog) and opens the OS installer.
**Notes / rollback:** No config keys, no change to the sync protocol or the ID format. The pin is the
digest Tailscale publishes beside each file (fetched over HTTPS from the same origin), not one kept in
this repo — a checked-in pin would go stale every Tailscale release; a file that does not match it is
deleted, never opened. The installer is opened, never run silently: UAC / the macOS installer and its
system-extension + VPN prompts are the user's. DOM hooks are named `mesh-*` so the pairing page itself
still never names the transport (`test_the_page_never_mentions_the_transport`). "Connected through
Tailscale" is only said when a mesh-range address AND Tailscale on disk agree (`through_tailscale`):
the range is shared address space a phone tether can hand out, so an address alone gets a neutral
"may already be reachable" line that keeps the install step. A copy of the installer already in the
temp folder is re-hashed before reuse (the downloader's own reuse is by size). A detection that
moves the ID, and the row's first answer, redraw the pane; every other row update is pushed in
place (`window.omniaSyncMesh`, via `FrameHost.eval_js`), so a reopened pane keeps a typed but
unchecked peer ID and code, and a pressed *Check again* always gets its button back.
`AnkiProgressFeedback` moved to `core/network/progress_feedback.py` (shared with piper/kokoro).
Rollback: revert the PR.

---

## 2026-12-05 — Native runtimes: admin tools, Stop, {home}/{mode} and a server log

**What:** `NativeRuntimeManager` gains `run_tool(spec, argv, *, stdin, on_line)` (an admin command
of any installed runtime, output streamed line by line, secrets on stdin only), `stop(spec)` (ends
the tracked server, keeps the venv; `uninstall` now goes through it), the `{home}` placeholder
(`<venv>/home`, every template) and per-launch `extra` placeholders on `ensure_running` (e.g.
`{mode}`), and `NativeRuntimeSpec.log_name`: the server's output goes to `<venv>/logs/<log_name>`,
the previous run kept as `.1`, read back by `RuntimeLog.tail(secrets=...)` with keys masked.
**Why:** omnia-llm (the Assistant's local model runtime, ADR-049) is a server runtime that needs
`init` / `engines fetch` / `token adopt` run in its venv, a Stop that is not Uninstall, a mode on
its serve command, and a "Show log" that never shows its key.
**Files:** `src/omnia/core/runtime/native_runtime.py`, `src/omnia/core/runtime/runtime_log.py` (new),
`tests/core/runtime/test_native_runtime_tools.py` (new), `tests/core/runtime/test_runtime_log.py`
(new), `tests/core/runtime/test_native_runtime.py` (fake runner).
**How to verify:** `pytest tests/core/runtime -q` (the streaming and log-redirect cases run real
child processes of `sys.executable`).
**Notes / rollback:** Additive: specs without `log_name` still discard server output, and
`ProcessRunner.popen` is only called with `log=` for a spec that has one. `run_tool` does not hold
the install lock, so an uninstall during a long tool run is the caller's to prevent.

---

## 2026-12-05 — Native runtimes bootstrap a pinned standalone Python (ADR-051)

**What:** When no host interpreter fits a runtime's bounds, the Install click downloads a pinned
`python-build-standalone` "install_only" archive (CPython 3.12.16, release 20261201; macOS
arm64/x86_64, Windows x86_64, Linux x86_64/aarch64), checked by size and SHA-256 through
`PinnedDownloader`, unpacks it safely into `user_files/native_envs/_python/3.12.16/`, and builds
the venv from it. `NativeRuntimeManager.bootstrap_python(spec, feedback)` is the one entry point.
**Why:** A Windows PC with no Python (and a Mac with only the system 3.9) could not install any
native runtime; the Omnia Assistant's local model runtime needs this to install semi-automatically.
**Files:** `src/omnia/core/runtime/standalone_python.py` (new), `src/omnia/core/runtime/native_runtime.py`,
`tests/core/runtime/test_standalone_python.py` (new).
**How to verify:** `pytest tests/core/runtime -q`. By hand: on a machine without Python, AI settings
→ Native runtimes → install any runtime; the progress line shows "Downloading Python 3.12.16".
**Notes / rollback:** Only `default_manager()` gets the fallback; a manager built in a test never
reaches the network. A host interpreter always wins. Unpacking refuses absolute paths, `..`,
devices/FIFOs and links leaving the folder, then applies tarfile's `data` filter where present.
Uninstalling a runtime keeps `_python` (shared by every runtime). Bumping the pin means replacing
the release, version and the five size/digest rows together (source: the release's SHA256SUMS).

---

## 2026-12-05 — Cultivation drops the DSA track

**What:** Cultivation measures one thing now, your English vocabulary level (CEFR, named as
cultivation realms). The DSA track is gone: the dsa-journey feed reader and Elo replay
(`domain/dsa.py`), `DsaTuning`, the `dsa_feed_path` setting, the Codeforces-tier ladder, the DSA
card, tab and "what raises it" box on the page, the page's 4-second feed `poll` op, and the DSA
parts of the guide (EN/VI), the AnkiWeb text and `config/features.example.toml`.
**Why:** The maintainer decided DSA practice has nothing to do with what the add-on is for.
**Files:** `plugins/cultivation/` (`__init__.py`, `config.py`, `domain/`, `services/`),
`gui/cultivation/` (`page.py`, `html.py`, `web/*`), `docs/guidance/cultivation/README*.md`,
`docs/ankiweb.md`, `docs/guidance/README.md`, `config/features.example.toml`,
`tests/plugins/cultivation/test_config.py` (new), `tests/smoke/run_smoke.py`; removed
`domain/dsa.py`, `tests/plugins/cultivation/domain/test_dsa.py` and
`tests/gui/cultivation/test_tables.py` (it covered only the two DSA tables).
**How to verify:** `pytest tests/plugins/cultivation tests/gui/cultivation -q`;
`test_config.py` pins that an old `[cultivation]` section with `dsa_feed_path` and
`[cultivation.dsa]` still loads and that both keys survive a save.
**Notes / rollback:** Stored data is left untouched on purpose (ADR-010): the synced
`[cultivation]` keys pass through as extras, the `dsa` rows in `user_files/cultivation/state.db`
stay (nothing reads them; "Start over" still clears every recorded day, as it always did), and the feed file
dsa-journey writes outside Anki is never touched. Rollback = revert the PR; the old keys are
still there for it to read.

---

## 2026-12-04 — Voice answers every card type: a voice input seam, and hands-free review

**What:** A new core seam, `ctx.voice` (`core/reviewer/voice_input/`), joins a voice to whatever
draws a card's question. The owner declares what answers it (a choice with its options, an order
of lines, a number, words), from Python (`expect`) or from the page (`pycmd` op
`voice_input:expect`); Voice Answer publishes what was said; the seam reads it against the
declaration with pure EN/VI readers (spoken numbers, positions, option picks, orders) and posts
an `omnia-voice` DOM event the page applies exactly as a tap or key. Memory Stages' answer panel
(choice, typing box), the Learning Quiz template (choice, typed value, order; 1.2.0) and
Interview Speaking's Order card (1.4.0, beats lettered A, B, C) consume it; a `{{type:}}` box
gets a spoken number written the way the card writes it. With Voice Answer and Auto Flip both in
Auto mode, review runs by speaking only.
**Why:** The maintainer wants hands-free review on every card type, not only speaking cards.
**Files:** `core/reviewer/voice_input/` (seam + readers), `core/manager.py`, `core/plugin.py`
(`PluginContext.voice`), `core/registry.py` (reserved `voice_input`),
`plugins/voice_answer/services/controller.py` + `hands_free.py` (publish, ask again),
`plugins/voice_answer/domain/spoken_typing.py`, `plugins/word_mastery/domain/overlay/builder.py` +
`__init__.py` + `gui/word_mastery/web/overlay.js`, `samples/learning-quiz/`,
`samples/interview-speaking/`, the Voice Answer guide's *Hands-free review* (EN/VI).
**How to verify:** `pytest tests/core/reviewer/voice_input tests/plugins/voice_answer
tests/gui/word_mastery tests/plugins/sample_library -q`; the end-to-end combo is
`tests/plugins/voice_answer/test_hands_free_review.py`.
**Notes / rollback:** The decision record (ADR draft) is in the PR body. A template that declares
nothing is unaffected; the event's keys are append-only. Turning Voice Answer off removes every
publisher; the seam itself is inert without one.

---

## 2026-12-04 — Voice Answer: hands-free Auto mode (listens on its own, ends after a pause)

**What:** Voice Answer's new **Mode → Auto (hands-free)** answers a card like a voice chat: on a
question (of a note type in Auto mode) it waits for the card's own audio, opens the microphone,
and ends the turn after a pause as long as the end-of-speech silence (default 1.2 s), or at the
maximum (60 s); nothing said within the start timeout (6 s) is an empty answer ("No answer",
graded Again under coverage grading). The 🎤 in the bottom bar shows waiting, listening,
recording, transcribing and "No answer". The shortcut stops early, Esc cancels, a press in the
card takes over, and Auto Flip's question timer is held meanwhile.
**Why:** The maintainer wants hands-free review; pressing a key twice per card was the last manual
step of a spoken answer.
**Files:** `plugins/voice_answer/domain/listening/` (pure energy VAD: `FrameLevels`,
`TurnDetector`, `Endpointing`), `services/hands_free.py` (`HandsFreeController`),
`services/turn_listener.py` (VAD on its own thread), `integration/audio_gate.py`,
`core/audio/live_input.py` + `pcm_format.py` (Qt live input), `core/reviewer/media_watch.py` +
`web/media_watch.js` (the HTML5 watcher moved from Auto Flip, shared), `config.py` (new keys:
`mode`, `start_timeout_seconds`, `end_silence_seconds`, `max_duration_seconds`, `sensitivity`,
per-note-type `mode`), `gui/settings/config_panel.py` + `05-form.js` (`requires="mode=auto"`),
`core/reviewer/bottom_bar/web/bar.css` (listening look), the Voice Answer guide (EN/VI).
**How to verify:** `pytest tests/plugins/voice_answer tests/core/reviewer/test_media_watch.py
tests/gui/settings -q`; in Anki, set Voice Answer's Mode to Auto, review a card with audio: the
🎤 says Waiting… until it ends, Listening…, Recording… when you speak, then the result.
**Notes / rollback:** The decision record (ADR-045 draft) is in the PR body. Manual stays the
default; turning Mode back to Manual restores the old behaviour, and an older build ignores the
new keys. Auto mode opens the microphone twice (Anki's recorder records, Qt's input is measured).

---

## 2026-12-04 — Omnia's other windows on the shared design tokens, with Save bars where values go together

**What:** Smart Notes, the AI **Settings** window, Sync (its panel and its picker) and Cultivation
are drawn on `gui/web/tokens.css` (`with_tokens`), like the settings page (UI_DESIGN UI-6): each
page's own palette is gone, controls are flat with one accent, labels are no longer uppercase, tabs
are underlined tab bars, nothing lifts on hover. Smart Notes and Settings open with the window's
icon tile in its sidebar hue; Cultivation's status cards wear its hue. **Smart Notes** leads with
the models its fields use (`SmartNotesContext.models_in_use()`, baked into its catalog as
`in_use`: Smart Notes' own Per feature choice, else Omnia's default), reads its scope as one
sentence ("Fill [note type] notes from their [field] field, in [decks]"), and its footer is a
Save bar that says *Unsaved changes* while something waits (`web/12-window.js`), with Ctrl/⌘+S.
In **Settings**, Omnia's default provider and model are picked as a draft and saved together from
a Save bar (Revert / Save, Ctrl/⌘+S) instead of each being written as it was picked.
**Why:** Four windows still had their own palettes and gradients, so the add-on read as several
products; and a default provider was written the moment it was picked, before its model, so the
pair passed through a half-made state.
**Files:** `gui/smart_notes/{html.py,dialogs/context.py,web/page.css,web/page.html,web/05-handlers.js,web/06-graph.js,web/12-window.js}`,
`gui/ai_settings/{html.py,web/page.css,web/page.html,web/02-account.js}`,
`gui/sync/{html.py,web/sync.css}`, `gui/sync/offer/{html.py,web/offer.css}`,
`gui/cultivation/{html.py,web/*}`; guides (Smart Notes, Settings) EN + VI and four retaken
pictures; `docs/guide.md` §2.2; tests `tests/gui/test_assets.py`,
`tests/gui/ai_settings/test_default_save_bar.py`, `tests/gui/smart_notes/test_window_chrome.py`,
`tests/gui/smart_notes/test_models_in_use.py`.
**How to verify:** `pytest tests/gui -q`. In Anki: open Smart Notes (models at the top, the
sentence, *Unsaved changes* after an edit), Settings → Text (pick a provider: the Save bar).
**Notes / rollback:** No stored key changed; `set_default_model` is called as before, once per
saved pair. Smart Notes' Save is unchanged (always enabled); the bar only says whether something
waits.

---

## 2026-12-04 — Settings: a live preview per feature, status lines on the plugins, UI hints

**What:** A feature's settings now open with a **live preview** of what they do, drawn the way the
feature looks in Anki and redrawn as they change (UI_DESIGN UI-5): Auto Flip's timeline and
countdown ring, Overdue Guard's grade path for an example card, and on the Grading settings
window Grading Status' label on a card and Display Interval's label on Anki's answer bar in both
themes with a contrast check. Each preview is `gui/<feature>/web/preview.{css,js}`, listed in
`gui/settings/previews.Previews` and drawn above the form by the shared form piece
`web/05-preview.js` (on a pane and on a window's tab alike). A preview that needs its feature's
rules asks the new `preview` op, answered by the new optional, pure
`FeaturePlugin.settings_preview(values, example)` (Overdue Guard: `plugins/overdue_guard/preview.GradePath`
over the real `OverdueRule`; Grading Status: the real `GradingReport`; Display Interval: the
reviewer's `interval_label`). The overview's status lines moved onto the plugins
(`FeaturePlugin.status_summary(values, describe_shortcut=)`); `page/status_lines.StatusLines`
only asks them safely. `ConfigField` gained UI hints read from `Field(...)` extras: `unit`
(drawn inside a stepper or beside a slider), `format` (`percent`, `multiplier`), `choice_help`
(a choice drawn as cards) and `off_label` (a number whose 0 means "never" becomes a switch with
the number beside it). A number with an open end is a stepper (− / +, arrows, Shift ×10, range).
A row's help is one sentence, the rest behind **Show more**. The Grading window's tabs wear
their section's hue (`FEATURE_STYLES` gained `grading_status`: sky, `display_interval`: coral),
and the category gradient leftovers (`--cat-from/--cat-to`, `CategoryStyle.accent_*`) are gone.
Closing a settings window by its title bar or Esc now saves a change still waiting first
(`WebDialog(save_before_close=…)`, `close_now`).
**Why:** Every pane looked the same; nothing showed what a setting does (a delay was a bare
number box, a colour a chip with no idea how it reads in the dark). The design makes the preview
the one bold thing on a pane and the rows quiet. The status lines were a gui-side table keyed by
plugin id that drifted from the models it read. A change made in the half second before closing
by the title bar was lost.
**Files:** `core/plugin.py` (`ConfigField.unit/format/choice_help/off_label`, `NUMBER_FORMATS`,
`FeaturePlugin.status_summary/settings_preview`), `core/config/schema.py`;
`gui/settings/{previews,html,dialog,config_panel,categories}.py`,
`gui/settings/page/status_lines.py`, `gui/settings/category_window/{html,dialog,sections}.py`,
`gui/settings/web/{03-controls,05-form,05-apply,05-preview,07-panel}.js`, `settings.css`,
`category_window/web/{09-window.js,window.css,window.html}`, `gui/web_dialog.py`;
`gui/{auto_flip,grading_status,display_interval,overdue_guard}/web/preview.{css,js}`;
`plugins/{auto_flip,overdue_guard}/config.py` (labels, units, sections, choice help, off label),
`plugins/overdue_guard/{preview,logic}.py`, `plugins/display_interval/logic.py`, the six plugins
with a status line, `plugins/{voice_answer,audio_speed,phrase_check}/config.py` (hints); guides
EN + VI (Auto Flip, Overdue Guard, Display Interval, Grading Status), `docs/guide.md` §2.2, the
AnkiVocabulary sample guide; tests under `tests/gui/settings/`, `tests/plugins/*/`,
`tests/core/test_schema_deriver.py`, `tests/gui/test_web_dialog_close.py`.
**How to verify:** `pytest tests/gui/settings tests/plugins tests/core/test_schema_deriver.py
tests/gui/test_web_dialog_close.py -q`. In Anki: Tools → Omnia → Auto Flip (change a delay: the
timeline follows), Overdue Guard (pick an example card), Grading → Settings (both tabs).
**Notes / rollback:** No stored key changed (ADR-010): the hints are presentation, `off_label`
stores 0 as before, and Auto Flip's and Overdue Guard's new labels are titles only. The ADR for
the preview seam and the UI hints is drafted in the PR body (to append to DECISIONS.md). Not
done: Typing Accuracy's, Voice Answer's and Audio Speed's previews, and toggle-less `Bands`.

---

## 2026-12-04 — Settings window: a sidebar, an overview with status lines, and a pane per feature

**What:** Omnia's settings window is a sidebar beside one view at a time (UI_DESIGN §3, phase UI-2).
The sidebar lists every feature by category with its own icon and hue (`FEATURE_STYLES` in
`gui/settings/categories.py`) and a dot for on/failed, then each category's windows (AI Settings,
Grading Settings, and Samples, which moved here from the header) and Omnia's own (Sync), with
EN | VI at its foot. The **Overview** replaces the landing tiles and category views: one row per
feature with its switch and a status line built from its settings
(`page/status_lines.StatusLines`, gui-side), its description while it is off, the failure in words when it could not start, and a running job's bar and Stop. Each
feature has a **pane**: icon, category, name with the (i) popover, description, Guide, a master
switch with its state in a word, an off strip with **Turn on**, then its form (declared fields, now
fetched by the new `open-pane` op), or a button to its own window, or "no options". **Search**
(Ctrl/⌘+F) looks through feature names, windows and setting labels baked in as JSON; Enter opens
the first hit and highlights its row. The window opens at 920×680 (min 760×560,
`WebDialog(minimum=…)`), its title follows the pane, and it reopens on the last pane (kept in
Anki's per-profile state, `mw.pm.profile`, never synced). **Samples** opens the Sample Library
(`sample-library` op) without a switch. The tokens gained the hue table.
**Why:** Every feature was three clicks away behind identical tiles, the landing said nothing about
how anything was set up, and each feature's panel looked like every other. The sidebar keeps every
feature one click away and always shows where you are; the overview says how each one is set up.
**Files:** `gui/settings/page/` (new: `entries`, `markup`, `sidebar`, `overview`, `panes`,
`search`, `status_lines`); `gui/settings/{html,dialog,categories,config_panel}.py`;
`gui/settings/web/{settings.html,settings.css,01-page,02-tips,05-form,06-search,07-panel}.js`
(`06-panel.js` became `07-panel.js`); `gui/settings/category_window/web/window.css`;
`gui/web/tokens.css`; `gui/web_dialog.py`; guides EN + VI and their screenshots, `docs/guide.md`
§2, `README.md`; tests under `tests/gui/settings/` (new `page/`, `test_dialog.py`,
`test_shell_script.py`), `tests/i18n/i18n_collect.py`.
**How to verify:** `pytest tests/gui/settings tests/i18n -q`; the smoke harness step "AutoFlip deck /
CustomPrompt / Settings dialogs". In Anki: Tools → Omnia; pick a feature in the sidebar, flip its
switch, type in Search settings.
**Notes / rollback:** No stored key changed; the only new state is `omnia.settings.pane` in Anki's
profile. Op `open-pane` was added (`configure` stays as its alias); the Samples entry
sends the `sample-library` op the header button had (ADR-040). Changes still wait for Save
(instant apply is UI-4).

---

## 2026-12-04 — Voice Answer works on every note type (ADR-043)

**What:** Voice Answer compares a spoken answer with the right field on any note type. Each note type
can have its own entry (answer fields, key-phrases field, language) edited with the shared
per-note-type map control; a note type with no entry falls back to the stored global value, then to
what the card shows (Cloze answers, or the first text-only back field), then to `Back, Say`.
The plugin was also layered into `domain/`, `services/`, `integration/` and `ui/` (#185).
**Why:** the old global field names fitted one note type and compared with nothing elsewhere.
**Files:** `src/omnia/plugins/voice_answer/{domain/answer_source.py,config.py,services/controller.py,
integration/reviewer.py}`, `src/omnia/core/lang/card_template.py`,
`src/omnia/gui/settings/controls/note_type_map.py`, `docs/guidance/voice-answer/README{,.vi}.md`;
PRs #185, #188, #190.
**How to verify:** `pytest tests/plugins/voice_answer -q`; in Anki, record an answer on a Basic,
a reversed and a Cloze card: each compares with its own back.
**Notes / rollback:** stored global `answer_fields` / `key_phrases_field` are still read and never
rewritten. The Interview Speaking sample still needs to preset its entry (S6).

---

## 2026-12-04 — Sample features: Conversation View runs per note type, the Sample Library has no switch

**What:** A feature made for one sample's note type is now a *sample feature* (ADR-040), declared by
the sample's manifest (`"features"`) and hosted by the Sample Library, which is always on, has no
card and opens from a **Samples** button on the settings page. Conversation View is the first: it
left `FEATURE_REGISTRY` for `SAMPLE_FEATURE_REGISTRY`, runs on the note types it is on for (the
installed Interview Speaking note type by default; any other one added in the library), and reads
each note of a thread with its own note type's fields. The library's new **Note type features** tab
edits it: a per-note-type list (`NoteTypeMapEditor`, the native twin of the page's map control)
and the settings shared by every note type; Save writes only what changed, merged onto the stored
table. `FeaturePlugin.config_sections()` keeps `[thread_view]` in Sync's offer;
`ConfigRepository.stored_enabled` reads the old `[plugins.thread_view] enabled` as the default of
the sample's own note type.
**Why:** A plugin applies to every note type; Conversation View only ever served Interview
Speaking, and the Sample Library is the library of note types Omnia designs, not a feature to
switch on.
**Files:** `plugins/sample_library/features/{base,registry,scope,declarations,host}.py` +
`features/thread_view/` (moved from `plugins/thread_view/`, config split into `ThreadViewSettings`
and `ThreadViewNoteType`); `plugins/sample_library/{__init__,domain/catalog}.py`;
`gui/sample_library/{dialog,feature_settings,features_panel}.py`;
`gui/settings/controls/note_type_map_editor.py`; `gui/settings/{html,dialog}.py` (the Samples
button); `core/plugin.py` (`config_sections`), `core/config/repository.py` (`stored_enabled`),
`core/anki_compat.py` (`note_note_type_name`), `gui/sync/collect.py`;
`samples/interview-speaking/sample.md` (the `features` block, no version bump); guides
(thread-view, sample-library, EN + VI), `samples/interview-speaking/guide{,.vi}.md`,
`docs/{guide,ankiweb}.md`, `README.md`, `config/{features,omnia}.example.toml`; tests under
`tests/plugins/sample_library/features/`, `tests/gui/sample_library/`, `tests/gui/sync/test_collect.py`.
**How to verify:** `pytest tests/plugins/sample_library tests/gui/sample_library tests/architecture -q`;
in an isolated Anki with Interview Speaking installed: the 💬 shows on its thread cards and on no
other note type; **Samples** → Interview Speaking → **Note type features** lists it ticked; adding
Basic with its fields makes the button show there after Save.
**Notes / rollback:** Nothing stored is renamed or rewritten: an older build keeps its global
plugin and keeps the `note_types` map it does not read. A learner who tagged `thread::` on a note
type of their own loses the button until they add it in the library (the guide's troubleshooting
says so). Reverting restores the plugin; the stored `note_types` entries are then ignored.

---

## 2026-12-04 — Grading settings window: Display Interval and Grading Status become settings

**What:** The Grading category's header has a **Settings** button that opens a separate window, like
the AI "Settings" one, with one tab per setting that is not a feature: Grading Status and Display
Interval (ADR-041). `FeaturePlugin.settings_section` marks such a plugin (always on, with a
`switch_setting`); `CategorySettings` derives the categories and tabs from the registry; the page
derives the button (`category-settings`), and the window draws each tab with the settings page's
own form script (`FORM_JS_PARTS`, split out as `05-form.js`). Save sends only changed tabs and writes
none if one is refused (`save-sections`). Display Interval leaves the Reviewing grid: its switch
became `show_interval`, read from the old `[plugins.display_interval] enabled` until saved. The
old "Grading status" button is gone.
**Why:** A plugin is a feature that applies to every note type and is switched on; Display
Interval and Grading Status are ways of showing the grade, so they are settings, reached where the
grading features are, and the window grows by a tab per setting.
**Files:** `core/plugin.py` (`settings_section`); `gui/settings/category_window/{sections,html,dialog}.py`
+ `web/{window.html,window.css,01-window.js,09-window.js}`; `gui/settings/{html,dialog,config_panel}.py`
(derived action, op, `stored_values`); `gui/settings/web/{03-controls,05-form,06-panel}.js`;
`plugins/display_interval/{__init__,config}.py`, `plugins/grading_status/__init__.py`;
`config/{features,omnia}.example.toml`; guides (display-interval, grading-status, EN + VI),
`docs/guide.md`; tests under `tests/gui/settings/category_window/`,
`tests/plugins/display_interval/test_config.py`; `tests/smoke/run_smoke.py`.
**How to verify:** `pytest tests/gui/settings tests/plugins/display_interval -q`; the smoke harness
step "settings · Grading's settings window". In Anki: Tools → Omnia → Grading → Settings → Display
Interval → Show the interval → Save; show an answer.
**Notes / rollback:** Nothing stored was renamed or rewritten, so a revert restores the old card
and button; a saved `show_interval` is then an unused key (kept, ADR-010). The window answers no
`capture-shortcut` yet (a test refuses a shortcut in a section until it does).

---

## 2026-12-04 — Settings controls declared by the schema: sections, dependent fields, recorded shortcuts

**What:** A plugin's settings model now says more than its field types. `ConfigField` gained
`step` (a slider grid the kind cannot give), `section` (a `Text` heading; consecutive fields
share one group) and `requires` (the switch a field only acts under: greyed with the reason while
it is off, its value kept and saved), all as `Field(...)` extras (#177). `Field(renders_as=<kind>)`
says what a `str` holds; the first such kind is `shortcut`: drawn as the keys spelt the way this
platform writes them (⇧⌘R on macOS), recorded by a native `ShortcutCaptureDialog` through the
`capture-shortcut` op and stored as Qt's portable text, as before (ADR-042). The page script is
split into ordered pieces (`gui/settings/web/0N-*.js`), and every control root carries
`omnia-ctl omnia-ctl--<control>` for the coming redesign. Voice Answer's language is a dropdown of
language names; Voice Answer, Audio Speed and Grading Status declare sections and dependencies;
Audio Speed's step and Voice Answer's meaning match move in twentieths.
**Why:** One flat column of identical rows hid which settings mattered and when; shortcuts and a
language code had to be typed in Qt's or ISO's spelling, and a typo bound nothing without a word;
two sliders could not reach values their own settings allow.
**Files:** `core/plugin.py` (`ConfigField`, `FIELD_KINDS`), `core/config/schema.py`;
`gui/settings/config_panel.py`, `gui/settings/dialog.py` (`capture-shortcut`),
`gui/settings/controls/shortcut_capture.py`, `gui/settings/web/{01-page,03-controls,05-panel}.js`,
`settings.css`; `plugins/{voice_answer,audio_speed,grading_status}/config.py`; tests under
`tests/gui/settings/` (incl. `test_panel_script.py`, the shipped script in node) and
`tests/plugins/*/test_config.py`; `tests/smoke/run_smoke.py` (the real recorder under Anki's Qt).
**How to verify:** `pytest tests/gui/settings tests/core/test_schema_deriver.py
tests/plugins/voice_answer/test_config.py -q`; `QT_QPA_PLATFORM=offscreen <Anki's python>
tests/smoke/run_smoke.py` step "settings · a shortcut is recorded by pressing it". In Anki:
Tools → Omnia → Reviewing → Audio Speed → Configure…, press Change… beside a shortcut, press the
keys, Save; the Tools menu shows the new key.
**Notes / rollback:** Stored values and types are unchanged, so rolling back is a code revert.
`renders_as` values that are not kinds (Note Maintenance's `OptionKind`) leave the inferred kind;
the field pickers add `note_field`/`field_map` as kinds. Recording opens a native modal over the
page; only main-window `QAction` clashes are detectable there.

---

## 2026-12-04 — Learning Quiz sample: a note type whose cards grade themselves

**What:** A third bundled sample, `samples/learning-quiz/`: the note type **Learning Quiz** for
learning a technical subject in small steps. 23 fields in a fixed order (ID first and the sort
field, the QuizCard/SelfCard markers last); two templates, **Quiz** and **Self**, each wrapped in
its marker's section so a note makes exactly one card. Quiz draws its widget from hidden data divs
(fields read through `textContent`, so HTML-escaped JSON decodes; `||` lists for notes typed by
hand): choice (options shuffled with the seed `card_id:reps` from `window.omniaMastery`, keys 1–n,
0 = I don't know, the right option marked and the picked option's why shown), typed (one value
read as Python prints it, `Fraction(a, b)` read as `a/b`, `a/b`, True/False, scientific notation, compared
like `math.isclose` with `abs_tol`/`rel_tol`, or an `also` spelling) and order (never shown in the
right order; all in place or wrong). It reports `omnia:word_mastery:score:<1|0>:1:<ms>:<card_id>`
and flips after 0.9 s or 2.2 s, only while its widget is still on screen. The back reads the
attempt from a window global (sessionStorage for apps that reload the page) and lists every option
with ✓/✗ and its why, plus the grade Omnia staged (the `pycmd` callback's `ease`). Self shows the
worked steps, then a key-point checklist whose first touch reports ticked/total in the bridge's
JSON form, timed to the flip. One helper block (`window.LQ`) opens every side; one capture keydown
listener lives for the page's life and answers only while its widget is connected. Without Omnia
the widgets run in the stored order and say "grade yourself". 13 formats (CQ … NE) are named on a
chip; light and night mode, phone widths and Pygments token classes are styled.
**Why:** Quiz cards for code need exact options, one-number answers and orders graded honestly.
Memory Stages' answer overlay is tuned for words (its normalisation merges code outputs that differ
only in shape or sign) and Typing Accuracy's character diff misgrades numbers. The template-score
seam (ADR-026) already turns a template's own result into a measured grade, and ADR-033 covers
self-marks, so no plugin code changed.
**Files:** `samples/learning-quiz/{sample.md,guide.md,guide.vi.md}`;
`tests/plugins/sample_library/{learning_quiz_page.py,test_learning_quiz_note_type.py,test_learning_quiz_widgets.py}`,
`test_bundled_samples.py` (the Vietnamese-shape check covers it); `tests/{conftest.py,fake_dom.js}`
copied byte for byte from main's `run_in_page` (#169), merged after this branch was cut.
**How to verify:** `pytest tests/plugins/sample_library -q -k "learning or bundled"`. The widget
tests render a side the way Anki does (`learning_quiz_page.CardTemplate`, which also implements
Anki's card-generation rule) and run its scripts in node on `tests/fake_dom.js`; they skip without
node. In Anki: Sample Library → Learning Quiz → Install, add a note with QuizCard filled, review it
with Memory Stages on and Auto Flip off for its deck; Grading Status lists Quiz while it waits.
**Notes / rollback:** The four copies of the helper block must stay identical (a test pins it).
Grading Status detects a reporting template by the compact string only, so Self uses the JSON form
on purpose: it is not announced as waiting before its checklist is touched. The keys follow the
AnkiVocabulary wordweb precedent (capture listener, `preventDefault` + `stopPropagation`); confirm
on a live Anki. Auto Flip is not held for template quizzes (the optional change the design
mentions was not made); the guides say to switch it off for these decks. Rollback: delete
`samples/learning-quiz/` and the three test files.

---

## 2026-12-04 — Reviewer widgets move to Anki's bottom bar and a card slot (ADR-038)

**What:** Two new reviewer seams.
- `core/reviewer/bottom_bar/` (`ctx.bar`, `BottomBar`): a plugin declares a
  `BarButton(order, click_op | panel)` and pushes a `ButtonLook`. The seam keeps one row right
  after Anki's Edit button in the bottom webview, in a fixed order (10 Voice Answer 🎤,
  20 Grading Status ⚖). The row is absolutely positioned at its in-flow spot, so `#middle`
  never moves.
  - `bar.js` fits it into the room before Anki's first middle button (Show Answer, or Again). It
    measures after every draw, on resize, and from a `MutationObserver` on `#middle`. As the
    room shrinks, labels are cut, then the row shows icons only, then trailing buttons are left
    out whole. Each button takes Edit's height.
  - The seam redraws the row after Anki rebuilds the bar.
- A button's panel and hover tip open upward in the CARD webview (`popover.js`, `POPOVER_CSS`;
  panels are marked `data-omnia-panel`) and close on Esc, on a click outside and on the next
  card.
  - The button's place travels as a fraction of the bar's width, so a zoomed card webview
    still puts the popover above the button.
  - Hover, pin and close travel as `omnia:bottom_bar:*`, accepted only from the live reviewer's
    `ReviewerBottomBar` context (`anki_compat.is_reviewer_bottom_bar`). The registry reserves
    that namespace as a plugin id.
  - A click button sends the plugin's own op. Nothing is evaluated outside the review screen.
- `core/reviewer/card_slot.py`: a template keeps
  `<span class="omnia-slot" data-omnia="<id>">`, and `SLOT_JS` mounts the widget there. A
  `MutationObserver` on all of `#qa` re-mounts it across Anki's asynchronous `#qa` redraws and a
  template's own rebuild of the row. On a card with no slot, the widget goes to the top LEFT
  corner, clear of the top right that many stored Grading Status configs keep.
- `Placements(home, label)` (`core/reviewer/placement.py`) is each widget's setting: its home
  first, then the four corners.

Migrations:
- Grading Status: the label is the bar button, and its panel is in the card webview.
- Voice Answer: a new `position` key and a `RecordButton` strategy (card corner through
  `corner_css`, or the bar). Ctrl+Shift+R is unchanged.
  - Structure debt: the strategy sits in `view.py`, in a package already flat at 13 modules.
    A `# ponytail:` marker there records the move to `ui/` for the voice_answer restructure
    series.
- Conversation View: `card_slot` is the default, and the panel opens below the button in the
  card.
- The Interview Speaking sample goes to 1.1.0 with the slot at the end of every `.iv-top` row.
- The guides (EN/VI) of the three plugins and of the sample are updated.

**Why:** The widgets covered the card and competed for its corners. The learner wanted them next
to Edit in a stable order, with tooltips and panels opening upward, and the 💬 in the card's row
of chips.
**Files:** `src/omnia/core/reviewer/bottom_bar/{__init__,bar_button,bar_event,bar_page,popover,
bottom_bar}.py` + `web/{bar,popover}.{js,css}`, `src/omnia/core/reviewer/card_slot.py` +
`web/card_slot.js`, `src/omnia/core/reviewer/{corner,placement}.py`, `src/omnia/core/{plugin,
manager,registry,anki_compat}.py`, `src/omnia/plugins/{grading_status,voice_answer,thread_view}/…`,
`src/omnia/gui/{grading_status,voice_answer,thread_view}/web/*`, `config/features.example.toml`,
`samples/interview-speaking/{sample,guide,guide.vi}.md`, `docs/guidance/{grading-status,
voice-answer,thread-view}/README{,.vi}.md`; tests under `tests/core/reviewer/` (the scripts run in
node over the shared `tests/fake_dom.js`, fixture `run_in_page`), plus the three plugins' tests.
**How to verify:** `pytest tests/core/reviewer tests/plugins/grading_status
tests/plugins/voice_answer tests/plugins/thread_view tests/gui/thread_view
tests/plugins/sample_library -q`. The bar's layout was also measured in headless Chrome on Anki
25.09's own bottom-bar CSS, both sides, at 620, 700, 800, 1000 and 1400px: no overlap with the
answer buttons at any width. In Anki: review any card with Voice Answer on, and the bar reads
`Edit 🎤 ⚖`. Hover ⚖ and the panel opens above the bar. Update the Interview Speaking sample, tag
a note `thread::demo` with step and part tags, and the 💬 sits at the right end of its chips.
**Notes / rollback:** A corner stored by an earlier build is kept (ADR-024), so a learner whose
config holds `position = "top_right"` (a saved form, or a config seeded from the example) must
pick the bar or the slot once. The `bottom_bar` router namespace is the seam's, not a plugin id.
Rollback: revert the branch. Stored `bottom_bar` and `card_slot` values then read as each
plugin's old default corner (ADR-024).

---

## 2026-12-04 — Conversation View (`thread_view`): an interview thread one click away

**What:** A new Reviewing plugin, on by default (`enabled_by_default`). A card whose note carries
a `thread::<id>` tag gets a 💬 button in a corner of the card area; a click opens a panel listing
the thread's turns in order: the interviewer's question once ("Interviewer:"), then the answer
parts ("You:"), the current turn highlighted and scrolled to. Notes join a turn with
`thread-step::<n>` and hold a part with `thread-part::<n>` (numeric, padded or not, matched
without case, longest prefix wins); only notes with both are listed, while a practice variant
(no part tag) still gets the button. Spoilers follow the card's place: earlier turns and earlier
parts of this turn are shown; this card's part (the whole turn for a variant, every answer for a
card without a step) is hidden on the question side and shown on the answer side; later parts
and turns wait behind "Show the rest" unless `show_later_turns`. Settings: the three prefixes,
question/answer/fallback fields (`Prompt`/`Answer`/`Back`, read as plain text through
`core/lang/text.strip_markup`), corner (`top_left`, since Grading Status starts top right) and
`show_later_turns` (titled "Show what comes after this card"). Two small reviewer seams came out
of it (no behaviour change): `core/reviewer/corner.py` owns the corner vocabulary AND the
placement (`corner_css(selector, modifier)`: fixed, 44px below Anki's flag/star at the top, 72px
clear of Auto Flip's ring at bottom right, stacking upwards at the bottom), prepended by Grading
Status' and Conversation View's sheets; `core/reviewer/side.py` holds `QUESTION`/`ANSWER`/`SIDES`/
`normalize_side`, now also used by Grading Status and Audio Speed.
**Why:** Decks that split one conversation (an interview, a dialogue) over many notes show only
one turn at a time: reviewing a card gives no view of what came before or after it.
**Files:** layered per CONVENTIONS "Package structure": `src/omnia/plugins/thread_view/__init__.py`
(the plugin only), `config.py`, `domain/{thread_spec,conversation,thread_button,load_request}.py`
(pure), `integration/thread_reviewer.py` (web-injector glue);
`src/omnia/gui/thread_view/web/{thread.js,thread.css}`, `src/omnia/core/reviewer/{corner,side}.py`,
`src/omnia/plugins/grading_status/{__init__,logic,config}.py`, `src/omnia/gui/grading_status/web/pill.css`,
`src/omnia/plugins/audio_speed/logic.py`, `src/omnia/plugins/__init__.py`,
`config/features.example.toml`, `docs/guidance/thread-view/README{,.vi}.md`,
`docs/guidance/README.md`, `docs/ankiweb.md`; tests mirror the tree under
`tests/plugins/thread_view/{domain,integration}/`, plus `tests/gui/thread_view/test_thread_js.py`
and `tests/core/test_{corner,side}.py`.
**How to verify:** `pytest tests/plugins/thread_view tests/gui/thread_view tests/core/test_corner.py
tests/plugins/grading_status -q` (`test_thread_js` runs `thread.js` in node over a small DOM and
skips without node). In Anki: tag three notes `thread::demo` with `thread-step::1..3` and
`thread-part::1`, review one, click 💬.
**Notes / rollback:** The conversation is read on click, synchronously in the pycmd handler (one
`find_notes` by the thread tag, then `get_note` for each hit): cheap for a thread of tens of notes,
and off the card's draw path. The tag search is a superset (child tags, `_`/`*` wildcards) trimmed
by an exact, case-insensitive match in `ThreadNote.in_thread`. Rollback: revert the branch; a
stored `[thread_view]` section is then simply unread.

---

## 2026-12-03 — Sample Library: each sample is one readable `sample.md`

**What:** A sample is now `samples/<id>/sample.md` plus its data files. The document holds, in a
fixed order, `## Manifest` (a `json manifest` block), `## Note type` (a `json note-type` block:
name, fields, sort field and any unknown key), `## Card templates` (`### <name>` with
`html front` / `html back` blocks), `## Styling` (`css`) and `## Tools` (`### <slug>` + `python`).
`smart_notes.json` and the guides stay separate files. `plugins/sample_library/document.py`
(`SampleDocument`, pure, stdlib) is the one reader and writer: strict on read (prose outside a
block is an error naming its line), byte-exact on write (fence one backtick longer than any run
in the body, bodies line for line, `\n` line ends; refuses a CR, a template name a heading
cannot carry, extra template keys, a non-slug tool name, a manifest holding `note_type`/`tools`).
The catalog lists a folder only when it holds `sample.md`; the exporter writes it, keeping the
human's manifest and refusing (never overwriting) a malformed one. `manifest.json`,
`note_type.json` and `tools/*.py` are gone, with no reader for that layout. Both shipped samples
were converted (versions not bumped: content identical). `.gitattributes`: `samples/** -text`.
**Why:** A template change used to be a one-line JSON diff of `\n`-escaped HTML, and one note
type was spread over up to eight files. Now a template, the CSS or a tool reads and diffs as
itself, and a sample is one file to review.
**Files:** `src/omnia/plugins/sample_library/{document,catalog,exporter,note_type,__init__}.py`,
`samples/ankivocabulary/sample.md`, `samples/interview-speaking/sample.md`, `.gitattributes`,
`tests/plugins/sample_library/{test_document,test_sample_catalog,test_exporter,
test_bundled_samples,test_installer,library_fakes}.py`,
`tests/plugins/word_mastery/{test_setup_checks,test_overlay_plugin}.py`,
`tests/scripts/{test_build_addon,test_install_addon}.py`.
**How to verify:** `pytest tests/plugins/sample_library tests/plugins/word_mastery tests/scripts
-q`; `TestTheShippedDocuments` holds every shipped `sample.md` to what the writer writes, and
the exporter round trip (install, export, same bytes) covers both samples. The converting commit
carried a golden test proving the documents equal the old files' raw dicts (manifest incl. the
`word_mastery` block, note type, every tool byte); it was deleted with the old files.
**Notes / rollback:** Decision record: ADR-036. Anything that read `note_type.json`,
`manifest.json` or `tools/` directly must switch to `SampleDocument.read(...)` (`.note_type`,
`.manifest`, `.tools`). An installed sample is unaffected (the install record keys on id and
version; tool fingerprints are unchanged because tool bytes are). A hand edit that the writer
would format differently fails the canonical test: re-render the file through `SampleDocument`
or re-export. Rollback: revert the branch (the old files come back with it).

---

## 2026-12-03 — Grading Status becomes a setting of the Grading category, not a card

**What:** Grading Status is `always_on`: no card and no switch in the Grading category, whose tile
now counts only Typing Accuracy and Overdue Guard. A **Grading status** button on the Grading
category's header (`CATEGORY_ACTIONS["Grading"]`, op `grading-status`) opens its settings in the
same in-page panel Configure… uses. A new `show_label` setting (first in the panel) hides or shows
the label. New core hook `FeaturePlugin.switch_setting`: until that setting is stored,
`ConfigRepository.feature_settings` seeds it from the plugin's old stored `enabled` flag, so a
learner who had switched Grading Status off keeps the label hidden. The old flag is only read.
**Why:** the label explains how the grading features combine; it is not a feature to turn on, and
its card read as one. The switch's job (hiding the label) moved into its settings.
**Files:** `src/omnia/core/plugin.py` (`switch_setting`), `src/omnia/core/config/repository.py`
(`feature_settings`, `_stored_enabled`), `src/omnia/plugins/grading_status/{__init__,config}.py`,
`src/omnia/gui/settings_html.py` (`CATEGORY_ACTIONS`), `src/omnia/gui/settings_dialog.py`
(`_on_grading_status`), `src/omnia/gui/web/settings.js` (an action answered with a panel payload
opens it), `tests/i18n/i18n_collect.py` (always-on forms are checked unless drawn nowhere),
`config/features.example.toml`, `docs/guidance/grading-status/README{,.vi}.md`, `docs/guide.md`;
tests in `tests/core/test_config.py`, `tests/plugins/grading_status/`, `tests/gui/test_settings_html.py`.
**How to verify:** `pytest tests/plugins/grading_status tests/gui/test_settings_html.py
tests/core/test_config.py -q`; in Anki, Tools → Omnia → Grading: two cards, a "Grading status"
button top right; press it, turn off "Show the label", Save, review: no label.
**Notes / rollback:** no key renamed or dropped (ADR-010): `[grading_status]` gains `show_label`,
`[plugins.grading_status] enabled` is left as it was and an older build still reads it. Rolling
back restores the card; `show_label` is then an unknown key carried along. Both guides (EN + VI)
say where the settings now open and list **Show the label** with the other settings.

---

## 2026-12-03 — Per-feature AI presets: each AI feature can have its own provider and model

**What:** Features declare `ai_needs` (`AINeed(kind, purpose)`, kinds text / image / stt). The
learner gives a feature its own provider + model per kind under AI settings → **Per feature**;
anything left alone follows Omnia's default. Choices live in the synced `[ai_presets]` section of
`features.toml`. Each plugin gets `ProviderHub.for_plugin(id)`, a view over one shared
`ProviderCache` whose `llm()` / `image_llm()` / `stt()` follow its choice (a caller pin wins as a
pair). Phrase Check's `model` and Voice Answer's `speech_provider` / `local_model` are translated
on read as the starting choice and leave the forms. AI settings also gains a **Speech recognition**
subtab for Omnia's `[stt]` default.
**Why:** One global default decided for every AI feature, and two features had grown their own,
differently-behaving model knobs. See ADR-034.
**Files:** `src/omnia/core/ai_presets.py`, `core/providers/__init__.py` (`ProviderCache`,
`for_plugin`, `image_llm`, `preset_choice`), `core/plugin.py` (`ai_needs`, `legacy_ai_choices`),
`core/config/repository.py` (`ai_preset`, `set_ai_choice`, `set_active_stt`), `core/manager.py`,
`core/providers/accounts.py` (`feature_preset_cards`, `stt_options`, `default_models` stt),
`gui/ai_settings/controllers/presets.py`, `gui/ai_settings/web/05-features.js` (+ `06-init.js`,
renumbered), `plugins/{smart_notes,phrase_check,voice_answer}`; tests in
`tests/core/test_ai_presets.py`, `tests/providers/test_provider_hub.py`,
`tests/gui/ai_settings/test_presets_controller.py`, `tests/plugins/test_ai_needs.py`; guides
`docs/guidance/ai-settings/README.md` + `README.vi.md`, `voice-answer`, `smart-notes`.
**How to verify:** `pytest tests/core/test_ai_presets.py tests/providers/test_provider_hub.py
tests/gui/ai_settings -q`; in Anki, Tools → Omnia → AI → AI settings → Per feature: set Phrase
Check's Text to another provider, check a phrase from a clipper, and see the call in that
provider's usage row.
**Notes / rollback:** The old plugin fields are kept (read, never written), so reverting the
branch leaves every device's settings as they were; `[ai_presets]` is then an ignored section.
Phrase Check's cache key gains the provider once one is named; a miss also reads the old
bare-model key, so remembered corrections survive. The AI settings, Smart Notes, Voice Answer
and Phrase Check guides (EN + VI) say where each choice now lives.

---

## 2026-12-03 — Memory Stages: spoken answers, key-phrase cues, scoped wrong options

**What:** The answer overlay gains four optional per-note-type keys (`word_mastery.note_types`):
`answer_mode` (`"type"` default | `"say"`), `cue_phrases_field`, `group_field`,
`distinct_field`. With **Say**, produce draws a "say it, then show it" prompt (no box, unmeasured)
and a cued card is self-marked: say the whole answer from the hint, show the missing parts,
untick the ones not said, Done → `score:<ticked>:<total>` through the existing template-score seam
(held from Auto Flip; while Auto Flip's timer turns the question over, i.e. Auto mode, it is
hands-free and unscored — Auto Flip's runtime capability gained `flips_question(card)` for this,
so Semi-auto users mark). One derived `OverlayQuestion.panel` drives the score flag, the payload
and the page. A cued hint can be the answer with its listed key phrases masked
(`quiz.PhraseCue`, inflection-aware, longest first). Wrong options come from a `quiz.ScopedPool`
(groups indexed when warmed): same group first, never an answer sharing the distinct value;
sentence-long answers match distractors by word count and stack their options. In a spoken note
type `;` / ` / ` split spellings only when every part is ≤ 4 words; typed ones split as before.
Setup checks, dialog pickers, EN/VI help and the Memory Stages guide cover all of it. A sample's
manifest may now set these overlay keys too (merged onto the stored entry like its roles), and
**Interview Speaking** ships as an installable sample (note type with Ask/Order/Shadow/Run, Memory
Stages set up on install) with a bilingual study guide.
**Why:** Interview answers are sentences said aloud: a typing box, a first-letter hint and
first-letter distractors do not fit them, and a choice offering another answer to the same
question as "wrong" teaches something false. Generic keys, so any spoken note type can use them.
**Files:** `src/omnia/plugins/word_mastery/{overlay_settings,quiz,overlay,answer_overlay,
setup_checks,config,__init__}.py`, `src/omnia/gui/word_mastery/{overlay_editor,help_en,help_vi}.py`,
`src/omnia/gui/word_mastery/web/overlay.{js,css}`, `src/omnia/plugins/auto_flip/__init__.py`
(`flips_question`), `docs/guidance/memory-stages/README{,.vi}.md`,
`src/omnia/plugins/sample_library/{catalog,ledger}.py`, `samples/interview-speaking/*`,
`samples/ankivocabulary/guide{,.vi}.md`, `docs/guidance/sample-library/README{,.vi}.md`; tests in
`tests/plugins/word_mastery/` and `tests/plugins/sample_library/`.
**How to verify:** `pytest tests/plugins/word_mastery tests/plugins/sample_library -q`; in Anki,
set a note type's Answer mode to Say and a Cue phrases field, put Auto Flip in Semi-auto mode (or
pause it), and study a card at 75–90 % recall: mark the parts and watch Grading Status show the
measured grade.
**Notes / rollback:** ADR-010: every key is optional and read leniently (an unknown `answer_mode`
reads as `type` and is kept in storage; the dialog writes only keys the user changed). An older
Omnia KEEPS the new keys when it saves, but does not understand them: for a Say note type it
draws a typing box on produce cards that demands the whole sentence exactly, shows the cue field
or first letters instead of masked key phrases, picks wrong options from the whole note type, and
splits `;` / ` / ` the old way — update every synced device before switching a note type to Say.
A produce card whose front has Anki's own `{{type:}}` box still gets no panel in either mode.
Rollback: revert the commits; stored keys stay harmless.

---

## 2026-12-03 — Every feature card has a "How to use" line and a bilingual Details guide

**What:** All 13 grid plugins declare `usage = Text(en, vi)` (one imperative line, shown under
"How to use" in the card's (i) popover) and `guide = "<slug>"` (the "Details →" window). Six new
English guides (`audio-speed`, `auto-flip`, `display-interval`, `note-maintenance`,
`overdue-guard`, `phrase-check`) and a `README.vi.md` beside every plugin guide (13), plus a
`docs/guidance/README.md` index that lists every guide and points at the EN | VI switch.
**Why:** Only some features had a guide, none had a usage line, and the Details window had nothing
to open in Vietnamese. ADR-031 set up the window; this fills it.
**Files:** `docs/guidance/*/README.md`, `docs/guidance/*/README.vi.md`, `docs/guidance/README.md`,
`src/omnia/plugins/*/__init__.py` (`usage`, `guide`), `tests/gui/test_plugin_guides.py`.
**How to verify:** `pytest tests/gui/test_plugin_guides.py tests/i18n -q`; in Anki, *Tools →
Omnia* → any tile → the (i) on a card → **Details →**, then switch EN | VI.
**Notes / rollback:** `TestEveryPluginHasAGuide` makes a new grid plugin without a usage pair or a
shipped EN + VI guide a red build, and `TestShippedGuides` checks every relative link and that a
translation has its English page's `## ` sections. Guides stay usage-only (CLAUDE.md); a UI label
renamed in code should be renamed in both guide languages. Rollback: revert the commits; the
popover simply shows no usage line and no Details button again.

---

## 2026-12-03 — Omnia speaks English or Vietnamese: one EN | VI switch, every string paired

**What:** Every user-visible string in Omnia carries its Vietnamese inline (`core/i18n.Text` /
`t()` / `tr()` / `message_of()`, `data-vi*` + the global `t()` in pages). One synced setting,
`[ui] language` in `features.toml`, switched by EN | VI beside Sync on the settings header, drives
the settings page, every plugin card, popover and config form, the Smart Notes, AI settings, Sync,
Cultivation and Typing Accuracy stats pages, the Qt dialogs, the reviewer overlays (Grading Status,
Memory Stages, Voice Answer, Auto Flip…) and the errors they show. The guide window, the Sample
Library and Memory Stages' EN / VI buttons are mirrors of it; their three per-window keys are
retired (read once as the first guess).
**Why:** Vietnamese learners got Vietnamese in three windows and English everywhere else, with three
language switches that disagreed. See ADR-032.
**Files:** `src/omnia/core/i18n.py`, `src/omnia/gui/web/i18n.js`, `src/omnia/gui/assets.py`
(`with_i18n`), `src/omnia/__init__.py` (bootstrap), `src/omnia/gui/settings_html.py` /
`settings_dialog.py` (the switch), every `plugins/*` and `gui/*` area; `tests/i18n/`
(`i18n_collect.py`, `test_completeness.py`, `test_glossary.py`, `test_text_pairs.py`);
`.claude/CONVENTIONS.md` ("Interface language" + terminology table).
**How to verify:** `pytest tests/i18n -q`; `python tests/i18n/i18n_collect.py` (100% in every
area); in Anki, Tools → Omnia → press VI beside Sync, open a category, a config panel, AI settings,
and review a card.
**Notes / rollback:** a new string without Vietnamese fails `test_completeness`; a diverging
translation of an existing English string fails `test_glossary`. Rolling back the branch returns
Omnia to English (the `[ui]` section is then ignored; the legacy keys were never rewritten).

---

## 2026-12-03 — Plugin guides: How to use and Details move into the card's (i) popover

**What:** The one-line `usage` and the **Details →** button (opens the guide window) are now the
last section of the card's (i) popover, under a **How to use** heading, instead of a line under the
description and a button beside Configure. A card with a usage line or a guide but no tooltip still
gets a popover. The Details click stops propagation so the card underneath does not react.
**Why:** the learner wanted everything about using a feature in one place, the (i) popover, and the
card kept short. This refines where ADR-031 puts the card's usage line and Details button.
**Files:** `src/omnia/gui/settings_html.py` (`_tip_html(..., usage=, guide_id=)`, `_card_html`),
`src/omnia/gui/web/settings.{css,js}`, `tests/gui/test_settings_html.py`.
**How to verify:** `pytest tests/gui/test_settings_html.py -q`; hover a card's (i) once a plugin
declares `usage`/`guide`.
**Notes / rollback:** revert the three files; the guide window and catalog are untouched.

---

## 2026-12-03 — Plugin guides: a "How to use" line and a Details window on every settings card

**What:** `FeaturePlugin` gains `usage` (one plain-text imperative sentence, rendered under the
card description as "How to use · …") and `guide` (a folder slug under `docs/guidance`). A card
whose guide ships gets a **Details** button before Configure; it sends the `guide` pycmd op, and
`SettingsDialog._on_guide` defers to `_open_guide`, which opens one non-modal `GuideDialog` per
plugin (raised if already open, closed with the settings window). The window shows the usage
line under the title and the guide in a shared `GuideView` (EN/VI switch + `QTextBrowser`
Markdown) — the same pane the Sample Library dialog now uses for its study guides. Relative `.md`
links open in the same window and language; web links go to the browser through
`anki_compat.open_external_url`; anything else (absolute paths, `file:`, `javascript:`, escapes,
symlinks out of the root) goes nowhere. `docs/guidance/**` now ships as `guidance/**` (build zip
and dev-install sibling link). The guide language is an Omnia-level `[guides] language` (default
`en`), separate from `sample_library.guide_language` and `word_mastery.help_language`. This entry
is the mechanism only: no plugin declares `usage`/`guide` yet; the content comes in a follow-up.
**Why:** Only the Sample Library offered a readable, bilingual guide; every other feature's help
was a hover popover or a docs page the user had to find on GitHub. A uniform Details window on
every card puts the guide where the feature is switched on.
**Files:** `src/omnia/core/plugin.py`, `src/omnia/gui/guides/{catalog,view,dialog}.py`,
`src/omnia/gui/sample_library/dialog.py`, `src/omnia/gui/settings_{dialog,html}.py`,
`src/omnia/gui/web/settings.{css,js}`, `scripts/{build,install}_addon.py`;
tests `tests/gui/test_guide_catalog.py`, `tests/gui/test_settings_html.py` (`TestCardGuide`),
`tests/scripts/test_{build,install}_addon.py`.
**How to verify:** `pytest tests/gui/test_guide_catalog.py tests/gui/test_settings_html.py
tests/scripts -q`; then give a plugin `usage = "…"` and `guide = "typed-accuracy"` locally,
open Tools → Omnia → its category: the card shows the "How to use" line and Details; Details
opens the guide, EN/VI switches (disabled where no `README.vi.md`), and the choice persists in
`[guides] language`.
**Notes / rollback:** `GuideCatalog.follow` drops `#fragment`s (Qt's Markdown import names no
heading anchors; `# ponytail:` note). The three guide-language keys are a `# ponytail:` on
`GuideLanguage`. Rollback: revert the branch; the only persisted state is the `[guides]` section
in `features.toml`, which older builds ignore (`extra="allow"`).

---
## 2026-12-03 — Voice Answer + the STT provider kind (local faster-whisper runtime)

**What:** A third provider kind, speech-to-text, on the generic `ProviderRegistry` (ADR-014):
`core/providers/stt/{base,registry,__init__}.py` (`STTProvider.transcribe(audio, *, mime,
language) -> Transcript(text, confidence, language)`, plus a concrete `pending_download()` that
names a first-use model download). Providers: `openai`/`openai_compatible` (`OpenAICompatibleSTT`,
multipart POST to `{base_url}/audio/transcriptions` — `base_url` ends in `/v1` like the rest of
the openai family; OpenAI, Groq, self-hosted; own transport with a 180 s timeout and no retry, so
a timeout never re-uploads a paid recording; a server's `{"error": {"message"}}` is shown in its
own words via the new `errors.readable`) and `faster_whisper` (`FasterWhisperSTT`, keyless,
registry default, sends only a model NAME + device/precision). The local engine is a new `speech`
native runtime in `core/runtime/speech/` (ADR-005; `faster-whisper>=1.1,<2`, `huggingface_hub<3`,
Python >= 3.10, server mode): `sidecar.py` (spec, `SpeechSidecar` — `require_installed` first,
then `ensure_running` — and `LocalEmbedder`) and `server/speech_server.py`, alone in its folder
and started as `python -I … --exit-with-stdin --idle-exit 900` (kokoro's stdin-pipe watchdog, so
no orphan on Windows either; an idle server exits and frees Whisper's memory, and the manager
restarts it on the next request). Following ADR-029 the server holds the pin table — 9 Whisper
sizes + all-MiniLM-L6-v2's ONNX export, one commit each, size + SHA-256 for EVERY file
(config/tokenizer/vocabulary/preprocessor too) — downloads with `hf_hub_download` into
`<venv>/models`, deletes a mismatched file AND its `blobs/` entry (so the hub cannot re-link it),
reports one message naming the file, writes `models/verified/<name>` once all files match (later
starts check sizes only; the add-on reads the marker for "downloading ~N MB"). The client never
sends a repo, revision or path: an unknown model name is refused. Request guards: `Origin` header
-> 403, absent/negative/oversized `Content-Length` -> 411, embedding batch/length caps. Sentence
vectors use onnxruntime + tokenizers that faster-whisper already installs: one venv, no extra
package. Core: `HttpClient.post_multipart` (+ pure `encode_multipart`); `[stt]` settings
(`STTSettings`) in `providers.toml`; one `PROVIDER_SECTIONS = {"llm","tts","stt"}` constant used by
the repository (domain checks, file routing, secret resolution, default provider) and the three
sync never-offer/send/apply sets; `ProviderHub.stt(provider=, model=)`, `active_stt_provider()`,
`embedder()`; `core/providers/embedding.Embedder` Protocol (not a registry kind);
`core/audio/recorder.MicRecorder` over Anki's own recorders (NativeMacRecorder on Apple Silicon,
QtAudioInputRecorder elsewhere — Anki's RecordDialog choice), a unique temp file per take;
`anki_compat.card_has_typing_box` (typed_accuracy uses it too).
New opt-in plugin `voice_answer` (Reviewing): a reviewer shortcut (default Ctrl+Shift+R, via
`state_shortcuts_will_change`, refused with a one-time message when Anki or a menu action holds
it) and a 🎤 button toggle recording; transcription runs in a QueryOp without the collection (a
first-use model download gets a labelled progress dialog). Typing card on its question: the
cleaned transcript is typed into `#typeans` and, by default, answered with `pycmd("ans")` —
Anki's own Enter path, so Typing Accuracy measures it as typed. Any other card: the answer side
publishes `window.omniaVoice` + a cancelable `omnia:voice` event (ADR-026 contract, append-only)
and draws a panel unless the template prevents it. Tiered check: Tier 1 key-phrase coverage
(offline; NFC + casefold, Unicode words; English stopwords/stemmer only for `en`/unset language;
ja/zh/th and other unspaced scripts get no score), Tier 2 meaning (local embeddings, English
only), Tier 3 AI feedback (the configured LLM; never graded). `speech_provider`/`local_model`
default to "" = this computer's `[stt]` (machine properties; the plugin section syncs). Every
recording is a new take token, checked by the auto-stop, the watchdog and every late result.
Grading is display-only unless "grade speaking cards from coverage" is on: then key-PHRASE
coverage only (no key phrases -> no grade; word overlap is display-only) is a `MeasuredEase`
(>= 0.8 Good, >= 0.5 Hard, else Again, never Easy), never on a card with a typing box, with a
describer for Grading Status. **Priority 105:** after typed_accuracy (100), which it never meets
on the same card (typing cards are skipped here), before word_mastery (110) so a template's own
quiz score outranks a word count (ADR-026's "later measured wins"), and before overdue_guard
(200), which yields to any measured grade (ADR-023).
**Why:** the learner practises speaking and vocabulary and wants to answer aloud:
transcribed into the typing box where there is one, and on speaking cards to see what they said
and whether it covered the answer's key points — offline and free by default.
**Files:** `src/omnia/core/providers/stt/*`, `src/omnia/core/runtime/speech/{__init__,sidecar}.py`,
`src/omnia/core/runtime/speech/server/{__init__,speech_server}.py`,
`src/omnia/core/providers/{__init__,embedding,errors}.py`, `src/omnia/core/network/http.py`,
`src/omnia/core/config/{models,repository}.py`, `src/omnia/core/audio/recorder.py`,
`src/omnia/core/anki_compat.py`, `src/omnia/gui/sync/{collect,export,apply}.py`,
`src/omnia/plugins/typed_accuracy/__init__.py`, `src/omnia/plugins/voice_answer/*`,
`src/omnia/gui/voice_answer/web/voice.{js,css}`, `config/{providers,features,omnia}.example.toml`,
`docs/guidance/voice-answer/README.md`, `docs/ankiweb.md`; tests `tests/providers/test_stt.py`,
`tests/providers/test_speech_server.py` (incl. a real `python -I` subprocess: `/health`, exit on
stdin EOF, no `omnia`/`aqt`/`anki` import, no shadowing sibling), `tests/core/test_audio_recorder.py`,
`tests/plugins/voice_answer/*`.
**How to verify:** `pytest tests/providers/test_stt.py tests/providers/test_speech_server.py
tests/core/test_audio_recorder.py tests/plugins/voice_answer -q`. Live: enable *Speech
recognition (faster-whisper, local)* in Smart Notes → Options → Advanced, switch Voice Answer on,
answer a `{{type:}}` card and a KeyPhrases card with Ctrl+Shift+R.
**Notes / rollback:** Not live-tested in Anki yet (recorder, venv install, model download and
transcription are exercised through fakes plus the server's own process smoke test). Follow-up
(deferred, D1): this is the third copy of "a measured grade staged after the answer is shown"
(typed_accuracy, word_mastery, voice_answer) — the shared StagedGrades seam ADR-026 records.
STT usage is not recorded in the Account tab, and `[stt]` keys have no key card yet (edit
`providers.toml`). A shortcut change applies from the next review session. Rollback: drop the
plugin import line in `plugins/__init__.py`; the STT kind is inert without a consumer.

---

## 2026-12-03 — Kokoro-82M TTS provider (managed local runtime, optional remote server)

**What:** A new TTS provider `kokoro` (`KokoroTTS`, `@register_tts("kokoro")`, MP3) offering 13
curated Kokoro-82M English voices (af_heart default; American `a*`, British `b*`; `lang_code`
`"en"`, so they appear in the English Auto-detect row and `random:en` picks among them). It and
`VietTTS` now share a new `ManagedServerTTS(OpenAICompatibleTTS)` base
(`core/providers/tts/managed_server.py`: managed → `ensure_running` → `_after_start` hook →
POST at the returned address via `_server_http`; unmanaged → `base_url`; failures name the
server; an optional per-class `REQUEST_GATE`). With `[tts.kokoro] base_url` empty it starts/reuses
a managed-venv server (`kokoro` runtime: `kokoro==0.9.4`, `misaki[en]==0.9.4`, spaCy
`en_core_web_sm` 3.8.0 so misaki never pip-installs it at first use, `av`, `huggingface_hub<3`,
`numpy<2` on Intel Macs), validates the voice against the server's pinned list BEFORE starting
anything, polls `/health` while the ~330 MB weights download on first use (progress + Cancel
through `AnkiProgressFeedback`, moved from `piper.py` to `voice_models.py`; piper still imports
it), and holds Kokoro's process-wide gate so exactly one request is in flight — the server
serialises inference, and with the shared 60 s timeout + retries, 8 concurrent long fields timed
out and were re-sent while still being synthesised. Local requests use a no-retry client whose
timeout is 120 s + 0.25 s/char. It then POSTs `/v1/audio/speech`
with two private fields (`lang_code` a/b from the voice prefix, `device`
auto|cpu|cuda|mps; `auto` = CUDA else CPU, because MPS measured 2-3x slower than the CPU on an
M-series Mac). With `base_url` set it posts the plain OpenAI shape to that server
(Kokoro-FastAPI) and starts nothing. The server (`core/providers/tts/kokoro_server.py`, stdlib
`ThreadingHTTPServer`, torch/kokoro imported lazily, never in Anki's process; run as
`python -I` so its own folder's `kokoro.py` cannot shadow the package; exits when its stdin pipe
closes, so an Anki crash leaves no orphan; requires JSON, caps the body, clamps speed; sets a
short relative `ESPEAK_DATA_PATH` because espeakng-loader honours at most 160 chars) pins every file
to one HF revision plus exact size and SHA-256 (ADR-015), caches them in `<venv>/models`
(unticking the runtime frees them), serialises inference, joins Kokoro's own chunks, and
encodes MP3 with the add-on's one encoder (`core/audio/sidecar_cli.encode`, now public; the old
`_encode` name stays as an alias). Seam changes: `NativeRuntimeSpec.max_python` (exclusive
ceiling) + `host_python(min, max)` — kokoro declares `<3.13` while the bootstrap ranks 3.13 best —
plus Windows discovery globs (`%LOCALAPPDATA%\Programs\Python\Python3*`, `%ProgramFiles%\Python3*`,
`%LOCALAPPDATA%\Python\pythoncore-3.*`), because `py`/`python` only ever answer with the newest;
`SubprocessRunner` strips `PYTHONPATH`/`PYTHONHOME` from every child and gives `popen` a stdin
pipe; `OpenAICompatibleTTS._extra_payload` hook (empty by default; extras can only ADD keys) and
`_post_speech(base_url=, http=)` so a managed call never rewrites shared instance state.
**Why:** The learner chose Kokoro over Edge's neural voices for English speaking practice
and wanted it inside Smart Notes, including a random voice per note.
**Files:** `src/omnia/core/providers/tts/{kokoro,kokoro_server,managed_server}.py` (new),
`src/omnia/core/providers/tts/{__init__,openai_compatible,viettts,piper,voice_models}.py`,
`src/omnia/core/audio/sidecar_cli.py`,
`src/omnia/core/runtime/native_runtime.py`, `src/omnia/core/config/models.py`
(`KokoroTTSSettings`), `config/providers.example.toml`, `tests/providers/test_kokoro.py` (new),
`tests/{core/test_native_runtime,providers/test_provider_metadata,providers/test_sweep,
providers/test_anki_runtime,providers/test_tts,plugins/smart_notes/test_voice_pick,conftest}.py`,
`docs/guidance/kokoro/README.md` (new), `docs/guidance/{README,smart-notes/README}.md`,
`docs/guide.md`.
**How to verify:** `pytest tests/providers/test_kokoro.py tests/core/test_native_runtime.py
tests/plugins/smart_notes/test_voice_pick.py -q`; manually: Smart Notes → Options → Advanced →
tick *Kokoro (English neural, local)*, set a sound row to `kokoro` / *Random voice (English)*,
generate.
**Notes / rollback:** Remove `kokoro` from the tts `__init__` import + `TTS_PROVIDERS` and the
two new modules; `max_python` and `_extra_payload` are inert without it. A synced
`provider = "kokoro"` on an older device fails loudly with "Unknown provider" (ADR-014). The
default Auto-detect map is not changed (English still resolves to whatever the user set).
`cloze_audio` treats kokoro as an MP3 voice (needs the audio runtime for splicing).

---

## 2026-12-03 — Plugin guides: How to use and Details move into the card's (i) popover

**What:** The one-line `usage` and the **Details →** button (opens the guide window) are now the
last section of the card's (i) popover, under a **How to use** heading, instead of a line under the
description and a button beside Configure. A card with a usage line or a guide but no tooltip still
gets a popover. The Details click stops propagation so the card underneath does not react.
**Why:** the learner wanted everything about using a feature in one place, the (i) popover, and the
card kept short. This refines where ADR-031 puts the card's usage line and Details button.
**Files:** `src/omnia/gui/settings_html.py` (`_tip_html(..., usage=, guide_id=)`, `_card_html`),
`src/omnia/gui/web/settings.{css,js}`, `tests/gui/test_settings_html.py`.
**How to verify:** `pytest tests/gui/test_settings_html.py -q`; hover a card's (i) once a plugin
declares `usage`/`guide`.
**Notes / rollback:** revert the three files; the guide window and catalog are untouched.

---

## 2026-12-03 — Plugin guides: a "How to use" line and a Details window on every settings card

**What:** `FeaturePlugin` gains `usage` (one plain-text imperative sentence, rendered under the
card description as "How to use · …") and `guide` (a folder slug under `docs/guidance`). A card
whose guide ships gets a **Details** button before Configure; it sends the `guide` pycmd op, and
`SettingsDialog._on_guide` defers to `_open_guide`, which opens one non-modal `GuideDialog` per
plugin (raised if already open, closed with the settings window). The window shows the usage
line under the title and the guide in a shared `GuideView` (EN/VI switch + `QTextBrowser`
Markdown) — the same pane the Sample Library dialog now uses for its study guides. Relative `.md`
links open in the same window and language; web links go to the browser through
`anki_compat.open_external_url`; anything else (absolute paths, `file:`, `javascript:`, escapes,
symlinks out of the root) goes nowhere. `docs/guidance/**` now ships as `guidance/**` (build zip
and dev-install sibling link). The guide language is an Omnia-level `[guides] language` (default
`en`), separate from `sample_library.guide_language` and `word_mastery.help_language`. This entry
is the mechanism only: no plugin declares `usage`/`guide` yet; the content comes in a follow-up.
**Why:** Only the Sample Library offered a readable, bilingual guide; every other feature's help
was a hover popover or a docs page the user had to find on GitHub. A uniform Details window on
every card puts the guide where the feature is switched on.
**Files:** `src/omnia/core/plugin.py`, `src/omnia/gui/guides/{catalog,view,dialog}.py`,
`src/omnia/gui/sample_library/dialog.py`, `src/omnia/gui/settings_{dialog,html}.py`,
`src/omnia/gui/web/settings.{css,js}`, `scripts/{build,install}_addon.py`;
tests `tests/gui/test_guide_catalog.py`, `tests/gui/test_settings_html.py` (`TestCardGuide`),
`tests/scripts/test_{build,install}_addon.py`.
**How to verify:** `pytest tests/gui/test_guide_catalog.py tests/gui/test_settings_html.py
tests/scripts -q`; then give a plugin `usage = "…"` and `guide = "typed-accuracy"` locally,
open Tools → Omnia → its category: the card shows the "How to use" line and Details; Details
opens the guide, EN/VI switches (disabled where no `README.vi.md`), and the choice persists in
`[guides] language`.
**Notes / rollback:** `GuideCatalog.follow` drops `#fragment`s (Qt's Markdown import names no
heading anchors; `# ponytail:` note). The three guide-language keys are a `# ponytail:` on
`GuideLanguage`. Rollback: revert the branch; the only persisted state is the `[guides]` section
in `features.toml`, which older builds ignore (`extra="allow"`).
## 2026-12-03 — AI settings: provider configuration moves out of Smart Notes into an Omnia window

**What:** Smart Notes' "Usage & Keys" tab (Text / Image / Sound / 🔑 Keys subtabs, the Auto-detect
voices popup, the playground and its image lightbox) and the Advanced tab's "Native runtimes" panel
are now one Omnia-level window, `gui/ai_settings/` — not a FeaturePlugin, no enable key — opened
from an **AI settings** button on the AI category's header in Tools → Omnia (a settings category
may now carry its own actions: `settings_html.CATEGORY_ACTIONS`, rendered by `_header_action_html`,
answered by `SettingsDialog.HANDLERS["ai-settings"]`). Smart Notes keeps an "AI settings ↗"
button where the tab was (opens on Keys) and a one-line Native runtimes section with a button (opens
on Native runtimes); `AiSettingsLinkController` defers the open and, when the window closes, pushes
the rebuilt catalog through `window.__snCatalogRefreshed` so every row's pickers see an endpoint
added there. The provider-level pure helpers (`KEY_CARD_SPECS`, `key_cards`, `default_models`,
`merge_usage`, `central_models`, `canonical_llm_provider`, `credit_note`) moved to
`core/providers/accounts.py`; Smart Notes keeps only `models_in_use`. `AiSettingsContext` carries
the provider-level collaborators and `SmartNotesContext` extends it. Every user message that named
"Smart Notes → Options → Advanced" or "Usage & Keys" now names "Tools → Omnia → AI → AI settings →
Native runtimes / 🔑 Keys".
**Why:** Smart Notes, Phrase Check, and soon Voice Answer (STT) and Kokoro (TTS) all share one
provider configuration; keeping it inside one feature's options hid it from the others and made it
unreachable with Smart Notes switched off.
**Files:** `src/omnia/core/providers/accounts.py` (new); `src/omnia/gui/ai_settings/{__init__,context,
catalog_inputs,html,dialog}.py`, `gui/ai_settings/controllers/{account,native_runtime}.py` (moved
with history from `gui/smart_notes/...`), `gui/ai_settings/web/{page.html,page.css,01-bridge.js,
02-account.js,03-keys.js,04-runtimes.js,05-init.js}`; `src/omnia/gui/smart_notes/dialogs/
{context,studio}.py`, `dialogs/controllers/ai_settings_link.py` (new), `gui/smart_notes/web/*`,
`gui/smart_notes/html.py` (`smart_notes_catalog`), `gui/assets.py` (`script_safe`),
`gui/settings_html.py`, `gui/settings_dialog.py`, `gui/web/settings.css`; message sites in
`core/providers/{__init__,openai_family}.py`, `core/runtime/native_runtime.py`,
`core/audio/sidecar.py`, `plugins/smart_notes/engine/tools/cloze_audio.py`,
`plugins/phrase_check/service.py`; tests in `tests/core/test_provider_accounts.py`,
`tests/gui/ai_settings/`, `tests/gui/test_settings_html.py`, `tests/gui/test_web_bundles_lint.py`;
docs `docs/guidance/ai-settings/README.md` (new) and the guides that pointed at the old tab.
**How to verify:** `pytest tests/core/test_provider_accounts.py tests/gui/ai_settings
tests/gui/test_settings_html.py tests/gui/test_smart_notes_dialog_deps.py
tests/gui/test_web_bundles_lint.py -q`; manually: Tools → Omnia → AI → **AI settings**, add an
endpoint under 🔑 Keys, close, open Smart Notes and find it in a row's Provider picker; switch
Smart Notes off and open AI settings again.
**Notes / rollback:** No config key, file or synced value changed (ADR-010/022 untouched): the
window reads and writes the same `providers.toml`, `.secrets/` and `[tts.auto_voices]`. The JS
hook names stay `window.__sn*`; the page's helpers (opt/esc/fillCellSelect/catalog readers/
lightbox) and base CSS are copies of the Smart Notes page's, marked `ponytail:` for extraction when
a third page needs them. The usage table still lists the models Smart Notes' rules pin, read lazily
from `SmartNotesStore` with a fallback to the central defaults (`ponytail:` in
`AccountController._models_in_use`); the playground's import of Smart Notes' engine is behind an
error boundary that answers the page, and a test pins every `omnia.plugins` import under
`gui/ai_settings/` as function-local. The usage tables are baked into the page
(`window.__AI_ACCOUNT`) so the first paint needs no bridge; other sends wait for Anki's bridge
(`pycmd` exists only once QWebChannel connects) and `console.warn` if it never comes. The credit
line is fetched once per window, when a Text/Image/Sound pane is first shown. Recorded in
ADR-030. Rollback: revert the branch; nothing persisted needs undoing.

---

## 2026-12-03 — Memory Stages answer overlay (any note type, no template editing) + setup check on Save

**What:** (1) Per-note-type keys in `word_mastery.note_types.<name>`, all optional (ADR-010),
read by `plugins/word_mastery/overlay_settings.py` (`OverlaySpec`, the key constants and
`OVERLAY_DEFAULT_ROLES`, the one rule the reviewer and the dialog share): `answer_field`,
`cue_field`, `choices_field`, `overlay` (bool; absent = on when an answer field is set) and
`overlay_templates` (`{card type: bool}`; absent = on for Core/Truth, off for Relation/Not
used). (2) With an answer field set, a panel is drawn through the web injector on the QUESTION
side of the note type's cards (fixed at the bottom of the card area, outside `#qa`, scoped CSS,
light/dark, a matching bottom padding on `<body>` while it shows; cleared on the answer side):
**choice** = answer + 3 distractors (the choices field parsed from `a || b || c` / one per
line / JSON `options` incl. AnkiVocabulary's `{"usage":{"options":[...]}}`, topped up from a
`DistractorPool` of the other notes' answers ranked by first letter, word count and length,
seeded per card+reps), a click reports `omnia:word_mastery:score:…:<card_id>`; **cued** = the
cue field with the answer masked in any inflection and through apostrophes/French elision
(shared `core.lang` de-inflector) or the letter hint `g___ u_`, plus Show answer; **produce** =
a box whose Enter sends `omnia:word_mastery:check`, compared in Python (case/space/punctuation
folded; spellings separated by `;` or a spaced `/`, never by a comma) and staged through the
same path as a template score; Enter on an empty box is "I don't know" (0/1). The card is
turned over by `omnia:word_mastery:flip:<card_id>`, honoured only from the reviewer, on the
question side, for that card (`anki_compat.reviewer_reveal_answer`, which reads Anki's typing
box first). A card whose front has `{{type:}}` gets no second box; a choice fills `#typeans`
only when that box asks for the answer field. A card type whose template reports its own
score never gets the panel. Fewer than 3 distractors falls back to the nearest other supported
format. (3) **Auto Flip:** its runtime service gains `hold_question(card_id)` (ADR-019
capability), reusing the stop-but-keep-the-side hold of the media watcher; Memory Stages calls
it whenever it draws a choice or a typing box, so the question timer never flips (and the
answer timer never grades Good, unmeasured) while the learner answers. The hold ends with the
answer. (4) Settings dialog: per note type an *Answer overlay* group (switch + three field
combos, cue/choices greyed out without an answer field) and an *Overlay* column per card
template; a live *Check of this note type*; on Save every chosen note type is checked
(`setup_checks.py`: no Truth/Core, untyped Truth in an Auto-Flip deck unless the overlay asks on
it, Relation card that asks the main question, answer field missing/empty >20 %, choices
unreadable >20 %, cue = answer, cue/choices field missing, overlay on a cloze note type, overlay
on a card type that runs its own quiz). Only note types added or changed in this dialog session
block the save (*Save anyway* / *Go back*); the others are listed for information. The edit is
saved through the pure, tested `config.OverlayEdit.merge_onto`. EN/VI help pages for the five
new settings + an `answer_overlay` glossary term. (5) `core/lang/card_template.py`: the one
`{{type:...}}` reader, used by `anki_compat.note_type_typed_template_names`, the setup check and
the overlay. New `anki_compat`: `note_type_template_sources`, `note_type_is_cloze`,
`note_type_template_deck_ids`, `note_type_field_values` (cuts the asked fields in SQL with the
backend's `field_at_index`), `card_note_fields`, `reviewer_reveal_answer`.
**Why:** Memory Stages only computed stage/format and left the question UI to each template's
own JS and special fields, which an ordinary note type does not have. Choosing a few fields now
gives any note type choice/cued/produce questions, and setup mistakes are named.
**Files:** `src/omnia/plugins/word_mastery/{quiz,overlay,overlay_settings,answer_overlay,
setup_checks}.py` (new), `src/omnia/plugins/word_mastery/{__init__,config}.py`,
`src/omnia/plugins/auto_flip/__init__.py`, `src/omnia/core/lang/card_template.py` (new),
`src/omnia/core/anki_compat.py`,
`src/omnia/gui/word_mastery/{overlay_editor.py,web/overlay.css,web/overlay.js}` (new),
`src/omnia/gui/word_mastery/{dialog,fields,help_en,help_vi}.py`,
`docs/guidance/memory-stages/README.md`, `config/features.example.toml`; tests
`tests/plugins/word_mastery/{test_quiz,test_overlay,test_overlay_plugin,test_setup_checks}.py`
(new), `test_mastery_settings.py`, `test_settings_dialog.py`,
`tests/plugins/auto_flip/test_auto_flip.py`, `tests/core/{test_anki_compat,test_card_template}.py`.
**How to verify:** `pytest tests/plugins/word_mastery tests/plugins/auto_flip tests/core -q`; in
Anki: *Memory Stages → Configure…* → a note type → *Answer field* = the field to recall → Save
→ review a new card of it: four buttons under the card; a click marks it and flips; Grading
Status shows the quiz grade; with Auto Flip on (Ctrl+J) the question waits for the click.
**Notes / rollback:** **The overlay's produce is an exact match after normalising** (case,
spaces, punctuation): a typo is wrong and grades Again, where Typing Accuracy grades a near
miss by its character ratio (Hard). Measured at 100 000 notes (Anki 25.09's Python, M-series
Mac): reading the answer field with `field_at_index` 60 ms for short notes / 216 ms for ~2 KB
notes (the whole `flds` column: 35 / 407 ms); indexing the pool ~220 ms, done off the main
thread on enable and after each review session (built on the spot only if not ready yet); per
choice card ~0.07 ms median (0.08 ms p95) for options + order + payload. Auto Flip's deck gate
is restated in `AutoFlipDecks` (ADR-019/027) and pinned to `auto_flip.logic.effective_delays` by
a test. A note added mid-session is not a distractor until the next session. Panel labels are
English, like every other reviewer label. `typed_accuracy` still has its own `"{{type:" in
front` test (not changed here). Rollback: clear the answer field (or untick *Draw the overlay*)
per note type; nothing else changes without it.

---

## 2026-12-03 — Note types are added from a search box, not ticked in a list of all of them

**What:** Memory Stages, Note Maintenance and Word Lookup used to list EVERY note type of the
collection with a checkbox, so the learner scrolled and hunted to tick one. One shared widget now
replaces all three: `NoteTypePicker(QWidget)` (`gui/note_type_picker.py`) is an editable dropdown with
a case-insensitive contains filter over the note types not yet chosen (click, Enter, or Add), above a
list of only the chosen ones, each with a × to remove it; selecting a row drives the dialog's
right-hand editor as before. A chosen note type the collection lacks stays listed, in italics, marked
"not in this collection". The decisions (what the search offers, what typed text resolves to, the list
order, which names are missing) live in the Qt-free `NoteTypeSelection` (`gui/note_type_selection.py`)
so they unit-test headless; `PickerTexts` carries the strings, so Memory Stages passes EN or VI.
**Why:** a collection with dozens of note types made the tick-list slow to use, and the learner asked
for the same search-then-add pattern everywhere a dialog picks note types.
**Files:** `src/omnia/gui/{note_type_picker,note_type_selection}.py` (new),
`src/omnia/gui/{word_mastery/dialog,note_maintenance/panel,word_lookup/dialog}.py`,
`src/omnia/gui/word_mastery/help_{en,vi}.py`, `docs/guidance/memory-stages/README.md`,
`tests/gui/{test_note_type_selection,test_note_maintenance_dialogs,test_word_lookup_profiles,aqt_stubs}.py`,
`tests/plugins/word_mastery/test_settings_dialog.py`.
**How to verify:** `pytest tests/gui/test_note_type_selection.py tests/gui/test_note_maintenance_dialogs.py
tests/gui/test_word_lookup_profiles.py tests/plugins/word_mastery/test_settings_dialog.py -q`; manually:
open any of the three dialogs, type part of a note type's name, press Enter.
**Notes / rollback:** Saved config is unchanged in keys and shape (ADR-010); Memory Stages and Note
Maintenance save byte-identical values for the same choices (pinned). Word Lookup used to drop a stored
note type the collection lacks on every save; it now keeps it. Smart Notes (single dropdown), the Sync
offer (chips) and deck pickers were not this pattern and are unchanged.

---

## 2026-12-03 — Word Mastery shown as "Memory Stages"; per-note-type supported question formats

**What:** (1) The `word_mastery` plugin is now displayed as **Memory Stages**: plugin `name`,
description and tooltip, the settings dialog (EN/VI title, heading, intro, warnings), the undo
step label ("Omnia: Memory Stages"), the grading-status label (it uses `plugin.name`), Sample
Library's messages, `docs/ankiweb.md`, the guide index, the grading-status and sample-library
guides, the AnkiVocabulary sample guides (EN/VI) and `config/features.example.toml`. The guide
moved to `docs/guidance/memory-stages/README.md` (no stub left at the old path: no test or
in-repo link pointed there) and gained "Use it for any note type": what is and is not required
(no special field; FSRS or the SM-2 interval fallback; ticking the note type and giving roles),
the three formats defined with one example each, a fully worked Phrasal Verbs note type (roles,
week-by-week stages/formats/unlock/hold-back with R values from the decay-0.15 curve) and a
minimal template snippet that switches its hint by `format`. Dialog texts dropped the
AnkiVocabulary card names from their generic definitions ("Relation cards: unlock & hold-back").
(2) New optional per-note-type key `word_mastery.note_types.<name>.formats` (list of
"choice"/"cued"/"produce"; absent = all three). `logic.SupportedFormats.fit` maps the format
memory suggests to the nearest supported one (up from choice, down from produce, the easier one
on a tie, the only one when one is ticked). `window.omniaMastery` gains `format_wanted` (what
memory alone suggests); `format` is now always a supported one. The dialog draws a "Formats
these cards can show" checkbox row under each note type's templates (the last one cannot be
unticked), linked to a new `supported_formats` glossary entry in EN and VI.
**Why:** Learners read the old name and docs as tied to the AnkiVocabulary note type, though the
mechanism (stages, formats, gated relation cards) is generic. And a template that cannot draw a
format (no options list) was still told to ask in it.
**Files:** `src/omnia/plugins/word_mastery/{__init__,logic,config,sweeper}.py`,
`src/omnia/gui/word_mastery/{dialog,help_en,help_vi}.py`,
`src/omnia/plugins/sample_library/{library,installer}.py`, `config/features.example.toml`,
`docs/ankiweb.md`, `docs/guidance/{README.md,memory-stages/README.md,grading-status/README.md,
sample-library/README.md}`, `samples/ankivocabulary/guide{,.vi}.md`; tests in
`tests/plugins/word_mastery/{test_mastery_logic,test_mastery_settings,test_mastery_plugin,
test_settings_dialog,test_score_grading}.py`, `tests/plugins/sample_library/test_bundled_samples.py`,
`tests/core/test_web_injector.py`.
**How to verify:** `pytest tests/plugins/word_mastery -q`; in Anki, *Tools → Omnia* shows the
**Memory Stages** tile; *Configure…* → select a note type → untick *choice* → a new card of that
note type reports `format: "cued"`, `format_wanted: "choice"` in `window.omniaMastery`.
**Notes / rollback:** Display rename only. The id `word_mastery` (config section, enable-map
key), the pycmd prefix `omnia:word_mastery:`, `window.omniaMastery`, the `omnia:mastery` event,
the payload keys and the custom-data keys `omwl`/`omws` are unchanged: they are persisted or
template contracts (ADR-010/026). `format_wanted` is append-only (ADR-026). Older Omnia builds
keep the new `formats` key (PersistedModel + merge-on-edit) and ignore it. Code identifiers and
docstrings still say "word mastery" (the package name); only learner-facing text changed.

## 2026-12-03 — Grading Status: a reviewer label saying which features grade the card, and why

**What:** A new default-on plugin `grading_status` (Grading group) draws a small pill in a corner
of the reviewer's card webview: on the question side the active graders ("⚖ Auto-flip Good ·
Typing · Overdue") plus "Last card: Hard by Overdue Guard" when a grader decided the previous
card; on the answer side the outcome of a non-destructive preview fold ("→ Hard by Overdue
Guard"); hover/click opens a panel with each grader's state and one-line reason. With no grader
on and no previous card to report the label is taken off the page. Settings: `position`
(top_right default, top_left, bottom_right, bottom_left; unknown values drawn top-right; the top
corners start 44px down, below Anki's flag and mark star; bottom-right clears Auto Flip's ring)
and `compact` (icon only). The ease pipeline (ADR-003 seam) gains an optional
description API: `GraderStatus` value object, `add_describer`/`remove_describer`/`describe_all`
(priority order, a failing describer is logged and skipped), `add_status_listener` /
`announce_status_change` (for grades that land after the card is drawn), and every fold is now
traced (`trace_ease` -> `EaseDecision` with `steps`, `yielded`, `decided_by` = the last step
that changed the ease or measured it; `EasePipeline.decide`, whose `ease_max` defaults to the
card's answer-button count via the one `anki_compat.answer_button_count` shim — the pipeline's
private copy is gone). Merged with the answer-side guard from the grading-guide PR: the whole
fold runs only when `reviewer.state == "answer"`, with no "any transformers?" shortcut, and
records `last_decision` inside that gate before the next card shows; `reviewer_will_end` clears
it. `fold_ease`/`compute_ease` keep their signatures. `WebInjector._dynamic_js` now isolates
each provider (one failing plugin no longer removes the others' per-card JS). Describers:
typed_accuracy (typing box or not, band result once measured — the ratio is kept beside the
staged ease), word_mastery (quiz score measured / waiting on a template that sends the compact
score message / not listed), overdue_guard (`OverdueRule.status`: late vs. interval, Hard or
Again), auto_flip (`FlipState`: paused, off for the deck, cancelled by Enter, will grade Good;
`presses=3` so the verdict can credit it). typed_accuracy, word_mastery and auto_flip (Ctrl+J,
Enter cancel) announce changes; typed_accuracy and word_mastery also announce when a new
question clears a stale measurement, and drop it on `reviewer_will_end`. The status bus replaces
the `display_interval.interval_label` service: display_interval listens with
`add_status_listener`, and the two duplicated `_refresh_interval_label` lookups are gone.
overdue_guard asks the scheduler for Hard's interval only for an overdue card. New shims:
`anki_compat.card_template_sources`, `answer_button_count`.
**Why:** with several graders on, a learner could not tell why a card was graded Hard or Good.
**Files:** `src/omnia/core/reviewer/{ease_pipeline,web_injector}.py`, `src/omnia/core/anki_compat.py`,
`src/omnia/plugins/grading_status/{__init__,config,logic}.py`,
`src/omnia/gui/grading_status/web/{pill.css,pill.js}`, describers in
`src/omnia/plugins/{typed_accuracy,word_mastery,overdue_guard,auto_flip}/`,
`src/omnia/plugins/display_interval/__init__.py` (status-bus listener),
`config/features.example.toml`, `docs/ankiweb.md`, `docs/guidance/grading-status/README.md`,
tests under `tests/core/` and `tests/plugins/{grading_status,typed_accuracy,word_mastery,overdue_guard,auto_flip}/`.
**How to verify:** `pytest tests/core/test_ease_pipeline.py tests/plugins/grading_status -q`; in
Anki, turn on Overdue Guard + Typing Accuracy, review an overdue typed card: the pill lists
"Typing · Overdue", the answer side reads "→ Good by Typing Accuracy" once typed (Overdue Guard
"steps aside" in the panel), the next question shows "Last card: …".
**Notes / rollback:** the pill's REMOVE script names the web injector's style id
(`omnia-style-grading_status`), pinned by a test. A grade Auto Flip pressed is attributed only on
the answer-side preview; the recorded last decision cannot tell a timer's Good from a button.
The seam extension is recorded as ADR-028 (written by the main session). Rollback = revert the listed files; a stored `grading_status`
section is then an unknown key kept by ADR-010.

## 2026-12-03 — Settings popovers: always on top, inside the window, and structured

**What:** The (i) popover on each settings card is now (1) painted above every other card — the
hovered/focused card and its text column rise to `z-index: 2` (still under the sticky header);
(2) placed by `placeTip` in `settings.js`: below the icon, else above it (stopping at the sticky
header), else *pinned* inside the window (may cover its own icon; arrow hidden), nudged
sideways via `--tip-dx` so it never leaves the window's edge; its body scrolls only when the
window is shorter than the popover; (3) `display: none` while closed, so a long closed popover
no longer stretches the page into empty scroll space. `FeaturePlugin.tooltip` stays a plain
string, rendered by `settings_html.render_tip` from a tiny escaped markdown subset (a
`**Heading**` line, `- ` bullets, paragraphs, inline `**bold**`). Every plugin's tooltip was
rewritten to the same sections — **What it is**, **What it does…**, **Example**, optional
**Tips** / **Terms** — and Auto Flip, Display Interval and Smart Notes got one for the first time.
**Why:** A learner reported the Word Mastery popover drawn under the Audio Speed card (every
card's text layer sat at the same z-index, so the later card won; the hover `transform` made the
card its own stacking context), and that the popovers were unreadable paragraph blobs.
**Files:** `src/omnia/gui/settings_html.py` (`render_tip`, `_tip_html` → div + `.omnia-tip-body`),
`src/omnia/gui/web/settings.css`, `src/omnia/gui/web/settings.js` (`placeTip`),
`src/omnia/core/plugin.py` (tooltip comment), every `src/omnia/plugins/*/__init__.py` tooltip,
`tests/gui/test_settings_html.py` (`TestTipMarkup`, `TestEveryPluginTooltipIsStructured`, asset
guards).
**How to verify:** `pytest tests/gui/test_settings_html.py -q`; open Tools → Omnia, open each
category and hover each (i) — the whole popover is visible and on top, at 720×620 and larger.
**Notes / rollback:** `:has()` would key the lift to the popover alone but is above the
QtWebEngine floor (`tests/gui/test_css_floor.py`). The structure test rejects unknown headings
and "•" bullets, so a new plugin's tooltip must use the same sections. Tooltip facts were checked
against each plugin's code; the old Typing Accuracy text ("Overdue Guard may cap it") was stale —
Overdue Guard leaves a measured grade alone.

---

## 2026-12-03 — Grading reviewed end to end; a question-side key press no longer eats a staged grade; AnkiVocabulary 1.1.0

**What:** (1) The ease pipeline's `_answerCard` wrap folds the transformers only while the
reviewer shows the answer side (`reviewer.state == "answer"`); any other call is passed to Anki
untouched. (2) Word Mastery's `slow_answer_ms` default is 60000 (was 12000). (3) The
AnkiVocabulary sample ships the learner's v12 templates and CSS (≈ / ≠ line, ≈≠ audio toggle,
rotating overlapping synonym/antonym walk, multi-answer choice blanks, wordweb back with the
synonyms top-left facing the antonyms and the note under Example 1), a new user tool
`relation-audio-pack` with its `Synonyms (audio)` Smart Notes row (one shared `_ow-<word>.mp3`
per synonym/antonym), version 1.1.0. (4) Both sample guides gain "How your answers are graded":
the order the four grading features act in, a card × round matrix, edge cases, and a
recommendation (Typing Accuracy on for mean2word, the yardstick card; semi-auto for wordweb).
**Why:** The learner asked how Again/Hard/Good/Easy is decided when several plugins are on. The
review found that Anki's answer keys stay bound on the question side and land in the wrapped
`_answerCard`, which Anki then ignores — but the wrap had already folded with `apply=True`, so a
transformer CONSUMED its staged grade. A wordweb quiz reports its score before the card flips
(0.9–2.2 s later), so a 1–4 press in that window turned the real answer into an unmeasured Good
that Overdue Guard could then cap. 12 s was too short for a multi-blank, multi-answer quiz.
**Files:** `src/omnia/core/reviewer/ease_pipeline.py`, `tests/conftest.py` (`FakeReviewer.state =
"answer"`), `tests/core/test_ease_pipeline.py`, `src/omnia/plugins/word_mastery/grading.py`,
`config/features.example.toml`, `tests/plugins/word_mastery/test_score_grading.py`,
`samples/ankivocabulary/{note_type.json,smart_notes.json,manifest.json,guide.md,guide.vi.md,
tools/relation-audio-pack.py}`, `tests/plugins/sample_library/test_bundled_samples.py`,
`docs/guidance/word-mastery/README.md`.
**How to verify:** `pytest tests/core/test_ease_pipeline.py tests/plugins/word_mastery
tests/plugins/sample_library -q`; in Anki, on a wordweb choice round, answer the last blank and
press 3 before the card flips: the card is still graded from the quiz score.
**Notes / rollback:** ADR-010: a stored `slow_answer_ms` (e.g. 12000) is kept. The Word Mastery
help texts (`gui/word_mastery/help_en.py` / `help_vi.py`) still use "slower than 12 s" in an
example and were left for the open settings-UI PR. A `reviewer_will_answer_card` filter that
cancels an answer (another add-on) still consumes the staged grade — not reached by Omnia.
Rollback: revert the three-line guard in `EasePipeline.install`.

## 2026-12-03 — Word Mastery: unlocked relation cards go to the front of the new-card queue; `reps`/`lapses` for templates

**What:** When a sweep releases relation cards (unsuspend + mark unlocked), the ones still new
are also moved to the front of the new-card queue (positions 0, 1, … in release order, no other
card shifted), inside the release's own undo step. New setting `release_to_front` (default
true, ADR-010; off = the old behaviour). A one-off catch-up moves every card released before
this existed (marked unlocked, still new, not suspended by the user) to the front on the first
FULL sweep with the option on; per-note sweeps never run it. It is tracked by an internal
config flag `front_catch_up = {done: true}` (per collection, synced) rather than a third
custom-data key (ADR-026's 100-byte budget) or a position heuristic (a "behind the median"
rule would keep pulling forward a card the user moved back on purpose). Core seam:
`anki_compat.apply_card_changes` gained `to_front=` (`col.sched.reposition_new_cards(...,
starting_from=0, step_size=1, randomize=False, shift_existing=False)`).
**Why:** relation templates are added to thousands of existing notes, so Anki gives their cards
positions at the END of the new queue; a released card then sat behind every other new card and
the learner never met it while studying the word's core cards.
**Files:** `src/omnia/core/anki_compat.py`, `src/omnia/plugins/word_mastery/{logic,sweep,sweeper,
config,__init__}.py`, `config/features.example.toml`, `docs/guidance/word-mastery/README.md`,
`tests/core/test_anki_compat.py`, `tests/plugins/word_mastery/{mastery_fakes,test_relation_sweep,
test_collection_sweeper,test_mastery_logic,test_mastery_plugin,test_mastery_settings}.py`.
**How to verify:** `pytest tests/plugins/word_mastery tests/core/test_anki_compat.py -q`.
Real backend (Anki 25.09.2's Python, throwaway collection): 30 notes, a Synonym template added
afterwards (cards of reviewed notes land at positions 31-33); a sweep releases them to 0-2,
leaves the other new cards at 4-30, and one undo reverts the release and the move together.
**Notes / rollback:** the backend repositions only NEW-type cards (suspended/buried included)
but gives every passed id a slot, so only new cards are passed. Cards released while the option
is off are not caught up when it is switched back on (ponytail note in `_caught_up`). Rollback:
set `release_to_front = false`; positions already moved stay where they are.
**Also in this change:** `window.omniaMastery` gains `reps` and `lapses` (the shown card's own
Anki counts, ints; appended per ADR-026, no existing key changed), so a relation template can
rotate which synonym/antonym it asks by showing count instead of by calendar day.

## 2026-12-03 — Word Mastery settings: grouped sections, learner units, EN / VI help popups

**What:** The Word Mastery dialog is redrawn: an EN / VI switch and a Glossary button in the
header; note types beside their templates' roles with a short explanation of the roles; the
thresholds in five titled sections (Stages, Question format, Relation cards, Grading, Templates)
in two columns, label left, control right. Numbers are shown in the learner's units with a dot
whatever the locale (85 %, 3 pts, 21 days, 12 s, 10 words) and stored exactly as before;
`ShownValue` writes an untouched value back as it was read. Every setting's name is a link
opening a non-modal help window (What it is · What it changes · Example · Terms used); term
links open glossary entries (26 terms), with Back. The texts live in pure modules: `help_en.py`
/ `help_vi.py` (data), `help_content.py` (`HelpBook` renders Markdown for `QTextBrowser`;
"Terms used" is derived from the term links in the text) and `fields.py` (sections, `Unit`
conversions). The language is remembered in Word Mastery's OWN new key
`word_mastery.help_language` (`HelpLanguage`), not read from `sample_library.guide_language`:
the two plugins switch on independently and a cross-plugin read would be another restated
contract to pin (ADR-027) for a one-click preference.
**Why:** learner feedback: a long centred column of terse spin boxes, help only as tooltips that
ran off the window, decimals shown as `4,00` next to `0,85`, and no explanation of the terms
(stability, retrievability, hysteresis, truth/relation card, ...).
**Files:** `src/omnia/gui/word_mastery/{dialog,fields,help_content,help_en,help_vi}.py`,
`src/omnia/plugins/word_mastery/config.py` (`help_language`), `config/features.example.toml`,
`docs/guidance/word-mastery/README.md`, `tests/plugins/word_mastery/test_settings_dialog.py`.
**How to verify:** `pytest tests/plugins/word_mastery -q`; in Anki, Tools → Omnia → Word
Mastery → Configure…: click a setting's name (help opens beside the dialog), follow a term, Back,
Glossary; switch VI, reopen (kept); Save without edits writes every value back unchanged.
**Notes / rollback:** the examples quote R values computed with decay 0.15; a changed default in
`config.py` must be changed in both text modules. The dialog no longer uses
`ConfigFieldEditor` (it needed suffixes, unit conversion and the C locale). Rollback = revert the
listed files; a stored `help_language` is then an unknown key kept by ADR-010.

## 2026-12-03 — Sample Library polish: card names, bilingual guides, "already in your collection"

**What:** AnkiVocabulary's card types are renamed `word2mean` / `mean2word` / `wordweb` (note
type, manifest roles + recommended setup, guide, tests; the template HTML only names them in
JS comments, left as exported). The Tools-menu entry is gone; the library opens only from its
tile's Configure (the settings grid has no per-plugin button label, so it stays "Configure…").
Manifests gain an optional `guides` map (`{"en": "guide.md", "vi": "guide.vi.md"}`; `guide`
stays the English one for older manifests; two-letter codes; paths must stay inside the
folder) and both samples ship a Vietnamese guide; the dialog has an EN / VI switch remembered
in `sample_library.guide_language` (a sample without that language shows English). A
same-name note type that has every sample field and card type (exact names) is now **In your
collection** (Update offered; **Mark as installed** writes the install record without touching
the collection, fingerprinting only tools already byte-identical to the sample's); one that
does not match reads **Another note type uses this name**, with a tooltip on the choices. The
AnkiVocabulary guide gained "How Omnia measures memory" (S, R, the mean2word yardstick, the
format/stage/unlock numbers, a worked S = 30 example); Word Mastery's user guide got the same
example.
**Why:** learner feedback: the sample's card names did not match theirs, the extra menu entry
was unwanted, they wanted the guide in Vietnamese, and their own (source) note type showed the
confusing "Name in use".
**Files:** `samples/ankivocabulary/{note_type,manifest}.json`, `samples/*/guide.vi.md`,
`samples/ankivocabulary/guide.md`, `src/omnia/plugins/sample_library/{__init__,catalog,config,
ledger,library,note_type}.py`, `src/omnia/gui/sample_library/dialog.py`,
`docs/guidance/{sample-library,word-mastery}/README.md`, `tests/plugins/sample_library/*`.
**How to verify:** `pytest tests/plugins/sample_library -q`; in Anki, Tools → Omnia → Sample
Library → Configure…: switch EN / VI, reopen (choice kept); a collection holding the exported
AnkiVocabulary shows "In your collection" → Mark as installed → "Installed".
**Notes / rollback:** the sample version stays 1.0.0 on purpose: a bump would offer an Update
that, under the old card names, ADDS three new card types (an update never renames or deletes).
`SampleStatus.NAME_TAKEN` keeps its member name; only its label changed.

## 2026-12-02 — Sample Library: ready-made note types with study guides (new plugin)

**What:** A new `sample_library` plugin (group Editing, **on by default** through a new generic
`FeaturePlugin.enabled_by_default` — the collection-backed config never reads
`omnia.example.toml`, so `ConfigRepository.is_enabled` now falls back to the class attribute
when no `enabled` is stored — read via `__fields_set__`, so a table holding only a newer key
still falls back; a stored toggle still wins). It ships SAMPLES as repo-root data,
`samples/<id>/` (manifest.json, note_type.json, smart_notes.json, tools/*.py, guide.md),
assembled next to the package by `install_addon.py` (`SIBLING_LINKS`) and `build_addon.py`
(`samples/` in the archive). Two samples: `ankivocabulary` (the 57-field AnkiVocabulary note
type with **Word first** and Note ID last — Anki refuses a note whose first field is empty —, 3
templates, CSS, its Smart Notes entry, 4 user tools, Word Mastery roles, recommended setup, a
learner-facing study guide that marks what needs Word Mastery) and a hidden placeholder `interview-speaking` (guide only,
install disabled). The dialog (*Tools → Omnia · Samples & study guides…* or Configure) lists
samples with a status badge (Not installed / Installed / Update available / **Tools missing on
this computer** / Name in use / Coming soon), Install / Update / **Install tools**, and renders
the guide with `QTextBrowser.setMarkdown`. The install record syncs but tools are per-device
files, so status checks this computer's tools folder; "Install tools" copies tools only (no
collection op) for a computer that got the sample by sync. Install = plan,
then ONE `CollectionOp` with a custom undo entry (`add_custom_undo_entry` → `merge_undo_entries`):
create the note type through Anki's constructors, or — when the name is taken — update it in
place (add missing fields, rewrite shared templates + CSS, add missing templates, never delete a
field/template/note, keep the sort field; the plan always states a CSS replacement, new cards
for N existing notes, and new fields the templates render blank; a case-only name clash is
refused; the confirmation defaults to No) or install a copy `<name> (Omnia sample)`. A backend
failure mid-op merges and undoes the step, leaving no half-install and no empty undo entry. The Smart
Notes entry merges into `omnia:smart_notes` as RAW JSON (an existing — or stale — entry gets
the sample's rows, keeping the user's provider/model/voice; unknown keys survive). Then, on the main
thread: tools are copied with fingerprint-based conflict detection (`.bak` on replace), Word
Mastery roles are written into the `word_mastery` section via `ConfigRepository` (no import),
and the install is recorded in the plugin's own `installed` map. `SampleExporter` (developer aid,
debug console) writes a collection's note type back out as a sample folder, byte-identical on an
unchanged round trip (verified against a real Anki 25.09 collection); it clears decks and graph
layout, blanks non-public providers (`custom:`, the self-hosted slot) with their model/voice, and
refuses cloze note types.

**Why:** A learner's rich vocabulary note type could not be moved to another machine, or handed
to a new user, without rebuilding it by hand; and there was no place inside Omnia that explained
how its cards are meant to be studied.

**Files:** `src/omnia/plugins/sample_library/` (`__init__.py`, `config.py`, `catalog.py`,
`note_type.py`, `installer.py`, `smart_notes_entry.py`, `tools.py`, `ledger.py`, `library.py`,
`exporter.py`), `src/omnia/gui/sample_library/dialog.py`, `src/omnia/plugins/__init__.py`,
`src/omnia/core/plugin.py` + `core/config/repository.py` (`enabled_by_default`), `samples/`,
`scripts/install_addon.py`, `scripts/build_addon.py`, `pyproject.toml` +
`.pre-commit-config.yaml` (samples/ excluded from black/isort/ruff: shipped tools are verbatim
data), `docs/ankiweb.md`, `docs/guidance/README.md`, `docs/guidance/sample-library/README.md`;
tests in `tests/plugins/sample_library/` (catalog, merge, tool copy, installer, install record,
exporter round trip, shipped samples vs Smart Notes' own model + tool loader, plugin shell),
`tests/core/test_config.py`, `tests/scripts/test_install_addon.py`,
`tests/scripts/test_build_addon.py`.

**How to verify:** `pytest tests/plugins/sample_library tests/core/test_config.py
tests/scripts -q`; in Anki: *Tools → Omnia · Samples & study guides…* → AnkiVocabulary →
Install → the note type appears with 57 fields / 3 card types, *Edit → Undo* removes it in one
step.

**Notes / rollback:** Plugins may not import each other (ADR-019), so three Smart Notes contracts
(`omnia:smart_notes`, the `user:` prefix, the slug regex) are restated in `smart_notes_entry.py`
and pinned to Smart Notes' definitions by tests. Word Mastery is not on main yet; the roles land
in `word_mastery.note_types` (`{enabled, core_templates, truth_templates, relation_templates}`,
the shape that plugin's `NoteTypeMap` reads) and lie dormant until it ships. Newly written tools
need an Anki restart (Smart Notes loads `user_files/tools` on enable) — the report says so.
Tools, roles and the install record are not part of the undo step. To refresh the shipped
sample: run `SampleExporter` in the debug console, bump `version` in its manifest. Rollback:
revert the branch; installed note types are ordinary note types and stay.

---

## 2026-12-02 — Word Mastery: templates and relation cards follow current recall, not the interval

**What:** New plugin `word_mastery`. (1) Both review sides get `window.omniaMastery` (prepended via
`card_will_show`, plus an `omnia:mastery` event): the card's stage (meaning/usage/transfer), a
question `format` (choice/cued/produce), R and S, the word's stage/R, the truth card's stage/R and
`auto_flip_active`. (2) For configured note types, relation templates are locked (suspend + card
custom-data mark `omwl: locked`) until the word's truth card has S >= 21 d and R >= 0.85, released
within a daily cap (10 words per collection day, strongest first, count kept in the plugin's
config) and marked `omwl: unlocked`, and held back (manual bury, today only) when the word is
shaky. Fresh cards from a newly added relation template are adopted on the first sweep. Sweeps run
in a `CollectionOp` on profile open, after sync, and after answering a core/truth card (that note
only); one undo step per sweep, and a post-answer sweep joins the answer's own undo step.
(3) A template can report `omnia:word_mastery:score:<correct>:<total>:<ms>`; an ease transformer
(priority 110, `MeasuredEase`) grades from it: all → Good (Hard if slower than 12 s), some → Hard,
none → Again. Works under Auto Flip's timed Good.

**Why:** Templates switched emphasis on a static interval, which treats a word abandoned for weeks
as well known. Retrievability falls during a break; the interval does not. Auto-flipped cards are
graded Good by a timer, so the typed "truth" card speaks for the word.

**Design reasoning:** Pure rules in `logic.py` (FSRS-6 curve, default decay 0.5 = FSRS-4.5;
`MasteryPolicy` with a 0.03 hysteresis margin anchored on the stage last shown, stored as
`omws` in card custom data; `FormatPolicy`; `WordMastery` truth-then-weakest-core; `RelationGate`
with unlock bar 0.85 above hold bar 0.80), planning in `sweep.py` (`SweepPlanner`, `Mark`,
`UnlockBudget`), grading in `grading.py`; glue in `sweeper.py`. Locks are marked so a card the
user suspended (no mark) is never touched; released cards keep an `unlocked` mark so they are never
relocked and the cap counts a word once. Switching the plugin off (flag already false in
`on_disable`) clears every mark and unsuspends what it locked; profile close/reload keep them.
New generic core helpers: card memory/queue/custom-data/undo-batch shims and `run_collection_op`
in `anki_compat`; `parse_message` accepts the compact `omnia:<plugin>:<op>[:args]` form for
hand-written template `pycmd`; auto_flip publishes `auto_flip.runtime` (`grades(card)`) through
`core.services`. With the shipped thresholds `demote_below`/`reset_below` are subsumed by the
stage gates (0.80/0.85 > 0.70); they act when a gate is set lower.

**Files:** `src/omnia/plugins/word_mastery/{__init__,config,logic,sweep,sweeper,grading}.py`,
`src/omnia/gui/word_mastery/{__init__,dialog}.py`, `src/omnia/core/anki_compat.py`,
`src/omnia/core/reviewer/web_injector.py`, `src/omnia/plugins/auto_flip/__init__.py`,
`src/omnia/plugins/__init__.py`, `config/{omnia,features}.example.toml`, `docs/ankiweb.md`,
`docs/guidance/word-mastery/README.md`; tests in `tests/plugins/word_mastery/` (new),
`tests/core/test_anki_compat.py`, `tests/core/test_web_injector.py`,
`tests/plugins/auto_flip/test_auto_flip.py`, `tests/plugins/test_config_schema.py`,
`tests/conftest.py` (`sync_did_finish` stub).

**How to verify:** `pytest tests/plugins/word_mastery -q`; in Anki, tick a vocabulary note type in
Tools → Omnia → Word Mastery → Configure, set relation templates, and check the Browser for
`has-cd:omwl` after a couple of seconds.

**Review fixes (same branch):** a score is accepted only from the reviewer's own webview for
the card it shows (`context is mw.reviewer`, optional `card_id` 4th arg checked against
`window.omniaMastery.card_id`); sweeps query `mid:<id>`, never the glob `note:"<name>"` that also
matched look-alike note types; the post-answer undo target is captured at answer time and joined
only while still on top (mixed coalesced batches get their own step); session lapses expire at
`day_did_change` and when a review card is answered Good again; day-learning cards count as due by
day; absent vs explicit-empty `core_templates`/`truth_templates` are distinct; custom-data keys
renamed to `omwl`/`omws`; hook handlers never raise. Recorded in ADR-026 (templates as bridge
clients, per-card custom-data state, two measured transformers: later priority wins).

**Notes / rollback:** Disable the plugin from the settings tile to unsuspend everything it locked
before removing it. The settings dialog is a bespoke Qt dialog (not covered by headless tests).
Debt: other read-only callers still build `note:"<name>"` searches (smart_notes, `anki_compat.random_note_of_type`)
and share the glob hazard. **Follow-up:** typed_accuracy and word_mastery each stage a "measured
grade that arrives after the answer is shown" (a per-card dict, popped on apply, cleared on the
next question, plus the display_interval refresh); fold them into one shared ease-pipeline seam.

## 2026-12-02 — Smart Notes: clip feedback tooltips + generation-status tags and field

**What:** A clipper batch now announces itself ("Omnia: generating 1 clipped note “cat”…" /
"… N clipped notes…"), and its closing summary stays up 12 s when anything failed, was blocked,
errored or was cancelled (5 s when clean) — via `anki_compat.show_tooltip(text, period_ms=None)`,
which gained the optional period. Every write-back path — the batch (gateway, Browser, sidebar),
the editor ✨ button, review pre-generation and the clipper / review-edit regeneration — records
the run's `GenerationStatus` through ONE shared `GeneratedNoteWriter` (`integration/notes.py`),
inside the update it already makes: `omnia::gen::failed` (a field's chain errored, or the whole
note broke — then the blocked tag is left alone) and `omnia::gen::blocked`. Only a run that
judged the whole note (`judges_whole_note`: every generatable field attempted or already filled)
may CLEAR tags; a partial one only adds them and writes `partial:` in the status line. An
"unproductive" chain is not a failure (`kind == "error"` is decided once, in
`GenerationStatus.of`). While reviewing (review-edit refresh, review pre-generation) a write that
would only change the status is skipped, so the card is not redrawn for a tag. Opt-in
`gen_status_field` (default off; absent key = off) also writes a one-line verdict into an
`Omnia (gen status)` field (matched case-insensitively) when the note type has it. The settings
save offers that field — all missing note types when the option is first ticked, else the note
type just saved — behind one question that warns about the one-way full sync, and adds it off
the UI thread in one `CollectionOp` (`anki_compat.add_field_to_note_types`). The field is never a
target (`generatable_fields`), never an input (`smart_field_names` in every controller and in a
whole-note regeneration; `interpolate` renders `{{Omnia (gen status)}}` as empty) and never a
review edit (`FieldEdit.between`).

**Why:** Clipped words generated invisibly in the background, the summary tooltip vanished in
~3 s before its "blocked — missing prerequisites" detail could be read, and nothing on a note
recorded that it did not fully generate, so incomplete notes could not be found later.

**Files:** `src/omnia/plugins/smart_notes/gen_status.py` (new, pure: verdict, scope, tags,
status text, field lists, which note types need the field), `integration/notes.py`
(`GeneratedNoteWriter`), `integration/batch.py` (`_NoteOutcome.status` is the single verdict;
counts derived from it; `_mark_status` returns a status-only write), `integration/regen.py`,
`integration/review.py`, `plugins/smart_notes/__init__.py` (editor), `integration/gateway.py`,
`config.py`, `engine/staleness.py`, `engine/interpolation.py`, `core/anki_compat.py`,
`gui/smart_notes/dialogs/{context.py,controllers/config.py,controllers/graph.py,
controllers/authoring.py}`, `gui/smart_notes/web/{page.html,01-bridge.js,05-handlers.js}`,
`docs/guidance/smart-notes/README.md`; tests in `tests/plugins/smart_notes/test_gen_status.py`,
`test_batch.py`, `test_gateway.py`, `test_regen.py`, `test_review.py`, `test_smart_notes.py`,
`test_provenance.py`, `tests/gui/test_smart_notes_status_field.py`, `tests/core/test_seam_glue.py`.

**How to verify:** `pytest tests/plugins/smart_notes tests/gui/test_smart_notes_status_field.py
tests/core/test_seam_glue.py -q`. In Anki: clip a word (tooltip at start), break a provider key,
clip again → note tagged `omnia::gen::failed`, search `tag:omnia::gen::*`; fix the key and
regenerate → tag gone.

**Notes / rollback:** A note that was clean and stays clean costs no read and no write (its tags
and status-field presence are carried from planning). Tags are written whatever the option says.
Declining the field question keeps the option on; saving a note type that lacks the field asks
again. Rollback: revert the commit; leftover tags/fields are inert.

## 2026-12-02 — Smart Notes: "Random voice (<Language>)" for sound fields, stable per note

**What:** A sound row's Voice picker offers "Random voice (<Language>)" for each language where
the row's pinned TTS provider has at least two curated voices. The choice is stored in the
EXISTING `voice` key as `random:<lang>` (no new key, ADR-010) and turned into an ordinary pinned
voice at the very start of `GenerationPipeline.run` by `RandomVoiceResolver`
(`engine/voice_pick.py`), so every path that can generate a random row (batch, editor, review,
clipper, Preview) and every tool (`ai`, `cloze_audio`, user tools) sees a concrete voice id. The
pick is rendezvous hashing (sha256) over the provider's curated voices for that language, seeded
by the note's normalised base-field value plus the target field name. Edge TTS's curated seed
gains one male voice per language (37), every id checked against the live voices/list manifest;
the German seed `de-DE-KatjaNeural`, absent from the manifest, became `de-DE-TanjaNeural`.
The Account tab lists every candidate voice of a random row, so per-voice usage joins.

**Why:** Hearing one speaker on every card makes listening practice monotonous; users wanted a
mix of voices without a voice changing each time a note is regenerated.

**Design reasoning (ADR-025):** Seeded by the WORD (NFC-normalised), not the note id, because
the clipper, the Add dialog and Preview all generate before a note has an id, so an id seed
would give them a different voice from the saved note. Candidates come only from
`voices_for` (the curated seed, ADR-014), never a Refresh result, so the pick does not depend on
whether a device refreshed. Resolved in the pipeline rather than `ResolvedVoice` so
`cloze_audio` splices one voice and the `TTSProvider` interface is untouched (ADR-016). A choice
that cannot be honoured (malformed, no provider pinned, no candidate) degrades to Auto-detect
with the language set, logged once per (provider, language). Rejected: a separate
`random_voice` key (an older dialog rebuilding the row would drop it, pre-ADR-010 builds would
fail to load it, and the row would carry two controls that can disagree).

**Files:** `src/omnia/plugins/smart_notes/engine/voice_pick.py` (new),
`src/omnia/plugins/smart_notes/engine/tools/pipeline.py`,
`src/omnia/core/providers/tts/edge_tts.py`, `src/omnia/gui/smart_notes/catalog_inputs.py`,
`src/omnia/gui/smart_notes/web/{02-catalog,03-render}.js`,
`src/omnia/plugins/smart_notes/account.py`, `docs/guidance/smart-notes/README.md`; tests in
`tests/plugins/smart_notes/test_voice_pick.py` (new), `tests/gui/test_voice_picker_random.py`
(new, needs `node`), `tests/providers/test_tts.py`, `tests/plugins/smart_notes/test_account.py`,
`tests/plugins/smart_notes/test_store.py`, `tests/gui/test_smart_notes_html.py`.

**How to verify:** `pytest tests/plugins/smart_notes/test_voice_pick.py
tests/gui/test_voice_picker_random.py tests/providers/test_tts.py -q` (the live manifest check
is marked `integration` + `live_endpoint`). In Anki: Smart Notes → a sound row → Provider
`edge_tts` → Voice "Random voice (Vietnamese)"; hover shows "HoaiMy · Female, NamMinh · Male";
batch-generate a few notes and hear both voices; regenerate one and hear the same voice again.

**Region note:** Microsoft's Edge voice list differs by region (fr-FR: Denise/Henri from Asia, Yvette/Yves from the US), so French keeps its single curated voice and is not offered a random choice; the live-manifest test checks only languages with two or more voices.

**Notes / rollback:** An older build loads `random:vi` unchanged and shows it as
"random:vi (saved)"; generation there treats it as a pinned id. For `edge_tts` and
`google_cloud` that one field fails loudly while its siblings generate; for `viettts` an older
build may instead speak with the server's default voice. Editing a note's word may change its voice at the next
regeneration; an empty word always gets the same voice. Rollback: revert the commit; rows saved
with `random:<lang>` then behave as on an older build until re-picked.
## 2026-12-02 — Smart Notes: refresh derived fields after a field is edited during review

**What:** New opt-in setting `refresh_after_review_edit` (default off; Options → General →
"Refresh after a review edit"). `ReviewEditRefresher` (`integration/review_edit.py`) snapshots the
note on `reviewer_did_show_question` (a redraw of the same card keeps the snapshot), diffs it
after `reviewer_did_answer_card` plus a 400 ms settle delay (so a blur-triggered save from Edit
Field During Review lands first), and regenerates the enabled downstream closure of the edited
fields in the background (`uses_collection=False`), never the edited fields themselves. When the
refreshed note is the one on screen, the reviewer is redrawn so it drops its cached note
(`anki_compat.redraw_reviewer_if_showing`, now shared with review pre-generation). The pure
`FieldEdit` value object (`engine/staleness.py`) owns the diff, the merge and the closure walk.
The diff is markup-sensitive (moving `<b>`/`<u>` with the same visible text IS an edit; only
`&nbsp;`, whitespace runs and trailing breaks are normalised) and provenance-aware (Omnia's own
writes — stamped untouched text, `omnia-` media — are never edits, which is what prevents a
refresh loop). The closure walks `rule_prerequisites` (ordering-only edges included, on purpose)
plus the base field for promptless rows and for rows whose chain does not read the prompt.
`RegenerationService` grows `refresh()`, sharing the clipper `regenerate()` body through
`_regenerate(note_id, fields, policy)` and a frozen `_Policy` (`_CLIPPER_POLICY`,
`_REVIEW_EDIT_POLICY`). Refresh adds a compare-and-set in `_write_back`: a target changed while
generating is kept and reported `STATUS_SKIPPED`. Every settings read in the service now goes
through `_on_main`, which also fixes the clipper path reading config from an HTTP worker. The
evaluator and the refresher share one `NoteLocks` (`integration/notes.py`, together with the
shared `note_type_name`/`note_fields` helpers). A busy note is re-armed until it is free (one
timer per note), and edits that arrive meanwhile are merged into one follow-up. New engine
helper `in_deck_scope(config, deck_ids)`. The plugin reads the settings once per shown card for
both review-time features.

**Why:** Fixing a field while reviewing (a typo in an example sentence, or which words of a
formatted meaning are emphasised) left its translation, audio and cloze describing the old text
until the user regenerated them by hand.

**Files:** `src/omnia/plugins/smart_notes/engine/staleness.py` (new),
`src/omnia/plugins/smart_notes/integration/review_edit.py` (new),
`src/omnia/plugins/smart_notes/integration/notes.py` (new),
`src/omnia/plugins/smart_notes/integration/{regen,review,__init__}.py`,
`src/omnia/plugins/smart_notes/engine/{rules,__init__}.py`,
`src/omnia/plugins/smart_notes/{__init__,config}.py`, `src/omnia/core/anki_compat.py`,
`src/omnia/gui/smart_notes/dialogs/controllers/config.py`,
`src/omnia/gui/smart_notes/web/{page.html,01-bridge.js,05-handlers.js}`,
`docs/guidance/smart-notes/README.md`, `docs/guide.md`; tests in
`tests/plugins/smart_notes/test_{staleness,review_edit,notes,regen,review,smart_notes}.py`,
`tests/conftest.py` (fake `reviewer_did_answer_card` / `reviewer_will_end` hooks).

**How to verify:** `pytest tests/plugins/smart_notes/test_staleness.py
tests/plugins/smart_notes/test_review_edit.py tests/plugins/smart_notes/test_notes.py
tests/plugins/smart_notes/test_regen.py tests/plugins/smart_notes/test_review.py -q`. In Anki:
turn the option on, review a card of a configured note type, change a field that other rows read
(Edit window or Edit Field During Review), answer; the dependent fields are remade a moment later
and the Omnia log has one "refreshed note … after a review edit" line.

**Notes / rollback:** ADR-010: plain bool, always serialized (not in `_PRUNE_WHILE_UNSET`), a
legacy blob loads `False`. ADR-019: the clipper contract (`regenerate`/`can_regenerate`/
`field_states`/`STATUS_*`) is unchanged; `regenerate` does not compare-and-set, and
`can_regenerate` still raises when the settings cannot be read. Decided behaviours, documented
in the guidance: (1) the refresh is its own undoable "Update Note" step recorded after "Answer
Card", so an undo right after answering reverses the refresh first and a second undo takes back
the answer; (2) under the default "When overwriting, replace: Anything", a remade dependent
replaces hand-written text too (the user asked for every dependent; the scope stays as
configured, and the tooltip says so). Not done (follow-ups): trashing superseded `omnia-` media
per refresh; refreshing when the reviewer is left without answering; folding the refresh into
the answer's undo step. Rollback: revert the commit; the stored key is ignored by older builds
(`extra="allow"`).

---

## 2026-12-01 — Typing Accuracy: one track, four fixed bands, each switchable to No

**What:** Typing Accuracy's three cutoffs (`again_threshold`, `threshold`, `high_threshold`) are
one settings track with three handles and four bands whose grades are fixed by position —
Again | Hard | Good | Easy. Each band is a button that toggles its own grade ↔ `"no"` (stage
nothing; the press stands); one new toggle key, `again_ease`. The toggles' `Literal`s narrow to
`{grade, "no"}`, and a pre root validator translates the retired values on load (ADR-024:
`high_ease="good"` → no Easy band; `pass_ease="easy"` → Easy from the pass mark;
`fail_ease="again"` → Again up to the pass mark). `high_threshold == threshold > 0` now means
"every pass Easy". The grader is a `GradingBands` value object (`logic.py`), replacing
`decide_ease`/`FAIL_EASES`/`PASS_EASES`. In core, the single-purpose `ConfigField.upper_key` pair
mechanism is replaced by a generic `Bands`/`Band` declaration (`core/plugin.py`), resolved by
`gui/config_panel.py` (`_bands_members`, `bands_payload`) and drawn by `bandsControl` in
`gui/web/settings.js` (`rangeControl`, `pair_payload`, `_pair_partner`, `.omnia-range2*` removed).
`Band` carries an optional generic `tone` hint (`danger`/`warning`/`success`/`info`); Typing
Accuracy declares Anki's answer-button colours. A segment shows its label only where it fits
(measured after layout and on resize), and a row of chips under the track names every open band
with its range and toggles it through the same function.

**Why:** A free grade per band let one band say what its neighbour said (a "fail" graded Again
beside an Again band), so the settings could not be drawn as a picture of the rule; and the Again
cutoff had its own slider while the other two shared a track.

**Files:** `src/omnia/core/plugin.py`, `src/omnia/core/config/schema.py`,
`src/omnia/gui/config_panel.py`, `src/omnia/gui/web/settings.{js,css}`,
`src/omnia/plugins/typed_accuracy/{__init__,config,logic}.py`, `config/features.example.toml`,
`docs/guide.md`, `docs/guidance/typed-accuracy/README.md`; tests in
`tests/plugins/typed_accuracy/test_typed_accuracy.py`, `tests/gui/test_settings_html.py`,
`tests/gui/test_config_panel.py`, `tests/core/test_schema_deriver.py`.

**How to verify:** `pytest tests/plugins/typed_accuracy tests/gui tests/core/test_schema_deriver.py
-q` (the Node-driven control tests need `node`). In Anki: *Tools → Omnia → Typing Accuracy →
Configure…* shows one "Grade bands" row; opening and saving without touching anything leaves the
stored cutoffs unchanged; dragging the Easy handle past the right end of the track removes the
Easy band, while releasing it at the end keeps Easy for a perfect answer (1.00).

**Notes / rollback:** Cross-version caveats (ADR-024): an older build ignores `again_ease="no"`,
reads an Easy mark equal to the pass mark as no Easy band, and its two-handle control writes
`high_threshold=0` on its next save; the first save from the new panel writes `again_ease` (an
older build keeps it as an extra key). Every value the old `Literal`s accepted still loads
(pinned by tests). Rollback = revert; a blob saved by the new panel is in the old vocabulary's
subset, so an older build loads it.

## 2026-11-18 — Automatic grading that FSRS can trust: measured grades, an Again cutoff

**What:** The ease pipeline tells a measured grade from a rule of thumb (ADR-023):
typed_accuracy returns a `MeasuredEase`, and overdue_guard, registered with
`yields_to_measured=True`, no longer overrides it — it caps only grades nothing measured (a
button press, Auto Flip's Good on an untyped card). Typing Accuracy gains an optional
`again_threshold`: below it an answer is graded Again (forgotten), so a fully automatic setup can
record a forgotten card while near misses keep the fail ease (Hard). Overdue Guard's
`force_again_after_days` help now says what Again means to FSRS.

**Why:** Grading is automatic (Auto Flip + Typing Accuracy + Overdue Guard), and FSRS learns from
the grades it is given. A failed typed answer was recorded as Hard (remembered), and a perfect one
on an overdue card was capped to Hard or forced to Again — false history for the scheduler.

**Files:** `src/omnia/core/reviewer/ease_pipeline.py`, `src/omnia/plugins/typed_accuracy/{__init__,config,logic}.py`,
`src/omnia/plugins/overdue_guard/{__init__,config}.py`, `docs/guide.md`,
`config/features.example.toml`, tests in `tests/core/test_ease_pipeline.py` and
`tests/plugins/typed_accuracy/test_typed_accuracy.py`.

**How to verify:** `pytest tests/core/test_ease_pipeline.py tests/plugins/typed_accuracy
tests/plugins/overdue_guard -q`. In Anki: both plugins on, `again_threshold = 0.4`; type a
perfect answer on an overdue card (Easy stands), a mostly wrong one (Again), a near miss (Hard).

**Notes / rollback:** `again_threshold` is pruned from the synced blob until set (ADR-010), so
older builds see nothing new. Rollback = revert; no stored data changes shape.

## 2026-11-13 — Edge TTS: v2 DRM token and transient-failure retry; cloze audio skips punctuation

**What:** Edge TTS sends the v2 `Sec-MS-GEC` token (`<16 hex>-<64 hex>`, version `2-<chromium>`)
computed by `SecMsGecToken` (a faithful port of upstream's keyed SHA-256 variant). Each chunk is
retried on transient transport failures (timeouts, resets, a dropped connection, a 429/5xx
upgrade) through the shared `RetryPolicy`; a 403, a certificate error and "no audio" are never
retried. `WebSocketError` now carries the upgrade's HTTP status. `cloze_audio` sends a segment to
the voice only if it contains a letter or digit, so a sentence whose hidden word is last no
longer fails on the trailing ".".

**Why:** Every Edge request returned 403 after the service moved to the v2 token, and a bulk
smart-notes run then failed hundreds of cloze-audio fields on punctuation-only segments and on
read timeouts under load.

**Files:** `src/omnia/core/providers/tts/{edge_drm,edge_tts}.py`, `src/omnia/core/network/websocket.py`,
`src/omnia/plugins/smart_notes/engine/tools/cloze_audio.py`, tests in
`tests/providers/test_edge_{drm,retry}.py` and `tests/plugins/smart_notes/test_cloze_audio.py`.
PRs #131, #132.

**How to verify:** `pytest tests/providers/test_edge_drm.py tests/providers/test_edge_retry.py
tests/plugins/smart_notes/test_cloze_audio.py -q`; live: `pytest -m live_endpoint -k edge`.

**Notes / rollback:** The token pins upstream edge-tts 7.3.1; if Edge changes the scheme again,
diff against upstream's `drm.py`. Offline (DNS failure) now takes ~2–3 s longer per chunk before
failing, because an `OSError` is retried.

## 2026-11-04 — Cultivation: English (CEFR) and DSA (Elo) levels named as realms

**What:** New `cultivation` plugin (group "Progress", Tools → Cultivation). English: FSRS
retrievability per card × card-type weight μ, best card per word, summed into word-equivalents,
counting only cards reviewed since the start day; levels at Milton's CEFR vocabulary bands
(A1 < 1,500 … C2 ≥ 4,500) then 8k/14k/17k. DSA: an Elo rating replayed from dsa-journey's
attempt feed since the start day (zerotrac ratings, s by status/time/wa, FIDE K rules, post-break
boost, re-solve weights, debts, neglect decay to a floor); levels at the Codeforces tiers. Each of
the nine levels is also a cultivation realm name. The level is a pure function of today's score
(no trials, no hysteresis). Today's gain (against a start-of-day card snapshot), lifetime, streak
with a weekly freeze, 30-day retention health, a history chart; a "How it counts" tab with
"Start over from today". Nothing to configure: every deck counts, word field and card type are
detected.

**Why:** A readable, daily measure of two learning streams on scales people already know, that
reflects ability (difficulty, quality, retention) rather than volume. The first design (realms
gated by trials, history seeded as provisional) was dropped after review: a pure rating that moves
both ways, counted from a start day, is simpler and was what the user wanted to look at.

**Files:** `src/omnia/plugins/cultivation/` (pure: `realms` = ladders, `memory`, `vocab`, `dsa`,
`streak`; `store` = own SQLite in `user_files/cultivation/state.db`; `reader` + `service` =
daily run, collection passed in; `__init__` = start day, menu, hooks, window),
`src/omnia/gui/cultivation/`, `config/{omnia,features}.example.toml`,
`gui/settings_categories.py` ("Progress"), `docs/guidance/cultivation/`, `docs/{guide,ankiweb}.md`,
`tests/plugins/cultivation/`. The feed comes from dsa-journey's `scripts/cultivation_feed.py`,
run as the last step of its `/commit-progress`.

**How to verify:** `pytest tests/plugins/cultivation -q` (R(S,S)=0.9, hand-computed score, CEFR
and tier boundaries, start-day filtering for both domains, Elo K/re-solve/decay/debts, an
end-to-end run on a fake collection asserting every statement is a SELECT). In Anki: enable
Cultivation, open Tools → Cultivation.

**Notes / rollback:** Strictly read-only on the collection. The page must wait for `pycmd`
before its first request (Anki injects the bridge after page scripts run). CEFR here is the
vocabulary dimension only. Not done: a vocabulary-size-test baseline and Codeforces ratings.
Rollback = disable the plugin; delete `user_files/cultivation/` to forget its history.

---

## 2026-10-19 — Phrase Check: configurable target language, translate instead of fail

**What:** `PhraseCheckSettings.target_language` (free text, default English, first language
control in the form, label "Correct into (language)") sets the language the corrected phrase
comes back in; the existing `language` key is relabelled "Explain in (language)" and only sets the
language of the reasons. The prompt names the target everywhere it used to say English, says the
phrase may be in any language, and tells the model to translate a phrase not in the target:
`"translated": true` plus exactly one fix of the new kind `translation`. `Correction.translated`
(only a real `True` counts) forces `already_good` False and travels in `as_payload`. The target is
passed per request and is part of the cache key.

**Why:** A Vietnamese phrase met a prompt that said "keep the phrase in English"; the model
answered with an empty `rewritten` and the user got "the model answered without a corrected
version". The user also expected the language selector to choose the target.

**Files:** `src/omnia/plugins/phrase_check/{config,prompt,correction,service,cache,__init__}.py`,
`config/features.example.toml`, tests in `tests/plugins/phrase_check/`.

**How to verify:** `pytest tests/plugins/phrase_check -q`; in Anki set "Correct into (language)"
and check a phrase written in another language from a clipper.

**Notes / rollback:** Old cache entries miss once (the key changed) and age out on their own. A
config without `target_language` loads as English (ADR-010). Clippers are unchanged: a
translation renders as one fix whose kind is "translation".

---

## 2026-10-16 — GPU controls on endpoint cards (stop now, idle timeout)

**What:** Each endpoint card that has the Models row now has a **GPU** row: **■ Stop GPU now**
(`POST {root}/stop`) and **Auto-stop after [N] min** + Apply (`GET`/`PUT {root}/settings`), where
root is the Base URL without a trailing `/v1`. The HTTP lives in a new pure
`core/providers/server_control.py` (`ServerControl`, `ServerSettings`,
`RemoteControlUnsupportedError` for a 404); two controller ops (`endpoint_server_settings`,
`endpoint_stop_gpu`) run it off the collection thread and push to `window.__snEndpointServer`.
`HttpClient` gained `put_json` (abstract; urllib + throttled implementations).

**Why:** A self-hosted omnia-llm server keeps an idle model on the GPU for 30 minutes; the user
wanted to free it at once from Anki, and to change that wait, without SSH.

**Files:** `src/omnia/core/providers/server_control.py`, `src/omnia/core/network/http.py`,
`src/omnia/gui/smart_notes/dialogs/controllers/account.py`,
`src/omnia/gui/smart_notes/web/05-handlers.js`, `src/omnia/gui/smart_notes/web/page.css`,
`docs/guidance/local-server/{README,server-contract}.md`, tests in
`tests/providers/test_server_control.py` and `tests/gui/test_endpoint_server.py`.

**How to verify:** `pytest tests/providers/test_server_control.py tests/gui/test_endpoint_server.py -vv`;
manually, open a `custom:` card pointed at omnia-llm — the minutes box fills on render.

**Notes / rollback:** A stock OpenAI server answers 404, shown as a quiet "does not support remote
GPU control" with the buttons hidden. The listing op now shares `_endpoint_address` /
`_endpoint_http` with the new ops. Revert the commit to undo; no config is written.

## 2026-09-30 — Named endpoints are the only way to connect your own server

**What:** The built-in "Self-hosted / OpenAI-compatible" Keys card is gone, and neither provider
picker offers the bare `openai_compatible` id. At startup, once per machine, a configured
`[llm.openai_compatible]` is moved into a named endpoint **Self-hosted** (**Self-hosted 2**, …
on a clash) with every key carried over, its secret moved to a file named for the endpoint, and
`[llm].provider` re-pointed at it (ADR-022). `openai_compatible` stays registered and resolves as
a read-only alias (`LLMSettings.canonical_provider`), so field pins in the synced collection keep
working; the dialog shows them as the endpoint, and a save gives each row its stored id back
unless the user picks another provider for it. The field Provider picker now keeps a saved
provider it does not list as "(saved)" instead of dropping it to "(inherit)". Named endpoints no
longer inherit OpenAI's image and embedding ids, so a new endpoint's Image model box no longer
says `gpt-image-1`; the text model keeps its `gpt-4o-mini` default, which is what gets sent.

**Why:** Two ways to connect one server — the single card and the named endpoints — with the
card's OpenAI defaults leaking into the endpoints. The requirement was that a filled-in card keeps
working with nothing for the user to do.

**Files:** `core/config/models.py` (`CustomEndpointLLMSettings`, `LegacyEndpointLLMSettings`,
`label_in_use`, `canonical_provider`), `core/config/legacy_endpoint.py` (new —
`LegacyEndpointMigration`), `core/config/repository.py` (`migrate_legacy_endpoint`,
`_provider_table`), `core/config/loader.py` (`write_toml`, now all-or-nothing),
`core/config/secrets.py` (`value_ref`), `core/providers/__init__.py` (`_llm_config`,
`_RETIRED_SLOT`), `__init__.py` (`_bootstrap`),
`core/providers/llm/__init__.py`, `core/providers/catalog.py`, `plugins/smart_notes/account.py`,
`plugins/smart_notes/config.py` (`with_llm_providers`, `with_stored_aliases`),
`gui/smart_notes/dialogs/controllers/config.py`, `gui/smart_notes/web/03-render.js`,
`config/providers.example.toml`, `docs/guidance/local-server/README.md`, `docs/guide.md`.

**How to verify:**
```bash
pytest tests/core/test_legacy_endpoint.py tests/core/test_custom_endpoints.py -q
pytest tests/core/test_write_toml.py tests/plugins/smart_notes/test_smart_notes.py -q
pytest tests/gui/test_provider_picker.py tests/gui/test_smart_notes_dialog_deps.py -q
```
By hand: with a filled-in card from an older build, start Anki once — Keys shows a
**Self-hosted** card holding the same address and token, and, if the old card was the default
model, it is the active default.

**Notes / rollback:** The move writes `providers.toml` only when something changed and never
writes the collection. Its one write drops the file's comments (tomli_w writes none), so the file
as it was is copied first to `.secrets/providers.toml.pre-022`. Downgrading to the previous
release keeps working: `[llm.openai_compatible]` is intact, its `moved_to` key is tolerated and
its key reference resolves. But that release shows both the old card and **Self-hosted**, and
removing **Self-hosted** there also shreds the old card's key (both name one file) and resets the
default. Builds before #111 cannot resolve `[llm].provider = "custom:Self-hosted"`, and builds
before ADR-010 refuse the file outright. Edits made to the old card on a downgraded build are not
moved again.

---

## 2026-09-30 — An endpoint lists its own models, and the contract for your own server

**What:** The Text model / Image model boxes on an OpenAI-compatible endpoint's Keys card now
offer what the endpoint serves: **↻ Load models** (also automatic when the card has a URL, and
after Save) calls `GET <base>/models` with the card's current URL and key — saved or not — and
fills each box's suggestions with the models of its kind. The boxes stay free text. `/models` is
the OpenAI shape plus an optional `kind: "text" | "image"` per model; a model without one is text,
so vLLM, Ollama, LM Studio and llama.cpp work unchanged. The reference gateway is now its own
public repo, added as the `3rdparty/omnia-llm` submodule.

**Why:** A self-hosted endpoint's ids belong to its operator; the user had to know and type them.

**Files:** `core/providers/llm/openai_compatible.py` (`ListedModel`, `list_models`),
`gui/smart_notes/dialogs/controllers/account.py` (`on_list_endpoint_models`),
`plugins/smart_notes/account.py` (the `model` field type), `gui/smart_notes/web/05-handlers.js`,
`page.css`, `.gitmodules`.

**How to verify:**
```bash
pytest tests/gui/test_endpoint_models.py -q
```
By hand: Keys → an endpoint card → **↻ Load models** → click the Text model box.

**Notes / rollback:** The fetch runs off the Qt thread and never blocks the dialog. Omnia waits
60 s per attempt and retries timeouts up to three times, which is what carries a sleeping
server's first request through its ~90 s wake-up — a server must answer that retry.

---

## 2026-09-25 — A field waits only for what its tools actually read

**What:** The Smart Notes blocking gate holds a field back only on hard prerequisites its tool
chain READS (`rule_inputs`), not on every hard edge in `depends_on`. It is one public function,
`blocking_prerequisites` in `engine/rules.py`, and all three surfaces that ask "is this field held
back" go through it: the run (`NoteRun`), the clipper's field preview (`regen._predicted_blocks`)
and the graph's ▶ gen-order animation, which reads a per-edge `blocks` flag computed in Python
instead of re-deriving `kind == "hard"` in JS. Blocked messages name the prerequisite actually
read. A row with no prompt whose chain reads the prompt blocks on the base field — the whole of
its input — with or without an edge onto it, and whatever that edge's kind (#114). A `no-undef`
lint now runs over the assembled page bundles.

**Why:** A Clone Field row (`Example 1 (audio)` cloned from its backup) carried a leftover hard
edge onto `Example 1`, and thousands of notes were reported "also waiting on Example 1": the user
was told their tool needed a field it never opens, and generation was withheld for a reason that
could not exist. Three surfaces each held their own copy of the filter, so fixing one left the
other two saying the old thing. Separately, the default promptless row sent the model an empty
prompt whenever the base field was blank — a paid request producing invented content.

**Files:** `plugins/smart_notes/engine/rules.py` (`rule_inputs`, `blocking_prerequisites`),
`engine/note_run.py` (the gate), `engine/graph.py` (`GraphEdge.blocks`),
`integration/regen.py` (`_predicted_blocks`, the blocked/skip messages), `integration/batch.py`,
`gui/smart_notes/html.py` (payload), `gui/smart_notes/web/08-genpreview.js` (`gpBlockers`),
`tests/gui/test_web_bundles_lint.py` (new).

**How to verify:**
```bash
pytest tests/plugins/smart_notes/test_regen.py -q -k "PreviewAgreesWithTheRun or PromptlessRow"
pytest tests/plugins/smart_notes/test_smart_notes.py -q -k "empty_prompt or never_drew_an_edge"
pytest tests/gui/test_web_bundles_lint.py -q      # needs node/npx
```

**Notes / rollback:** A deliberate behaviour loss: an explicit hard edge onto a field the chain
never reads now only ORDERS; it no longer gates. To hold a field back on something, its tool has
to read it. `rule_prerequisites` (ordering and the hard-cycle check) is unchanged. The lint runs
eslint through `npx` over the bundles AS ASSEMBLED — linting the eleven Smart Notes pieces
separately reports every cross-piece reference as undefined — and skips where `npx` cannot launch
(Windows, where it is a `.cmd` shim) or has no network; the Linux CI leg is the gate.

---

## 2026-09-25 — Your own OpenAI-compatible endpoints, as many as you need

**What:** Account → Keys → **Add endpoint** creates a named endpoint: a configured instance of
the `openai_compatible` provider, stored under `[llm.custom.<label>]` with its own base URL, key,
text model and image model. It can be tested in the playground, chosen as the central default or
per field — for text and for image — and removed along with its stored secrets. Adding or
removing one refreshes the Keys cards, both provider pickers and the defaults in the same reply.
Usage rows for it join under the provider class that served them. `config/providers.example.toml`
documents pointing Omnia at a self-hosted OpenAI-compatible server through an SSH tunnel, without
the host ever appearing in the repo.

**Why:** The hosted keys expired and the user runs their own GPU server (a lazily started vLLM
text engine plus an SDXL-Turbo image server behind one authenticated gateway). A single
`openai_compatible` slot allowed one endpoint, and the pickers never learned an endpoint's
configured model id — the one thing a self-hosted endpoint has instead of a curated list.

**Files:** `core/config/models.py` (`CUSTOM_PREFIX`, `custom_provider_name/label`,
`LLMSettings.custom`, `subsection()`, `custom_providers()`), `core/config/repository.py`
(`add/remove_custom_provider`, `_provider_table`, `_secret_name`, `_resolve_in`),
`core/config/secrets.py` (`forget_all`), `core/providers/__init__.py` (`_llm_config`),
`core/providers/catalog.py` (`providers_with_custom`), `core/providers/openai_family.py`
(`require_base_url`), `gui/smart_notes/catalog_inputs.py` (new — `CatalogInputs`),
`gui/smart_notes/dialogs/controllers/account.py`, `plugins/smart_notes/account.py`,
`gui/smart_notes/web/02-catalog.js`, `05-handlers.js`, `config/providers.example.toml`.

**How to verify:**
```bash
pytest tests/core/test_custom_endpoints.py tests/gui/test_smart_notes_dialog_deps.py -q
```
By hand: Keys → Add endpoint `gpu` → base URL `http://127.0.0.1:8721/v1`, key, text model
`omnia-local`, image model `sdxl-turbo` → Save → Test; then pick it under Default model.

**Notes / rollback:** A custom section IS the endpoint, so only `add_custom_provider` may create
one; every other writer finds it or raises. That is what keeps a removal removed — a picker still
holding a deleted id used to write its section back. Removing the active endpoint resets
`[llm].provider`, and a field still pinned to a deleted endpoint gets "unknown provider" rather
than a misleading "requires an api_key". Labels are unique case-insensitively (APFS and NTFS would
otherwise put two endpoints' keys in one file) and secret filenames are percent-encoded (Windows
forbids `:`). Custom endpoints are LLM-only: the `tts` domain is refused.

---

## 2026-09-25 — Typing accuracy grades in three bands, set on one track

**What:** Typed Accuracy gains an optional second cutoff, `high_threshold`, with its own ease,
`high_ease` (default Easy): below `threshold` stages the fail ease, from `threshold` up to
`high_threshold` the pass ease, and at or above `high_threshold` the high ease. `0`, or any value
at or below `threshold`, means off — one cutoff, as before. The settings panel draws the pair as
one track with two handles (a new `rangeControl`, driven by `ConfigField.upper_key`), and each
mark has a number box that takes an exact value (#115).

**Why:** One cutoff can only say right or wrong. A near-perfect answer and a scraped pass are
different recalls and deserve different intervals.

**Files:** `plugins/typed_accuracy/config.py` (the two keys, pruned while unset),
`plugins/typed_accuracy/logic.py` (the three bands), `core/plugin.py` (`ConfigField.upper_key`),
`core/config/schema.py`, `gui/config_panel.py` (`pair_payload`, `_pair_partner`),
`gui/web/settings.js` (`rangeControl`), `gui/web/settings.css`.

**How to verify:**
```bash
pytest tests/plugins/typed_accuracy -q
pytest tests/gui/test_settings_html.py -q -k "Handle or Typed or Stored or OffStays"
```

**Notes / rollback:** Both keys are pruned from the synced blob until set, so a device running an
older Omnia never meets them (ADR-010). With the band off, the upper handle takes no presses:
dragging the only visible handle moves the pass mark, and a band is opened by pressing the bare
track to its right or typing an upper value. Moving only the pass mark never opens a band. A pair
whose two fields disagree about the scale is drawn as two sliders rather than silently clamped.

---

## 2026-09-17 — Omnia knows which field contents are its own

**What:** Text Omnia writes carries an invisible fingerprint comment and media it generates is
named `omnia-*`; `provenance.is_ours` decides whether a field still holds Omnia's untouched output.
A Smart Notes **overwrite scope** — `always`, `ours_only`, `not_ours` — decides what a regeneration
may replace, and every write path stores through `provenance.to_store`: the batch runner, review,
clipper regeneration, the prompt dialog and the plugin's note hook. Media a regeneration supersedes
is trashed only when the new value actually replaced it.

**Why:** Regenerating could silently destroy a field the user had edited by hand, and a clipper
could rewrite such a field with no way to say "only replace what Omnia wrote".

**Files:** `plugins/smart_notes/provenance.py` (new), `plugins/smart_notes/config.py`
(`overwrite_scope`), `integration/batch.py`, `integration/regen.py`, `integration/review.py`,
`plugins/smart_notes/__init__.py`, `gui/smart_notes/dialogs/prompt.py`.

**How to verify:**
```bash
pytest tests/plugins/smart_notes/test_provenance.py tests/plugins/smart_notes/test_regen.py -q
```

**Notes / rollback:** `overwrite_scope` is a plain `str` with a documented fallback, not a
`Literal`: the store is parsed inside note-add hooks with no try/except, so an unknown value from a
newer device would crash every add (ADR-010). An empty value is never stamped — a bare marker would
read as "filled" and the field would never be retried. `is_ours` strips markup first, so the
trailing `<br>` or `&nbsp;` Anki's editor leaves behind does not count as the user's text. Anki's
`add_data_to_folder_uniquely` returns the SAME filename for identical bytes, so superseded media is
found by diffing old against new; an identical regeneration never trashes its own file.

---

## 2026-09-17 — A generated voice speaks at the pace you choose

**What:** `TTSProvider.synthesize` takes a `speed` multiplier, and every provider converts it to
its own engine's dialect: Edge gets a signed percentage delta in the SSML `<prosody>`, Google
Cloud and OpenAI (and viet-tts through it) get the multiplier as `speakingRate`/`speed`, piper
gets the INVERSE as `--length_scale`, and Google Translate — whose endpoint has no rate parameter
— gets its slow mode below 0.9 and nothing above. The rate is set centrally under `[tts] speed`
and overridden per Smart Notes sound field from a picker in the Voice cell.

**Why:** Generated audio came out faster than it is comfortable to learn from, and there was no
way to change it: the pace was the literal `'+0%'` hardcoded in the Edge SSML, and nothing above
that layer could express a preference. On a collection of several thousand sound fields the only
remedy was regenerating everything at a pace you still could not choose.

**Files:** `core/providers/tts/speed.py` (new — the conversions), `core/providers/tts/base.py`
(the widened interface) and each of the six providers, `core/providers/usage.py` (the recording
wrapper proxies it), `core/providers/__init__.py` (`ProviderHub.tts_speed()`),
`core/config/models.py` (`TTSSettings.speed`), `plugins/smart_notes/config.py` (per-field
`speed` + its pruning), `engine/rules.py`, `engine/generators.py` (`ResolvedVoice.speed`),
`gui/smart_notes/html.py` (`_speed_for_row`), `gui/smart_notes/web/03-render.js`, `page.css`,
`config/providers.example.toml`.

**How to verify:**
```bash
pytest tests/providers/test_tts_speed.py -q          # the conversions + what each provider sends
scripts/run_tests.sh                                  # 3709 passed
```
By hand: set a sound field's Speed to 0.8× and regenerate it; the audio is a fifth slower.

**Notes / rollback:** Two things are easy to get wrong here and both fail SILENTLY. piper's
`length_scale` is a DURATION, so it runs backwards — inverted, it still synthesizes and is simply
faster when you asked for slower; `tests/providers/test_tts_speed.py` pins it against the
documented parameter rather than against the code. And the per-field `speed` is a new key in the
SYNCED collection blob, so it follows the `tools` rule exactly: zero means "use the central rate",
which is what a row with no key has always meant, and `SmartNotesFieldConfig.dict()` prunes it —
a pre-ADR-010 device is `extra="forbid"` with no try/except and would crash on every note-add hook
rather than ignore an unknown key. `ResolvedVoice` carries the pace next to the voice because
`cloze_audio` splices several syntheses of one field and pieces at different speeds do not sound
like one sentence. Rollback is the commit; nothing persists a rate until a user picks one.

---

## 2026-09-15 — Background batch generation, and a progress seam any plugin can use

**What:** A Smart Notes batch started from the Browser no longer opens Anki's modal progress
dialog by default — it runs quietly, and Anki stays usable while it does. Progress appears on the
Smart Notes card in the settings page (a fill, a live count, a Stop button) instead of in a window
that owns the screen. The mechanism is general: `core/progress.py` adds a counted `JobProgress` +
thread-safe `JobTracker`, a plugin publishes one under `"<id>.progress"` through the service
registry (ADR-019), and every plugin card polls for it. Smart Notes gains
`batch_in_background` (default on).

**Why:** Generating a few hundred cards made Anki unusable for the whole run — no reviewing, no
browsing. The generation itself had always run off the Qt main thread; what blocked everything was
the progress surface. Anki has exactly one and it is `ApplicationModal`, so while it is up no
other window accepts input. Someone who starts a long batch does it precisely so they can study
meanwhile, and that was the one thing they could not do. Background auto-generation from the
clippers already ran without the dialog and proved the work itself is fine there — it just had
nowhere to report, so it reported nothing, which the same seam fixes.

**Files:**
- `src/omnia/core/progress.py` (new seam — pure; imports no plugin)
- `src/omnia/plugins/smart_notes/integration/progress.py` (new — the three surfaces)
- `src/omnia/plugins/smart_notes/integration/batch.py` (takes a surface; `show_progress` gone)
- `src/omnia/plugins/smart_notes/{__init__.py,config.py}`, `integration/gateway.py`
- `src/omnia/gui/{settings_dialog.py,settings_html.py}`, `gui/web/settings.{css,js}`
- `src/omnia/gui/smart_notes/{web/page.html,web/01-bridge.js,web/05-handlers.js,dialogs/controllers/config.py}`
- `tests/core/test_progress.py`, `tests/gui/test_settings_card_progress.py`,
  `tests/plugins/smart_notes/test_batch_progress.py`

**How to verify:**
```bash
bash scripts/run_tests.sh -p no:randomly    # 3446 passed
```
By hand: select many notes in the Browser → *Omnia · Generate Smart Fields* → Anki stays usable;
open Tools → Omnia → AI and the Smart Notes card shows "Generating n of N" with a Stop button.
Turning off *Generate in the background* (Smart Notes → Options → General) restores the dialog.

**Notes / rollback:**
- **Stop asks, it does not force.** The batch halts between cohorts so no note is left
  half-generated; the button reads "Stopping…" until it does.
- **The write-back is sliced** (25 notes, each posted through `run_on_main`), and a slice is ONE
  `update_notes` rather than one `update_note` per note. Both matter at size: a single pass over
  1500 notes froze Anki completely at the very end of a batch that had run in the background so
  the user could keep studying, and per-note writes meant 1500 backend transactions, 1500 undo
  entries and 1500 `operation_did_execute` firings for every add-on to react to. Cards now appear
  as they are written.
- **A finished run reports nothing.** `JobProgress.summary()` used to keep the final count, and
  since nothing cleared it, "4 of 4" and a Stop button stayed on the card for the session.
- **One batch at a time** — a second is refused with a tooltip, because both would share one
  tracker and the bar would report whichever started last.
- The tracker is module-level, not per-plugin-instance: `PluginManager.reload` rebuilds the
  plugin (saving a setting is enough) and a batch outlives the object that started it.
- Rollback is the `batch_in_background` switch; the modal path is untouched and still the
  default for every entry point that does not ask otherwise.
- Two bugs here were invisible to unit tests and caught only by driving the real page in Chrome:
  a gradient painted with `var(--accent-from)`/`var(--accent-to)` when the palette calls them
  `--accent`/`--accent-2` (so it rendered transparent), and `var(--text)` where the palette says
  `--fg`. A test now fails on any `var(--x)` nothing defines.

---

## 2026-09-15 — Phrase Check: keeping a correction as a card

**What:** A correction can now be SAVED as an Anki note, from either clipper. New pure modules
`plugins/phrase_check/card.py` (the note type: four fields, the front/back templates and their
CSS) and `library.py` (creating the deck and note type, naming around a collision, writing the
note), a new `POST /check/save` on the socket `word_lookup` already serves, and a `Save to Anki`
button in both clipper panels. The back of the card lays every fix out in one view — two columns
from four fixes — with the corrected phrase underneath, so nothing needs scrolling during a
review. Settings gained the deck, the note type name, the explanation language, an optional model
override, and how many fixes the PANEL shows (the card always keeps them all).

**Why:** A correction was read once and gone. The whole value of finding out that a sentence you
wrote is wrong is meeting it again in a week, which is what Anki is for — so the feature that
diagnoses had no way to turn its answer into practice.

**Files:**
- `src/omnia/plugins/phrase_check/{card.py,library.py}` (new, pure — no `aqt`/`anki` imports)
- `src/omnia/plugins/phrase_check/{__init__.py,config.py,correction.py,cache.py,service.py}`
- `src/omnia/plugins/word_lookup/{__init__.py,service.py}` (the endpoint + the marshalling)
- `3rdparty/omnia-web-clipper/src/{content.js,correct_view.js}`
- `3rdparty/omnia-desktop-clipper/omnia_desktop_clipper/{ui/correct_panel.py,lookup/{check.py,correction_state.py},ui/theme.py}`
- `tests/plugins/phrase_check/{test_card.py,test_library.py,test_wiring.py}`

**How to verify:**
```bash
pytest tests/plugins/phrase_check tests/plugins/word_lookup -q -p no:randomly
```
By hand: select a wrong sentence in either clipper → the wand → **Save to Anki** → the note lands
in `Omnia::Phrase Check`. The card was rendered at a 740×560 reviewer viewport in all four
fix-count variants to confirm it fits without scrolling.

**Notes / rollback:**
- **The phrase is sent, not the correction.** Omnia looks it up again (a cache hit) and builds
  the note itself; letting a page post note content into a collection is a different feature with
  a different risk.
- **The save is idempotent** on (phrase, register). One press can reach the writer twice — the
  main-thread hop gives up after five seconds but cannot cancel the queued write — and pressing
  Save twice does the same thing more simply. The register is part of the key because the same
  sentence judged as spoken and as written is two cards worth keeping.
- **`call_on_main` now tells the work when it has stopped waiting** (`core`-adjacent behaviour in
  `word_lookup/service.py`): abandoning the wait cannot take the closure off Qt's queue, so a
  writer checks the flag before touching `col`. Without it the 503 "nothing was saved" was
  asserted about a note that then existed. Cooperative — a much smaller window, not no window.
- **`/check/save` widened what a local process can do** from "rewrite a note" to "create a note,
  a note type and a deck". The access token was removed earlier by decision; the page-origin
  guard still stands. Said out loud in the module's threat-model paragraph.
- The plugin tooltip used to say "nothing is written to your collection". It says what saving
  does now, and a test fails if that sentence comes back.

---

## 2026-09-15 — Phrase Check: correcting a phrase, one fix at a time

**What:** A new feature plugin (`plugins/phrase_check/`) that corrects a selected phrase and
explains every change, plus `POST /check` on the socket `word_lookup` already serves. It answers
with a LIST of small fixes — each with its own reason — and the phrase rewritten with the changed
words marked, in one of two registers (spoken / written). It has **no reviewer surface**:
everything it does is reached from a selection in a clipper. Both clippers gained a Correct
button and a panel beside their magnifier (omnia-web-clipper #16, omnia-desktop-clipper #23).

**Why:** the clippers answered "is this word in my collection?" and nothing answered the question
that comes just before it — the user is reading or writing something and is not sure the sentence
is right. The shape is the feature: "your sentence should be X" teaches nothing, and one
paragraph explaining six unrelated problems is read by nobody. Two registers because the same
sentence is wrong in different ways depending on whether it is being said or written.

**Files:** `plugins/phrase_check/{__init__,correction,prompt,cache,service,config}.py`;
`plugins/word_lookup/service.py` (+`/check`, `MAX_PHRASE_CHARS`);
`plugins/word_lookup/__init__.py` (`check_phrase`, via `core.services` by NAME — ADR-019);
`plugins/__init__.py`. Tests: `tests/plugins/phrase_check/*`,
`tests/plugins/word_lookup/test_check_endpoint.py`.

**How to verify:**
```bash
pytest tests/plugins/phrase_check tests/plugins/word_lookup -q     # 337 passed
# end to end: enable Phrase Check in Tools -> Omnia, select a phrase in a clipper, press the wand
curl -s -X POST http://127.0.0.1:8766/check -H 'Content-Type: application/json' \
     -d '{"text": "I have went to the shop for buy milk."}' | python -m json.tool
```

**Notes / rollback:** three things worth remembering.

* The cache lives in a JSON file under `user_files/`, **not** the config. A check runs on the
  HTTP worker thread and `col.db` must not be written from one; `update_section` is
  read-blob/mutate/write-blob and would race the settings dialog; and `features.toml` SYNCS, so
  five hundred corrections would ride to AnkiWeb and mark the collection modified on every check.
  Its lock is module-level, because a checker is built per request and a per-instance lock
  protects nothing.
* `default_mode` must be a `Literal`, not a `str` with a `json_schema_extra` choices hint. That
  hint is Pydantic **v2** API and the vendored Pydantic is 1.10, which swallows it silently —
  the settings dialog then renders a free-text box and a typo is saved without complaint. The
  same trap applies to any future picker; `core/config/schema.py` reads the annotation and
  nothing else.
* `word_lookup` echoes a failure's message to the clipper only when the exception carries
  `user_facing = True`. Anything else is a flat 500, so an internal repr cannot reach a browser.

Rollback: disable the plugin (it is off by default and has no reviewer surface, so nothing else
changes); `/check` then answers 503 and the clippers say which switch to flip.

## 2026-09-14 — Pulling one machine's decks and settings onto another (ADR-020)

**What:** Omnia can show what another computer holds and let the user pick from it. Each machine
shows an **eleven-digit ID** and a **nine-digit access code**; typing both into the other machine
opens a read-only session over HTTP, and a second window lists that machine's deck tree, note
types and configured features to choose from. Sync is an Omnia-level action — a button on the
settings header row, not a plugin tile. **Copying is not wired yet**: this slice can look, not
bring.

**Why:** one person, two computers, one AnkiWeb account — but AnkiWeb is all-or-nothing and the
collection is too large to move that way. The user wants a few decks and the Omnia setup that
goes with them, over the internet, with no export/import step in between.

**Files:**
- `src/omnia/core/sync/` — `pairing` (the two numbers, and a Verhoeff check digit), `reachability`
  (which of this machine's addresses another could dial), `inventory` (what is offered, as data),
  `service` (the source's read-only session + the guessing lockout), `client` (every failure gets
  a sentence), `machine` (this machine's identity, kept OFF the collection), `tree`/`selection`
  (what picking a deck means).
- `src/omnia/gui/sync/` — `dialog` (pairing), `offer`/`offer_html` (the picker), `collect` (the
  one module that touches Anki), `session` (the socket's lifecycle), `web/`.
- Seams touched: `core/config/loader.py` + `repository.py` (a new `machine.toml` domain, on disk),
  `gui/web_dialog.py` (`set_html` gained the deleted-webview guard `eval_js` already had),
  `gui/settings_html.py` + `web/settings.{css,js}` (the header action row),
  `src/omnia/__init__.py` (restore sharing at profile open, close it at profile close).

**How to verify:**
```bash
pytest tests/core/test_sync_*.py tests/gui/test_sync_*.py -q
```
Live, on one machine: switch sharing on, then type this machine's own two numbers into the other
half. The picker opens on the real collection. Across two machines, do the same with the other
machine's numbers.

**Notes / rollback:**
- The nine-digit code is only safe because the source refuses to be guessed at — five wrong codes
  and it stops answering for a minute. **The short code and the lockout are one decision**; do not
  change either without the other.
- `machine.toml` must be listed in BOTH `TomlConfigLoader.LIVE_FILES` and
  `CollectionConfigLoader._MERGE_ORDER`. In only one, the section is written and never read back,
  and the access code is re-minted on every read.
- Nothing binds a socket until somebody switches sharing on, and no profile is given an access
  code until it opens the panel.
- Rollback: the feature is inert with sharing off. Removing the header action hides it entirely.

## 2026-09-13 — The interval label reflects the typing grade, not an ungraded Good

**What:** display_interval publishes `display_interval.interval_label` (an object with
`refresh()`) while it is enabled, and typed_accuracy asks for a redraw the moment it stages its
ease. The label is answer-side only, so a redraw on the question side is refused.

**Why:** the label is computed at `reviewer_did_show_answer`. typed_accuracy's JS measures the
typed markup and reports over `pycmd` AFTER that, so the first draw could never see it: a
mistyped answer showed the interval for an ungraded Good — "1mo" next to a button about to grade
the card Hard. The number was a correct interval for the ease it was computed with and a wrong
answer to the only question the reader asks it. overdue_guard was always reflected because it is
synchronous.

**Files:** `plugins/display_interval/__init__.py` (`INTERVAL_LABEL_SERVICE`, `_IntervalLabel`,
`_draw`/`_refresh`), `plugins/typed_accuracy/__init__.py` (`_refresh_interval_label`),
`tests/plugins/display_interval/test_display_interval.py`,
`tests/plugins/typed_accuracy/test_typed_accuracy.py`.

**How to verify:**
```
pytest tests/plugins/display_interval tests/plugins/typed_accuracy -q
```
In Anki, with typed-accuracy on and display_interval on: mistype an answer badly. The label
updates from the Good interval to the Hard one a moment after the answer appears, and the card
then grades at exactly that.

**Notes / rollback:** the two plugins still do not know each other exists. The service NAME is
declared on both sides as a literal — the same way word_lookup declares smart_notes' — because
an import would bind the module for the life of the process and a feature the user switched off
would go on answering.

`window.omniaIntervals` — the same preview handed to card templates — gets the correction too,
but only when there IS one: the payload is remembered per card, and a redraw that would publish
the same value publishes nothing. A correctly typed answer stages the very Good the preview
already showed, so firing anyway made a template that plays audio on the event play it twice, on
the common case rather than the mistyped one. The event also carries the payload as `detail` now.
Listening alone is not enough either, and the docstring says so: the prepend's script runs before
the template's own, so its event has already fired by the time a listener could be registered —
read what is there AND listen.
The prepend cannot carry a measurement that has not been taken, so a template reading the global
synchronously sees the ungraded Good; the redraw sets it again and fires `omnia:intervals` a
second time, which is the event the contract already defined. A template that must be right about
a mistyped answer listens for the event instead of reading once at load — documented in the
module docstring with the two-line shape that does it. Both publishes go through one
`_intervals_js(payload)` builder, so a field added to the prepend cannot go missing from the
correction.

## 2026-09-13 — Builtin tools are not editable (the Edit path is removed)

**What:** the Edit / Restore built-in buttons, the three `builtin_tool_*` ops, the
`user_files/tools/builtin/` store and its loader are gone — reverting the feature added earlier
the same day (PR #74, merge `ec7114a`). A builtin is described on its card and nothing more; only
`user:` tools are authored and edited in the Tools tab.

**Why:** the owner decided a shipped tool must not be replaceable. What the feature bought — a
different decline rule, a different hint shape — was not worth what it carried: a directory whose
files are executed over the add-on's own classes at every start, and a registry entry that can
mean two different things depending on what is in a folder. The hazards were all real and all
found by review (two loaders, one registry; a hand-deleted file that kept running), which is
evidence about the shape rather than about the bugs.

**Files:** reverted `plugins/smart_notes/engine/tools/overrides.py` (deleted),
`engine/tools/user_tools.py` (`name_for`/`claimed`/`MODULE_PREFIX`/`NOUN` hooks and the three
allowlist entries), `plugins/smart_notes/__init__.py`, the Tools-tab controller, JS, HTML and
CSS, `README.md`, `docs/README.md`, and both test files.

**How to verify:**
```
pytest tests/ -q -m "not llm and not tts and not integration"
```
In Anki: Smart Notes → Configure → Tools — a builtin card shows its name, kinds and description,
with no buttons.

**Notes / rollback:** the import allowlist goes back to what it was, so `abc`,
`omnia.core.providers.errors` and `omnia.core.providers.tts.registry` are refused in a user tool
again — they were opened only so a copy of a shipped tool could pass the guard. Anyone who had
saved an override keeps the file; it is simply never read, and the shipped tool runs. Deleting
`user_files/tools/builtin/` by hand tidies it up. The feature is recoverable in one command
(`git revert` of this revert) if the decision changes.

## 2026-09-12 — A failure names the field it happened to and the tool that gave up

**What:** two changes, both about the same sentence. `summarize_attempts` now prefixes EVERY
attempt with its tool, single-tool chains included; and the batch summary carries up to two
`"<field> — <chain trace>"` examples for its field-error and no-applicable-tool counts, the same
shape the blocked count already used. The per-field log line moved off DEBUG: WARNING when a tool
broke, INFO when every tool merely declined.

**Why:** a clip whose generation produced nothing reported `2 field(s) had no applicable tool`.
Every noun in that sentence is missing: not which field, not which tool, not what it wanted. The
detail existed — the chain trace is built for every failed field — and was thrown away one layer
below the tooltip, then logged at a level that is off in a normal profile.

**Files:** `plugins/smart_notes/engine/tools/pipeline.py` (`summarize_attempts`),
`plugins/smart_notes/integration/batch.py` (`_example`, `_examples`, `_merge_examples`,
`_suffix`, `BatchSummary.error_examples` / `.unfilled_examples`),
`tests/plugins/smart_notes/test_batch.py`.

**How to verify:**
```
pytest tests/plugins/smart_notes -q
```
In Anki: clip a word whose sentence does not contain it, and the tooltip now reads
`… 1 field(s) had no applicable tool (Definition (cloze audio) — cloze_audio: …)`.

**Notes / rollback:** the single-attempt chain used to render with no tool prefix so a legacy
one-`ai` field's message stayed byte-identical to the provider's own. That rule is gone, and it
is the change most likely to be noticed elsewhere: a preview failure now reads `ai: HTTP 401`.
`ToolChainError.cause` still carries the original exception, so status-code handling upstream is
untouched — only the display string gained four characters. Examples are deduped and clipped to
90 characters: a batch is many notes of one note type, so without the dedupe both slots go to the
first field, and a provider's full error body would otherwise turn a tooltip into a wall.

---

## 2026-09-08 — The cloze tool emits ONE chosen format, and a letter hint is the default

**What:** `mask` picks one of four output formats and the field gets only that one:
`anki` (`{{c1::survived}}`), `anki_hint` (`{{c1::survived::s______d}}`), `letters_first`
(`s_______`) or `letters_first_last` (`s______d`). The underscore count is the letter count.
`separate_cards` still numbers c1/c2/… on the Anki formats and does nothing on the letter ones,
which make text rather than cards. The picker's dropdown shows a written label per format
(`enum_labels` on the schema), not the stored token.

**Why:** the two shapes are different things, and a field wants one of them. Anki's markup makes a
real cloze CARD, but it needs a cloze template, and the answer stays in the text for anything that
unwraps it — `strip_markup` does exactly that before anything reaches a provider, which is why
speaking such a field needs the separate `cloze_audio` tool. The letter formats make ordinary text
that any template renders and that holds no answer at all. The default is `letters_first` because
it works on the note type the user already has.

**Files:** `plugins/smart_notes/engine/tools/cloze.py`, `tests/plugins/smart_notes/test_cloze.py`,
`tests/gui/test_smart_notes_dialog_deps.py`, `README.md`, `docs/README.md`.

**How to verify:**
```
pytest tests/plugins/smart_notes/test_cloze.py -q     # 99 tests
```
In Anki: Smart Notes → a text field → Tools → `cloze` → Format. Each value is one shape; nothing
combines.

**Notes / rollback:** `cloze_audio` reads a second source for "what to hide", and it had to. Its
documented natural chain — a cloze TEXT field feeding a cloze AUDIO field — went through the
`{{cN::…}}` markers, so removing them broke it outright; and because a `cloze_audio` failure does
not stop the chain, a `[cloze_audio, ai]` field would have fallen through to `ai` and spoken the
sentence with the answer in it, which is the one thing that tool exists to prevent. It now reads a
masked run (`s______`) as the hole, which is a stronger position than before: the answer is not in
the text at all.

That source is UNIONED with the headword matcher, not tried before it — a priority order looked
right and leaked. `ClozeRewriter` drops an occurrence a tag reads across, so the text tool's own
output can arrive half-masked, and returning at the first masked run meant the matcher never
covered the other half, which then got spoken. The union also makes a stray `____` in a
hand-written sentence harmless rather than decisive. An already-masked hole is measured against
the HEADWORD, never against the mask: asking a voice for `"s______"` returns anything from
nothing to several seconds to a refusal, and the gap's whole job is to last exactly as long as
the answer would have. That is why a masked source still needs `word_field`, and why the failure
message says so when it is empty.

Any word token carrying an underscore counts as a mask — requiring two in a row missed `c_t` and
the `_p` tail of `g___ _p`. Adjacent masked tokens merge into one hole, but never more of them
than the headword has words: `g___ _p` is two tokens for one answer, while `v___ v___` is two
answers, and merging those would cut a gap half as long as the words it replaced.  and `letters_first_last` now falls back to first-letter-only below
four letters, because `"cat"` shown as `"c_t"` is the answer with a letter missing, not a hint.

The mask keeps spaces, hyphens and apostrophes, so `give up` reads `g___ __` rather than
`g______` — visibly two words, which the reader needs and which is also what lets the audio tool
see two holes.

The new property found a matcher bug the old one structurally could not.
Every HTML tag was transparent in the match projection — right for `<b>run</b>ning`, which must
read as one word — but that also glued words across a BLOCK tag, so
`<div>the cat</div><div>another cat</div>` projected to "the catanother cat", the word boundary
vanished, and the FIRST occurrence was silently left unmasked. The old test asserted the output
round-tripped through `strip_markup`, which a half-masked value does. Block tags are barriers now,
inline tags stay transparent. `cloze_audio` is unaffected as normally configured: it masks by WORD
as well as by marker, so it reads the ORIGINAL sentence field; pointed at this tool's output it
masks at the underscore runs instead.

ADR-010: the two values an older release could write both named a hint style INSIDE the markup,
so `"none"` maps to `anki` and `"hint_first_last"` to `anki_hint` — each keeps doing exactly what
it did. Mapping either onto a letter format would have quietly taken the CARD away from a note
whose template is a cloze one: the field would still fill and the card would stop existing. A
value this build has never seen falls back to the default instead of raising. The one behaviour
change is for a field that never set `mask` at all: it moves from `{{c1::…}}` to `s_______`, and
one dropdown puts it back.

## 2026-09-07 — Audio Speed keeps a separate rate for the front and the back

**What:** the plugin now holds two rates instead of one. `]` / `[` still move both — by one step
each, so a difference the user set survives — and `Ctrl+]` resets both. `Alt+]` / `Alt+[` move only
the front side and `Shift+]` / `Shift+[` only the back. The flip is what switches speeds: each
side's render hands its own rate to mpv and to the page.

**Why:** one rate forces a compromise. On the vocabulary decks this was built for, the question is
a single word and the answer is a sentence read at length; the speed that keeps the word
intelligible is not the speed that makes the sentence bearable.

**Files:** `plugins/audio_speed/logic.py` (`SideSpeeds`, `describe`), `plugins/audio_speed/config.py`
(`answer_rate` + four shortcuts), `plugins/audio_speed/__init__.py`, `tests/plugins/audio_speed/`,
`config/features.example.toml`.

**How to verify:**
```
pytest tests/plugins/audio_speed -q      # 67 tests, headless
```
In Anki: review a card with audio on both sides, press `Shift+]` while the question is showing —
the tooltip says "(back)" and nothing changes yet; flip, and the answer plays faster.

**Notes / rollback:** the add-on this replaces, *Audio Playback Controls* (`312734862`), ships `]`
and `[` as its own defaults. Two actions holding one key sequence do not fight — Qt marks the
sequence ambiguous and fires NEITHER, so with both installed the plain shortcuts are simply dead,
with no error anywhere. That was reported from a real machine. Enabling now checks each sequence
first and, if something else already holds it, says which key and which action in one tooltip;
the actions are still registered, so removing the other add-on makes them live without a reload.
A section written by the single-rate version has `rate` and no `answer_rate`;
both sides adopt the old rate and it is written out at once, because until the key exists the
generic settings form shows its 1.0 default and saving that form would write the default over the
speed the user is hearing. A press changes a stored rate, but only the side on screen can be made
audible now — that is why the tooltip names the side it moved.
## 2026-09-07 — Regenerate a note's fields from a clipper, and per-clipper lookup settings

**What:** the clippers' lookup panels can now ask Omnia to re-generate a note's fields. Every
field carries a small generate button and each note a "Generate all"; a field that cannot be
generated says why on the spot instead of doing nothing. Word lookup also stopped being one
setting for everyone: each clipper keeps its own profile — which note types it searches, which
fields come back — reached from a **Lookup…** button on that clipper's card in Smart Notes →
Integrations, beside Install / Up to date. A new General option, **Regenerate from clippers**
(default on), gates the buttons; with it off they are dimmed and say so.

**Why:** a search that finds a note with an empty Audio field, or one whose Definition needs
redoing, previously ended there — the panel is read-only, and the fix meant leaving the clipper,
opening Anki's browser, finding the note and running a batch. And one shared lookup profile made
a browser panel a few centimetres wide and a desktop panel with a note switcher show the same
thing, which suits neither.

**Files:** `core/services.py` (new, ADR-019), `plugins/smart_notes/integration/regen.py` (new),
`plugins/smart_notes/config.py` (`regenerate_from_clippers`), `plugins/smart_notes/__init__.py`,
`plugins/smart_notes/integration/installer.py` (token in the reload URL),
`plugins/word_lookup/{config,logic,service,__init__}.py`, `gui/word_lookup/dialog.py` (per client),
`gui/smart_notes/web/{page.html,01-bridge.js,05-handlers.js}`,
`gui/smart_notes/dialogs/controllers/config.py`, plus the two clipper repos.

**How to verify:**
```
pytest tests/ -m "not llm and not tts and not integration" -q   # 2726 passed
```
In Anki: Tools → Omnia → Smart Notes → Configure → Integrations → Lookup… on a clipper, pick its
note types and fields, save. Then look a word up from that clipper and press a field's generate
button.

**Notes / rollback:** three things are worth knowing before changing any of this.

*The seam.* `word_lookup` serves the panel and `smart_notes` does the generating, and a plugin may
not import a plugin. Smart Notes **publishes** a regeneration service through `core/services.py`
while it is enabled and withdraws it on disable; word lookup asks `core` by name. That is what
makes "turn Smart Notes off and search still works, but generation says it is unavailable" the
natural shape of the code rather than a rule every consumer has to remember. See ADR-019.

*The write path is authenticated, and the reason is not obvious.* `/generate` is the first
mutating endpoint on a server that until now could only read. It changes notes and spends LLM
credits, and any process on the machine can reach 127.0.0.1 — including a web page, which cannot
READ the response (no CORS headers) but whose `fetch(..., {mode:"no-cors"})` still triggers the
side effect. So: a token (issued once, written to config and to an owner-only file the desktop
clipper reads, handed to the extension in the reload URL), and an `Origin` rule. The rule judges
the VALUE, not the presence: absent is fine (the desktop clipper's `urllib`), `chrome-extension://`
is fine, anything else is refused before the token is even checked. An earlier version of this
rejected *any* `Origin` — that would have 403'd the web clipper on every call, because a Chrome
service worker's POST does carry one.

*Empty fields are now returned by `/lookup`.* They used to be dropped by `triage_fields`, which
made the very fields most in need of regeneration invisible. They come back with `text: ""` and an
`empty` flag, ordered after fields that have content so a blank never takes a `max_fields` slot.

*What an integration review across the three repos changed, because none of it was visible from
inside one lane.* A whole-note request derived its field list from the note-type config and an
unconfigured note type has none, so "Generate all" answered `{"results": []}` — one client did
nothing and said nothing, the other reported every row as unanswered. The order comes from the
NOTE now, which is also what makes `field_states` and `regenerate` agree about the same note.
Saving a lookup profile did nothing until Anki restarted, because the plugin trusted the settings
snapshot `PluginManager` caches at enable time and the dialog no longer went through the path that
reloads it; settings are read per request now, and `port` — bound at socket-bind time — says in its
own description that it still needs a restart. A read-back after generating used the READ path's
5-second main-thread budget, so a busy main thread turned a completed, paid-for generation into a
503; it degrades to "no stored text" instead. And a failed `field_states` was reported as
`no_rule`, telling users to add a rule that already existed — a failure is `unavailable`.
`/lookup` also gained `regenerate_reason`, because `can_regenerate: false` could not tell "the
option is off" from "Smart Notes is disabled", and both clients were sending people to a checkbox
they could not reach.

## 2026-09-07 — Settings dialog opens on plugin categories, not one long list

**What:** the Omnia settings dialog now opens on a grid of category tiles — icon, one-line blurb,
and a live "N of M on" count — and clicking one reveals that category's feature cards with the
same toggle, Configure… and (i) popover as before. Both views are rendered into the one
self-contained document the webview's CSP demands, and switching between them is client-side
(entrance animations staggered per tile/card, Escape and a Back button, focus restored to the tile
you came from). No new `pycmd` op: `toggle` and `configure` keep their contracts.

**Why:** every new plugin used to make the page longer, so finding one meant scrolling past all
the others, and there was no level of the UI between "the whole add-on" and "one feature". With
eight plugins the flat list had already stopped being scannable; the categories were declared all
along (`FeaturePlugin.group`) and were only being used as section labels.

**Files:** `src/omnia/gui/settings_categories.py` (new — the icon/blurb/gradient table plus a
default for an unstyled group), `src/omnia/gui/settings_html.py` (`CategoryModel` + the landing and
category renderers), `src/omnia/gui/web/settings.{html,css,js}`, `src/omnia/gui/settings_dialog.py`
(size only), `src/omnia/core/manager.py` (`_GROUP_ORDER` → public `GROUP_ORDER`, plus Integrations
and Editing, which had been sorting with the unknown groups), `tests/gui/test_settings_html.py`,
`tests/gui/test_settings_categories.py`, `tests/core/test_grouping.py`.

**How to verify:**
```
pytest tests/gui tests/core -q                 # headless: the builder and the grouping
python scripts/install_addon.py                # then Tools -> Omnia in a real Anki
```
The page's *behaviour* cannot be asserted headless, so it was driven in Chrome over CDP with a
stubbed `pycmd` — 29 checks per palette covering the view switch, focus, Escape/Back, the live
count (including that a failed enable does not inflate it), the popover, reduced motion, and that
the CSS stays inside the QtWebEngine 6.6 floor.

**Notes / rollback:** the category paint table lives in `gui/` and the ORDER in `core/`, because
`core` must never import `gui`; a test pins that every name in `GROUP_ORDER` has a style. A plugin
declaring a group nobody has styled still renders — it gets the default, whose accents are theme
variables rather than literal colours. Two rules are load-bearing and easy to undo by accident:
`animation-fill-mode` must stay `backwards` (a forward fill keeps the last keyframe's transform and
outranks the card hover lift), and the explicit `[hidden] { display: none }` is what keeps giving
either view a `display` of its own later from silently un-hiding it.
## 2026-09-04 — Audio Speed: one playback rate for every sound on a card, both sides

**What:** a `Reviewing` plugin that holds one playback rate for all card audio. Three Tools-menu
actions with configurable shortcuts (`]` faster, `[` slower, `Ctrl+]` reset) move the rate in a
configurable step inside configurable bounds. The rate reaches Anki's mpv player (the `[sound:]`
tags) through `anki_compat.set_mpv_speed`, and the template's own `<audio>` elements through an
injected script that wraps `HTMLMediaElement.play` and is re-applied on every question and answer
render, so the back side is covered too. With `remember_rate` on, the rate survives restarts; a
tooltip announces each change.

**Why:** the third-party speed add-on changed only the front side. Anki renders the answer side
afresh, so the rate it had set on the page's audio elements was gone, and it never touched mpv at
all. On a vocabulary note type the Word audio sped up while the example sentences on the back
played at 1×. Owning the feature inside Omnia also removes a dependency on an add-on we cannot fix.

**Files:** `src/omnia/plugins/audio_speed/{__init__,logic,config}.py` (new),
`src/omnia/gui/audio_speed/web/speed.js` (new), `core/anki_compat.py` (`set_mpv_speed`,
`show_tooltip`), `plugins/__init__.py`, `tests/plugins/audio_speed/`.

**How to verify:**
```
pytest tests/plugins/audio_speed -q      # 39 tests, headless
```
The same 39 passed on the Windows machine (Anki 26.8.1, which bundles `anki_audio\mpv.exe`, so the
mpv path is the live one there). In Anki: enable Audio Speed, review a card with audio on both
sides, press `]`; the tooltip shows the new rate and both sides play faster.

**Notes / rollback:** when mpv is not the active player (`aqt.sound.mpvManager is None`) only the
HTML audio is sped up and the tooltip says so. Disabling has to hand BOTH players back: it resets
mpv to 1×, drops the injector entry so later renders carry no rate, and pushes 1.0 into the page
that is already on screen — the applier installed there outlives the injector entry and would keep
forcing the old rate until the reviewer webview was rebuilt. Zero is the disable signal to the applier — it resets every element to 1.0 and then stands
down, because the prototype wrap it installed cannot be removed from a page that is already
rendered. `min_rate`/`max_rate` are sorted rather than validated: the generic settings form
writes the spinboxes without parsing them back, so rejecting a crossed pair would make the
whole section unreadable and take its own settings panel down with it. The persisted key is
`audio_speed.rate`; delete it to forget the rate.

## 2026-08-25 — Export / Import one note type's Smart Notes setup

**What:** a note type's whole Smart Notes configuration can be written to a file and imported
into another collection. A bundle carries four things, because three of them do not travel with
the collection config and a config-only copy imports cleanly and then fails to generate: the
note type schema, the per-field rules (prompts, tool chains, providers, the dependency graph),
the SOURCE of every `user:` tool the chains name, and the decks as NAMES (ids are
per-collection). On import, a name that already exists offers two answers — a second note type
under a new name, or the existing one with a field mapping — and import is two round trips, so
what would be rewritten or dropped is shown before anything is written. Two footer buttons in
the Smart Notes dialog; `tests/smoke/run_transfer_smoke.py` drives them against real Qt.

**Why:** settings sync, but only inside one AnkiWeb account and only as a whole. Carrying ONE
note type to another machine, profile or person had no route at all. The case that prompted it:
a 35-field vocabulary note type with 34 rules, a 60-edge graph and a user-authored tool, on a
macOS machine, needed on a Windows one.

**Files:** `src/omnia/plugins/smart_notes/transfer/{bundle,remap,collection}.py` (new),
`src/omnia/gui/smart_notes/dialogs/controllers/transfer.py` (new),
`src/omnia/gui/smart_notes/web/11-transfer.js` + `page.html` + `page.css`,
`engine/interpolation.py` (`rename_field_refs`), `core/anki_compat.py` (`update_progress`),
`tests/plugins/smart_notes/transfer/`, `tests/smoke/run_transfer_smoke.py`.

**How to verify:**
```
pytest tests/plugins/smart_notes/transfer/ -q          # 64 unit tests, headless
python tests/smoke/run_transfer_smoke.py               # 12 checks, real Qt + real collection
```
The smoke script does NOT go through `aqt.run()` — Anki's single-instance key is
`anki{checksum(username)}`, the USER and not the base folder, so a second Anki cannot run beside
your own. See `run_smoke.py` for the per-platform interpreter invocation.

**Safety:** a bundle can come from another person, and a carried ``user:`` tool is Python
that Omnia executes. Importing therefore installs NOTHING by default: the modal lists each
carried tool with ``risky_operations`` and its full source behind a toggle, and only ticked
tools are written and loaded. This is the same read-and-run review the Tools tab requires,
and it is the add-on's only real boundary — the import allowlist stopped being one when it
had to permit ``os`` and ``subprocess``. An unticked tool is reported, and the chains using
it simply do not run, which is the already-handled `missing tool` path.

**Overwrite keeps what it was not asked to replace** — and that covers the WHOLE config,
not just the rules. The mapping table is the user's statement of what the file gets to
write; a rule on a target field the mapping never names is work they never offered up, so
it survives. So do `base_field` when the file's has no counterpart here (a cleared base
makes every prompt-less rule generate from nothing — kept but inert), `decks` when the file
names none that resolve (`[]` means ALL decks, so taking the file's empty list switches
generation on in decks the user excluded), `node_positions`, and any key only a newer Omnia
knows (ADR-010). The alternative — replacing the whole config
entry — destroyed local rules silently, and the warning above the button said the opposite.

**The modal previews the real plan.** Every change of mode, mapping, name or tool approval
calls `preview_import`, which runs the SAME `plan_import` the apply runs and shows its
warnings above the Import button. A second, hand-written description of what would happen is
exactly the thing that drifts from what does.

**Notes / rollback:** the hard part is that a field name is written down in SIX places — the
rule, `base_field`, `depends_on`, `node_positions`, the prompt's `{{refs}}` and a tool's params
— and a rename reaching five of them yields a config that still loads, still renders, and is
quietly wrong. Tool params have no fixed key to rewrite (`sentence_field`, `source_field`,
`word_field`, whatever a user tool invented), so `remap` asks each tool through
`Tool.referenced_fields`, the same contract the dependency graph uses; a tool that declares
nothing is REPORTED rather than guessed at. Five review rounds each found a real defect, all in the same
region: an imported `user:` tool was written to disk but never REGISTERED, so `get_tool` returned
None and the remap left its params on the old names (fixed by write-then-load before the remap);
a declared param naming a field with no counterpart was silently kept (now
`dropped_tool_params`); the install itself executed a stranger's code unattended (now the
per-tool approval above); overwrite destroyed the target's own unmapped rules while
promising not to (now the merge + the pre-apply preview); and that merge then covered only
`fields`, so the base field and deck scope were still clobbered. Rollback is removing the two
buttons — the format is a file, nothing migrates.

---

## 2026-08-22 — Generation defaults from a live benchmark: 8 workers, K stays 10

**What:** `max_concurrent_generations` ships at **8** instead of 1;
`OMNIA_SMART_NOTES_BATCHING` / `batch_notes_per_call` stay at **10** (they were briefly moved to
20 and moved back); `OMNIA_MAX_CONCURRENT_REQUESTS` stays 0. A live benchmark
(`tests/benchmarks/smart_notes_live.py`) and the raw rows of all three measurement sessions
(`tests/benchmarks/data/`) are now part of the repo, so a default can be re-derived rather than
taken on trust. The prune that hides these two keys from the synced blob is now on PROVENANCE
(`__fields_set__`) rather than on equality with the current default. See ADR-018.

**Why:** the previous defaults came from `smart_notes_throughput.py`, a fake rig whose latency
model is a parameter rather than a measurement — it charges a chunk per OUTPUT ITEM, so K answers
in one call cost exactly what K calls cost and grouping could only ever measure slower. That
artefact had been quoted forward into a source comment, an ADR, this file and a user-facing
tooltip that told people grouping was "measurably SLOWER". A live session then produced the
opposite result and it, too, was briefly shipped — and **it did not reproduce**.

**What reproduced, and what did not.** Both sessions ran the same harness against the same
collection with the same settings and the same account.

| comparison | 100-note session | 20-note session | verdict |
|---|---|---|---|
| 4 → 8 workers, K = 1 | 1851.8–1958.4 s → 1210.4–1297.8 s | 370.9–393.7 s → 206.3–221.5 s | **established** (ranges do not overlap, twice) |
| requests, 8 workers | 1300 → 794.5 (K=10, −39%) → 574.5 (K=20, −56%) | 260 → 152.5 (−41%) → 106 (−59%) | **established** |
| K on wall clock, 8 workers | 8x1 1254.1, 8x10 1162.5, 8x20 1049.5 | 8x1 213.9, 8x10 476.5 (2.2x slower), 8x20 215.2 (tie) | **UNPROVEN — do not claim faster OR slower** |

Within-arm spread was as wide as the between-arm gap (8x20 varied 175.0–255.4 s in the second
session). Two samples of a network-bound arm is not a measurement of it.

**So K = 10 ships for the reason that never depended on the timing study**: a chunk asks for K
answers inside one completion, the measured deck's binding field runs ~677 output tokens at its
longest, and 8192/677 ≈ 12. And **8 workers, not 16** — the 429 column's zero is one generous
Vertex project's quota rather than a property of the world (judgment), 16 is `MAX_WORKERS`
(principle), and the one field 16x10 lost was an `edge_tts` WebSocket timeout in one of its two
runs (n = 1, and on a different provider from the one this knob bounds).

**Files:** `src/omnia/envs.py`, `src/omnia/plugins/smart_notes/config.py` (both defaults, the
prune, the rationale comments), `src/omnia/gui/smart_notes/dialogs/controllers/config.py`
(`_performance_updates` — a save records only a CHANGE), `src/omnia/gui/smart_notes/web/page.html`
(the Advanced tooltip), `src/omnia/gui/smart_notes/web/05-handlers.js` (the four fallbacks),
`engine/{batching,service}.py` docstrings; new `tests/benchmarks/data/` (three sessions' rows +
README), `tests/benchmarks/smart_notes_live.py` (`WriteGuard`, bleed-recall calibration, token and
answer-length columns, the not-HTTP-metered column); `tests/benchmarks/smart_notes_throughput.py`
(a warning that its wall-clock column cannot decide a batching default); tests in
`tests/gui/{test_smart_notes_html,test_smart_notes_dialog_deps}.py` and
`tests/plugins/smart_notes/{test_batching,test_store}.py`.

**How to verify:**
`.venv/bin/python -m pytest tests/ -q -m "not llm and not tts and not integration"` →
`2291 passed, 18 skipped, 105 deselected`. Re-derive any quoted table from the committed rows:

```bash
python3 - <<'EOF'
import json, statistics
rows = json.load(open("tests/benchmarks/data/live_100notes_2026-08-22.json"))
by_arm = {}
for r in rows:
    by_arm.setdefault(r["label"], []).append(r["seconds"])
for arm, secs in by_arm.items():
    print(f"{arm:>6} {statistics.mean(secs):8.1f} s  ({min(secs):.1f}-{max(secs):.1f})")
EOF
```

**Numbers this entry deliberately does not repeat**, because they were wrong the first time and
the corrected values are the only ones that reconcile with the committed rows: the twelve
100-note runs contain **four** retries (one each in 4x1 r1, 4x10 r1, 8x20 r2, 16x10 r1), all
network errors and no 429s; their arm time sums to **15,241.8 s = 4 h 14 m**, not 3 h 07 m; fill
was 1700 or 1701 in eleven runs and 1698 in 16x10 r1, so "1700 everywhere else" was not what the
table showed.

**Notes / rollback:** `max_concurrent_generations = 1` is the exact revert to pre-concurrency
execution (no pool is created), and `OMNIA_SMART_NOTES_BATCHING=-1` still switches grouping off
machine-wide. Residuals, all in ADR-018: 8 workers is a **load increase for every existing user**
against a provider account whose 429 behaviour was measured on one generous key; the **bleed
metric catches ~42%** of a constructed neighbour swap and is near-blind (0–12%) on `Definition`,
`Antonyms`, `Meaning (vi)`, part of speech and IPA, so a flat bleed column means "not detected";
about a **third of provider calls (`edge_tts`, WebSocket) never reach the 429 instrument**, so
"zero 429s" is a statement about the HTTP providers only; **batched answers ran ~20% shorter**
than solo ones at both K, which `fields_filled` scores as a success; and **pinning the shipped
default from a blob that never carried the key takes two saves** (set another value, then set it
back) because the controller records only a change.

## 2026-08-21 — K-note batching for smart-notes text fields (LAYER 3)

**What:** A batch run can ask for the SAME field on several notes in one provider call.
`engine/batching.py` groups a wave's eligible fields by
`(note type, field, provider, model, template)`, sends them as one request whose envelope quotes
the user's template verbatim, and routes each answer back **by an explicit opaque id** — never by
position. Anything unmatched falls back to that note's ordinary individual call.
`LLMProvider.generate_json(parts, schema=…)` is the optional half: Gemini enforces the shape
natively, the OpenAI family behind a new `[llm.<name>].json_output`, and every other provider
makes an ordinary text call. **`OMNIA_SMART_NOTES_BATCHING` is K and decides**: `-1` is off (the
pre-LAYER-3 code path), any value `>= 1` is the ceiling the synced
`SmartNotesSettings.batch_notes_per_call` is clamped to, and the default is **10**. See ADR-017.

**Why:** Ten of the measured note type's seventeen enabled fields are pure-AI text on one
provider/model, and every note of the type uses the same prompt template — so fifty notes spent
500 completions asking the same ten questions. The win is the REQUEST COUNT (see the honest
numbers below); it is not a speed feature.

**Why K = 10, and why on by default.** The binding field on the measured deck is
"Synonyms (explained)" at ~385 output tokens p95 and ~677 at its longest. A chunk asks for K
answers inside ONE completion, so K·677 must fit the model's output cap: against Gemini Flash's
8192 that is 8192/677 ≈ 12 in the worst case, and 10 stays under it even when every answer in
the chunk is the longest ever seen. `FieldBudget` shrinks K further, per field, from what that
field's answers actually cost. Default ON because it pairs with
`max_concurrent_generations = 1`: at one worker there is no parallelism for a chunk to
serialise, so the −64% request saving costs nothing. **That interaction is the whole
justification — raise the worker count and K should come down.**

> **CORRECTED (2026-08-22) — see the 2026-08-22 entry at the top and ADR-018.** The output-budget
> half of this paragraph is right and is now the WHOLE justification for K = 10. The pairing half
> is not: `max_concurrent_generations` ships at 8, and "raise the worker count and K should come
> down" was derived from a fake rig's latency model that a real endpoint did not confirm — and
> that a second live session contradicted in the other direction. **K's effect on wall clock is
> unproven either way**; K = 10 stands on 8192/677 ≈ 12 alone.

**Files:** new `plugins/smart_notes/engine/batching.py` (`FieldWork`, `WaveTask`/`SoloTask`/
`ChunkTask`, `SoloPlanner`/`FieldBatchRunner`, `FieldBudget`, `parse_batch_items`, `match_items`,
`collapsed_indexes`); modified `engine/service.py` (`works_for` replaces `units_for`; `batch_planner`),
`integration/batch.py`, `plugins/smart_notes/config.py` (`notes_per_call()` — the single read
site of both knobs), `envs.py` (the flag),
`core/providers/llm/{base,gemini,openai_compatible}.py`, `core/providers/usage.py`,
`core/config/models.py`, `config/providers.example.toml`,
`gui/smart_notes/dialogs/controllers/config.py` and the Advanced-pane web files; new
`tests/plugins/smart_notes/test_batching.py`; `tests/benchmarks/{fakes,smart_notes_throughput}.py`.

**How to verify:**
`.venv/bin/python -m pytest tests/ -q -m "not llm and not tts and not integration"` →
`2272 passed, 18 skipped, 105 deselected`. Then the
benchmark — fake provider, simulated latency, never real quota.

`.venv/bin/python tests/benchmarks/smart_notes_throughput.py --notes 50 --latency 0.05 --workers 3 8`, the rows
that matter for L3 (full output below in the LAYER 1 entry):

```
| configuration                      | wall (s) | speed-up | provider calls | fields | identical |
|------------------------------------|---------:|---------:|---------------:|-------:|----------:|
| baseline (sequential)              |    39.70 |    1.00x |            700 |    850 |     50/50 |
| +L1+L2 (N=3, provider WITH cache)  |    13.79 |    2.88x |            700 |    850 |     50/50 |
| +L1+L2+L3 (N=3, K=10, output=0%)   |     5.31 |    7.48x |            250 |    850 |     50/50 |
| +L1+L2+L3 (N=3, K=10, output=50%)  |    10.34 |    3.84x |            250 |    850 |     50/50 |
| +L1+L2+L3 (N=3, K=10, output=100%) |    15.94 |    2.49x |            250 |    850 |     50/50 |
| +L1+L2 (N=8, provider WITH cache)  |     5.38 |    7.39x |            700 |    850 |     50/50 |
| +L1+L2+L3 (N=8, K=10, output=0%)   |     2.74 |   14.51x |            250 |    850 |     50/50 |
| +L1+L2+L3 (N=8, K=10, output=50%)  |     7.20 |    5.51x |            250 |    850 |     50/50 |
| +L1+L2+L3 (N=8, K=10, output=100%) |    12.82 |    3.10x |            250 |    850 |     50/50 |
```

**Read that table honestly.** `output=` is the fraction of a solo call's latency the fake charges
for GENERATING its one answer; a K-item chunk pays K times that part, because a provider does.
Compare each L3 row against the `+L1+L2` row at the SAME worker count — the speed-up column is
against the sequential baseline and flatters everything. At `output=0%` — the model the first
version of this benchmark used, where output is free — L3 is 2.6× at N=3 and 2.0× at N=8. At
50%, the honest middle, it is 1.33× at N=3 and **0.75× at N=8, i.e. slower than not batching**.
At 100% it loses at both (0.87× and 0.42×). A chunk serialises K answers' worth of generation
into one worker; a pool that wide would have generated them concurrently. **This is why the
shipped default pairs K = 10 with ONE worker: at N=1 there is no parallelism for the chunk to
serialise, so the request saving costs nothing. Raising the worker count should lower K.**

**So: LAYER 3 buys REQUESTS, not seconds. 700 → 250 calls (−64%), every time, at every setting.**
That number depends on no latency model. Turn it on to stay under a rate limit or to cut
per-request overhead; do not turn it on to make a batch finish sooner, and do not turn it on at
a high worker count at all.

> **RETRACTED IN PART (2026-08-22) — see ADR-018.** The half that survives is the one depending on
> no latency model: **LAYER 3 buys REQUESTS.** Everything above about SECONDS does not. `output=`
> is an assumption about how a provider splits a call between fixed overhead and generating
> tokens; nothing in this repo measures it, and at `output=0%` the same rig has batching winning
> everywhere. Against the real endpoint one session had grouping faster at every worker count and
> a second had K=20 tied with ungrouped and K=10 2.2x slower, with each arm's own run-to-run
> spread as wide as the gap between arms (rows in `tests/benchmarks/data/`). So: do not read
> "0.75× at N=8" as a property of the feature, do not read the live session's opposite as one
> either, and note that the shipped default no longer pairs K with one worker — it is 8 workers
> and K = 10, the latter on the output budget alone.

Input tokens are not a free win either. On the long template the envelope amortises
(211,082 → 92,442 prompt chars) but the prefix-cache hits drop 490 → 40; on a one-line template
(`--template short`) the envelope's own boilerplate is bigger than what it replaces and the total
goes UP, 33,664 → 73,424 chars.

Hostile providers (`--corrupt`, 50 notes, N=3, output=50%): **850 fields and 50/50 identical
notes in all five modes**, at roughly 300 calls (`drop-one`, `duplicate-id`), ~840 (`collapse`)
and ~940 (`renumber`, `truncate` — worse than the 700-call baseline). Approximate deliberately:
wave composition depends on thread timing, so the call column moves run to run (`renumber` was
940 on most runs and 890 under instrumentation). The exact part is the fields and the identity.

**Notes / rollback:** `OMNIA_SMART_NOTES_BATCHING=-1` is the rollback, and off is the
pre-batching CODE PATH, not the batching path at width one — `batch_planner(1)` returns
`SOLO_PLANNER`. Residuals, all in ADR-017: **context bleed** (a model answering ten items at
once can let one note's wording drift into another's) is a quality risk no parser can detect —
its degenerate cases are caught by `collapsed_indexes`, which discards any answer string shared
by two or more items whose own inputs differ (PARTIAL collapse included: an earlier whole-chunk
test saw nothing wrong with a reply that copied item 1's answer onto items 2-4 and answered item
5 properly), while the gradual case — a slow drift in wording — remains undetectable; **batching
widens one poisoned note's blast radius from 1 to K**, which matters because the web clipper is
a first-class input path;
the Account dialog's `calls` column drops by ~K (tokens stay whole); per-note fallbacks run
sequentially inside the worker that owned the chunk; and `FieldBudget` is the first `engine/`
state written from a worker, so `engine/` imports `threading` (never `aqt`/`anki`/
`concurrent.futures`). A chunk also sends an EXPLICIT `max_tokens` of `per-item estimate × K`
where the solo path sends none — deliberate, because K answers share one completion and the cap
is what makes truncation deterministic rather than a property of the vendor's default; an
unusable reply both halves K and doubles the per-item estimate, or the half-size retry would ask
for exactly the room that just failed.

---

## 2026-08-21 — Prompt caching for smart-notes text generation (LAYER 2)

**What:** `LLMProvider` grew `generate_cached_text(parts: PromptParts, …) -> (text, usage)`, whose
base implementation concatenates the two parts and delegates — i.e. today's exact call. A text
rule's prompt is now SPLIT at its first `{{ref}}` (`split_prompt` / `prompt_parts_for`) so the
template's instruction head, which is identical for every note of a note type, is offered to the
provider as a cacheable prefix. Gemini and the OpenAI family report how much of the input their
cache served (`usage["cached"]`); OpenRouter can be told to mark the prefix explicitly via a new
`[llm.<name>].prompt_cache_control`, default off. See ADR-016 (LAYER 2 section).

**Why:** Every note of a note type shares one prompt TEMPLATE and differs only in the
interpolated values, but `prompt_for` interpolated before the provider ever saw the string — so
the instructions and one note's values arrived as a single blob with nothing for any prefix cache
to match on.

**Files:** modified `core/providers/llm/base.py` (`PromptParts`, `supports_prompt_cache`,
`generate_cached_text`, and `last_usage` documented as closed to new code),
`core/providers/llm/gemini.py` and `core/providers/llm/openai_compatible.py`,
`core/providers/usage.py`, `core/config/models.py` + `config/providers.example.toml`,
`plugins/smart_notes/engine/{interpolation,rules,generators}.py`; new
`tests/plugins/smart_notes/test_prompt_cache.py`, `tests/providers/test_llm_prompt_cache.py`.

**How to verify:**
`.venv/bin/python -m pytest tests/ -q -m "not llm and not tts and not integration"` →
`2272 passed, 18 skipped, 105 deselected`. Then the benchmark's input-accounting table. L2 must
move the input accounting and NOTHING else — same 700 calls, same 850 fields, 50/50 identical
(row labels verbatim from the run; `--template short` is a separate invocation):

```
| configuration                                       | prompt chars | repeated prefix | share | hits | misses |
|-----------------------------------------------------|-------------:|----------------:|------:|-----:|-------:|
| +L1 (N=3, provider WITHOUT a prefix cache)           |      211,082 |               0 |  0.0% |    0 |      0 |
| +L1+L2 (N=3, provider WITH a prefix cache)           |      211,082 |         184,436 | 87.4% |  490 |     10 |
| ... with a one-line template (--template short)      |       33,664 |          11,466 | 34.1% |  490 |     10 |
```

**The row labels are half the correction, and they are now the labels the benchmark PRINTS.**
They used to read a bare `+L1` and `+L1+L2`, which invited "before L2 nothing repeated, after L2
87.4% repeats"; the entry then quoted corrected labels that existed nowhere in the output, so
reproducing it produced the reading the entry said was wrong. Both rows run identical engine code
and send identical bytes; the split is lossless and has no user switch, so the A/B is between a
provider that has a prefix cache and one that does not — and `_measure` names them that way.

**And 87.4% is a property of the template, not of anyone's deck.** The share is
`prefix / (prefix + value)`, where the prefix is what precedes the first `{{ref}}` — **378
characters** here, not the 386 of the whole interpolated template, a conflation this entry and
both ADRs used to repeat. It is 34.1% with a one-line template; a template that LEADS with a
`{{ref}}` gets zero. The real deck's prompts were never sampled, so no figure here is a
measurement of them — `--template short|long` exists so the number is read as the function it is,
and the benchmark's own advice line now changes with the template instead of telling a reader
running `--template short` to re-run with `--template short`.

**Notes / rollback:** The benchmark counts CHARACTERS, not tokens — the fake has no tokenizer, so
a token column would be a number with no provenance; chars/4 is printed as a labelled estimate.
The repeated-prefix figure is an optimistic bound (the ledger has no TTL and no minimum cacheable
size). Rollback is one line in `TextGenerator.generate`. Residuals: a template that LEADS with
`{{ref}}` gets no benefit; `prompt_cache_control` must stay off for any model not documented to
accept a content array; the authoring paths and the language detector still use `generate_text`
deliberately.

---

## 2026-08-21 — Bounded concurrency for smart-notes generation (LAYER 1)

**What:** Generation is no longer forced to be sequential. Three things landed together: a
process-wide `ProviderLimiter` spent at the HTTP request boundary (`ThrottledHttpClient` wraps
`DEFAULT_HTTP_CLIENT`); a `Dispatch` seam in `engine/` whose default is still one-at-a-time in
the calling thread, with the `ThreadPoolExecutor`-backed `PooledDispatch` in `integration/`; and
a `NoteRun` that walks one note a dependency LEVEL at a time, which the batch runner drives for
several notes at once (cohort → round → wave). One setting, `max_concurrent_generations`,
**default 1 — the pre-concurrency behaviour, with no pool created at all**. See ADR-016.

> **SUPERSEDED (2026-08-22): the default is 8** — see the 2026-08-22 entry at the top and
> ADR-018. `= 1` is still the exact revert; it is no longer what a user gets without asking.

**Why:** On the note type this was measured against (35 fields, 17 with generation on, 8435
notes) the dependency graph puts those 17 fields in only 5 levels of widths 2/4/6/4/1 — fields
inside a level are independent by construction — yet every one of the 17 was a separate serial
round trip, and no two notes ever overlapped. The sequential floor is 5 round trips per note, not
17. Sequential execution was also the only thing throttling the provider, so removing it required
a real bound in the same change.

**Files:** new `src/omnia/core/network/limiter.py`,
`src/omnia/core/concurrency/{dispatch,pool}.py` (the seam and the pool — in `core`, because
neither holds a line of smart-notes),
`src/omnia/plugins/smart_notes/engine/note_run.py`,
`tests/{core/test_provider_limiter,plugins/smart_notes/test_levels,plugins/smart_notes/test_concurrency}.py`,
`tests/benchmarks/{smart_notes_throughput,fakes}.py`; modified `core/network/http.py`
(`ThrottledHttpClient`, the `_open` seam), `core/network/__init__.py` (lazy re-exports, so
importing the limiter no longer drags in every provider), `core/providers/__init__.py` (the unpinned `llm()` AND
`tts()` paths are cached), `core/providers/tts/edge_tts.py` (an explicit permit),
`core/runtime/native_runtime.py` (`default_manager` under a lock), `core/providers/usage.py`,
`core/anki_compat.py`, `engine/{ordering,service}.py`, `engine/tools/{base,pipeline}.py`,
`integration/batch.py`, `plugins/smart_notes/config.py`, and the Advanced pane.

**How to verify:**
`.venv/bin/python -m pytest tests/ -q -m "not llm and not tts and not integration"` →
`2272 passed, 18 skipped, 105 deselected`.

```
$ .venv/bin/python tests/benchmarks/smart_notes_throughput.py --notes 50 --latency 0.05 --workers 3 8
workload: 50 notes x 17 fields (5 levels, widths 2/4/6/4/1), 50 ms per SOLO provider call, long template (386 chars, 378-char cacheable prefix)

| configuration | wall clock (s) | speed-up | provider calls | observed peak | limiter peak | limiter wait (s) | 429s | notes written | fields written | blocked | field errors | identical to baseline |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| baseline (sequential) | 39.70 | 1.00x | 700 | 1 | 1 | 0.00 | 0 | 50 | 850 | 0 | 0 | 50/50 |
| +L1 (N=3, provider WITHOUT a prefix cache) | 13.76 | 2.89x | 700 | 3 | 3 | 0.00 | 0 | 50 | 850 | 0 | 0 | 50/50 |
| +L1 (N=8, provider WITHOUT a prefix cache) | 5.37 | 7.39x | 700 | 8 | 8 | 0.00 | 0 | 50 | 850 | 0 | 0 | 50/50 |
| +L1+L2 (N=3, provider WITH a prefix cache) | 13.79 | 2.88x | 700 | 3 | 3 | 0.00 | 0 | 50 | 850 | 0 | 0 | 50/50 |
| +L1+L2 (N=8, provider WITH a prefix cache) | 5.38 | 7.39x | 700 | 8 | 8 | 0.00 | 0 | 50 | 850 | 0 | 0 | 50/50 |
| +L1+L2+L3 (N=3, K=10, output=0%) | 5.31 | 7.48x | 250 | 3 | 3 | 0.00 | 0 | 50 | 850 | 0 | 0 | 50/50 |
| +L1+L2+L3 (N=3, K=10, output=50%) | 10.34 | 3.84x | 250 | 3 | 3 | 0.00 | 0 | 50 | 850 | 0 | 0 | 50/50 |
| +L1+L2+L3 (N=3, K=10, output=100%) | 15.94 | 2.49x | 250 | 3 | 3 | 0.00 | 0 | 50 | 850 | 0 | 0 | 50/50 |
| +L1+L2+L3 (N=8, K=10, output=0%) | 2.74 | 14.51x | 250 | 8 | 8 | 0.00 | 0 | 50 | 850 | 0 | 0 | 50/50 |
| +L1+L2+L3 (N=8, K=10, output=50%) | 7.20 | 5.51x | 250 | 8 | 8 | 0.00 | 0 | 50 | 850 | 0 | 0 | 50/50 |
| +L1+L2+L3 (N=8, K=10, output=100%) | 12.82 | 3.10x | 250 | 8 | 8 | 0.00 | 0 | 50 | 850 | 0 | 0 | 50/50 |
```

(Verbatim; the two further tables the same command prints are in the L2 and L3 entries.)

**The limiter, measured.** It used to be sized to `workers + 1`, so it could never block — the
pool width was doing all the bounding, and the "peak in flight" column printed the fake
transport's counter rather than the limiter's. Capacity is now `workers`, restored on exit, and
`OMNIA_MAX_CONCURRENT_REQUESTS` can narrow it below the pool.

**One workload, stated once, and ADR-016 quotes these same four rows.** Every run below is
`tests/benchmarks/smart_notes_throughput.py --notes 50 --latency 0.01 --workers 8
--output-share 0.5`, plus the flags in the row's own name; each figure is that run's
`+L1 (N=8, …)` line, and the baseline is its sequential row.

```
| run                                          | wall (s) | 429s | limiter peak | limiter wait (s) | fields |
|----------------------------------------------|---------:|-----:|-------------:|-----------------:|-------:|
| baseline (sequential)                         |    10.02 |    0 |            1 |             0.00 |    850 |
| N=8, provider 429s above 4, NO request bound  |    33.88 |   91 |            8 |             0.00 |    850 |
| N=8, provider 429s above 4, --request-limit 4 |     2.64 |    0 |            4 |             7.89 |    850 |
| N=8, no rate limit,         --request-limit 3 |     3.55 |    0 |            3 |            13.09 |    850 |
```

That is the limiter/retry division of labour with BOTH mechanisms in the rig (the fake transport
now overrides `UrllibHttpClient._open`, so the real `RetryPolicy` runs above it; the previous rig
replaced the whole client and had no retry at all). Retry keeps the run CORRECT under a
systematic 429 — 850/850 fields, 50/50 identical, even at 91 errors — and cannot keep it fast:
backoff makes N=8 finish **3.4× slower than sequential**. The bound is what prevents the storm.
(Wall-clock figures are machine- and load-dependent; the shape — a rate-limited unbounded run
losing to sequential, and the bounded run beating both — reproduces, the third decimal does not.)

**Notes / rollback:** Rollback is the shipped default. Known residuals, all in ADR-016: user
tools may `import urllib` directly and cannot be bounded (`edge_tts` now takes an explicit
permit, so it no longer escapes); a user tool that READS a field it does not DECLARE now races
its de-facto producer; and a user tool's `run` may execute concurrently with itself, which is
stated in `Tool`'s docstring, in `user_tools`' module docstring and as rule 8b of the authoring
prompt. **No behaviour change rides along in `core/`, and two that had been are now reverted on
purpose.** `RecordingLLMProvider` still forces `temperature = 0.7` (honouring the user's
configured per-provider temperature instead is a real fix and a real change in generated text —
it ships on its own, with a release note), and a POST still retries an ambiguous network error
the FULL budget, exactly as before this work; bounding it to one retry to cap a possible
double-charge was written, measured against what it costs (a field the third attempt would have
generated) and reverted. Both are pinned by tests that state the intent, so reversing either is
a deliberate act rather than a tidy-up.

## 2026-08-16 — The UI smoke becomes a real test harness, and moves out of `scripts/`

**What:** `scripts/ui_smoke.py` is now `tests/smoke/run_smoke.py`, and it asserts behaviour
instead of absence-of-exception. Everything else in `scripts/` produces an artefact (an
`.ankiaddon`, an `addons21` layout, a `vendor/` tree, a badge JSON); this produces a pass/fail,
so it belongs with the tests — under `tests/`, but named `run_smoke.py`, because pytest collects
only `test_*.py` and stubbing `aqt`/`anki` (which `tests/conftest.py` deliberately does) would
remove the only reason this harness exists. Fourteen steps now check what the add-on *did*: the
JS that actually reached the reviewer webview carries each injecting plugin's payload on the
side that plugin claims; a real press of an answer button routed through the live
`Reviewer._answerCard` patch comes back as the ease the rules specify (typed_accuracy
substitutes its staged grade, overdue_guard then caps it, and the staged ease is consumed
exactly once); all seven plugins have a step of their own; every Configure dialog is built from
`manager.plugins()` rather than a hard-coded id list; and disabling everything must leave no
transformer, no asset, no Tools-menu action and no rewritten grade behind.

**Why:** The harness had stopped being run and had stopped being true. It could not even import
(no `vendor/universal` on `sys.path` → `No module named 'pydantic'`), three steps pointed at
modules the dialogs refactor had deleted, and its `mw` stand-in was a `SimpleNamespace` — so
`QAction(label, mw)` raised, auto_flip's `on_enable` aborted, the manager's plugin-isolation
boundary swallowed it, `set_enabled` returned a `False` nobody read, and the run printed all
green with six of seven features on and one leaking a web asset plus two pycmd routes past
teardown. It also captured every injected script into `js_log` and reported only how many it had
counted. Its docstring claimed it fired "every gui_hook Omnia subscribes and constructs every
dialog"; it fired 11 of 14 and built 6 of 8. This is the ONLY thing in the repo that runs Omnia
against real `aqt` + real `anki` + real Qt, so what it fails to check, nothing checks.

**Files:** `tests/smoke/run_smoke.py` (moved with `git mv`, rewritten);
`tests/scripts/test_common.py` (the printing-guard net now scans `PRINTING_ENTRY_POINT_DIRS` —
`scripts/` *and* `tests/smoke/` — so the harness stays inside it after the move);
`.claude/JOURNAL.md` (the how-to-verify path).

**How to verify:** `.venv/bin/python -m pytest tests/ -q` → 2157 collected, unchanged by the
move, and `run_smoke.py` is not collected (it appears only as a parametrize id in
`test_common.py`). Then, with Anki's own interpreter:
`QT_QPA_PLATFORM=offscreen "<AnkiProgramFiles>/.venv/bin/python" tests/smoke/run_smoke.py` →
`ALL UI SMOKE STEPS PASSED (14 steps)`, exit 0.

**Notes / rollback:** The harness is hermetic — it seeds a temp config dir from the tracked
`*.example.toml` only (never the live `config/providers.toml`), binds an ephemeral port for
word_lookup (8766 is the port the developer's own Anki is already serving), and keeps
`taskman.run_in_background` a no-op so a `QueryOp` that would call a provider is never executed.
Two settings are written to make otherwise environment-dependent steps deterministic:
`overdue_guard.force_again_after_days = 0` (so the expected ease is the rule's own constant, not
Anki's SM-2 prediction, which moves with the card's due date) and the word_lookup port. The
card is forged overdue by inserting a `revlog` row, not by backdating `card.mod` —
`col.update_card` restamps `mod` to now. Older entries below still name `scripts/ui_smoke.py`;
this log is append-only, so they are left as they were written.

---

## 2026-08-15 — Piper voices download on first use instead of shipping in the package

**What:** The `.ankiaddon` no longer contains the `*.onnx` TTS voice weights (`build_addon.py`
excludes the suffix); the ~5 KB `.onnx.json` + README still ship. A new
`core/providers/tts/voice_models.py` holds `PiperVoiceStore`, which resolves a voice as
`user_files/models/piper/` → the `models/piper/` copy beside the add-on → a one-time download
from the upstream HuggingFace voice repo. Downloads stream through the injectable `ByteStreamer`
seam into a temp file inside the destination dir, verify the pinned byte count + SHA-256, and
`os.replace` into place; progress goes to Anki's progress dialog through the new
`anki_compat.progress_label` (marshalled to the main thread). `PiperTTS` takes an injectable
`store`; both piper runners now share one `_require_model_file` message.

**Why:** The package was 59 MB and 99% of it was one Vietnamese voice — over AnkiWeb's limit, and
every user downloaded it to install AND again on every single update, for a voice most of them
will never play. Package is now ~1 MB.

**Files:** `src/omnia/core/providers/tts/voice_models.py` (new), `.../tts/piper.py`,
`src/omnia/core/anki_compat.py`, `scripts/build_addon.py`, `models/piper/README.md`,
`config/providers.example.toml`, `README.md`, `.claude/CLAUDE.md`,
`tests/providers/test_piper_voice_models.py` (new), `tests/scripts/test_build_addon.py` (new),
`tests/providers/test_sweep.py`.

**How to verify:** `pytest tests/providers/test_piper_voice_models.py tests/scripts -q`, then
`python scripts/build_addon.py` and check the archive has no `*.onnx` and is ~1 MB.

**Notes / rollback:** The checked-in `models/` + its Git LFS setup are untouched — a developer's
local copy still wins over any download. Resolution rejects a weights file whose size differs from
the catalog's, which is what makes an unfetched LFS *pointer* (CI never runs `git lfs pull`) fall
through to a download rather than be handed to piper as a model. The native-runtime toggle's
`size_hint="~50 MB"` is unchanged: it still installs only the venv, and the voice reports its own
size in the download's progress label. The narrow exception to ADR-005's "run paths never
auto-install" — a run path may fetch inert DATA, never a RUNTIME, and must check the runtime
FIRST — is recorded as **ADR-015** in `DECISIONS.md`, which is where the next reader of ADR-005
will look. Rollback = drop `.onnx` from `EXCLUDE_SUFFIXES`.

---

## 2026-08-15 — smart_notes Try-it: a test form built from the tool, not a fixed one

**What:** The Tools tab's "Try it" panel now renders ONE control per input the tool declares, and
renders its result by the kind produced. New on the Tool contract: `input_kinds`
(`Mapping[str, str]`), `INPUT_KINDS` (`text/image/audio/video/file`) and `INPUT_KIND_EXTENSIONS`,
re-exported from `engine.tools`. A text row is typed into and carries its own attach; a media row
opens a browser filtered to its family. Output: text inline, image as name + icon into the existing
lightbox, audio/video as name + icon handed to Anki's own `av_player`. `MediaSampleStage` became
multi-slot (one staged file per input, name-collision guarded) and copy-then-replace.

**Why:** The panel showed one textarea called "Sample" plus a PERMANENT "Choose file…" button
whatever the tool read, so a tool taking a word and a clip got one undifferentiated box, and a
pure-text tool carried a browse button it had no use for. The cause was a gap in the contract, not
the CSS: a tool declared what it PRODUCES (`kinds`) and WHICH fields it reads
(`referenced_fields`), but nothing said what those fields HOLD — and one generic box is the only
honest form to draw when that is unknown.

**Files:** modified `plugins/smart_notes/engine/tools/{base,user_tools,media_sample,__init__}.py`,
`plugins/smart_notes/authoring/tool_author.py`, `gui/smart_notes/dialogs/controllers/user_tools.py`,
`gui/smart_notes/web/{page.html,page.css,10-usertools.js}`; tests in
`tests/gui/test_smart_notes_user_tools_ui.py`, `tests/plugins/test_smart_notes_{user_tools,media_sample}.py`.

**How to verify:** `pytest tests/ -q` → `1990 passed, 68 skipped, 15 xfailed`. Then LIVE, which is
the part that matters here — Anki against a throwaway `ANKI_BASE`, driven over CDP, on BOTH
platforms. A draft declaring `{"Word": "text", "Clip": "audio", "Pic": "image"}` gives, identically
on macOS 25.09.2 and Windows 26.08.1:

```
["Word📎", "Clip📎 Choose audio…", "Pic📎 Choose image…"]
{"hasOldPick": false, "hasOldSample": false, "inputsHost": true}
```

and real runs producing real bytes render each kind:

```
image  🖼️ pngdemo.png — 70 bytes    [🔍 View]
audio  🔊 wavdemo.wav — 244 bytes   [🔊 Play]
video  🎬 mp4demo.mp4 — 512 bytes   [🎬 Open]
```

**Notes / rollback:** Inputs are read from the draft source by AST, NEVER by `exec`. Compiling the
draft is the only other way to reach the ClassVar and it would run the module BEFORE the risk
banner — inverting the one safety property this flow is built on. The cost: a COMPUTED
`input_kinds` cannot be read, so that tool falls back to a single row, and that row keeps its own
attach button, so nothing becomes untestable. A blank-default param (meaning "this rule's first
prompt reference") is declared under `"Sample"` rather than being given an invented default; an
earlier revision did invent one and silently disabled that fallback for every generated tool.
Produced mp4/H.264 and m4a/AAC do NOT decode in Anki's QtWebEngine (verified against the shipped
Qt 6.8.2 via `data:`, `blob:` and `http://`), which is why playback is handed to `av_player`
rather than to an in-page element. To reverse, revert the branch; saved tools that declare nothing
already behave exactly as they did before.
## 2026-08-15 — Providers: one generic registry for both kinds; the LLM builder table is gone

**What:** The provider seam now has ONE registration mechanism instead of two. New root-level
`core/providers/base.py` (`ProviderBase`: `name` / `requires_api` / `from_config`) and
`core/providers/registry.py` (`ProviderRegistry`, a `Mapping` subclass owning `register` /
`create` / `names` / `classes` / `requiring_api` / `keyless`), bound once per kind in
`llm/registry.py` (`@register_llm`, `LLM_REGISTRY`) and `tts/registry.py` (`@register_tts`,
`TTS_REGISTRY`). `core/providers/llm/factory.py` is **deleted**: its three `_build_*` closures
moved verbatim into `from_config` classmethods on the providers they built, and its two
name-keyed dicts collapsed into the registry. No provider was renamed, added, or removed —
`available_llm_providers()` / `available_tts_providers()` return the identical lists. See
**ADR-014**.

**Why:** TTS self-registered while LLM carried a hand-maintained `_BUILDERS` table plus a
parallel `_PROVIDER_CLASSES` map that existed only so callers could read `requires_api` without
building a provider — two dicts and a test whose whole job was to catch them drifting. The
duplication had already leaked out of `core/`: `plugins/smart_notes/account.py` imported the
private `_PROVIDER_CLASSES` to get a provider's class name, the last plugin→core private reach
in the tree. A third provider kind would have arrived to two patterns and no reason to pick one.

**Files:** added `core/providers/base.py`, `core/providers/registry.py`,
`core/providers/llm/registry.py`, `tests/providers/test_provider_registry.py`; deleted
`core/providers/llm/factory.py`; modified `core/providers/{llm,tts}/base.py`,
`core/providers/llm/{__init__,gemini,gemini_vertex,openai_compatible}.py`,
`core/providers/tts/{__init__,registry}.py`, `plugins/smart_notes/account.py`,
`tests/providers/{test_provider_metadata,test_sweep,test_tts_registry}.py`,
`tests/core/test_config.py`, `.claude/CLAUDE.md`, `.claude/DECISIONS.md` (ADR-014).

A review pass then found the one thing the split had missed: `_OPENAI_DEFAULTS`, the base-URL
table for the openai family, existed byte for byte in BOTH `llm/openai_compatible.py` and
`tts/openai_compatible.py`. It describes vendor HTTP endpoints — not text, not audio — so it is
the most kind-agnostic data in the layer and belongs at the root. Added
`core/providers/openai_family.py` (`OPENAI_FAMILY_BASE_URLS` + `openai_family_base_url`) with
`tests/providers/test_openai_family.py` asserting BOTH kinds resolve through it, plus the LLM
default provider, which had been pinned on the TTS side only. Same pass removed `get_tts()`
(zero callers) and the `registered_tts_providers()` synonym.

**How to verify:** `pytest tests/ -q` → `1945 passed, 68 skipped, 15 xfailed in 112.57s` (1904
before this branch; the six deleted TTS-only/vacuous tests are replaced by the new
`test_provider_registry.py` and `test_openai_family.py`, and the branch also carries the
`tests/scripts/` suite). `mypy src/omnia/core/providers` → `Found 107 errors in 42 files
(checked 24 source files)`, the same pre-existing count as before, none in the new modules. The
names are a persisted contract, so check them without a harness:

```bash
.venv/bin/python -S -c "import sys;sys.path[:] = [p for p in sys.path if 'site-packages' not in p and '.venv' not in p];sys.path.insert(0,'src');sys.path.append('vendor/universal');from omnia.core.providers import available_llm_providers as a, available_tts_providers as b;print(a());print(b())"
# ['gemini', 'gemini_vertex', 'openai', 'openai_compatible', 'openrouter']
# ['edge_tts', 'google_cloud', 'google_translate', 'openai', 'openai_compatible', 'openrouter', 'piper', 'viettts']
```

**Notes / rollback:** Three constraints the mechanism now imposes, each pinned by a test and
spelled out in ADR-014: `register` must not stamp `cls.name` (one class serves several names,
and the usage rows join on that name); `from_config` must be defined on the class, never
inherited (`GeminiVertexProvider` would otherwise inherit Gemini's and demand an `api_key`); and
`from_config` must stay pure construction, because `ProviderHub.llm()` calls `create` under its
cache lock. `test_provider_metadata.py` now also freezes both public name lists as hand-written
literals — every other guard in that file is derived from the registry and would pass even if a
name vanished. To reverse, restore `factory.py` from git and re-point `llm/__init__.py` and
`account.py`; the `from_config` classmethods can stay (nothing else depends on their absence).

---

## 2026-08-14 — smart_notes tools: one chain rule, honest dependency edges, a picker that refuses guesswork

**What:** Three shared seams changed at once. (1) **The chain has exactly one rule** — run the
tools in the configured order, fall through on every failure. `TerminalToolError` (a tool
halting the chain) and `Tool.exclusive` + `registry.chain_conflict` (a tool refusing to share
one) are removed; see **ADR-012**, which supersedes ADR-011. (2) **Tool-param dependency edges
are labelled honestly**: a param naming a field was always a prerequisite, but the graph marked
those edges `derived=False` — "the user drew this" — so they rendered solid and Delete silently
no-op'd on them. They are now `derived` plus a new `from_tool` flag, and Delete names the Tools
picker instead of doing nothing. (3) **`Tool.required_params`** — a blank field param resolves
to a fallback the UI cannot show, so Done now refuses while one is blank, naming the tool and
the param. Plus `Tool.uses_provider` (deliberately NOT the inverse of `deterministic` —
`cloze_audio` is both), a lock narrowed to Type + Prompt, a randomised preview note, and
`match_word_forms` removed (inflections always match).

**Why:** The picker showed an ordered list the runtime would sometimes decline to run and
sometimes stop halfway, for reasons belonging to one tool; the settings row lied about which
cells applied and about what the lock froze; and a `cloze` row's dependency on the two fields
it reads was invisible in the graph.

**Files:** `plugins/smart_notes/engine/tools/{base,pipeline,registry,cloze,cloze_audio}.py`,
`plugins/smart_notes/engine/graph.py`, `gui/smart_notes/html.py`,
`gui/smart_notes/web/{03-render,06-graph,09-tools}.js`, `gui/smart_notes/web/page.css`,
`core/anki_compat.py`, `.claude/DECISIONS.md` (ADR-011 superseded, ADR-012 added).

**How to verify:** `pytest tests/ -q` (1713 passed). For the UI half, render the page with a
live tool catalog and drive it over CDP: a `cloze`-only row fades Provider/Model while a
`cloze_audio` row keeps Provider/Voice; locking a row disables only the Type select; Done is
refused while a required field param is blank and the message narrows as they are filled;
pressing Delete on a tool edge in the Dependencies view answers *"'Cloze' reads 'Sentence' in
its Tools settings"*.

**Notes / rollback:** The accepted cost of the ordering rule is in ADR-012 and pinned by
`test_a_tts_tool_after_it_speaks_the_answer_and_that_is_the_configured_rule`: a field
configured `[cloze_audio, <any tts tool>]` whose `cloze_audio` fails will have the next tool
speak the answer. `cloze_audio`'s own guarantee is unchanged — it masks or it raises, and never
declines. To reverse, restore the three symbols named in ADR-011 and write an ADR superseding
ADR-012.

---

## 2026-08-14 — smart_notes user-authored tools: describe a transform once, run it forever for free (Phase 4)

**What:** A global **Tools tab** where the user describes a transform in plain English ("from
the audio filename, extract the extension"), an LLM writes a complete `Tool` subclass, the dialog
shows the **entire source unedited**, the user runs it on a sample, and only then can save. The
result is a plain Python file at `user_files/tools/<slug>.py`, imported at plugin start so its
`@register_tool("user:<slug>")` runs — after that it is an ordinary registered tool: same picker,
same params form, same prerequisites, same failure taxonomy, and **no LLM call at run time**.
New: `engine/tools/user_tools.py` (`UserToolStore` = one file per tool, `UserToolLoader` =
guarded compile + register, `ImportGuard`, `ReviewGate`, `UserToolTester`),
`authoring/tool_author.py` (the one LLM call + a worked example the tests load and RUN),
`gui/.../controllers/user_tools.py` + `web/10-usertools.js` + the tab pane, `unregister_tool` on
the registry, and `SmartNotesSettings.fields_using_tool` so a delete can name the affected fields.

**Why:** Anything that can be done without calling the LLM should be, because every LLM call
costs tokens. A transform a model does not need to think about should not pay a model every
time. The step-DSL designed for this was rejected in favour of real Python (plan decision 3).

**Security — the design delta that makes real Python defensible (stated plainly, per the module
docstring):** a user tool runs **in-process, at the add-on's full trust level** — collection,
filesystem, network, keys. There is no sandbox and none is claimed. What makes it acceptable is
the *provenance*, and all of it is enforced: (1) the user wrote the description; (2) the FULL
source is shown, never a summary; (3) `ReviewGate` refuses `user_tool_save` unless that exact
source was test-RUN in this session (keyed by digest, so editing re-arms it) — the disabled Save
button is only the courtesy, the controller is the rule; (4) the artefact is a file on THIS disk in
`user_files/`, which AnkiWeb does **not** sync, so approving code on one machine can never execute
it on another — a device without the file resolves the chain entry to `unknown_tool` and falls
through, exactly like an uninstalled builtin. What would NOT be acceptable and is absent:
auto-saving without review, importing a tool from a URL/shared deck, or putting the source in the
synced collection blob (the rejected design's cross-device execution vector). `ImportGuard` is an
allowlist on imports + a few builtin calls (`open`, `eval`, `__import__`, …) and is documented, in
code and here, as a **speed bump, not a boundary** — `__import__` via `getattr` defeats it; its job
is to catch a generation that ignored its instructions so the source the user reads is the source
that runs.

**Files:** `src/omnia/plugins/smart_notes/engine/tools/user_tools.py`,
`src/omnia/plugins/smart_notes/authoring/tool_author.py`,
`src/omnia/gui/smart_notes/dialogs/controllers/user_tools.py`,
`src/omnia/gui/smart_notes/web/10-usertools.js` (new); `engine/tools/{registry,__init__}.py`,
`plugins/smart_notes/{__init__,config}.py`, `authoring/__init__.py`, `gui/smart_notes/html.py`,
`dialogs/studio.py`, `dialogs/controllers/__init__.py`, `web/{page.html,page.css,05-handlers.js}`,
`envs.py`; tests `tests/plugins/test_smart_notes_user_tools.py` (63) and
`tests/gui/test_smart_notes_user_tools_ui.py` (23).

**How to verify:** `pytest tests/ -q` (1700 passed, 125 skipped) + `pre-commit run --files …`. The
load-bearing tests: a module that raises at import is skipped, logged and does not stop its
siblings; a file registering `ai` (or any bare name) is rolled back and cannot shadow a builtin; a
loaded tool runs through the REAL `GenerationPipeline` against a context whose `providers` raises
on ANY attribute access (proving zero token spend) and its params feed `rule_referenced_fields`
like a builtin's; `user_tool_save` is refused before a test run and after an edit. The worked
example inside the system prompt is itself loaded, guard-checked and executed by the suite, so the
prompt and the loader cannot drift. End to end: `python scripts/install_addon.py`, open Smart Notes
→ ⚙ Options → **Tools** → New tool.

**Notes / rollback:** No persisted key is added — a field chain still stores only the tool NAME, so
the synced blob is unchanged and old devices are unaffected. The `user_files/tools` folder is
created on first save. `on_disable` unregisters exactly what the loader registered. Test runs and
generation both go off the Qt thread via `run_in_background` (a user tool is arbitrary Python; the
main thread must not be what finds that out). Reverting the PR removes the tab and the loader;
existing tool files stay on disk, harmless and unloaded. Follow-ups deliberately not done:
export/import of tools between devices, and a params form in the test box (the system prompt
requires a default for every option, so defaults always run).

---

## 2026-08-14 — smart_notes `cloze_audio`: listening-cloze audio that never speaks the answer (Phase 3)

> **Partly superseded the same day.** The `TerminalToolError` / `Tool.exclusive` mechanisms
> described below were removed — see the "one chain rule" entry above and **ADR-012**. What
> still holds is the tool's own guarantee: it masks or it raises, and never declines.

**What:** `engine/tools/cloze_audio.py` registers `cloze_audio` (`kinds={"tts"}`,
`deterministic=True` — it calls TTS, never an LLM). It splits the source field at the spans that
must stay unheard, synthesizes the surrounding segments through the SAME resolved voice, measures
the hidden word by synthesizing it once, and splices silence (or a beep) of exactly that many
frames in its place, fading every join. Spans come from the `{{cN::…}}` markers the source already
carries (the `cloze` → `cloze_audio` chain) and otherwise from `ClozeRewriter.occurrences`, now
public so both tools share one matcher — located in the RAW value, because `strip_markup` unwraps a
cloze to its answer. WAV voices (piper/viet-tts) splice with `core/audio/wav.py` and nothing to
install; MP3 voices go through a new `audio` native runtime (pip `av`, ADR-005) driven by
`core/audio/sidecar.py` + a bundled `sidecar_cli.py`, which only ever crosses the codec boundary —
the splice stays in tested pure Python. Three supporting changes: a new
`TerminalToolError` that STOPS the pipeline chain, `ResolvedVoice` extracted from `TTSGenerator` so
both callers resolve a voice identically, and `BatchSummary.errored_note_ids` (graft #4) so a note
whose every field errored is kept for retry instead of being discarded as "empty".

**Why:** A TTS field pointed at a cloze field reads the answer out loud, because `strip_markup`
unwraps `{{c1::survive}}` to `survive` before synthesis. The user's two locked decisions shaped the
rest: (1) never speak the answer — so an unmaskable field must NOT fall through, which the existing
outcome taxonomy could not express (every outcome AND every exception falls through, so
`[cloze_audio, ai]` would hand the sentence straight to plain TTS). Hence `TerminalToolError`, and a
guard around the whole produce phase so a failure in code this tool merely CALLS (an unconfigured
Auto-detect voice raises an ordinary `ProviderError`) cannot reopen the leak. (2) every TTS backend
must work — so the `av` sidecar is required scope, not optional, and until it is installed an MP3
voice hard-fails with an "install the audio runtime in Advanced" message rather than degrading.

**Files:** `src/omnia/plugins/smart_notes/engine/tools/cloze_audio.py`,
`src/omnia/core/audio/{sidecar.py,sidecar_cli.py}` (new);
`core/audio/__init__.py`, `core/text.py` (`CLOZE_RE` made public),
`engine/generators.py` (`ResolvedVoice`), `engine/tools/{base,pipeline,cloze,__init__}.py`,
`engine/__init__.py`, `integration/batch.py`; tests
`tests/plugins/test_smart_notes_cloze_audio.py`, `tests/core/test_audio_sidecar.py` (new) plus
additions to `test_smart_notes_{tools,batch}.py`. No GUI change: the picker renders the params from
the model's JSON schema and the Advanced tab renders the new `audio` section from the registry.

**How to verify:** `pytest tests/ -q` (1552 passed, 125 skipped) and
`pre-commit run --files <changed>`. The load-bearing test is `TestNeverSpeaksTheAnswer`: a fake voice
encodes the text it was asked to say into its own samples, so the produced clip is decoded back and
asserted not to contain the answer, and each failure path (no span, params that will not parse, MP3
without the runtime, provider down, unconfigured voice, an unexpected bug) is asserted to raise
`TerminalToolError` and to stop a `[cloze_audio, ai]` chain dead. Frame math is checked at 22050 Hz
mono. The sidecar transcode runs for real in `TestRealTranscode`, marked `integration` and skipped
wherever PyAV is absent (CI included): `pip install av && pytest -m integration
tests/core/test_audio_sidecar.py` — verified against PyAV 18.1.0. End to end, install with
`python scripts/install_addon.py`, enable "Audio codec" in Options → Advanced, and generate a
cloze-audio field on an edge_tts voice.

**Notes / rollback:** `TerminalToolError` is the only new chain semantic — an ordinary `ToolError`
still falls through, which a test pins. The sidecar CLI is decode/encode ONLY (files in, files out:
Windows opens the standard streams in text mode and would corrupt audio on a pipe); re-encoding to
MP3 keeps media small, and libmp3lame rate support is handled by falling back to 44100. `av` is
never auto-installed. Reverting the PR removes the tool and the runtime; no persisted key is renamed
and a field that never used `cloze_audio` is untouched.

**Second review round (same day, four fix commits on the branch).** (1) `parse_params` runs inside
the pipeline's attempt guard but BEFORE `run`, so a `ValidationError` on stored params was an
ordinary error attempt and `[cloze_audio, ai]` fell through to `ai`, which spoke the answer —
reachable from a newer release's value for a known key (ADR-010), a hand-edited blob, or the
picker's own `Number("1e999")` → `Infinity` → `null`; the tool now overrides `parse_params` and
re-raises `TerminalToolError`. (2) `availability()` returned a reason whenever the audio runtime was
missing and the picker gated on it, so a user on the bundled piper voice — for whom the tool works
with nothing installed — could not enable it; availability is advisory per the `Tool` contract, the
picker now gates only on "not installed here" / "wrong field type", and the tool's report renders as
a note. (3) The sidecar encoded mono voices as stereo (no layout on the output stream), doubling
every clip. (4) Graft #1 shipped after all — see below. (5) The provider-name lists are derived from
`TTS_REGISTRY.audio_ext` (`tts_providers_with_ext`) instead of two hardcoded, already-drifted
strings. Also: the codec runtime is injected through `ToolContext.audio` rather than reached for via
the process-wide `default_manager`.

**Residual risk, stated plainly (graft #1).** The terminal failure only protects a device that HAS
the tool. A `[cloze_audio, ai]` chain synced to an older Omnia resolves the entry to `unknown_tool`,
degrades, and `ai` speaks the sentence with the answer in it. That cannot be fixed from this side —
an older device cannot be retrofitted — so the mitigation IS: the picker warns whenever a
text-to-speech tool follows `cloze_audio` in a chain, and no chain this build writes itself ever
places one there (`default_tool_chain()` is the single `ai` tool, pinned by a test). Users on mixed
versions should upgrade every device before configuring such a chain.

---

## 2026-08-14 — smart_notes `cloze` tool + the per-row Tools picker (Phase 2)

**What:** The first deterministic tool and the UI that lets a user choose it.
`engine/tools/cloze.py` registers `cloze` (`kinds={"text"}`, `deterministic=True`): it wraps the
base word inside a sentence field as `{{c1::…}}`, matching inflected forms in BOTH directions
(the promoted de-inflector only walks inflected → base, so the sentence's own tokens are
de-inflected too — verified by probe before designing), scanning only the field's plain-text
spans so a match never starts inside an HTML tag, a `[sound:…]` reference, an entity or an
existing cloze, and rewriting the ORIGINAL value. Params (`sentence_field`, `word_field`,
`match_word_forms`, `separate_cards`, `mask`) are a `PersistedModel` (ADR-010) whose JSON schema
drives a generated mini-form in the new Tools column: a per-row modal with include checkboxes,
▲/▼ ordering and greyed-out entries carrying their `availability()` reason, painted from a
`window.__SN_TOOLS` catalog baked into the dialog like `__SN_CATALOG`. `BatchSummary` gains
`unfilled` (chain produced nothing, nothing broke) and `tool_fallbacks` (a NON-first tool
produced — the pipeline now stamps `GenerationResult.tool`).

**Why:** A `[cloze, ai]` chain is the whole point of the tools plan: cloze produces for free and
the LLM is called only when it declines (a test asserts the fake LLM is never invoked on the hit
path). `tool_fallbacks` makes a deterministic first tool that quietly stops matching — and is
therefore billing the LLM on every note — visible in the summary instead of only in the log.

**Files:** `src/omnia/plugins/smart_notes/engine/tools/cloze.py` (new),
`engine/tools/{__init__,pipeline}.py`, `engine/{generators,rules}.py`, `config.py`
(`SmartNotesFieldRule.base_field`), `integration/batch.py`, `gui/smart_notes/html.py`,
`gui/smart_notes/web/09-tools.js` (new) + `{page.html,page.css,03-render.js,04-modal.js}`,
`gui/smart_notes/dialogs/{studio.py,prompt.py,controllers/authoring.py}`;
tests `tests/plugins/test_smart_notes_cloze.py`, `tests/gui/test_smart_notes_tools_picker.py`,
plus additions to `test_smart_notes_batch.py` / `test_smart_notes_dialog_deps.py`.

**How to verify:** `pytest tests/ -q` (1468 passed) and
`pre-commit run --files <changed>`. The five sync points a dropped chain hides behind
(`collectRows`, `row_to_payload`, `field_configs_from_payload`, `SmartNotesFieldConfig.tools`,
the row Preview path) are covered end-to-end by `TestFiveSyncPoints` +
`TestPreviewRunsTheRowsToolChain`; the picker itself was additionally driven in jsdom (tick /
reorder / params / Done / Cancel / type-change reset, and the `save` + `preview` payloads).

**Notes / rollback:** `on_preview` now builds its rule through `compile_field_rule` instead of
field-by-field, which is what makes the preview inherit the chain — the one behavioural
side-effect (a promptless row's base source is no longer a derived dep) is compensated in
`_preview_inputs`. Reverting the PR restores the AI-only path: an empty `tools` chain still
compiles to `("ai",)` and no persisted key is renamed. Phase 3 (`cloze_audio`) needs
`core/audio/wav.py` and must NOT reuse plain TTS on a clozed field — `strip_markup` unwraps
cloze to the answer.

---

## 2026-08-14 — smart_notes tool seam: ToolRegistry + GenerationPipeline (Phase 1)

**What:** Field generation now runs through a per-field TOOL CHAIN instead of the service's
one-strategy-per-kind dispatch. New seam under `plugins/smart_notes/engine/tools/`: a `Tool` ABC
with the outcome taxonomy (`Produced` / `NotApplicable` / `Empty`, breakage = raise), a
`@register_tool` registry mirroring `@register_tts`, and a `GenerationPipeline` that runs a rule's
chain in order until one tool produces, recording every attempt. The whole pre-existing LLM/TTS
path is repackaged as exactly one registered tool, `ai`, and a field with no configured chain
compiles to `("ai",)` — so behaviour is unchanged (a 27-scenario differential harness against
`origin/main` found zero difference). Config gains one additive key,
`SmartNotesFieldConfig.tools`; `FailedField` gains `kind` (`"error"` vs `"unproductive"`) so an
exhausted chain is still isolated per field.

**Why:** Phases 2-4 need deterministic tools (`cloze`, `cloze_audio`, user-authored tools) that
can decline and fall through to the LLM, and the choke point had no place to put them. Doing it
as a behaviour-identical refactor first keeps the risky part (the deterministic tools) off the
critical path.

**Files:** `plugins/smart_notes/engine/tools/{base,registry,pipeline,ai,__init__}.py` (new),
`engine/service.py`, `engine/rules.py`, `engine/__init__.py`, `plugins/smart_notes/config.py`,
`gui/smart_notes/html.py`, `gui/smart_notes/dialogs/controllers/config.py`,
`tests/plugins/test_smart_notes_tools{,_golden}.py`, `tests/plugins/test_smart_notes_store.py`,
`tests/gui/test_smart_notes_{html,dialog_deps}.py`.

**How to verify:** `pytest tests/plugins/test_smart_notes_tools.py
tests/plugins/test_smart_notes_tools_golden.py tests/plugins/test_smart_notes_store.py
tests/gui/test_smart_notes_html.py -q`. The golden suite pins byte-identical generation for a
legacy (`tools=[]`) config against a fake LLM; the store suite pins that a legacy config still
writes NO `tools` key.

**Notes / rollback:** Three things a future reader must not "clean up":
1. **A large part of the new surface has no production consumer in Phase 1 — by design.**
   `ToolError`, the `Empty` outcome, `Tool.availability`, `Tool.params_model`,
   `Tool.referenced_fields`, `tools_catalog()` and `FailedField.kind` are the forward contract
   the deterministic tools and the Phase-2 tools picker are built against (the plan's §3/§8), not
   accreted cruft. They are exercised by the tests through fake tools. Deleting them as dead code
   would have to be undone in Phase 2.
2. **`SmartNotesFieldConfig.dict()` deliberately omits an empty `tools`.** The blob syncs, and a
   device on a release from before ADR-010 still validates it with `extra="forbid"` and has no
   `try` around `SmartNotesStore.load()` — an unknown key there crashes it on every note-add hook.
   Omitting the key keeps a legacy config's persisted bytes identical to a pre-tools build's, so
   the key first appears only when a user actually configures a chain.
3. **The dialog save path merges the stored chain back.** The fields table has no tools column
   yet, so `field_configs_from_payload(rows, stored)` carries `tools` over from the persisted row;
   rebuilding the row from the payload alone silently deleted it (CONVENTIONS Part 2). The Phase-2
   picker keeps that fallback and only lets the payload win when it really carries a `tools` key.
Rollback: the phase is additive — reverting the PR restores the old dispatch, since no persisted
key is renamed or removed and a legacy `tools=[]` always meant the `ai` path.

---

## 2026-08-14 — Persisted config models tolerate unknown keys (ADR-010)

**What:** One shared base for every config model: `StrictModel` (`extra="forbid"`, for payloads
parsed from the GUI and other never-stored input) and `PersistedModel` (`extra="allow"`, for
anything serialized into the synced collection config). Six duplicated strict bases across
`core/` and the plugins collapse into it. Unknown *values* are kept verbatim in storage and
neutralized where they are consumed, never rewritten.

**Why:** The user runs omnia on macOS, Windows and Ubuntu, on possibly different versions. With
`extra="forbid"` an older device raised `ValidationError` on a blob a newer one wrote — and
`PluginManager._activate` swallows that into "the feature silently never enables". `extra="ignore"`
was implemented first and rejected after a probe against the vendored pydantic 1.10.26 proved it
is worse: the dialog re-serializes the whole settings tree on save, so an older device would write
a stripped blob back and destroy the newer device's config. `allow` retains AND round-trips.

**Files:** `src/omnia/core/config/base.py` (new), `core/config/models.py`, all six
`plugins/*/config.py`, `plugins/smart_notes/engine/rules.py`, `.claude/DECISIONS.md` (ADR-010).

**How to verify:** `pytest tests/core/test_config.py tests/plugins/test_smart_notes_store.py -q` —
the round-trip tests seed unknown keys at every level of the synced blob and assert survival.

**Notes / rollback:** This is the forward-compat FLOOR for the installed fleet: semantics shipped
here cannot be fixed retroactively on devices already running it, so install it everywhere before
any release that writes new keys. One bounded loss spot remains by design (a note type rebuilt
from the dialog's JS payload loses that note type's unknown row keys) — documented in ADR-010.

---

## 2026-08-14 — core/lang/word_forms and core/audio/wav seams

**What:** The rule-based de-inflector and word-boundary regex builders move out of
`plugins/word_lookup/logic.py` into `core/lang/word_forms.py` (word_lookup re-exports them, so
behavior is bit-identical), and `core/audio/wav.py` adds a pure-stdlib 16-bit PCM toolkit:
`WavClip` with parse/verify, concat, generated silence and sine beep, and edge fades.

**Why:** Groundwork for the smart-notes `cloze` / `cloze_audio` tools, which need the same
de-inflection as the lookup panel — and plugins may not import each other, so shared logic has to
live in `core/`. The WAV toolkit avoids `audioop` (removed in Python 3.13) and any binary
dependency, keeping cloze audio zero-install on WAV providers.

**Files:** `src/omnia/core/lang/word_forms.py`, `src/omnia/core/audio/wav.py`,
`plugins/word_lookup/logic.py`, `tests/core/test_word_forms.py`, `tests/core/test_wav.py`.

**How to verify:** `pytest tests/core/test_wav.py tests/core/test_word_forms.py tests/plugins/test_word_lookup.py -q`

**Notes / rollback:** `WavClip.from_bytes` must raise `WavFormatError` for ANY malformed input —
the stdlib `wave` module raises a bare `RuntimeError` with an empty message on a chunk whose
declared size overruns the file, which is why the except clause is broad and the message carries
the exception type name.

---

## 2026-08-14 — Note Maintenance: deterministic batch clean-up of existing notes

**What:** A new feature plugin (`note_maintenance`) that repairs the text a collection ALREADY
holds — no LLM, no network, no API key. One plugin hosts many small *tasks* in a plugin-local
registry (`@register_task`): strip IPA out of a synonym list, pull the file name out of a
`[sound:…]` reference, re-pair synonyms with their transcriptions, refill an example sentence
from its clozed twin, and a literal find-and-replace across every field. Each task has its own
`enable` + `order`, runs from the Browser context menu over the SELECTED notes, and every change
is reviewed in a diff dialog (whole plan listed via a `QTreeWidget` + rich-text delegate) before
a single `CollectionOp` writes the batch as ONE undo step. Two shared seams grew with it:
`core/text.py` (the plain-text → field-HTML boundary both this plugin and smart_notes need) and
`gui/config_form.ConfigFieldEditor` — the field→widget mapping extracted out of
`PluginConfigDialog` so the bespoke per-task panel renders declared fields with the SAME controls
instead of a second widget factory; `gui/widgets.hint_label` likewise now owns the theme-safe
secondary label all three bespoke dialogs used to copy.

**Why:** smart-notes *generates* content and costs tokens; a user with 5 000 imported notes and no
API key still needs the mechanical fixes (leftover IPA, `[sound:]` wrappers, mismatched synonym
lists). Deterministic tasks make that free, repeatable and reviewable — and the preview + single
undo entry is what makes a 5 000-note rewrite safe to offer at all.

**Files:** `src/omnia/plugins/note_maintenance/` (`base`, `registry`, `runner`, `preview`, `diff`,
`apply`, `config`, `tasks/*`), `src/omnia/gui/note_maintenance/{panel,preview_dialog}.py`,
`src/omnia/gui/{widgets.py (NEW), config_form.py}`, `src/omnia/core/text.py`,
`src/omnia/core/anki_compat.py`, `config/features.example.toml`, `tests/plugins/note_maintenance/*`
+ `tests/gui/test_note_maintenance_dialogs.py`, `tests/core/test_text.py`.

**How to verify:** `pytest tests/plugins/note_maintenance tests/gui tests/core/test_text.py -q`
(all green; full suite 1232 passed). In Anki: enable *Note Maintenance*, configure the tasks in
its panel, then Browser → select notes → right-click → *🧹 Omnia · Maintain Notes…* → untick
anything → Apply → Ctrl+Z puts the whole batch back.

**Notes / rollback:** Branch `feat/note-maintenance` (not merged at time of writing). Data-safety
rules the review round hardened, keep them: the settings panel MERGES onto the raw stored `tasks`
map (`ConfigRepository.update_section` is a shallow `dict.update`, so rebuilding the map from the
registry deletes a newer Omnia's task section — ADR-010's hazard one layer up); `build_tasks`'
per-task fallback preserves the user's `enable`/`order` so an unreadable option can never flip a
task back on; the save catches broad `Exception` (the collection backend does not raise `OSError`)
and keeps the dialog open on failure. Rollback = disable the plugin (it installs only the Browser
menu entry; nothing runs on enable, on a timer, or without the diff being confirmed).

## 2026-08-07 — display_interval exposes the predicted next interval to card templates

**What:** With `expose_to_templates` (default on), display_interval now PREPENDS a `<script>`
into the answer HTML via the `card_will_show` filter setting `window.omniaIntervals =
{next_seconds, next_days, next_label, current_days}` (+ a `omnia:intervals` CustomEvent) — the
same non-destructive pipeline preview as the grading-bar label (Good folded through the ease
transformers, so overdue_guard is reflected; typed_accuracy is not — async). Prepending runs
before any template script → templates read it synchronously, no polling. **Fallback contract
(user rule):** injected ONLY while ≥1 ease transformer is active (overdue_guard/typed_accuracy
on) AND the flag is on AND compute succeeds — otherwise `window.omniaIntervals` stays undefined
and the template's own fallback (`{{info-Ivl:}}`, the current interval) applies.

**Why:** the user's `AnkiVocabulary` Back picks which audio to chain (Definition vs Example) by
interval; `{{info-Ivl:}}` only gives the CURRENT interval, but the semantically right signal is
the predicted NEXT one — the card should show the Definition while it is still being
forgotten and the Example once it is known. The template rule now prefers
`omniaIntervals.next_days` (threshold kept at 4) with an `{{info-Ivl:}}` fallback.

**Files:** `src/omnia/plugins/display_interval/{__init__,config}.py`, `tests/plugins/
test_display_interval.py` (+6), `tests/conftest.py` (card_will_show FakeHook). Template updates
applied live via AnkiConnect; backups: `.claude/tmp/ankivocabulary-templates-backup-*.json`.

**How to verify:** `pytest tests/plugins/test_display_interval.py -q` (15). In Anki (after
restart): review an answer side → `window.omniaIntervals` defined before template scripts.

**Notes / rollback:** committed on the `fix/auto-flip-html5-audio-wait` branch (stacked with the
HTML5-audio watcher so the live symlinked tree stays consistent; one PR, two commits). Turn off
per-user via the plugin's "Expose to card templates" toggle.

## 2026-07-15 — Auto-flip waits for template-JS HTML5 audio (not just av_player)

**What:** `wait_for_audio` now also holds the countdown while the card template plays audio through
its own JS on an HTML5 `<audio>/<video>` (no `[sound:…]` AV tags — invisible to `av_player`). A
`media_watch.js` injected via the **web-injector seam** on both sides tracks every playing media
element with capture-phase document listeners (idle debounced 350ms for chained clips; detached
elements pruned) and reports `media_busy`/`media_idle` over `pycmd`; the plugin holds a pending
countdown on busy (preserving the Enter-cancel) and re-arms the held side on idle, deferring to a
still-draining av_player queue in both directions.

**Why:** the `AnkiVocabulary` "Word -> Mean" Back rewrite moved audio from `[sound:]`-carrying
fields to a JS-driven `dynPlayer` — the sounds hook reported `[]`, auto-flip armed immediately and
graded mid-playback, because nothing told it how long the audio actually was.

**Files:** `src/omnia/gui/auto_flip/web/media_watch.js` (NEW), `src/omnia/plugins/auto_flip/
media_watch.py` (NEW loader), `…/auto_flip/__init__.py` (busy/idle ops + arm gating + per-side
reset), `…/auto_flip/config.py` (help text), `tests/plugins/test_auto_flip.py` (+9 tests).

**How to verify:** `pytest tests/plugins/test_auto_flip.py -q` (49). Live-verified via CDP in the
real Qt WebEngine: play on a real `<audio>` → `media_busy` over pycmd, natural `ended` →
`media_idle`, two full cycles, exact injector message format. Full suite 1013 passed.

**Notes / rollback:** branch `fix/auto-flip-html5-audio-wait` (PR pending merge). Same
`wait_for_audio` flag — no new config. Chromium autoplay policy note: programmatic `play()` needs a
user gesture (or Anki's flags); the watcher only reports what actually plays.

## 2026-07-15 — One-click clipper install from the Integrations tab (Install / Upgrade / Up-to-date)

**What:** Each integration row in Smart Notes → Options → Integrations now has an action button
that replaces the whole manual setup with one click. **Desktop** ("Install app"): clone the repo →
build a venv from a real host Python (`NativeRuntimeManager.host_python`, NOT Anki's frozen one) →
`pip install` deps + PyInstaller → run `build.py` → **the installer** copies the built app into a
per-platform location (macOS `/Applications` w/ `~/Applications` fallback, Windows
`%LOCALAPPDATA%\Programs`, Linux `~/.local/share`) → opens it. **Web** ("Set up…"): clone → reveal
the folder → open `chrome://extensions` (Chrome forbids programmatic install). A successful install
records the installed commit in an `.omnia-installed` marker; `status()` compares it to the remote
`main` HEAD (`git ls-remote`) so the button shows **Install** (no marker) / **Upgrade** (remote
ahead) / **Up to date** (equal → disabled). Runs off the Qt main thread with live progress.

**Why:** the end-user contract is "run `build.py`, then click the app — never any other terminal
command". This collapses the multi-minute venv/build/install/open/grant flow into a single button,
and keeps the installed app current with a visible Upgrade affordance.

**Files:** `src/omnia/plugins/smart_notes/integration/installer.py` (NEW — `ClipperInstaller` +
`SubprocessCommandRunner`, pure/injectable, `install_root` override for tests), `…/integration/
integrations.py` (`repo_url`/`install_kind` + `integration_for_key`), `src/omnia/gui/smart_notes/
dialogs/controllers/config.py` (`install_integration` + `refresh_install_status` ops, off-thread +
`window.__snClipperInstall*` push), `src/omnia/gui/smart_notes/web/{05-handlers.js,page.css}`,
`tests/plugins/test_clipper_installer.py` (NEW), `tests/gui/test_smart_notes_dialog_deps.py`.

**How to verify:** `pytest tests/plugins/test_clipper_installer.py -q` (installer orchestration,
cross-platform paths, marker, status) + full suite green (1004 passed). Live-verified: the built app
lands in `/Applications` and launches (pid confirmed); `git ls-remote` reaches the real repo; a stale
marker → `upgrade=True`, the current commit → up-to-date.

**Notes / rollback:** merged via PR #7 (both commits: the feature + the install/open/upgrade fix).
The installer OWNS install+open (an earlier version opened a hardcoded `/Applications` path the build
never created → nothing launched). **Follow-up done** (branch
`fix/clipper-install-cooperate-with-signed-build`): the desktop-clipper's stable-identity signing is
now merged, so the installer runs `build.py --no-install` (build + sign `dist/` only) and is the sole
installer — copying with **`ditto`** on macOS so the stable code signature survives (verified live:
`ditto` preserves the designated requirement byte-for-byte), and `shutil.copytree` on Windows/Linux.
This is what keeps Accessibility/Input-Monitoring grants across future **Upgrade** rebuilds.

## 2026-07-15 — Clippers → git submodules, usage syncs by default, post-migration audit fixes

**What:** (1) The two companion clippers were moved out of the omnia tree into their own repos
(`osirisQdt2810/omnia-web-clipper`, `…/omnia-desktop-clipper`) and re-added as **git submodules**
under `3rdparty/`; omnia's history was rewritten so no commit touches clipper source. The
web-clipper was refactored to `src/` + `assets/icons/`. (2) **Usage now syncs by default**
(ADR-008): `CollectionUsageStore` (`col.set_config`) replaces the device-local `col.db` table, and
`UsageStore`/`VoiceCache` `save()` return a bool so the dispatch marker only advances on a persisted
copy. (3) A 3-repo latent-bug/doc audit fixed real issues (web-clipper reinjection path + zip `.git`
leak; desktop-clipper config-load crash + non-atomic save + missing capture guard + non-text
clipboard wipe + incomplete/py3.13-uninstallable OCR deps; omnia README storage/menu/provider docs).

**Why:** the clippers are independent plugins that deserve their own repos/history; usage should
follow a user across devices (and a future web view); and the audit hardens everything shipped.

**Files:** `3rdparty/{README.md,.gitmodules}`, submodule repos (own history); omnia
`src/omnia/core/providers/{usage,voice_cache}.py`, `core/config/dispatch.py`, `envs.py`, `README.md`,
`tests/{providers/test_usage,core/test_persistence_dispatch}.py`; `.claude/DECISIONS.md` (ADR-008).

**How to verify:** `git clone --recurse-submodules <omnia>` hydrates both clippers;
`pytest tests/ -q` (988 passed); desktop `pytest tests -q` (56 passed); `git log --all --name-only |
grep 3rdparty/omnia-.*-clipper/` is empty (no clipper source in omnia history).

**Notes / rollback:** shipped as branches + PRs (not merged to main by me), per the branch+PR rule —
omnia `docs/install-and-storage` + `feat/usage-sync-by-default`; web-clipper `docs/per-machine-install`
+ `fix/reinjection-path-and-packaging`; desktop-clipper `docs/fix-cross-repo-links` + `fix/robustness`.
Deferred desktop follow-ups: off-main-thread add-note/OCR, HiDPI region grab, held-modifier synth-copy.
A pre-rewrite backup bundle is in the session scratchpad.

**What:** Moved all remaining file-based state into Anki's collection DB behind per-concern
storage abstractions, each with two independent backends selected by an `envs` knob. Config
(omnia/features) → `col.set_config` (`CollectionConfigLoader`, synced); usage → a `col.db`
`omnia_usage` aggregate table (`ColUsageStore`) written via a `BufferedUsageRecorder` (buffers
in memory, flushes on the Qt main thread, since `col` is main-thread-only); voice cache →
`col.set_config` (`CollectionVoiceCache`). The old `mw.addonManager`/`meta.json` layer was
dropped. Dispatch is env-driven (`OMNIA_CONFIG_STORAGE`/`OMNIA_USAGE_STORAGE`/
`OMNIA_VOICE_CACHE_STORAGE`, default `"database"`; file backends `TomlConfigLoader`/
`JsonUsageStore`/`JsonVoiceCache` stay selectable). A `PersistenceDispatcher` remembers the
last-used backend per concern in `user_files/.storage.json` and, when a knob changes, copies
that concern's data old→new so switching never loses state. `providers.toml` + `.secrets/`
(the only files kept, for credentials) moved from the add-on root to `user_files/config/` so
Anki preserves them across add-on updates; shipped `*.example.toml` templates stay at the root
`config/` and seed the live dir on first run (`template_dir` split in the loaders).

**Why:** Plugin settings + enable flags should sync across devices (like the smart_notes rules
already did) and the add-on folder should stop accumulating JSON/TOML. Provider credentials must
stay local and must survive add-on updates (Anki wipes everything except `user_files/`+`meta.json`
on update — the old root `config/`+`.secrets/` were at risk).

**Files:** `core/config/loader.py` (`BaseConfigLoader` ABC + `TomlConfigLoader`/`CollectionConfigLoader`
+ `template_dir`), `core/config/dispatch.py` (new `PersistenceDispatcher`), `core/config/repository.py`
(loader type widened), `core/providers/usage.py` (`UsageStore`/`ColUsageStore`/`JsonUsageStore` +
`_fold_call` + `snapshot()` on the ABC + `BufferedUsageRecorder`), `core/providers/voice_cache.py`
(`VoiceCache`/`CollectionVoiceCache`/`JsonVoiceCache`), `envs.py` (`OMNIA_*_STORAGE` knobs),
`__init__.py` (bootstrap wiring), `gui/smart_notes/dialogs/{studio,context,controllers/account}.py`
(voice-cache injection + off-main-thread save fix), `scripts/install_addon.py` (assembled layout);
tests under `tests/core/` + `tests/providers/`. Deleted `core/config/addon_store.py`.

**How to verify:** `pytest tests/ -q` (913 passed). `python scripts/install_addon.py` then confirm
the deployed add-on has `config/` → templates symlink and `user_files/config/{providers.toml,.secrets/}`
holding the live data. Switch a knob (e.g. `OMNIA_USAGE_STORAGE=json`) and confirm the aggregate is
copied and the marker in `user_files/.storage.json` updates.

**Notes / rollback:** Legacy cutover was fresh (no data conversion): the old `omnia.toml`/`features.toml`/
`usage.json`/`voices.json` (+ orphan `typed_accuracy_stats.json`) were deleted, so switching to the DB
backend starts settings from defaults. The dispatch marker MUST stay a local file (`col` config is
synced, so it can't hold a per-device value). Usage durability is slightly weaker (a hard crash in the
sub-second window before a flush can lose the last few uncounted calls). `typed_accuracy`/`smart_notes`
were already DB-backed and untouched.

## 2026-07-05 — Audit fix pass: 19 LOW-severity defects (core seams, providers, smart-notes UI)

**What:** Fixed 19 low-severity defects found by an audit, across the plugin manager, provider
layer, logging, and the smart-notes web UI. Highlights: (L1) `PluginManager._deactivate` now
evicts the cached `PluginContext` so a config edit made while a plugin is disabled is picked up on
re-enable; (L2) boot now sets up logging + the crash logger BEFORE the eager `ConfigRepository`
load and logs a config-load failure before re-raising; (L3) `JsonUsageRecorder._dump` writes to a
temp file then `os.replace` (no more truncate-on-crash); (L4) `resolve_token_source` wraps bad
Vertex creds into a `ProviderError`; (L5) `RecordingLLMProvider` reads the wrapped provider's
`last_usage` into a local and passes it to `_record` (less racy on a shared instance); (L6)
native-runtime registers ONE `atexit→shutdown_all` in `__init__` instead of one dead-Popen handler
per launch; (L7) `GeminiProvider.generate_image` sets `last_usage` so image tokens are recorded;
(L8) typed-accuracy honours `show_stats=False` (no injector, no style-hook subscription); (L9)
smart-notes `on_set_base_field` carries `node_positions` through so switching the base field no
longer wipes pinned graph positions; (L10) the generic config form normalizes an Enum choice value
so a non-default choice preselects; (L11) escaped a field name in a `setMsg` innerHTML sink; (L12)
"Refresh voices" now also returns + merges the per-provider `CATALOG.voices` so the Default/row
voice pickers reflect refreshed voices; (L13) the web-clipper names its message/mousedown/keydown
handlers and removes them (incl. `chrome.runtime.onMessage`) on context-gone; (L14) `SubprocessRunner`
passes `creationflags=CREATE_NO_WINDOW` on Windows (no-op elsewhere); (L15) added
`anki_compat.escape_search_term` and applied it to `note:`/`deck:` query interpolation in two
sites; (L16) `omnia.log` uses a `RotatingFileHandler` (2 MB × 3); (L17) language detection anchors
the code regex with word boundaries and validates against the ISO-639-1 set; (L18) a locked field
in `buildSyncQueue` reverts its unsynced deps to the synced baseline + `clearRemovedFor` so a
derived-edge deletion isn't silently lost; (L19) the image-prompt heuristic is now ADVISORY (warns
but no longer blocks Save), separated from the blocking unknown-ref/brace checks.

**Why:** These were latent correctness/robustness/security paper-cuts (stale config on re-enable,
usage-file truncation, unbounded log growth, an XSS sink, lost graph positions, Windows console
flashes, a valid image prompt hard-blocked from saving, etc.) surfaced by the audit.

**Files:** `core/manager.py`, `__init__.py`, `core/providers/usage.py`,
`core/providers/token_source.py`, `core/providers/native_runtime.py`,
`core/providers/llm/gemini.py`, `plugins/typed_accuracy/__init__.py`,
`gui/smart_notes/dialogs/controllers/config.py`,
`gui/smart_notes/dialogs/controllers/account.py`, `gui/config_form.py`, `core/anki_compat.py`,
`core/logging/logger.py`, `plugins/smart_notes/engine/language.py`, `plugins/smart_notes/__init__.py`,
`gui/smart_notes/web/04-modal.js`, `gui/smart_notes/web/05-handlers.js`,
`gui/smart_notes/web/06-graph.js`, `3rdparty/omnia-web-clipper/content.js`. Tests: new
`tests/core/test_anki_compat.py`, `tests/gui/test_config_form.py`; extended `test_manager.py`,
`test_usage.py`, `test_native_runtime.py`, `test_typed_accuracy.py`, `test_smart_notes_language.py`.

**How to verify:** `python3 -m pytest tests/ -q` (839 passed); ruff/black/isort clean on the
changed files; `cat src/omnia/gui/smart_notes/web/0*.js | node --check -`;
`node --check 3rdparty/omnia-web-clipper/content.js`; `python3 scripts/install_addon.py`.

**Notes / rollback:** All fixes are surgical and independent; each can be reverted in isolation.
L5 is a partial fix (usage recording no longer round-trips through the shared `last_usage`, but the
`last_usage` attribute exposed to external readers remains racy — noted inline). L12 relies on
`catalog_payload` already building the full merged `voices` map.

---

## 2026-07-05 — Smart Notes gen robustness: live provider-config + per-field isolation

**What:** Two fixes to smart-notes generation. (A) `ProviderHub` now reads its LLM/TTS settings
FRESH from the injected `ConfigRepository` instead of a startup snapshot: added an optional
`config=` kwarg, turned `_llm_settings`/`_tts_settings` into read-only properties that return
`config.llm_settings()`/`config.tts_settings()` when a repo was injected (else the constructor
snapshot), and invalidate the per-rule LLM override cache when the settings object changes
(`_maybe_invalidate_cache`, called first in `llm()`). `PluginManager` now builds
`ProviderHub(config=config)`. Dialog one-shot hubs + all tests still pass positional snapshots
(`config` is None → unchanged behavior). (B) `GenerationService.generate_note` now isolates a
single field's generation failure: it catches the exception, logs it, records a new `FailedField`,
and continues — so a sibling text field that already succeeded is no longer discarded when e.g. a
TTS field has no Auto-detect voice. `generate_note` returns a 3-tuple `(results, blocked, failed)`;
the batch summary gained a distinct `field_failures` counter ("N field error(s)").

**Why:** (A) provider-setting edits in the dialog (e.g. Auto-detect voice) took effect only after
an Anki restart because the hub held a stale snapshot. (B) one misconfigured field aborted the
whole note, silently yielding an empty card and throwing away fields that had already generated.

**Files:** `core/providers/__init__.py` (hub fresh-read + cache invalidation),
`core/manager.py` (pass repo to hub), `plugins/smart_notes/engine/service.py` (`FailedField`,
per-field try/except, 3-tuple return), `plugins/smart_notes/integration/batch.py` (`field_failures`
on `_NoteOutcome`/`BatchSummary` + message), `plugins/smart_notes/integration/review.py` +
`plugins/smart_notes/__init__.py` (unpack 3-tuple). Tests: `tests/plugins/test_smart_notes.py`
(3-tuple unpacks, new `TestGenerateNoteFieldFailure`, `_FailingLLM`, field-error summary test).

**How to verify:** `pytest tests/ -q` (812 passed, 119 skipped). `python3 scripts/install_addon.py`
runs clean. Live (requires an Anki restart to load the new code): change an Auto-detect voice in the
dialog and generate without restarting — the new voice is used. Configure a note with a good text
field + a TTS field lacking an Auto-detect voice, batch-generate — the text field fills and the
summary reads "… 1 field error(s)" instead of a whole-note failure.

**Notes / rollback:** Backward-compatible — snapshot hubs (dialogs/tests) are untouched because
`config` defaults to None. `field_failures` (per-field) is kept distinct from `failed` (whole-note).
Live effect needs an Anki restart to pick up the new module. To roll back, revert the listed files.

---

## 2026-07-05 — Smart Notes integration gateway (auto-generate externally-clipped cards)

**What:** Smart Notes now auto-fills its fields on notes pushed in from outside Anki (the Omnia
Web Clipper via AnkiConnect's `addNote`), gated by TWO guards. Transport is the backend
`anki.hooks.note_will_be_added` hook (fires on every `col.add_note`, incl. AnkiConnect — no
polling, no server, no AnkiConnect coupling). A new `IntegrationGateway` cheap-gates on the
caller tag `omnia-autogen`, resolves the source via an extensible `Integration` registry
(`integration_for_tags`), checks the per-integration toggle (`SmartNotesSettings.
auto_generate_integrations`, default OFF), verifies the note type is configured + deck-scoped +
has an empty target, then defers past the commit with `mw.taskman.run_on_main` (so `note.id` is
set) and reuses `BatchGenerator` to generate. Write-back uses `update_note` (does NOT re-fire the
hook → no loop); the one-shot `omnia-autogen` tag is stripped after firing. A new **Integrations**
tab in the Smart Notes Options modal renders one opt-in row per integration + a "Detected N cards"
status line. The clipper gained an "Auto-generate in Omnia" option (default on) that stamps the
`omnia-autogen` tag on both capture paths.

**Why:** let users clip a word in the browser and have Omnia build the whole card automatically,
without a manual batch — while keeping LLM spend opt-in (both guards default safe) and the seam
open for future third-party integrations (one `Integration` entry + a UI row).

**Files:** `core/anki_compat.py` (`subscribe_anki_hook`/`unsubscribe_anki_hook`),
`plugins/smart_notes/integration/{integrations,gateway}.py` (new), `.../integration/__init__.py`,
`plugins/smart_notes/{__init__,config}.py`, `gui/smart_notes/dialogs/controllers/config.py`,
`gui/smart_notes/web/{page.html,01-bridge.js,05-handlers.js,page.css}`,
`3rdparty/omnia-web-clipper/{shared,background,options}.js` + `options.html`. Tests:
`tests/plugins/test_smart_notes_gateway.py` (new), plus `tests/conftest.py` (anki.hooks stub) +
`tests/plugins/test_smart_notes.py` + `tests/gui/test_smart_notes_dialog_deps.py`.

**How to verify:** `pytest tests/ -q` (809 passed). `python3 scripts/install_addon.py` runs clean;
JS: `cat gui/smart_notes/web/0*.js | node --check -`. Live: enable the clipper's Auto-generate +
the Integrations → Omnia Web Clipper toggle, clip a word → its empty smart fields fill in the
background; the Integrations tab shows "Detected N cards".

**Notes / rollback:** Both guards default OFF/opt-in — nothing auto-generates until the user
turns the integration toggle on AND the note carries `omnia-autogen`. Only ONE `addNote` path
exists in `background.js` (both capture flows converge on `addCaptureToAnki`), so tags are built
once there. To add an integration: append an `Integration` to `INTEGRATIONS` + a UI row; the
gateway/config iterate the tuple.

---

## 2026-07-01 — Smart Notes dependency-graph overhaul (robustness + UX + unified Save)

**What:** One cohesive pass over the Dependencies graph. Robustness: the DISPLAY layout is now
cycle-tolerant (`_layered_columns` skips back-edges, never raises), and cycle VALIDITY is
hard-only — a hard edge orders+blocks (a hard cycle is a real deadlock) while a soft edge is
optional metadata the ordering can break, so two fields that softly reference each other are
valid/generatable (`order_rules` hard-strict + soft-best-effort; `validate_acyclic`/
`would_create_cycle`/`cycle_edge_keys`/`cycle_error_for_config` hard-only). Auto-prompt no longer
writes dead edges (`apply_auto_smart` keeps a suggested dep only if the prompt `{{ref}}`s it). UX:
hover tooltip (glass card, scrollable, viewport-capped), persisted node positions
(`node_positions` on the note-type config, survive tab-switch + Save), dynamic border anchoring
(edges attach to nearest border point; the LABEL is the move handle, elsewhere connects + shows
the tooltip), lock integration (badge + can't be an edge target + hover-unlock), smaller
arrowheads. **Unified Save:** the "↻ Sync prompts" button is gone — edges delete freely (incl.
derived, tracked in a `removedEdges` set, no warning) and **Save** folds in the graph→prompt sync
(if edges changed → per-field review popover then persist; else persist directly; Discard reverts a
pending deletion). Removes the "forget to Sync / forget to Save" pitfalls.

**Why:** live testing found the graph blank + undraggable after Auto-prompt (a cyclic dep set made
`graph_payload` raise). The user then drove a series of UX asks (tooltip, saved positions, border
connect, lock, long-tooltip, text-zone move handle, arrowhead) plus the semantic fix that a
soft cycle must not error, and the merge of Sync into Save.

**Files:** `plugins/smart_notes/engine/{graph,ordering}.py`, `plugins/smart_notes/authoring/author.py`,
`plugins/smart_notes/config.py` (`node_positions`), `gui/smart_notes/html.py`,
`gui/smart_notes/dialogs/controllers/{config,graph}.py`, `gui/smart_notes/web/{06-graph.js,
05-handlers.js,page.html,page.css}`, tests `{test_smart_notes_graph,test_smart_notes}.py` +
`tests/gui/test_smart_notes_html.py`. Commit `3d31aa0` on branch `feat/smart-notes-graph-overhaul`.

**How to verify:** `pytest tests/ -q` (796 passed). Live (Anki 25.09 over CDP): Auto-prompt a
note type → Dependencies renders all edges (soft POS↔Definition cycle shows green, no warn/error;
a hard cycle shows amber + blocks Save); drag a label to move (persists over tab-switch + Save);
delete a derived edge freely → Save opens the review popover → Apply → prompt drops the ref.

**Notes / rollback:** JS is one IIFE (01..07 concatenated) — validate with
`cat web/0*.js | node --check`. Live-driving recipe: relaunch Anki with
`QTWEBENGINE_REMOTE_DEBUGGING` + `--remote-allow-origins=*` + auto-open launcher, drive via the
scratchpad `cdp.js`. Rollback: `git revert 3d31aa0`.

---

## 2026-07-01 — Repo restructure (source-only src/omnia) + dialog decomposition

**What:** Three structural refactors. (1) `SmartNotesDialog` god-class (1496 lines) split into a
106-line shell + `SmartNotesContext` + 5 controllers (config/graph/authoring/account/native_runtime)
under `gui/smart_notes/dialogs/controllers/`; (2) the dialog modules grouped into a
`gui/smart_notes/dialogs/` subpackage (`config_dialog.py`, `context.py`, `custom_prompt.py`,
`controllers/`) and the dead `prompt_dialog.py` deleted; (3) **repo restructure**: `src/omnia/` is
now SOURCE-ONLY — `vendor/`, `models/`, `config/` (templates) moved to the repo root, and runtime
data (`config/*.toml`, `.secrets/` (was `secrets/`), `user_files/`) is deployed-only/per-user.
`scripts/install_dev.py` → `install_addon.py` ASSEMBLES `addons21/<id>/` by symlinking each source
item + `vendor/` + `models/` and creating real seeded runtime dirs; `build_addon.py` is multi-root.
**Why:** the dialog was an unmaintainable god-class; mixing source with vendor/runtime/secrets in
one folder was the user's main structural complaint; OOP/composition is the preferred style.
**Files:** `gui/smart_notes/dialogs/**` (new), `gui/smart_notes/dialog.py` (shell); `scripts/
install_addon.py` (new, was install_dev.py), `scripts/build_addon.py`, `scripts/vendor_deps.py`;
`src/omnia/__init__.py` (`_ADDON_DIR = Path(__file__).parent.resolve()` — the symlink-deploy fix —
+ `.secrets`), `core/config/{repository,secrets,__init__}.py` (`.secrets`), `core/providers/tts/
piper.py` (`_resolve_models_dir` two-layout), `tests/conftest.py` + `test_anki_runtime.py` (vendor/
config paths), `pyproject.toml`/`.gitignore`/`.gitattributes`/`README.md`/`CLAUDE.md`. Moves:
`src/omnia/{vendor,models,config/*.example.toml,secrets/README.md}` → repo root via `git mv`.
**How to verify:** `pytest -q -m "not llm and not tts"` (778 passed / 0 failed); `python scripts/
install_addon.py` then check `addons21/omnia/` = source/vendor/models symlinks + real
config/.secrets/user_files; `python scripts/build_addon.py` → zip with no secrets/runtime; deployed
`import omnia` resolves `_ADDON_DIR` to the deployed folder, loads vendored pydantic, and resolves
config + secrets. Commits: `8cf3a9c` (controllers), `d506442` (dialogs subpackage), `2db4878`
(repo restructure).
**Notes / rollback:** The deploy + live-key migration was done by the main session (never a
subagent): live keys/config backed up to `~/Library/Application Support/Anki2/omnia-backups/
restructure-*`, then restored into the deployed `.secrets/`+`config/`; the piper venv was moved
(not rebuilt) into the deployed `user_files/`. `_ADDON_DIR` MUST resolve the directory not the file
(a symlinked `__init__.py` would otherwise chase back to `src/omnia`). The changed-edge diff is JS-
canonical; no Python twin. (Earlier same-feature commits: 0a4d140/6891dcf/d6e0e1a/9c03a82/5a33782/
f05e7f1 for the two-way sync + envs move.)

## 2026-06-30 — Smart Notes two-way prompt↔graph sync + Dependencies UI redesign

**What:** Extended the field dependency graph into a TWO-WAY sync between each field's prompt and
the graph, plus a redesigned canvas. (1) prompt→graph: when a prompt changes (Save / Auto-prompt /
Improve-all) an off-thread LLM (temp 0) classifies each `{{ref}}` hard/soft and recolours the graph;
only NEW refs are classified (existing/user kinds preserved), persisted as `auto=True` so they
survive recompute. (2) graph→prompt: editing edges then "↻ Sync prompts" rewrites each changed
node's prompt via the LLM, shown in an old→new diff popover (edit / ✨ Improve), gated by a live
consistency check so a hand-edit can never break the node's graph; Apply pre-checks cycles, writes
prompt + deps in lockstep, and `_on_save` refuses to persist a cyclic config. (3) UI: a balanced
grid-wrapped `flow_layout` (no more single column), pan/zoom, connector-handle-vs-body gestures,
gradient edges + CSS animations (no SVG filters — Metal hazard).
**Why:** The graph had to reflect the *current* prompts (and whether each dependency is truly
required vs merely helpful — an LLM-only judgement), and edits to the graph had to flow back into
the prompts; the old single-column SVG was unusable at ~38 fields.
**Files:** `engine/consistency.py` (NEW — the shared seam both directions validate through:
`NodeEdgeSet.derive/.diff`, `validate_prompt_syntax`); `engine/graph.py` (`FieldGraph` OOP +
`flow_layout`); `engine/rules.py` (`compile_field_rule`, `reconcile_field_deps`); `config.py`
(`FieldDep.auto`); `authoring/{author,models,persona}.py` (classifier + edge-rewrite + popover
improve, guard-railed; batched classify); `gui/smart_notes/dialog.py` (ops: classify_deps,
validate_prompt, rewrite_edges, improve_prompt_pinned + save-cycle backstop); `gui/smart_notes/
html.py` (graph_payload x/y/bounds, cycle_error_for_config); `web/06-graph.js` (canvas + queue +
popover), `web/{04-modal,05-handlers}.js`, `page.html`, `page.css`. Many tests across
`tests/plugins/test_smart_notes*` + `tests/gui/test_smart_notes_*`.
**How to verify:** `.venv/bin/python -m pytest tests/ -q -m "not llm and not tts"` (784 passed);
`cat src/omnia/gui/smart_notes/web/0*.js | node --check -`. In Anki (LLM key): edit a prompt → graph
recolours; drag/click/Delete edges → ↻ Sync prompts → diff popover; Apply gated by validity.
**Notes / rollback:** Built in 5 reviewed phases (8d0e4dc, 6891dcf, d6e0e1a, 9c03a82, 5a33782; envs
move f05e7f1). B1 (soft survives recompute via explicit auto entry), B2 (classifier never flips a
user/existing kind), B3 (empty prompt → no incoming edge). The changed-edge diff is client-side only
(canonical `diffEdges` in JS — the lazy queue needs live rows); no Python twin. Off-thread eval_js
is a native Qt segfault, so every push is from the QueryOp success callback. See
`docs/smartnote_graph.md` (Vietnamese) Part II for the full design.

## 2026-06-30 — Smart Notes field dependency graph (explicit, visual, generation-aware)

**What:** The previously-implicit field generation DAG (derived from prompt `{{Field}}` refs)
is now explicit, editable, and enforced. Each field carries `depends_on: [FieldDep{field,
kind}]`; the effective graph is the derived `{{ref}}` edges (default **hard**) UNIONed with
explicit edges, where an explicit entry overrides a derived edge's kind. **Hard** edges order
AND block (a dependent whose hard prerequisite is empty/blocked is skipped + reported);
**soft** edges only order. A new "Fields ⇄ Dependencies" view in the Smart Notes dialog renders
the graph as SVG (drag node→node to add a hard edge, click an edge to toggle hard↔soft, Delete
to remove; client-side cycle precheck). Auto-prompt now also emits `depends_on` per field —
proposing the graph when empty, filling gaps without clobbering user edits when not.
**Why:** Some fields can only be generated once others exist (e.g. a definition needs the word);
generation needed to respect and visualise that, and to stop producing garbage from missing
prerequisites.
**Files:** engine — `plugins/smart_notes/engine/graph.py` (new: `build_field_graph`,
`validate_acyclic`, `would_create_cycle`, `layered_layout`), `engine/rules.py`
(`rule_prerequisites` — single source of truth), `engine/ordering.py`, `engine/service.py`
(`BlockedField`, `generate_note` → `(results, blocked)`); model — `config.py` (`FieldDep` +
`depends_on`); auto-prompt — `authoring/models.py` (`AutoSmartDep`), `authoring/author.py`
(build/parse/apply + `existing_deps`); GUI — `gui/smart_notes/html.py` (`graph_payload`),
`dialog.py` (`graph_recompute` op), `web/06-graph.js` (new SVG editor; `06-init.js`→`07-init.js`),
`web/03-render.js`/`05-handlers.js`/`page.html`/`page.css`. Tests: `tests/plugins/
test_smart_notes_graph.py` (new) + additions to `test_smart_notes.py` and
`tests/gui/test_smart_notes_html.py`.
**How to verify:** `.venv/bin/python -m pytest tests/ -q -m "not llm and not tts"` (691 passed);
`cat src/omnia/gui/smart_notes/web/0*.js | node --check -`; in Anki: Smart Notes → pick a note
type → **Dependencies** → drag/click/Delete edges, Save, reopen (edges persist). Auto-prompt on
an empty graph proposes edges.
**Notes / rollback:** Built in 3 phases (engine `0a4d140`, GUI `1e9481c`, auto-prompt). A field
that *generated this run* (incl. image/tts not chained into the text map) counts as a satisfied
prerequisite — only a genuinely blocked/never-produced prereq blocks its hard dependents.
Layout is always computed in Python (`graph_recompute`); the JS never re-implements longest-path.
No new ADR (internal smart_notes change); existing configs derive a graph for free from their
prompts.

## 2026-06-30 — Native-runtime providers via add-on-managed sidecar venvs (ADR-005)

**What:** Native-runtime TTS providers (piper→onnxruntime, viet-tts→PyTorch) now run as
out-of-process sidecars in an **add-on-managed, per-provider virtualenv**, instead of being
vendored or pip-installed into Anki's interpreter. New core seam `core/providers/native_runtime.py`:
`NativeRuntimeSpec` (`name`/`section`/`label`/`size_hint`/`pip_packages` + `mode="server"|"cli"`),
an injected `ProcessRunner`/`SubprocessRunner`, and `NativeRuntimeManager` (host-Python detection,
cross-platform venv paths, idempotent `ensure_installed`, `ensure_running`(server)/`run_in_venv`+
`run_capture`(cli), `uninstall`, `shutdown_all`, `{bin}`/`{python}`/`{host}`/`{port}` arg
substitution). A registry (`register_native_runtime` / `available_native_runtimes` /
`native_runtimes_by_section`) makes runtimes enumerable + grouped by section for the GUI.
**viet-tts** now drives the manager (server mode; base_url → the managed sidecar) and **piper**
runs piper-tts in the venv (cli mode; text on stdin → temp `.onnx` WAV). Synthesis NEVER
auto-installs — it `ensure_running`/`run_in_venv` and raises a clear "enable it in Advanced" error
when the runtime isn't installed. **GUI:** Smart Notes → Options → General → "Native runtimes"
panel lists runtimes grouped by section, each with size hint + status; ticking installs the venv
off-thread (`run_in_background`, progress pushed via `window.__snNativeRuntime{Progress,Done}`),
unticking deletes the venv immediately.

**Why:** native wheels (onnxruntime/torch) can't be vendored (per-OS/arch/ABI, huge — ADR-004)
and must not pollute Anki's frozen interpreter. A managed venv owns the native ABI (no coupling to
Anki) and isolates install/crash failures. See ADR-005 for the full rationale + alternatives.

**Files:** `core/providers/native_runtime.py` (new), `core/providers/tts/{viettts,piper}.py`
(migrated), `gui/smart_notes/{dialog.py,html.py,web/{page.html,page.css,01-bridge.js,05-handlers.js}}`
(Advanced panel + ops). Tests: `tests/providers/test_native_runtime.py` (new),
`tests/gui/test_smart_notes_native_runtimes.py` (new) + updates to `test_tts.py`/`test_sweep.py`.

**How to verify:** `.venv/bin/python -m pytest tests/ -q -m "not llm and not tts"` (622 passed).
Real Anki: Options → General → Native runtimes → tick piper / viet-tts (downloads + installs into
a venv under `user_files/native_envs/<name>/`), then generate a sound field using that provider.

**Notes / rollback:** Bootstrap needs a host Python 3.x (system `python3`/`py`); packaged-Anki
users without one are blocked (Phase D — bundling python-build-standalone — is a future option).
First install is slow + network-heavy (viet-tts/torch ~GB). The manager + routing are unit-tested
via an injected fake `ProcessRunner`; the live venv-create/pip/sidecar path is real-Anki-only.
`core/envs.py:OMNIA_VIETTTS_STARTUP_TIMEOUT` is now unused (timeout moved into the manager) —
left in place, minor cleanup later.

## 2026-06-30 — Core structural refactors: network/ extraction, logging/ package, module-global loggers

**What:** Three cohesion refactors (no behavior change): (1) the generic transports
`http.py` + `websocket.py` moved out of `core/providers/` into **`core/network/`** (they're not
provider-specific); (2) `core/logging.py` + `core/diagnostics.py` collapsed into a **`core/logging/`
package** (`logger.py` + `diagnostics.py` + a new `session.py` — a run-capture `LoggingSession`/
`AsyncLoggingSession` ported from a prior project — re-exported from `__init__`); (3) loggers are now
**module-global** `logger = get_logger(...)` instead of `self._log`/`self._logger` class attributes
(matching `native_runtime.py`/`session.py`); the `StatsInjector` injected-logger param was dropped.

**Why:** group each concern into its own package (consistent with `reviewer/`, `providers/`,
`config/`); transports belong with the network layer, crash-diagnostics + run-capture belong with
logging; a module-global logger is the simpler, consistent idiom. (`core/{registry,plugin,manager}.py`
were considered for a `core/plugin_system/` group but deliberately kept flat — they're the
documented Seam #1; `anki_compat.py` likewise stays flat.)

**Files:** `core/network/{__init__,http,websocket}.py` (moved), `core/logging/{__init__,logger,
diagnostics,session}.py` (moved + new), + import updates across providers/GUI/tests and the
module-global-logger rewrite in ~8 modules (manager, web_dialog, smart_notes integration/GUI,
stats_injector). Docs: CLAUDE.md tree updated.

**How to verify:** `.venv/bin/python -m pytest tests/ -q -m "not llm and not tts"` (622 passed);
`from omnia.core.network import HttpClient, WebSocketClient` and
`from omnia.core.logging import get_logger, install_crash_logger, get_logging_session` resolve.

**Notes / rollback:** Pure relocations + re-exports — every old `from omnia.core.logging import
get_logger` still works (package `__init__` re-export). No public-behavior change.

## 2026-06-30 — Piper TTS: real runner + bundled Vietnamese voice (Git LFS)

**What:** The `piper` provider now actually synthesizes. `PiperVoiceRunner` (the default
`PiperRunner`) loads a local `.onnx` voice via the user-installed `piper-tts` package and returns
WAV; a missing install degrades to a clear, actionable `ProviderError` (like viet-tts). A
Vietnamese voice (`vi_VN-vais1000-medium`, from a prior project) is bundled under
`src/omnia/models/piper/` and is piper's `CURATED_VOICES` entry, so it appears in the voice
pickers + the Auto-detect map (`piper:vi_VN-vais1000-medium` → vi). `PiperTTS._resolve_model_path`
maps a bundled voice NAME → `models/piper/<name>.onnx` (or uses an absolute `.onnx` path).

**Why:** Close the piper follow-up from the Auto-detect-voices work — piper was a stub
(`UnavailablePiperRunner` always raised). It's now a working offline provider for users who
`pip install piper-tts`.

**Files:** `core/providers/tts/piper.py` (real runner + path resolution + voices),
`src/omnia/models/piper/{vi_VN-vais1000-medium.onnx,.onnx.json,README.md}` (new), `.gitattributes`
(new — LFS), tests in `tests/providers/{test_sweep,test_catalog,test_tts}.py` + `tests/conftest.py`
(piper real-sweep skips when `piper-tts` is absent).

**How to verify:** `.venv/bin/python -m pytest tests/ -q -m "not llm and not tts"` (556 passed).
In real Anki with `pip install piper-tts`: map a language → `piper · …` in Sound → Auto-detect
voices (or pin the piper voice on a field) and generate.

**Notes / rollback:** `.onnx` models are **Git LFS** (`.gitattributes`:
`src/omnia/models/**/*.onnx filter=lfs …`) — regular git would bloat the repo + trip the 5 MB
pre-commit hook; commit `.gitattributes` alongside the model, and the clone side needs
`git lfs pull`. `piper-tts`/`onnxruntime` are native and intentionally NOT vendored/installed in
the dev venv (Anki-runtime emulation), so the runner is exercised in tests via an injected fake;
the live path is real-Anki only. The `.ankiaddon` build includes the ~60 MB model (size tradeoff
of shipping a bundled voice).

## 2026-06-29 — Auto-detect voices (global lang→provider:voice map) + provider-layer refactor

**What:** A Smart Notes **sound** field can be left on **"Auto-detect"** (the Voice dropdown's
default): at generation the content language `L` is detected (existing LLM detector) and the
voice is resolved through a NEW global, cross-provider table `[tts.auto_voices]`
(`lang -> "provider:voice"`). One field can thus read English or Vietnamese content with the
right voice per note. The Account → Sound tab gained an **"Auto-detect voices"** editor (one
row per language, a cross-provider `{provider}·{voice}` dropdown, incl. a free
`google_translate` option for every language) + a **↻ Refresh voices** button that pulls
edge_tts's full real voice list. Unmapped language or a runtime synth failure raises a clear,
noticeable `ProviderError` (the user re-picks). The per-field Language picker was removed (a
voice fixes the language, else auto-detect); the language-detection code is retained.
Shipped with two architecture refactors: (1) **voices live with providers** —
`TTSProvider.list_voices()` classmethod + per-provider `CURATED_VOICES`, aggregated in
`core/providers/tts/__init__`; `catalog.py` is now a functions-only aggregator (provider/model/
voice/language data moved into the `llm`/`tts` package `__init__`s); (2) **TTS factory → registry**
— `@register_tts(*names)` self-registration (mirrors `core/registry.py`) + per-provider
`from_config`; `tts/factory.py` deleted.

**Why:** Voice and language were two coupled controls (a concrete voice already encodes its
language); collapsing to one Voice control + a global auto-detect map removed the redundancy
and the "active provider can't serve this language" problem (each language points at a
provider that can). The refactors fix leaked abstractions: the GUI no longer imports a concrete
provider for refresh, and the voice catalog/registry now cohere with the provider layer.

**Decoupling invariant (protect it):** the `auto_voices` map is the SOURCE OF TRUTH for
generation — `resolve_auto_voice` only splits the stored `"provider:voice"` string and synth
uses the voice id directly; the catalog/fetched-voice list is NEVER consulted at synthesis
time. Refresh updates only the voice catalog/cache, never the map; the dropdown preserves an
out-of-options saved value as `… (saved)`; no load/refresh validation pass.

**Files:** `core/config/models.py` (`TTSSettings.auto_voices`), `core/config/repository.py`
(`set_auto_voice`), `core/providers/__init__.py` (`split_provider_voice`, `tts(provider=)`,
`_tts_config(provider=)`, `resolve_auto_voice`), `core/providers/tts/{base,registry,edge_tts,
google_cloud,google_translate,openai_compatible,piper,viettts,__init__}.py`,
`core/providers/voice_cache.py` (new), `core/providers/catalog.py` (functions-only),
`core/providers/llm/__init__.py` (provider/model data), `plugins/smart_notes/engine/generators.py`,
`gui/smart_notes/dialog.py` (`set_auto_voice`/`refresh_voices`), `gui/smart_notes/web/{03-render,
05-handlers,01-bridge}.js`, `page.html`, `page.css`. Tests across `tests/providers/*`,
`tests/core/test_config.py`, `tests/plugins/test_smart_notes*.py`, `tests/gui/test_smart_notes_html.py`.
`tts/factory.py` DELETED.

**How to verify:** `.venv/bin/python -m pytest tests/ -q -m "not llm and not tts"` (552 passed);
`node --check` on concatenated `gui/smart_notes/web/0*.js`; ruff/black/isort clean. In real Anki:
Smart Notes → a sound field → Voice = "Auto-detect"; ⚙ Options → Usage & Keys → Sound → map a
few languages, hit ↻ Refresh voices, generate a note with mixed-language content.

**Notes / rollback:** edge_tts voice fetch is the only live one (keyless); google_cloud stays on
its curated seed (needs auth). **piper is intentionally voiceless** — its follow-up bundles the
vi `.onnx` + a native runner, after which it joins `list_voices()` like any other provider.
LLM factory left on its old mechanism (registry treatment is an optional follow-up for
symmetry). Reviewer pass run post-merge.

## 2026-06-29 — Secrets out of config + Account/Keys bug-fix pass

**What:** Provider credentials no longer sit as plaintext in `providers.toml`. A new
`core/config/secrets.py::SecretsStore` keeps the real values in the gitignored
`src/omnia/secrets/` dir; the config holds only a reference — `secret:<name>` (the value IS a
file's content: api keys, access tokens) or `secret-file:<name>` (the field is a path: the
Vertex service-account JSON). `ConfigRepository` resolves these to real values after every
load, so providers/the hub are unchanged; the Keys-subtab Save (`set_provider_fields`) and
Browse (`set_provider_credential_file`) write the other way (value → secret file + ref), so a
secret never lands back in the TOML. Non-secret fields (`project`, `location`, models) stay
inline. Plus fixes to the Account/Keys UI: one Save per provider card; Keys↔kind pane overlap
(`display:flex` was overriding `[hidden]`); generated images now render in the playground +
modal preview (`data:` URI); per-kind playground state (input + result no longer bleed across
Text/Image/Sound) with a sound "Play again" button; OpenRouter credit re-checks after a key
Save and handles a `total=0` balance.

**Why:** Opening `providers.toml` (or pasting it in a bug report) leaked live keys. There is
NO Omnia account/login — authorization is purely the per-provider API key / Google
service-account the user supplies — so the only safe place for those secrets is an
out-of-config, gitignored store the config merely points at.

**Files:** `core/config/secrets.py` (new), `core/config/{repository,loader}.py`,
`core/anki_compat.py` (`play_audio` returns path, `replay_audio_file`),
`gui/smart_notes/dialog.py` (ops `set_secrets`/`browse_file`/`replay_audio`; image `data:`
URI), `gui/smart_notes/web/{page.html,page.css,04-modal.js,05-handlers.js}`. Tests:
`tests/core/test_secrets.py` (new), `tests/core/test_config.py::TestSecretsOutOfConfig`.

**How to verify:** `.venv/bin/python -m pytest tests/ -q -m "not llm and not tts"`
(479 passed); `node --check` on the concatenated `web/0*.js`. In Anki: 🔑 Keys → reveal a key,
edit + Save (one button), Browse the Vertex JSON (it copies into `secrets/`); confirm
`providers.toml` shows only `secret:`/`secret-file:` refs. Image playground shows the picture;
switching Text/Image/Sound keeps each prompt separate.

**Notes / rollback:** A one-off migration moved the existing live `gemini`/`openrouter` keys
and the Vertex JSON into `secrets/` and rewrote `providers.toml` to refs (idempotent;
`scratchpad/migrate_secrets.py`). Secrets are machine-local by design — AnkiWeb syncs only the
collection, never add-on files — so moving machines still means copying `secrets/` +
`providers.toml` (never sync keys through the collection). A `secret:` whose file is missing
resolves to `""` → the provider's clear "missing api_key" error.

## 2026-06-29 — Smart Notes Account tab: default-model picker + Keys/Secrets subtab

**What:** Two additions to the ⚙ Options → **Account** dialog, plus polish.
- **Default-model picker** (per Text/Image/Sound subtab): a provider + model/voice picker that
  edits the central `[llm]`/`[tts]` active provider+model — the default that drives
  detect-language, ✨ Auto-prompt (renamed from "Auto-smart"; op name unchanged), ✦ Improve, and
  any field left on "(inherit)". Persists to `providers.toml`.
- **Keys/Secrets subtab** (`🔑 Keys`): one card per managed LLM provider with masked credential
  fields, an 👁 eye reveal, inline Save, a native **Browse…** for the Vertex service-account JSON,
  and a console link. Quota is **honest**: a real %/credit bar only for OpenRouter (the one
  provider that exposes a balance to an API key); a plain note for the rest (Vertex's $300 free
  credit lives in the GCP Console and is not fetchable from a key). At ≤0 OpenRouter credit a red
  "top up" button appears.
- Polish: centered table column headers; multi-line hover tooltips on the General-tab options.

**Why:** Let the user manage *which* model is the default and *their keys/quota* from inside the
dialog, without hand-editing `providers.toml` — while staying truthful about which quotas are
actually fetchable (the user assumed all providers expose quota; only OpenRouter does).

**Files:**
- Pure logic: `plugins/smart_notes/account.py` (`default_models`, `key_cards`).
- Seam writes: `core/config/repository.py` (`set_active_llm`, `set_active_tts`,
  `set_provider_secret`, `_tts_supports_voice`); `core/anki_compat.py` (`pick_file`,
  `open_external_url`).
- Glue/UI: `gui/smart_notes/dialog.py` (ops `set_default_model`, `account_keys`,
  `account_keys_credit`, `set_secret`, `browse_file`, `open_url`); `gui/smart_notes/html.py`
  (op docs); `gui/smart_notes/web/{page.html,page.css,01-bridge.js,05-handlers.js}`.
- Tests: `tests/plugins/test_smart_notes_account.py` (`TestDefaultModels`, `TestKeyCards`),
  `tests/core/test_config.py` (`TestProviderConfigWrites`).

**How to verify:** `.venv/bin/python -m pytest tests/ -q -m "not llm and not tts"` (465 passed);
`node --check` on the concatenated `web/0*.js`. In Anki: ⚙ Options → Account → pick a default
model (persists), then 🔑 Keys → reveal/Save a key, Browse the Vertex JSON, watch the OpenRouter
bar.

**Notes / rollback:** GUI not verifiable headless (no `aqt`). Reveal is local (no "account"
gate — that remains a separate, unbuilt feature). `set_active_tts` deliberately skips writing a
`voice` for voiceless TTS providers (e.g. google_translate) whose strict model would reject it.

## 2026-06-29 — Smart Notes: rules in the collection DB (synced) + per-note-type Deck scope

**What:** Two related changes to the Smart Notes feature.
- **Rules → collection DB**: the per-note-type `SmartNotesSettings` now persists in the Anki
  collection via `col.get_config`/`col.set_config` (key `omnia:smart_notes`) through a new
  `integration/store.py::SmartNotesStore`, so the rules **sync across devices** (AnkiWeb).
  Provider config ([llm]/[tts]) stays in the TOML config. `ReviewTimeEvaluator` now takes a
  `settings_provider` callable and reads FRESH each card; the plugin's `_settings()` and the
  dialog's load/save go through the store.
- **Deck scope**: `SmartNotesNoteTypeConfig.decks: list[int]` ([] = all decks). A pure
  `engine.applies_to_deck(config, deck_id)` gates generation; `anki_compat.note_deck_ids`
  feeds it. Batch skips out-of-scope notes (counted as skipped); review skips out-of-scope
  cards. The dialog gets a **Decks picker** (toolbar button → popover: "All decks" master +
  per-deck checkboxes; baked `all_decks`), and `decks` rides the save/auto/improve payloads.

**Why:** Smart Notes config had to survive a restart and travel with Anki's own sync, which
means living in the collection database rather than a file; and a note type's generation had to
be scopeable to specific decks (All, or a ticked subset).

**Files:** `plugins/smart_notes/integration/{store.py,__init__.py,review.py,batch.py}`,
`plugins/smart_notes/__init__.py`, `plugins/smart_notes/config.py`,
`plugins/smart_notes/engine/{rules.py,__init__.py}`, `core/anki_compat.py`,
`gui/smart_notes/{dialog.py,html.py,web/*}`; tests `test_smart_notes_store.py` + deck/review/
batch/html test additions; `scripts/ui_smoke.py` (round-trips via the store).

**How to verify:** `.venv/bin/python -m pytest tests/ -q -m "not llm and not tts"` → 415 passed;
`node --check` on the concatenated page JS clean. Real Anki: open Tools → Omnia → Configure on
Smart Notes, save rules, restart Anki → rules persist (now in the collection, not TOML); tick a
deck subset and confirm batch/review only generate there.

**Notes / rollback:** Rules moved OUT of the TOML config into the collection — a user with old
TOML-persisted rules would need to re-save once (there were none in practice). Deck ids are
collection-local (fine, the rules live in the same synced collection).

## 2026-06-29 — Config: direct-edit domain files (no override layer) + external secrets/

**What:** Replaced the "bundled defaults + single gitignored override" config model with
**direct-edit domain files**. `config/` now holds three LIVE files the user edits directly and
the add-on writes back to — `omnia.toml` (log_level + [plugins.*] enabled), `features.toml`
(per-feature settings), `providers.toml` ([llm]/[tts]) — each gitignored, with a tracked
`*.example.toml` template copied to the live name on first run (`ConfigLoader.ensure_live_files`).
Writes route to the owning file via `ConfigRepository._file_for` (plugins→omnia, features→
features, llm/tts→providers). Credential FILES live in a new top-level `src/omnia/secrets/`
(gitignored except README). No more `user_files/omnia.toml` override (user_files keeps only
logs + plugin state). `ConfigLoader` is now single-arg (`config_dir`); `read_overrides`/
`save_overrides`/`_load_defaults` removed in favour of `read_file`/`write_file`/`load_merged`.

**Why:** User wanted all config under `config/` with secrets external, and found the override
file redundant (it mirrored providers.toml/features.toml structure). The override layer's only
real benefit (surviving a packaged-add-on update) doesn't matter for the dev (symlink) workflow.

**Files:** `core/config/loader.py`, `core/config/repository.py`, `core/config/__init__.py`,
`__init__.py` (bootstrap), `.gitignore`, `tests/conftest.py`, `tests/core/test_config.py`,
`tests/core/test_manager.py`, `scripts/ui_smoke.py`; `config/*.example.toml` (templates),
`config/*.toml` (live, gitignored), `src/omnia/secrets/README.md`.

**How to verify:** `.venv/bin/python -m pytest tests/ -q -m "not llm and not tts"` → 395 passed;
fresh tmp dir seeded with only `*.example.toml` → ConfigLoader creates the live files + load
works + set_enabled/update_section round-trip to the right file. ruff/black clean.

**Notes / rollback:** CAVEAT — `config/` is overwritten on a packaged-add-on UPDATE (only
`user_files/` survives); fine for a dev symlink install. Credentials now live in
`config/providers.toml` (+ key files in `secrets/`); tests read them only via the deselected
`@llm`/`@tts` markers. To run live tests: `OMNIA_TEST_CONFIG` now names a config DIRECTORY.

## 2026-06-28 — Smart Notes table redesign + provider catalog + engine/authoring restructure

**What:** A large reworking of the Smart Notes feature, in three parts.
- **GUI redesign** (`gui/smart_notes/web/*` rebuilt as a 6-part IIFE + `dialog.py`/`html.py`): the
  per-field table now has separate **On** (generate?) and **Lock** (freeze + blur + skip
  Auto-smart/Improve, and actually disables editing) columns; the **Prompt** is edited in a popup
  (not inline); **Provider/Model/Voice** are kind-aware dropdowns (text/image → gemini/gemini_vertex/
  openrouter + curated model lists; tts → edge_tts/google_cloud/google_translate/piper + a Voice
  picker with "(auto-detect language)"); a **Preview ▶** per row + a global **Improve all**; clearer
  Auto-smart messaging (reports count / "nothing to fill"). Three new pycmd ops: `improve_prompt`,
  `improve_all`, `preview` (all off-thread, pushed back via `window.__sn*Result`).
- **New backend**: `core/providers/catalog.py` (curated models/voices baked into the page as
  `window.__SN_CATALOG`); `plugins/smart_notes/authoring/` (the **Anki Flashcard Expert** system
  prompt + `PromptAuthor`: auto_smart / improve / improve_all); TTS **language auto-detection** —
  with no pinned voice, the spoken text's language is detected (best-effort) so the voice matches.
- **Restructure** (`plugins/smart_notes/` flat → subpackages): `engine/` (pure: service +
  Generator-strategy generators + interpolation/rules/ordering/markdown/language), `authoring/`
  (pure: persona/author/models), `integration/` (impure Anki glue: batch/editor/field_menu/review).
  Three OOP/SOLID abstractions added: **Generator** strategy (Open/Closed — kind → class), **PromptAuthor**
  (DIP over LLMProvider), **LanguageDetector** (injected, best-effort).

**Why:** User `/goal` (9 items) to fix the Smart Notes config UX (the redesign) + a follow-up request
to group the growing plugin by concern with real class abstraction (the restructure).

**Files:** `core/providers/catalog.py` (new); `plugins/smart_notes/{engine,authoring,integration}/*`
(restructure); `gui/smart_notes/{dialog.py,html.py,web/01-bridge..06-init.js,page.html,page.css}`;
`gui/config_form.py` (bolder (i) icon); tests `tests/providers/test_catalog.py`,
`tests/plugins/test_smart_notes_{authoring,language}.py`, additions to `tests/gui/test_smart_notes_html.py`;
`scripts/ui_smoke.py` (new ops). Coupling kept: `engine/`+`authoring/` import no `aqt`/`anki`.

**How to verify:** `.venv/bin/python -m pytest tests/ -q` (430 passed, 66 skipped, 11 xfailed);
`.venv/bin/ruff check src/omnia tests` clean; JS concatenation `node --check` clean. Real-webengine:
`QT_QPA_PLATFORM=offscreen <Anki-python> scripts/ui_smoke.py` (needs aqt — run with Anki's interpreter),
then open Tools → Omnia → Configure on Smart Notes in real Anki to confirm the redesigned table paints.

**Notes / rollback:** The Lock column maps to the existing `prompt_locked` field and On to `enabled`
(no model migration). Curated model/voice lists are best-effort defaults; the GUI always preserves a
user's saved model/voice even if absent from the list. Language detection is on by default
(`GenerationService(..., detect_tts_language=True)`) and fully guarded (any failure → provider default).

## 2026-06-28 — Architecture refactor batch (rename, pydantic v1, per-plugin config, gui layout)

**What:** A user-requested structural cleanup, done in safe validated stages.
- **Rename** `src/omnia/features/` → `src/omnia/plugins/` (+ `tests/features`→`tests/plugins`); all
  imports/docstrings updated. (commit fec1f41)
- **Pydantic v2 → pure-Python v1**: v1.10 has a pure-Python core (verified `compiled=False` on
  cp313), so the per-OS binary `pydantic_core` vendoring is GONE — one pure-Python `vendor/universal/`
  copy ships on every OS. Migrated the v2 API (field_validator→validator, ConfigDict→class Config,
  model_dump→dict, model_validate→parse_obj, …); `vendor_deps.py` now installs `--no-binary pydantic`.
  (commit 9281c60)
- **One config class per plugin**: each plugin owns its Pydantic settings model in
  `plugins/<plugin>/config.py` with `Field(description=…)` (→ tooltips); the GUI form auto-derives via
  `core/config/schema.py:schema_from_model()`, removing the duplicate `config_schema()` ConfigField
  lists. Coupling stays clean — `core/config` never imports plugins; `feature_settings()` resolves the
  model via the registry. (commit 09ec658)
- **GUI per-plugin folders + assets-in-files**: `gui/<plugin>/` for plugin-specific dialogs;
  ALL embedded JS/HTML/CSS extracted from Python into asset files under `gui/<area>/web/`, loaded by
  `gui/assets.py` (`read_asset`/`read_assets`); the two big panels split into ordered pieces
  (typed_accuracy 5, smart_notes 4), concatenated byte-equivalent. (commits 5f12750, ebb0d97)

**Why:** user directives to make the layout cleaner, kill the binary-vendoring complexity, and stop
embedding markup in Python.
**How to verify:** `pytest tests/ -q` (388 pass); `vendor_deps.py` produces zero `.so`/`.pyd`;
offscreen `ui_smoke.py` + the real-Anki dialog-render harness show the Smart Notes table populated
(94 note types, 14 rows) from the new split asset paths.
**Notes / rollback:** v1 is maintenance-mode (accepted trade for pure-Python portability). Each refactor
is its own commit, individually validated, so any stage can be reverted in isolation.

## 2026-06-28 — Smart Notes redesign: note-type table + AI auto-smart + grouped webview UI

**What:** Reworked the Omnia settings UI and Smart Notes around the user's spec.
- **Settings UI**: rebuilt as an `AnkiWebView`-hosted HTML/CSS/JS page (new reusable
  `gui/web_dialog.py` `WebDialog` seam) — grouped (Reviewing / Grading / AI), gradient header,
  animated toggle switches, light/dark, hover tooltips. The Grading tooltip states that Typing
  Accuracy + Overdue Guard COOPERATE (typing grades, overdue caps) and need NOT be mutually
  exclusive — answering the "do they conflict?" question in the UI.
- **Smart Notes**: note-type-centric model — one BASE field (a word OR phrase, never generated)
  + per-field config (enabled, type text/tts/image, prompt referencing {{Base}}+others,
  prompt_locked, provider, model, voice, overwrite); prompts form a DAG. New `auto_smart.py`:
  the LLM ("senior language master") infers each enabled, non-locked field's type + prompt from
  its name + the base, so the user needn't hand-write prompts. New webview table dialog
  (`smart_notes_dialog.py` + pure `smart_notes_html.py`): note-type/base-field selectors,
  editable rows (On/Type/Prompt+🔒/Provider/Model/Overwrite), Create field (mutates the note
  type), ✨ Auto-smart, Save.

**Why:** `/goal` — group features, beautify the UI (gradient/animation/tooltip), and make Smart
Notes a per-note-type table that automates prompt/type authoring.
**Files:** `gui/{web_dialog,settings_html,settings_dialog,smart_notes_dialog,smart_notes_html}.py`,
`core/plugin.py` (group/tooltip), `core/manager.py` (grouping), `features/smart_notes/{auto_smart,logic,__init__,batch,review_evaluator,field_menu}.py`, `core/config/models.py`, `core/anki_compat.py` (add_note_type_field), tests.
**How to verify:** `pytest tests/ -q` (~373 pass); offscreen `ui_smoke.py` builds both webview
dialogs and round-trips toggle/load/save through the bridge.
**Notes / rollback:** Commits 388ef9b (settings UI + seam), 42f1579 (smart_notes). Conflict
answer: ease pipeline composes typed_accuracy@100 → overdue_guard@200, so they don't conflict.

## 2026-06-28 — IDEAS / roadmap for Smart Notes (for later — user will review)

Per the user's request to propose ideas freely and log them here (not implemented unless noted):

- **Web/PDF clipper → AnkiConnect → auto-gen** (BEING SCAFFOLDED in `3rdparty/`): double-click a
  word/phrase in the browser → "+" tooltip → send word + **context** (containing sentence /
  paragraph) via AnkiConnect `addNote` into a capture deck → Omnia auto-fills the rest at review
  time. Context matters: a word's card is far richer when the source sentence is captured.
- **Context-aware generation**: let a prompt reference a `{{Context}}`/`{{Sentence}}` field so
  meaning/example/translation are disambiguated by the real usage the learner saw (already
  supported by the multi-field DAG — just needs a Context field on the note type).
- **Per-language presets**: ship auto-smart presets ("English vocab", "Japanese kanji", "German
  noun+article", "IPA + audio") so a new note type is one click to a full pipeline.
- **Cloze example sentences**: generate an example and auto-cloze the target word/phrase.
- **Pronunciation/IPA + TTS pairing**: an "IPA" text field + an "Audio" tts field of the base,
  auto-detected by auto-smart (already type-infers tts for Audio/Pronunciation fields).
- **Image mnemonics**: image field generated from the meaning, not just the word, for abstract terms.
- **Disambiguation / sense selection**: when a word has multiple senses, use the captured context
  to pick the right sense before generating.
- **Cost/preview guard**: a per-note "preview" (Test with random note) before batch-generating a
  whole deck, with an estimated provider-call count.

## 2026-06-28 — Faithfulness audit + faithful re-port of all 3 reference features

**What:** A 3-agent faithfulness audit  found every feature
had substituted a simpler surface for what its reference add-on actually does; re-ported all
24 items faithfully, keeping the deliberate Omnia improvements (cooperative ease pipeline,
SVG countdown ring, central provider config). typed_accuracy: SQLite `typed_answer_log`
(4-way result, attempts vs unique-last, subdeck/time queries) + the interactive donut panel
JS-injected into the **Statistics** screen (was a static deck-overview table); answer side
retry-polls + forces Hard on empty. auto_flip: audio-aware arming, filtered-deck fix
(`odid or did`), Ctrl+J toggle, two-stage Enter cancel, mpv `--range`, use_global/use_deck.
smart_notes: DAG/chained fields + cycle detection, Markdown→HTML, per-field TTS voice, rich
per-rule PromptDialog, field menu + custom palettes, cancellable deck batch, review-time gen.
**Why:** `/goal` faithful adaptation of the (now removed) reference checkouts; user demonstrated the typed_accuracy
stats-screen gap, a full audit confirmed it was systemic.
**Files:** `src/omnia/features/{typed_accuracy,display_interval,auto_flip,smart_notes}/**`,
`src/omnia/gui/smart_notes_{dialog,prompt_dialog,custom_prompt}.py`, `core/anki_compat.py`,
`core/reviewer/*`.
**How to verify:** `pytest tests/ -q` (offline ~270 pass); `QT_QPA_PLATFORM=offscreen
"<AnkiPyenv>/bin/python" scripts/ui_smoke.py` (all hooks/dialogs incl. PromptDialog).
**Notes / rollback:** Commits 0c09f6d, 9dac893, 35d2fa0, ae75cba. Documented deferrals:
auto_flip native Deck-Options tab (Svelte, version-fragile → kept gear dialog); review-time
generation uses the safe current-card variant, not scheduler lookahead.

## 2026-06-28 — Provider corrections (a prior project-aligned) + per-OS vendoring + TOML config

**What:** (1) `model` fixed only at provider construction — removed the per-call `model=`
param; per-rule overrides build a provider via `ProviderHub.llm(*, model, provider)`. (2)
Gemini `generate_image` uses a prior project's wire shape (`responseModalities ["TEXT","IMAGE"]` +
`inlineData` base64). (3) Removed ALL subprocess/CLI (gcloud token fallback, piper shell-out).
(4) Vendor split into `universal/` + per-OS dirs (`mac_arm64/mac_x64/win_x64/linux_x64`) with
a `platform`-aware loader so the add-on runs on Windows + Mac Intel, not just Mac ARM. (5)
Defaults unified on TOML (`omnia.yaml`→`omnia.toml`); PyYAML dropped from vendoring.
**Why:** explicit user direction on provider design, cross-platform (Windows) support, config clarity.
**Files:** `core/providers/**`, `token_source.py`, `tts/piper.py`, `omnia/__init__.py`,
`scripts/vendor_deps.py`, `src/omnia/vendor/**`, `core/config/loader.py`, `config/omnia.toml`.
**How to verify:** `pytest tests/providers -q`; `python scripts/vendor_deps.py` (idempotent,
repopulates all 4 per-OS dirs); pydantic v2 imports under cp313 from `universal`+`mac_arm64`.
**Notes / rollback:** Commits c42c1b5, 35d2fa0, c447b63. piper now needs a vendored/injected
runner (no shell-out); the default raises a clear error.

## 2026-06-28 — Bespoke per-feature UIs + plugin config seam (+ git hygiene)

**What:** Built the three reference-parity UIs and the seam they needed. (1) **Plugin seam**:
`PluginContext` now carries the `ConfigRepository` + a `reload_self()` callback (so a plugin can
persist choices from its OWN in-Anki UI and re-apply), and `FeaturePlugin.custom_config_dialog()`
lets a feature supply a bespoke settings dialog (routed by the settings dialog when present).
(2) **smart_notes**: an editor ✨ button generates the configured field rules for the current
note (shared generation core with the Browser action, off-thread), and a `SmartNotesDialog`
(QTableWidget of rules) is the bespoke config dialog. (3) **typed_accuracy**: a JSON-backed
`StatsStore` records each typed result; the deck overview renders an inline-SVG donut +
pass-rate/avg-accuracy card (`overview_will_render_content`), gated by `show_stats`. (4)
**auto_flip**: a self-contained SVG countdown overlay (pushed via `anki_compat.reviewer_eval`
from the single `_schedule`/`_cancel` chokepoints, gated by `show_timer`) + a per-deck options
dialog from the deck gear menu (`deck_browser_will_show_options_menu`) writing `AutoFlipDeckOverride`
via `ctx.config` + `reload_self`. Pure logic (row↔rule mapping, plan building, stats summarize/
donut/card, countdown JS, effective_delays) is unit-tested.
**Why:** Reach feature parity with the reference add-ons (smart-notes editor button, typed-accuracy
stats, auto-flip countdown + deck options); the seam was the prerequisite.
**Files:** `core/plugin.py` (PluginContext fields + custom_config_dialog), `core/manager.py`,
`gui/settings_dialog.py`, `gui/smart_notes_dialog.py` (new), `features/smart_notes/{__init__,logic,
editor.py(new)}`, `features/typed_accuracy/{__init__,stats.py(new)}`, `features/auto_flip/{__init__,
logic,countdown.py(new),deck_options.py(new)}`, `tests/features/*`.
**How to verify:** `pytest -m "not llm and not tts and not integration"` (184 pass); Anki bundled
python imports all three UIs + `SmartNotesPlugin().has_custom_config_dialog()`; `.ankiaddon` builds.
The reviewer/overview/editor/deck-menu glue only runs inside a live Anki — import-verified + pure
logic tested headless; click-through needs a live Anki session.
**Notes / rollback:** `.claude/` (and other agent folders) are now gitignored + untracked per user
request — these working docs are LOCAL only, not committed.

## 2026-06-28 — Real per-provider sweep + provider classification + xfail-on-quota

**What:** Expanded real-provider testing from one contract to a full per-provider sweep, both at
the provider level and through the feature that uses them. (1) **Provider classification**: each
provider declares ``requires_api`` (False for keyless/offline — google_translate, edge_tts,
piper); factories expose ``available_{llm,tts}_providers_requiring_api()`` /
``available_keyless_{llm,tts}_providers()``. (2) **Per-provider real tests** (one parametrized
case each) derive their marker from that classification: ``@pytest.mark.llm`` for LLM,
``@pytest.mark.tts`` for keyed/cloud TTS, UNMARKED (always-run) for keyless TTS — via
``pytest.param(..., marks=...)``. (3) **xfail-on-limit**: ``ProviderError.status_code`` +
``conftest.call_or_xfail`` turn a quota / rate / token / transient (incl. network) limit into
``xfail`` (recorded, not a failure); genuine wiring bugs still fail; no-creds → per-provider
skip. (4) **smart_notes** is now tested end-to-end against each real LLM (text/image) + TTS
provider. (5) Offline ``test_provider_metadata`` guards the classification (partitions all
providers; matches each class's ``requires_api``; name→class map matches the builders).
(6) **Security**: real keys moved out of the tracked ``providers.toml`` into the gitignored
``user_files/omnia.toml``.
**Why:** User wanted every LLM/TTS provider swept for real (keys now provided), markers split per
provider by what each actually needs, free/open-source providers to always run, and quota/token
limits reported as xfail rather than failing the suite.
**Files:** `core/providers/errors.py` (status_code), `core/providers/http.py`, `core/providers/
{llm,tts}/base.py` (requires_api), `tts/{google_translate,edge_tts,piper}.py`, `{llm,tts}/factory.py`
+ package `__init__`s + `providers/__init__.py` (classification fns), `pyproject.toml` (tts marker),
`tests/conftest.py` (call_or_xfail, per-provider builders), `tests/providers/{test_real_llm_providers,
test_real_tts_providers,test_provider_metadata}.py`, `tests/features/test_smart_notes_real.py`,
`config/providers.toml` (keys blanked).
**How to verify:** `pytest -m "not llm and not tts and not integration"` green offline;
`pytest -m "llm or tts"` runs live (gemini_vertex+openrouter+google_cloud pass, gemini xfails on
free-tier quota, no-creds skip); full `pytest` = 149 passed / 26 skipped / 2 xfailed.
**Notes / rollback:** Live keys ONLY in gitignored `user_files/omnia.toml` (or `OMNIA_TEST_CONFIG`).
edge_tts/piper skip unless their package/binary is installed. Adding a keyless LLM later flips
`available_keyless_llm_providers()` (today empty) and the metadata guard will confirm it.

## 2026-06-28 — Per-provider LLM/TTS config + real-LLM contract testing (+ 3 live-caught bug fixes)

**What:** Reshaped the provider/config shared seam. (1) **Per-provider config**: `[llm]` and
`[tts]` in `providers.toml` now have one subsection per provider (`[llm.gemini_vertex]`,
`[llm.openai]`, `[tts.google_cloud]`, …); `provider` selects the active one. Vertex auth was
folded into `[llm.gemini_vertex]` (deleted `vertex.toml` + `VertexSettings`); `google_cloud`
TTS reuses that Google auth, bridged by the hub. Shared `LLMModelSettings` base holds the
common `text_model`/`image_model`/`embedding_model`. The factories stay flat-dict-based —
`ProviderHub._llm_config`/`_tts_config` project the active nested subsection into the flat dict
(`text_model`→`model`), so the provider layer never sees config-file structure.
(2) **Real-LLM testing** (no `--fake-llm` flag): a `llm` marker + an abstract `LLMProviderContract`
with two always-collected subclasses — `TestFakeLLMContract` (canned, free) and `@pytest.mark.llm
TestRealLLMContract` (the configured provider; auto-skips without creds from an untracked
`user_files/omnia.toml`/`OMNIA_TEST_CONFIG`). (3) The live Vertex run **caught 3 real bugs the
mocks hid**: the OAuth2 token exchange sent a JSON body (added `HttpClient.post_form` form-encoding),
Vertex requires `contents[].role="user"`, and reasoning models starve on tiny `max_tokens`
(hardened the Gemini parser + budget). (4) **All pytest tests converted to `Test*` classes**
(no bare `def test_*`); convention codified in CONVENTIONS.
**Why:** User asked for per-provider config split (llm then tts), real-LLM testing as the default
behaviour, a shared model-id base, and class-based tests.
**Files:** `core/config/models.py` (nested LLM/TTS models + `LLMModelSettings`, `active()`,
`google_auth()`; removed `VertexSettings`), `core/config/{loader,repository,__init__}.py`,
`core/providers/__init__.py` (hub projection + auth bridge), `core/providers/http.py` (`post_form`),
`core/providers/token_source.py` (form exchange), `core/providers/llm/gemini.py` (role + parse),
`config/providers.toml` (new shape; deleted `config/vertex.toml`), `core/manager.py`, `pyproject.toml`
(`llm` marker), `tests/conftest.py` (FakeLLMProvider, `real_llm_provider_or_skip`), `tests/providers/
{test_llm_contract,test_provider_hub,test_http_retry,test_token_source}.py`, all `tests/**` (class-based),
`.claude/CONVENTIONS.md`.
**How to verify:** `.venv/bin/python -m pytest tests/ -m "not integration" -q` (133 pass with creds
wired, else 130 pass + 3 `llm` skipped); `-m "not llm and not integration"` stays free/offline;
ruff/black/isort clean; Anki bundled-python `import omnia` OK. Real Vertex path verified live
(project <gcp-project-id>, gemini-2.5-flash).
**Notes / rollback:** Live `@llm` creds live ONLY in gitignored `src/omnia/user_files/omnia.toml`
(taken from the prior project's Vertex credentials) or `OMNIA_TEST_CONFIG` — never the tracked `providers.toml`,
so no secret is committed and CI without creds auto-skips. `embedding_model` is config-only
(reserved; no consumer yet).

## 2026-06-28 — More TTS providers, per-feature config GUI, vendoring + Anki-load verify, HTTP retry

**What:** (1) Added TTS providers from a prior project — **google_cloud** (REST, reuses the Vertex
`TokenSource`), **edge_tts** (injectable `EdgeSynthesizer`), **piper** (injectable
`PiperRunner`); TTS now has 7 providers, LLM 5. (2) The provider **sweep** now builds + runs
+ asserts non-empty output for EVERY llm/tts config. (3) Each feature declares
`config_schema()`; the settings dialog renders a generic **Configure** form (write-back +
live reload). (4) **Vendored** pydantic/pydantic_core(cp313)/PyYAML/tomli_w/rsa/pyasn1 into
`src/omnia/vendor` and verified the add-on **loads in real Anki 25.09.2** (all 5 plugins
register, config validates, GUI imports, all 8 gui_hooks exist). (5) Adapted a prior project's HTTP
**retry/backoff** into `UrllibHttpClient` via an injectable `RetryPolicy`. Moved `TokenSource`
to `core/providers/` (shared by gemini_vertex + google_cloud).
**Why:** User asked for more TTS types, a complete config sweep, real per-feature settings UI,
and to confirm the add-on runs in Anki; adapt valuable a prior project core.
**Files:** `core/providers/tts/{google_cloud,edge_tts,piper,factory}.py`,
`core/providers/token_source.py`, `core/providers/http.py` (RetryPolicy), `core/providers/__init__.py`,
`core/config/models.py`, `config/providers.toml`, `gui/{config_form,settings_dialog}.py`,
`features/*/__init__.py` (config_schema), `src/omnia/vendor/`, `tests/providers/*`, `tests/features/test_config_schema.py`.
**How to verify:** `pytest tests/ -m "not integration"` (121 pass); vendoring +
`QT_QPA_PLATFORM=offscreen "<AnkiProgramFiles>/.venv/bin/python" -c "import omnia"` loads clean.
**Notes / rollback:** Vendored `pydantic_core` is **cp313 macOS arm64 only** — Windows needs
its own wheel + a platform-selecting loader (TODO). Per-reference bespoke UIs (smart_notes ✨
editor button, typed_accuracy stats card, auto_flip reviewer countdown, deck-options) are NOT
yet built — only the unified settings dialog + per-feature config form exist.

## 2026-06-28 — Five feature plugins + settings GUI

**What:** Implemented the five bundled features as thin `FeaturePlugin`s on the shared
seams: `auto_flip` (timed auto-advance), `typed_accuracy` (typing-accuracy → ease via JS +
pycmd + ease transformer), `display_interval` (per-card answer-side overlay), `overdue_guard`
(forces overdue cards to Hard/Again via an ease transformer), and `smart_notes` (LLM
text/image + TTS field generation from the Browser, off the UI thread). Added the
card-based settings dialog (Tools → Omnia) listing every plugin with a live enable toggle.
**Why:** Deliver the user's target features and the "tick to enable" all-in-one UI; prove the
pluginize architecture (typed_accuracy was split into 3 cooperating plugins).
**Files:** `src/omnia/features/{auto_flip,typed_accuracy,display_interval,overdue_guard,smart_notes}/`,
`src/omnia/features/__init__.py`, `src/omnia/gui/settings_dialog.py`, `tests/features/*`.
**How to verify:** `.venv/bin/python -m pytest tests/ -m "not integration"` (101 pass);
`python scripts/install_dev.py` then in Anki open Tools → Omnia and toggle features.
**Notes / rollback:** Each plugin fully tears down on disable (verified by tests). Known
limitation: `display_interval` reflects `overdue_guard` (synchronous) but not `typed_accuracy`
(its ease arrives async via pycmd after the overlay computes) — documented in its docstring.

## 2026-06-28 — Core foundation: plugin system, shared seams, provider layer, typed config

**What:** Built the modular monolith: `@register` registry + `FeaturePlugin`/`PluginContext`
+ `PluginManager` lifecycle; four shared seams (reviewer **ease pipeline** with one
`_answerCard` wrap + ordered transformers, **web injector** for reviewer JS/CSS + pycmd
routing + per-card dynamic JS, **provider layer** with `LLMProvider`/`TTSProvider` +
`HttpClient` DIP + `TokenSource` Strategy, `anki_compat` shims); and a Pydantic v2 config
layer loading split YAML/TOML defaults (`config/`) + user overrides (`user_files/omnia.toml`).
LLM: openai-compatible, gemini, **gemini_vertex** (service-account/gcloud/token). TTS: free
google_translate + openai-compatible.
**Why:** Make features thin and cooperative; adapt a prior project's provider design; OOP/SOLID.
**Files:** `src/omnia/core/**`, `src/omnia/config/**`, `src/omnia/__init__.py`,
`tests/core/**`, `tests/providers/**`.
**How to verify:** `.venv/bin/python -m pytest tests/ -m "not integration"`; provider sweep
covers every LLM/TTS provider (mocked); set `OMNIA_IT_VERTEX_PROJECT`/creds + `pytest -m
integration` for real Vertex.
**Notes / rollback:** Runs in Anki 3.13. `pydantic_core` (binary) + `rsa`/`pyasn1` (for
Vertex service-account auth) must be vendored per-platform — see requirements-vendor.txt.

*(Add feature entries below, newest first.)*
