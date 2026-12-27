# The Dictation Notebook card, in parts

The front template of `docs/samples/dictation-notebook/sample.md` holds one function; each file here is a stretch of
that function's body, copied between its markers by `python -m scripts.dev.sample_blocks`. They share its variables,
so the order in the template matters: a part uses what stands above it as it loads, and any function at any time.

| Folder | What it does |
|---|---|
| `note/` | elements, the learner's settings, the note's rows read |
| `player/` | the tape played, the player and the plant drawn |
| `page/` | the notebook: its rows, the one box laid over the blank at work, the head and the foot, the guide |
| `writing/` | a word or a line checked, what is said of a wrong one, hints, giving up |
| `walk/` | what goes from the front to the back, one line after another, the result, the keys |
| `omnia/` | what a line is asked as, and what Omnia says |
| `look/` | the styles: the room, the player, the page, the words, what opens over it, a narrow window |
| `fonts/` | the two fonts, cut to English and drawn into the style, with their licence |

What any card needs stands beside this folder and is copied in first: `words/` (which words are one word), `playing/`
(one stretch of a sound or a film), `steps/` (a card asked in steps, and Omnia). The card works without Omnia.
