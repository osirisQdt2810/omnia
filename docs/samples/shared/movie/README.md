# The Movie Listening card, in parts

The front template of `docs/samples/movie-listening/sample.md` holds one function; each file here is a stretch of
that function's body, copied between its markers by `python -m scripts.dev.sample_blocks`. They share its variables,
so the order in the template matters: a part uses what stands above it as it loads, and any function at any time.

| Folder | What it does |
|---|---|
| `note/` | elements, the note's rows read, the missing words chosen |
| `playing/` | the clip on the card, the repeat and speed buttons, the scene strip |
| `lines/` | the list: following the film, a row, the panel of the line at work |
| `modes/` | what one mode alone has: Shadowing with its recording and its two lanes, Quiz, Chat |
| `walk/` | one line after another: where the learner is, answers, the result |
| `omnia/` | what a line is asked as, what Omnia says, the two switches |
| `look/` | the styles, one file a part |

What any card needs stands beside this folder and is copied in first: `words/` (which words are one word), `playing/`
(one stretch of a sound or a film), `steps/` (a card asked in steps, and Omnia). The card works without Omnia.
