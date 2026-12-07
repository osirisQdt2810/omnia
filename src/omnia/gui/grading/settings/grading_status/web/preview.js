  /**
   * Grading Status' live preview on its settings tab: an example card's answer side with the
   * label where Position puts it — a corner of the card, or Anki's bottom bar after Edit — and
   * with or without its words (Icon only). What the label says comes from Python
   * (`settings_preview`: the reviewer's own report on an example card), so the words are the
   * reviewer's.
   *
   * A fragment of the settings form's script (gui/shell/settings/form/previews.py): it registers itself
   * with the preview piece (05-preview) and reads only the values it is handed. Illustrative:
   * Position, below it, is the control, so it is hidden from screen readers.
   */

  (function () {
    const CORNERS = ["top_left", "top_right", "bottom_left", "bottom_right"];

    registerPreview("grading_status", function (host, ctx) {
      host.setAttribute("aria-hidden", "true");
      host.appendChild(heroCaption(
        t("On a card's answer side", "Ở mặt đáp án của một thẻ"),
        t("Follows the settings below", "Thay đổi theo các cài đặt bên dưới")
      ));
      const body = el("div", "omnia-gs");
      host.appendChild(body);
      // The label as last described, kept while the next description is on its way.
      let label = {icon: "⚖", text: "", place: ""};

      /**
       * The label, as a pill.
       * @return {!Element}
       */
      function pill() {
        const node = el("span", "omnia-gs-pill");
        node.appendChild(el("span", "omnia-gs-icon", label.icon));
        if (label.text) {
          node.appendChild(el("span", "omnia-gs-text", label.text));
        }
        return node;
      }

      function draw(values) {
        const on = !!values.show_label;
        const position = String(values.position || "bottom_bar");
        body.textContent = "";
        const stage = el("div", "omnia-gs-stage");
        const card = el("div", "omnia-gs-card");
        card.appendChild(el("span", "omnia-gs-line omnia-gs-line-short"));
        card.appendChild(el("span", "omnia-gs-word", "resilient"));  // i18n: keep (a card's word)
        card.appendChild(el("span", "omnia-gs-line"));
        CORNERS.forEach(function (corner) {
          if (on && corner === position) {
            const placed = pill();
            placed.setAttribute("data-at", corner);
            card.appendChild(placed);
            return;
          }
          const spot = el("span", "omnia-gs-spot");
          spot.setAttribute("data-at", corner);
          card.appendChild(spot);
        });
        stage.appendChild(card);
        const bar = el("div", "omnia-gs-bar");
        bar.appendChild(el("span", "omnia-gs-edit", "Edit"));  // i18n: keep (Anki's button)
        if (on && CORNERS.indexOf(position) < 0) {
          bar.appendChild(pill());
        }
        stage.appendChild(bar);
        body.appendChild(stage);

        const side = el("div", "omnia-gs-side");
        side.appendChild(el("div", "omnia-gs-place", on ? label.place
          : t("The label is off", "Nhãn đang tắt")));
        side.appendChild(el("div", "omnia-gs-help", on
          ? t("Before you answer, it says the grade the card will get and which feature set it.",
              "Trước khi bạn trả lời, nhãn cho biết thẻ sẽ được chấm mức nào và do tính năng nào.")
          : t("The features it describes grade exactly as before.",
              "Các tính năng mà nhãn mô tả vẫn chấm điểm y như trước.")));
        body.appendChild(side);
      }

      return {
        update: function (values) {
          draw(values);
          ctx.preview(values, {}, function (answer) {
            if (answer.icon) {
              label = {icon: answer.icon, text: answer.text || "", place: answer.place || ""};
              draw(values);
            }
          });
        },
      };
    });
  })();
