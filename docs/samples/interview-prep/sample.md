# Interview Prep

## Manifest

```json manifest
{
  "manifest_version": 1,
  "id": "interview-prep",
  "title": "Interview Prep",
  "summary": "Prepare for job interviews in three steps that open one after another: Learning Quiz cards teach a topic, Interview Speaking cards practise saying it, and a timed Mock card checks you are ready. Installs and updates both note types together, and its Study Path opens each step once the one before is secure, with a map of where you are.",
  "summaries": {
    "vi": "Chuẩn bị phỏng vấn xin việc qua ba bước lần lượt mở ra: thẻ Learning Quiz dạy một chủ đề, thẻ Interview Speaking luyện nói về nó, và một thẻ Mock có giờ kiểm tra bạn đã sẵn sàng chưa. Cài và cập nhật cả hai note type cùng lúc, và Study Path của nó mở từng bước khi bước trước đã vững, kèm bản đồ cho biết bạn đang ở đâu."
  },
  "version": "1.0.0",
  "changes": [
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
            "Mock": "mock"
          }
        }
      }
    }
  }
}
```
