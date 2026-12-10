  /**
   * Overdue Guard's live preview on its settings page: the grade path (UI_DESIGN §5.5). An
   * example card — its interval, how late it is, the button pressed and where the answer came
   * from (a press, or a typed, spoken or chosen answer that was measured), each a real control
   * — walks through the grading features in the order the reviewer runs them: your press, a
   * measured grade, Overdue Guard's lowering to Hard, Force Again, the cap on Hard's wait, then
   * what Anki receives.
   *
   * Every step after your press and the outcome are answered by Python (`settings_preview`,
   * the plugin's GradePath) for the values on screen, so the page says what the reviewer does.
   *
   * A fragment of the settings page's script (gui/shell/settings/form/previews.py): it registers itself
   * with the form's preview piece (05-preview).
   */

  (function () {
    const INTERVALS = [1, 2, 5, 10, 30, 90];
    const LATE = [0, 1, 2, 5, 9, 20, 60];
    const GRADES = ["Again", "Hard", "Good", "Easy"];  // i18n: keep (Anki's buttons)
    // Where the answer came from: a press (nothing measured) or a measured source's value.
    const SOURCES = ["button", "typed", "spoken", "choice"];

    /**
     * A day count as the example reads it.
     * @param {number} days
     * @return {string}
     */
    function dayText(days) {
      return days === 1 ? t("1 day", "1 ngày") : t("{n} days", "{n} ngày", {n: days});
    }

    /**
     * One example input: a label and a dropdown (03-controls) of the values it offers.
     * @param {string} label
     * @param {!Array<number|string>} values
     * @param {function(?): string} words
     * @param {number|string} start
     * @return {{node: !Element, read: function(): (number|string)}}
     */
    function exampleInput(label, values, words, start) {
      const wrap = el("label", "omnia-og-input");
      wrap.appendChild(el("span", "omnia-og-input-label", label));
      const drop = dropdownControl({
        choices: values.map(String),
        choiceLabels: values.map(words),
        value: String(start),
      });
      const button = drop.node.querySelector(".omnia-drop-btn");
      if (button) {
        button.setAttribute("aria-label", t("Example: {what}", "Ví dụ: {what}", {what: label}));
      }
      wrap.appendChild(drop.node);
      const numeric = typeof start === "number";
      return {
        node: wrap,
        read: function () { return numeric ? Number(drop.read()) : String(drop.read()); },
      };
    }

    /**
     * One step of the path.
     * @param {string} title What acts.
     * @param {{ease: number, name: string}} grade The grade after it.
     * @param {string} note Why.
     * @param {string} state "hit" (it changed the grade), "skip" (it did not act) or "".
     * @return {!Element}
     */
    function step(title, grade, note, state) {
      const box = el("div", "omnia-og-step");
      box.setAttribute("role", "listitem");
      box.setAttribute("data-state", state);
      box.appendChild(el("div", "omnia-og-step-k", title));
      const value = el("div", "omnia-og-step-v");
      value.appendChild(gradeChip(grade));
      box.appendChild(value);
      box.appendChild(el("div", "omnia-og-step-n", note));
      return box;
    }

    registerPreview("overdue_guard", function (host, ctx) {
      host.appendChild(heroCaption(
        t("Grade path", "Đường đi của điểm"),
        t("Try it with an example card", "Thử với một thẻ ví dụ")
      ));
      const inputs = el("div", "omnia-og-example");
      const interval = exampleInput(
        t("Interval", "Interval"), INTERVALS, dayText, 10
      );
      const late = exampleInput(t("Days late", "Số ngày trễ"), LATE, function (days) {
        return days === 0 ? t("On time", "Đúng hạn") : dayText(days);
      }, 9);
      const pressed = exampleInput(t("You press", "Bạn nhấn"), [1, 2, 3, 4], function (ease) {
        return GRADES[ease - 1];
      }, 3);
      const words = {
        button: t("Your press", "Nút bạn nhấn"),
        typed: t("A typed answer", "Câu trả lời gõ"),
        spoken: t("A spoken answer", "Câu trả lời nói"),
        choice: t("A choice or quiz", "Lựa chọn hoặc bài kiểm tra"),
      };
      const source = exampleInput(t("Answer came from", "Câu trả lời đến từ"), SOURCES,
        function (value) { return words[value]; }, "button");
      [interval, late, pressed, source].forEach(function (input) {
        inputs.appendChild(input.node);
      });
      host.appendChild(inputs);
      const path = el("div", "omnia-og-path");
      path.setAttribute("role", "list");
      host.appendChild(path);
      const out = el("div", "omnia-og-out");
      host.appendChild(out);
      let values = {};

      function draw(answer) {
        path.textContent = "";
        out.textContent = "";
        if (!answer.final) {
          return;
        }
        const you = step(t("You press", "Bạn nhấn"), answer.pressed,
          t("Your button, before any feature acts on it.",
            "Nút của bạn, trước khi tính năng nào tác động."), "");
        const measure = answer.measure;
        const cap = answer.cap;
        const escalate = answer.escalate;
        const hardCap = answer.hard_cap;
        [
          you,
          step(t("Measured grade", "Điểm đã đo"), measure, measure.note,
            measure.applies ? "" : "skip"),
          step(t("Overdue: lower", "Quá hạn: hạ điểm"), cap, cap.note,
            cap.applies ? "hit" : "skip"),
          step(t("Force Again", "Force Again"), escalate, escalate.note,
            escalate.applies ? "hit" : "skip"),
          step(t("Overdue: cap Hard's wait", "Quá hạn: giới hạn thời gian chờ của Hard"),
            hardCap, hardCap.note, hardCap.applies ? "hit" : "skip"),
        ].forEach(function (box, index) {
          if (index) {
            path.appendChild(el("span", "omnia-og-arrow", "›"));
          }
          path.appendChild(box);
        });
        out.appendChild(el("span", "omnia-og-out-k", t("Anki receives", "Anki nhận")));
        out.appendChild(gradeChip(answer.final, true));
        out.appendChild(el("span", "omnia-og-out-n", answer.outcome || ""));
        if (answer.estimate) {
          out.appendChild(omniaInfoMarker(t("How the days are estimated", "Cách ước lượng số ngày"),
            answer.estimate));
        }
      }

      function ask() {
        ctx.preview(values, {
          interval: interval.read(),
          late: late.read(),
          pressed: pressed.read(),
          source: source.read(),
        }, draw);
      }

      // A pick in the example is a change to the example only: no setting moved. A dropdown's
      // pick is a `change` from it (its list is drawn on <body>, beyond this click's reach).
      inputs.addEventListener("click", function () { ask(); });
      inputs.addEventListener("change", function () { ask(); });
      return {
        update: function (next) {
          values = next;
          ask();
        },
      };
    });
  })();
