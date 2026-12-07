  /**
   * Display Interval's live preview on its settings tab: the label on Anki's answer bar, in the
   * chosen colour, in Anki's light theme and its dark one — with how well it reads on each
   * (WCAG contrast; 4.5 : 1 is the line for text this small). The label is drawn as the reviewer
   * draws it (web/overlay.js: 12px, weight 800, a soft shadow), and its words and the buttons'
   * intervals come from Python (`settings_preview`), so they are the reviewer's.
   *
   * A fragment of the settings form's script (gui/shell/settings/form/previews.py): it registers itself
   * with the preview piece (05-preview) and reads only the values it is handed. The contrast is
   * said in words, so it is not only a colour.
   */

  (function () {
    // Anki's bottom bar behind the label: its canvas in each theme (Anki's own tokens).
    const THEMES = [
      {id: "light", bg: [245, 245, 245]},
      {id: "dark", bg: [44, 44, 44]},
    ];
    const READABLE = 4.5;
    const OK = "M20 6 9 17l-5-5";
    const ALERT = "M12 8v5 M12 16.5v.01 M10.3 3.9 2.4 18a2 2 0 0 0 1.7 3h15.8a2 2 0 0 0 " +
      "1.7-3L13.7 3.9a2 2 0 0 0-3.4 0z";

    /**
     * `#rrggbb` as [r, g, b], or null when it is not one.
     * @param {string} hex
     * @return {?Array<number>}
     */
    function rgbOf(hex) {
      const m = /^#([0-9a-f]{2})([0-9a-f]{2})([0-9a-f]{2})$/i.exec(String(hex || ""));
      return m ? [parseInt(m[1], 16), parseInt(m[2], 16), parseInt(m[3], 16)] : null;
    }

    /**
     * A colour's relative luminance (WCAG 2).
     * @param {!Array<number>} rgb
     * @return {number}
     */
    function luminance(rgb) {
      const lin = rgb.map(function (c) {
        const s = c / 255;
        return s <= 0.03928 ? s / 12.92 : Math.pow((s + 0.055) / 1.055, 2.4);
      });
      return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2];
    }

    /**
     * How far apart two colours read, 1 to 21.
     * @param {!Array<number>} a
     * @param {!Array<number>} b
     * @return {number}
     */
    function contrast(a, b) {
      const la = luminance(a);
      const lb = luminance(b);
      return (Math.max(la, lb) + 0.05) / (Math.min(la, lb) + 0.05);
    }

    registerPreview("display_interval", function (host, ctx) {
      host.appendChild(heroCaption(
        t("On Anki's answer bar", "Trên thanh trả lời của Anki"),
        t("Follows the settings below", "Thay đổi theo các cài đặt bên dưới")
      ));
      const body = el("div", "omnia-di");
      host.appendChild(body);
      // The reviewer's words, as last described.
      let bar = {label: "", buttons: []};

      function draw(values) {
        const on = !!values.show_interval;
        const color = rgbOf(values.text_color) ? String(values.text_color) : "#c62828";
        const themeNames = {
          light: t("Anki, light", "Anki, giao diện sáng"),
          dark: t("Anki, dark", "Anki, giao diện tối"),
        };
        body.textContent = "";
        THEMES.forEach(function (theme) {
          const cell = el("div", "omnia-di-cell");
          const strip = el("div", "omnia-di-bar");
          strip.setAttribute("data-theme", theme.id);
          // Decorative: the label's words and its contrast are said under it.
          strip.setAttribute("aria-hidden", "true");
          if (on && bar.label) {
            const label = el("span", "omnia-di-label", bar.label);
            label.style.setProperty("--label", color);
            strip.appendChild(label);
          }
          const buttons = el("div", "omnia-di-buttons");
          bar.buttons.forEach(function (button) {
            const key = el("span", "omnia-di-button");
            key.appendChild(el("span", null, button.name));
            key.appendChild(el("small", null, button.interval));
            buttons.appendChild(key);
          });
          strip.appendChild(buttons);
          cell.appendChild(strip);

          const foot = el("div", "omnia-di-foot");
          foot.appendChild(el("span", null, themeNames[theme.id]));
          if (on) {
            const ratio = contrast(rgbOf(color), theme.bg);
            const fine = ratio >= READABLE;
            const verdict = el("span", "omnia-di-ratio");
            verdict.setAttribute("data-state", fine ? "ok" : "low");
            verdict.appendChild(glyph(fine ? OK : ALERT));
            verdict.appendChild(el("span", null, fine
              ? t("{ratio} : 1, readable", "{ratio} : 1, dễ đọc", {ratio: ratio.toFixed(1)})
              : t("{ratio} : 1, hard to read", "{ratio} : 1, khó đọc", {ratio: ratio.toFixed(1)})));
            foot.appendChild(verdict);
          }
          cell.appendChild(foot);
          body.appendChild(cell);
        });
      }

      return {
        update: function (values) {
          draw(values);
          ctx.preview(values, {}, function (answer) {
            if (answer.label) {
              bar = {label: answer.label, buttons: answer.buttons || []};
              draw(values);
            }
          });
        },
      };
    });
  })();
