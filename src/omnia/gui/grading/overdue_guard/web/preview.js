  /**
   * Overdue Guard's live preview on its settings page: the grade path (UI_DESIGN §5.5). An
   * example card — its interval, how late it is, the button pressed, each a real control — walks
   * through the grading features in the order the reviewer runs them: your press, Typing
   * Accuracy, Overdue Guard's cap to Hard, its escalation to Again, then what Anki receives.
   *
   * Overdue Guard's two steps and the outcome are its own rule, answered by Python
   * (`settings_preview`, the plugin's GradePath) for the values on screen; the Typing Accuracy
   * step is drawn skipped, as it is on a card without a typing box, to show where it sits.
   *
   * A fragment of the settings page's script (gui/shell/settings/form/previews.py): it registers itself
   * with the form's preview piece (05-preview).
   */

  (function () {
    const INTERVALS = [1, 2, 5, 10, 30, 90];
    const LATE = [0, 1, 2, 5, 9, 20, 60];
    const GRADES = ["Again", "Hard", "Good", "Easy"];  // i18n: keep (Anki's buttons)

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
     * @param {!Array<number>} values
     * @param {function(number): string} words
     * @param {number} start
     * @return {{node: !Element, read: function(): number}}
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
      return {node: wrap, read: function () { return Number(drop.read()); }};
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
      [interval, late, pressed].forEach(function (input) { inputs.appendChild(input.node); });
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
        const typing = step("Typing Accuracy", answer.pressed,
          t("No typing box on this card: unchanged.", "Thẻ này không có ô gõ: giữ nguyên."),
          "skip");
        const cap = answer.cap;
        const escalate = answer.escalate;
        [
          you,
          typing,
          step(t("Overdue: cap", "Quá hạn: hạ điểm"), cap, cap.note, cap.applies ? "hit" : "skip"),
          step(t("Overdue: escalate", "Quá hạn: chuyển sang Again"), escalate, escalate.note,
            escalate.applies ? "hit" : "skip"),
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
        }, draw);
      }

      // A pick in the example is a change to the example only: no setting moved.
      inputs.addEventListener("click", function () { ask(); });
      return {
        update: function (next) {
          values = next;
          ask();
        },
      };
    });
  })();
