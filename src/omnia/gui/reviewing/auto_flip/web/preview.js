  /**
   * Auto Flip's live preview on its settings page: one card's life on a timeline (UI_DESIGN
   * §5.2). The audio it waits for, the question for its delay, the flip, the answer for its
   * delay, then Good (not in flip-only mode: there your press or your voice grades it); beside it the countdown ring as the reviewer draws it (a 48px box, radius
   * 18, a 4px stroke: plugins/reviewing/auto_flip/reviewer/countdown.py). The segments are as wide as their delays.
   *
   * A fragment of the settings page's script (gui/shell/settings/form/previews.py): it registers itself
   * with the form's preview piece (05-preview) and reads only the values it is handed. Every
   * number it draws is also on the rows under it, so it is hidden from screen readers.
   */

  (function () {
    const SPEAKER = "M11 5 6 9H3v6h3l5 4z M15.5 8.5a5 5 0 0 1 0 7 M18.5 5.5a9 9 0 0 1 0 13";
    const FLIP = "M7 7h11l-3-3 M17 17H6l3 3";
    const RADIUS = 18;
    const CIRCUMFERENCE = 2 * Math.PI * RADIUS;
    // Where the ring is drawn: part way down, as it looks mid-countdown.
    const LEFT = 0.6;

    /**
     * A delay as the timeline says it.
     * @param {number} seconds
     * @param {boolean} afterAudio
     * @return {string}
     */
    function delayText(seconds, afterAudio) {
      if (!(seconds > 0)) {
        return afterAudio
          ? t("At once after its audio", "Ngay sau khi audio phát xong")
          : t("At once", "Ngay lập tức");
      }
      const shown = seconds.toFixed(1);
      return afterAudio
        ? t("{s} s after its audio", "{s} giây sau audio", {s: shown})
        : t("{s} s", "{s} giây", {s: shown});
    }

    /**
     * One side of the card on the timeline.
     * @param {string} cls
     * @param {string} name
     * @param {string} note
     * @param {number} seconds How wide it is drawn.
     * @return {!Element}
     */
    function segment(cls, name, note, seconds) {
      const seg = el("div", "omnia-af-seg " + cls);
      // At least a sliver: a 0 s side still happens.
      seg.style.setProperty("--grow", String(Math.max(seconds, 0.8)));
      seg.appendChild(el("b", null, name));
      seg.appendChild(el("small", null, note));
      return seg;
    }

    /**
     * The countdown ring, as the reviewer draws it, part way through the delay it counts down.
     * @param {number} seconds The delay of the side being timed: the answer's, or in flip-only
     *     mode the question's.
     * @return {!Element}
     */
    function ring(seconds) {
      const box = el("div", "omnia-af-ring-box");
      const offset = (CIRCUMFERENCE * (1 - LEFT)).toFixed(1);
      box.innerHTML = '<svg viewBox="0 0 48 48" aria-hidden="true">' +
        '<circle cx="24" cy="24" r="' + RADIUS + '" class="omnia-af-ring-track"></circle>' +
        '<circle cx="24" cy="24" r="' + RADIUS + '" class="omnia-af-ring-left" ' +
        'stroke-dasharray="' + CIRCUMFERENCE.toFixed(1) + '" stroke-dashoffset="' + offset +
        '"></circle></svg>';
      box.appendChild(el("b", null, (Math.max(seconds, 0) * LEFT).toFixed(1)));
      return box;
    }

    registerPreview("auto_flip", function (host) {
      host.setAttribute("aria-hidden", "true");
      host.appendChild(heroCaption(
        t("One card, start to finish", "Một thẻ, từ đầu tới cuối"),
        t("Follows the settings below", "Thay đổi theo các cài đặt bên dưới")
      ));
      const body = el("div", "omnia-af");
      host.appendChild(body);

      return {
        update: function (values) {
          const semi = values.mode === "semi_auto";
          // Semi-auto: flip only: the question is timed, the learner moves on from the answer.
          const flipOnly = values.mode === "semi_auto_flip";
          const question = Number(values.delay_question_seconds) || 0;
          const answer = Number(values.delay_answer_seconds) || 0;
          const audio = !!values.wait_for_audio;
          body.textContent = "";

          const line = el("div", "omnia-af-line");
          const bar = el("div", "omnia-af-bar");
          if (audio) {
            const lead = el("div", "omnia-af-seg omnia-af-audio");
            lead.appendChild(glyph(SPEAKER));
            bar.appendChild(lead);
          }
          const front = segment(
            "omnia-af-q",
            t("Question", "Câu hỏi"),
            semi ? t("You flip: Enter or Space", "Bạn tự lật: Enter hoặc Space")
              : delayText(question, audio),
            semi ? 3 : question
          );
          front.setAttribute("data-by", semi ? "you" : "timer");
          bar.appendChild(front);
          const flip = el("div", "omnia-af-flip");
          flip.appendChild(glyph(FLIP));
          bar.appendChild(flip);
          const back = segment(
            "omnia-af-a",
            t("Answer", "Đáp án"),
            flipOnly ? t("You move on: a key or your voice", "Bạn tự qua thẻ: phím hoặc giọng nói")
              : delayText(answer, audio),
            flipOnly ? 3 : answer
          );
          back.setAttribute("data-by", flipOnly ? "you" : "timer");
          if (!flipOnly) {
            back.appendChild(el("span", "omnia-af-fill"));
          }
          bar.appendChild(back);
          // Flip only: Auto Flip grades nothing, your press (or your voice) does.
          if (!flipOnly) {
            const end = el("div", "omnia-af-end");
            end.appendChild(gradeChip({ease: 3, name: "Good"}, true));
            bar.appendChild(end);
          }
          line.appendChild(bar);
          body.appendChild(line);

          const shown = !!values.show_timer;
          const side = el("div", "omnia-af-ring");
          side.setAttribute("data-shown", String(shown));
          side.appendChild(ring(flipOnly ? question : answer));
          side.appendChild(el("small", null, shown
            ? t("Countdown ring", "Vòng đếm ngược")
            : t("No ring: still on time", "Không có vòng: vẫn đúng giờ")));
          body.appendChild(side);
        },
      };
    });
  })();
