  /**
   * Settings form — a feature's live preview: the picture above its settings of what they do,
   * drawn the way the feature looks in Anki, and redrawn as they change (UI_DESIGN §1). Shared
   * like 03-controls. Each feature's own script (gui/<feature>/web/preview.js, listed in
   * gui/shell/settings/form/previews.py) registers its preview here; a page that draws a feature's form
   * attaches the preview just above it.
   *
   * A preview reads only the values handed to it. One whose picture depends on a rule of its
   * feature — the grade a late card gets, the words a label says — asks Python for it through
   * `ctx.preview` (the `preview` op, answered by the plugin's `settings_preview`) and draws the
   * answer, so it can never say something the reviewer would not.
   */

  // Feature id -> function(host, ctx) returning {update: function(!Object)}.
  const PREVIEWS = {};
  // What may have changed a form's values: the same events 05-apply listens to.
  const PREVIEW_EVENTS = ["input", "change", "click", "keyup", "mouseup"];

  /**
   * Register feature `id`'s preview.
   * @param {string} id The plugin id.
   * @param {function(!Element, !Object): {update: function(!Object)}} make Draws the preview
   *     into its host and returns how to redraw it from new values.
   */
  function registerPreview(id, make) {
    PREVIEWS[id] = make;
  }

  /**
   * Draw feature `id`'s preview just above `container`, where its form is drawn, and keep it
   * following `form`'s values. Nothing for a feature without one.
   * @param {string} id The plugin id.
   * @param {!Element} container The form's element.
   * @param {!Object} form What `buildForm` returned.
   * @return {?{stop: function()}} How to take it off the page again.
   */
  function attachPreview(id, container, form) {
    const make = PREVIEWS[id];
    if (!make || !container.parentNode) {
      return null;
    }
    const host = el("div", "omnia-hero");
    host.setAttribute("data-preview", id);
    container.parentNode.insertBefore(host, container);
    let asked = 0;
    const ctx = {
      /**
       * What the feature's rules say about `values` and `example`. Only the answer to the
       * latest question is drawn: answers to earlier ones are for values no longer on screen.
       * @param {!Object} values The settings on screen.
       * @param {!Object} example The example the preview offers to vary.
       * @param {function(!Object)} done Called with the answer ({} when there is none).
       */
      preview: function (values, example, done) {
        asked += 1;
        const mine = asked;
        send("preview", {id: id, values: values, example: example}, function (res) {
          if (mine === asked) {
            done(res || {});
          }
        });
      },
    };
    const view = make(host, ctx);
    let shown = null;
    const follow = function () {
      const values = formValues(form);
      const key = JSON.stringify(values);
      if (key === shown) {
        return;
      }
      shown = key;
      view.update(values);
    };
    PREVIEW_EVENTS.forEach(function (type) { document.addEventListener(type, follow); });
    follow();
    return {
      stop: function () {
        PREVIEW_EVENTS.forEach(function (type) {
          document.removeEventListener(type, follow);
        });
        if (host.parentNode) {
          host.parentNode.removeChild(host);
        }
      },
    };
  }

  /**
   * A preview's caption: a live dot and what it shows, and a note at the far end.
   * @param {string} title
   * @param {string} aside
   * @return {!Element}
   */
  function heroCaption(title, aside) {
    const cap = el("div", "omnia-hero-cap");
    cap.appendChild(el("span", "omnia-hero-live"));
    cap.appendChild(el("span", "omnia-hero-title", title));
    if (aside) {
      cap.appendChild(el("span", "omnia-hero-aside", aside));
    }
    return cap;
  }

  /**
   * A grade as a chip: Anki's name for it, in its answer button's colour.
   * @param {{ease: number, name: string}} grade
   * @param {boolean=} solid A filled chip, for the grade that stands.
   * @return {!Element}
   */
  function gradeChip(grade, solid) {
    const chip = el("span", "omnia-grade" + (solid ? " omnia-grade-solid" : ""), grade.name);
    chip.setAttribute("data-ease", String(grade.ease));
    return chip;
  }

  /**
   * A line icon from TRUSTED path data (a constant in a preview script, never a value), drawn
   * in the text colour.
   * @param {string} path SVG path data in a 24x24 box.
   * @return {!Element}
   */
  function glyph(path) {
    const box = el("span", "omnia-glyph");
    box.innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="' + path +
      '"></path></svg>';
    return box;
  }
