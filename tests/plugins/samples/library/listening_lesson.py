"""The IELTS Listening lesson note the tests of its cards open: demo text, never shipped."""

from __future__ import annotations


def clips(*names: str) -> str:
    """A field holding ``names`` as Smart Notes writes them (one ``<audio>`` per clip)."""
    return "".join(f'<audio src="{name}" preload="none"></audio>' for name in names)


#: A lesson note: its Fill in and Dictation cards. Demo text, never shipped.
LESSON = {
    "ID": "L1-90",
    "Kind": "lesson",
    "Part": "1",
    "Title": "Joining a swimming class",
    "Context": "A woman phones a sports centre to join a class.",
    "Task": "Complete the form. Write ONE WORD AND/OR A NUMBER for each answer.",
    "Speakers": "A = Caller || B = Staff",
    "Topic": "health",
    "Accent": "AU",
    "Ideas": "<br>".join(
        [
            "~ B(m): Bankside Sports Centre, hello.",
            "## Name | Name: Maria ___",
            "answer: Lindqvist",
            "B(m): Your name, please?",
            "A(f): Maria Lindqvist. That&#39;s L-I-N-D-Q-V-I-S-T.",
            "say: Maria Lindqvist.",
            "## Day | Day: ___ evenings",
            "answer: Thursday",
            "also: Thursdays",
            "wrong: Monday || Tuesday",
            "A(f): The class is on Mondays, isn't it?",
            "B(m): It's moved. It's on <i>[[Thursdays]]</i> now.",
            "~ A(f): Thursday suits me better.",
            "trap: Monday was the old day.",
            "say: It's on Thursdays now.",
            "vi: Lớp chuyển sang thứ Năm.",
            "## Cost | Cost per term: £___",
            "answer: 45",
            "B(m): It costs [[forty-five]] pounds a term.",
        ]
    ),
    "Audio": clips(*(f"ielts-a{n}.mp3" for n in range(5))),
    "Echo audio": clips("ielts-e0.mp3", "ielts-e1.mp3"),
    "VI": "",
    "Source": "original",
    "Tags": "topic::listening::p1 band::7.5",
}
