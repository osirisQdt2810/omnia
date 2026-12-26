"""The IELTS Speaking lesson notes the tests of their cards open: demo text, never shipped.

``TOPIC`` is a Part 1 topic (Ask 1, Shadow 1, Talk 1); ``THEME`` a Part 2 card with the discussion
that follows it (Ask 2 to Talk 2, Ask 3 to Talk 3).
"""

from __future__ import annotations


def clips(*names: str) -> str:
    """A field holding ``names`` as Smart Notes writes them (one ``<audio>`` per clip)."""
    return "".join(f'<audio src="{name}" preload="none"></audio>' for name in names)


def _lines(*lines: str) -> str:
    return "<br>".join(lines)


#: A Part 1 lesson: three questions on one topic.
TOPIC = {
    "ID": "S1-90",
    "Kind": "lesson",
    "Part": "1",
    "Topic": "music",
    "Title": "The music you listen to",
    "Context": "The test has just begun. The examiner asks you three short questions about music.",
    "Ideas": _lines(
        "## Kind of music | What kind of music do you listen to?",
        "phrase: a bit of everything || it depends on my mood",
        "say: [[A bit of everything]], really. [[It depends on my mood]]: something calm "
        "while I cook, and something loud when I run.",
        "why: Two small scenes say more than a list of names.",
        "vi: Mỗi thứ một chút, thật ra là tùy tâm trạng.",
        "## Playing | Can you play an instrument?",
        "phrase: I&#39;ve been learning || I&#39;m no expert",
        "say: Yes, the ukulele. [[I&#39;ve been learning]] it for a year, and [[I&#39;m no "
        "expert]], but my neighbours don&#39;t complain any more.",
        "why: The joke is a detail nobody else would give.",
        "## Concerts | Do you like going to concerts?",
        "phrase: there&#39;s nothing like || the only trouble is",
        "say: I love them. [[There&#39;s nothing like]] hearing a song with a thousand other "
        "people. [[The only trouble is]] getting home afterwards.",
        "why: It answers first, then gives one good side and one bad one.",
    ),
    "Opening": _lines(
        "## Ask 1",
        "Good morning. I&#39;m your examiner today.",
        "In this first part, I&#39;d like to ask you some questions about yourself.",
        "Let&#39;s talk about music.",
        "## Shadow 1",
        "You are going to hear three questions about music, each with a strong answer.",
        "Listen first, then say the answer the same way.",
        "## Talk 1",
        "Good morning. I&#39;m your examiner today.",
        "Let&#39;s talk about music.",
    ),
    "Opening audio": clips(*(f"ielts-o{n}.mp3" for n in range(7))),
    "Question audio": clips(*(f"ielts-q{n}.mp3" for n in range(3))),
    "Model audio": clips(*(f"ielts-m{n}.mp3" for n in range(3))),
    "Source": "original",
    "Tags": "topic::speaking::p1::music",
}

#: A Part 2 card and its discussion.
THEME = {
    "ID": "S2-90",
    "Kind": "lesson",
    "Part": "2",
    "Topic": "skills",
    "Title": "Something you repaired",
    "Context": "The examiner hands you a card. In the test you would talk about it for two "
    "minutes.",
    "Cue": "Describe something you repaired yourself || what it was || how it broke || how "
    "you repaired it || and explain how you felt afterwards",
    "Ideas": _lines(
        "## What it was | Open your talk: what did you repair?",
        "phrase: I&#39;d like to tell you about || it had been in the family for",
        "notes: lamp · grandmother · green glass",
        "say: [[I&#39;d like to tell you about]] an old desk lamp with a green glass shade. "
        "[[It had been in the family for]] forty years.",
        "why: One colour and one number, and we can already see it.",
        "## How it broke | What happened to it?",
        "phrase: all of a sudden",
        "notes: cat · Sunday · dark",
        "say: One Sunday evening the cat jumped onto the desk and, [[all of a sudden]], I "
        "was sitting in the dark.",
        "why: A short scene with a time and a place, not an explanation.",
        "## How you repaired it | How did you repair it?",
        "phrase: step by step || to my surprise",
        "notes: video · new wire · two tries",
        "say: I watched a video and went through it [[step by step]]. The first wire was too "
        "short, but the second time, [[to my surprise]], it lit up.",
        "why: One thing goes wrong first, so the end feels earned.",
        "## How you felt | Finish: how did you feel afterwards?",
        "phrase: I couldn&#39;t help smiling || looking back",
        "notes: proud · call · still there",
        "say: [[I couldn&#39;t help smiling]]. I rang my grandmother at once. [[Looking "
        "back]], I was prouder of that lamp than of anything I had bought.",
        "why: It ends on a feeling, not on a fact.",
    ),
    "Title 3": "Repairing things or buying new ones",
    "Context 3": "Your two-minute talk is over. The examiner now discusses the wider topic "
    "with you.",
    "Ideas 3": _lines(
        "## Why people buy | Why do people buy new things instead of repairing old ones?",
        "phrase: it&#39;s simply easier || in the long run",
        "say: Mostly because [[it&#39;s simply easier]]. A new kettle costs less than an hour "
        "of somebody&#39;s work. My own went in the bin over one small switch, although "
        "[[in the long run]] that habit is expensive.",
        "why: A view, a reason with money in it, and a small example.",
        "## At school | Should schools teach children to repair things?",
        "link: Let&#39;s think about young people.",
        "phrase: I&#39;d say so || hands-on",
        "say: [[I&#39;d say so]], yes. A [[hands-on]] lesson shows that a mistake can be put "
        "right. A friend of mine still sews because of one teacher.",
        "why: The example is one person, so it is easy to believe.",
    ),
    "FollowUps": "Do you still use the lamp?",
    "Opening": _lines(
        "## Ask 2",
        "Now I&#39;m going to give you a topic, and I&#39;d like you to talk about it.",
        "Here is your card.",
        "Describe something you repaired yourself.",
        "## Shadow 2",
        "You are going to hear a talk about something repaired, point by point.",
        "Listen first, then say each point the same way.",
        "## Talk 2",
        "Now I&#39;m going to give you a topic, and I&#39;d like you to talk about it for one "
        "to two minutes.",
        "Before you talk, you have one minute to think. You can make some notes.",
        "Here is your card. Describe something you repaired yourself.",
        "## Ask 3",
        "We&#39;ve been talking about something you repaired.",
        "Now I&#39;d like to discuss some more general questions with you.",
        "## Shadow 3",
        "You are going to hear two questions, each with a strong answer.",
        "Listen first, then say the answer the same way.",
        "## Talk 3",
        "We&#39;ve been talking about something you repaired.",
        "Now I&#39;d like to discuss some more general questions with you.",
    ),
    "Opening audio": clips(*(f"ielts-p{n}.mp3" for n in range(14))),
    "Question audio": clips(*(f"ielts-r{n}.mp3" for n in range(4))),
    "Model audio": clips(*(f"ielts-n{n}.mp3" for n in range(4))),
    "Question audio 3": clips("ielts-s0.mp3", "ielts-s1.mp3"),
    "Model audio 3": clips("ielts-t0.mp3", "ielts-t1.mp3"),
    "Source": "original",
    "Tags": "topic::speaking::p2::skills",
}
