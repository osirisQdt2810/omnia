"""Voice Answer's recognition settings (under Listening & recognition), declared once (pure).

Each field here is assigned to its key in Voice Answer's settings model
(:class:`~omnia.plugins.reviewing.voice_answer.config.VoiceAnswerSettings`), so the form draws
them in the settings' own order while their words live beside the hints they configure
(:mod:`.hint` and its levels). Bias recognition's own rows sit under it, each shown only with its
level: Acoustic check's acceptance, Light's Context fields, Lead-in's Lead-in fields,
Sound-alikes' Neighbours. **Scoring method** (By words | By sounds) is always shown, and under it
the Scoring model of that method (a speech model that scores, or a phoneme model): the Acoustic
check and the Pronunciation check's Fit to the answer weigh the take with it. The rest may differ
per note type and card. The prompts themselves, the retry and the cap are fixed in the levels,
not settings.

The speech model and the Scoring model are chosen for every note type (Voice Answer's Speech
model row, and the Scoring model below); a note type or a card may pick its own of each
(ADR-115), in a row that stands in for the shared one on its page (``stands_in_for``). Left
blank, it uses the shared choice, so nothing is copied into a note type that never picks one.

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

from pydantic import Field

from omnia.core.language.i18n import Text
from omnia.plugins.reviewing.voice_answer.cards.sections import LISTENING
from omnia.plugins.reviewing.voice_answer.listening.recognition.strength import (
    ACOUSTIC,
    FULL,
    LABELS,
    LEAD_IN,
    LIGHT,
    SOUND_ALIKES,
    STRENGTHS,
)

TIDY = Field(
    True,
    per_note_type=True,
    title=Text(
        "Ignore capitalisation and end punctuation from speech",
        "Bỏ qua chữ hoa và dấu câu cuối từ giọng nói",
    ),
    section=LISTENING,
    description=Text(
        "What you say is typed into a card's answer box with the card's own capitals and "
        "without the full stop, ! or ? the speech model adds, so “Knitting needle.” is not "
        "two typing errors for “knitting needle”. An answer that ends with one keeps it.",
        "Những gì bạn nói được gõ vào ô đáp án của thẻ theo đúng chữ hoa của thẻ và không có "
        "dấu chấm, ! hay ? mà model nhận dạng thêm vào, nên “Knitting needle.” không bị tính "
        "hai lỗi gõ so với “knitting needle”. Đáp án tự kết thúc bằng dấu đó thì vẫn giữ.",
    ),
)
#: The guide heading that lists which models read a prompt and which can score.
WHICH_MODELS_ANCHOR = "which-models-can-hint-and-score"
#: The link to it, at the foot of Bias recognition's ⓘ and in the Pronunciation check.
WHICH_MODELS = Text("Which models? →", "Những model nào? →")
_ACOUSTIC = f"hint_strength={ACOUSTIC}"
#: How the Scoring model weighs a take: by words (a speech model that scores, Whisper) or by
#: sounds (a phoneme model, omnia-infer 1.4). Stored ids (ADR-010).
BY_WORDS = "words"
BY_SOUNDS = "sounds"
SCORING_METHODS = (BY_WORDS, BY_SOUNDS)
SCORING_METHOD_LABELS = {
    BY_WORDS: Text("By words (speech model)", "Theo từ (model giọng nói)"),
    BY_SOUNDS: Text("By sounds (phoneme model)", "Theo âm (model nghe âm)"),
}
_BY_WORDS = f"scoring_method={BY_WORDS}"
_BY_SOUNDS = f"scoring_method={BY_SOUNDS}"
_LIGHT = f"hint_strength={LIGHT}"
_LEAD_IN = f"hint_strength={LEAD_IN}"
_SOUND_ALIKES = f"hint_strength={SOUND_ALIKES}"

HINT_STRENGTH = Field(
    FULL,
    per_note_type=True,
    title=Text(
        "Bias recognition toward the expected answer",
        "Nghiêng phần nhận dạng về phía đáp án",
    ),
    choices=STRENGTHS,
    choice_labels=LABELS,
    segmented=True,
    section=LISTENING,
    guide=f"voice-answer/README.md#{WHICH_MODELS_ANCHOR}",
    guide_label=WHICH_MODELS,
    description=Text(
        "How much the speech model is told before it hears your answer, from none to the "
        "answer itself; one level per listen. A word said alone has no context, so the model "
        "guesses a commoner word (“pounce” heard as “pounds”); the more it is told, the more it "
        "leans toward the answer, even when you said it wrong.\n"
        "• Off: nothing; it writes what it hears.\n"
        "• Acoustic check: nothing either; then the Scoring model weighs your audio against "
        "what was heard and against the answer, and writes the answer instead when it is at "
        "least as likely as you set (“accepted by acoustic check”, or “→ by sounds”); it is "
        "then graded as usual. Needs a Whisper model (omnia-infer 1.3 or newer) or the phoneme "
        "model (1.4 or newer) on omnia-infer, by the Scoring method; it may differ from the "
        "speech model.\n"
        "• Light: the card's context (its Context fields: a definition, an example, a question) "
        "with the answer and its word forms hidden as “…”.\n"
        "• Lead-in: an example sentence (its Lead-in fields) cut right before the answer, “The "
        "cat was hiding in the bushes, ready to”; for a sentence answer, the question before "
        "it. With no sentence holding the answer it is heard as Light, and the result says why.\n"
        "• Sound-alikes: a one-word answer among words that sound like it (“bounce, pounds, "
        "pounce, pounced.”), from omnia-infer. Not for a phrase or a sentence.\n"
        "• Full: the expected answer itself. A result that comes back empty or under 15% sure "
        "is heard again without it, and the better one kept.\n"
        "• Prompts and scoring work only with some models. Light, Lead-in, Sound-alikes and Full "
        "need a speech model that reads a prompt: every Whisper model and Distil-Whisper "
        "small.en; "
        "Parakeet, Moonshine and the larger Distil-Whisper models read none. The Acoustic "
        "check needs a Whisper model or the sounds model on omnia-infer to score; no cloud "
        "model can.\n"
        "• A level a card cannot use (no context, an answer of several words) is heard as Off, "
        "and the result says why.",
        "Model nhận dạng giọng nói được cho biết bao nhiêu trước khi nghe câu trả lời của bạn, "
        "từ không gì cả tới chính đáp án; mỗi lần nghe một mức. Một từ nói riêng lẻ không có "
        "ngữ cảnh, nên model đoán thành một từ phổ biến hơn (“pounce” nghe thành “pounds”); "
        "model được cho biết càng nhiều thì càng nghiêng về đáp án, kể cả khi bạn nói sai.\n"
        "• Tắt: không gì cả; model chép đúng những gì nó nghe.\n"
        "• Kiểm tra âm học: cũng không gì cả; sau đó Model chấm điểm so âm thanh của bạn với "
        "những gì nghe được và với đáp án, và ghi đáp án thay vào khi nó có khả năng ít nhất "
        "bằng mức bạn đặt (“được chấp nhận nhờ kiểm tra âm học”, hoặc “→ theo âm”); rồi nó được "
        "chấm như thường. Cần một model Whisper (omnia-infer 1.3 trở lên) hoặc model nghe âm "
        "(1.4 trở lên) trên omnia-infer, theo Cách chấm điểm; nó có thể khác model giọng "
        "nói.\n"
        "• Nhẹ: ngữ cảnh của thẻ (các Field ngữ cảnh: định nghĩa, ví dụ, câu hỏi) với đáp án "
        "và các dạng của nó được che thành “…”.\n"
        "• Câu dẫn: một câu ví dụ (các Field câu dẫn) cắt ngay trước đáp án, “The cat was "
        "hiding in the bushes, ready to”; với đáp án là câu, đó là câu hỏi đứng trước nó. Không "
        "câu nào chứa đáp án thì nó được nghe ở mức Nhẹ, và kết quả nói lý do.\n"
        "• Từ nghe giống: một đáp án một từ đặt giữa các từ nghe giống nó (“bounce, pounds, "
        "pounce, pounced.”), lấy từ omnia-infer. Không dùng cho cụm từ hay câu.\n"
        "• Đầy đủ: chính đáp án. Kết quả trống hoặc chắc chắn dưới 15% được nghe lại không có "
        "gợi ý, và kết quả tốt hơn được giữ.\n"
        "• Lời gợi ý và việc chấm điểm chỉ chạy với một số model. Nhẹ, Câu dẫn, Từ nghe giống và "
        "Đầy đủ cần model giọng nói đọc được lời gợi ý: mọi model Whisper và Distil-Whisper "
        "small.en; "
        "Parakeet, Moonshine và các model Distil-Whisper lớn hơn thì không. Kiểm tra âm học cần "
        "một model Whisper hoặc model nghe âm trên omnia-infer để chấm điểm; không model trên "
        "mây nào làm được.\n"
        "• Mức mà một thẻ không dùng được (không có ngữ cảnh, đáp án nhiều từ) được nghe như "
        "Tắt, và kết quả nói lý do.",
    ),
)
ACCEPT_RATIO = Field(
    0.85,
    per_note_type=True,
    ge=0.1,
    le=1.0,
    step=0.05,
    title=Text(
        "Accept when the answer is at least", "Chấp nhận khi đáp án có khả năng ít nhất"
    ),
    format="percent",
    unit=Text("as likely", "so với nghe được"),
    section=LISTENING,
    requires=_ACOUSTIC,
    description=Text(
        "What it is\n"
        "• How likely the answer must be, next to what was heard, for the Acoustic check to "
        "write the answer instead.\n"
        "What it's for\n"
        "• A word said right but written as a commoner one (“pounce” heard as “Pounds.”) "
        "counts, while a word said wrong does not.\n"
        "Formula\n"
        "• ratio = P(answer)/P(heard) = e^(score(answer) − score(heard)), where score is the "
        "Scoring model's log-probability (Whisper teacher-forced for By words, the per-phoneme "
        "average for By sounds).\n"
        "• The answer replaces the heard text when ratio ≥ this setting: at 85%, the heard word "
        "is kept only if it is more than 1.18× as likely.\n"
        "Example\n"
        "• By words, “pounce” heard as “Pounds.”: e^(−2.623 − (−0.797)) = e^(−1.826) ≈ 16% "
        "< 85% → “Pounds.” kept.\n"
        "• By sounds, the same take: e^(−0.814 − (−2.024)) ≈ 335% ≥ 85% → “pounce”.\n"
        "Details / Watch out\n"
        "• The same rule for both Scoring methods; lower it to accept more near misses, raise "
        "it to accept only what your audio clearly supports.",
        "Nó là gì\n"
        "• Đáp án phải có khả năng tới mức nào, so với những gì nghe được, để Kiểm tra âm học "
        "ghi đáp án thay vào.\n"
        "Dùng để làm gì\n"
        "• Một từ nói đúng nhưng bị chép thành từ phổ biến hơn (“pounce” nghe thành "
        "“Pounds.”) vẫn được tính, còn từ nói sai thì không.\n"
        "Công thức\n"
        "• tỉ lệ = P(đáp án)/P(nghe được) = e^(điểm(đáp án) − điểm(nghe được)), trong đó điểm "
        "là log xác suất của Model chấm điểm (Whisper teacher-forced khi Theo từ, trung bình "
        "theo âm khi Theo âm).\n"
        "• Đáp án thay cho những gì nghe được khi tỉ lệ ≥ mức này: ở 85%, từ nghe được chỉ được "
        "giữ khi nó có khả năng cao hơn 1,18 lần.\n"
        "Ví dụ\n"
        "• Theo từ, “pounce” nghe thành “Pounds.”: e^(−2,623 − (−0,797)) = e^(−1,826) ≈ 16% "
        "< 85% → giữ “Pounds.”.\n"
        "• Theo âm, cùng lần nói đó: e^(−0,814 − (−2,024)) ≈ 335% ≥ 85% → “pounce”.\n"
        "Chi tiết / Lưu ý\n"
        "• Cùng một quy tắc cho cả hai Cách chấm điểm; giảm xuống để chấp nhận nhiều trường "
        "hợp gần đúng hơn, tăng lên để chỉ chấp nhận những gì âm thanh của bạn ủng hộ rõ.",
    ),
)
SCORING_METHOD = Field(
    BY_WORDS,
    per_note_type=True,
    title=Text("Scoring method", "Cách chấm điểm"),
    choices=SCORING_METHODS,
    choice_labels=SCORING_METHOD_LABELS,
    section=LISTENING,
    requires=_ACOUSTIC,
    guide=f"voice-answer/README.md#{WHICH_MODELS_ANCHOR}",
    guide_label=WHICH_MODELS,
    description=Text(
        "What it is\n"
        "• How the Scoring model weighs your audio for the Acoustic check and the "
        "Pronunciation check's Fit to the answer; the Scoring model just below lists that "
        "method's models.\n"
        "What it's for\n"
        "• By words (the default): a speech model that scores, Whisper on omnia-infer (1.3 or "
        "newer). It weighs words, so it shares Whisper's guesses: a rare word said alone may "
        "still score low.\n"
        "• By sounds: a phoneme model, wav2vec2 on omnia-infer (1.4 or newer). It weighs only "
        "the sounds of each answer and says which sounds it heard.\n"
        "Example\n"
        "• A learner's “pounce” that every Whisper model wrote as “Pounds” fits “pounce” 3.4 "
        "times as well as “pounds” by its sounds.\n"
        "Details / Watch out\n"
        "• Both methods use the same rule, “Accept when the answer is at least”; the Acoustic "
        "check fixes what was written and the graders then grade it as usual.",
        "Nó là gì\n"
        "• Model chấm điểm so âm thanh của bạn theo cách nào, cho Kiểm tra âm học và phần Khớp "
        "với đáp án của Kiểm tra phát âm; Model chấm điểm ngay dưới liệt kê các model của cách "
        "đó.\n"
        "Dùng để làm gì\n"
        "• Theo từ (mặc định): một model giọng nói chấm điểm được, Whisper trên omnia-infer (1.3 "
        "trở lên). Nó so theo từ, nên mang cả cách đoán của Whisper: một từ hiếm nói riêng lẻ "
        "vẫn có thể bị chấm thấp.\n"
        "• Theo âm: một model nghe âm, wav2vec2 trên omnia-infer (1.4 trở lên). Nó chỉ so các "
        "âm của từng đáp án và cho biết nó nghe được những âm nào.\n"
        "Ví dụ\n"
        "• Một lần nói “pounce” mà mọi model Whisper đều chép thành “Pounds” khớp với “pounce” "
        "gấp 3,4 lần so với “pounds” theo các âm.\n"
        "Chi tiết / Lưu ý\n"
        "• Cả hai cách dùng cùng một quy tắc, “Chấp nhận khi đáp án có khả năng ít nhất”; Kiểm "
        "tra âm học sửa lại những gì được chép rồi các bộ chấm chấm nó như thường.",
    ),
)
SCORING_MODEL = Field(
    "",
    title=Text("Scoring model", "Model chấm điểm"),
    renders_as="model_source",
    model_kind="score",
    provider_key="scoring_provider",
    mode_key="scoring_mode",
    section=LISTENING,
    requires=_BY_WORDS,
    description=Text(
        "The speech model that weighs your audio by words: one of your endpoints and one of its "
        "models that can score, which only omnia-infer's Whisper models can (1.3 or newer). It "
        "may differ from the speech model, for example a cloud model transcribes and Whisper on "
        "this computer scores. Used by every note type that does not pick its own (Note types / "
        "cards).",
        "Model giọng nói so âm thanh của bạn theo từ: một endpoint của bạn và một model chấm "
        "điểm được của nó, chỉ các model Whisper của omnia-infer làm được (1.3 trở lên). Nó có "
        "thể khác model giọng nói, ví dụ một model trên mây chép lời còn Whisper trên máy này "
        "chấm điểm. Dùng cho mọi note type không tự chọn model riêng (Note type / thẻ).",
    ),
)
SOUNDS_SCORING_MODEL = Field(
    "",
    title=Text("Scoring model", "Model chấm điểm"),
    renders_as="model_source",
    model_kind="phonemes",
    provider_key="sounds_scoring_provider",
    mode_key="sounds_scoring_mode",
    section=LISTENING,
    requires=_BY_SOUNDS,
    description=Text(
        "The phoneme model that weighs your audio by sounds: wav2vec2-phonemes-large on one of "
        "your omnia-infer endpoints (1.4 or newer). It hears sounds, not words, so it never "
        "guesses a commoner word. Used by every note type that does not pick its own (Note "
        "types / cards).",
        "Model nghe âm so âm thanh của bạn theo âm: wav2vec2-phonemes-large trên một endpoint "
        "omnia-infer của bạn (1.4 trở lên). Nó nghe âm chứ không nghe từ, nên không bao giờ đoán "
        "thành một từ phổ biến hơn. Dùng cho mọi note type không tự chọn model riêng (Note type / "
        "thẻ).",
    ),
)
#: The other halves of the phoneme model choice above.
SOUNDS_SCORING_PROVIDER = Field("")
SOUNDS_SCORING_MODE = Field("")
#: The other halves of the model choice above (its endpoint, and where it runs it).
SCORING_PROVIDER = Field("")
SCORING_MODE = Field("")
#: This note type's or card's own speech model, in place of Voice Answer's Speech model row.
OWN_SPEECH_MODEL = Field(
    "",
    per_note_type=True,
    scoped_only=True,
    stands_in_for="ai_presets.stt",
    title=Text("Speech model", "Model giọng nói"),
    renders_as="model_source",
    model_kind="stt",
    provider_key="own_speech_provider",
    mode_key="own_speech_mode",
    offers_default=True,
    section=LISTENING,
    description=Text(
        "The model that turns answers on this note type (or card) into text. "
        "“Same as every note type” uses Voice Answer's Speech model.\n"
        "• Pick a small, fast model for easy cards and a bigger one for hard ones.\n"
        "• A model other than the one every note type uses may make omnia-infer swap models "
        "between cards of different note types (a few seconds each time, when it keeps one "
        "model loaded).",
        "Model chuyển câu trả lời ở note type (hoặc thẻ) này thành chữ. “Như mọi note type” "
        "dùng Model giọng nói của Voice Answer.\n"
        "• Chọn model nhỏ, nhanh cho thẻ dễ và model lớn hơn cho thẻ khó.\n"
        "• Một model khác với model mọi note type dùng có thể khiến omnia-infer đổi model giữa "
        "các thẻ của những note type khác nhau (vài giây mỗi lần, khi nó chỉ giữ một model).",
    ),
)
OWN_SPEECH_PROVIDER = Field("", per_note_type=True, scoped_only=True)
OWN_SPEECH_MODE = Field("", per_note_type=True, scoped_only=True)
#: This note type's or card's own Scoring model, in place of the Scoring model row above.
OWN_SCORING_MODEL = Field(
    "",
    per_note_type=True,
    scoped_only=True,
    stands_in_for="scoring_model",
    title=Text("Scoring model", "Model chấm điểm"),
    renders_as="model_source",
    model_kind="score",
    provider_key="own_scoring_provider",
    mode_key="own_scoring_mode",
    offers_default=True,
    section=LISTENING,
    requires=_BY_WORDS,
    description=Text(
        "The speech model the Acoustic check and Fit to the answer weigh your audio with, by "
        "words, on this note type (or card). “Same as every note type” uses Voice Answer's Scoring model.\n"
        "• A model other than the one every note type uses may make omnia-infer swap models "
        "between cards of different note types (a few seconds each time, when it keeps one "
        "model loaded).",
        "Model giọng nói mà Kiểm tra âm học và Khớp với đáp án dùng để so âm thanh của bạn, theo "
        "từ, ở note type (hoặc thẻ) này. “Như mọi note type” dùng Model chấm điểm của Voice Answer.\n"
        "• Một model khác với model mọi note type dùng có thể khiến omnia-infer đổi model giữa "
        "các thẻ của những note type khác nhau (vài giây mỗi lần, khi nó chỉ giữ một model).",
    ),
)
OWN_SCORING_PROVIDER = Field("", per_note_type=True, scoped_only=True)
OWN_SCORING_MODE = Field("", per_note_type=True, scoped_only=True)
#: This note type's or card's own phoneme model, in place of the By sounds Scoring model row.
OWN_SOUNDS_SCORING_MODEL = Field(
    "",
    per_note_type=True,
    scoped_only=True,
    stands_in_for="sounds_scoring_model",
    title=Text("Scoring model", "Model chấm điểm"),
    renders_as="model_source",
    model_kind="phonemes",
    provider_key="own_sounds_scoring_provider",
    mode_key="own_sounds_scoring_mode",
    offers_default=True,
    section=LISTENING,
    requires=_BY_SOUNDS,
    description=Text(
        "The phoneme model the Acoustic check and Fit to the answer weigh your audio with, by "
        "sounds, on this note type (or card). “Same as every note type” uses "
        "Voice Answer's.",
        "Model nghe âm mà Kiểm tra âm học và Khớp với đáp án dùng để so âm thanh của bạn, theo "
        "âm, ở note type (hoặc thẻ) này. “Như mọi note type” dùng model của "
        "Voice Answer.",
    ),
)
OWN_SOUNDS_SCORING_PROVIDER = Field("", per_note_type=True, scoped_only=True)
OWN_SOUNDS_SCORING_MODE = Field("", per_note_type=True, scoped_only=True)
CONTEXT_FIELDS = Field(
    "",
    per_note_type=True,
    scoped_only=True,
    title=Text("Context fields", "Field ngữ cảnh"),
    renders_as="note_fields",
    blank_label=Text(
        "Definition, Meaning, Example (by name)",
        "Definition, Meaning, Example (theo tên)",
    ),
    section=LISTENING,
    requires=_LIGHT,
    description=Text(
        "The fields of this note type whose text, joined in order, is the Light hint, with the "
        "answer and its key phrases hidden as “…”. Chosen per note type or card under Note "
        "types / cards.\n"
        "• Pick fields in the language you answer in: on an English vocabulary deck the English "
        "Definition, not a Vietnamese meaning.\n"
        "• By name: the fields named like Definition, then Meaning, then Example.\n"
        "• Example: Prompt on an interview deck hints with the interviewer's question.",
        "Các field của note type này mà nội dung, nối theo thứ tự, là lời gợi ý Nhẹ, với đáp án "
        "và các cụm từ khóa được che thành “…”. Chọn cho từng note type hoặc thẻ ở Note type / "
        "thẻ.\n"
        "• Hãy chọn field bằng ngôn ngữ bạn trả lời: ở deck từ vựng tiếng Anh là Definition "
        "tiếng Anh, không phải nghĩa tiếng Việt.\n"
        "• Theo tên: các field có tên như Definition, rồi Meaning, rồi Example.\n"
        "• Ví dụ: Prompt ở deck phỏng vấn gợi ý bằng câu hỏi của người phỏng vấn.",
    ),
)
LEAD_IN_FIELDS = Field(
    "",
    per_note_type=True,
    scoped_only=True,
    title=Text("Lead-in fields", "Field câu dẫn"),
    renders_as="note_fields",
    blank_label=Text(
        "Example, Sentence, Context (by name)",
        "Example, Sentence, Context (theo tên)",
    ),
    section=LISTENING,
    requires=_LEAD_IN,
    description=Text(
        "The fields of this note type tried in order for the Lead-in hint: the first with a "
        "sentence that holds the answer is cut right before it. Chosen per note type or card "
        "under Note types / cards.\n"
        "• Example: “The cat was hiding in the bushes, ready to pounce.” hints “pounce” with "
        "“The cat was hiding in the bushes, ready to”.\n"
        "• By name: the fields named Example, Example 1, Example 2, Sentence or Context; for a "
        "sentence answer, Prompt or Question, whose question is the hint whole.\n"
        "• No sentence holds the answer: the card is heard as Light.",
        "Các field của note type này được thử theo thứ tự cho lời gợi ý Câu dẫn: field đầu tiên "
        "có câu chứa đáp án được cắt ngay trước đáp án. Chọn cho từng note type hoặc thẻ ở Note "
        "type / thẻ.\n"
        "• Ví dụ: “The cat was hiding in the bushes, ready to pounce.” gợi ý “pounce” bằng “The "
        "cat was hiding in the bushes, ready to”.\n"
        "• Theo tên: các field tên Example, Example 1, Example 2, Sentence hoặc Context; với đáp "
        "án là câu, Prompt hoặc Question, câu hỏi trong đó là lời gợi ý nguyên vẹn.\n"
        "• Không câu nào chứa đáp án: thẻ được nghe ở mức Nhẹ.",
    ),
)
NEIGHBOURS = Field(
    3,
    per_note_type=True,
    ge=1,
    le=8,
    title=Text("Neighbours", "Số từ lân cận"),
    section=LISTENING,
    requires=_SOUND_ALIKES,
    description=Text(
        "How many words that sound like the answer it is put among. Example: 3 gives “bounce, "
        "pounds, pounce, pounced.”.",
        "Đáp án được đặt giữa bao nhiêu từ nghe giống nó. Ví dụ: 3 cho “bounce, pounds, pounce, "
        "pounced.”.",
    ),
)
