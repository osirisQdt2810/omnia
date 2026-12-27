# Interview Prep

## Manifest

```json manifest
{
  "manifest_version": 1,
  "id": "interview-prep",
  "title": "Interview Prep",
  "intro": {
    "en": "Get ready for job interviews. Learn a topic by quiz, practise saying it, then sit a timed mock.",
    "vi": "Chuẩn bị phỏng vấn xin việc. Học một chủ đề bằng quiz, luyện nói về nó, rồi thử một buổi có giờ."
  },
  "summary": "Prepare for job interviews in three steps that open one after another: Learning Quiz cards teach a topic, Interview Speaking cards practise saying it, and a timed Mock card checks you are ready. Installs and updates both note types together, and its Study Path opens each step once the one before is secure, with a map of where you are.",
  "summaries": {
    "vi": "Chuẩn bị phỏng vấn xin việc qua ba bước lần lượt mở ra: thẻ Learning Quiz dạy một chủ đề, thẻ Interview Speaking luyện nói về nó, và một thẻ Mock có giờ kiểm tra bạn đã sẵn sàng chưa. Cài và cập nhật cả hai note type cùng lúc, và Study Path của nó mở từng bước khi bước trước đã vững, kèm bản đồ cho biết bạn đang ở đâu."
  },
  "version": "1.8.2",
  "changes": [
    {
      "version": "1.8.2",
      "en": [
        "Interview Speaking 2.1.2: Full conversation is made whichever questions a note leaves out; before, it was missing with Question 2 and 3 both empty."
      ],
      "vi": [
        "Interview Speaking 2.1.2: Full conversation được tạo dù note bỏ trống câu hỏi nào; trước đây thiếu thẻ này khi Question 2 và 3 cùng trống."
      ]
    },
    {
      "version": "1.8.1",
      "en": [
        "Interview Speaking 2.1.1: rates and very short times are said in words, such as “5 terabytes per second” for “5 TB/s”. Only a line with such a unit gets a new clip."
      ],
      "vi": [
        "Interview Speaking 2.1.1: tốc độ và thời gian rất ngắn được đọc thành chữ, ví dụ “5 terabytes per second” cho “5 TB/s”. Chỉ câu có đơn vị như vậy mới có âm thanh mới."
      ]
    },
    {
      "version": "1.8.0",
      "en": [
        "Idea by Idea's settings: choose what grades the card (the lowest part, the average, the share right) and whether what is said first plays every time, the first time only, or when you press play. Nothing changes until you change it.",
        "Teacher's Note can write in Vietnamese and name up to three things to fix, also for one card only.",
        "A conversation with fewer than twelve questions gets its question and answer audio; before, only its opening was made.",
        "Every interviewer has a voice of their own, and the strong answers are said by another; voices and model can be changed in the audio fields' tool, and an update keeps them."
      ],
      "vi": [
        "Cài đặt của Idea by Idea: chọn thẻ được chấm theo gì (phần thấp nhất, trung bình, tỉ lệ đúng) và lời mở đầu phát mọi lần, chỉ lần đầu, hay khi bạn nhấn phát. Chưa đổi thì mọi thứ vẫn như cũ.",
        "Teacher's Note viết được nhận xét bằng tiếng Việt và nêu tối đa ba điều cần sửa, cũng đặt được cho riêng một thẻ.",
        "Cuộc phỏng vấn ít hơn mười hai câu hỏi cũng có âm thanh cho câu hỏi và câu trả lời; trước đây chỉ có lời mở đầu.",
        "Mỗi người phỏng vấn có một giọng riêng, câu trả lời mẫu do một giọng khác đọc; đổi được giọng và model trong công cụ của các field âm thanh, và bản cập nhật giữ nguyên lựa chọn đó."
      ]
    },
    {
      "version": "1.7.1",
      "en": [
        "Interview Speaking 2.0.1: what the interviewer says before a question stays in view, Full conversation can show the question you heard, and an emptied question no longer stops the ones after it.",
        "Learning Quiz 2.0.2: code with long lines leaves What you know so far its width; Larger opens all of it."
      ],
      "vi": [
        "Interview Speaking 2.0.1: lời người phỏng vấn nói trước câu hỏi luôn ở trước mắt, Full conversation viết ra được câu bạn vừa nghe, và một câu hỏi để trống không còn chặn các câu sau nó.",
        "Learning Quiz 2.0.2: code có dòng dài không còn ép hẹp What you know so far; Larger mở ra toàn bộ."
      ]
    },
    {
      "version": "1.7.0",
      "en": [
        "Interview Speaking 2.0.0: a note is a whole conversation on a video call. Each question is a card of its own, answered part by part, with what was said before in view; Full conversation asks them all in one go once each is secure.",
        "Teacher's Note ticks the facts you stated there too, when a text model is set up; you can change every tick.",
        "Learning Quiz 2.0.1: lines of code have their numbers when a question speaks of one, and an answer you have typed is never lost.",
        "Your old Ask, Order, Shadow and Run cards stay. The next sync is a full one: choose Upload on the computer you updated."
      ],
      "vi": [
        "Interview Speaking 2.0.0: một note là trọn một cuộc trò chuyện qua cuộc gọi video. Mỗi câu hỏi là một thẻ riêng, trả lời từng phần, với những gì đã nói trước đó luôn trước mắt; Full conversation hỏi tất cả liền một mạch khi mọi câu đã vững.",
        "Teacher's Note cũng đánh dấu những ý bạn đã nêu ở đó, khi đã có model văn bản; bạn đổi được từng dấu.",
        "Learning Quiz 2.0.1: các dòng code có số khi câu hỏi nhắc tới một dòng, và câu trả lời bạn đã gõ không bao giờ mất.",
        "Các thẻ Ask, Order, Shadow và Run cũ của bạn giữ nguyên. Lần đồng bộ tới là đồng bộ toàn phần: hãy chọn Upload trên máy bạn vừa cập nhật."
      ]
    },
    {
      "version": "1.6.0",
      "en": [
        "Learning Quiz 2.0.0: a note is a round of a lesson, up to six questions on one card. One wrong answer brings the round back.",
        "An open question is answered in your own words: with a text model set up, Teacher's Note ticks the key facts you stated, and you can change every tick.",
        "Your old Quiz and Self cards stay. The next sync is a full one: choose Upload on the computer you updated."
      ],
      "vi": [
        "Learning Quiz 2.0.0: một note là một vòng của bài học, tối đa sáu câu hỏi trên một thẻ. Sai một câu thì cả vòng quay lại.",
        "Câu hỏi mở được trả lời bằng lời của bạn: khi đã có model văn bản, Teacher's Note đánh dấu những ý chính bạn đã nêu, và bạn đổi được từng dấu.",
        "Các thẻ Quiz và Self cũ của bạn giữ nguyên. Lần đồng bộ tới là đồng bộ toàn phần: hãy chọn Upload trên máy bạn vừa cập nhật."
      ]
    },
    {
      "version": "1.5.0",
      "en": [
        "Quick asks for both note types, in the Assistant's panel: press 💬 while reviewing for a simpler explanation, what the interviewer wants, a 30-second version, or more questions.",
        "They are yours to edit or delete in the Assistant, under Quick asks; an update never brings one back."
      ],
      "vi": [
        "Câu hỏi nhanh cho cả hai note type, trong bảng của Trợ lý: nhấn 💬 khi đang ôn để nghe giải thích dễ hơn, xem người phỏng vấn muốn gì, lấy bản nói gọn 30 giây, hoặc được hỏi thêm.",
        "Bạn sửa hay xóa chúng tùy ý trong Trợ lý, mục Câu hỏi nhanh; bản cập nhật không thêm lại câu đã xóa."
      ]
    },
    {
      "version": "1.4.1",
      "en": [
        "Internal rename; nothing to do."
      ],
      "vi": [
        "Đổi tên nội bộ; bạn không cần làm gì."
      ]
    },
    {
      "version": "1.4.0",
      "en": [
        "Interview Speaking 1.14.0 and Learning Quiz 1.4.0: a note tagged bar::hire or bar::strong-hire shows a Hire bar or Strong-hire bar chip on its cards, also without Omnia; 💬 shows it on each step.",
        "A Mock card's back shows its rubric's levels as coloured rows: Strong hire, Hire, and No hire with its pitfalls."
      ],
      "vi": [
        "Interview Speaking 1.14.0 và Learning Quiz 1.4.0: note có tag bar::hire hoặc bar::strong-hire hiện chip Hire bar hoặc Strong-hire bar trên các thẻ của nó, kể cả khi không có Omnia; 💬 hiện nó ở mỗi lượt.",
        "Mặt sau thẻ Mock hiện các mức của rubric thành các hàng có màu: Strong hire, Hire, và No hire kèm các lỗi hay gặp."
      ]
    },
    {
      "version": "1.3.0",
      "en": [
        "Interview Speaking 1.13.0: a long answer is asked one part at a time, each part revealed with its score, and the card graded from its parts.",
        "Its back shows the answer part by part with ▶ for each part, what you said and the key phrases you missed; a new Parts audio field plays each part."
      ],
      "vi": [
        "Interview Speaking 1.13.0: câu trả lời dài được hỏi từng phần một, mỗi phần hiện ra kèm điểm, và thẻ được chấm theo các phần.",
        "Mặt sau của nó hiện câu trả lời theo từng phần, có ▶ cho mỗi phần, những gì bạn đã nói và các cụm từ khóa bạn bỏ sót; field mới Parts audio phát từng phần."
      ]
    },
    {
      "version": "1.2.0",
      "en": [
        "Interview Speaking 1.12.0: 💬 shows a question's whole conversation and practises it aloud; a Mock card's 💬 shows its rubric and pushbacks.",
        "Each conversation step shows Study Path's lock and why, and its topics: a topic opens this pane on it.",
        "Organise decks puts each topic's interview practice beside its lessons (2 Interview::03 Replication beside 1 Learn::03 Replication), and questions on several topics in 2 Interview::99 Cross-topic."
      ],
      "vi": [
        "Interview Speaking 1.12.0: 💬 hiện cả cuộc hội thoại của một câu hỏi và cho luyện nói cả cuộc; 💬 của thẻ Mock hiện rubric và các câu vặn lại.",
        "Mỗi lượt của cuộc hội thoại hiện khóa của Study Path kèm lý do, và các chủ đề của nó: một chủ đề mở khung này ở chủ đề đó.",
        "Sắp xếp deck đặt phần luyện phỏng vấn của mỗi chủ đề cạnh bài học của nó (2 Interview::03 Replication cạnh 1 Learn::03 Replication), và câu hỏi về nhiều chủ đề vào 2 Interview::99 Cross-topic."
      ]
    },
    {
      "version": "1.1.0",
      "en": [
        "Interview Speaking 1.11.0: Smart Notes can make each question's Prompt audio and Answer audio, so its Shadow card can open."
      ],
      "vi": [
        "Interview Speaking 1.11.0: Smart Notes tạo được Prompt audio và Answer audio cho mỗi câu hỏi, nên thẻ Shadow của nó có thể mở."
      ]
    },
    {
      "version": "1.0.0",
      "en": [
        "Learning Quiz and Interview Speaking now install and update together here; the notes you already have keep their cards and review history.",
        "Study Path opens practice once a topic's lessons are secure and the Mock card once it is practiced, a few a day; its map sits at the top of this pane.",
        "Interview Speaking gains a Mock card: a timed scenario with a rubric and follow-ups."
      ],
      "vi": [
        "Learning Quiz và Interview Speaking giờ được cài và cập nhật cùng nhau ở đây; các note bạn đã có vẫn giữ thẻ và lịch sử ôn.",
        "Study Path mở phần luyện tập khi các bài học của một chủ đề đã vững và mở thẻ Mock khi chủ đề đã luyện xong, vài note mỗi ngày; bản đồ của nó nằm ở đầu khung này.",
        "Interview Speaking có thêm thẻ Mock: một tình huống có giờ, kèm rubric và câu hỏi tiếp theo."
      ]
    }
  ],
  "members": [
    "learning-quiz",
    "interview-speaking"
  ],
  "member_roles": {
    "learning-quiz": {
      "title": {
        "en": "Learning",
        "vi": "Học"
      },
      "help": {
        "en": "What it is\n• Lessons that teach a topic, studied in order.\nWhat it's for\n• They open the topic's interview practice once they are secure; they are never held back.\nExample\n• A few quiz cards that explain how DNS names are looked up.",
        "vi": "Là gì\n• Các bài học dạy một chủ đề, học theo thứ tự.\nĐể làm gì\n• Chúng mở phần luyện phỏng vấn của chủ đề khi đã vững; không bao giờ bị giữ lại.\nVí dụ\n• Vài thẻ quiz giải thích cách tra cứu tên DNS."
      }
    },
    "interview-speaking": {
      "title": {
        "en": "Interview practice",
        "vi": "Luyện phỏng vấn"
      },
      "help": {
        "en": "What it is\n• Interview conversations you answer aloud, a card for each question.\nWhat it's for\n• Each opens once its topic's lessons are secure, and its Mock card once its practice is.\nExample\n• Four questions on how a DNS lookup works, then a timed mock interview.",
        "vi": "Là gì\n• Các cuộc trò chuyện phỏng vấn bạn trả lời thành tiếng, mỗi câu hỏi một thẻ.\nĐể làm gì\n• Mỗi câu mở khi bài học của chủ đề đã vững, và thẻ Mock mở khi phần luyện tập đã vững.\nVí dụ\n• Bốn câu hỏi về cách tra cứu DNS, rồi một buổi phỏng vấn thử có giờ."
      }
    }
  },
  "hidden": false,
  "guide": "guide.md",
  "guides": {
    "en": "guide.md",
    "vi": "guide.vi.md"
  },
  "features": {
    "study_path": {
      "default_on": true,
      "members": {
        "learning-quiz": {
          "role": "learn"
        },
        "interview-speaking": {
          "role": "practice",
          "card_roles": {
            "Full conversation": "none",
            "Mock": "mock"
          }
        }
      }
    }
  }
}
```
