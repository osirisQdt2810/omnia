# AnkiVocabulary

## Manifest

```json manifest
{
  "manifest_version": 1,
  "id": "ankivocabulary",
  "title": "AnkiVocabulary",
  "intro": {
    "en": "English words, three cards each. Hear the word, type it from its meaning, then recall its word web.",
    "vi": "Từ vựng tiếng Anh, mỗi từ ba thẻ. Nghe từ, gõ lại theo nghĩa, rồi nhớ các từ liên quan."
  },
  "summary": "An English vocabulary note type with three cards per word: word2mean (listen and understand), mean2word (type the word) and wordweb (synonym, antonym, word family). Smart Notes fills every field from the word alone: definition, examples, Vietnamese meaning, cloze, audio and pictures.",
  "summaries": {
    "vi": "Note type học từ vựng tiếng Anh với ba thẻ cho mỗi từ: word2mean (nghe và hiểu), mean2word (gõ lại từ) và wordweb (từ đồng nghĩa, trái nghĩa, họ từ). Smart Notes điền mọi field chỉ từ chính từ đó: định nghĩa, ví dụ, nghĩa tiếng Việt, cloze, âm thanh và hình ảnh."
  },
  "version": "1.17.1",
  "field_renames": [
    {
      "from": "Synonyms (explained)",
      "to": "Synonyms"
    },
    {
      "from": "Antonyms (explained)",
      "to": "Antonyms"
    }
  ],
  "field_removals": [
    {
      "field": "Meaning (vi, formatted)",
      "into": "Meaning (vi)"
    },
    {
      "field": "Meaning (vi, primary)"
    },
    {
      "field": "Meaning (vi, detailed)"
    },
    {
      "field": "Relation (synonym)"
    },
    {
      "field": "Relation (synonym, vi)"
    },
    {
      "field": "Relation (antonym)"
    },
    {
      "field": "Relation (antonym, vi)"
    },
    {
      "field": "Word (audio filename)",
      "into": "Word (audio)",
      "carry": "html5_audio"
    },
    {
      "field": "Word (pattern audio filename)",
      "into": "Word (pattern audio)",
      "carry": "html5_audio"
    },
    {
      "field": "Definition (audio filename)",
      "into": "Definition (audio)",
      "carry": "html5_audio"
    },
    {
      "field": "Definition (cloze audio filename)",
      "into": "Definition (cloze audio)",
      "carry": "html5_audio"
    },
    {
      "field": "Meaning (vi, audio filename)",
      "into": "Meaning (vi, audio)",
      "carry": "html5_audio"
    },
    {
      "field": "Example 1 (audio filename)",
      "into": "Example 1 (audio)",
      "carry": "html5_audio"
    },
    {
      "field": "Example 1 (cloze audio filename)",
      "into": "Example 1 (cloze audio)",
      "carry": "html5_audio"
    },
    {
      "field": "Example 2 (audio filename)",
      "into": "Example 2 (audio)",
      "carry": "html5_audio"
    },
    {
      "field": "Relation (synonym audio filename)",
      "into": "Relation (synonym audio)",
      "carry": "html5_audio"
    },
    {
      "field": "Relation (antonym audio filename)",
      "into": "Relation (antonym audio)",
      "carry": "html5_audio"
    },
    {
      "field": "Relation (family audio filename)",
      "into": "Relation (family audio)",
      "carry": "html5_audio"
    }
  ],
  "quick_asks": [
    {
      "id": "compare_synonyms",
      "name": {
        "en": "Compare synonyms",
        "vi": "So sánh từ đồng nghĩa"
      },
      "text": "Compare “{{Word}}” ({{Definition}}) with its synonyms: {{Synonyms}}. If no synonyms are listed, take the three closest ones you know. Start with one sentence on what they all share. Then, for “{{Word}}” and each synonym, give a bullet with: its nuance in a few words (how strong, how formal, the feeling it carries); when a native speaker picks it and not the others, with the words it often goes with; and one short, natural example sentence. End with one line that helps me remember the difference, and say which pairs can replace each other in most sentences. Keep it short: a list, not an essay."
    },
    {
      "id": "compare_antonyms",
      "name": {
        "en": "Compare antonyms",
        "vi": "So sánh từ trái nghĩa"
      },
      "text": "Compare “{{Word}}” ({{Definition}}) with its antonyms: {{Antonyms}}. If no antonyms are listed, take the two or three clearest ones you know. For each antonym, give a bullet with: in what way it is the opposite (a full opposite, or only of one sense or degree) and its nuance; when a native speaker picks it and not the others; and one short, natural example that sets it against “{{Word}}”. End with one line that helps me remember them. Keep it short: a list, not an essay."
    },
    {
      "id": "natives_use",
      "name": {
        "en": "When natives use it",
        "vi": "Người bản xứ dùng khi nào"
      },
      "text": "When does a native English speaker really say “{{Word}}” ({{Definition}})? Tell me, in short bullets: how common and how formal it is, in speech and in writing; two or three typical situations; the words it most often goes with; one mistake learners make with it; and what people say instead in casual talk, if that is something else. Give two natural example sentences, one spoken and one written. Keep it short."
    },
    {
      "id": "quiz_me",
      "name": {
        "en": "Quiz me",
        "vi": "Đố tôi"
      },
      "text": "Quiz me on using “{{Word}}” ({{Definition}}). Ask one short question about how it is used, for example which of two sentences sounds natural, or which of “{{Word}}” and a similar word fits a gap. Synonyms you can use: {{Synonyms}}. Ask only that one question and do not give its solution. When I reply, tell me whether I am right and why in two sentences, then ask the next one, a little harder.",
      "remember": false
    }
  ],
  "changes": [
    {
      "version": "1.17.1",
      "en": [
        "Fixed: in the word family table, a word whose sound has only plain letters (creek, /krik/) showed that sound in place of its meaning."
      ],
      "vi": [
        "Đã sửa: trong bảng họ từ, một từ có phiên âm chỉ gồm chữ thường (creek, /krik/) hiện phiên âm đó thay cho nghĩa."
      ]
    },
    {
      "version": "1.17.0",
      "en": [
        "New phrases are written with “someone” and “something” in full instead of So and Sth, so they read and sound right.",
        "Phrases already on your notes stay as they are; generate the field again to have them in full."
      ],
      "vi": [
        "Cụm từ mới được viết đầy đủ “someone”, “something” thay cho So, Sth, nên đọc và nghe đều đúng.",
        "Cụm từ đã có trên note vẫn giữ nguyên; tạo lại ô đó nếu bạn muốn viết đầy đủ."
      ]
    },
    {
      "version": "1.16.0",
      "en": [
        "Clicking a synonym, antonym, word family or phrase box no longer changes the note. With the “Edit Field During Review” add-on, a click could save the drawn table in place of your list: the speakers went and Voice Answer read the row as one long word.",
        "The box now shows your own list while you edit it, and saves only what you changed."
      ],
      "vi": [
        "Bấm vào ô từ đồng nghĩa, trái nghĩa, họ từ hay cụm từ không còn làm đổi note. Khi dùng add-on “Edit Field During Review”, một cú bấm có thể lưu cái bảng đang vẽ thay cho danh sách của bạn: mất loa, và Trả lời bằng giọng nói đọc cả dòng thành một từ dài.",
        "Giờ ô hiện đúng danh sách của bạn khi sửa, và chỉ lưu phần bạn đã đổi."
      ]
    },
    {
      "version": "1.15.0",
      "en": [
        "Four quick asks for the Assistant's new panel: press 💬 while reviewing to compare synonyms, compare antonyms, see when natives use the word, or be quizzed on it.",
        "They are yours to edit or delete in the Assistant, under Quick asks; an update never brings one back."
      ],
      "vi": [
        "Bốn câu hỏi nhanh cho bảng mới của Trợ lý: nhấn 💬 khi đang ôn để so sánh từ đồng nghĩa, so sánh từ trái nghĩa, xem người bản xứ dùng từ đó khi nào, hoặc để Trợ lý đố bạn.",
        "Bạn sửa hay xóa chúng tùy ý trong Trợ lý, mục Câu hỏi nhanh; bản cập nhật không thêm lại câu đã xóa."
      ]
    },
    {
      "version": "1.14.1",
      "en": [
        "What hides together with a field in Voice Answer's Hide (the ≈ line with Synonyms, the ≠ line with Antonyms) is now set inside that field, under Answer part."
      ],
      "vi": [
        "Thứ ẩn cùng một field trong mục Ẩn của Voice Answer (dòng ≈ với Synonyms, dòng ≠ với Antonyms) giờ được đặt ngay trong field đó, dưới Phần đáp án."
      ]
    },
    {
      "version": "1.14.0",
      "en": [
        "Each word in Synonyms, Antonyms, Word (family) and Phrasal Verb has a small speaker on the backs: tap it to hear the word. Omnia makes a sound that does not exist yet and keeps it.",
        "A word has one sound file for all of Omnia, _omnia_tts_<word>.mp3, so the same word is not made twice.",
        "Voice Answer's Hide also covers the ≈ / ≠ line, and can cover any field you list."
      ],
      "vi": [
        "Ở mặt sau, mỗi từ trong Synonyms, Antonyms, Word (family) và Phrasal Verb có một loa nhỏ: bấm để nghe từ đó. Âm thanh nào chưa có, Omnia tạo ra và giữ lại.",
        "Mỗi từ chỉ có một file âm thanh cho cả Omnia, _omnia_tts_<từ>.mp3, nên cùng một từ không bị tạo hai lần.",
        "Ẩn của Voice Answer giờ ẩn cả dòng ≈ / ≠, và ẩn được mọi field bạn liệt kê."
      ]
    },
    {
      "version": "1.13.1",
      "en": [
        "On the backs, the Synonyms and Antonyms boxes can be hidden until you move on: tick Voice Answer's Hide, beside Fields whose items move on, and each box becomes a Show button for the seconds you set there, or until you say a right item."
      ],
      "vi": [
        "Ở mặt sau, ô Synonyms và Antonyms có thể được ẩn cho tới khi bạn qua thẻ: tick Ẩn của Voice Answer, cạnh Field có mục để qua thẻ, và mỗi ô thành một nút Hiện trong số giây bạn đặt ở đó, hoặc cho tới khi bạn nói đúng một mục."
      ]
    },
    {
      "version": "1.13.0",
      "en": [
        "mean2word's question shows the Vietnamese meaning again, below the definition, and reads it after the definition."
      ],
      "vi": [
        "Câu hỏi của mean2word hiện lại nghĩa tiếng Việt, ngay dưới định nghĩa, và đọc nó sau định nghĩa."
      ]
    },
    {
      "version": "1.12.1",
      "en": [
        "Internal rename; nothing to do."
      ],
      "vi": [
        "Đổi tên nội bộ; bạn không cần làm gì."
      ]
    },
    {
      "version": "1.12.0",
      "en": [
        "With Voice Answer on, word2mean's back listens once its audio ends: say “done”, or any of the card's synonyms or antonyms, to go to the next card. Its front records only when you press 🎤."
      ],
      "vi": [
        "Khi bật Voice Answer, mặt sau của word2mean lắng nghe khi audio phát xong: nói “done”, hoặc bất kỳ từ đồng nghĩa hay trái nghĩa nào của thẻ, để qua thẻ tiếp theo. Mặt trước chỉ ghi âm khi bạn nhấn 🎤."
      ]
    },
    {
      "version": "1.11.0",
      "en": [
        "Memory Stages' swaps are written out as groups: mean2word's front shows Example 1 in place of the Definition with its audio and cloze fields linked, and word2mean's back plays an example in place of the definition; edit them under Memory Stages › Swaps (→ one way, ↔ both ways, + to link a pair)."
      ],
      "vi": [
        "Các cặp đổi của Memory Stages được ghi thành nhóm: mặt trước mean2word hiện Example 1 thay cho Definition, kèm các field audio và cloze được liên kết, còn mặt sau word2mean phát một ví dụ thay cho định nghĩa; chỉnh chúng ở Memory Stages › Đổi (→ một chiều, ↔ hai chiều, + để liên kết một cặp)."
      ]
    },
    {
      "version": "1.10.1",
      "en": [
        "The answer box after typing or speaking is smaller: what you gave → the word on one line, so the card's word family and phrasal verbs show without scrolling."
      ],
      "vi": [
        "Ô so đáp án sau khi gõ hoặc nói nhỏ lại: điều bạn đưa ra → từ đúng trên một dòng, nên word family và cụm động từ của thẻ hiện ra mà không phải cuộn."
      ]
    },
    {
      "version": "1.10.0",
      "en": [
        "wordweb's front now plays the definition instead of the word (the Audio button still plays the word).",
        "With Omnia's new Wordweb by voice on (and Voice Answer), the wordweb card asks its blanks aloud — “Synonym, starts with S”, “Opposite, starts with O”, then the word family's sentence with a beep at the gap — and you say each word; the card is graded from what you said.",
        "A new field, Relation (family cloze audio), holds that sentence with the beep: run Smart Notes' Generate on it once to fill it for every note."
      ],
      "vi": [
        "Mặt trước của wordweb giờ phát định nghĩa thay cho từ (nút Audio vẫn phát từ).",
        "Khi bật tính năng mới Wordweb by voice của Omnia (cùng Voice Answer), thẻ wordweb hỏi từng chỗ trống thành tiếng — “Synonym, starts with S”, “Opposite, starts with O”, rồi câu word family với tiếng bíp ở chỗ trống — và bạn nói từng từ; thẻ được chấm theo những gì bạn nói.",
        "Field mới Relation (family cloze audio) chứa câu có tiếng bíp đó: chạy Generate của Smart Notes trên field này một lần để điền cho mọi note."
      ]
    },
    {
      "version": "1.9.0",
      "en": [
        "mean2word's question no longer shows or reads the Vietnamese meaning: you recall the word from the definition alone. The meaning still shows on the answer side."
      ],
      "vi": [
        "Câu hỏi của mean2word không còn hiện hay đọc nghĩa tiếng Việt: bạn nhớ lại từ chỉ từ định nghĩa. Nghĩa vẫn hiện ở mặt đáp án."
      ]
    },
    {
      "version": "1.8.6",
      "en": [
        "The sound (IPA) under each synonym, antonym, word family and phrasal verb word is a little larger and a shade heavier, and brighter in night mode, so it reads well on a dim screen; it stays smaller and lighter than the word itself."
      ],
      "vi": [
        "Phiên âm (IPA) dưới mỗi từ đồng nghĩa, trái nghĩa, word family và phrasal verb lớn hơn và đậm hơn một chút, sáng hơn ở chế độ tối, nên dễ đọc khi màn hình để tối; vẫn nhỏ và nhạt hơn chính từ đó."
      ]
    },
    {
      "version": "1.8.5",
      "en": [
        "On word2mean's back, ≈ and ≠ now switch on and off separately: the autoplay reads the synonym only while ≈ is on and the antonym only while ≠ is on. Both start as your ≈≠ switch was."
      ],
      "vi": [
        "Ở mặt sau word2mean, ≈ và ≠ giờ bật và tắt riêng: tự phát chỉ đọc từ đồng nghĩa khi ≈ bật và từ trái nghĩa khi ≠ bật. Cả hai bắt đầu như công tắc ≈≠ trước đây của bạn."
      ]
    },
    {
      "version": "1.8.4",
      "en": [
        "The ≈ / ≠ chip repeats its closest word a little more: a word's chance now drops by 2.5 % (was 5 %) for each earlier time it was shown."
      ],
      "vi": [
        "Chip ≈ / ≠ lặp lại từ gần nghĩa nhất nhiều hơn một chút: mỗi lần một từ đã được hiện, khả năng của nó chỉ giảm 2,5 % (trước là 5 %)."
      ]
    },
    {
      "version": "1.8.3",
      "en": [
        "All of a card's timing and chip settings now sit in one Settings block at the top of its script; a half-second pause now separates the word from its definition or example.",
        "On word2mean's back, Definition, E.g1 and E.g2 are switches like Pattern: one switched off is skipped by the autoplay, even when Memory Stages picks that example; switching one on plays it once.",
        "A small ⓘ after a ≈ / ≠ word's Vietnamese lists every word of the list with its chance this review and how often it was shown."
      ],
      "vi": [
        "Mọi cài đặt thời gian và chip của một thẻ giờ nằm chung trong một khối Settings ở đầu script của thẻ; một khoảng nghỉ nửa giây giờ tách từ với định nghĩa hoặc ví dụ của nó.",
        "Ở mặt sau word2mean, Definition, E.g1 và E.g2 là công tắc như Pattern: cái nào tắt sẽ bị tự phát bỏ qua, kể cả khi Memory Stages chọn ví dụ đó; bật một công tắc sẽ phát nó một lần.",
        "Một nút ⓘ nhỏ sau nghĩa tiếng Việt của từ ≈ / ≠ liệt kê mọi từ trong danh sách cùng khả năng được chọn ở lần ôn này và số lần nó đã hiện."
      ]
    },
    {
      "version": "1.8.2",
      "en": [
        "The ≈ / ≠ chip now sticks closer to the list's order: each word down the list is half as likely as the one above it (was two thirds), so the closest synonym or antonym shows about half the time."
      ],
      "vi": [
        "Chip ≈ / ≠ giờ bám thứ tự danh sách hơn: mỗi từ phía dưới chỉ có khả năng bằng một nửa từ ngay trên nó (trước là hai phần ba), nên từ gần nghĩa nhất hiện khoảng một nửa số lần."
      ]
    },
    {
      "version": "1.8.1",
      "en": [
        "Pictures show the word again: Smart Notes first asks the text model to write a short description of the scene, then the image model draws that description."
      ],
      "vi": [
        "Hình ảnh lại đúng với từ: Smart Notes nhờ model văn bản viết một mô tả ngắn về cảnh trước, rồi model hình ảnh vẽ theo mô tả đó."
      ]
    },
    {
      "version": "1.8.0",
      "en": [
        "Back up your collection first: this update changes the note type, and the next sync asks for a full sync (choose Upload).",
        "Each audio field now holds a small player instead of a [sound:] tag, and its separate “audio filename” copy is gone (11 fewer fields). Your sound is kept: Update turns every note's audio into the new player first.",
        "The cards play their own sound in every Anki app (desktop, AnkiDroid, AnkiMobile, AnkiWeb), with or without Omnia; ▶ buttons play each clip, and R plays the side again.",
        "If an app blocks sound until you tap, the first ▶ is marked and your first tap plays the side. With Bluetooth headphones, a short silence plays first after a pause so the first word is not cut off."
      ],
      "vi": [
        "Hãy sao lưu collection trước: bản cập nhật này đổi note type, và lần sync sau sẽ hỏi full sync (chọn Upload).",
        "Mỗi field audio giờ chứa một trình phát nhỏ thay cho thẻ [sound:], và bản sao “audio filename” riêng bị bỏ (bớt 11 field). Âm thanh của bạn được giữ: Update đổi audio của mọi note sang trình phát mới trước.",
        "Thẻ tự phát âm thanh trên mọi ứng dụng Anki (máy tính, AnkiDroid, AnkiMobile, AnkiWeb), có hay không có Omnia; nút ▶ phát từng đoạn, và phím R phát lại mặt thẻ.",
        "Nếu ứng dụng chặn âm thanh cho tới khi bạn chạm, nút ▶ đầu tiên được đánh dấu và lần chạm đầu sẽ phát mặt thẻ. Với tai nghe Bluetooth, một đoạn im lặng ngắn phát trước sau khi nghỉ để từ đầu tiên không bị mất."
      ]
    },
    {
      "version": "1.7.2",
      "en": [
        "Synonyms now sit on the left, facing the antonyms on the right; the word family moved below the first example.",
        "A word shown often comes up a little less, so the others get their turn.",
        "The synonyms box is light blue, a matched pair with the light-red antonyms box, in day and night mode."
      ],
      "vi": [
        "Synonyms giờ nằm bên trái, đối diện antonyms bên phải; word family chuyển xuống dưới ví dụ đầu tiên.",
        "Từ đã hiện nhiều lần sẽ ít xuất hiện hơn một chút, để các từ khác có lượt.",
        "Ô synonyms có nền xanh nhạt, thành cặp với ô antonyms nền đỏ nhạt, ở cả chế độ sáng và tối."
      ]
    },
    {
      "version": "1.7.1",
      "en": [
        "The ≈ / ≠ word changes from review to review; closer words come up more often (the closest about 4 in 10 reviews, the others less and less). A new card shows the closest one.",
        "Synonyms and antonyms are written in a new, clearer style when Smart Notes makes them.",
        "On the backs of word2mean and mean2word, the word family is a table at the top left (part of speech, the word with its sound, the Vietnamese), Phrasal Verb is a table, and the Note box moves to the bottom right, below Phrasal Verb. New word families also get each word's sound."
      ],
      "vi": [
        "Từ ≈ / ≠ thay đổi qua mỗi lần ôn; từ càng gần nghĩa càng hay xuất hiện (từ gần nhất khoảng 4/10 số lần, các từ sau ít dần). Thẻ mới hiện từ gần nhất.",
        "Synonyms và antonyms được viết theo kiểu mới, rõ ràng hơn khi Smart Notes tạo chúng.",
        "Ở mặt sau word2mean và mean2word, word family là bảng ở góc trên bên trái (từ loại, từ kèm phát âm, nghĩa tiếng Việt), Phrasal Verb là bảng, và ô Note chuyển xuống góc dưới bên phải, dưới Phrasal Verb. Word family mới tạo có thêm phát âm của từng từ."
      ]
    },
    {
      "version": "1.7.0",
      "en": [
        "Back up your collection first: this update changes the note type, and the next sync asks for a full sync (choose Upload).",
        "Synonyms and Antonyms are one field each now: the explained list (word, sound, Vietnamese meaning, how it differs) becomes Synonyms / Antonyms, and the short plain lists are removed. A note whose explained list was empty keeps its plain list.",
        "Each list holds 3 to 5 words, closest first; fewer only when no more truly fit, and nothing at all when none does (never 'No antonyms found').",
        "Fewer fields: Meaning (vi, formatted) merges into Meaning (vi) (the card marks the main meaning itself; a meaning you styled is kept), and Meaning (vi, primary), Meaning (vi, detailed), Relation (synonym), Relation (synonym, vi), Relation (antonym) and Relation (antonym, vi) are removed: the cards read the synonym and antonym straight from the lists. A new Etymology field shows on the back only when it is filled."
      ],
      "vi": [
        "Hãy sao lưu collection trước: bản cập nhật này đổi note type, và lần sync sau sẽ hỏi full sync (chọn Upload).",
        "Synonyms và Antonyms giờ mỗi loại chỉ còn một field: danh sách explained (từ, phát âm, nghĩa tiếng Việt, khác biệt) trở thành Synonyms / Antonyms, và danh sách ngắn bị bỏ. Note nào có danh sách explained rỗng thì giữ danh sách ngắn.",
        "Mỗi danh sách có 3 đến 5 từ, gần nghĩa nhất trước; ít hơn chỉ khi thật sự không còn từ phù hợp, và để trống khi không có từ nào (không bao giờ ghi 'No antonyms found').",
        "Ít field hơn: Meaning (vi, formatted) gộp vào Meaning (vi) (thẻ tự đánh dấu nghĩa chính; nghĩa bạn đã định dạng được giữ lại), và bỏ Meaning (vi, primary), Meaning (vi, detailed), Relation (synonym), Relation (synonym, vi), Relation (antonym), Relation (antonym, vi): thẻ đọc synonym và antonym thẳng từ danh sách. Field mới Etymology chỉ hiện ở mặt sau khi có nội dung."
      ]
    },
    {
      "version": "1.6.1",
      "en": [
        "Synonyms and Antonyms are asked for more strictly: the same part of speech, only the sense of the definition, true synonyms and true opposites only, and nothing at all when a word has no real antonym.",
        "Every new list is cleaned by itself, at no AI cost: the word itself and its forms are dropped, a word listed twice counts once, and an antonym that is also a synonym is removed.",
        "The ≈ and ≠ words now always come from the lists as they stand after a run, even when making a list again failed or gave the same list.",
        "To make the lists you already have again: Browser → select the notes → ✨ Omnia · Generate Smart Fields… → tick Synonyms, Antonyms and their explained rows, and choose an overwrite; each is an AI request."
      ],
      "vi": [
        "Synonyms và Antonyms được yêu cầu chặt hơn: cùng từ loại, chỉ đúng nghĩa trong định nghĩa, chỉ từ đồng nghĩa thật và trái nghĩa thật, và để trống khi từ không có từ trái nghĩa thật.",
        "Mỗi danh sách mới tự được làm sạch, không tốn AI: bỏ chính từ đó và các dạng của nó, từ lặp chỉ tính một lần, và bỏ từ trái nghĩa trùng với từ đồng nghĩa.",
        "Từ ≈ và ≠ giờ luôn lấy từ danh sách sau mỗi lần chạy, kể cả khi tạo lại danh sách bị lỗi hoặc ra đúng danh sách cũ.",
        "Để tạo lại các danh sách đã có: Browser → chọn các note → ✨ Omnia · Tạo field thông minh… → tick Synonyms, Antonyms và hai dòng explained, rồi chọn một cách ghi đè; mỗi field là một yêu cầu AI."
      ]
    },
    {
      "version": "1.6.0",
      "en": [
        "The ≈ synonym and ≠ antonym on your cards are the closest word of each list again, never the word itself; Update works them out on the notes you already have, with no AI cost.",
        "Antonyms are now listed closest first, like synonyms, and new lists rank each word by how well it fits in the word's place in its sentence.",
        "When Smart Notes makes Synonyms or Antonyms again, the ≈ and ≠ words and their audio follow by themselves.",
        "To re-rank the lists you already have: Browser → select the notes → ✨ Omnia · Generate Smart Fields… → tick only Synonyms, Antonyms, their explained rows and Word (quiz), and choose an overwrite; each is an AI request."
      ],
      "vi": [
        "Từ đồng nghĩa ≈ và trái nghĩa ≠ trên thẻ lại là từ gần nhất của mỗi danh sách, không bao giờ là chính từ đó; Update tính lại chúng trên các note bạn đã có, không tốn AI.",
        "Từ trái nghĩa giờ được xếp từ gần nhất trước, như từ đồng nghĩa, và danh sách mới xếp mỗi từ theo mức nó thay được từ đó trong câu.",
        "Khi Smart Notes tạo lại Synonyms hoặc Antonyms, các từ ≈ và ≠ cùng audio của chúng tự cập nhật theo.",
        "Để xếp lại các danh sách đã có: Browser → chọn các note → ✨ Omnia · Tạo field thông minh… → chỉ tick Synonyms, Antonyms, hai dòng explained và Word (quiz), rồi chọn một cách ghi đè; mỗi field là một yêu cầu AI."
      ]
    },
    {
      "version": "1.5.0",
      "en": [
        "Voice Answer comes set up for mean2word: say the word, and it is checked against Word exactly (no word stems, so a near form does not count).",
        "Voice Answer now runs on mean2word only for this note type; to answer word2mean or wordweb by voice again, tick them under Voice Answer → Fields per note type → AnkiVocabulary.",
        "With Voice Answer's Grade spoken answers on, a spoken mean2word is graded by the word you said, at a choice too; Grading Status › Grading order decides whether Answer Grading or Voice Answer counts."
      ],
      "vi": [
        "Voice Answer được thiết lập sẵn cho mean2word: hãy nói từ đó, và nó được so đúng với Word (không đưa về từ gốc, nên một dạng gần giống không được tính).",
        "Với note type này, Voice Answer giờ chỉ chạy trên mean2word; muốn trả lời word2mean hoặc wordweb bằng giọng nói, hãy tick chúng trong Voice Answer → Field theo từng note type → AnkiVocabulary.",
        "Khi bật Chấm câu trả lời nói của Voice Answer, mean2word nói ra được chấm theo từ bạn đã nói, kể cả ở choice; Grading Status › Thứ tự chấm quyết định Answer Grading hay Voice Answer được tính."
      ]
    },
    {
      "version": "1.4.0",
      "en": [
        "wordweb's quiz is now graded by Answer Grading's Choice section: turn Answer Grading on (Memory Stages no longer grades it).",
        "Each question of the quiz has 10 seconds before it counts as slow, and under half right is Again."
      ],
      "vi": [
        "Quiz của wordweb giờ do phần Chọn của Answer Grading chấm: hãy bật Answer Grading (Memory Stages không còn chấm nó).",
        "Mỗi câu của quiz có 10 giây trước khi bị tính là chậm, và đúng dưới một nửa là Again."
      ]
    },
    {
      "version": "1.3.0",
      "en": [
        "mean2word, once you can type the word, still asks from Example 1 instead of the definition about 7 times in 10; you can now add more fields to ask from in Memory Stages.",
        "word2mean's back no longer has a middle step: once you know the word well enough to type it, about 7 times in 10 it plays Example 1 or Example 2 (one at random) instead of the definition."
      ],
      "vi": [
        "mean2word, khi bạn đã gõ được từ, vẫn hỏi từ Example 1 thay cho định nghĩa khoảng 7/10 lần; giờ bạn có thể thêm các field khác để hỏi trong Memory Stages.",
        "Mặt sau word2mean không còn bước giữa: khi bạn nhớ từ đủ để gõ ra, khoảng 7/10 lần nó phát Example 1 hoặc Example 2 (chọn ngẫu nhiên) thay cho định nghĩa."
      ]
    },
    {
      "version": "1.2.1",
      "en": [
        "An unused style is gone from the cards; nothing you see changes."
      ],
      "vi": [
        "Một style không dùng đến đã được gỡ khỏi các thẻ; những gì bạn thấy không đổi."
      ]
    },
    {
      "version": "1.2.0",
      "en": [
        "mean2word now asks you as you know the word: pick it from four, then fill in a hint, then type it; about 7 times in 10 it asks from Example 1 instead of the definition.",
        "A wrong pick is now marked wrong.",
        "word2mean's back plays the definition, then Example 1, then Example 2 as you know the word better.",
        "mean2word opens once word2mean is secure, and wordweb once mean2word is."
      ],
      "vi": [
        "mean2word giờ hỏi theo mức bạn nhớ từ: chọn trong bốn từ, rồi điền theo gợi ý, rồi tự gõ; khoảng 7/10 lần nó hỏi từ Example 1 thay cho định nghĩa.",
        "Chọn sai giờ được tính là sai.",
        "Mặt sau word2mean phát định nghĩa, rồi Example 1, rồi Example 2 khi bạn nhớ từ ngày càng chắc.",
        "mean2word mở khi word2mean đã vững, và wordweb mở khi mean2word đã vững."
      ]
    },
    {
      "version": "1.1.4",
      "en": [
        "The five bundled tools import Omnia's new module paths; update to replace your copies."
      ],
      "vi": [
        "Năm công cụ đi kèm dùng đường dẫn module mới của Omnia; hãy cập nhật để thay thế bản trên máy bạn."
      ]
    },
    {
      "version": "1.1.3",
      "en": [
        "wordweb's back plays only the pattern (when Pattern is on) and the Vietnamese meaning (when VI is on); the word, synonym, antonym and family no longer play by themselves.",
        "wordweb's ▶ buttons play the words the card actually shows.",
        "Memory Stages no longer says it is waiting for a quiz after you flip a wordweb card."
      ],
      "vi": [
        "Mặt sau wordweb chỉ phát mẫu câu (khi bật Pattern) và nghĩa tiếng Việt (khi bật VI); từ, từ đồng nghĩa, trái nghĩa và họ từ không còn tự phát.",
        "Các nút ▶ của wordweb phát đúng những từ mà thẻ đang hiện.",
        "Memory Stages không còn báo đang chờ quiz sau khi bạn lật thẻ wordweb."
      ]
    },
    {
      "version": "1.1.2",
      "en": [
        "word2mean waits half a second before the synonym/antonym audio, so the two recordings no longer run into each other."
      ],
      "vi": [
        "word2mean dừng nửa giây trước âm thanh từ đồng nghĩa/trái nghĩa, nên hai đoạn ghi âm không còn dính vào nhau."
      ]
    },
    {
      "version": "1.1.1",
      "en": [
        "In the Smart Notes settings for this note type, a Prompt or provider cell that a tool does not use is greyed out."
      ],
      "vi": [
        "Trong cài đặt Smart Notes của note type này, ô Prompt hay ô nhà cung cấp mà công cụ không dùng đến được làm mờ."
      ]
    },
    {
      "version": "1.1.0",
      "en": [
        "wordweb asks a changing mix of synonyms and antonyms, and some questions take more than one answer.",
        "A new wordweb back, with the ≈/≠ line and a ≈≠ audio switch.",
        "Synonym and antonym audio is made once per word and shared by every note that uses it.",
        "The guide explains how your answers are graded; Semi-auto is now the advice for wordweb."
      ],
      "vi": [
        "wordweb hỏi một tổ hợp từ đồng nghĩa và trái nghĩa thay đổi mỗi lần, và có câu nhận nhiều đáp án.",
        "Mặt sau wordweb mới, với dòng ≈/≠ và nút bật/tắt âm thanh ≈≠.",
        "Âm thanh từ đồng nghĩa và trái nghĩa được tạo một lần cho mỗi từ và dùng chung cho mọi note cần đến nó.",
        "Hướng dẫn giải thích câu trả lời của bạn được chấm điểm thế nào; Semi-auto giờ là lời khuyên cho wordweb."
      ]
    },
    {
      "version": "1.0.0",
      "en": [
        "First version: three cards per word, word2mean, mean2word and wordweb."
      ],
      "vi": [
        "Phiên bản đầu tiên: ba thẻ cho mỗi từ, word2mean, mean2word và wordweb."
      ]
    }
  ],
  "hidden": false,
  "smart_notes": "smart_notes.json",
  "guide": "guide.md",
  "guides": {
    "en": "guide.md",
    "vi": "guide.vi.md"
  },
  "memory_stage": {
    "templates": {
      "word2mean": {
        "back_swaps": [
          {
            "from": "Definition (audio)",
            "to": "Example 1 (audio)",
            "with": []
          },
          {
            "from": "Definition (audio)",
            "to": "Example 2 (audio)",
            "with": []
          }
        ]
      },
      "mean2word": {
        "answer_field": "Word",
        "choices_field": "Word (quiz)",
        "cue_style": "random",
        "front_swaps": [
          {
            "from": "Definition",
            "to": "Example 1",
            "with": [
              {
                "from": "Definition (audio)",
                "to": "Example 1 (audio)"
              },
              {
                "from": "Definition (cloze)",
                "to": "Example 1 (cloze)"
              },
              {
                "from": "Definition (cloze audio)",
                "to": "Example 1 (cloze audio)"
              }
            ]
          }
        ],
        "swap_share": 0.7,
        "swap_mask": true,
        "unlocks_after": "word2mean"
      },
      "wordweb": {
        "unlocks_after": "mean2word"
      }
    }
  },
  "settings": {
    "voice_answer": {
      "cards": {
        "mean2word": {
          "answer_fields": "Word",
          "key_phrases_field": "Word",
          "stem": false
        },
        "word2mean": {
          "mode": "manual",
          "done_enabled": true,
          "done_items": [
            {
              "field": "Synonyms",
              "items": {
                "mode": "auto"
              },
              "answer_part": {
                "mode": "auto"
              },
              "hide_with": [
                "span.wl.wlSyn"
              ]
            },
            {
              "field": "Antonyms",
              "items": {
                "mode": "auto"
              },
              "answer_part": {
                "mode": "auto"
              },
              "hide_with": [
                "span.wl.wlAnt"
              ]
            }
          ]
        }
      },
      "off": [
        ""
      ]
    }
  },
  "recommended": [
    {
      "card": "word2mean",
      "feature": "Auto Flip",
      "setting": "On (auto)",
      "why": "Receptive card: listen, read, let it flip and grade itself."
    },
    {
      "card": "mean2word",
      "feature": "Auto Flip + Answer Grading",
      "setting": "Semi-auto + typing on",
      "why": "You type the word yourself; how well you typed it becomes the grade."
    },
    {
      "card": "wordweb",
      "feature": "Answer Grading",
      "setting": "On (Choice section)",
      "why": "It grades the card from the quiz's score."
    },
    {
      "card": "mean2word",
      "feature": "Voice Answer",
      "setting": "Key phrases field Word, stemming off (set up by Install); Grade spoken answers on",
      "why": "Say the word instead of typing it; only the exact word counts."
    },
    {
      "card": "word2mean",
      "feature": "Voice Answer",
      "setting": "Say a word to move on, with the items of Synonyms and Antonyms (set up by Install)",
      "why": "On the back, say “done” or any synonym or antonym to move on, hands-free."
    },
    {
      "card": "All cards",
      "feature": "Deck options",
      "setting": "FSRS on, desired retention 0.90",
      "why": "The card formats follow FSRS stability and current recall."
    }
  ],
  "features": {
    "wordweb_voice": {
      "default_on": false,
      "note_type": {
        "family_audio_field": "Relation (family cloze audio)"
      }
    }
  }
}
```

## Note type

```json note-type
{
  "name": "AnkiVocabulary",
  "fields": [
    "Word",
    "Word (ipa)",
    "Word (part of speech)",
    "Word (audio)",
    "Word (pattern)",
    "Word (pattern audio)",
    "Word (family)",
    "Definition",
    "Definition (audio)",
    "Definition (cloze)",
    "Definition (cloze audio)",
    "Meaning (vi)",
    "Meaning (vi, audio)",
    "Example 1",
    "Example 1 (vi)",
    "Example 1 (audio)",
    "Example 1 (cloze)",
    "Example 1 (cloze audio)",
    "Example 2",
    "Example 2 (vi)",
    "Example 2 (audio)",
    "Synonyms",
    "Synonyms (audio)",
    "Antonyms",
    "Phrasal Verb",
    "Note",
    "Image",
    "GIF",
    "Meme",
    "Topic",
    "Context",
    "Relation (synonym audio)",
    "Relation (antonym audio)",
    "Relation (family)",
    "Relation (family audio)",
    "Relation (family cloze audio)",
    "Word (quiz)",
    "Note ID",
    "Etymology"
  ],
  "sort_field": "Word"
}
```

## Card templates

### word2mean

```html front
<script>
    /* ===== Settings: edit these to tune this card ===== */
    var CFG = {
        AV_LEAD_IN_MS: 300,     // the short silence that wakes Bluetooth headphones
        AV_IDLE_MS: 5000,       // after this much quiet, that silence plays before the next clip
        AV_REPLAY_GAP_MS: 300   // two replays closer together than this play once
    };
    /* ===== end of settings ===== */
</script>
<div class="word">{{edit:Word}}</div>
<div class="spaceSmall"></div>
{{#Word (part of speech)}}<span class="class compact">{{Word (part of speech)}}</span>{{/Word (part of speech)}}
<span class="ipa compact2">{{Word (ipa)}}</span>
<div class="spaceSmall"></div>
<audio id="dynPlayer" preload="auto"></audio>
{{#Word (audio)}}<button class="btn-play" type="button" id="bWord" data-aud="word" onclick="playNoTag(this);">Audio</button>{{/Word (audio)}}
<div class="img">{{Image}}</div>
<div id="avAud" hidden>
    <span data-aud="word">{{Word (audio)}}</span>
</div>
<script>
    /* Audio. Each "(audio)" field holds an HTML5 <audio src> element; #avAud holds this side's ones,
       one span per role. Every clip plays through the one #dynPlayer, so the card plays in every
       Anki app, with Omnia or without. Bluetooth headphones sleep when idle: after CFG.AV_IDLE_MS of
       quiet, a short silence (CFG.AV_LEAD_IN_MS) plays first so they wake before the word. When the app
       blocks sound until a tap, the first button is marked and the first tap plays the side again.
       R replays the side (window.omniaReplay; Omnia calls it for Anki's own replay too).
       Never write a field reference in a script here: Anki renders it, even inside a comment. */
    function dbg(msg){
        var el = document.getElementById("dbg");
        if (el) el.textContent += msg + "\n";
    }
    function trim(s){ return (s || "").replace(/^\s+|\s+$/g, ""); }
    function avFile(role){
        var box = document.getElementById("avAud");
        if (!box || !role) return "";
        var spans = box.getElementsByTagName("span");
        for (var i = 0; i < spans.length; i++) {
            if (spans[i].getAttribute("data-aud") !== role) continue;
            var el = spans[i].getElementsByTagName("audio")[0] || spans[i].getElementsByTagName("source")[0];
            return el ? trim(el.getAttribute("src")) : "";
        }
        return "";
    }
    function avFileOf(el){
        return el && el.getAttribute ? trim(el.getAttribute("data-file") || avFile(el.getAttribute("data-aud"))) : "";
    }
    function avSilence(){
        if (window.avSilenceUri) return window.avSilenceUri;
        var rate = 8000, n = Math.round(rate * CFG.AV_LEAD_IN_MS / 1000), bytes = [];
        function u32(v){ bytes.push(v & 255, (v >> 8) & 255, (v >> 16) & 255, (v >>> 24) & 255); }
        function u16(v){ bytes.push(v & 255, (v >> 8) & 255); }
        function text(s){ for (var i = 0; i < s.length; i++) bytes.push(s.charCodeAt(i)); }
        text("RIFF"); u32(36 + n); text("WAVEfmt "); u32(16); u16(1); u16(1); u32(rate); u32(rate); u16(1); u16(8);
        text("data"); u32(n);
        for (var i = 0; i < n; i++) bytes.push(128);
        var bin = "";
        for (var j = 0; j < bytes.length; j++) bin += String.fromCharCode(bytes[j]);
        window.avSilenceUri = "data:audio/wav;base64," + (typeof btoa === "function" ? btoa(bin) : "");
        return window.avSilenceUri;
    }
    function avLast(set){
        try {
            if (set) sessionStorage.setItem("avLast", String(Date.now()));
            return Number(sessionStorage.getItem("avLast") || 0);
        } catch(e) {
            if (set) window.avLastAt = Date.now();
            return window.avLastAt || 0;
        }
    }
    function avBlocked(){
        var first = document.querySelector("button[data-aud]");
        if (first) first.classList.add("avTap");
        if (window.avWaitTap) return;
        window.avWaitTap = true;
        document.addEventListener("pointerdown", function tap(e){
            document.removeEventListener("pointerdown", tap, true);
            window.avWaitTap = false;
            var marked = document.querySelector(".avTap");
            if (marked) marked.classList.remove("avTap");
            var t = e && e.target, onButton = t && t.closest && t.closest("button");
            if (!onButton && typeof window.omniaReplay === "function") window.omniaReplay();
        }, true);
    }
    function avStart(p, url){
        try { p.pause(); } catch(e){}
        try { p.currentTime = 0; } catch(e){}
        p.src = url;
        try { p.load(); } catch(e){}
        avLast(true);
        var prom = null;
        try { prom = p.play(); } catch(e) { dbg("play threw: " + e); return; }
        if (!prom || !prom.catch) return;
        prom.catch(function(err){
            dbg("play rejected: " + err);
            if (err && err.name === "NotAllowedError") { p.onended = null; avBlocked(); return; }
            if (url.charAt(0) === "/" || url.indexOf("data:") === 0) return;
            p.src = "/" + url;   /* some apps resolve media from the root */
            try { p.load(); } catch(e2){}
            try { var again = p.play(); if (again && again.catch) again.catch(function(){}); } catch(e3){}
        });
    }
    function playNoTag(btn){
        var file = avFileOf(btn), p = document.getElementById("dynPlayer");
        if (!file || !p) { dbg("nothing to play"); return; }
        var lead = p.onended && p.onended.avLeadIn;
        if (lead) p.onended = lead.then;   /* a clip asked for during the lead-in replaces it */
        if (Date.now() - avLast(false) <= CFG.AV_IDLE_MS) { avStart(p, file); return; }
        var then = p.onended, wake = function(){ p.onended = then; avStart(p, file); };
        wake.avLeadIn = { then: then };
        p.onended = wake;
        avStart(p, avSilence());
    }
    function avReplayWith(run){
        var last = -1e12;
        window.omniaReplay = function(){
            var now = Date.now();
            if (now - last < CFG.AV_REPLAY_GAP_MS) return;
            last = now;
            var p = document.getElementById("dynPlayer");
            if (p) { p.onended = null; try { p.pause(); } catch(e){} }
            run();
        };
        if (window.avKeys) return;
        window.avKeys = true;
        document.addEventListener("keydown", function(e){
            if (e.ctrlKey || e.metaKey || e.altKey || (e.key !== "r" && e.key !== "R")) return;
            var t = e.target || {}, tag = String(t.tagName || "").toUpperCase();
            if (tag === "INPUT" || tag === "TEXTAREA" || t.isContentEditable || (t.closest && t.closest("[contenteditable]"))) return;
            if (typeof window.omniaReplay === "function") window.omniaReplay();
        });
    }
</script>
<script>
    /* The front plays the word by itself (in every Anki app; R or a tap plays it again). */
    (function(){
        function run(){ var b = document.getElementById("bWord"); if (b) playNoTag(b); }
        avReplayWith(run);
        run();
    })();
</script>
```

```html back
<script>
    /* ===== Settings: edit these to tune this card ===== */
    var CFG = {
        DECAY: 1 / 2,             // each word down the ≈/≠ list is this times as likely as the one above
        REPEAT: 0.025,            // a word shown often comes up a little less (this much per earlier showing)
        GAP_AFTER_WORD_MS: 500,   // word or usage pattern → definition / example
        GAP_BEFORE_WEB_MS: 500,   // definition / example → synonym/antonym audio
        GAP_BETWEEN_WEB_MS: 300,  // between the synonym and antonym clips
        VI_DELAY_MS: 1000,        // last clip → Vietnamese meaning, when VI is on
        HINT_DELAY_SECONDS: 2,    // the Vietnamese meaning's hint opens after this many seconds
        DEFAULT_ON: { def: true, ex1: true, ex2: true, syn: false, ant: false },  // Definition / E.g1 / E.g2 / ≈ / ≠ until you switch one
        AV_LEAD_IN_MS: 300,       // the short silence that wakes Bluetooth headphones
        AV_IDLE_MS: 5000,         // after this much quiet, that silence plays before the next clip
        AV_REPLAY_GAP_MS: 300     // two replays closer together than this play once
    };
    /* ===== end of settings ===== */
</script>
<script>
    /* A small speaker after a word (omniaSayIcon): a tap says the word. Omnia, when it is there, makes
       a sound that does not exist yet and says when it is ready ("omnia:word-sound"); without Omnia the
       file plays if the collection has it. The speaker is drawn by the styling, so it adds no text. */
    window.omniaSaying = null;          /* the speaker waiting for its sound */
    function omniaSayPlay(btn, file){
        var p = document.getElementById("dynPlayer");
        window.omniaSaying = null;
        btn.classList.remove("making");
        if (!file || !p) return;
        p.onended = null;
        btn.setAttribute("data-file", file);
        playNoTag(btn);
    }
    function omniaSay(btn, word){
        var file = omniaSoundName(word), old = window.omniaSaying;
        if (old) old.btn.classList.remove("making");
        window.omniaSaying = null;
        if (typeof pycmd !== "function") { omniaSayPlay(btn, file); return; }
        var ask = { btn: btn, word: word };
        window.omniaSaying = ask;
        pycmd("omnia:" + JSON.stringify({ plugin: "word_sound", op: "say", data: { text: word, lang: "en" } }), function(got){
            if (window.omniaSaying !== ask) return;       /* another word was asked for since */
            if (!got || typeof got !== "object") { omniaSayPlay(btn, file); return; }
            if (got.making) { btn.classList.add("making"); return; }
            omniaSayPlay(btn, got.file);
        });
    }
    /* A phrase as it is said: "call (up) to mind + So/Sth" is "call up to mind someone or something".
       "So" is someone after another word or before a "/"; the word so opens a phrase ("So far so good")
       or stands before a capital ("Not So Fast"). */
    function omniaPhrase(text){
        return text.replace(/[()+]/g, " ").replace(/\b[Ss]th\b/g, "something").replace(/\b[Ss]b\b/g, "someone")
                   .replace(/\bSo\b(?!-|\s+[A-Z])(\s*\/)?/g, function(so, slash, at, all){
                       return slash || all.slice(0, at).trim() ? "someone" + (slash || "") : so;
                   })
                   .replace(/\s*\/\s*/g, " or ").replace(/\s+/g, " ").trim();
    }
    function omniaSayIcon(host, word){
        if (!host || !word) return;
        var btn = document.createElement("button");
        btn.type = "button"; btn.className = "sayWord"; btn.title = "Listen"; btn.omniaSays = word;
        btn.setAttribute("aria-label", "Listen: " + word);
        btn.setAttribute("contenteditable", "false");
        /* the box is editable in place: a tap on the speaker must not open it for editing */
        btn.addEventListener("mousedown", function(e){ if (e && e.preventDefault) { e.preventDefault(); e.stopPropagation(); } });
        btn.addEventListener("click", function(e){
            if (e && e.preventDefault) { e.preventDefault(); e.stopPropagation(); }
            omniaSay(btn, word);
        });
        host.appendChild(btn);
    }
    /* A speaker is never part of a field. "Edit Field During Review" saves all that is inside the box when
       the box loses the focus, so the box's speakers are out of it from the moment it gets the focus until
       it is saved. One that is in the field's own text (it says no word) goes before the lists are drawn. */
    function omniaSayClean(){
        document.querySelectorAll(".sayWord").forEach(function(btn){
            if (btn.omniaSays) return;
            var box = btn.parentNode;
            while (box && box.getAttribute && box.getAttribute("contenteditable") !== "true") box = box.parentNode;
            if (box && box.getAttribute) box.omniaMended = true;             /* saved without it the next time the box is left */
            btn.parentNode.removeChild(btn);
        });
    }
    /* A table is only how a list looks. It stands in for the field's own lines, which are kept with it. */
    function omniaDraw(box, table){
        var list = box.querySelector("ul"), holder = list ? list.parentNode : box.querySelector("[contenteditable]") || box;
        table.omniaOwn = list ? [list] : Array.prototype.slice.call(holder.childNodes || holder.children);
        holder.insertBefore(table, table.omniaOwn[0] || null);
        table.omniaOwn.forEach(function(node){ holder.removeChild(node); });
    }
    function omniaText(box){ return typeof box.innerHTML === "string" ? box.innerHTML : box.textContent; }
    /* The box holds the field's own lines from the moment it gets the focus until it is saved. */
    function omniaTablesOut(box){
        var out = box.omniaTablesOut = box.omniaTablesOut || [];
        box.querySelectorAll("table").forEach(function(table){
            if (!table.omniaOwn) return;
            var host = table.parentNode;
            table.omniaOwn.forEach(function(node){ host.insertBefore(node, table); });
            host.removeChild(table);
            out.push(table);
        });
        if (out.length && box.omniaOwnText === undefined) box.omniaOwnText = omniaText(box);
    }
    function omniaTablesBack(box){
        var out = box.omniaTablesOut || [], same = omniaText(box) === box.omniaOwnText;
        box.omniaTablesOut = []; box.omniaOwnText = undefined;
        if (!same) return;                               /* edited lines: their table comes with the next drawing */
        out.forEach(function(table){
            var first = table.omniaOwn[0];
            if (first && first.parentNode) first.parentNode.insertBefore(table, first);
            table.omniaOwn.forEach(function(node){ if (node.parentNode) node.parentNode.removeChild(node); });
        });
    }
    function omniaSayOut(box){
        var out = box.omniaSaysOut = box.omniaSaysOut || [];
        box.querySelectorAll(".sayWord").forEach(function(btn){
            var host = btn.parentNode, next = btn.nextSibling;
            host.removeChild(btn);
            btn.classList.remove("making");
            if (btn.omniaSays) out.push({ btn: btn, host: host, next: next, line: host.textContent });
        });
    }
    function omniaSayBack(box){
        var out = box.omniaSaysOut || [];
        box.omniaSaysOut = [];
        out.forEach(function(it){
            /* a line that was edited may hold another word: its speaker comes with the next drawing */
            if (!box.contains(it.host) || it.host.textContent !== it.line) return;
            it.host.insertBefore(it.btn, it.next && it.next.parentNode === it.host ? it.next : null);
        });
    }
    if (!window.omniaSayReady) {
        window.omniaSayReady = true;
        /* on the way down to the box, so before any listener of the box itself reads it */
        ["focus", "blur"].forEach(function(type){
            document.addEventListener(type, function(e){
                var box = e.target;
                if (!box || !box.getAttribute || box.getAttribute("contenteditable") !== "true") return;
                omniaTablesOut(box);
                omniaSayOut(box);
                if (type === "focus") { if (box.omniaEntered === undefined) box.omniaEntered = omniaText(box); return; }
                /* entered and left as it was: nothing to save, so nothing is written again after it */
                if (box.omniaEntered === omniaText(box) && !box.omniaMended) e.stopImmediatePropagation();
                else box.omniaEntered = omniaText(box);
                box.omniaMended = false;
                setTimeout(function(){
                    if (document.activeElement === box) return;       /* only the window lost the focus */
                    box.omniaEntered = undefined;
                    omniaSayBack(box);
                    omniaTablesBack(box);
                }, 0);
            }, true);
        });
        window.addEventListener("omnia:word-sound", function(e){
            var ask = window.omniaSaying, d = (e && e.detail) || {};
            if (!ask || d.text !== ask.word) return;
            if (ask.btn.isConnected === false) { window.omniaSaying = null; return; }   /* the card has gone */
            omniaSayPlay(ask.btn, d.file);
        });
    }
</script>
<div class="topGrid v3">
    <div class="sideBlock leftBlock"><div class="sideInner">
        <div class="sideCell synCell">
            {{#Synonyms}}
                <div class="therasus sideBox synSide synExplained">{{edit:Synonyms}}</div>
            {{/Synonyms}}
        </div>
    </div></div>

    <div class="centerCol">
        <div class="word">{{edit:Word}}</div>
        <div class="spaceSmall"></div>

        {{#Word (part of speech)}}
            <span class="class compact">{{Word (part of speech)}}</span>
        {{/Word (part of speech)}}
        <span class="ipa compact2">{{Word (ipa)}}</span>
        {{#Word (pattern)}}
            <div class="pattern">{{edit:Word (pattern)}}</div>
        {{/Word (pattern)}}

        {{#Synonyms}}
        <div id="relLists" hidden><div class="rlSyn">{{Synonyms}}</div><div class="rlAnt">{{Antonyms}}</div></div>
<div class="webLine" id="webLine">
            <span class="wl wlSyn"><b>≈</b> <span class="wlW" data-w=""></span> <i></i></span>
            {{#Antonyms}}<span class="wl wlAnt"><b>≠</b> <span class="wlW" data-w=""></span> <i></i></span>{{/Antonyms}}
            <span id="wlSynA" data-aud="syn" hidden></span>
            <span id="wlAntA" data-aud="ant" hidden></span>
        </div>
        {{/Synonyms}}
<script>
    /* One synonym / antonym pair per review: a new card shows the closest synonym and the closest
       antonym, later reviews draw from the note's lists, the closer words more often.
       A rotated word's audio is the shared file _omnia_tts_<word>.mp3 (silent if it is not made yet). */
    /* The file of a word's sound, by the one rule all of Omnia names it with: lowercase, each run of
       spaces one "_", what a file name cannot hold left out, at most 120 bytes. The spaces are written
       out where a script and Omnia count different characters as one. */
    function omniaSoundName(word){
        var name = String(word || "").toLowerCase().replace(/[\s\x1c-\x1f\x85\ufeff]+/g, " ").trim();
        if (name.normalize) name = name.normalize("NFC");
        name = name.replace(/ /g, "_").replace(/[\[\]<>:"\/?*^\\|\x00-\x1f\x7f]/g, "");
        var chars = Array.from(name);
        while (chars.length && unescape(encodeURIComponent(chars.join(""))).length > 105) chars.pop();
        return chars.length ? "_omnia_tts_" + chars.join("") + ".mp3" : "";
    }
/* Random, overlapping walk through a word's synonyms (or antonyms). Deterministic per (card, review),
       so the question and answer sides agree; each review replays the earlier ones to know what was seen. */
    /* One list item, "word (IPA) (Vietnamese): why", read into its parts. The parentheses are read as
       balanced groups, so a gloss may hold its own "(...)" or ":" (giữ (lời hứa)); the why starts at the
       first ":" after them. A lone group is the gloss when it has Vietnamese letters, the IPA otherwise.
       Returns null for text of another shape. */
    function omniaRelParse(text){
        var n = text.length, open = text.indexOf("("), colon = text.indexOf(":");
        var i = Math.min(open < 0 ? n : open, colon < 0 ? n : colon), word = text.slice(0, i).trim(), groups = [];
        while (i < n) {
            while (text.charAt(i) === " ") i++;
            if (text.charAt(i) !== "(") break;
            for (var j = i, depth = 0; j < n; j++) {
                if (text.charAt(j) === "(") depth++;
                else if (text.charAt(j) === ")" && --depth === 0) break;
            }
            if (j >= n) return null;
            groups.push(text.slice(i + 1, j).trim()); i = j + 1;
        }
        if (i < n && text.charAt(i) !== ":") return null;
        if (!word) return null;
        var vietnamese = /[àáạảãâầấậẩẫăằắặẳẵèéẹẻẽêềếệểễìíịỉĩòóọỏõôồốộổỗơờớợởỡùúụủũưừứựửữỳýỵỷỹđ]/i;
        var ipa = groups.length >= 2 || (groups.length && !vietnamese.test(groups[0])) ? groups[0] : "";
        var vi = groups.length >= 2 ? groups[1] : (groups.length && !ipa ? groups[0] : "");
        return { word: word, ipa: ipa, vi: vi, why: i < n ? text.slice(i + 1).trim() : "" };
    }
    function omniaRelWalk(list, seedText, reps){
        /* The chip word (shown as ≈ / ≠ and spoken) is drawn over the whole list with weight
           CFG.DECAY^index / (1 + CFG.REPEAT * shown), shown = how many earlier reviews picked that word.
           DECAY: the closer the word, the likelier; each step down halves the chance, so five
           fresh words come up about 52 %, 26 %, 13 %, 6 % and 3 %. REPEAT: a word shown often comes up
           a little less: had the first word been shown 4 times and the others never, its weight drops
           to 1/1.1 and the five read 49 / 27 / 14 / 7 / 3 %. The earlier draws are replayed from the same seeds,
           so every side agrees with no storage. Review 0 (a new card) shows the closest one. */
        function hash(s){ var h = 2166136261 >>> 0; for (var i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 16777619) >>> 0; } return h; }
        function rng(seed){ return function(){ seed |= 0; seed = seed + 0x6D2B79F5 | 0; var t = Math.imul(seed ^ seed >>> 15, 1 | seed); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
        function weighted(items, rand){   /* closer words (earlier in the list) are a bit more likely */
            var w = items.map(function(it){ return 1 / (1 + 0.35 * list.indexOf(it)); }), sum = w.reduce(function(a, b){ return a + b; }, 0), x = rand() * sum;
            for (var i = 0; i < items.length; i++) { x -= w[i]; if (x <= 0) return items[i]; }
            return items[items.length - 1];
        }
        var seen = [], prev = [], answers = [], fresh = null;
        for (var r = 0; r <= reps; r++) {
            var rand = rng(hash(seedText + "|" + r)), unseen = list.filter(function(w){ return seen.indexOf(w) < 0; });
            answers = []; fresh = null;
            if (r === 0 || (unseen.length && rand() < 0.55)) { fresh = weighted(unseen.length ? unseen : list, rand); }
            if (prev.length) answers.push(prev[Math.floor(rand() * prev.length)]);          /* always one word from last time */
            if (fresh && answers.indexOf(fresh) < 0) answers.push(fresh);
            if (!fresh && !prev.length) answers.push(weighted(list, rand));
            /* more earlier words, by chance: none 40 %, one more 35 %, two more 25 % (at most 4 in all) */
            var others = seen.filter(function(w){ return answers.indexOf(w) < 0; });
            var x = rand(), extra = x < 0.40 ? 0 : (x < 0.75 ? 1 : 2);
            while (extra-- > 0 && others.length && answers.length < 4) {
                answers.push(others.splice(Math.floor(rand() * others.length), 1)[0]);
            }
            if (fresh && seen.indexOf(fresh) < 0) seen.push(fresh);
            prev = answers;
        }
        /* odds: this review's draw, word by word: its chance, how many earlier reviews showed it,
           and whether it is the one drawn (the ⓘ beside the chip lists them) */
        var chip = list[0], shown = list.map(function(){ return 0; }), odds = [];
        for (var cr = 0; cr <= reps; cr++) {
            var at = 0, cw = list.map(function(_, i){ return i ? 0 : 1; });
            if (cr > 0 && list.length > 1) {
                var draw = rng(hash(seedText + "|chip|" + cr));
                cw = list.map(function(_, i){ return Math.pow(CFG.DECAY, i) / (1 + CFG.REPEAT * shown[i]); });
                var cx = draw() * cw.reduce(function(a, b){ return a + b; }, 0);
                for (at = 0; at < list.length - 1; at++) { cx -= cw[at]; if (cx <= 0) break; }
            }
            if (cr === reps) {
                var total = cw.reduce(function(a, b){ return a + b; }, 0);
                odds = list.map(function(w, i){ return { word: w, p: cw[i] / total, shown: shown[i], drawn: i === at }; });
            }
            chip = list[at]; shown[at]++;
        }
        /* the quiz takes the chip word as its answer, so it is always one of the right answers */
        if (chip && answers.indexOf(chip) < 0) answers = [chip].concat(answers).slice(0, 4);
        return { answers: answers, fresh: fresh, seen: seen, chip: chip, odds: odds };
    }
    window.omniaRelPick = window.omniaRelPick || function(kind){
        var box = document.getElementById("relLists");
        if (!box) return null;
        function entries(sel){
            var out = [];
            box.querySelectorAll(sel + " li").forEach(function(li){
                var t = (li.textContent || "").replace(/\s+/g, " ").trim();
                var w = t.replace(/\s*[(:].*$/, "").trim();
                if (w) out.push(w);
            });
            return out;
        }
        function gloss(sel, word){
            var vi = "";
            box.querySelectorAll(sel + " li").forEach(function(li){
                var item = omniaRelParse((li.textContent || "").replace(/\s+/g, " ").trim());
                if (item && !vi && item.word.toLowerCase() === word.toLowerCase()) vi = item.vi;
            });
            return vi;
        }
        var list = entries(kind === "syn" ? ".rlSyn" : ".rlAnt");
        if (!list.length) return null;
        var mm = window.omniaCard || {};
        var reps = (typeof mm.reps === "number") ? mm.reps : Math.floor(Date.now() / 864e5) % 50;
        var seed = String(mm.card_id || (document.querySelector(".wwHead, .word") || {}).textContent || "") + "|" + kind;
        var walk = omniaRelWalk(list, seed, reps), word = walk.chip;
        return { word: word, vi: gloss(kind === "syn" ? ".rlSyn" : ".rlAnt", word), all: list, answers: walk.answers,
                 odds: walk.odds, audio: omniaSoundName(word) };
    };
    /* A small ⓘ at the end of host (a chip's Vietnamese): hover, or tap, shows every word of the
       list with its chance this review, how many earlier reviews showed it, and ▸ on the one drawn.
       A tap on it stays on it: the chip around it never sees the click. */
    function omniaOddsTip(host, sign, pick){
        if (!host || !pick || !pick.odds || !pick.odds.length) return;
        var old = host.querySelector(".oddsI");
        if (old) old.parentNode.removeChild(old);
        function cell(parent, cls, text){
            var c = document.createElement("span");
            c.className = cls; c.textContent = text; parent.appendChild(c); return c;
        }
        var btn = document.createElement("span"), tip = document.createElement("span");
        btn.className = "oddsI"; btn.setAttribute("role", "button"); btn.setAttribute("tabindex", "0");
        btn.setAttribute("aria-label", "chance of each word");
        cell(btn, "oddsMark", "ⓘ");
        tip.className = "oddsTip";
        cell(tip, "oddsHead", sign + " chance of each word (this review)");
        pick.odds.forEach(function(o, n){
            var cls = o.drawn ? " drawn" : "";
            cell(tip, "oddsN" + cls, (o.drawn ? "▸ " : "") + (n + 1) + ".");
            cell(tip, "oddsW" + cls, o.word);
            cell(tip, "oddsP" + cls, Math.round(o.p * 100) + "%");
            cell(tip, "oddsS" + cls, "· shown " + o.shown + "×");
        });
        btn.appendChild(tip);
        btn.addEventListener("click", function(e){ if (e && e.stopPropagation) e.stopPropagation(); btn.classList.toggle("open"); });
        host.appendChild(btn);
    }
</script>
<script>
    (function(){
        [["syn", ".wlSyn", "wlSynA"], ["ant", ".wlAnt", "wlAntA"]].forEach(function(k){
            var pick = window.omniaRelPick && window.omniaRelPick(k[0]);
            var el = document.querySelector("#webLine " + k[1]);
            if (!pick || !el) return;
            var orig = (el.querySelector(".wlW") || {}).getAttribute ? el.querySelector(".wlW").getAttribute("data-w") : "";
            if (pick.word === orig) return;
            var w = el.querySelector(".wlW"), vi = el.querySelector("i");
            if (w) { w.setAttribute("data-w", pick.word); w.textContent = pick.word; }
            if (vi) { vi.textContent = pick.vi; omniaOddsTip(vi, k[0] === "syn" ? "≈" : "≠", pick); }
            var a = document.getElementById(k[2]);
            if (a && pick.audio) a.setAttribute("data-file", pick.audio);
        });
    })();
</script>


        <div class="spaceSmall"></div>

        {{#Definition}}
            <div class="definition">{{edit:Definition}}</div>
            <div class="space"></div>
        {{/Definition}}

        {{#Meaning (vi)}}
            <div class="nghia" id="vn-def-list">{{edit:hint:Meaning (vi)}}</div>
            <script>
                /* The first meaning is the main one: bold + underline it, unless the field
                   already marks one. Plain card JS, so it works without Omnia too. */
                (function(){
                    try {
                        var box = document.getElementById("vn-def-list");
                        if (!box || box.querySelector("b, u, strong")) return;
                        var walker = document.createTreeWalker(box, NodeFilter.SHOW_TEXT), node;
                        while ((node = walker.nextNode())) {
                            if (node.parentNode.closest && node.parentNode.closest("a")) continue;
                            var text = node.nodeValue, m = text.match(/^(\s*)([^,;]*[^,;\s])/);
                            if (!m) continue;
                            var b = document.createElement("b"), u = document.createElement("u");
                            u.textContent = m[2];
                            b.appendChild(u);
                            node.nodeValue = m[1];
                            node.parentNode.insertBefore(b, node.nextSibling);
                            b.parentNode.insertBefore(document.createTextNode(text.slice(m[0].length)), b.nextSibling);
                            break;
                        }
                    } catch (e) {}
                })();
            </script>
        {{/Meaning (vi)}}

        <div class="btnRow">
            <audio id="dynPlayer" preload="auto"></audio>
            {{#Word (audio)}}
                <button class="btn-play" type="button" id="bWord"
                        data-aud="word" onclick="playNoTag(this);">Audio</button>
            {{/Word (audio)}}
            {{#Word (pattern audio)}}
                <button class="btn-play-pat" type="button" id="bPat"
                        data-aud="pat" aria-pressed="false" title="Read the usage pattern in the autoplay (on/off)" onclick="togglePatAudio(this);">Pattern</button>
            {{/Word (pattern audio)}}
            {{#Definition (audio)}}
                <button class="btn-play-de" type="button" id="bDef" data-clip="def" aria-pressed="true"
                        data-aud="def" title="Read the definition in the autoplay (on/off)" onclick="toggleClip(this);">Definition</button>
            {{/Definition (audio)}}
            {{#Example 1 (audio)}}
                <button class="btn-play1" type="button" id="bEg1" data-clip="ex1" aria-pressed="true"
                        data-aud="eg1" title="Read Example 1 when the autoplay comes to it (on/off)" onclick="toggleClip(this);">E.g1</button>
            {{/Example 1 (audio)}}
            {{#Example 2 (audio)}}
                <button class="btn-play1" type="button" id="bEg2" data-clip="ex2" aria-pressed="true"
                        data-aud="eg2" title="Read Example 2 when the autoplay comes to it (on/off)" onclick="toggleClip(this);">E.g2</button>
            {{/Example 2 (audio)}}
            {{#Relation (synonym audio)}}
                <button class="btn-syn" type="button" id="bSyn" data-clip="syn" aria-pressed="false"
                        title="Read the synonym the ≈ chip shows in the autoplay (on/off)" onclick="toggleClip(this);">≈</button>
            {{/Relation (synonym audio)}}
            {{#Relation (antonym audio)}}
                <button class="btn-ant" type="button" id="bAnt" data-clip="ant" aria-pressed="false"
                        title="Read the antonym the ≠ chip shows in the autoplay (on/off)" onclick="toggleClip(this);">≠</button>
            {{/Relation (antonym audio)}}
            {{#Meaning (vi, audio)}}
                <button class="btn-vi" type="button" id="bVi" aria-pressed="false"
                        title="Read the Vietnamese meaning a second after the other clips (on/off)"
                        data-aud="vi" onclick="toggleViAudio(this);">VI</button>
            {{/Meaning (vi, audio)}}
        </div>
    </div>

    <div class="sideBlock rightBlock"><div class="sideInner">
        <div class="sideCell antCell">
            {{#Antonyms}}
                <div class="therasus sideBox antSide">{{edit:Antonyms}}</div>
            {{/Antonyms}}
        </div>
    </div></div>
</div>

<div class="egGrid v3">
    <div class="egCol leftEg">
        {{#Example 1}}<div class="example1">{{edit:Example 1}}</div>{{/Example 1}}
        {{#Example 1 (vi)}}<div class="example exampleVN">{{edit:Example 1 (vi)}}</div>{{/Example 1 (vi)}}
        {{#Word (family)}}
            <div class="gapAfterVN"></div>
            <div class="extraBox wfBox famSide">{{edit:Word (family)}}</div>
        {{/Word (family)}}
    </div>

    <div class="egCol midEg">
        <div class="img">{{Image}}</div>
    </div>

    <div class="egCol rightEg">
        {{#Example 2}}<div class="example1">{{edit:Example 2}}</div>{{/Example 2}}
        {{#Example 2 (vi)}}<div class="example exampleVN">{{edit:Example 2 (vi)}}</div>{{/Example 2 (vi)}}
        {{#Phrasal Verb}}
            <div class="gapAfterVN"></div>
            <div class="extraBox pvBox pvList">{{edit:Phrasal Verb}}</div>
        {{/Phrasal Verb}}
        <div class="gapAfterVN"></div>
        <div class="noteLow noteRight">
            <button type="button" class="noteBtn hidden" title="Add a note">📝 Note</button>
            <div class="noteBox"><div class="noteTitle">Note</div>{{edit:Note}}</div>
        </div>
        {{#Etymology}}
            <div class="gapAfterVN"></div>
            <div class="extraBox etyBox"><div class="etyTitle">Etymology</div>{{edit:Etymology}}</div>
        {{/Etymology}}
    </div>
</div>

<script>
/* Word family and Phrasal Verb as tables. A box's lines are its list items (or its plain lines).
   Word family: part of speech (one pill for a run of rows with the same label) | the word, its IPA
   under it | the Vietnamese; "Label: word (IPA) (vi)", the IPA being the group with IPA letters or
   stress marks, any part but the word missing. Phrasal Verb: the phrase | its meaning, split at the
   first ":" outside brackets. A line that does not read is a plain row; a box with no line is hidden. */
(function(){
    function clean(t){ return (t || "").replace(/\s+/g, " ").trim(); }
    function lines(box){
        var out = [], items = box.querySelectorAll("li");
        if (items.length) {
            items.forEach(function(li){ out.push(li.textContent); });
        } else {
            var cur = "";
            (function walk(node){
                var kids = node.childNodes || node.children || [];
                for (var i = 0; i < kids.length; i++) {
                    var k = kids[i], tag = String(k.tagName || "").toUpperCase();
                    if (k.nodeType === 3 || tag === "#TEXT") { cur += k.textContent; continue; }
                    if (tag === "BR") { out.push(cur); cur = ""; continue; }
                    var block = /^(DIV|P|UL|OL|LI)$/.test(tag);
                    if (block) { out.push(cur); cur = ""; }
                    walk(k);
                    if (block) { out.push(cur); cur = ""; }
                }
            })(box);
            out.push(cur);
        }
        return out.map(clean).filter(function(t){ return !!t; });
    }
    function splitColon(text){   /* [before, after] at the first ":" outside brackets; null if they do not close */
        for (var i = 0, depth = 0; i < text.length; i++) {
            var c = text.charAt(i);
            if (c === "(") depth++;
            else if (c === ")") { if (--depth < 0) return null; }
            else if (c === ":" && depth === 0) return [clean(text.slice(0, i)), clean(text.slice(i + 1))];
        }
        return depth === 0 ? [text, ""] : null;
    }
    function pieces(text){       /* split at "," or ";" outside brackets */
        var out = [], depth = 0, start = 0;
        for (var i = 0; i < text.length; i++) {
            var c = text.charAt(i);
            if (c === "(") depth++;
            else if (c === ")") depth--;
            else if ((c === "," || c === ";") && depth === 0) { out.push(text.slice(start, i)); start = i + 1; }
        }
        out.push(text.slice(start));
        return out.map(clean).filter(function(t){ return !!t; });
    }
    var IPA = /[ˈˌəɚɝɛɪʊʌɑɔæθðŋʃʒː]/;
    function entry(text){        /* "word (IPA) (vi)", or null */
        var open = text.indexOf("("), word = clean(open < 0 ? text : text.slice(0, open)), ipa = "", vi = "";
        if (!word) return null;
        for (var i = open; i >= 0 && i < text.length; ) {
            if (text.charAt(i) === " ") { i++; continue; }
            if (text.charAt(i) !== "(") return null;
            for (var j = i, depth = 0; j < text.length; j++) {
                if (text.charAt(j) === "(") depth++;
                else if (text.charAt(j) === ")" && --depth === 0) break;
            }
            if (j >= text.length) return null;
            var group = clean(text.slice(i + 1, j));
            if (!ipa && IPA.test(group)) ipa = group.replace(/^\/|\/$/g, ""); else if (!vi) vi = group;
            else if (!ipa && /^[a-z]+$/.test(vi)) { ipa = vi; vi = group; }   /* "(krik) (con lạch)": a sound written in plain letters */
            i = j + 1;
        }
        return { word: word, ipa: ipa, vi: vi };
    }
    function plainRow(tr, text, span){ var td = tr.insertCell(); td.className = "d"; td.colSpan = span; td.textContent = text; }
    function bold(td, text){ var b = document.createElement("b"); b.textContent = text; td.appendChild(b); }
    omniaSayClean();
    document.querySelectorAll(".famSide").forEach(function(box){
        var rows = [];
        lines(box).forEach(function(text){
            var parts = splitColon(text), label = "", rest = text;
            if (parts && parts[1] && /^[A-Za-z]+( [A-Za-z]+)?$/.test(parts[0])) { label = parts[0].toLowerCase(); rest = parts[1]; }
            var got = parts ? pieces(rest).map(entry) : [];
            if (!got.length || got.some(function(e){ return !e; })) { rows.push({ text: text }); return; }
            got.forEach(function(e){ rows.push({ label: label, entry: e }); });
        });
        if (!rows.length) { box.style.display = "none"; return; }
        function same(a, b){ return a && b && a.entry && b.entry && a.label === b.label; }
        var table = document.createElement("table");
        table.className = "synTable famTable";
        rows.forEach(function(row, n){
            var tr = table.insertRow();
            if (!row.entry) { plainRow(tr, row.text, 3); return; }
            if (!same(rows[n - 1], row)) {
                var span = 1;
                while (same(rows[n + span], row)) span++;
                var p = tr.insertCell(); p.className = "p"; p.rowSpan = span;
                if (row.label) { var pill = document.createElement("span"); pill.className = "famPill"; pill.textContent = row.label; p.appendChild(pill); }
            }
            var w = tr.insertCell(); w.className = "w";
            bold(w, row.entry.word); omniaSayIcon(w, row.entry.word);
            if (row.entry.ipa) { var ipa = document.createElement("span"); ipa.className = "ipaSmall"; ipa.textContent = "/" + row.entry.ipa + "/"; w.appendChild(ipa); }
            var v = tr.insertCell(); v.className = "v"; v.textContent = row.entry.vi;
        });
        omniaDraw(box, table);
    });
    document.querySelectorAll(".pvList").forEach(function(box){
        var rows = lines(box);
        if (!rows.length) { box.style.display = "none"; return; }
        var table = document.createElement("table");
        table.className = "synTable pvTable";
        rows.forEach(function(text){
            var tr = table.insertRow(), parts = splitColon(text);
            if (!parts) { plainRow(tr, text, 2); return; }
            var w = tr.insertCell(); w.className = "w"; bold(w, parts[0]);
            omniaSayIcon(w, omniaPhrase(parts[0]));
            var d = tr.insertCell(); d.className = "d"; d.textContent = parts[1];
        });
        omniaDraw(box, table);
    });
})();
</script>

<script>
/* Note: an empty note folds into a button; pressing it opens the box and puts the cursor in it.
   A note with text shows a box just tall enough for it. Editing and saving is done by the
   "Edit Field During Review" add-on (the Note field becomes contenteditable, saved on blur).
   Never write a field reference in a script here: Anki renders it, even inside a comment. */
(function(){
    var box = document.querySelector(".noteBox"), btn = document.querySelector(".noteBtn");
    if (!box || !btn) return;
    function editor(){ return box.querySelector("[contenteditable]"); }
    function empty(){
        var ed = editor(), title = box.querySelector(".noteTitle");
        var t = ed ? ed.textContent : box.textContent.replace(title ? title.textContent : "", "");
        return !(t || "").replace(/\s+/g, "").length;
    }
    function fold(){
        if (empty()) { box.classList.add("collapsed"); btn.classList.remove("hidden"); }
    }
    btn.addEventListener("click", function(){
        box.classList.remove("collapsed"); btn.classList.add("hidden");
        var ed = editor();
        if (ed) { ed.focus(); }
    });
    box.addEventListener("focusout", function(){ setTimeout(fold, 80); });
    fold();
})();
</script>


<div id="avAud" hidden>
    <span data-aud="word">{{Word (audio)}}</span>
    <span data-aud="pat">{{Word (pattern audio)}}</span>
    <span data-aud="def">{{Definition (audio)}}</span>
    <span data-aud="eg1">{{Example 1 (audio)}}</span>
    <span data-aud="eg2">{{Example 2 (audio)}}</span>
    <span data-aud="syn">{{Relation (synonym audio)}}</span>
    <span data-aud="ant">{{Relation (antonym audio)}}</span>
    <span data-aud="vi">{{Meaning (vi, audio)}}</span>
</div>
<script>
    /* Audio. Each "(audio)" field holds an HTML5 <audio src> element; #avAud holds this side's ones,
       one span per role. Every clip plays through the one #dynPlayer, so the card plays in every
       Anki app, with Omnia or without. Bluetooth headphones sleep when idle: after CFG.AV_IDLE_MS of
       quiet, a short silence (CFG.AV_LEAD_IN_MS) plays first so they wake before the word. When the app
       blocks sound until a tap, the first button is marked and the first tap plays the side again.
       R replays the side (window.omniaReplay; Omnia calls it for Anki's own replay too).
       Never write a field reference in a script here: Anki renders it, even inside a comment. */
    function dbg(msg){
        var el = document.getElementById("dbg");
        if (el) el.textContent += msg + "\n";
    }
    function trim(s){ return (s || "").replace(/^\s+|\s+$/g, ""); }
    function avFile(role){
        var box = document.getElementById("avAud");
        if (!box || !role) return "";
        var spans = box.getElementsByTagName("span");
        for (var i = 0; i < spans.length; i++) {
            if (spans[i].getAttribute("data-aud") !== role) continue;
            var el = spans[i].getElementsByTagName("audio")[0] || spans[i].getElementsByTagName("source")[0];
            return el ? trim(el.getAttribute("src")) : "";
        }
        return "";
    }
    function avFileOf(el){
        return el && el.getAttribute ? trim(el.getAttribute("data-file") || avFile(el.getAttribute("data-aud"))) : "";
    }
    function avSilence(){
        if (window.avSilenceUri) return window.avSilenceUri;
        var rate = 8000, n = Math.round(rate * CFG.AV_LEAD_IN_MS / 1000), bytes = [];
        function u32(v){ bytes.push(v & 255, (v >> 8) & 255, (v >> 16) & 255, (v >>> 24) & 255); }
        function u16(v){ bytes.push(v & 255, (v >> 8) & 255); }
        function text(s){ for (var i = 0; i < s.length; i++) bytes.push(s.charCodeAt(i)); }
        text("RIFF"); u32(36 + n); text("WAVEfmt "); u32(16); u16(1); u16(1); u32(rate); u32(rate); u16(1); u16(8);
        text("data"); u32(n);
        for (var i = 0; i < n; i++) bytes.push(128);
        var bin = "";
        for (var j = 0; j < bytes.length; j++) bin += String.fromCharCode(bytes[j]);
        window.avSilenceUri = "data:audio/wav;base64," + (typeof btoa === "function" ? btoa(bin) : "");
        return window.avSilenceUri;
    }
    function avLast(set){
        try {
            if (set) sessionStorage.setItem("avLast", String(Date.now()));
            return Number(sessionStorage.getItem("avLast") || 0);
        } catch(e) {
            if (set) window.avLastAt = Date.now();
            return window.avLastAt || 0;
        }
    }
    function avBlocked(){
        var first = document.querySelector("button[data-aud]");
        if (first) first.classList.add("avTap");
        if (window.avWaitTap) return;
        window.avWaitTap = true;
        document.addEventListener("pointerdown", function tap(e){
            document.removeEventListener("pointerdown", tap, true);
            window.avWaitTap = false;
            var marked = document.querySelector(".avTap");
            if (marked) marked.classList.remove("avTap");
            var t = e && e.target, onButton = t && t.closest && t.closest("button");
            if (!onButton && typeof window.omniaReplay === "function") window.omniaReplay();
        }, true);
    }
    function avStart(p, url){
        try { p.pause(); } catch(e){}
        try { p.currentTime = 0; } catch(e){}
        p.src = url;
        try { p.load(); } catch(e){}
        avLast(true);
        var prom = null;
        try { prom = p.play(); } catch(e) { dbg("play threw: " + e); return; }
        if (!prom || !prom.catch) return;
        prom.catch(function(err){
            dbg("play rejected: " + err);
            if (err && err.name === "NotAllowedError") { p.onended = null; avBlocked(); return; }
            if (url.charAt(0) === "/" || url.indexOf("data:") === 0) return;
            p.src = "/" + url;   /* some apps resolve media from the root */
            try { p.load(); } catch(e2){}
            try { var again = p.play(); if (again && again.catch) again.catch(function(){}); } catch(e3){}
        });
    }
    function playNoTag(btn){
        var file = avFileOf(btn), p = document.getElementById("dynPlayer");
        if (!file || !p) { dbg("nothing to play"); return; }
        var lead = p.onended && p.onended.avLeadIn;
        if (lead) p.onended = lead.then;   /* a clip asked for during the lead-in replaces it */
        if (Date.now() - avLast(false) <= CFG.AV_IDLE_MS) { avStart(p, file); return; }
        var then = p.onended, wake = function(){ p.onended = then; avStart(p, file); };
        wake.avLeadIn = { then: then };
        p.onended = wake;
        avStart(p, avSilence());
    }
    function avReplayWith(run){
        var last = -1e12;
        window.omniaReplay = function(){
            var now = Date.now();
            if (now - last < CFG.AV_REPLAY_GAP_MS) return;
            last = now;
            var p = document.getElementById("dynPlayer");
            if (p) { p.onended = null; try { p.pause(); } catch(e){} }
            run();
        };
        if (window.avKeys) return;
        window.avKeys = true;
        document.addEventListener("keydown", function(e){
            if (e.ctrlKey || e.metaKey || e.altKey || (e.key !== "r" && e.key !== "R")) return;
            var t = e.target || {}, tag = String(t.tagName || "").toUpperCase();
            if (tag === "INPUT" || tag === "TEXTAREA" || t.isContentEditable || (t.closest && t.closest("[contenteditable]"))) return;
            if (typeof window.omniaReplay === "function") window.omniaReplay();
        });
    }
</script>

<script>
    function revealHintInNghia() {
        var hintLink = document.querySelector(".nghia .hint");
        if (!hintLink) return;

        if (typeof hintLink.click === "function") {
            hintLink.click();
        }
    }

    setTimeout(revealHintInNghia, CFG.HINT_DELAY_SECONDS * 1000);
</script>

<script>
    /* Vietnamese meaning audio. The VI toggle is remembered for this Anki session; while it is
       on, the answer side reads the Vietnamese meaning about a second after its own clips end. */
    function viOn(){
        try { return localStorage.getItem("omniaViAudio") === "1"; } catch(e) { return !!window.omniaViOn; }
    }
    function setViOn(on){
        try { localStorage.setItem("omniaViAudio", on ? "1" : "0"); } catch(e) {}
        window.omniaViOn = on;
    }
    function paintVi(){
        var b = document.getElementById("bVi");
        if (!b) return;
        b.classList.toggle("on", viOn());
        b.setAttribute("aria-pressed", viOn() ? "true" : "false");
    }
    function playViNow(){
        var b = document.getElementById("bVi"), p = document.getElementById("dynPlayer");
        if (!b) return;
        if (p) p.onended = null;
        playNoTag(b);
    }
    function toggleViAudio(){
        setViOn(!viOn());
        paintVi();
        if (viOn()) playViNow();          /* switching it on lets you hear it once */
    }
    function omniaViAfter(){
        if (viOn() && document.getElementById("bVi")) setTimeout(playViNow, CFG.VI_DELAY_MS);
    }
    paintVi();
</script>
<script>
    /* Usage-pattern audio: a toggle remembered for this Anki session, like VI. While it is on,
       the answer side reads the usage pattern in its autoplay; switching it on plays it once. */
    function patOn(){
        try { return localStorage.getItem("omniaPatAudio") === "1"; } catch(e) { return !!window.omniaPatOn; }
    }
    function setPatOn(on){
        try { localStorage.setItem("omniaPatAudio", on ? "1" : "0"); } catch(e) {}
        window.omniaPatOn = on;
    }
    function paintPat(){
        var b = document.getElementById("bPat");
        if (!b) return;
        b.classList.toggle("on", patOn());
        b.setAttribute("aria-pressed", patOn() ? "true" : "false");
    }
    function togglePatAudio(btn){
        setPatOn(!patOn());
        paintPat();
        if (patOn()) { var p = document.getElementById("dynPlayer"); if (p) p.onended = null; playNoTag(btn); }
    }
    paintPat();
</script>
<script>
    /* Clip toggles (Definition, E.g1, E.g2, ≈, ≠), remembered for this Anki session like Pattern:
       filled = on. The autoplay reads a clip only while it is on (CFG.DEFAULT_ON until you switch it);
       switching one on plays it once. Omnia's Memory Stages may have the Definition slot play
       Example 1 or Example 2: the slot then follows the toggle of the clip it plays. ≈ and ≠ read
       the word their chip shows, after the definition / example and before the Vietnamese meaning. */
    var CLIP_ROLES = { def: "def", ex1: "eg1", ex2: "eg2" };
    var WEB_CLIPS = { syn: ["bSyn", "wlSynA"], ant: ["bAnt", "wlAntA"] };   // its button, its chip word's audio
    /* Before 1.8.5, ≈ and ≠ were one ≈≠ switch: until you switch one of them, it starts as ≈≠ was. */
    function webWasOn(){
        try { return localStorage.getItem("omniaWebAudio"); } catch(e) { return window.omniaWebOn === undefined ? null : (window.omniaWebOn ? "1" : "0"); }
    }
    function clipOn(clip){
        var v;
        try { v = localStorage.getItem("omniaAudio:" + clip); } catch(e) { v = (window.omniaAudio || {})[clip]; }
        if (v == null && WEB_CLIPS[clip]) v = webWasOn();
        return v === "1" || (v !== "0" && !!CFG.DEFAULT_ON[clip]);
    }
    function setClipOn(clip, on){
        try { localStorage.setItem("omniaAudio:" + clip, on ? "1" : "0"); } catch(e) {}
        (window.omniaAudio = window.omniaAudio || {})[clip] = on ? "1" : "0";
    }
    function paintClips(){
        var btns = document.querySelectorAll("button[data-clip]");
        for (var i = 0; i < btns.length; i++) {
            var on = clipOn(btns[i].getAttribute("data-clip"));
            btns[i].classList.toggle("on", on);
            btns[i].setAttribute("aria-pressed", on ? "true" : "false");
        }
    }
    function toggleClip(btn){
        var clip = btn.getAttribute("data-clip"), web = WEB_CLIPS[clip];
        setClipOn(clip, !clipOn(clip));
        paintClips();
        if (!clipOn(clip)) return;
        var p = document.getElementById("dynPlayer");
        if (p) p.onended = null;
        playNoTag(web ? document.getElementById(web[1]) : btn);
    }
    /* The ≈ / ≠ clips the autoplay reads: those whose button is on. */
    function webFiles(){
        var out = [];
        for (var clip in WEB_CLIPS) {
            var file = avFileOf(document.getElementById(WEB_CLIPS[clip][1]));
            if (file && clipOn(clip) && document.getElementById(WEB_CLIPS[clip][0])) out.push(file);
        }
        return out;
    }
    /* The clip a slot's file is: another clip whose own audio is the same file (a swapped-in
       example), else the slot's own clip. */
    function clipOfFile(file, clip){
        for (var other in CLIP_ROLES) {
            if (other !== clip && file && avFile(CLIP_ROLES[other]) === file) return other;
        }
        return clip;
    }
    paintClips();
</script>
<script>
    /* Auto-play chain on Word -> Mean: the word (or its usage pattern), a short pause, then the
       Definition button's audio, then the synonym/antonym tail. Omnia's Memory Stages may have this card
       play Example 1 or Example 2 there instead as the word gets stronger (its back audio);
       the template itself reads nothing from Omnia. */
    (function(){
        var played = false;
        function data(id){ return avFileOf(document.getElementById(id)); }
        function playFile(file, onEnded){
            var p = document.getElementById("dynPlayer");
            if (!p || !file) { if (onEnded) onEnded(); return; }
            p.onended = onEnded || null;
            var fake = document.createElement("button");
            fake.setAttribute("data-file", file);
            playNoTag(fake);
        }
        function run(){
            if (played) return; played = true;
            var second = data("bDef");
            if (second && !clipOn(clipOfFile(second, "def"))) second = "";   /* switched off: skip it */
            var first = (patOn() && data("bPat")) || data("bWord");
            // A beat between the definition / example and the synonym-antonym audio, so they don't run together.
            var tail = function(){ setTimeout(webTail, CFG.GAP_BEFORE_WEB_MS); };
            var webTail = function(){
                var q = webFiles();
                (function next(){ var f = q.shift(); if (!f) { omniaViAfter(); return; } playFile(f, function(){ setTimeout(next, CFG.GAP_BETWEEN_WEB_MS); }); })();
            };
            if (first) playFile(first, function(){ setTimeout(function(){ playFile(second, tail); }, CFG.GAP_AFTER_WORD_MS); });
            else playFile(second, tail);
        }
        avReplayWith(function(){ played = false; run(); });
        run();
    })();
</script>

<script>
(function(){
        /* One list item, "word (IPA) (Vietnamese): why", read into its parts. The parentheses are read as
           balanced groups, so a gloss may hold its own "(...)" or ":" (giữ (lời hứa)); the why starts at the
           first ":" after them. A lone group is the gloss when it has Vietnamese letters, the IPA otherwise.
           Returns null for text of another shape. */
        function omniaRelParse(text){
            var n = text.length, open = text.indexOf("("), colon = text.indexOf(":");
            var i = Math.min(open < 0 ? n : open, colon < 0 ? n : colon), word = text.slice(0, i).trim(), groups = [];
            while (i < n) {
                while (text.charAt(i) === " ") i++;
                if (text.charAt(i) !== "(") break;
                for (var j = i, depth = 0; j < n; j++) {
                    if (text.charAt(j) === "(") depth++;
                    else if (text.charAt(j) === ")" && --depth === 0) break;
                }
                if (j >= n) return null;
                groups.push(text.slice(i + 1, j).trim()); i = j + 1;
            }
            if (i < n && text.charAt(i) !== ":") return null;
            if (!word) return null;
            var vietnamese = /[àáạảãâầấậẩẫăằắặẳẵèéẹẻẽêềếệểễìíịỉĩòóọỏõôồốộổỗơờớợởỡùúụủũưừứựửữỳýỵỷỹđ]/i;
            var ipa = groups.length >= 2 || (groups.length && !vietnamese.test(groups[0])) ? groups[0] : "";
            var vi = groups.length >= 2 ? groups[1] : (groups.length && !ipa ? groups[0] : "");
            return { word: word, ipa: ipa, vi: vi, why: i < n ? text.slice(i + 1).trim() : "" };
        }
    omniaSayClean();
    document.querySelectorAll(".synExplained, .antSide").forEach(function(box){
        var rows = [];
        box.querySelectorAll("li").forEach(function(li){
            var text = (li.textContent || "").replace(/\s+/g, " ").trim();
            if (text) rows.push({ li: li, text: text, item: omniaRelParse(text) });
        });
        /* a table once one item is explained (a gloss or a why); an item that does not read is a plain row */
        if (!rows.some(function(r){ return r.item && (r.item.vi || r.item.why); })) {
            rows.forEach(function(r){ if (r.item) omniaSayIcon(r.li, r.item.word); });
            return;
        }
        var table = document.createElement("table");
        table.className = "synTable";
        rows.forEach(function(row){
            var text = row.text, item = row.item, tr = table.insertRow();
            if (!item) { var whole = tr.insertCell(); whole.className = "d"; whole.colSpan = 3; whole.textContent = text; return; }
            var w = tr.insertCell(); w.className = "w";
            var b = document.createElement("b"); b.textContent = item.word; w.appendChild(b); omniaSayIcon(w, item.word);
            if (item.ipa) {
                var ipa = document.createElement("span"); ipa.className = "ipaSmall";
                ipa.textContent = "/" + item.ipa + "/"; w.appendChild(ipa);
            }
            [[item.vi, "v"], [item.why, "d"]].forEach(function(cell){
                var td = tr.insertCell(); td.className = cell[1]; td.textContent = cell[0];
            });
        });
        if (box.querySelector("ul")) omniaDraw(box, table);
    });
})();
</script>
```

### mean2word

```html front
<script>
    /* ===== Settings: edit these to tune this card ===== */
    var CFG = {
        START_DELAY_MS: 150,    // the side waits this long before its first clip
        GAP_BEFORE_VI_MS: 500,  // definition → Vietnamese meaning
        AV_LEAD_IN_MS: 300,     // the short silence that wakes Bluetooth headphones
        AV_IDLE_MS: 5000,       // after this much quiet, that silence plays before the next clip
        AV_REPLAY_GAP_MS: 300   // two replays closer together than this play once
    };
    /* ===== end of settings ===== */
</script>
<div class="definition">{{#Definition (cloze)}}{{edit:Definition (cloze)}}{{/Definition (cloze)}}{{^Definition (cloze)}}{{edit:Definition}}{{/Definition (cloze)}}</div>
<div class="space"></div>
{{#Meaning (vi)}}
<div class="nghia">{{edit:Meaning (vi)}}</div>
<div class="space"></div>
{{/Meaning (vi)}}

{{type:Word}}

<div class="img">{{Image}}</div>

<audio id="dynPlayer" preload="auto"></audio>
{{#Definition (cloze audio)}}
<button class="btn-play-de" type="button" id="fDef"
        data-aud="dcloze" onclick="playNoTag(this);">Definition</button>
{{/Definition (cloze audio)}}
{{^Definition (cloze audio)}}{{#Definition (audio)}}
<button class="btn-play-de" type="button" id="fDef" data-fallback="1"
        data-aud="def" onclick="playNoTag(this);">Definition</button>
<span id="fWord" style="display:none">{{text:Word}}</span>
{{/Definition (audio)}}{{/Definition (cloze audio)}}
{{#Meaning (vi, audio)}}
<span id="fVi" data-aud="vi" style="display:none"></span>
{{/Meaning (vi, audio)}}

<script>
    /* Question side of Mean->Word: the definition (the hidden word is a soft beep), then about
       half a second later the Vietnamese meaning, chained on the side's player (see Audio below).
       No field reference may appear in a script: Anki renders it. */
    function frontFile(id){ return avFileOf(document.getElementById(id)); }
    function playFront(file, onEnded){
        var p = document.getElementById("dynPlayer");
        if (!p || !file) { if (onEnded) onEnded(); return; }
        p.onended = onEnded || null;
        var b = document.createElement("button");
        b.setAttribute("data-file", file);
        playNoTag(b);
    }
    function playFrontSide(){
        var def = frontFile("fDef"), b = document.getElementById("fDef");
        if (b && b.getAttribute("data-fallback") === "1") {
            /* no cloze version: the plain definition is only safe when it does not say the word */
            var w = ((document.getElementById("fWord") || {}).textContent || "").trim().toLowerCase();
            var d = ((document.querySelector(".definition") || {}).textContent || "").toLowerCase();
            if (w && d.indexOf(w.slice(0, Math.max(4, w.length - 2))) >= 0) def = "";
        }
        playFront(def, function(){
            setTimeout(function(){ playFront(frontFile("fVi"), null); }, CFG.GAP_BEFORE_VI_MS);
        });
    }
    setTimeout(function(){ avReplayWith(playFrontSide); playFrontSide(); }, CFG.START_DELAY_MS);
</script>
<div id="avAud" hidden>
    <span data-aud="dcloze">{{Definition (cloze audio)}}</span>
    <span data-aud="def">{{Definition (audio)}}</span>
    <span data-aud="vi">{{Meaning (vi, audio)}}</span>
</div>
<script>
    /* Audio. Each "(audio)" field holds an HTML5 <audio src> element; #avAud holds this side's ones,
       one span per role. Every clip plays through the one #dynPlayer, so the card plays in every
       Anki app, with Omnia or without. Bluetooth headphones sleep when idle: after CFG.AV_IDLE_MS of
       quiet, a short silence (CFG.AV_LEAD_IN_MS) plays first so they wake before the word. When the app
       blocks sound until a tap, the first button is marked and the first tap plays the side again.
       R replays the side (window.omniaReplay; Omnia calls it for Anki's own replay too).
       Never write a field reference in a script here: Anki renders it, even inside a comment. */
    function dbg(msg){
        var el = document.getElementById("dbg");
        if (el) el.textContent += msg + "\n";
    }
    function trim(s){ return (s || "").replace(/^\s+|\s+$/g, ""); }
    function avFile(role){
        var box = document.getElementById("avAud");
        if (!box || !role) return "";
        var spans = box.getElementsByTagName("span");
        for (var i = 0; i < spans.length; i++) {
            if (spans[i].getAttribute("data-aud") !== role) continue;
            var el = spans[i].getElementsByTagName("audio")[0] || spans[i].getElementsByTagName("source")[0];
            return el ? trim(el.getAttribute("src")) : "";
        }
        return "";
    }
    function avFileOf(el){
        return el && el.getAttribute ? trim(el.getAttribute("data-file") || avFile(el.getAttribute("data-aud"))) : "";
    }
    function avSilence(){
        if (window.avSilenceUri) return window.avSilenceUri;
        var rate = 8000, n = Math.round(rate * CFG.AV_LEAD_IN_MS / 1000), bytes = [];
        function u32(v){ bytes.push(v & 255, (v >> 8) & 255, (v >> 16) & 255, (v >>> 24) & 255); }
        function u16(v){ bytes.push(v & 255, (v >> 8) & 255); }
        function text(s){ for (var i = 0; i < s.length; i++) bytes.push(s.charCodeAt(i)); }
        text("RIFF"); u32(36 + n); text("WAVEfmt "); u32(16); u16(1); u16(1); u32(rate); u32(rate); u16(1); u16(8);
        text("data"); u32(n);
        for (var i = 0; i < n; i++) bytes.push(128);
        var bin = "";
        for (var j = 0; j < bytes.length; j++) bin += String.fromCharCode(bytes[j]);
        window.avSilenceUri = "data:audio/wav;base64," + (typeof btoa === "function" ? btoa(bin) : "");
        return window.avSilenceUri;
    }
    function avLast(set){
        try {
            if (set) sessionStorage.setItem("avLast", String(Date.now()));
            return Number(sessionStorage.getItem("avLast") || 0);
        } catch(e) {
            if (set) window.avLastAt = Date.now();
            return window.avLastAt || 0;
        }
    }
    function avBlocked(){
        var first = document.querySelector("button[data-aud]");
        if (first) first.classList.add("avTap");
        if (window.avWaitTap) return;
        window.avWaitTap = true;
        document.addEventListener("pointerdown", function tap(e){
            document.removeEventListener("pointerdown", tap, true);
            window.avWaitTap = false;
            var marked = document.querySelector(".avTap");
            if (marked) marked.classList.remove("avTap");
            var t = e && e.target, onButton = t && t.closest && t.closest("button");
            if (!onButton && typeof window.omniaReplay === "function") window.omniaReplay();
        }, true);
    }
    function avStart(p, url){
        try { p.pause(); } catch(e){}
        try { p.currentTime = 0; } catch(e){}
        p.src = url;
        try { p.load(); } catch(e){}
        avLast(true);
        var prom = null;
        try { prom = p.play(); } catch(e) { dbg("play threw: " + e); return; }
        if (!prom || !prom.catch) return;
        prom.catch(function(err){
            dbg("play rejected: " + err);
            if (err && err.name === "NotAllowedError") { p.onended = null; avBlocked(); return; }
            if (url.charAt(0) === "/" || url.indexOf("data:") === 0) return;
            p.src = "/" + url;   /* some apps resolve media from the root */
            try { p.load(); } catch(e2){}
            try { var again = p.play(); if (again && again.catch) again.catch(function(){}); } catch(e3){}
        });
    }
    function playNoTag(btn){
        var file = avFileOf(btn), p = document.getElementById("dynPlayer");
        if (!file || !p) { dbg("nothing to play"); return; }
        var lead = p.onended && p.onended.avLeadIn;
        if (lead) p.onended = lead.then;   /* a clip asked for during the lead-in replaces it */
        if (Date.now() - avLast(false) <= CFG.AV_IDLE_MS) { avStart(p, file); return; }
        var then = p.onended, wake = function(){ p.onended = then; avStart(p, file); };
        wake.avLeadIn = { then: then };
        p.onended = wake;
        avStart(p, avSilence());
    }
    function avReplayWith(run){
        var last = -1e12;
        window.omniaReplay = function(){
            var now = Date.now();
            if (now - last < CFG.AV_REPLAY_GAP_MS) return;
            last = now;
            var p = document.getElementById("dynPlayer");
            if (p) { p.onended = null; try { p.pause(); } catch(e){} }
            run();
        };
        if (window.avKeys) return;
        window.avKeys = true;
        document.addEventListener("keydown", function(e){
            if (e.ctrlKey || e.metaKey || e.altKey || (e.key !== "r" && e.key !== "R")) return;
            var t = e.target || {}, tag = String(t.tagName || "").toUpperCase();
            if (tag === "INPUT" || tag === "TEXTAREA" || t.isContentEditable || (t.closest && t.closest("[contenteditable]"))) return;
            if (typeof window.omniaReplay === "function") window.omniaReplay();
        });
    }
</script>
```

```html back
<script>
    /* ===== Settings: edit these to tune this card ===== */
    var CFG = {
        DECAY: 1 / 2,                // each word down the ≈/≠ list is this times as likely as the one above
        REPEAT: 0.025,               // a word shown often comes up a little less (this much per earlier showing)
        START_DELAY_MS: 150,         // the side waits this long before its first clip
        GAP_BEFORE_PATTERN_MS: 300,  // word → usage pattern, when Pattern is on
        CUE_REVEAL_MS: 1500,         // the ≈/≠ cues show their whole word after this long
        HINT_DELAY_SECONDS: 2,       // the Vietnamese meaning's hint opens after this many seconds
        AV_LEAD_IN_MS: 300,          // the short silence that wakes Bluetooth headphones
        AV_IDLE_MS: 5000,            // after this much quiet, that silence plays before the next clip
        AV_REPLAY_GAP_MS: 300        // two replays closer together than this play once
    };
    /* ===== end of settings ===== */
</script>
<script>
    /* A small speaker after a word (omniaSayIcon): a tap says the word. Omnia, when it is there, makes
       a sound that does not exist yet and says when it is ready ("omnia:word-sound"); without Omnia the
       file plays if the collection has it. The speaker is drawn by the styling, so it adds no text. */
    window.omniaSaying = null;          /* the speaker waiting for its sound */
    function omniaSayPlay(btn, file){
        var p = document.getElementById("dynPlayer");
        window.omniaSaying = null;
        btn.classList.remove("making");
        if (!file || !p) return;
        p.onended = null;
        btn.setAttribute("data-file", file);
        playNoTag(btn);
    }
    function omniaSay(btn, word){
        var file = omniaSoundName(word), old = window.omniaSaying;
        if (old) old.btn.classList.remove("making");
        window.omniaSaying = null;
        if (typeof pycmd !== "function") { omniaSayPlay(btn, file); return; }
        var ask = { btn: btn, word: word };
        window.omniaSaying = ask;
        pycmd("omnia:" + JSON.stringify({ plugin: "word_sound", op: "say", data: { text: word, lang: "en" } }), function(got){
            if (window.omniaSaying !== ask) return;       /* another word was asked for since */
            if (!got || typeof got !== "object") { omniaSayPlay(btn, file); return; }
            if (got.making) { btn.classList.add("making"); return; }
            omniaSayPlay(btn, got.file);
        });
    }
    /* A phrase as it is said: "call (up) to mind + So/Sth" is "call up to mind someone or something".
       "So" is someone after another word or before a "/"; the word so opens a phrase ("So far so good")
       or stands before a capital ("Not So Fast"). */
    function omniaPhrase(text){
        return text.replace(/[()+]/g, " ").replace(/\b[Ss]th\b/g, "something").replace(/\b[Ss]b\b/g, "someone")
                   .replace(/\bSo\b(?!-|\s+[A-Z])(\s*\/)?/g, function(so, slash, at, all){
                       return slash || all.slice(0, at).trim() ? "someone" + (slash || "") : so;
                   })
                   .replace(/\s*\/\s*/g, " or ").replace(/\s+/g, " ").trim();
    }
    function omniaSayIcon(host, word){
        if (!host || !word) return;
        var btn = document.createElement("button");
        btn.type = "button"; btn.className = "sayWord"; btn.title = "Listen"; btn.omniaSays = word;
        btn.setAttribute("aria-label", "Listen: " + word);
        btn.setAttribute("contenteditable", "false");
        /* the box is editable in place: a tap on the speaker must not open it for editing */
        btn.addEventListener("mousedown", function(e){ if (e && e.preventDefault) { e.preventDefault(); e.stopPropagation(); } });
        btn.addEventListener("click", function(e){
            if (e && e.preventDefault) { e.preventDefault(); e.stopPropagation(); }
            omniaSay(btn, word);
        });
        host.appendChild(btn);
    }
    /* A speaker is never part of a field. "Edit Field During Review" saves all that is inside the box when
       the box loses the focus, so the box's speakers are out of it from the moment it gets the focus until
       it is saved. One that is in the field's own text (it says no word) goes before the lists are drawn. */
    function omniaSayClean(){
        document.querySelectorAll(".sayWord").forEach(function(btn){
            if (btn.omniaSays) return;
            var box = btn.parentNode;
            while (box && box.getAttribute && box.getAttribute("contenteditable") !== "true") box = box.parentNode;
            if (box && box.getAttribute) box.omniaMended = true;             /* saved without it the next time the box is left */
            btn.parentNode.removeChild(btn);
        });
    }
    /* A table is only how a list looks. It stands in for the field's own lines, which are kept with it. */
    function omniaDraw(box, table){
        var list = box.querySelector("ul"), holder = list ? list.parentNode : box.querySelector("[contenteditable]") || box;
        table.omniaOwn = list ? [list] : Array.prototype.slice.call(holder.childNodes || holder.children);
        holder.insertBefore(table, table.omniaOwn[0] || null);
        table.omniaOwn.forEach(function(node){ holder.removeChild(node); });
    }
    function omniaText(box){ return typeof box.innerHTML === "string" ? box.innerHTML : box.textContent; }
    /* The box holds the field's own lines from the moment it gets the focus until it is saved. */
    function omniaTablesOut(box){
        var out = box.omniaTablesOut = box.omniaTablesOut || [];
        box.querySelectorAll("table").forEach(function(table){
            if (!table.omniaOwn) return;
            var host = table.parentNode;
            table.omniaOwn.forEach(function(node){ host.insertBefore(node, table); });
            host.removeChild(table);
            out.push(table);
        });
        if (out.length && box.omniaOwnText === undefined) box.omniaOwnText = omniaText(box);
    }
    function omniaTablesBack(box){
        var out = box.omniaTablesOut || [], same = omniaText(box) === box.omniaOwnText;
        box.omniaTablesOut = []; box.omniaOwnText = undefined;
        if (!same) return;                               /* edited lines: their table comes with the next drawing */
        out.forEach(function(table){
            var first = table.omniaOwn[0];
            if (first && first.parentNode) first.parentNode.insertBefore(table, first);
            table.omniaOwn.forEach(function(node){ if (node.parentNode) node.parentNode.removeChild(node); });
        });
    }
    function omniaSayOut(box){
        var out = box.omniaSaysOut = box.omniaSaysOut || [];
        box.querySelectorAll(".sayWord").forEach(function(btn){
            var host = btn.parentNode, next = btn.nextSibling;
            host.removeChild(btn);
            btn.classList.remove("making");
            if (btn.omniaSays) out.push({ btn: btn, host: host, next: next, line: host.textContent });
        });
    }
    function omniaSayBack(box){
        var out = box.omniaSaysOut || [];
        box.omniaSaysOut = [];
        out.forEach(function(it){
            /* a line that was edited may hold another word: its speaker comes with the next drawing */
            if (!box.contains(it.host) || it.host.textContent !== it.line) return;
            it.host.insertBefore(it.btn, it.next && it.next.parentNode === it.host ? it.next : null);
        });
    }
    if (!window.omniaSayReady) {
        window.omniaSayReady = true;
        /* on the way down to the box, so before any listener of the box itself reads it */
        ["focus", "blur"].forEach(function(type){
            document.addEventListener(type, function(e){
                var box = e.target;
                if (!box || !box.getAttribute || box.getAttribute("contenteditable") !== "true") return;
                omniaTablesOut(box);
                omniaSayOut(box);
                if (type === "focus") { if (box.omniaEntered === undefined) box.omniaEntered = omniaText(box); return; }
                /* entered and left as it was: nothing to save, so nothing is written again after it */
                if (box.omniaEntered === omniaText(box) && !box.omniaMended) e.stopImmediatePropagation();
                else box.omniaEntered = omniaText(box);
                box.omniaMended = false;
                setTimeout(function(){
                    if (document.activeElement === box) return;       /* only the window lost the focus */
                    box.omniaEntered = undefined;
                    omniaSayBack(box);
                    omniaTablesBack(box);
                }, 0);
            }, true);
        });
        window.addEventListener("omnia:word-sound", function(e){
            var ask = window.omniaSaying, d = (e && e.detail) || {};
            if (!ask || d.text !== ask.word) return;
            if (ask.btn.isConnected === false) { window.omniaSaying = null; return; }   /* the card has gone */
            omniaSayPlay(ask.btn, d.file);
        });
    }
</script>
<div class="topGrid v3">
    <div class="sideBlock leftBlock"><div class="sideInner">
        <div class="sideCell synCell">
            {{#Synonyms}}
                <div class="therasus sideBox synSide synExplained">{{edit:Synonyms}}</div>
            {{/Synonyms}}
        </div>
    </div></div>

    <div class="centerCol">
        <div class="word word--typed">{{type:Word}}</div>
        <div class="spaceSmall"></div>

        {{#Word (part of speech)}}
            <span class="class compact">{{Word (part of speech)}}</span>
        {{/Word (part of speech)}}
        <span class="ipa compact2">{{Word (ipa)}}</span>
        {{#Word (pattern)}}
            <div class="pattern">{{edit:Word (pattern)}}</div>
        {{/Word (pattern)}}

        {{#Synonyms}}
        <div id="relLists" hidden><div class="rlSyn">{{Synonyms}}</div><div class="rlAnt">{{Antonyms}}</div></div>
<div class="webLine" id="webLine">
            <span class="wl wlSyn"><b>≈</b> <span class="wlW" data-w=""></span> <i></i></span>
            {{#Antonyms}}<span class="wl wlAnt"><b>≠</b> <span class="wlW" data-w=""></span> <i></i></span>{{/Antonyms}}
            <span id="wlSynA" data-aud="syn" hidden></span>
            <span id="wlAntA" data-aud="ant" hidden></span>
        </div>
        {{/Synonyms}}
<script>
    /* One synonym / antonym pair per review: a new card shows the closest synonym and the closest
       antonym, later reviews draw from the note's lists, the closer words more often.
       A rotated word's audio is the shared file _omnia_tts_<word>.mp3 (silent if it is not made yet). */
    /* The file of a word's sound, by the one rule all of Omnia names it with: lowercase, each run of
       spaces one "_", what a file name cannot hold left out, at most 120 bytes. The spaces are written
       out where a script and Omnia count different characters as one. */
    function omniaSoundName(word){
        var name = String(word || "").toLowerCase().replace(/[\s\x1c-\x1f\x85\ufeff]+/g, " ").trim();
        if (name.normalize) name = name.normalize("NFC");
        name = name.replace(/ /g, "_").replace(/[\[\]<>:"\/?*^\\|\x00-\x1f\x7f]/g, "");
        var chars = Array.from(name);
        while (chars.length && unescape(encodeURIComponent(chars.join(""))).length > 105) chars.pop();
        return chars.length ? "_omnia_tts_" + chars.join("") + ".mp3" : "";
    }
/* Random, overlapping walk through a word's synonyms (or antonyms). Deterministic per (card, review),
       so the question and answer sides agree; each review replays the earlier ones to know what was seen. */
    /* One list item, "word (IPA) (Vietnamese): why", read into its parts. The parentheses are read as
       balanced groups, so a gloss may hold its own "(...)" or ":" (giữ (lời hứa)); the why starts at the
       first ":" after them. A lone group is the gloss when it has Vietnamese letters, the IPA otherwise.
       Returns null for text of another shape. */
    function omniaRelParse(text){
        var n = text.length, open = text.indexOf("("), colon = text.indexOf(":");
        var i = Math.min(open < 0 ? n : open, colon < 0 ? n : colon), word = text.slice(0, i).trim(), groups = [];
        while (i < n) {
            while (text.charAt(i) === " ") i++;
            if (text.charAt(i) !== "(") break;
            for (var j = i, depth = 0; j < n; j++) {
                if (text.charAt(j) === "(") depth++;
                else if (text.charAt(j) === ")" && --depth === 0) break;
            }
            if (j >= n) return null;
            groups.push(text.slice(i + 1, j).trim()); i = j + 1;
        }
        if (i < n && text.charAt(i) !== ":") return null;
        if (!word) return null;
        var vietnamese = /[àáạảãâầấậẩẫăằắặẳẵèéẹẻẽêềếệểễìíịỉĩòóọỏõôồốộổỗơờớợởỡùúụủũưừứựửữỳýỵỷỹđ]/i;
        var ipa = groups.length >= 2 || (groups.length && !vietnamese.test(groups[0])) ? groups[0] : "";
        var vi = groups.length >= 2 ? groups[1] : (groups.length && !ipa ? groups[0] : "");
        return { word: word, ipa: ipa, vi: vi, why: i < n ? text.slice(i + 1).trim() : "" };
    }
    function omniaRelWalk(list, seedText, reps){
        /* The chip word (shown as ≈ / ≠ and spoken) is drawn over the whole list with weight
           CFG.DECAY^index / (1 + CFG.REPEAT * shown), shown = how many earlier reviews picked that word.
           DECAY: the closer the word, the likelier; each step down halves the chance, so five
           fresh words come up about 52 %, 26 %, 13 %, 6 % and 3 %. REPEAT: a word shown often comes up
           a little less: had the first word been shown 4 times and the others never, its weight drops
           to 1/1.1 and the five read 49 / 27 / 14 / 7 / 3 %. The earlier draws are replayed from the same seeds,
           so every side agrees with no storage. Review 0 (a new card) shows the closest one. */
        function hash(s){ var h = 2166136261 >>> 0; for (var i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 16777619) >>> 0; } return h; }
        function rng(seed){ return function(){ seed |= 0; seed = seed + 0x6D2B79F5 | 0; var t = Math.imul(seed ^ seed >>> 15, 1 | seed); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
        function weighted(items, rand){   /* closer words (earlier in the list) are a bit more likely */
            var w = items.map(function(it){ return 1 / (1 + 0.35 * list.indexOf(it)); }), sum = w.reduce(function(a, b){ return a + b; }, 0), x = rand() * sum;
            for (var i = 0; i < items.length; i++) { x -= w[i]; if (x <= 0) return items[i]; }
            return items[items.length - 1];
        }
        var seen = [], prev = [], answers = [], fresh = null;
        for (var r = 0; r <= reps; r++) {
            var rand = rng(hash(seedText + "|" + r)), unseen = list.filter(function(w){ return seen.indexOf(w) < 0; });
            answers = []; fresh = null;
            if (r === 0 || (unseen.length && rand() < 0.55)) { fresh = weighted(unseen.length ? unseen : list, rand); }
            if (prev.length) answers.push(prev[Math.floor(rand() * prev.length)]);          /* always one word from last time */
            if (fresh && answers.indexOf(fresh) < 0) answers.push(fresh);
            if (!fresh && !prev.length) answers.push(weighted(list, rand));
            /* more earlier words, by chance: none 40 %, one more 35 %, two more 25 % (at most 4 in all) */
            var others = seen.filter(function(w){ return answers.indexOf(w) < 0; });
            var x = rand(), extra = x < 0.40 ? 0 : (x < 0.75 ? 1 : 2);
            while (extra-- > 0 && others.length && answers.length < 4) {
                answers.push(others.splice(Math.floor(rand() * others.length), 1)[0]);
            }
            if (fresh && seen.indexOf(fresh) < 0) seen.push(fresh);
            prev = answers;
        }
        /* odds: this review's draw, word by word: its chance, how many earlier reviews showed it,
           and whether it is the one drawn (the ⓘ beside the chip lists them) */
        var chip = list[0], shown = list.map(function(){ return 0; }), odds = [];
        for (var cr = 0; cr <= reps; cr++) {
            var at = 0, cw = list.map(function(_, i){ return i ? 0 : 1; });
            if (cr > 0 && list.length > 1) {
                var draw = rng(hash(seedText + "|chip|" + cr));
                cw = list.map(function(_, i){ return Math.pow(CFG.DECAY, i) / (1 + CFG.REPEAT * shown[i]); });
                var cx = draw() * cw.reduce(function(a, b){ return a + b; }, 0);
                for (at = 0; at < list.length - 1; at++) { cx -= cw[at]; if (cx <= 0) break; }
            }
            if (cr === reps) {
                var total = cw.reduce(function(a, b){ return a + b; }, 0);
                odds = list.map(function(w, i){ return { word: w, p: cw[i] / total, shown: shown[i], drawn: i === at }; });
            }
            chip = list[at]; shown[at]++;
        }
        /* the quiz takes the chip word as its answer, so it is always one of the right answers */
        if (chip && answers.indexOf(chip) < 0) answers = [chip].concat(answers).slice(0, 4);
        return { answers: answers, fresh: fresh, seen: seen, chip: chip, odds: odds };
    }
    window.omniaRelPick = window.omniaRelPick || function(kind){
        var box = document.getElementById("relLists");
        if (!box) return null;
        function entries(sel){
            var out = [];
            box.querySelectorAll(sel + " li").forEach(function(li){
                var t = (li.textContent || "").replace(/\s+/g, " ").trim();
                var w = t.replace(/\s*[(:].*$/, "").trim();
                if (w) out.push(w);
            });
            return out;
        }
        function gloss(sel, word){
            var vi = "";
            box.querySelectorAll(sel + " li").forEach(function(li){
                var item = omniaRelParse((li.textContent || "").replace(/\s+/g, " ").trim());
                if (item && !vi && item.word.toLowerCase() === word.toLowerCase()) vi = item.vi;
            });
            return vi;
        }
        var list = entries(kind === "syn" ? ".rlSyn" : ".rlAnt");
        if (!list.length) return null;
        var mm = window.omniaCard || {};
        var reps = (typeof mm.reps === "number") ? mm.reps : Math.floor(Date.now() / 864e5) % 50;
        var seed = String(mm.card_id || (document.querySelector(".wwHead, .word") || {}).textContent || "") + "|" + kind;
        var walk = omniaRelWalk(list, seed, reps), word = walk.chip;
        return { word: word, vi: gloss(kind === "syn" ? ".rlSyn" : ".rlAnt", word), all: list, answers: walk.answers,
                 odds: walk.odds, audio: omniaSoundName(word) };
    };
    /* A small ⓘ at the end of host (a chip's Vietnamese): hover, or tap, shows every word of the
       list with its chance this review, how many earlier reviews showed it, and ▸ on the one drawn.
       A tap on it stays on it: the chip around it never sees the click. */
    function omniaOddsTip(host, sign, pick){
        if (!host || !pick || !pick.odds || !pick.odds.length) return;
        var old = host.querySelector(".oddsI");
        if (old) old.parentNode.removeChild(old);
        function cell(parent, cls, text){
            var c = document.createElement("span");
            c.className = cls; c.textContent = text; parent.appendChild(c); return c;
        }
        var btn = document.createElement("span"), tip = document.createElement("span");
        btn.className = "oddsI"; btn.setAttribute("role", "button"); btn.setAttribute("tabindex", "0");
        btn.setAttribute("aria-label", "chance of each word");
        cell(btn, "oddsMark", "ⓘ");
        tip.className = "oddsTip";
        cell(tip, "oddsHead", sign + " chance of each word (this review)");
        pick.odds.forEach(function(o, n){
            var cls = o.drawn ? " drawn" : "";
            cell(tip, "oddsN" + cls, (o.drawn ? "▸ " : "") + (n + 1) + ".");
            cell(tip, "oddsW" + cls, o.word);
            cell(tip, "oddsP" + cls, Math.round(o.p * 100) + "%");
            cell(tip, "oddsS" + cls, "· shown " + o.shown + "×");
        });
        btn.appendChild(tip);
        btn.addEventListener("click", function(e){ if (e && e.stopPropagation) e.stopPropagation(); btn.classList.toggle("open"); });
        host.appendChild(btn);
    }
</script>
<script>
    (function(){
        [["syn", ".wlSyn", "wlSynA"], ["ant", ".wlAnt", "wlAntA"]].forEach(function(k){
            var pick = window.omniaRelPick && window.omniaRelPick(k[0]);
            var el = document.querySelector("#webLine " + k[1]);
            if (!pick || !el) return;
            var orig = (el.querySelector(".wlW") || {}).getAttribute ? el.querySelector(".wlW").getAttribute("data-w") : "";
            if (pick.word === orig) return;
            var w = el.querySelector(".wlW"), vi = el.querySelector("i");
            if (w) { w.setAttribute("data-w", pick.word); w.textContent = pick.word; }
            if (vi) { vi.textContent = pick.vi; omniaOddsTip(vi, k[0] === "syn" ? "≈" : "≠", pick); }
            var a = document.getElementById(k[2]);
            if (a && pick.audio) a.setAttribute("data-file", pick.audio);
        });
    })();
</script>


        <div class="spaceSmall"></div>

        {{#Definition}}
            <div class="definition">{{edit:Definition}}</div>
            <div class="space"></div>
        {{/Definition}}

        {{#Meaning (vi)}}
            <div class="nghia" id="vn-def-list">{{edit:hint:Meaning (vi)}}</div>
            <script>
                /* The first meaning is the main one: bold + underline it, unless the field
                   already marks one. Plain card JS, so it works without Omnia too. */
                (function(){
                    try {
                        var box = document.getElementById("vn-def-list");
                        if (!box || box.querySelector("b, u, strong")) return;
                        var walker = document.createTreeWalker(box, NodeFilter.SHOW_TEXT), node;
                        while ((node = walker.nextNode())) {
                            if (node.parentNode.closest && node.parentNode.closest("a")) continue;
                            var text = node.nodeValue, m = text.match(/^(\s*)([^,;]*[^,;\s])/);
                            if (!m) continue;
                            var b = document.createElement("b"), u = document.createElement("u");
                            u.textContent = m[2];
                            b.appendChild(u);
                            node.nodeValue = m[1];
                            node.parentNode.insertBefore(b, node.nextSibling);
                            b.parentNode.insertBefore(document.createTextNode(text.slice(m[0].length)), b.nextSibling);
                            break;
                        }
                    } catch (e) {}
                })();
            </script>
        {{/Meaning (vi)}}

        <div class="btnRow">
            <audio id="dynPlayer" preload="auto"></audio>
            {{#Word (audio)}}
                <button class="btn-play" type="button" id="bWord"
                        data-aud="word" onclick="playNoTag(this);">Audio</button>
            {{/Word (audio)}}
            {{#Word (pattern audio)}}
                <button class="btn-play-pat" type="button" id="bPat"
                        data-aud="pat" aria-pressed="false" title="Read the usage pattern in the autoplay (on/off)" onclick="togglePatAudio(this);">Pattern</button>
            {{/Word (pattern audio)}}
            {{#Definition (audio)}}
                <button class="btn-play-de" type="button" id="bDef"
                        data-aud="def" onclick="playNoTag(this);">Definition</button>
            {{/Definition (audio)}}
            {{#Example 1 (audio)}}
                <button class="btn-play1" type="button" id="bEg1"
                        data-aud="eg1" onclick="playNoTag(this);">E.g1</button>
            {{/Example 1 (audio)}}
        </div>
    </div>

    <div class="sideBlock rightBlock"><div class="sideInner">
        <div class="sideCell antCell">
            {{#Antonyms}}
                <div class="therasus sideBox antSide">{{edit:Antonyms}}</div>
            {{/Antonyms}}
        </div>
    </div></div>
</div>

<div class="egGrid v3">
    <div class="egCol leftEg">
        {{#Example 1}}<div class="example1">{{edit:Example 1}}</div>{{/Example 1}}
        {{#Example 1 (vi)}}<div class="example exampleVN">{{edit:Example 1 (vi)}}</div>{{/Example 1 (vi)}}
        {{#Word (family)}}
            <div class="gapAfterVN"></div>
            <div class="extraBox wfBox famSide">{{edit:Word (family)}}</div>
        {{/Word (family)}}
    </div>

    <div class="egCol midEg">
        <div class="img">{{Image}}</div>
    </div>

    <div class="egCol rightEg">
        {{#Example 2}}<div class="example1">{{edit:Example 2}}</div>{{/Example 2}}
        {{#Example 2 (vi)}}<div class="example exampleVN">{{edit:Example 2 (vi)}}</div>{{/Example 2 (vi)}}
        {{#Phrasal Verb}}
            <div class="gapAfterVN"></div>
            <div class="extraBox pvBox pvList">{{edit:Phrasal Verb}}</div>
        {{/Phrasal Verb}}
        <div class="gapAfterVN"></div>
        <div class="noteLow noteRight">
            <button type="button" class="noteBtn hidden" title="Add a note">📝 Note</button>
            <div class="noteBox"><div class="noteTitle">Note</div>{{edit:Note}}</div>
        </div>
    </div>
</div>

<script>
/* Word family and Phrasal Verb as tables. A box's lines are its list items (or its plain lines).
   Word family: part of speech (one pill for a run of rows with the same label) | the word, its IPA
   under it | the Vietnamese; "Label: word (IPA) (vi)", the IPA being the group with IPA letters or
   stress marks, any part but the word missing. Phrasal Verb: the phrase | its meaning, split at the
   first ":" outside brackets. A line that does not read is a plain row; a box with no line is hidden. */
(function(){
    function clean(t){ return (t || "").replace(/\s+/g, " ").trim(); }
    function lines(box){
        var out = [], items = box.querySelectorAll("li");
        if (items.length) {
            items.forEach(function(li){ out.push(li.textContent); });
        } else {
            var cur = "";
            (function walk(node){
                var kids = node.childNodes || node.children || [];
                for (var i = 0; i < kids.length; i++) {
                    var k = kids[i], tag = String(k.tagName || "").toUpperCase();
                    if (k.nodeType === 3 || tag === "#TEXT") { cur += k.textContent; continue; }
                    if (tag === "BR") { out.push(cur); cur = ""; continue; }
                    var block = /^(DIV|P|UL|OL|LI)$/.test(tag);
                    if (block) { out.push(cur); cur = ""; }
                    walk(k);
                    if (block) { out.push(cur); cur = ""; }
                }
            })(box);
            out.push(cur);
        }
        return out.map(clean).filter(function(t){ return !!t; });
    }
    function splitColon(text){   /* [before, after] at the first ":" outside brackets; null if they do not close */
        for (var i = 0, depth = 0; i < text.length; i++) {
            var c = text.charAt(i);
            if (c === "(") depth++;
            else if (c === ")") { if (--depth < 0) return null; }
            else if (c === ":" && depth === 0) return [clean(text.slice(0, i)), clean(text.slice(i + 1))];
        }
        return depth === 0 ? [text, ""] : null;
    }
    function pieces(text){       /* split at "," or ";" outside brackets */
        var out = [], depth = 0, start = 0;
        for (var i = 0; i < text.length; i++) {
            var c = text.charAt(i);
            if (c === "(") depth++;
            else if (c === ")") depth--;
            else if ((c === "," || c === ";") && depth === 0) { out.push(text.slice(start, i)); start = i + 1; }
        }
        out.push(text.slice(start));
        return out.map(clean).filter(function(t){ return !!t; });
    }
    var IPA = /[ˈˌəɚɝɛɪʊʌɑɔæθðŋʃʒː]/;
    function entry(text){        /* "word (IPA) (vi)", or null */
        var open = text.indexOf("("), word = clean(open < 0 ? text : text.slice(0, open)), ipa = "", vi = "";
        if (!word) return null;
        for (var i = open; i >= 0 && i < text.length; ) {
            if (text.charAt(i) === " ") { i++; continue; }
            if (text.charAt(i) !== "(") return null;
            for (var j = i, depth = 0; j < text.length; j++) {
                if (text.charAt(j) === "(") depth++;
                else if (text.charAt(j) === ")" && --depth === 0) break;
            }
            if (j >= text.length) return null;
            var group = clean(text.slice(i + 1, j));
            if (!ipa && IPA.test(group)) ipa = group.replace(/^\/|\/$/g, ""); else if (!vi) vi = group;
            else if (!ipa && /^[a-z]+$/.test(vi)) { ipa = vi; vi = group; }   /* "(krik) (con lạch)": a sound written in plain letters */
            i = j + 1;
        }
        return { word: word, ipa: ipa, vi: vi };
    }
    function plainRow(tr, text, span){ var td = tr.insertCell(); td.className = "d"; td.colSpan = span; td.textContent = text; }
    function bold(td, text){ var b = document.createElement("b"); b.textContent = text; td.appendChild(b); }
    omniaSayClean();
    document.querySelectorAll(".famSide").forEach(function(box){
        var rows = [];
        lines(box).forEach(function(text){
            var parts = splitColon(text), label = "", rest = text;
            if (parts && parts[1] && /^[A-Za-z]+( [A-Za-z]+)?$/.test(parts[0])) { label = parts[0].toLowerCase(); rest = parts[1]; }
            var got = parts ? pieces(rest).map(entry) : [];
            if (!got.length || got.some(function(e){ return !e; })) { rows.push({ text: text }); return; }
            got.forEach(function(e){ rows.push({ label: label, entry: e }); });
        });
        if (!rows.length) { box.style.display = "none"; return; }
        function same(a, b){ return a && b && a.entry && b.entry && a.label === b.label; }
        var table = document.createElement("table");
        table.className = "synTable famTable";
        rows.forEach(function(row, n){
            var tr = table.insertRow();
            if (!row.entry) { plainRow(tr, row.text, 3); return; }
            if (!same(rows[n - 1], row)) {
                var span = 1;
                while (same(rows[n + span], row)) span++;
                var p = tr.insertCell(); p.className = "p"; p.rowSpan = span;
                if (row.label) { var pill = document.createElement("span"); pill.className = "famPill"; pill.textContent = row.label; p.appendChild(pill); }
            }
            var w = tr.insertCell(); w.className = "w";
            bold(w, row.entry.word); omniaSayIcon(w, row.entry.word);
            if (row.entry.ipa) { var ipa = document.createElement("span"); ipa.className = "ipaSmall"; ipa.textContent = "/" + row.entry.ipa + "/"; w.appendChild(ipa); }
            var v = tr.insertCell(); v.className = "v"; v.textContent = row.entry.vi;
        });
        omniaDraw(box, table);
    });
    document.querySelectorAll(".pvList").forEach(function(box){
        var rows = lines(box);
        if (!rows.length) { box.style.display = "none"; return; }
        var table = document.createElement("table");
        table.className = "synTable pvTable";
        rows.forEach(function(text){
            var tr = table.insertRow(), parts = splitColon(text);
            if (!parts) { plainRow(tr, text, 2); return; }
            var w = tr.insertCell(); w.className = "w"; bold(w, parts[0]);
            omniaSayIcon(w, omniaPhrase(parts[0]));
            var d = tr.insertCell(); d.className = "d"; d.textContent = parts[1];
        });
        omniaDraw(box, table);
    });
})();
</script>

<script>
/* Note: an empty note folds into a button; pressing it opens the box and puts the cursor in it.
   A note with text shows a box just tall enough for it. Editing and saving is done by the
   "Edit Field During Review" add-on (the Note field becomes contenteditable, saved on blur).
   Never write a field reference in a script here: Anki renders it, even inside a comment. */
(function(){
    var box = document.querySelector(".noteBox"), btn = document.querySelector(".noteBtn");
    if (!box || !btn) return;
    function editor(){ return box.querySelector("[contenteditable]"); }
    function empty(){
        var ed = editor(), title = box.querySelector(".noteTitle");
        var t = ed ? ed.textContent : box.textContent.replace(title ? title.textContent : "", "");
        return !(t || "").replace(/\s+/g, "").length;
    }
    function fold(){
        if (empty()) { box.classList.add("collapsed"); btn.classList.remove("hidden"); }
    }
    btn.addEventListener("click", function(){
        box.classList.remove("collapsed"); btn.classList.add("hidden");
        var ed = editor();
        if (ed) { ed.focus(); }
    });
    box.addEventListener("focusout", function(){ setTimeout(fold, 80); });
    fold();
})();
</script>


<div id="avAud" hidden>
    <span data-aud="word">{{Word (audio)}}</span>
    <span data-aud="pat">{{Word (pattern audio)}}</span>
    <span data-aud="def">{{Definition (audio)}}</span>
    <span data-aud="eg1">{{Example 1 (audio)}}</span>
    <span data-aud="syn">{{Relation (synonym audio)}}</span>
    <span data-aud="ant">{{Relation (antonym audio)}}</span>
</div>
<script>
    /* Audio. Each "(audio)" field holds an HTML5 <audio src> element; #avAud holds this side's ones,
       one span per role. Every clip plays through the one #dynPlayer, so the card plays in every
       Anki app, with Omnia or without. Bluetooth headphones sleep when idle: after CFG.AV_IDLE_MS of
       quiet, a short silence (CFG.AV_LEAD_IN_MS) plays first so they wake before the word. When the app
       blocks sound until a tap, the first button is marked and the first tap plays the side again.
       R replays the side (window.omniaReplay; Omnia calls it for Anki's own replay too).
       Never write a field reference in a script here: Anki renders it, even inside a comment. */
    function dbg(msg){
        var el = document.getElementById("dbg");
        if (el) el.textContent += msg + "\n";
    }
    function trim(s){ return (s || "").replace(/^\s+|\s+$/g, ""); }
    function avFile(role){
        var box = document.getElementById("avAud");
        if (!box || !role) return "";
        var spans = box.getElementsByTagName("span");
        for (var i = 0; i < spans.length; i++) {
            if (spans[i].getAttribute("data-aud") !== role) continue;
            var el = spans[i].getElementsByTagName("audio")[0] || spans[i].getElementsByTagName("source")[0];
            return el ? trim(el.getAttribute("src")) : "";
        }
        return "";
    }
    function avFileOf(el){
        return el && el.getAttribute ? trim(el.getAttribute("data-file") || avFile(el.getAttribute("data-aud"))) : "";
    }
    function avSilence(){
        if (window.avSilenceUri) return window.avSilenceUri;
        var rate = 8000, n = Math.round(rate * CFG.AV_LEAD_IN_MS / 1000), bytes = [];
        function u32(v){ bytes.push(v & 255, (v >> 8) & 255, (v >> 16) & 255, (v >>> 24) & 255); }
        function u16(v){ bytes.push(v & 255, (v >> 8) & 255); }
        function text(s){ for (var i = 0; i < s.length; i++) bytes.push(s.charCodeAt(i)); }
        text("RIFF"); u32(36 + n); text("WAVEfmt "); u32(16); u16(1); u16(1); u32(rate); u32(rate); u16(1); u16(8);
        text("data"); u32(n);
        for (var i = 0; i < n; i++) bytes.push(128);
        var bin = "";
        for (var j = 0; j < bytes.length; j++) bin += String.fromCharCode(bytes[j]);
        window.avSilenceUri = "data:audio/wav;base64," + (typeof btoa === "function" ? btoa(bin) : "");
        return window.avSilenceUri;
    }
    function avLast(set){
        try {
            if (set) sessionStorage.setItem("avLast", String(Date.now()));
            return Number(sessionStorage.getItem("avLast") || 0);
        } catch(e) {
            if (set) window.avLastAt = Date.now();
            return window.avLastAt || 0;
        }
    }
    function avBlocked(){
        var first = document.querySelector("button[data-aud]");
        if (first) first.classList.add("avTap");
        if (window.avWaitTap) return;
        window.avWaitTap = true;
        document.addEventListener("pointerdown", function tap(e){
            document.removeEventListener("pointerdown", tap, true);
            window.avWaitTap = false;
            var marked = document.querySelector(".avTap");
            if (marked) marked.classList.remove("avTap");
            var t = e && e.target, onButton = t && t.closest && t.closest("button");
            if (!onButton && typeof window.omniaReplay === "function") window.omniaReplay();
        }, true);
    }
    function avStart(p, url){
        try { p.pause(); } catch(e){}
        try { p.currentTime = 0; } catch(e){}
        p.src = url;
        try { p.load(); } catch(e){}
        avLast(true);
        var prom = null;
        try { prom = p.play(); } catch(e) { dbg("play threw: " + e); return; }
        if (!prom || !prom.catch) return;
        prom.catch(function(err){
            dbg("play rejected: " + err);
            if (err && err.name === "NotAllowedError") { p.onended = null; avBlocked(); return; }
            if (url.charAt(0) === "/" || url.indexOf("data:") === 0) return;
            p.src = "/" + url;   /* some apps resolve media from the root */
            try { p.load(); } catch(e2){}
            try { var again = p.play(); if (again && again.catch) again.catch(function(){}); } catch(e3){}
        });
    }
    function playNoTag(btn){
        var file = avFileOf(btn), p = document.getElementById("dynPlayer");
        if (!file || !p) { dbg("nothing to play"); return; }
        var lead = p.onended && p.onended.avLeadIn;
        if (lead) p.onended = lead.then;   /* a clip asked for during the lead-in replaces it */
        if (Date.now() - avLast(false) <= CFG.AV_IDLE_MS) { avStart(p, file); return; }
        var then = p.onended, wake = function(){ p.onended = then; avStart(p, file); };
        wake.avLeadIn = { then: then };
        p.onended = wake;
        avStart(p, avSilence());
    }
    function avReplayWith(run){
        var last = -1e12;
        window.omniaReplay = function(){
            var now = Date.now();
            if (now - last < CFG.AV_REPLAY_GAP_MS) return;
            last = now;
            var p = document.getElementById("dynPlayer");
            if (p) { p.onended = null; try { p.pause(); } catch(e){} }
            run();
        };
        if (window.avKeys) return;
        window.avKeys = true;
        document.addEventListener("keydown", function(e){
            if (e.ctrlKey || e.metaKey || e.altKey || (e.key !== "r" && e.key !== "R")) return;
            var t = e.target || {}, tag = String(t.tagName || "").toUpperCase();
            if (tag === "INPUT" || tag === "TEXTAREA" || t.isContentEditable || (t.closest && t.closest("[contenteditable]"))) return;
            if (typeof window.omniaReplay === "function") window.omniaReplay();
        });
    }
</script>

<script>
    function revealHintInNghia() {
        var hintLink = document.querySelector(".nghia .hint");
        if (!hintLink) return;

        if (typeof hintLink.click === "function") {
            hintLink.click();
        }
    }

    setTimeout(revealHintInNghia, CFG.HINT_DELAY_SECONDS * 1000);
</script>

<script>
    /* Usage-pattern audio: a toggle remembered for this Anki session, like VI. While it is on,
       the answer side reads the usage pattern in its autoplay; switching it on plays it once. */
    function patOn(){
        try { return localStorage.getItem("omniaPatAudio") === "1"; } catch(e) { return !!window.omniaPatOn; }
    }
    function setPatOn(on){
        try { localStorage.setItem("omniaPatAudio", on ? "1" : "0"); } catch(e) {}
        window.omniaPatOn = on;
    }
    function paintPat(){
        var b = document.getElementById("bPat");
        if (!b) return;
        b.classList.toggle("on", patOn());
        b.setAttribute("aria-pressed", patOn() ? "true" : "false");
    }
    function togglePatAudio(btn){
        setPatOn(!patOn());
        paintPat();
        if (patOn()) { var p = document.getElementById("dynPlayer"); if (p) p.onended = null; playNoTag(btn); }
    }
    paintPat();
</script>
<script>
    /* Answer side of Mean->Word: the word, then its usage pattern; every other clip is on its button. */
    /* the word, then its usage pattern */
    function playBackSide(){
        var w = document.getElementById("bWord"), pat = document.getElementById("bPat");
        var p = document.getElementById("dynPlayer");
        function playPattern(){ if (pat && patOn()) { if (p) p.onended = null; playNoTag(pat); } }
        if (!w) { playPattern(); return; }
        if (p) p.onended = function(){ p.onended = null; setTimeout(playPattern, CFG.GAP_BEFORE_PATTERN_MS); };
        playNoTag(w);
    }
    avReplayWith(playBackSide);
    setTimeout(playBackSide, CFG.START_DELAY_MS);
</script>

<script>
(function(){
        /* One list item, "word (IPA) (Vietnamese): why", read into its parts. The parentheses are read as
           balanced groups, so a gloss may hold its own "(...)" or ":" (giữ (lời hứa)); the why starts at the
           first ":" after them. A lone group is the gloss when it has Vietnamese letters, the IPA otherwise.
           Returns null for text of another shape. */
        function omniaRelParse(text){
            var n = text.length, open = text.indexOf("("), colon = text.indexOf(":");
            var i = Math.min(open < 0 ? n : open, colon < 0 ? n : colon), word = text.slice(0, i).trim(), groups = [];
            while (i < n) {
                while (text.charAt(i) === " ") i++;
                if (text.charAt(i) !== "(") break;
                for (var j = i, depth = 0; j < n; j++) {
                    if (text.charAt(j) === "(") depth++;
                    else if (text.charAt(j) === ")" && --depth === 0) break;
                }
                if (j >= n) return null;
                groups.push(text.slice(i + 1, j).trim()); i = j + 1;
            }
            if (i < n && text.charAt(i) !== ":") return null;
            if (!word) return null;
            var vietnamese = /[àáạảãâầấậẩẫăằắặẳẵèéẹẻẽêềếệểễìíịỉĩòóọỏõôồốộổỗơờớợởỡùúụủũưừứựửữỳýỵỷỹđ]/i;
            var ipa = groups.length >= 2 || (groups.length && !vietnamese.test(groups[0])) ? groups[0] : "";
            var vi = groups.length >= 2 ? groups[1] : (groups.length && !ipa ? groups[0] : "");
            return { word: word, ipa: ipa, vi: vi, why: i < n ? text.slice(i + 1).trim() : "" };
        }
    omniaSayClean();
    document.querySelectorAll(".synExplained, .antSide").forEach(function(box){
        var rows = [];
        box.querySelectorAll("li").forEach(function(li){
            var text = (li.textContent || "").replace(/\s+/g, " ").trim();
            if (text) rows.push({ li: li, text: text, item: omniaRelParse(text) });
        });
        /* a table once one item is explained (a gloss or a why); an item that does not read is a plain row */
        if (!rows.some(function(r){ return r.item && (r.item.vi || r.item.why); })) {
            rows.forEach(function(r){ if (r.item) omniaSayIcon(r.li, r.item.word); });
            return;
        }
        var table = document.createElement("table");
        table.className = "synTable";
        rows.forEach(function(row){
            var text = row.text, item = row.item, tr = table.insertRow();
            if (!item) { var whole = tr.insertCell(); whole.className = "d"; whole.colSpan = 3; whole.textContent = text; return; }
            var w = tr.insertCell(); w.className = "w";
            var b = document.createElement("b"); b.textContent = item.word; w.appendChild(b); omniaSayIcon(w, item.word);
            if (item.ipa) {
                var ipa = document.createElement("span"); ipa.className = "ipaSmall";
                ipa.textContent = "/" + item.ipa + "/"; w.appendChild(ipa);
            }
            [[item.vi, "v"], [item.why, "d"]].forEach(function(cell){
                var td = tr.insertCell(); td.className = cell[1]; td.textContent = cell[0];
            });
        });
        if (box.querySelector("ul")) omniaDraw(box, table);
    });
})();
</script>

<script>
    /* mean2word answer: the synonym and antonym first appear as cues (first letter + Vietnamese),
       then reveal themselves - a quick silent recall while the card waits; no key, no grade. */
    (function(){
        var words = document.querySelectorAll("#webLine .wlW");
        if (!words.length) return;
        words.forEach(function(w){
            var full = w.getAttribute("data-w") || "";
            w.textContent = full.split(" ").map(function(x){ return x.charAt(0) + x.slice(1).replace(/[A-Za-z]/g, "_"); }).join(" ");
            w.classList.add("cue");
            w.addEventListener("click", function(){ w.textContent = full; w.classList.remove("cue"); });
        });
        setTimeout(function(){ words.forEach(function(w){ w.textContent = w.getAttribute("data-w") || ""; w.classList.remove("cue"); w.classList.add("shown"); }); }, CFG.CUE_REVEAL_MS);
    })();
</script>
```

### wordweb

```html front
<script>
    /* ===== Settings: edit these to tune this card ===== */
    var CFG = {
        DECAY: 1 / 2,               // each word down the ≈/≠ list is this times as likely as the one above
        REPEAT: 0.025,              // a word shown often comes up a little less (this much per earlier showing)
        FLIP_AFTER_RIGHT_MS: 900,   // a finished quiz turns the card after this long when all is right
        FLIP_AFTER_WRONG_MS: 2200,  // ... and after this long when something was wrong
        AV_LEAD_IN_MS: 300,         // the short silence that wakes Bluetooth headphones
        AV_IDLE_MS: 5000,           // after this much quiet, that silence plays before the next clip
        AV_REPLAY_GAP_MS: 300       // two replays closer together than this play once
    };
    /* ===== end of settings ===== */
</script>
{{#Synonyms}}
<div class="wwCard">
<div class="word">{{edit:Word}}</div>
<div class="spaceSmall"></div>
{{#Word (part of speech)}}<span class="class compact">{{Word (part of speech)}}</span>{{/Word (part of speech)}}
<span class="ipa compact2">{{Word (ipa)}}</span>
<div class="spaceSmall"></div>
<audio id="dynPlayer" preload="auto"></audio>
{{#Word (audio)}}<button class="btn-play" type="button" id="bWord" data-aud="word" onclick="playNoTag(this);">Audio</button>{{/Word (audio)}}
<div class="wwPanel" id="wwPanel" data-side="front" data-omnia-wordweb>
    <div class="wwRow">
        <div class="wwSlot wwSyn" data-slot="syn">
            <div class="wwSign" title="closest synonym">≈</div>
            <div class="wwBlank" data-answer=""></div>
            <div class="wwVi"></div>
            <div class="wwOpts"></div>
            {{#Relation (synonym audio)}}<button class="wwPlay" type="button" data-aud="syn" onclick="playNoTag(this);" title="Play">▶</button>{{/Relation (synonym audio)}}
        </div>
        <div class="wwHub"><span class="wwArrow">←</span><span class="wwHead">{{text:Word}}</span><span class="wwArrow">→</span></div>
        {{#Antonyms}}
        <div class="wwSlot wwAnt" data-slot="ant">
            <div class="wwSign" title="closest antonym">≠</div>
            <div class="wwBlank" data-answer=""></div>
            <div class="wwVi"></div>
            <div class="wwOpts"></div>
            {{#Relation (antonym audio)}}<button class="wwPlay" type="button" data-aud="ant" onclick="playNoTag(this);" title="Play">▶</button>{{/Relation (antonym audio)}}
        </div>
        {{/Antonyms}}
    </div>
    {{#Relation (family)}}
    <div class="wwFam" data-slot="fam">
        <div class="wwFamHead"><span class="wwSign small">⟲</span> word family</div>
        <div class="wwFamSentence"></div>
        <div class="wwOpts"></div>
        <div class="wwFamForms">{{Relation (family)}}
            {{#Relation (family audio)}}<button class="wwPlay" type="button" data-aud="fam" onclick="playNoTag(this);" title="Play">▶</button>{{/Relation (family audio)}}
        </div>
    </div>
    {{/Relation (family)}}
    <div class="wwStatus" id="wwStatus"></div>
</div>
<script type="application/json" id="wwData">{{text:Word (quiz)}}</script>

<div class="img">{{Image}}</div>
</div>
<div id="relLists" hidden><div class="rlSyn">{{Synonyms}}</div><div class="rlAnt">{{Antonyms}}</div></div>
<script>
    /* One synonym / antonym pair per review: a new card shows the closest synonym and the closest
       antonym, later reviews draw from the note's lists, the closer words more often.
       A rotated word's audio is the shared file _omnia_tts_<word>.mp3 (silent if it is not made yet). */
    /* The file of a word's sound, by the one rule all of Omnia names it with: lowercase, each run of
       spaces one "_", what a file name cannot hold left out, at most 120 bytes. The spaces are written
       out where a script and Omnia count different characters as one. */
    function omniaSoundName(word){
        var name = String(word || "").toLowerCase().replace(/[\s\x1c-\x1f\x85\ufeff]+/g, " ").trim();
        if (name.normalize) name = name.normalize("NFC");
        name = name.replace(/ /g, "_").replace(/[\[\]<>:"\/?*^\\|\x00-\x1f\x7f]/g, "");
        var chars = Array.from(name);
        while (chars.length && unescape(encodeURIComponent(chars.join(""))).length > 105) chars.pop();
        return chars.length ? "_omnia_tts_" + chars.join("") + ".mp3" : "";
    }
/* Random, overlapping walk through a word's synonyms (or antonyms). Deterministic per (card, review),
       so the question and answer sides agree; each review replays the earlier ones to know what was seen. */
    /* One list item, "word (IPA) (Vietnamese): why", read into its parts. The parentheses are read as
       balanced groups, so a gloss may hold its own "(...)" or ":" (giữ (lời hứa)); the why starts at the
       first ":" after them. A lone group is the gloss when it has Vietnamese letters, the IPA otherwise.
       Returns null for text of another shape. */
    function omniaRelParse(text){
        var n = text.length, open = text.indexOf("("), colon = text.indexOf(":");
        var i = Math.min(open < 0 ? n : open, colon < 0 ? n : colon), word = text.slice(0, i).trim(), groups = [];
        while (i < n) {
            while (text.charAt(i) === " ") i++;
            if (text.charAt(i) !== "(") break;
            for (var j = i, depth = 0; j < n; j++) {
                if (text.charAt(j) === "(") depth++;
                else if (text.charAt(j) === ")" && --depth === 0) break;
            }
            if (j >= n) return null;
            groups.push(text.slice(i + 1, j).trim()); i = j + 1;
        }
        if (i < n && text.charAt(i) !== ":") return null;
        if (!word) return null;
        var vietnamese = /[àáạảãâầấậẩẫăằắặẳẵèéẹẻẽêềếệểễìíịỉĩòóọỏõôồốộổỗơờớợởỡùúụủũưừứựửữỳýỵỷỹđ]/i;
        var ipa = groups.length >= 2 || (groups.length && !vietnamese.test(groups[0])) ? groups[0] : "";
        var vi = groups.length >= 2 ? groups[1] : (groups.length && !ipa ? groups[0] : "");
        return { word: word, ipa: ipa, vi: vi, why: i < n ? text.slice(i + 1).trim() : "" };
    }
    function omniaRelWalk(list, seedText, reps){
        /* The chip word (shown as ≈ / ≠ and spoken) is drawn over the whole list with weight
           CFG.DECAY^index / (1 + CFG.REPEAT * shown), shown = how many earlier reviews picked that word.
           DECAY: the closer the word, the likelier; each step down halves the chance, so five
           fresh words come up about 52 %, 26 %, 13 %, 6 % and 3 %. REPEAT: a word shown often comes up
           a little less: had the first word been shown 4 times and the others never, its weight drops
           to 1/1.1 and the five read 49 / 27 / 14 / 7 / 3 %. The earlier draws are replayed from the same seeds,
           so every side agrees with no storage. Review 0 (a new card) shows the closest one. */
        function hash(s){ var h = 2166136261 >>> 0; for (var i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 16777619) >>> 0; } return h; }
        function rng(seed){ return function(){ seed |= 0; seed = seed + 0x6D2B79F5 | 0; var t = Math.imul(seed ^ seed >>> 15, 1 | seed); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
        function weighted(items, rand){   /* closer words (earlier in the list) are a bit more likely */
            var w = items.map(function(it){ return 1 / (1 + 0.35 * list.indexOf(it)); }), sum = w.reduce(function(a, b){ return a + b; }, 0), x = rand() * sum;
            for (var i = 0; i < items.length; i++) { x -= w[i]; if (x <= 0) return items[i]; }
            return items[items.length - 1];
        }
        var seen = [], prev = [], answers = [], fresh = null;
        for (var r = 0; r <= reps; r++) {
            var rand = rng(hash(seedText + "|" + r)), unseen = list.filter(function(w){ return seen.indexOf(w) < 0; });
            answers = []; fresh = null;
            if (r === 0 || (unseen.length && rand() < 0.55)) { fresh = weighted(unseen.length ? unseen : list, rand); }
            if (prev.length) answers.push(prev[Math.floor(rand() * prev.length)]);          /* always one word from last time */
            if (fresh && answers.indexOf(fresh) < 0) answers.push(fresh);
            if (!fresh && !prev.length) answers.push(weighted(list, rand));
            /* more earlier words, by chance: none 40 %, one more 35 %, two more 25 % (at most 4 in all) */
            var others = seen.filter(function(w){ return answers.indexOf(w) < 0; });
            var x = rand(), extra = x < 0.40 ? 0 : (x < 0.75 ? 1 : 2);
            while (extra-- > 0 && others.length && answers.length < 4) {
                answers.push(others.splice(Math.floor(rand() * others.length), 1)[0]);
            }
            if (fresh && seen.indexOf(fresh) < 0) seen.push(fresh);
            prev = answers;
        }
        /* odds: this review's draw, word by word: its chance, how many earlier reviews showed it,
           and whether it is the one drawn (the ⓘ beside the chip lists them) */
        var chip = list[0], shown = list.map(function(){ return 0; }), odds = [];
        for (var cr = 0; cr <= reps; cr++) {
            var at = 0, cw = list.map(function(_, i){ return i ? 0 : 1; });
            if (cr > 0 && list.length > 1) {
                var draw = rng(hash(seedText + "|chip|" + cr));
                cw = list.map(function(_, i){ return Math.pow(CFG.DECAY, i) / (1 + CFG.REPEAT * shown[i]); });
                var cx = draw() * cw.reduce(function(a, b){ return a + b; }, 0);
                for (at = 0; at < list.length - 1; at++) { cx -= cw[at]; if (cx <= 0) break; }
            }
            if (cr === reps) {
                var total = cw.reduce(function(a, b){ return a + b; }, 0);
                odds = list.map(function(w, i){ return { word: w, p: cw[i] / total, shown: shown[i], drawn: i === at }; });
            }
            chip = list[at]; shown[at]++;
        }
        /* the quiz takes the chip word as its answer, so it is always one of the right answers */
        if (chip && answers.indexOf(chip) < 0) answers = [chip].concat(answers).slice(0, 4);
        return { answers: answers, fresh: fresh, seen: seen, chip: chip, odds: odds };
    }
    window.omniaRelPick = window.omniaRelPick || function(kind){
        var box = document.getElementById("relLists");
        if (!box) return null;
        function entries(sel){
            var out = [];
            box.querySelectorAll(sel + " li").forEach(function(li){
                var t = (li.textContent || "").replace(/\s+/g, " ").trim();
                var w = t.replace(/\s*[(:].*$/, "").trim();
                if (w) out.push(w);
            });
            return out;
        }
        function gloss(sel, word){
            var vi = "";
            box.querySelectorAll(sel + " li").forEach(function(li){
                var item = omniaRelParse((li.textContent || "").replace(/\s+/g, " ").trim());
                if (item && !vi && item.word.toLowerCase() === word.toLowerCase()) vi = item.vi;
            });
            return vi;
        }
        var list = entries(kind === "syn" ? ".rlSyn" : ".rlAnt");
        if (!list.length) return null;
        var mm = window.omniaCard || {};
        var reps = (typeof mm.reps === "number") ? mm.reps : Math.floor(Date.now() / 864e5) % 50;
        var seed = String(mm.card_id || (document.querySelector(".wwHead, .word") || {}).textContent || "") + "|" + kind;
        var walk = omniaRelWalk(list, seed, reps), word = walk.chip;
        return { word: word, vi: gloss(kind === "syn" ? ".rlSyn" : ".rlAnt", word), all: list, answers: walk.answers,
                 odds: walk.odds, audio: omniaSoundName(word) };
    };
    /* A small ⓘ at the end of host (a chip's Vietnamese): hover, or tap, shows every word of the
       list with its chance this review, how many earlier reviews showed it, and ▸ on the one drawn.
       A tap on it stays on it: the chip around it never sees the click. */
    function omniaOddsTip(host, sign, pick){
        if (!host || !pick || !pick.odds || !pick.odds.length) return;
        var old = host.querySelector(".oddsI");
        if (old) old.parentNode.removeChild(old);
        function cell(parent, cls, text){
            var c = document.createElement("span");
            c.className = cls; c.textContent = text; parent.appendChild(c); return c;
        }
        var btn = document.createElement("span"), tip = document.createElement("span");
        btn.className = "oddsI"; btn.setAttribute("role", "button"); btn.setAttribute("tabindex", "0");
        btn.setAttribute("aria-label", "chance of each word");
        cell(btn, "oddsMark", "ⓘ");
        tip.className = "oddsTip";
        cell(tip, "oddsHead", sign + " chance of each word (this review)");
        pick.odds.forEach(function(o, n){
            var cls = o.drawn ? " drawn" : "";
            cell(tip, "oddsN" + cls, (o.drawn ? "▸ " : "") + (n + 1) + ".");
            cell(tip, "oddsW" + cls, o.word);
            cell(tip, "oddsP" + cls, Math.round(o.p * 100) + "%");
            cell(tip, "oddsS" + cls, "· shown " + o.shown + "×");
        });
        btn.appendChild(tip);
        btn.addEventListener("click", function(e){ if (e && e.stopPropagation) e.stopPropagation(); btn.classList.toggle("open"); });
        host.appendChild(btn);
    }
</script>
<script>
    (function(){
        var data = document.getElementById("wwData"), quiz = {};
        try { quiz = JSON.parse((data || {}).textContent || "{}"); } catch(e) {}
        var day = Math.floor(Date.now() / 864e5), changed = false, picks = {};
        var panel = document.getElementById("wwPanel"), back = !!panel && panel.getAttribute("data-side") === "back";
        [["syn", ".wwSyn"], ["ant", ".wwAnt"]].forEach(function(k){
            var pick = window.omniaRelPick && window.omniaRelPick(k[0]);
            if (!pick) return;
            picks[k[0]] = pick;
            var slot = document.querySelector("#wwPanel " + k[1]);
            var origW = slot && slot.querySelector(".wwBlank") ? slot.querySelector(".wwBlank").getAttribute("data-answer") : "";
            if (slot && pick.word !== origW) {
                var blank = slot.querySelector(".wwBlank"), vi = slot.querySelector(".wwVi"), play = slot.querySelector(".wwPlay");
                if (blank) blank.setAttribute("data-answer", pick.word);
                if (vi) vi.textContent = pick.vi;
                if (vi && back) omniaOddsTip(vi, k[0] === "syn" ? "≈" : "≠", pick);   /* the front would give the answer away */
                if (play && pick.audio) play.setAttribute("data-file", pick.audio);
            }
        });
        [["syn", "ant"], ["ant", "syn"]].forEach(function(k){
            var pick = picks[k[0]], q = quiz[k[0]];
            if (!pick || !q || !q.options) return;
            var answers = pick.answers || [pick.word];
            var same = pick.all.map(function(w){ return w.toLowerCase(); });
            var other = picks[k[1]] ? picks[k[1]].word : null;
            var wrong = q.options.filter(function(o){ return same.indexOf(String(o).toLowerCase()) < 0 && o !== other; });
            q.answer = pick.word;
            q.answers = answers;
            q.options = answers.concat(other ? [other] : []).concat(wrong).slice(0, Math.max(4, answers.length + 3));
            changed = true;
        });
        if (changed && data) data.textContent = JSON.stringify(quiz);
    })();
</script>
<script>
/* Word web: closest synonym (≈), closest antonym (≠) and a word-family form, as one card.
   The task is a cue: first letter + Vietnamese gloss, recall silently; auto-flip friendly
   (the choice and typed rounds are kept for a template that asks for them).
   A finished interactive task reports its score so the grade is real, then flips by itself.
   Keys: 1-4 pick an option in the current blank; Enter checks a typed answer.
   Never write a field reference in this script: Anki renders it, even inside a comment. */
(function(){
    var panel = document.getElementById("wwPanel");
    if (!panel) return;
    var side = panel.getAttribute("data-side");
    var quiz = {};
    try { quiz = JSON.parse((document.getElementById("wwData") || {}).textContent || "{}"); } catch(e) { quiz = {}; }
    var m = window.omniaCard || {};
    var format = side === "back" ? "reveal" : "cued";
    var started = Date.now(), results = {}, total = 0;

    function norm(s){ return (s || "").toLowerCase().replace(/\s+/g, " ").trim(); }
    function seeded(list, seed){
        var out = list.slice(), h = 0;
        for (var i = 0; i < seed.length; i++) h = (h * 31 + seed.charCodeAt(i)) >>> 0;
        for (var j = out.length - 1; j > 0; j--) { h = (h * 1103515245 + 12345) >>> 0; var k = h % (j + 1); var t = out[j]; out[j] = out[k]; out[k] = t; }
        return out;
    }
    function hint(word){
        return word.split(" ").map(function(w){ return w.charAt(0) + w.slice(1).replace(/[A-Za-z]/g, "_"); }).join(" ");
    }
    function setBlank(el, text, cls){
        el.textContent = text;
        el.className = "wwBlank" + (cls ? " " + cls : "");
    }

    var slots = [];
    panel.querySelectorAll(".wwSlot").forEach(function(s){
        var key = s.getAttribute("data-slot"), blank = s.querySelector(".wwBlank");
        slots.push({ key: key, el: s, blank: blank, opts: s.querySelector(".wwOpts"),
                     answer: blank.getAttribute("data-answer"), q: quiz[key] });
    });
    var fam = panel.querySelector(".wwFam");
    if (fam && quiz.family && quiz.family.sentence) {
        var sentence = fam.querySelector(".wwFamSentence");
        var parts = quiz.family.sentence.split("___");
        sentence.innerHTML = "";
        sentence.appendChild(document.createTextNode(parts[0] || ""));
        var b = document.createElement("span"); sentence.appendChild(b);
        sentence.appendChild(document.createTextNode(parts[1] || ""));
        slots.push({ key: "fam", el: fam, blank: b, opts: fam.querySelector(".wwOpts"),
                     answer: quiz.family.answer, q: quiz.family, pos: quiz.family.pos });
    } else if (fam) {
        fam.classList.add("noTask");
    }

    function finish(){
        var correct = 0;
        for (var k in results) if (results[k]) correct++;
        var st = document.getElementById("wwStatus");
        if (st) st.textContent = correct + " / " + total;
        if (typeof pycmd === "function") {
            pycmd("omnia:answer:quiz:" + correct + ":" + total + ":" + (Date.now() - started)
                  + (m.card_id ? ":" + m.card_id : ""));   /* the card id stops a late report grading the next card */
            setTimeout(function(){ pycmd("ans"); }, correct === total ? CFG.FLIP_AFTER_RIGHT_MS : CFG.FLIP_AFTER_WRONG_MS);
        }
    }
    function answered(slot, ok){
        if (slot.key in results) return;
        results[slot.key] = ok;
        slot.el.classList.add(ok ? "right" : "wrong");
        setBlank(slot.blank, slot.answer, ok ? "good" : "bad");
        if (Object.keys(results).length === total) finish();
        else focusNext();
    }
    var current = null;
    function focusNext(){
        current = null;
        slots.forEach(function(s){ s.el.classList.remove("active"); });
        for (var i = 0; i < slots.length; i++) {
            if (slots[i].task && !(slots[i].key in results)) { current = slots[i]; current.el.classList.add("active"); break; }
        }
    }

    slots.forEach(function(s){
        if (format === "reveal") {
            setBlank(s.blank, s.answer, "good");
            return;
        }
        var options = s.q && s.q.options;
        if (format === "choice" && options && options.length >= 3 && s.q.answers && s.q.answers.length > 1) {
            /* several right answers: tick every word that fits, then check (Enter or ✓) */
            s.task = true; total++;
            var rights = s.q.answers.map(norm);
            setBlank(s.blank, "?", "empty");
            var tip = document.createElement("div"); tip.className = "wwHint"; tip.textContent = "select all that fit";
            s.opts.parentNode.insertBefore(tip, s.opts);
            seeded(options, s.answer + s.key).forEach(function(opt, i){
                var btn = document.createElement("button");
                btn.type = "button"; btn.className = "wwOpt"; btn.textContent = (i + 1) + "  " + opt;
                btn.setAttribute("data-w", opt);
                btn.addEventListener("click", function(){ if (!(s.key in results)) btn.classList.toggle("sel"); });
                s.opts.appendChild(btn);
            });
            var check = document.createElement("button");
            check.type = "button"; check.className = "wwOpt wwCheck"; check.textContent = "✓ check";
            s.check = function(){
                if (s.key in results) return;
                var ok = true;
                s.opts.querySelectorAll(".wwOpt[data-w]").forEach(function(o){
                    var right = rights.indexOf(norm(o.getAttribute("data-w"))) >= 0, picked = o.classList.contains("sel");
                    o.classList.remove("sel");
                    if (right && picked) o.classList.add("good");
                    else if (right) { o.classList.add("missed"); ok = false; }
                    else if (picked) { o.classList.add("bad"); ok = false; }
                });
                check.disabled = true;
                s.answer = s.q.answers.join(", ");
                answered(s, ok);
            };
            check.addEventListener("click", s.check);
            s.opts.appendChild(check);
        } else if (format === "choice" && options && options.length >= 3) {
            s.task = true; total++;
            setBlank(s.blank, s.key === "fam" ? "\u00a0" : "?", "empty");
            seeded(options, s.answer + s.key).forEach(function(opt, i){
                var btn = document.createElement("button");
                btn.type = "button"; btn.className = "wwOpt"; btn.textContent = (i + 1) + "  " + opt;
                btn.addEventListener("click", function(){
                    if (s.key in results) return;
                    var ok = norm(opt) === norm(s.answer);
                    btn.classList.add(ok ? "good" : "bad");
                    if (!ok) s.opts.querySelectorAll(".wwOpt").forEach(function(o){
                        if (norm(o.textContent.replace(/^\d+\s+/, "")) === norm(s.answer)) o.classList.add("good");
                    });
                    answered(s, ok);
                });
                s.opts.appendChild(btn);
            });
        } else if (format === "produce" && s.answer) {
            s.task = true; total++;
            var input = document.createElement("input");
            input.type = "text"; input.className = "wwInput"; input.autocomplete = "off";
            input.placeholder = s.key === "fam" ? (s.pos || "form") : hint(s.answer).charAt(0) + "…";
            input.addEventListener("keydown", function(ev){
                if (ev.key !== "Enter") return;
                ev.preventDefault(); ev.stopPropagation();
                answered(s, norm(input.value) === norm(s.answer));
            });
            s.blank.textContent = ""; s.blank.className = "wwBlank empty";
            s.blank.appendChild(input);
        } else {
            setBlank(s.blank, s.answer ? hint(s.answer) : "", "cue");   /* cued: recall it silently */
            s.blank.addEventListener("click", function(){ setBlank(s.blank, s.answer, "good"); });
        }
    });
    panel.classList.add("fmt-" + format);
    focusNext();
    if (current && format === "produce") { var f = current.blank.querySelector("input"); if (f) f.focus(); }
    /* Nothing to score on this showing (a hint round, or no options to choose from): say so,
       and Grading Status tells you your button grades the card instead of waiting for a quiz. */
    if (side !== "back" && total === 0 && m.card_id && typeof pycmd === "function") {
        pycmd("omnia:answer:quiz:0:0:0:" + m.card_id);
    }

    document.addEventListener("keydown", function(ev){
        if (format !== "choice" || !current) return;
        if (ev.key === "Enter" && current.check) { ev.preventDefault(); ev.stopPropagation(); current.check(); return; }
        var n = parseInt(ev.key, 10);
        if (n >= 1 && n <= 4) {
            var btns = current.opts.querySelectorAll(".wwOpt");
            if (btns[n - 1]) { ev.preventDefault(); ev.stopPropagation(); btns[n - 1].click(); }
        }
    }, true);
})();
</script>

{{/Synonyms}}
<div id="avAud" hidden>
    <span data-aud="word">{{Word (audio)}}</span>
    <span data-aud="def">{{Definition (audio)}}</span>
    <span data-aud="syn">{{Relation (synonym audio)}}</span>
    <span data-aud="ant">{{Relation (antonym audio)}}</span>
    <span data-aud="fam">{{Relation (family audio)}}</span>
</div>
<script>
    /* Audio. Each "(audio)" field holds an HTML5 <audio src> element; #avAud holds this side's ones,
       one span per role. Every clip plays through the one #dynPlayer, so the card plays in every
       Anki app, with Omnia or without. Bluetooth headphones sleep when idle: after CFG.AV_IDLE_MS of
       quiet, a short silence (CFG.AV_LEAD_IN_MS) plays first so they wake before the word. When the app
       blocks sound until a tap, the first button is marked and the first tap plays the side again.
       R replays the side (window.omniaReplay; Omnia calls it for Anki's own replay too).
       Never write a field reference in a script here: Anki renders it, even inside a comment. */
    function dbg(msg){
        var el = document.getElementById("dbg");
        if (el) el.textContent += msg + "\n";
    }
    function trim(s){ return (s || "").replace(/^\s+|\s+$/g, ""); }
    function avFile(role){
        var box = document.getElementById("avAud");
        if (!box || !role) return "";
        var spans = box.getElementsByTagName("span");
        for (var i = 0; i < spans.length; i++) {
            if (spans[i].getAttribute("data-aud") !== role) continue;
            var el = spans[i].getElementsByTagName("audio")[0] || spans[i].getElementsByTagName("source")[0];
            return el ? trim(el.getAttribute("src")) : "";
        }
        return "";
    }
    function avFileOf(el){
        return el && el.getAttribute ? trim(el.getAttribute("data-file") || avFile(el.getAttribute("data-aud"))) : "";
    }
    function avSilence(){
        if (window.avSilenceUri) return window.avSilenceUri;
        var rate = 8000, n = Math.round(rate * CFG.AV_LEAD_IN_MS / 1000), bytes = [];
        function u32(v){ bytes.push(v & 255, (v >> 8) & 255, (v >> 16) & 255, (v >>> 24) & 255); }
        function u16(v){ bytes.push(v & 255, (v >> 8) & 255); }
        function text(s){ for (var i = 0; i < s.length; i++) bytes.push(s.charCodeAt(i)); }
        text("RIFF"); u32(36 + n); text("WAVEfmt "); u32(16); u16(1); u16(1); u32(rate); u32(rate); u16(1); u16(8);
        text("data"); u32(n);
        for (var i = 0; i < n; i++) bytes.push(128);
        var bin = "";
        for (var j = 0; j < bytes.length; j++) bin += String.fromCharCode(bytes[j]);
        window.avSilenceUri = "data:audio/wav;base64," + (typeof btoa === "function" ? btoa(bin) : "");
        return window.avSilenceUri;
    }
    function avLast(set){
        try {
            if (set) sessionStorage.setItem("avLast", String(Date.now()));
            return Number(sessionStorage.getItem("avLast") || 0);
        } catch(e) {
            if (set) window.avLastAt = Date.now();
            return window.avLastAt || 0;
        }
    }
    function avBlocked(){
        var first = document.querySelector("button[data-aud]");
        if (first) first.classList.add("avTap");
        if (window.avWaitTap) return;
        window.avWaitTap = true;
        document.addEventListener("pointerdown", function tap(e){
            document.removeEventListener("pointerdown", tap, true);
            window.avWaitTap = false;
            var marked = document.querySelector(".avTap");
            if (marked) marked.classList.remove("avTap");
            var t = e && e.target, onButton = t && t.closest && t.closest("button");
            if (!onButton && typeof window.omniaReplay === "function") window.omniaReplay();
        }, true);
    }
    function avStart(p, url){
        try { p.pause(); } catch(e){}
        try { p.currentTime = 0; } catch(e){}
        p.src = url;
        try { p.load(); } catch(e){}
        avLast(true);
        var prom = null;
        try { prom = p.play(); } catch(e) { dbg("play threw: " + e); return; }
        if (!prom || !prom.catch) return;
        prom.catch(function(err){
            dbg("play rejected: " + err);
            if (err && err.name === "NotAllowedError") { p.onended = null; avBlocked(); return; }
            if (url.charAt(0) === "/" || url.indexOf("data:") === 0) return;
            p.src = "/" + url;   /* some apps resolve media from the root */
            try { p.load(); } catch(e2){}
            try { var again = p.play(); if (again && again.catch) again.catch(function(){}); } catch(e3){}
        });
    }
    function playNoTag(btn){
        var file = avFileOf(btn), p = document.getElementById("dynPlayer");
        if (!file || !p) { dbg("nothing to play"); return; }
        var lead = p.onended && p.onended.avLeadIn;
        if (lead) p.onended = lead.then;   /* a clip asked for during the lead-in replaces it */
        if (Date.now() - avLast(false) <= CFG.AV_IDLE_MS) { avStart(p, file); return; }
        var then = p.onended, wake = function(){ p.onended = then; avStart(p, file); };
        wake.avLeadIn = { then: then };
        p.onended = wake;
        avStart(p, avSilence());
    }
    function avReplayWith(run){
        var last = -1e12;
        window.omniaReplay = function(){
            var now = Date.now();
            if (now - last < CFG.AV_REPLAY_GAP_MS) return;
            last = now;
            var p = document.getElementById("dynPlayer");
            if (p) { p.onended = null; try { p.pause(); } catch(e){} }
            run();
        };
        if (window.avKeys) return;
        window.avKeys = true;
        document.addEventListener("keydown", function(e){
            if (e.ctrlKey || e.metaKey || e.altKey || (e.key !== "r" && e.key !== "R")) return;
            var t = e.target || {}, tag = String(t.tagName || "").toUpperCase();
            if (tag === "INPUT" || tag === "TEXTAREA" || t.isContentEditable || (t.closest && t.closest("[contenteditable]"))) return;
            if (typeof window.omniaReplay === "function") window.omniaReplay();
        });
    }
</script>
<script>
    /* The front plays the definition by itself, or the word when the note has no definition
       audio (in every Anki app; R or a tap plays it again). The Audio button still plays the word. */
    (function(){
        var def = { getAttribute: function(name){ return name === "data-aud" ? "def" : null; } };
        function run(){
            if (avFile("def")) { playNoTag(def); return; }
            var b = document.getElementById("bWord"); if (b) playNoTag(b);
        }
        avReplayWith(run);
        run();
    })();
</script>
<script>
    /* Answering by voice (Omnia's "Wordweb by voice", when it is on; nothing here runs without it).
       Omnia posts "omnia-wordweb" once the card is drawn; the page waits until the definition has
       finished, then tells Omnia its blanks in order (synonym, opposite, word family: the rotated
       word each one shows), and marks each blank as Omnia hears it (wwVoice.mark), then the scores
       (wwVoice.status). Installed once per window: Anki keeps it from card to card. */
    window.wwVoice = window.wwVoice || (function(){
        var QUIET_MS = 700;
        function panel(){ return document.getElementById("wwPanel"); }
        function slotOf(kind){
            var p = panel();
            return p ? p.querySelector(kind === "fam" ? ".wwFam" : '.wwSlot[data-slot="' + kind + '"]') : null;
        }
        function blanks(){
            var out = [], p = panel(), quiz = {};
            if (!p) return out;
            ["syn", "ant"].forEach(function(kind){
                var s = slotOf(kind), b = s && s.querySelector(".wwBlank");
                var word = b ? (b.getAttribute("data-answer") || "") : "";
                if (word) out.push({ kind: kind, answer: word });
            });
            try { quiz = JSON.parse((document.getElementById("wwData") || {}).textContent || "{}"); } catch(e) { quiz = {}; }
            if (slotOf("fam") && quiz.family && quiz.family.sentence && quiz.family.answer) {
                out.push({ kind: "fam", answer: String(quiz.family.answer) });
            }
            return out;
        }
        function whenQuiet(then){
            var since = Date.now();
            var timer = setInterval(function(){
                var player = document.getElementById("dynPlayer");
                if (player && !player.paused && !player.ended) { since = Date.now(); return; }
                if (Date.now() - since >= QUIET_MS) { clearInterval(timer); then(); }
            }, 100);
        }
        document.addEventListener("omnia-wordweb", function(e){
            var p = panel(), detail = (e && e.detail) || {};
            if (!p || p.getAttribute("data-side") !== "front") return;
            whenQuiet(function(){
                if (panel() !== p || typeof pycmd !== "function") return;   /* another card by now */
                pycmd("omnia:" + JSON.stringify({ plugin: "wordweb_voice", op: "start",
                                                  data: { card_id: detail.card_id, blanks: blanks() } }));
            });
        });
        return {
            mark: function(kind, state, note){
                var p = panel();
                if (!p) return;
                p.querySelectorAll(".wwSlot, .wwFam").forEach(function(s){ s.classList.remove("active"); });
                var s = slotOf(kind), b = s && s.querySelector(".wwBlank");
                if (!s) return;
                if (state === "ask") { s.classList.add("active"); return; }
                var word = b ? (b.getAttribute("data-answer") || "") : "";
                if (kind === "fam") {
                    var quiz = {};
                    try { quiz = JSON.parse((document.getElementById("wwData") || {}).textContent || "{}"); } catch(e) {}
                    word = (quiz.family && quiz.family.answer) || word;
                }
                s.classList.add(state === "right" ? "right" : "wrong");
                if (b) { b.textContent = word; b.className = "wwBlank " + (state === "right" ? "good" : "bad"); }
                var old = s.querySelector(".wwHeard");
                if (old) old.parentNode.removeChild(old);
                if (note) {
                    var heard = document.createElement("div");
                    heard.className = "wwHeard"; heard.textContent = note;
                    s.appendChild(heard);
                }
            },
            status: function(line){
                var st = document.getElementById("wwStatus");
                if (st) st.textContent = line;
            }
        };
    })();
</script>
```

```html back
<script>
    /* ===== Settings: edit these to tune this card ===== */
    var CFG = {
        DECAY: 1 / 2,               // each word down the ≈/≠ list is this times as likely as the one above
        REPEAT: 0.025,              // a word shown often comes up a little less (this much per earlier showing)
        VI_DELAY_MS: 1000,          // last clip → Vietnamese meaning, when VI is on
        HINT_DELAY_SECONDS: 2,      // the Vietnamese meaning's hint opens after this many seconds
        FLIP_AFTER_RIGHT_MS: 900,   // a finished quiz turns the card after this long when all is right
        FLIP_AFTER_WRONG_MS: 2200,  // ... and after this long when something was wrong
        AV_LEAD_IN_MS: 300,         // the short silence that wakes Bluetooth headphones
        AV_IDLE_MS: 5000,           // after this much quiet, that silence plays before the next clip
        AV_REPLAY_GAP_MS: 300       // two replays closer together than this play once
    };
    /* ===== end of settings ===== */
</script>
<script>
    /* A small speaker after a word (omniaSayIcon): a tap says the word. Omnia, when it is there, makes
       a sound that does not exist yet and says when it is ready ("omnia:word-sound"); without Omnia the
       file plays if the collection has it. The speaker is drawn by the styling, so it adds no text. */
    window.omniaSaying = null;          /* the speaker waiting for its sound */
    function omniaSayPlay(btn, file){
        var p = document.getElementById("dynPlayer");
        window.omniaSaying = null;
        btn.classList.remove("making");
        if (!file || !p) return;
        p.onended = null;
        btn.setAttribute("data-file", file);
        playNoTag(btn);
    }
    function omniaSay(btn, word){
        var file = omniaSoundName(word), old = window.omniaSaying;
        if (old) old.btn.classList.remove("making");
        window.omniaSaying = null;
        if (typeof pycmd !== "function") { omniaSayPlay(btn, file); return; }
        var ask = { btn: btn, word: word };
        window.omniaSaying = ask;
        pycmd("omnia:" + JSON.stringify({ plugin: "word_sound", op: "say", data: { text: word, lang: "en" } }), function(got){
            if (window.omniaSaying !== ask) return;       /* another word was asked for since */
            if (!got || typeof got !== "object") { omniaSayPlay(btn, file); return; }
            if (got.making) { btn.classList.add("making"); return; }
            omniaSayPlay(btn, got.file);
        });
    }
    /* A phrase as it is said: "call (up) to mind + So/Sth" is "call up to mind someone or something".
       "So" is someone after another word or before a "/"; the word so opens a phrase ("So far so good")
       or stands before a capital ("Not So Fast"). */
    function omniaPhrase(text){
        return text.replace(/[()+]/g, " ").replace(/\b[Ss]th\b/g, "something").replace(/\b[Ss]b\b/g, "someone")
                   .replace(/\bSo\b(?!-|\s+[A-Z])(\s*\/)?/g, function(so, slash, at, all){
                       return slash || all.slice(0, at).trim() ? "someone" + (slash || "") : so;
                   })
                   .replace(/\s*\/\s*/g, " or ").replace(/\s+/g, " ").trim();
    }
    function omniaSayIcon(host, word){
        if (!host || !word) return;
        var btn = document.createElement("button");
        btn.type = "button"; btn.className = "sayWord"; btn.title = "Listen"; btn.omniaSays = word;
        btn.setAttribute("aria-label", "Listen: " + word);
        btn.setAttribute("contenteditable", "false");
        /* the box is editable in place: a tap on the speaker must not open it for editing */
        btn.addEventListener("mousedown", function(e){ if (e && e.preventDefault) { e.preventDefault(); e.stopPropagation(); } });
        btn.addEventListener("click", function(e){
            if (e && e.preventDefault) { e.preventDefault(); e.stopPropagation(); }
            omniaSay(btn, word);
        });
        host.appendChild(btn);
    }
    /* A speaker is never part of a field. "Edit Field During Review" saves all that is inside the box when
       the box loses the focus, so the box's speakers are out of it from the moment it gets the focus until
       it is saved. One that is in the field's own text (it says no word) goes before the lists are drawn. */
    function omniaSayClean(){
        document.querySelectorAll(".sayWord").forEach(function(btn){
            if (btn.omniaSays) return;
            var box = btn.parentNode;
            while (box && box.getAttribute && box.getAttribute("contenteditable") !== "true") box = box.parentNode;
            if (box && box.getAttribute) box.omniaMended = true;             /* saved without it the next time the box is left */
            btn.parentNode.removeChild(btn);
        });
    }
    /* A table is only how a list looks. It stands in for the field's own lines, which are kept with it. */
    function omniaDraw(box, table){
        var list = box.querySelector("ul"), holder = list ? list.parentNode : box.querySelector("[contenteditable]") || box;
        table.omniaOwn = list ? [list] : Array.prototype.slice.call(holder.childNodes || holder.children);
        holder.insertBefore(table, table.omniaOwn[0] || null);
        table.omniaOwn.forEach(function(node){ holder.removeChild(node); });
    }
    function omniaText(box){ return typeof box.innerHTML === "string" ? box.innerHTML : box.textContent; }
    /* The box holds the field's own lines from the moment it gets the focus until it is saved. */
    function omniaTablesOut(box){
        var out = box.omniaTablesOut = box.omniaTablesOut || [];
        box.querySelectorAll("table").forEach(function(table){
            if (!table.omniaOwn) return;
            var host = table.parentNode;
            table.omniaOwn.forEach(function(node){ host.insertBefore(node, table); });
            host.removeChild(table);
            out.push(table);
        });
        if (out.length && box.omniaOwnText === undefined) box.omniaOwnText = omniaText(box);
    }
    function omniaTablesBack(box){
        var out = box.omniaTablesOut || [], same = omniaText(box) === box.omniaOwnText;
        box.omniaTablesOut = []; box.omniaOwnText = undefined;
        if (!same) return;                               /* edited lines: their table comes with the next drawing */
        out.forEach(function(table){
            var first = table.omniaOwn[0];
            if (first && first.parentNode) first.parentNode.insertBefore(table, first);
            table.omniaOwn.forEach(function(node){ if (node.parentNode) node.parentNode.removeChild(node); });
        });
    }
    function omniaSayOut(box){
        var out = box.omniaSaysOut = box.omniaSaysOut || [];
        box.querySelectorAll(".sayWord").forEach(function(btn){
            var host = btn.parentNode, next = btn.nextSibling;
            host.removeChild(btn);
            btn.classList.remove("making");
            if (btn.omniaSays) out.push({ btn: btn, host: host, next: next, line: host.textContent });
        });
    }
    function omniaSayBack(box){
        var out = box.omniaSaysOut || [];
        box.omniaSaysOut = [];
        out.forEach(function(it){
            /* a line that was edited may hold another word: its speaker comes with the next drawing */
            if (!box.contains(it.host) || it.host.textContent !== it.line) return;
            it.host.insertBefore(it.btn, it.next && it.next.parentNode === it.host ? it.next : null);
        });
    }
    if (!window.omniaSayReady) {
        window.omniaSayReady = true;
        /* on the way down to the box, so before any listener of the box itself reads it */
        ["focus", "blur"].forEach(function(type){
            document.addEventListener(type, function(e){
                var box = e.target;
                if (!box || !box.getAttribute || box.getAttribute("contenteditable") !== "true") return;
                omniaTablesOut(box);
                omniaSayOut(box);
                if (type === "focus") { if (box.omniaEntered === undefined) box.omniaEntered = omniaText(box); return; }
                /* entered and left as it was: nothing to save, so nothing is written again after it */
                if (box.omniaEntered === omniaText(box) && !box.omniaMended) e.stopImmediatePropagation();
                else box.omniaEntered = omniaText(box);
                box.omniaMended = false;
                setTimeout(function(){
                    if (document.activeElement === box) return;       /* only the window lost the focus */
                    box.omniaEntered = undefined;
                    omniaSayBack(box);
                    omniaTablesBack(box);
                }, 0);
            }, true);
        });
        window.addEventListener("omnia:word-sound", function(e){
            var ask = window.omniaSaying, d = (e && e.detail) || {};
            if (!ask || d.text !== ask.word) return;
            if (ask.btn.isConnected === false) { window.omniaSaying = null; return; }   /* the card has gone */
            omniaSayPlay(ask.btn, d.file);
        });
    }
</script>
<div class="topGrid v3">
    <div class="sideBlock leftBlock"><div class="sideInner">
        <div class="sideCell synCell">
            {{#Synonyms}}
                <div class="therasus sideBox synSide synExplained">{{edit:Synonyms}}</div>
            {{/Synonyms}}
        </div>
    </div></div>

    <div class="centerCol">
        <div class="word">{{edit:Word}}</div>
        <div class="spaceSmall"></div>

        {{#Word (part of speech)}}
            <span class="class compact">{{Word (part of speech)}}</span>
        {{/Word (part of speech)}}
        <span class="ipa compact2">{{Word (ipa)}}</span>
        {{#Word (pattern)}}
            <div class="pattern">{{edit:Word (pattern)}}</div>
        {{/Word (pattern)}}

        <div class="spaceSmall"></div>

        {{#Definition}}
            <div class="definition">{{edit:Definition}}</div>
            <div class="space"></div>
        {{/Definition}}

        {{#Meaning (vi)}}
            <div class="nghia" id="vn-def-list">{{edit:hint:Meaning (vi)}}</div>
            <script>
                /* The first meaning is the main one: bold + underline it, unless the field
                   already marks one. Plain card JS, so it works without Omnia too. */
                (function(){
                    try {
                        var box = document.getElementById("vn-def-list");
                        if (!box || box.querySelector("b, u, strong")) return;
                        var walker = document.createTreeWalker(box, NodeFilter.SHOW_TEXT), node;
                        while ((node = walker.nextNode())) {
                            if (node.parentNode.closest && node.parentNode.closest("a")) continue;
                            var text = node.nodeValue, m = text.match(/^(\s*)([^,;]*[^,;\s])/);
                            if (!m) continue;
                            var b = document.createElement("b"), u = document.createElement("u");
                            u.textContent = m[2];
                            b.appendChild(u);
                            node.nodeValue = m[1];
                            node.parentNode.insertBefore(b, node.nextSibling);
                            b.parentNode.insertBefore(document.createTextNode(text.slice(m[0].length)), b.nextSibling);
                            break;
                        }
                    } catch (e) {}
                })();
            </script>
        {{/Meaning (vi)}}

        <div class="btnRow">
            <audio id="dynPlayer" preload="auto"></audio>
            {{#Word (audio)}}
                <button class="btn-play" type="button" id="bWord"
                        data-aud="word" onclick="playNoTag(this);">Audio</button>
            {{/Word (audio)}}
            {{#Word (pattern audio)}}
                <button class="btn-play-pat" type="button" id="bPat"
                        data-aud="pat" aria-pressed="false" title="Read the usage pattern in the autoplay (on/off)" onclick="togglePatAudio(this);">Pattern</button>
            {{/Word (pattern audio)}}
            {{#Definition (audio)}}
                <button class="btn-play-de" type="button" id="bDef"
                        data-aud="def" onclick="playNoTag(this);">Definition</button>
            {{/Definition (audio)}}
            {{#Example 1 (audio)}}
                <button class="btn-play1" type="button" id="bEg1"
                        data-aud="eg1" onclick="playNoTag(this);">E.g1</button>
            {{/Example 1 (audio)}}
            {{#Meaning (vi, audio)}}
                <button class="btn-vi" type="button" id="bVi" aria-pressed="false"
                        title="Read the Vietnamese meaning a second after the other clips (on/off)"
                        data-aud="vi" onclick="toggleViAudio(this);">VI</button>
            {{/Meaning (vi, audio)}}
        </div>
    </div>

    <div class="sideBlock rightBlock"><div class="sideInner">
        <div class="sideCell antCell">
            {{#Antonyms}}
                <div class="therasus sideBox antSide">{{edit:Antonyms}}</div>
            {{/Antonyms}}
        </div>
    </div></div>
</div>

<div class="wwPanel" id="wwPanel" data-side="back">
    <div class="wwRow">
        {{#Synonyms}}
        <div class="wwSlot wwSyn" data-slot="syn">
            <div class="wwSign" title="closest synonym">≈</div>
            <div class="wwBlank" data-answer=""></div>
            <div class="wwVi"></div>
            <div class="wwOpts"></div>
            {{#Relation (synonym audio)}}<button class="wwPlay" type="button" data-aud="syn" onclick="playNoTag(this);" title="Play">▶</button>{{/Relation (synonym audio)}}
        </div>
        {{/Synonyms}}
        <div class="wwHub"><span class="wwArrow">←</span><span class="wwHead">{{text:Word}}</span><span class="wwArrow">→</span></div>
        {{#Antonyms}}
        <div class="wwSlot wwAnt" data-slot="ant">
            <div class="wwSign" title="closest antonym">≠</div>
            <div class="wwBlank" data-answer=""></div>
            <div class="wwVi"></div>
            <div class="wwOpts"></div>
            {{#Relation (antonym audio)}}<button class="wwPlay" type="button" data-aud="ant" onclick="playNoTag(this);" title="Play">▶</button>{{/Relation (antonym audio)}}
        </div>
        {{/Antonyms}}
    </div>
    {{#Relation (family)}}
    <div class="wwFam" data-slot="fam">
        <div class="wwFamHead"><span class="wwSign small">⟲</span> word family</div>
        <div class="wwFamSentence"></div>
        <div class="wwOpts"></div>
        <div class="wwFamForms">{{Relation (family)}}
            {{#Relation (family audio)}}<button class="wwPlay" type="button" data-aud="fam" onclick="playNoTag(this);" title="Play">▶</button>{{/Relation (family audio)}}
        </div>
    </div>
    {{/Relation (family)}}
    <div class="wwStatus" id="wwStatus"></div>
</div>
<script type="application/json" id="wwData">{{text:Word (quiz)}}</script>

<div class="egGrid v3">
    <div class="egCol leftEg">
        {{#Example 1}}<div class="example1">{{edit:Example 1}}</div>{{/Example 1}}
        {{#Example 1 (vi)}}<div class="example exampleVN">{{edit:Example 1 (vi)}}</div>{{/Example 1 (vi)}}
        <div class="gapAfterVN"></div>
        <div class="noteLow">
            <button type="button" class="noteBtn hidden" title="Add a note">📝 Note</button>
            <div class="noteBox"><div class="noteTitle">Note</div>{{edit:Note}}</div>
        </div>
    </div>

    <div class="egCol midEg">
        <div class="img">{{Image}}</div>
    </div>

    <div class="egCol rightEg">
        {{#Example 2}}<div class="example1">{{edit:Example 2}}</div>{{/Example 2}}
        {{#Example 2 (vi)}}<div class="example exampleVN">{{edit:Example 2 (vi)}}</div>{{/Example 2 (vi)}}
        {{#Phrasal Verb}}
            <div class="gapAfterVN"></div>
            <div class="extraBox pvBox">{{edit:Phrasal Verb}}</div>
        {{/Phrasal Verb}}
        {{#Word (family)}}
            <div class="gapAfterVN"></div>
            <div class="extraBox wfBox">{{edit:Word (family)}}</div>
        {{/Word (family)}}
        {{#Etymology}}
            <div class="gapAfterVN"></div>
            <div class="extraBox etyBox"><div class="etyTitle">Etymology</div>{{edit:Etymology}}</div>
        {{/Etymology}}
    </div>
</div>

<script>
/* Note: an empty note folds into a button; pressing it opens the box and puts the cursor in it.
   A note with text shows a box just tall enough for it. Editing and saving is done by the
   "Edit Field During Review" add-on (the Note field becomes contenteditable, saved on blur).
   Never write a field reference in a script here: Anki renders it, even inside a comment. */
(function(){
    var box = document.querySelector(".noteBox"), btn = document.querySelector(".noteBtn");
    if (!box || !btn) return;
    function editor(){ return box.querySelector("[contenteditable]"); }
    function empty(){
        var ed = editor(), title = box.querySelector(".noteTitle");
        var t = ed ? ed.textContent : box.textContent.replace(title ? title.textContent : "", "");
        return !(t || "").replace(/\s+/g, "").length;
    }
    function fold(){
        if (empty()) { box.classList.add("collapsed"); btn.classList.remove("hidden"); }
    }
    btn.addEventListener("click", function(){
        box.classList.remove("collapsed"); btn.classList.add("hidden");
        var ed = editor();
        if (ed) { ed.focus(); }
    });
    box.addEventListener("focusout", function(){ setTimeout(fold, 80); });
    fold();
})();
</script>


<div id="avAud" hidden>
    <span data-aud="word">{{Word (audio)}}</span>
    <span data-aud="pat">{{Word (pattern audio)}}</span>
    <span data-aud="def">{{Definition (audio)}}</span>
    <span data-aud="eg1">{{Example 1 (audio)}}</span>
    <span data-aud="vi">{{Meaning (vi, audio)}}</span>
    <span data-aud="syn">{{Relation (synonym audio)}}</span>
    <span data-aud="ant">{{Relation (antonym audio)}}</span>
    <span data-aud="fam">{{Relation (family audio)}}</span>
</div>
<script>
    /* Audio. Each "(audio)" field holds an HTML5 <audio src> element; #avAud holds this side's ones,
       one span per role. Every clip plays through the one #dynPlayer, so the card plays in every
       Anki app, with Omnia or without. Bluetooth headphones sleep when idle: after CFG.AV_IDLE_MS of
       quiet, a short silence (CFG.AV_LEAD_IN_MS) plays first so they wake before the word. When the app
       blocks sound until a tap, the first button is marked and the first tap plays the side again.
       R replays the side (window.omniaReplay; Omnia calls it for Anki's own replay too).
       Never write a field reference in a script here: Anki renders it, even inside a comment. */
    function dbg(msg){
        var el = document.getElementById("dbg");
        if (el) el.textContent += msg + "\n";
    }
    function trim(s){ return (s || "").replace(/^\s+|\s+$/g, ""); }
    function avFile(role){
        var box = document.getElementById("avAud");
        if (!box || !role) return "";
        var spans = box.getElementsByTagName("span");
        for (var i = 0; i < spans.length; i++) {
            if (spans[i].getAttribute("data-aud") !== role) continue;
            var el = spans[i].getElementsByTagName("audio")[0] || spans[i].getElementsByTagName("source")[0];
            return el ? trim(el.getAttribute("src")) : "";
        }
        return "";
    }
    function avFileOf(el){
        return el && el.getAttribute ? trim(el.getAttribute("data-file") || avFile(el.getAttribute("data-aud"))) : "";
    }
    function avSilence(){
        if (window.avSilenceUri) return window.avSilenceUri;
        var rate = 8000, n = Math.round(rate * CFG.AV_LEAD_IN_MS / 1000), bytes = [];
        function u32(v){ bytes.push(v & 255, (v >> 8) & 255, (v >> 16) & 255, (v >>> 24) & 255); }
        function u16(v){ bytes.push(v & 255, (v >> 8) & 255); }
        function text(s){ for (var i = 0; i < s.length; i++) bytes.push(s.charCodeAt(i)); }
        text("RIFF"); u32(36 + n); text("WAVEfmt "); u32(16); u16(1); u16(1); u32(rate); u32(rate); u16(1); u16(8);
        text("data"); u32(n);
        for (var i = 0; i < n; i++) bytes.push(128);
        var bin = "";
        for (var j = 0; j < bytes.length; j++) bin += String.fromCharCode(bytes[j]);
        window.avSilenceUri = "data:audio/wav;base64," + (typeof btoa === "function" ? btoa(bin) : "");
        return window.avSilenceUri;
    }
    function avLast(set){
        try {
            if (set) sessionStorage.setItem("avLast", String(Date.now()));
            return Number(sessionStorage.getItem("avLast") || 0);
        } catch(e) {
            if (set) window.avLastAt = Date.now();
            return window.avLastAt || 0;
        }
    }
    function avBlocked(){
        var first = document.querySelector("button[data-aud]");
        if (first) first.classList.add("avTap");
        if (window.avWaitTap) return;
        window.avWaitTap = true;
        document.addEventListener("pointerdown", function tap(e){
            document.removeEventListener("pointerdown", tap, true);
            window.avWaitTap = false;
            var marked = document.querySelector(".avTap");
            if (marked) marked.classList.remove("avTap");
            var t = e && e.target, onButton = t && t.closest && t.closest("button");
            if (!onButton && typeof window.omniaReplay === "function") window.omniaReplay();
        }, true);
    }
    function avStart(p, url){
        try { p.pause(); } catch(e){}
        try { p.currentTime = 0; } catch(e){}
        p.src = url;
        try { p.load(); } catch(e){}
        avLast(true);
        var prom = null;
        try { prom = p.play(); } catch(e) { dbg("play threw: " + e); return; }
        if (!prom || !prom.catch) return;
        prom.catch(function(err){
            dbg("play rejected: " + err);
            if (err && err.name === "NotAllowedError") { p.onended = null; avBlocked(); return; }
            if (url.charAt(0) === "/" || url.indexOf("data:") === 0) return;
            p.src = "/" + url;   /* some apps resolve media from the root */
            try { p.load(); } catch(e2){}
            try { var again = p.play(); if (again && again.catch) again.catch(function(){}); } catch(e3){}
        });
    }
    function playNoTag(btn){
        var file = avFileOf(btn), p = document.getElementById("dynPlayer");
        if (!file || !p) { dbg("nothing to play"); return; }
        var lead = p.onended && p.onended.avLeadIn;
        if (lead) p.onended = lead.then;   /* a clip asked for during the lead-in replaces it */
        if (Date.now() - avLast(false) <= CFG.AV_IDLE_MS) { avStart(p, file); return; }
        var then = p.onended, wake = function(){ p.onended = then; avStart(p, file); };
        wake.avLeadIn = { then: then };
        p.onended = wake;
        avStart(p, avSilence());
    }
    function avReplayWith(run){
        var last = -1e12;
        window.omniaReplay = function(){
            var now = Date.now();
            if (now - last < CFG.AV_REPLAY_GAP_MS) return;
            last = now;
            var p = document.getElementById("dynPlayer");
            if (p) { p.onended = null; try { p.pause(); } catch(e){} }
            run();
        };
        if (window.avKeys) return;
        window.avKeys = true;
        document.addEventListener("keydown", function(e){
            if (e.ctrlKey || e.metaKey || e.altKey || (e.key !== "r" && e.key !== "R")) return;
            var t = e.target || {}, tag = String(t.tagName || "").toUpperCase();
            if (tag === "INPUT" || tag === "TEXTAREA" || t.isContentEditable || (t.closest && t.closest("[contenteditable]"))) return;
            if (typeof window.omniaReplay === "function") window.omniaReplay();
        });
    }
</script>

<script>
    function revealHintInNghia() {
        var hintLink = document.querySelector(".nghia .hint");
        if (!hintLink) return;

        if (typeof hintLink.click === "function") {
            hintLink.click();
        }
    }

    setTimeout(revealHintInNghia, CFG.HINT_DELAY_SECONDS * 1000);
</script>

<script>
    /* Vietnamese meaning audio. The VI toggle is remembered for this Anki session; while it is
       on, the answer side reads the Vietnamese meaning about a second after its own clips end. */
    function viOn(){
        try { return localStorage.getItem("omniaViAudio") === "1"; } catch(e) { return !!window.omniaViOn; }
    }
    function setViOn(on){
        try { localStorage.setItem("omniaViAudio", on ? "1" : "0"); } catch(e) {}
        window.omniaViOn = on;
    }
    function paintVi(){
        var b = document.getElementById("bVi");
        if (!b) return;
        b.classList.toggle("on", viOn());
        b.setAttribute("aria-pressed", viOn() ? "true" : "false");
    }
    function playViNow(){
        var b = document.getElementById("bVi"), p = document.getElementById("dynPlayer");
        if (!b) return;
        if (p) p.onended = null;
        playNoTag(b);
    }
    function toggleViAudio(){
        setViOn(!viOn());
        paintVi();
        if (viOn()) playViNow();          /* switching it on lets you hear it once */
    }
    function omniaViAfter(){
        if (viOn() && document.getElementById("bVi")) setTimeout(playViNow, CFG.VI_DELAY_MS);
    }
    paintVi();
</script>
<script>
    /* Usage-pattern audio: a toggle remembered for this Anki session, like VI. While it is on,
       the answer side reads the usage pattern in its autoplay; switching it on plays it once. */
    function patOn(){
        try { return localStorage.getItem("omniaPatAudio") === "1"; } catch(e) { return !!window.omniaPatOn; }
    }
    function setPatOn(on){
        try { localStorage.setItem("omniaPatAudio", on ? "1" : "0"); } catch(e) {}
        window.omniaPatOn = on;
    }
    function paintPat(){
        var b = document.getElementById("bPat");
        if (!b) return;
        b.classList.toggle("on", patOn());
        b.setAttribute("aria-pressed", patOn() ? "true" : "false");
    }
    function togglePatAudio(btn){
        setPatOn(!patOn());
        paintPat();
        if (patOn()) { var p = document.getElementById("dynPlayer"); if (p) p.onended = null; playNoTag(btn); }
    }
    paintPat();
</script>
<script>
    /* Word web answer: the usage pattern when Pattern is on, then the Vietnamese meaning when VI
       is on; nothing else plays by itself. The word was heard on the front, and the synonym,
       antonym and family forms play from their ▶ buttons, which name the words this card shows. */
    (function(){
        function run(){
            var pat = document.getElementById("bPat"), p = document.getElementById("dynPlayer");
            if (!pat || !p || !patOn()) { omniaViAfter(); return; }
            p.onended = function(){ p.onended = null; omniaViAfter(); };
            playNoTag(pat);
        }
        avReplayWith(run);
        run();
    })();
</script>

<script>
(function(){
        /* One list item, "word (IPA) (Vietnamese): why", read into its parts. The parentheses are read as
           balanced groups, so a gloss may hold its own "(...)" or ":" (giữ (lời hứa)); the why starts at the
           first ":" after them. A lone group is the gloss when it has Vietnamese letters, the IPA otherwise.
           Returns null for text of another shape. */
        function omniaRelParse(text){
            var n = text.length, open = text.indexOf("("), colon = text.indexOf(":");
            var i = Math.min(open < 0 ? n : open, colon < 0 ? n : colon), word = text.slice(0, i).trim(), groups = [];
            while (i < n) {
                while (text.charAt(i) === " ") i++;
                if (text.charAt(i) !== "(") break;
                for (var j = i, depth = 0; j < n; j++) {
                    if (text.charAt(j) === "(") depth++;
                    else if (text.charAt(j) === ")" && --depth === 0) break;
                }
                if (j >= n) return null;
                groups.push(text.slice(i + 1, j).trim()); i = j + 1;
            }
            if (i < n && text.charAt(i) !== ":") return null;
            if (!word) return null;
            var vietnamese = /[àáạảãâầấậẩẫăằắặẳẵèéẹẻẽêềếệểễìíịỉĩòóọỏõôồốộổỗơờớợởỡùúụủũưừứựửữỳýỵỷỹđ]/i;
            var ipa = groups.length >= 2 || (groups.length && !vietnamese.test(groups[0])) ? groups[0] : "";
            var vi = groups.length >= 2 ? groups[1] : (groups.length && !ipa ? groups[0] : "");
            return { word: word, ipa: ipa, vi: vi, why: i < n ? text.slice(i + 1).trim() : "" };
        }
    omniaSayClean();
    document.querySelectorAll(".synExplained, .antSide").forEach(function(box){
        var rows = [];
        box.querySelectorAll("li").forEach(function(li){
            var text = (li.textContent || "").replace(/\s+/g, " ").trim();
            if (text) rows.push({ li: li, text: text, item: omniaRelParse(text) });
        });
        /* a table once one item is explained (a gloss or a why); an item that does not read is a plain row */
        if (!rows.some(function(r){ return r.item && (r.item.vi || r.item.why); })) {
            rows.forEach(function(r){ if (r.item) omniaSayIcon(r.li, r.item.word); });
            return;
        }
        var table = document.createElement("table");
        table.className = "synTable";
        rows.forEach(function(row){
            var text = row.text, item = row.item, tr = table.insertRow();
            if (!item) { var whole = tr.insertCell(); whole.className = "d"; whole.colSpan = 3; whole.textContent = text; return; }
            var w = tr.insertCell(); w.className = "w";
            var b = document.createElement("b"); b.textContent = item.word; w.appendChild(b); omniaSayIcon(w, item.word);
            if (item.ipa) {
                var ipa = document.createElement("span"); ipa.className = "ipaSmall";
                ipa.textContent = "/" + item.ipa + "/"; w.appendChild(ipa);
            }
            [[item.vi, "v"], [item.why, "d"]].forEach(function(cell){
                var td = tr.insertCell(); td.className = cell[1]; td.textContent = cell[0];
            });
        });
        if (box.querySelector("ul")) omniaDraw(box, table);
    });
    /* Word family ("Label: word (IPA) (vi)") and Phrasal Verb ("phrase: meaning") stay lists here. */
    function listed(li){ return (li.textContent || "").replace(/\s+/g, " ").trim(); }
    document.querySelectorAll(".wfBox li").forEach(function(li){
        omniaSayIcon(li, listed(li).replace(/^[A-Za-z]+( [A-Za-z]+)?:\s*/, "").split(/[(:,;]/)[0].trim());
    });
    document.querySelectorAll(".pvBox li").forEach(function(li){ omniaSayIcon(li, omniaPhrase(listed(li).split(":")[0])); });
})();
</script>

<div id="relLists" hidden><div class="rlSyn">{{Synonyms}}</div><div class="rlAnt">{{Antonyms}}</div></div>
<script>
    /* One synonym / antonym pair per review: a new card shows the closest synonym and the closest
       antonym, later reviews draw from the note's lists, the closer words more often.
       A rotated word's audio is the shared file _omnia_tts_<word>.mp3 (silent if it is not made yet). */
    /* The file of a word's sound, by the one rule all of Omnia names it with: lowercase, each run of
       spaces one "_", what a file name cannot hold left out, at most 120 bytes. The spaces are written
       out where a script and Omnia count different characters as one. */
    function omniaSoundName(word){
        var name = String(word || "").toLowerCase().replace(/[\s\x1c-\x1f\x85\ufeff]+/g, " ").trim();
        if (name.normalize) name = name.normalize("NFC");
        name = name.replace(/ /g, "_").replace(/[\[\]<>:"\/?*^\\|\x00-\x1f\x7f]/g, "");
        var chars = Array.from(name);
        while (chars.length && unescape(encodeURIComponent(chars.join(""))).length > 105) chars.pop();
        return chars.length ? "_omnia_tts_" + chars.join("") + ".mp3" : "";
    }
/* Random, overlapping walk through a word's synonyms (or antonyms). Deterministic per (card, review),
       so the question and answer sides agree; each review replays the earlier ones to know what was seen. */
    /* One list item, "word (IPA) (Vietnamese): why", read into its parts. The parentheses are read as
       balanced groups, so a gloss may hold its own "(...)" or ":" (giữ (lời hứa)); the why starts at the
       first ":" after them. A lone group is the gloss when it has Vietnamese letters, the IPA otherwise.
       Returns null for text of another shape. */
    function omniaRelParse(text){
        var n = text.length, open = text.indexOf("("), colon = text.indexOf(":");
        var i = Math.min(open < 0 ? n : open, colon < 0 ? n : colon), word = text.slice(0, i).trim(), groups = [];
        while (i < n) {
            while (text.charAt(i) === " ") i++;
            if (text.charAt(i) !== "(") break;
            for (var j = i, depth = 0; j < n; j++) {
                if (text.charAt(j) === "(") depth++;
                else if (text.charAt(j) === ")" && --depth === 0) break;
            }
            if (j >= n) return null;
            groups.push(text.slice(i + 1, j).trim()); i = j + 1;
        }
        if (i < n && text.charAt(i) !== ":") return null;
        if (!word) return null;
        var vietnamese = /[àáạảãâầấậẩẫăằắặẳẵèéẹẻẽêềếệểễìíịỉĩòóọỏõôồốộổỗơờớợởỡùúụủũưừứựửữỳýỵỷỹđ]/i;
        var ipa = groups.length >= 2 || (groups.length && !vietnamese.test(groups[0])) ? groups[0] : "";
        var vi = groups.length >= 2 ? groups[1] : (groups.length && !ipa ? groups[0] : "");
        return { word: word, ipa: ipa, vi: vi, why: i < n ? text.slice(i + 1).trim() : "" };
    }
    function omniaRelWalk(list, seedText, reps){
        /* The chip word (shown as ≈ / ≠ and spoken) is drawn over the whole list with weight
           CFG.DECAY^index / (1 + CFG.REPEAT * shown), shown = how many earlier reviews picked that word.
           DECAY: the closer the word, the likelier; each step down halves the chance, so five
           fresh words come up about 52 %, 26 %, 13 %, 6 % and 3 %. REPEAT: a word shown often comes up
           a little less: had the first word been shown 4 times and the others never, its weight drops
           to 1/1.1 and the five read 49 / 27 / 14 / 7 / 3 %. The earlier draws are replayed from the same seeds,
           so every side agrees with no storage. Review 0 (a new card) shows the closest one. */
        function hash(s){ var h = 2166136261 >>> 0; for (var i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 16777619) >>> 0; } return h; }
        function rng(seed){ return function(){ seed |= 0; seed = seed + 0x6D2B79F5 | 0; var t = Math.imul(seed ^ seed >>> 15, 1 | seed); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
        function weighted(items, rand){   /* closer words (earlier in the list) are a bit more likely */
            var w = items.map(function(it){ return 1 / (1 + 0.35 * list.indexOf(it)); }), sum = w.reduce(function(a, b){ return a + b; }, 0), x = rand() * sum;
            for (var i = 0; i < items.length; i++) { x -= w[i]; if (x <= 0) return items[i]; }
            return items[items.length - 1];
        }
        var seen = [], prev = [], answers = [], fresh = null;
        for (var r = 0; r <= reps; r++) {
            var rand = rng(hash(seedText + "|" + r)), unseen = list.filter(function(w){ return seen.indexOf(w) < 0; });
            answers = []; fresh = null;
            if (r === 0 || (unseen.length && rand() < 0.55)) { fresh = weighted(unseen.length ? unseen : list, rand); }
            if (prev.length) answers.push(prev[Math.floor(rand() * prev.length)]);          /* always one word from last time */
            if (fresh && answers.indexOf(fresh) < 0) answers.push(fresh);
            if (!fresh && !prev.length) answers.push(weighted(list, rand));
            /* more earlier words, by chance: none 40 %, one more 35 %, two more 25 % (at most 4 in all) */
            var others = seen.filter(function(w){ return answers.indexOf(w) < 0; });
            var x = rand(), extra = x < 0.40 ? 0 : (x < 0.75 ? 1 : 2);
            while (extra-- > 0 && others.length && answers.length < 4) {
                answers.push(others.splice(Math.floor(rand() * others.length), 1)[0]);
            }
            if (fresh && seen.indexOf(fresh) < 0) seen.push(fresh);
            prev = answers;
        }
        /* odds: this review's draw, word by word: its chance, how many earlier reviews showed it,
           and whether it is the one drawn (the ⓘ beside the chip lists them) */
        var chip = list[0], shown = list.map(function(){ return 0; }), odds = [];
        for (var cr = 0; cr <= reps; cr++) {
            var at = 0, cw = list.map(function(_, i){ return i ? 0 : 1; });
            if (cr > 0 && list.length > 1) {
                var draw = rng(hash(seedText + "|chip|" + cr));
                cw = list.map(function(_, i){ return Math.pow(CFG.DECAY, i) / (1 + CFG.REPEAT * shown[i]); });
                var cx = draw() * cw.reduce(function(a, b){ return a + b; }, 0);
                for (at = 0; at < list.length - 1; at++) { cx -= cw[at]; if (cx <= 0) break; }
            }
            if (cr === reps) {
                var total = cw.reduce(function(a, b){ return a + b; }, 0);
                odds = list.map(function(w, i){ return { word: w, p: cw[i] / total, shown: shown[i], drawn: i === at }; });
            }
            chip = list[at]; shown[at]++;
        }
        /* the quiz takes the chip word as its answer, so it is always one of the right answers */
        if (chip && answers.indexOf(chip) < 0) answers = [chip].concat(answers).slice(0, 4);
        return { answers: answers, fresh: fresh, seen: seen, chip: chip, odds: odds };
    }
    window.omniaRelPick = window.omniaRelPick || function(kind){
        var box = document.getElementById("relLists");
        if (!box) return null;
        function entries(sel){
            var out = [];
            box.querySelectorAll(sel + " li").forEach(function(li){
                var t = (li.textContent || "").replace(/\s+/g, " ").trim();
                var w = t.replace(/\s*[(:].*$/, "").trim();
                if (w) out.push(w);
            });
            return out;
        }
        function gloss(sel, word){
            var vi = "";
            box.querySelectorAll(sel + " li").forEach(function(li){
                var item = omniaRelParse((li.textContent || "").replace(/\s+/g, " ").trim());
                if (item && !vi && item.word.toLowerCase() === word.toLowerCase()) vi = item.vi;
            });
            return vi;
        }
        var list = entries(kind === "syn" ? ".rlSyn" : ".rlAnt");
        if (!list.length) return null;
        var mm = window.omniaCard || {};
        var reps = (typeof mm.reps === "number") ? mm.reps : Math.floor(Date.now() / 864e5) % 50;
        var seed = String(mm.card_id || (document.querySelector(".wwHead, .word") || {}).textContent || "") + "|" + kind;
        var walk = omniaRelWalk(list, seed, reps), word = walk.chip;
        return { word: word, vi: gloss(kind === "syn" ? ".rlSyn" : ".rlAnt", word), all: list, answers: walk.answers,
                 odds: walk.odds, audio: omniaSoundName(word) };
    };
    /* A small ⓘ at the end of host (a chip's Vietnamese): hover, or tap, shows every word of the
       list with its chance this review, how many earlier reviews showed it, and ▸ on the one drawn.
       A tap on it stays on it: the chip around it never sees the click. */
    function omniaOddsTip(host, sign, pick){
        if (!host || !pick || !pick.odds || !pick.odds.length) return;
        var old = host.querySelector(".oddsI");
        if (old) old.parentNode.removeChild(old);
        function cell(parent, cls, text){
            var c = document.createElement("span");
            c.className = cls; c.textContent = text; parent.appendChild(c); return c;
        }
        var btn = document.createElement("span"), tip = document.createElement("span");
        btn.className = "oddsI"; btn.setAttribute("role", "button"); btn.setAttribute("tabindex", "0");
        btn.setAttribute("aria-label", "chance of each word");
        cell(btn, "oddsMark", "ⓘ");
        tip.className = "oddsTip";
        cell(tip, "oddsHead", sign + " chance of each word (this review)");
        pick.odds.forEach(function(o, n){
            var cls = o.drawn ? " drawn" : "";
            cell(tip, "oddsN" + cls, (o.drawn ? "▸ " : "") + (n + 1) + ".");
            cell(tip, "oddsW" + cls, o.word);
            cell(tip, "oddsP" + cls, Math.round(o.p * 100) + "%");
            cell(tip, "oddsS" + cls, "· shown " + o.shown + "×");
        });
        btn.appendChild(tip);
        btn.addEventListener("click", function(e){ if (e && e.stopPropagation) e.stopPropagation(); btn.classList.toggle("open"); });
        host.appendChild(btn);
    }
</script>
<script>
    (function(){
        var data = document.getElementById("wwData"), quiz = {};
        try { quiz = JSON.parse((data || {}).textContent || "{}"); } catch(e) {}
        var day = Math.floor(Date.now() / 864e5), changed = false, picks = {};
        var panel = document.getElementById("wwPanel"), back = !!panel && panel.getAttribute("data-side") === "back";
        [["syn", ".wwSyn"], ["ant", ".wwAnt"]].forEach(function(k){
            var pick = window.omniaRelPick && window.omniaRelPick(k[0]);
            if (!pick) return;
            picks[k[0]] = pick;
            var slot = document.querySelector("#wwPanel " + k[1]);
            var origW = slot && slot.querySelector(".wwBlank") ? slot.querySelector(".wwBlank").getAttribute("data-answer") : "";
            if (slot && pick.word !== origW) {
                var blank = slot.querySelector(".wwBlank"), vi = slot.querySelector(".wwVi"), play = slot.querySelector(".wwPlay");
                if (blank) blank.setAttribute("data-answer", pick.word);
                if (vi) vi.textContent = pick.vi;
                if (vi && back) omniaOddsTip(vi, k[0] === "syn" ? "≈" : "≠", pick);   /* the front would give the answer away */
                if (play && pick.audio) play.setAttribute("data-file", pick.audio);
            }
        });
        [["syn", "ant"], ["ant", "syn"]].forEach(function(k){
            var pick = picks[k[0]], q = quiz[k[0]];
            if (!pick || !q || !q.options) return;
            var answers = pick.answers || [pick.word];
            var same = pick.all.map(function(w){ return w.toLowerCase(); });
            var other = picks[k[1]] ? picks[k[1]].word : null;
            var wrong = q.options.filter(function(o){ return same.indexOf(String(o).toLowerCase()) < 0 && o !== other; });
            q.answer = pick.word;
            q.answers = answers;
            q.options = answers.concat(other ? [other] : []).concat(wrong).slice(0, Math.max(4, answers.length + 3));
            changed = true;
        });
        if (changed && data) data.textContent = JSON.stringify(quiz);
    })();
</script>
<script>
/* Word web: closest synonym (≈), closest antonym (≠) and a word-family form, as one card.
   The task is a cue: first letter + Vietnamese gloss, recall silently; auto-flip friendly
   (the choice and typed rounds are kept for a template that asks for them).
   A finished interactive task reports its score so the grade is real, then flips by itself.
   Keys: 1-4 pick an option in the current blank; Enter checks a typed answer.
   Never write a field reference in this script: Anki renders it, even inside a comment. */
(function(){
    var panel = document.getElementById("wwPanel");
    if (!panel) return;
    var side = panel.getAttribute("data-side");
    var quiz = {};
    try { quiz = JSON.parse((document.getElementById("wwData") || {}).textContent || "{}"); } catch(e) { quiz = {}; }
    var m = window.omniaCard || {};
    var format = side === "back" ? "reveal" : "cued";
    var started = Date.now(), results = {}, total = 0;

    function norm(s){ return (s || "").toLowerCase().replace(/\s+/g, " ").trim(); }
    function seeded(list, seed){
        var out = list.slice(), h = 0;
        for (var i = 0; i < seed.length; i++) h = (h * 31 + seed.charCodeAt(i)) >>> 0;
        for (var j = out.length - 1; j > 0; j--) { h = (h * 1103515245 + 12345) >>> 0; var k = h % (j + 1); var t = out[j]; out[j] = out[k]; out[k] = t; }
        return out;
    }
    function hint(word){
        return word.split(" ").map(function(w){ return w.charAt(0) + w.slice(1).replace(/[A-Za-z]/g, "_"); }).join(" ");
    }
    function setBlank(el, text, cls){
        el.textContent = text;
        el.className = "wwBlank" + (cls ? " " + cls : "");
    }

    var slots = [];
    panel.querySelectorAll(".wwSlot").forEach(function(s){
        var key = s.getAttribute("data-slot"), blank = s.querySelector(".wwBlank");
        slots.push({ key: key, el: s, blank: blank, opts: s.querySelector(".wwOpts"),
                     answer: blank.getAttribute("data-answer"), q: quiz[key] });
    });
    var fam = panel.querySelector(".wwFam");
    if (fam && quiz.family && quiz.family.sentence) {
        var sentence = fam.querySelector(".wwFamSentence");
        var parts = quiz.family.sentence.split("___");
        sentence.innerHTML = "";
        sentence.appendChild(document.createTextNode(parts[0] || ""));
        var b = document.createElement("span"); sentence.appendChild(b);
        sentence.appendChild(document.createTextNode(parts[1] || ""));
        slots.push({ key: "fam", el: fam, blank: b, opts: fam.querySelector(".wwOpts"),
                     answer: quiz.family.answer, q: quiz.family, pos: quiz.family.pos });
    } else if (fam) {
        fam.classList.add("noTask");
    }

    function finish(){
        var correct = 0;
        for (var k in results) if (results[k]) correct++;
        var st = document.getElementById("wwStatus");
        if (st) st.textContent = correct + " / " + total;
        if (typeof pycmd === "function") {
            pycmd("omnia:answer:quiz:" + correct + ":" + total + ":" + (Date.now() - started)
                  + (m.card_id ? ":" + m.card_id : ""));   /* the card id stops a late report grading the next card */
            setTimeout(function(){ pycmd("ans"); }, correct === total ? CFG.FLIP_AFTER_RIGHT_MS : CFG.FLIP_AFTER_WRONG_MS);
        }
    }
    function answered(slot, ok){
        if (slot.key in results) return;
        results[slot.key] = ok;
        slot.el.classList.add(ok ? "right" : "wrong");
        setBlank(slot.blank, slot.answer, ok ? "good" : "bad");
        if (Object.keys(results).length === total) finish();
        else focusNext();
    }
    var current = null;
    function focusNext(){
        current = null;
        slots.forEach(function(s){ s.el.classList.remove("active"); });
        for (var i = 0; i < slots.length; i++) {
            if (slots[i].task && !(slots[i].key in results)) { current = slots[i]; current.el.classList.add("active"); break; }
        }
    }

    slots.forEach(function(s){
        if (format === "reveal") {
            setBlank(s.blank, s.answer, "good");
            return;
        }
        var options = s.q && s.q.options;
        if (format === "choice" && options && options.length >= 3 && s.q.answers && s.q.answers.length > 1) {
            /* several right answers: tick every word that fits, then check (Enter or ✓) */
            s.task = true; total++;
            var rights = s.q.answers.map(norm);
            setBlank(s.blank, "?", "empty");
            var tip = document.createElement("div"); tip.className = "wwHint"; tip.textContent = "select all that fit";
            s.opts.parentNode.insertBefore(tip, s.opts);
            seeded(options, s.answer + s.key).forEach(function(opt, i){
                var btn = document.createElement("button");
                btn.type = "button"; btn.className = "wwOpt"; btn.textContent = (i + 1) + "  " + opt;
                btn.setAttribute("data-w", opt);
                btn.addEventListener("click", function(){ if (!(s.key in results)) btn.classList.toggle("sel"); });
                s.opts.appendChild(btn);
            });
            var check = document.createElement("button");
            check.type = "button"; check.className = "wwOpt wwCheck"; check.textContent = "✓ check";
            s.check = function(){
                if (s.key in results) return;
                var ok = true;
                s.opts.querySelectorAll(".wwOpt[data-w]").forEach(function(o){
                    var right = rights.indexOf(norm(o.getAttribute("data-w"))) >= 0, picked = o.classList.contains("sel");
                    o.classList.remove("sel");
                    if (right && picked) o.classList.add("good");
                    else if (right) { o.classList.add("missed"); ok = false; }
                    else if (picked) { o.classList.add("bad"); ok = false; }
                });
                check.disabled = true;
                s.answer = s.q.answers.join(", ");
                answered(s, ok);
            };
            check.addEventListener("click", s.check);
            s.opts.appendChild(check);
        } else if (format === "choice" && options && options.length >= 3) {
            s.task = true; total++;
            setBlank(s.blank, s.key === "fam" ? "\u00a0" : "?", "empty");
            seeded(options, s.answer + s.key).forEach(function(opt, i){
                var btn = document.createElement("button");
                btn.type = "button"; btn.className = "wwOpt"; btn.textContent = (i + 1) + "  " + opt;
                btn.addEventListener("click", function(){
                    if (s.key in results) return;
                    var ok = norm(opt) === norm(s.answer);
                    btn.classList.add(ok ? "good" : "bad");
                    if (!ok) s.opts.querySelectorAll(".wwOpt").forEach(function(o){
                        if (norm(o.textContent.replace(/^\d+\s+/, "")) === norm(s.answer)) o.classList.add("good");
                    });
                    answered(s, ok);
                });
                s.opts.appendChild(btn);
            });
        } else if (format === "produce" && s.answer) {
            s.task = true; total++;
            var input = document.createElement("input");
            input.type = "text"; input.className = "wwInput"; input.autocomplete = "off";
            input.placeholder = s.key === "fam" ? (s.pos || "form") : hint(s.answer).charAt(0) + "…";
            input.addEventListener("keydown", function(ev){
                if (ev.key !== "Enter") return;
                ev.preventDefault(); ev.stopPropagation();
                answered(s, norm(input.value) === norm(s.answer));
            });
            s.blank.textContent = ""; s.blank.className = "wwBlank empty";
            s.blank.appendChild(input);
        } else {
            setBlank(s.blank, s.answer ? hint(s.answer) : "", "cue");   /* cued: recall it silently */
            s.blank.addEventListener("click", function(){ setBlank(s.blank, s.answer, "good"); });
        }
    });
    panel.classList.add("fmt-" + format);
    focusNext();
    if (current && format === "produce") { var f = current.blank.querySelector("input"); if (f) f.focus(); }

    document.addEventListener("keydown", function(ev){
        if (format !== "choice" || !current) return;
        if (ev.key === "Enter" && current.check) { ev.preventDefault(); ev.stopPropagation(); current.check(); return; }
        var n = parseInt(ev.key, 10);
        if (n >= 1 && n <= 4) {
            var btns = current.opts.querySelectorAll(".wwOpt");
            if (btns[n - 1]) { ev.preventDefault(); ev.stopPropagation(); btns[n - 1].click(); }
        }
    }, true);
})();
</script>

```

## Styling

```css
.card {
 font-family: arial;
 font-size: 20px;
 text-align: center;
 color: black;
 background-color: white;
}

.hint {
	color: #CC0000;
}
.space {
	margin: 5px;
}
.spaceSmall {
	margin: 10px;
}

.word {
 	box-shadow: 0 4px 8px 0 rgba(0,0,0,0.2);
 	transition: 0.3s;
 	background-color: #F7F6E7;
	border: solid #035397;
	color: #035397;
	padding: 10px 15px 10px 15px;
	border-radius:8px;
	font-family: 'Verdana', cursive;
	font-size: 150%; 
	text-align: center;
	margin: 0 auto;
 	width:fit-content;
 	width:-webkit-fit-content; 
	width:-moz-fit-content;
}

.nightMode .word {
	color: lightblue;
	border-color: #82c4fd;
	background-color: black;
}

.ipa {
font-family: arial;
font-size: 20px;
text-align:center;
color: blue;
}

.nightMode .ipa {
color: lightblue;
}

.class {
 	transition: 0.3s;
 	background-color: #a500ff;
	color: white;
	padding: 5px 5px 5px 5px;
	border-radius:8px;
	font-family: 'Verdana', cursive;
	font-size: 100%; 
	text-align: center;
	margin: 0 auto;
 	width:fit-content;
 	width:-webkit-fit-content; 
	width:-moz-fit-content;
}

.nghia {
  color: #CC0000;
  box-shadow: 0 4px 8px 0 rgba(0,0,0,0.2);
  transition: 0.3s;
  background-color:#BEF6F0;
  border: solid #CCCCFF;
  padding: 10px 15px 10px 15px;
  border-radius:8px;
  font-family: 'Verdana', cursive;
  font-size: 21px; 
  text-align: center;
  margin: 0 auto;
  width:fit-content;
  width:-webkit-fit-content; 
  width:-moz-fit-content;
}

.nightMode .nghia {
	color: #CC0000;
	background-color: black;
	border-color: #ffcccc;
}

.definition {
  box-shadow: 0 4px 8px 0 rgba(0,0,0,0.2);
  transition: 0.3s;
  background-color:#ffc04d;80beaf;
  color:#003333;
  padding: 10px 10px 10px 10px;
  border-radius: 20px;
  font-family: 'arial', cursive;
  font-size:20px; 
  text-align: center;
  width: 80%;
  margin: 0 auto;
  width:fit-content;
  width:-webkit-fit-content; 
  width:-moz-fit-content;
}

.audio {
text-align: center;
}

.img {
text-align: center;
}

img{
	width: auto;
    height: auto;
    max-height: 400px;
    border-radius: 20px;
	border: solid 1px black;
}

.example {
font-family: verdana;
font-size: 100%;
text-align: justify;
padding: 10px;
border-left: solid 20px;
border-color: blue;
background-color: #dbf6e9;
border-radius: 15px 15px 15px 15px;
}
.nightMode .example {
color:black;
}

.example1 {
font-family: verdana;
font-size: 100%;
text-align: left;
padding: 10px;
border-left: solid 20px;
border-color:green;
background-color: #a8dda8;
border-radius: 15px 15px 15px 15px;
}

.nightMode .example1 {
color:black;
}

.mnemonic {
padding-top: 5px;
text-align: center;
}

.therasus {
font-family: arial;
font-size: 20px;
text-align: center;
padding: 10px;
color: black;
border-style: solid;
max-width: 100%;
background-color: #d6c0eb;
border-width: 5px;
border-color: transparent;
-webkit-border-radius: 5px;
-moz-border-radius: 5px;
border-radius: 15px;
margin: 0 auto;
width:fit-content;
width:-webkit-fit-content; 
width:-moz-fit-content;
}

input[type=text] {
max-width: 100%;
text-align: center;
padding: 5px 0px;
margin: 8px 0;
box-sizing: border-box;
border-radius: 10px;
border-color: #035397;
background-color: #F5F5F5;
font-size: 200%;
}
.nightMode input[type=text] {
border-color: #82c4fd;
background-color: black;
}

#typeans {
 padding-top: 0.5em;
 text-align: center;
 max-width: 300px;
height: auto;
font-size: 140%;
}
input#typeans {
 border-radius: 20px;
}
.nightMode #typeans span {background-color: black;}
#typeans span {background-color:#F7F6E7;}
.typeBad {color: #dc322f;font-weight:bold;font-size: 100%;}
.typeMissed, .typePass { color: #268bd2;font-weight:bold;font-size: 100%;}
.typeGood{color: #2ed85a;font-weight:bold;} 
/* The comparison after a typed or spoken answer, compact: "given → word" on one line, so the
   back's own blocks (word family, phrasal verbs) stay in view. */
.word--typed { padding: 4px 14px; font-size: 115%; }
.word #typeans { padding-top: 0; max-width: none; font-size: 100%; }
.word #typeans br { display: none; }
.word #typeans #typearrow { display: inline-block; transform: rotate(-90deg); margin: 0 0.35em; }


.type {
  box-shadow: 0 4px 8px 0 rgba(0,0,0,0.2);
text-align: center;
color: black;
font-family: arial;
font-size: 110%;
background-color: #F7F6E7;
border: 3px solid  #035397;
padding: 15px 15px 15px 15px;
 border-radius:8px;
 margin: 0 auto;
 width:fit-content;
 width:-webkit-fit-content; 
 width:-moz-fit-content;
}

.nightMode .type {
background-color: black;
border-color: #82c4fd;
}

.nightMode .btn-play {
    border-radius: 10px;
    border: none;
    padding: 10px;
    color: white;
    border-radius: 7px;
    transition: all 0.2s;
    margin: px;
    border-bottom: 4px solid #035397;
    background: #046ec9;
}

.btn-play {
    border-radius: 10px;
    border: none;
    padding: 10px;
    color: white;
    border-radius: 7px;
    transition: all 0.2s;
    margin-top: 5px;
	margin-bottom: 5px;
    border-bottom: 4px solid #035397;
    background: #046ec9;
}

.btn-play:active{
    transform: scaleX(0.9) translateY(4px);
}
.btn-play:focus{
    outline-style:none;
}

/* The app blocked sound until a tap: the first ▶ asks for one (the tap plays the side). */
.avTap {
    outline: 3px solid #f59e0b;
    outline-offset: 2px;
    animation: avTapPulse 1s ease-in-out infinite alternate;
}
@keyframes avTapPulse {
    from { outline-color: #f59e0b; }
    to { outline-color: transparent; }
}

.btn-play-de {
	color: black;
    border-radius: 10px;
    border: none;
    padding: 10px;
    color: black;
    border-radius: 7px;
    transition: all 0.2s;
    margin-top: 5px;
	margin-bottom: 5px;
    border-bottom: 4px solid #ff9e11;
    background: #FFB344;
}

.nightMode .btn-play-de {
	color: black;
    border-radius: 10px;
    border: none;
    padding: 10px;
    color: black;
    border-radius: 7px;
    transition: all 0.2s;
    margin-top: 5px;
	margin-bottom: 5px;
    border-bottom: 4px solid #ff9e11;
    background: #FFB344;
}

.btn-play-de:active{
    transform: scaleX(0.9) translateY(4px);
}
.btn-play-de:focus{
    outline-style:none;
}

.btn-play1 {
    border-radius: 10px;
    border: none;
    padding: 10px;
    color: white;
    border-radius: 7px;
    transition: all 0.2s;
    margin-top: 5px;
	margin-bottom: 5px;
    border-bottom: 4px solid #43A047;
    background: #4CAF50;
}

.nightMode .btn-play1 {
    border-radius: 10px;
    border: none;
    padding: 10px;
    color: white;
    border-radius: 7px;
    transition: all 0.2s;
    margin-top: 5px;
	margin-bottom: 5px;
    border-bottom: 4px solid #43A047;
    background: #4CAF50;
}

.btn-play1:active{
    transform: scaleX(0.9) translateY(4px);
}
.btn-play1:focus{
    outline-style:none;
}

.btn-play2 {
    border-radius: 10px;
    border: none;
    padding: 10px;
    color: white;
    border-radius: 7px;
    transition: all 0.2s;
    margin-top: 5px;
	margin-bottom: 5px;
    border-bottom: 4px solid #1a1aff;
    background: #4d4dff;
}

.nightMode .btn-play2 {
    border-radius: 10px;
    border: none;
    padding: 10px;
    color: white;
    border-radius: 7px;
    transition: all 0.2s;
    margin-top: 5px;
	margin-bottom: 5px;
    border-bottom: 4px solid #1a1aff;
    background: #4d4dff;
}

.btn-play2:active{
    transform: scaleX(0.9) translateY(4px);
}
.btn-play2:focus{
    outline-style:none;
}

.compact {
  font-size: 12px;
  padding: 2px 6px;
  border-width: 1px;
  line-height: 1.2;
}

.compact2 {
  font-size: 16px;
  padding: 3px 7px;
  border-width: 2px;
  line-height: 1.5;
}

/*Start of style added by resize image add-on. Don't edit directly or the edition will be lost. Edit via the add-on configuration */
.mobile .card img {height:unset  !important; width:unset  !important;}
/*End of style added by resize image add-on*/
/* --- 3-column top layout --- */
/* --- Top layout: 3 columns + 2 rows (Syn/Ant aligned with Definition) --- */
.topGrid{
  display: grid;
  grid-template-columns: 240px minmax(520px, 1fr) 240px; /* 2 side bằng nhau */
  grid-template-rows: auto auto;
  column-gap: 16px;
  row-gap: 12px;
  width: 100%;
  margin: 0 auto;
}

/* Center column occupies BOTH rows */
.centerCol{
  grid-column: 2;
  grid-row: 1 / span 2;
  text-align: center;
}

/* Synonyms + Antonyms are placed on row 2 (definition level) */
.leftSide{
  grid-column: 1;
  grid-row: 2;
  display: flex;
  justify-content: flex-end;  /* đẩy box về phía giữa */
}

.rightSide{
  grid-column: 3;
  grid-row: 2;
  display: flex;
  justify-content: flex-start; /* đẩy box về phía giữa */
}

.side{
  display: flex;
  justify-content: center;
}

/* Button row stays compact and centered */
.btnRow{
  display: flex;
  justify-content: center;
  gap: 10px;
  flex-wrap: wrap;
  margin-top: 8px;
}


/* Synonyms/Antonyms: tighter padding, left aligned, purple accent bar */
.therasus.sideBox{
  width: 100%;
  max-width: none;
  box-sizing: border-box;

  /* spacing */
  padding: 10px 12px;          /* nhỏ hơn trước */
  margin: 0;

  /* layout */
  text-align: left;            /* căn trái */
  line-height: 1.35;

  /* look */
  background-color: #d6c0eb;   /* giữ nền tím hồng hiện tại */
  border: none;                /* bỏ border cũ để nhìn gọn */
  border-radius: 15px;

  /* accent bar (giống example) */
  border-left: 14px solid #6a1bb5;  /* tím đậm */
  box-shadow: 0 4px 8px 0 rgba(0,0,0,0.15);

}

/* Responsive: stack into one column on small screens */
@media (max-width: 900px){
  .topGrid{
    grid-template-columns: 1fr;
    grid-template-rows: auto;
  }

  .centerCol{
    grid-column: 1;
    grid-row: auto;
  }

  .leftSide,
  .rightSide{
    grid-column: 1;
    grid-row: auto;
    justify-content: center;
  }
}

/* --- Example 1 | Image | Example 2 --- */
.egGrid{
  display: grid;
  grid-template-columns: minmax(280px, 1fr) minmax(320px, 520px) minmax(280px, 1fr);
  gap: 16px;
  align-items: start;
  width: 100%;
  margin: 12px auto 0;
}

.egCol{
  text-align: left;
}

/* center image column */
.midEg{
  display: flex;
  justify-content: center;
  align-items: flex-start;
}

/* make image behave nicely inside middle column */
.midEg img{
  max-width: 100%;
  height: auto;
  max-height: 420px; /* bạn có thể tăng/giảm */
}

/* On small screens: stack vertically */
@media (max-width: 900px){
  .egGrid{
    grid-template-columns: 1fr;
  }
  .egCol{
    text-align: left;
  }
  .midEg{
    justify-content: center;
  }
}

.exampleVN{
  font-size: 80%;     /* chỉnh 80–90% tuỳ mắt */
  line-height: 1.35;
  opacity: 0.95;      /* hơi dịu, dễ đọc */
}

.gapAfterVN{ height: 30px; }  /* hoặc 20px nếu bạn thích thoáng hơn */

/* Word Family / Phrasal Verb boxes: lighter + smaller text */
.extraBox{
  text-align: left;
  padding: 10px 12px;
  border-radius: 14px;
  line-height: 1.35;

  font-size: 70%;          /* nhỏ hơn */
  color: #111;

  background: #f6f2ff;     /* mặc định (tím rất nhạt) */
  box-shadow: 0 4px 10px rgba(0,0,0,0.12);
  border-left: 10px solid transparent;
}

/* Word Family (soft purple) */
.wfBox{
  background: #eef5ff;          /* tím nhạt */
  border-left-color: #6a1bb5;   /* tím đậm */
}

/* Etymology (soft sand): imported data, shown only when the field is filled */
.etyBox{
  background: #fbf7ea;
  border-left-color: #a08a3c;
}
.etyTitle{ font-size: 11px; font-weight: 700; letter-spacing: .6px; text-transform: uppercase; color: #a08a3c; margin-bottom: 4px; }

/* Phrasal Verb (soft blue) */
.pvBox{
  background: #eef5ff;          /* xanh nhạt */
  border-left-color: #035397;   /* xanh đậm */
}

/* Night mode (still readable) */
.nightMode .extraBox{
  background: #141414;
  color: #eaeaea;
  box-shadow: 0 4px 10px rgba(0,0,0,0.35);
}
.nightMode .wfBox{ border-left-color: #82c4fd; }
.nightMode .etyBox{ border-left-color: #c9b26b; }
.nightMode .pvBox{ border-left-color: #82c4fd; }







/* --- HTML lists in the Synonyms / Antonyms / word-family / phrase boxes (2026-11) --- */
.therasus ul, .extraBox ul { margin: 0; padding-left: 1.2em; text-align: left; }
.therasus li, .extraBox li { margin: 2px 0; }


/* --- 2026-11-13 layout: Synonyms | Note | centre | Antonyms --- */
.topGrid{ grid-template-columns: 250px 170px minmax(420px, 1fr) 360px; grid-template-rows: auto auto; }
.leftSide{ grid-column: 1; grid-row: 1 / span 2; }
.noteSide{ grid-column: 2; grid-row: 1 / span 2; }
.centerCol{ grid-column: 3; grid-row: 1 / span 2; }
.rightSide{ grid-column: 4; grid-row: 1 / span 2; }
/* Side columns end level with the centre's button row: they fill the row the centre sets and
   scroll inside, so a long list never stretches the grid and hollows out the middle. */
.leftSide, .noteSide, .rightSide{ position: relative; min-height: 120px; display: block; }
.leftSide > .sideBox, .rightSide > .sideBox, .noteSide > .noteBox{
  position: absolute; inset: 0; overflow-y: auto; margin: 0; box-sizing: border-box; }
.therasus.synSide{ font-size: 15px; line-height: 1.3; }
.therasus.antSide{ font-size: 13px; line-height: 1.3; background-color: #fde7e7; border-left-color: #c62828; }
.nightMode .therasus.antSide{ border-left-color: #ff8a80; }
.noteBox{ border: 2px dashed #c9b26b; border-radius: 12px; padding: 8px 10px; text-align: left;
  font-size: 14px; color: #6e5a00; background: #fffbea; }
.noteTitle{ font-size: 11px; font-weight: 700; letter-spacing: .6px; text-transform: uppercase; color: #a08a3c; margin-bottom: 4px; }
.nightMode .noteBox{ background: #1f1b0e; color: #e3c766; border-color: #6b5a24; }

/* HTML lists: one tight line per bullet, never a blank line between them */
.therasus ul, .extraBox ul { margin: 0; padding-left: 1.2em; text-align: left; }
.therasus li, .extraBox li { margin: 1px 0; }
.therasus ul br, .extraBox ul br { display: none; }

/* Narrower windows (≈1000–1400 px): shrink the side columns instead of clipping the right one */
@media (max-width: 1400px){
  .topGrid{ grid-template-columns: 200px 130px minmax(320px, 1fr) 280px; column-gap: 10px; }
  .egGrid{ grid-template-columns: minmax(220px, 1fr) minmax(220px, 380px) minmax(220px, 1fr); gap: 10px; }
}

@media (max-width: 900px){
  .topGrid{ grid-template-columns: 1fr; }
  .leftSide, .noteSide, .centerCol, .rightSide{ grid-column: 1; grid-row: auto; }
  .leftSide > .sideBox, .rightSide > .sideBox, .noteSide > .noteBox{ position: static; }
}

/* Synonyms as a table: word | Vietnamese | nuance, no header */
.synTable{ width: 100%; border-collapse: collapse; text-align: left; color: inherit; font-size: inherit; font-family: inherit; line-height: inherit; }
.synTable td{ color: inherit; font-size: inherit; }
.synTable td{ padding: 3px 8px; vertical-align: top; border-bottom: 1px solid rgba(128,128,128,.25); }
.synTable tr:last-child td{ border-bottom: 0; }
.synTable td.w{ font-weight: 700; white-space: nowrap; }
.synTable td.v{ white-space: nowrap; color: #1a7f37; }
.nightMode .synTable td.v{ color: #7ee2a8; }

/* IPA under the word in the explained tables; the narrow right column wraps its cells. A shade
   heavier than regular but under the word's bold: Arial has no 500 face, so a hairline stroke adds
   the weight. Night mode lifts it (≥ 9:1 on the dark boxes, still a little dimmer than the word). */
.sayWord{ border: 0; background: none; padding: 0 2px; margin: 0 0 0 3px; font: inherit; font-size: 72%; line-height: 1; opacity: .55; cursor: pointer; vertical-align: middle; -webkit-text-stroke: 0; }
.sayWord::before{ content: "\1F50A"; }
.sayWord:hover{ opacity: 1; }
.sayWord.making{ animation: sayMaking 1s ease-in-out infinite alternate; }
@keyframes sayMaking{ from{ opacity: .2; } to{ opacity: .9; } }
.synTable .ipaSmall{ display: block; font-weight: 500; -webkit-text-stroke: .2px currentColor; font-size: 93%; opacity: .75; white-space: nowrap; }
.nightMode .synTable .ipaSmall{ opacity: .9; }
.antSide .synTable td.w, .antSide .synTable td.v{ white-space: normal; }
.antSide .synTable td{ padding: 3px 5px; }
.antSide .synTable td.v{ color: #b3261e; }
.nightMode .antSide .synTable td.v{ color: #b3261e; }

/* --- 2026-11-16 layout v3: both rows share the columns  side | centre | side --- */
.topGrid.v3, .egGrid.v3{
  display: grid; grid-template-columns: minmax(0, 1fr) minmax(420px, 540px) minmax(0, 1fr);
  column-gap: 16px; grid-template-rows: auto; align-items: stretch; width: 100%; margin: 0 auto;
}
.egGrid.v3{ margin-top: 12px; align-items: start; }
.topGrid.v3 .leftBlock{ grid-column: 1; grid-row: 1; }
.topGrid.v3 .centerCol{ grid-column: 2; grid-row: 1; }
.topGrid.v3 .rightBlock{ grid-column: 3; grid-row: 1; }
/* Side blocks are exactly as tall as the centre (word … buttons) and scroll inside. */
.v3 .sideBlock{ position: relative; min-height: 150px; }
.v3 .sideInner{ position: absolute; inset: 0; display: flex; gap: 12px; }
.v3 .sideCell{ position: relative; min-width: 0; }
.v3 .synCell{ flex: 1.8; } .v3 .noteCell{ flex: 1; } .v3 .antCell{ flex: 1; }
.v3 .sideCell > .sideBox, .v3 .sideCell > .noteBox{
  position: absolute; inset: 0; overflow-y: auto; margin: 0; box-sizing: border-box; width: auto; }
.v3 .therasus.synSide{ font-size: 13px; line-height: 1.3; background-color: #e8f1fb; border-left: 14px solid #0b5cad; }
.nightMode .v3 .therasus.synSide{ background-color: #dde9f7; }
.v3 .synSide .synTable td.v{ color: #1a7f37; }
.v3 .synSide .synTable td.w, .v3 .synSide .synTable td.v{ white-space: normal; }
.v3 .synSide .synTable td{ padding: 3px 5px; }
.v3 .egCol{ text-align: left; }
.v3 .midEg{ display: flex; justify-content: center; }

@media (max-width: 900px){
  .topGrid.v3, .egGrid.v3{ grid-template-columns: 1fr; }
  .topGrid.v3 .leftBlock, .topGrid.v3 .centerCol, .topGrid.v3 .rightBlock{ grid-column: 1; grid-row: auto; }
  .v3 .sideInner{ position: static; flex-direction: column; }
  .v3 .sideCell > .sideBox, .v3 .sideCell > .noteBox{ position: static; }
}

/* --- 2026-11-16 v3b: side boxes only as tall as their content (capped at the centre's height) --- */
.v3 .sideCell > .sideBox, .v3 .sideCell > .noteBox{ inset: 0 0 auto 0; height: auto; max-height: 100%; }
.v3 .noteCell{ flex: 1; } .v3 .antCell{ flex: 1; }
.v3 .noteBox.collapsed{ display: none; }
.v3 .noteBtn{ position: absolute; top: 0; left: 0; border: 2px dashed #c9b26b; background: transparent;
  color: #a08a3c; border-radius: 10px; padding: 6px 12px; font-size: 13px; cursor: pointer; }
.v3 .noteBtn:hover{ background: rgba(201,178,107,.12); }
.v3 .noteBtn.hidden{ display: none; }
.noteBox [contenteditable]{ outline: none; min-height: 1.4em; }
.noteBox [contenteditable]:focus{ box-shadow: inset 0 -2px 0 #c9b26b; }

/* --- 2026-11-16 v3c: short side boxes sit at the BOTTOM of their cell, level with the buttons --- */
.v3 .sideCell > .sideBox, .v3 .sideCell > .noteBox{ inset: auto 0 0 0; }
.v3 .noteBtn{ top: auto; bottom: 0; }


/* v3d: the bottom grid's middle column is as wide as the picture, not a fixed 420-540px, so the
   examples and synonyms sit right next to it and wrap less; the example sentences are smaller and
   the gap above the synonyms shorter, so the synonyms fit without scrolling. */
.egGrid.v3{ grid-template-columns: minmax(0, 1fr) fit-content(440px) minmax(0, 1fr); column-gap: 14px; }
.egGrid.v3 .midEg img{ max-width: 440px; max-height: 400px; width: auto; height: auto; }
.egGrid.v3 .example1{ font-size: 80%; line-height: 1.3; padding: 8px 10px; }
.egGrid.v3 .exampleVN{ font-size: 68%; line-height: 1.3; padding: 8px 10px; }
.egGrid.v3 .gapAfterVN{ height: 12px; }
.egGrid.v3 .synExplained .synTable td{ padding: 2px 5px; }

/* v3e: the synonyms table under the examples keeps fixed column shares, so a long word or
   Vietnamese meaning wraps instead of squeezing the explanation column; more air beside the image. */
.egGrid.v3{ column-gap: 32px; }
.egGrid.v3 .synExplained .synTable{ table-layout: fixed; width: 100%; }
.egGrid.v3 .synExplained .synTable td:nth-child(1){ width: 24%; }
.egGrid.v3 .synExplained .synTable td:nth-child(2){ width: 21%; }
.egGrid.v3 .synExplained .synTable td{ white-space: normal; overflow-wrap: anywhere; }
.egGrid.v3 .synExplained .synTable .ipaSmall{ white-space: normal; overflow-wrap: anywhere; }

/* v3f: the explanation column of the synonym/antonym tables in smaller type, so rows take fewer lines. */
.v3 .synExplained .synTable td:nth-child(3), .v3 .antSide .synTable td:nth-child(3){ font-size: 90%; line-height: 1.3; }

/* VI toggle: reads the Vietnamese meaning after the other clips while it is on. */
.btn-vi{ font-size: 13px; font-weight: 700; padding: 3px 10px; margin-left: 6px; border-radius: 12px;
  border: 2px solid #c0392b; background: transparent; color: #c0392b; cursor: pointer; vertical-align: middle; }
.btn-vi.on{ background: #c0392b; color: #fff; }
.nightMode .btn-vi{ border-color: #ff7b6b; color: #ff7b6b; }
.nightMode .btn-vi.on{ background: #ff7b6b; color: #111; }

/* Usage pattern: under the IPA on the answer side, with its own button. */
.pattern{ font-size: 22px; font-style: italic; color: #6a1b9a; margin-top: 6px; }
.nightMode .pattern{ color: #ce93d8; }
.btn-play-pat{ background: #6a1b9a; color: #fff; border: 0; border-radius: 14px; padding: 8px 14px;
  font-size: 16px; cursor: pointer; margin: 0 4px; }
.btn-play-pat:hover{ filter: brightness(1.1); }

/* Pattern toggle: outlined while off, filled while on (like VI). */
.btn-play-pat{ background: transparent; color: #6a1b9a; border: 2px solid #6a1b9a; }
.btn-play-pat.on{ background: #6a1b9a; color: #fff; }
.nightMode .btn-play-pat{ color: #ce93d8; border-color: #ce93d8; }
.nightMode .btn-play-pat.on{ background: #ce93d8; color: #111; }

/* Clip toggles (Definition, E.g1, E.g2 on word2mean's back): outlined while off, filled while on
   (like Pattern); the autoplay reads only the clips that are on. */
.btn-play-de[data-clip]{ background: transparent; color: #b86e00; border: 2px solid #ff9e11; }
.btn-play-de[data-clip].on{ background: #FFB344; color: black; }
.btn-play1[data-clip]{ background: transparent; color: #2e7d32; border: 2px solid #43A047; }
.btn-play1[data-clip].on{ background: #4CAF50; color: #fff; }
.nightMode .btn-play-de[data-clip]{ color: #FFB344; } .nightMode .btn-play-de[data-clip].on{ color: black; }
.nightMode .btn-play1[data-clip]{ color: #81c784; } .nightMode .btn-play1[data-clip].on{ color: #fff; }

/* ===== v4: Word web card + focus highlight (Omnia Memory Stages) ===== */
.wwPanel{ max-width: 860px; margin: 14px auto 4px; padding: 14px 16px 12px; border-radius: 18px;
  background: #fbfaf3; box-shadow: 0 6px 18px rgba(0,0,0,.12); border: 2px solid #035397; }
.nightMode .wwPanel{ background: #111; border-color: #82c4fd; box-shadow: 0 6px 18px rgba(0,0,0,.45); }
.wwRow{ display: grid; grid-template-columns: 1fr auto 1fr; gap: 14px; align-items: start; }
.wwSlot{ position: relative; padding: 10px 12px 12px; border-radius: 14px; text-align: center; min-width: 0;
  border-left: 10px solid transparent; box-shadow: 0 3px 8px rgba(0,0,0,.08); transition: box-shadow .2s, transform .2s; }
.wwSyn{ background: #e8f1fb; border-left-color: #0b5cad; }
.wwAnt{ background: #fde7e7; border-left-color: #c62828; }
.nightMode .wwSyn{ background: #10233a; } .nightMode .wwAnt{ background: #3a1414; }
.wwSign{ font-size: 26px; font-weight: 700; line-height: 1; opacity: .85; }
.wwSign.small{ font-size: 16px; }
.wwSyn .wwSign{ color: #0b5cad; } .wwAnt .wwSign{ color: #c62828; }
.nightMode .wwSyn .wwSign{ color: #82c4fd; } .nightMode .wwAnt .wwSign{ color: #ff8a80; }
.wwBlank{ font-family: 'Verdana', sans-serif; font-size: 24px; font-weight: 700; letter-spacing: .5px; margin: 6px 0 2px;
  min-height: 32px; color: #222; }
.nightMode .wwBlank{ color: #eee; }
.wwBlank.cue{ letter-spacing: 3px; cursor: pointer; color: #666; }
.wwBlank.empty{ color: #aaa; }
.wwBlank.good{ color: #1a7f37; } .wwBlank.bad{ color: #b3261e; text-decoration: underline wavy; }
.nightMode .wwBlank.good{ color: #7ee2a8; } .nightMode .wwBlank.bad{ color: #ff8a80; }
.wwVi{ font-size: 15px; color: #1a7f37; font-style: italic; }
.wwAnt .wwVi{ color: #b3261e; }
.nightMode .wwVi{ color: #7ee2a8; } .nightMode .wwAnt .wwVi{ color: #ff8a80; }
.wwHub{ align-self: center; display: flex; align-items: center; gap: 8px; }
.wwHead{ font-family: 'Verdana', sans-serif; font-size: 22px; font-weight: 700; color: #035397; padding: 6px 12px;
  border: 2px solid #035397; border-radius: 10px; background: #F7F6E7; }
.nightMode .wwHead{ color: lightblue; border-color: #82c4fd; background: #000; }
.wwArrow{ font-size: 22px; color: #888; }
/* on the question the hub IS the word: the usual word box above is hidden, the hub takes its look */
.wwCard > .word{ display: none; }
.wwCard .wwHead{ font-size: 30px; padding: 8px 16px; border-width: 3px; box-shadow: 0 4px 8px rgba(0,0,0,.2); }
/* on the answer the big word box is already at the top: the hub is a quiet marker */
[data-side="back"] .wwHead{ font-size: 16px; padding: 3px 10px; border-width: 1.5px; }
.wwOpts{ display: flex; flex-wrap: wrap; gap: 6px; justify-content: center; margin-top: 8px; }
.wwOpts:empty{ display: none; }
.wwOpt{ font-size: 15px; padding: 5px 12px; border-radius: 14px; border: 1.5px solid #9aa7b4; background: #fff;
  color: #222; cursor: pointer; transition: transform .1s, background .15s; }
.wwOpt:hover{ transform: translateY(-1px); background: #f1f5fa; }
.wwOpt.good{ background: #1a7f37; border-color: #1a7f37; color: #fff; }
.wwOpt.bad{ background: #b3261e; border-color: #b3261e; color: #fff; }
.nightMode .wwOpt{ background: #1d1d1d; color: #eee; border-color: #555; }
.wwInput{ font-size: 20px; width: 80%; max-width: 220px; padding: 4px 8px; text-align: center; border-radius: 8px; }
.wwFam{ margin-top: 12px; padding: 10px 12px; border-radius: 14px; background: #eef5ff; border-left: 10px solid #6a1bb5;
  text-align: center; box-shadow: 0 3px 8px rgba(0,0,0,.08); }
.nightMode .wwFam{ background: #1a1426; border-left-color: #ce93d8; }
.wwFamHead{ font-size: 12px; font-weight: 700; letter-spacing: .6px; text-transform: uppercase; color: #6a1bb5; }
.nightMode .wwFamHead{ color: #ce93d8; }
.wwFamSentence{ font-size: 19px; margin: 6px 0 2px; }
.wwFamSentence .wwBlank{ display: inline-block; font-size: 19px; min-width: 70px; border-bottom: 2px solid #6a1bb5; margin: 0 4px; }
.wwFamForms{ font-size: 15px; color: #555; margin-top: 4px; }
.nightMode .wwFamForms{ color: #bbb; }
[data-side="front"] .wwFamForms, [data-side="front"] .wwPlay, [data-side="front"] .wwVi:empty{ display: none; }
[data-side="front"] .wwFam.noTask{ display: none; }
.wwSlot.active, .wwFam.active{ box-shadow: 0 0 0 3px #f5b400, 0 3px 8px rgba(0,0,0,.08); transform: translateY(-1px); }
.wwPlay{ position: absolute; top: 8px; right: 8px; width: 28px; height: 28px; border-radius: 50%; border: 0;
  background: #046ec9; color: #fff; font-size: 12px; cursor: pointer; box-shadow: 0 2px 4px rgba(0,0,0,.2); }
.wwFam .wwPlay{ position: static; margin-left: 6px; width: 24px; height: 24px; font-size: 10px; }
.wwStatus{ font-size: 13px; color: #888; margin-top: 6px; min-height: 16px; }
.wwHeard{ font-size: 12px; color: #888; margin-top: 3px; }
@media (max-width: 700px){
  .wwRow{ grid-template-columns: 1fr; } .wwHub{ justify-content: center; } .wwArrow{ display: none; }
}

/* ===== v5: ≈ / ≠ line inside word2mean and mean2word ===== */
.webLine{ display: flex; gap: 14px; justify-content: center; flex-wrap: wrap; margin: 6px auto 2px; font-size: 17px; }
.webLine .wl{ padding: 3px 12px; border-radius: 14px; box-shadow: 0 2px 5px rgba(0,0,0,.08); }
.webLine .wlSyn{ background: #e8f1fb; color: #0b5cad; } .webLine .wlAnt{ background: #fde7e7; color: #b3261e; }
.nightMode .webLine .wlSyn{ background: #10233a; color: #82c4fd; } .nightMode .webLine .wlAnt{ background: #3a1414; color: #ff8a80; }
.webLine .wlW{ font-weight: 700; letter-spacing: .3px; transition: opacity .3s; }
.webLine .wlW.cue{ letter-spacing: 2px; opacity: .75; cursor: pointer; }
.webLine i{ font-size: 14px; opacity: .85; }

/* The ⓘ after a ≈ / ≠ word's Vietnamese: each word's chance this review, on hover or tap. */
.oddsI{ position: relative; display: inline-block; margin-left: 4px; font-size: .75em; font-style: normal;
  color: #8a8a8a; cursor: help; vertical-align: baseline; }
.oddsTip{ display: none; position: absolute; left: 50%; top: 1.7em; transform: translateX(-50%); z-index: 50;
  grid-template-columns: auto auto auto auto; column-gap: 10px; row-gap: 2px; padding: 8px 12px;
  border-radius: 8px; background: #fff; color: #333; box-shadow: 0 4px 14px rgba(0,0,0,.18);
  font-size: 13px; font-weight: 400; letter-spacing: 0; white-space: nowrap; text-align: left; }
.oddsTip .oddsHead{ grid-column: 1 / -1; font-weight: 700; margin-bottom: 3px; }
.oddsTip .oddsN, .oddsTip .oddsP{ text-align: right; }
.oddsTip .drawn{ font-weight: 700; color: #0b5cad; }
.oddsI.open .oddsTip{ display: grid; }
@media (hover: hover){ .oddsI:hover .oddsTip{ display: grid; } }
.nightMode .oddsI{ color: #9a9a9a; }
.nightMode .oddsTip{ background: #1f1f1f; color: #ddd; box-shadow: 0 4px 14px rgba(0,0,0,.5); }
.nightMode .oddsTip .drawn{ color: #82c4fd; }
/* ≈ / ≠ toggles (word2mean's back): outlined while off, filled while on, pressed like the clip
   toggles; light blue for the synonym and light red for the antonym, the tones of their chips. */
.btn-syn, .btn-ant{ border-radius: 7px; padding: 10px 14px; margin-top: 5px; margin-bottom: 5px; font-weight: 700;
  background: transparent; cursor: pointer; transition: all 0.2s; }
.btn-syn:active, .btn-ant:active{ transform: scaleX(0.9) translateY(4px); }
.btn-syn:focus, .btn-ant:focus{ outline-style: none; }
.btn-syn{ color: #0b5cad; border: 2px solid #64b5f6; }
.btn-syn.on{ background: #90caf9; color: #0b3d73; }
.btn-ant{ color: #b3261e; border: 2px solid #ef9a9a; }
.btn-ant.on{ background: #ef9a9a; color: #7f1d1d; }
.nightMode .btn-syn{ color: #82c4fd; border-color: #82c4fd; } .nightMode .btn-syn.on{ background: #82c4fd; color: #111; }
.nightMode .btn-ant{ color: #ff8a80; border-color: #ff8a80; } .nightMode .btn-ant.on{ background: #ff8a80; color: #111; }

/* ===== v6: no Vietnamese under the blanks on the wordweb question ===== */
[data-side="front"] .wwVi{ display: none; }
.wwHint{ font-size: 12px; color: #888; margin-top: 4px; }
.wwOpt.sel{ background: #fff4c2; border-color: #f5b400; }
.wwOpt.missed{ border: 2px dashed #1a7f37; color: #1a7f37; }
.wwCheck{ font-weight: 700; border-color: #035397; color: #035397; }
.nightMode .wwOpt.sel{ background: #3a3000; }

/* ===== v9: wordweb back - synonyms top-left facing the antonyms, the note under Example 1 ===== */
.v3 .synCell{ flex: 1; }
.v3 .therasus.synSide{ background-color: #e8f1fb; border-left: 14px solid #0b5cad; font-size: 13px; line-height: 1.3; }
.nightMode .v3 .therasus.synSide{ background-color: #10233a; color: #eaeaea; }
.noteLow{ text-align: left; position: relative; }
.noteLow .noteBtn, .noteLow .noteBox{ position: static; inset: auto; width: auto; height: auto; }

/* ===== 1.7.1: word2mean / mean2word backs - the word family top-left as a table, phrasal verbs as a
   table, the note bottom-right ===== */
.famTable td.p{ width: 1%; white-space: nowrap; }
.famTable td.w, .famTable td.v{ white-space: normal; }
.famPill{ display: inline-block; padding: 1px 8px; border-radius: 999px; font-size: 85%; font-weight: 600;
  background: rgba(106,27,181,.12); color: #6a1bb5; }
.nightMode .famPill{ background: rgba(185,140,240,.18); color: #d6bbff; }
.pvTable td.w{ white-space: normal; }
.noteRight{ text-align: right; }
.noteRight .noteBox{ text-align: left; }

/* ===== 1.7.2: word2mean / mean2word backs - the synonyms top-left facing the antonyms (the wordweb
   back's synSide box), the word family table under Example 1 ===== */
.extraBox.famSide{ background-color: #f3ecff; border-left-color: #6a1bb5; }
.nightMode .extraBox.famSide{ background-color: #1c1530; color: #eaeaea; border-left-color: #b98cf0; }
/* The synonym and antonym boxes are one matched pair: the same saturation and lightness, each in
   its chip's hue (≈ blue, ≠ red). Light in day and night mode alike, dark text; only the accent bar
   brightens at night. */
.v3 .therasus.synSide{ --pairHue: 212; }
.v3 .therasus.antSide{ --pairHue: 0; }
.v3 .therasus.synSide, .v3 .therasus.antSide,
.nightMode .v3 .therasus.synSide, .nightMode .v3 .therasus.antSide{
  background-color: hsl(var(--pairHue), 85%, 95%); color: black; border-left-color: hsl(var(--pairHue), 66%, 47%); }
.nightMode .v3 .therasus.synSide, .nightMode .v3 .therasus.antSide{ border-left-color: hsl(var(--pairHue), 100%, 75%); }
.v3 .synSide .synTable td.v, .v3 .antSide .synTable td.v,
.nightMode .v3 .synSide .synTable td.v, .nightMode .v3 .antSide .synTable td.v{ color: hsl(var(--pairHue), 71%, 41%); }

```

## Tools

### family-cloze-audio

```python
# omnia-user-tool: {"prompt": "Đọc câu word family của thẻ wordweb (family.sentence trong Word (quiz)) với một tiếng bíp ở chỗ trống, để Wordweb by voice đọc câu hỏi word family. Không bao giờ đọc ra đáp án."}
from __future__ import annotations

import html
import json
import re
from typing import ClassVar

from pydantic import Field

from omnia.core.components.config.base import PersistedModel
from omnia.plugins.intelligence.smart_notes.engine.tools import (
    ClozeAudioTool,
    NotApplicable,
    Tool,
    ToolContext,
    ToolOutcome,
    ToolRequest,
    register_tool,
)

# The sentence handed to cloze_audio, under a name no note type has.
_SENTENCE = "__family_sentence__"
# The gap the card draws ("___"), where the word family's form goes.
_GAP = re.compile(r"_{2,}")


class FamilyClozeAudioParams(PersistedModel):
    """Options for the word family's sentence with a beep."""

    quiz_field: str = Field("Word (quiz)", description="The JSON field whose family.sentence has ___ where family.answer goes.")
    beep_ms: float = Field(250.0, description="The beep's length in milliseconds, centred in the gap.")


@register_tool("user:family-cloze-audio")
class FamilyClozeAudioTool(Tool):
    """The word family's sentence spoken with a beep where its form goes: never the form itself."""

    name: ClassVar[str] = "user:family-cloze-audio"
    label: ClassVar[str] = "Family Cloze Audio"
    description: ClassVar[str] = "The wordweb card's word family sentence, a beep at the gap."
    kinds: ClassVar[frozenset[str]] = frozenset({"tts"})
    # It calls TTS, never an LLM: the sentence is the note's own.
    deterministic: ClassVar[bool] = True
    # It speaks with the row's Provider / Voice (through cloze_audio).
    uses_provider: ClassVar[bool] = True
    params_model: ClassVar[type[PersistedModel]] = FamilyClozeAudioParams

    @classmethod
    def reads_prompt(cls, params):
        # The field it reads is named by its params, so a prompt on its row is never read.
        return False

    @classmethod
    def referenced_fields(cls, params):
        name = str(params.get("quiz_field", "") or "").strip()
        return [name] if name else []

    def run(self, request: ToolRequest, ctx: ToolContext) -> ToolOutcome:
        p = request.params
        family = _family(_field_value(request.fields, str(p.get("quiz_field", "Word (quiz)"))))
        sentence = _plain(str(family.get("sentence", "") or ""))
        answer = _plain(str(family.get("answer", "") or ""))
        if not sentence or not answer or not _GAP.search(sentence):
            return NotApplicable("no word family sentence with a gap")
        # The gap marked as a cloze: cloze_audio speaks around it and never says the answer.
        marked = _GAP.sub(lambda _m: "{{c1::" + answer + "}}", sentence, count=1)
        fields = dict(request.fields)
        fields[_SENTENCE] = marked
        params = {"source_field": _SENTENCE, "word_field": "", "mode": "beep",
                  "beep_hz": 1000, "beep_gain_db": -3.0,
                  "beep_ms": float(p.get("beep_ms", 250.0) or 250.0), "strategy": "auto"}
        return ClozeAudioTool().run(ToolRequest(request.rule, fields, params, request.note_id), ctx)


def _family(value):
    """The quiz's ``family`` object, or an empty one."""
    try:
        quiz = json.loads(_plain(value) or "{}")
    except ValueError:
        return {}
    family = quiz.get("family") if isinstance(quiz, dict) else None
    return family if isinstance(family, dict) else {}


def _plain(value):
    """Text without tags, entities decoded, spaces collapsed."""
    text = html.unescape(re.sub(r"<[^>]+>", "", value or ""))
    return re.sub(r"\s+", " ", text.replace("\xa0", " ")).strip()


def _field_value(fields, name):
    """Read a note field case-insensitively."""
    for key, value in fields.items():
        if key.strip().lower() == name.strip().lower():
            return str(value)
    return ""

```

### pick-relation

```python
# omnia-user-tool: {"prompt": "Lấy 1 từ cho card Word web: synonym gần nghĩa nhất, antonym trái nghĩa gần nhất (cả hai ở đầu danh sách, bỏ qua chính từ đó và từ lặp), hoặc các dạng word family.\nVí dụ: Synonyms = benefit, asset, edge -> benefit"}
from __future__ import annotations

import html
import re
from typing import ClassVar

from pydantic import Field

from omnia.core.components.config.base import PersistedModel
from omnia.plugins.intelligence.smart_notes.engine.generators import GenerationResult
from omnia.plugins.intelligence.smart_notes.engine.lists import RelationList
from omnia.plugins.intelligence.smart_notes.engine.tools import (
    Empty,
    NotApplicable,
    Produced,
    Tool,
    ToolContext,
    ToolOutcome,
    ToolRequest,
    register_tool,
)

_POS = ("noun", "verb", "adjective", "adverb")


class PickRelationParams(PersistedModel):
    """Options for the relation picker."""

    source_field: str = Field("", description="List field: Synonyms, Antonyms or Word (family).")
    which: str = Field("first", description="first (the closest: both lists are closest first) or last.")
    part: str = Field("word", description="word, vi (its Vietnamese gloss) or family (the other forms).")
    word_field: str = Field("Word", description="The head word (never picked, and left out of the family forms).")


@register_tool("user:pick-relation")
class PickRelationTool(Tool):
    """One relation of the word as plain text, for the Word web card."""

    name: ClassVar[str] = "user:pick-relation"
    label: ClassVar[str] = "Pick Relation"
    description: ClassVar[str] = "Closest synonym / closest antonym / family forms, as plain text."
    kinds: ClassVar[frozenset[str]] = frozenset({"text"})
    deterministic: ClassVar[bool] = True
    uses_provider: ClassVar[bool] = False
    params_model: ClassVar[type[PersistedModel]] = PickRelationParams

    @classmethod
    def reads_prompt(cls, params):
        # Every field it reads is named by its params, so a prompt on its row is never read.
        return False

    @classmethod
    def referenced_fields(cls, params):
        return [str(params.get(k, "") or "").strip() for k in ("source_field", "word_field")
                if str(params.get(k, "") or "").strip()]

    def run(self, request: ToolRequest, ctx: ToolContext) -> ToolOutcome:
        p = request.params
        source = _field_value(request.fields, str(p.get("source_field", "")))
        part = str(p.get("part", "word") or "word")
        head = _plain(_field_value(request.fields, str(p.get("word_field", "Word")))).lower()
        if part == "family":
            return _family(source, head)
        # One parser for every list: "word (IPA) (gloss): explanation", any part missing.
        relations = RelationList(source)
        if not relations.items:
            # No synonym / antonym in this sense: no relation, nothing wrong.
            return NotApplicable("the source list is empty")
        # The word itself is never its own synonym, and a word listed twice counts once.
        words = [w for w in relations.words() if w.lower() != head]
        if not words:
            return NotApplicable("the list holds only the word itself")
        word = words[-1] if str(p.get("which", "first")) == "last" else words[0]
        if part == "word":
            return Produced(GenerationResult("text", text=word))
        item = relations.find(word)
        if item is not None and item.vi:
            return Produced(GenerationResult("text", text=item.vi))
        return Empty("no Vietnamese gloss for it")


def _family(source, head):
    entries = _items(source)
    if not entries:
        return NotApplicable("the source list is empty")
    forms = []
    for entry in entries:
        # "Label: word (IPA) (vi)": any number of bracket groups after the word, one level nested
        m = re.match(r"^(\w+)\s*:\s*([^()]+?)\s*(?:\((?:[^()]|\([^()]*\))*\)\s*)*$", entry)
        if m and m.group(1).lower() in _POS and m.group(2).strip().lower() != head \
                and len(m.group(2).split()) <= 3:
            forms.append(f"{m.group(1).lower()}: {m.group(2).strip()}")
    return Produced(GenerationResult("text", text=" · ".join(forms[:4]))) if forms else Empty("no other forms")


def _items(value):
    return [_plain(li) for li in re.findall(r"<li\b[^>]*>(.*?)</li>", value or "", re.S | re.I) if _plain(li)]


def _plain(value):
    text = html.unescape(re.sub(r"<!--.*?-->|<[^>]+>", " ", value or ""))
    return re.sub(r"\s+", " ", text.replace("\xa0", " ")).strip()


def _field_value(fields, name):
    """Read a note field case-insensitively."""
    for key, value in fields.items():
        if key.strip().lower() == name.strip().lower():
            return str(value)
    return ""

```

### relation-audio-pack

```python
# omnia-user-tool: {"prompt": "Tạo audio cho MỌI synonym / antonym của từ (mỗi từ một file dùng chung _omnia_tts_<từ>.mp3), để card wordweb và dòng ≈/≠ đọc được từ xoay vòng. Từ nào đã có file thì dùng lại."}
from __future__ import annotations

import hashlib
import os
from typing import ClassVar

from pydantic import Field

from omnia.core.components.config.base import PersistedModel
from omnia.core.intelligence.speech.word_sound import WordSoundName
from omnia.plugins.intelligence.smart_notes.engine.generators import GenerationResult
from omnia.plugins.intelligence.smart_notes.engine.lists import RelationList
from omnia.plugins.intelligence.smart_notes.engine.tools import (
    Empty,
    NotApplicable,
    Produced,
    Tool,
    ToolContext,
    ToolOutcome,
    ToolRequest,
    register_tool,
)

# The same voices the one-off batch used; the file name is the one all of Omnia uses.
_VOICES = ["en-US-AndrewNeural", "en-US-BrianNeural", "en-US-EmmaNeural", "en-US-AvaNeural",
           "en-US-ChristopherNeural", "en-US-JennyNeural", "en-GB-RyanNeural", "en-GB-SoniaNeural"]


class RelationAudioPackParams(PersistedModel):
    """Options for the relation audio pack."""

    sources: str = Field("Synonyms, Antonyms", description="Comma-separated list fields to voice.")
    provider: str = Field("edge_tts", description="TTS provider for the word files.")


@register_tool("user:relation-audio-pack")
class RelationAudioPackTool(Tool):
    """One shared audio file per synonym / antonym word (_omnia_tts_<word>.mp3), made once, reused by every note."""

    name: ClassVar[str] = "user:relation-audio-pack"
    label: ClassVar[str] = "Relation Audio Pack"
    description: ClassVar[str] = "Shared _omnia_tts_<word>.mp3 files for every listed synonym / antonym."
    kinds: ClassVar[frozenset[str]] = frozenset({"text"})
    deterministic: ClassVar[bool] = False
    # It speaks through its own `provider` param, never the row's Provider/Model/Voice.
    uses_provider: ClassVar[bool] = False
    params_model: ClassVar[type[PersistedModel]] = RelationAudioPackParams

    @classmethod
    def reads_prompt(cls, params):
        # Every field it reads is named by its params, so a prompt on its row is never read.
        return False

    @classmethod
    def referenced_fields(cls, params):
        return [s.strip() for s in str(params.get("sources", "") or "").split(",") if s.strip()]

    def run(self, request: ToolRequest, ctx: ToolContext) -> ToolOutcome:
        media = ctx.media_dir()
        if not media:
            return NotApplicable("no media folder")
        words = []
        for name in self.referenced_fields(request.params):
            # One parser for every list: "word (IPA) (gloss): explanation", any part missing.
            for word in RelationList(_field_value(request.fields, name)).words():
                if word.lower() not in (w.lower() for w in words):
                    words.append(word)
        if not words:
            return Empty("no synonyms or antonyms to voice")
        tts = ctx.providers.tts(provider=str(request.params.get("provider", "edge_tts") or "edge_tts"))
        made, files = 0, []
        for word in words:
            fname = WordSoundName(word).file_name
            if not fname:
                continue
            files.append(fname)
            path = os.path.join(media, fname)
            if os.path.exists(path):
                continue
            voice = _VOICES[int(hashlib.sha1(word.lower().encode()).hexdigest(), 16) % len(_VOICES)]
            try:
                data = tts.synthesize(word, lang="en", voice=voice)
            except Exception as exc:  # one word failing must not lose the others
                ctx.logger.warning("relation-audio-pack: %s failed: %s", word, exc)
                continue
            with open(path + ".part", "wb") as fh:
                fh.write(data)
            os.replace(path + ".part", path)
            made += 1
        ctx.logger.info("relation-audio-pack: %d words, %d new files", len(files), made)
        return Produced(GenerationResult("text", text=" ".join(files)))


def _field_value(fields, name):
    for key, value in fields.items():
        if key.strip().lower() == name.strip().lower():
            return str(value)
    return ""

```

### speak-first-item

```python
# omnia-user-tool: {"prompt": "Đọc thành audio mục đầu tiên của một field: với danh sách synonym / antonym là từ đầu tiên (bỏ qua chính từ đó), với nghĩa tiếng Việt là nghĩa chính (phần in đậm + gạch chân, nếu không có thì nghĩa đầu tiên).\nVí dụ:\nkinh khủng, khủng khiếp -> đọc \"kinh khủng\""}
from __future__ import annotations

import html
import re
from typing import ClassVar

from pydantic import Field

from omnia.core.components.config.base import PersistedModel
from omnia.plugins.intelligence.smart_notes.engine.generators import (
    GenerationResult,
    ResolvedVoice,
)
from omnia.plugins.intelligence.smart_notes.engine.lists import RelationList
from omnia.plugins.intelligence.smart_notes.engine.tools import (
    NotApplicable,
    Produced,
    Tool,
    ToolContext,
    ToolOutcome,
    ToolRequest,
    register_tool,
)

# The main meaning is the text that is BOTH bold and underlined, nested either way round.
_PRIMARY = re.compile(
    r"<b\b[^>]*>\s*<u\b[^>]*>(.*?)</u>\s*</b>|<u\b[^>]*>\s*<b\b[^>]*>(.*?)</b>\s*</u>",
    re.I | re.S,
)


class SpeakFirstItemParams(PersistedModel):
    """Options for speaking a field's first item."""

    source_field: str = Field(
        "", description="A synonym / antonym list, or comma-separated meanings."
    )
    word_field: str = Field("Word", description="The head word (never spoken from a list).")


@register_tool("user:speak-first-item")
class SpeakFirstItemTool(Tool):
    """Speak a field's first item with the row's voice: a list's first word (never the head
    word), or the main meaning of comma-separated meanings."""

    name: ClassVar[str] = "user:speak-first-item"
    label: ClassVar[str] = "Speak First Item"
    description: ClassVar[str] = "Audio of a list's first word, or of the main meaning."
    kinds: ClassVar[frozenset[str]] = frozenset({"tts"})
    # It calls TTS, never an LLM: the text is the note's own.
    deterministic: ClassVar[bool] = True
    # It speaks with the row's Provider / Voice.
    uses_provider: ClassVar[bool] = True
    params_model: ClassVar[type[PersistedModel]] = SpeakFirstItemParams

    @classmethod
    def reads_prompt(cls, params):
        # Every field it reads is named by its params, so a prompt on its row is never read.
        return False

    @classmethod
    def referenced_fields(cls, params):
        return [str(params.get(k, "") or "").strip() for k in ("source_field", "word_field")
                if str(params.get(k, "") or "").strip()]

    def run(self, request: ToolRequest, ctx: ToolContext) -> ToolOutcome:
        p = request.params
        value = _field_value(request.fields, str(p.get("source_field", "")))
        if not _plain(value):
            return NotApplicable("the source field is empty")
        head = _plain(_field_value(request.fields, str(p.get("word_field", "Word")))).lower()
        text = _first_item(value, head)
        if not text:
            return NotApplicable("nothing to speak (the list holds only the word itself)")
        voice = ResolvedVoice.for_rule(ctx.providers, ctx.detector, request.rule, text)
        return Produced(GenerationResult("tts", data=voice.synthesize(text), ext=voice.audio_ext))


def _first_item(value, head):
    """A list's first word that is not ``head``; else the main (or first) meaning."""
    if re.search(r"<li\b", value, re.I):
        words = [w for w in RelationList(value).words() if w.lower() != head]
        return words[0] if words else ""
    match = _PRIMARY.search(value)
    if match:
        return _plain(match.group(1) or match.group(2) or "")
    parts = [p.strip() for p in re.split(r"\s*[,;]\s*", _plain(value)) if p.strip()]
    return parts[0] if parts else ""


def _plain(value):
    """Text without tags, entities decoded, spaces collapsed."""
    text = html.unescape(re.sub(r"<[^>]+>", "", value or ""))
    return re.sub(r"\s+", " ", text.replace("\xa0", " ")).strip()


def _field_value(fields, name):
    """Read a note field case-insensitively."""
    for key, value in fields.items():
        if key.strip().lower() == name.strip().lower():
            return str(value)
    return ""

```
