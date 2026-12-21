  /**
   * Answer Grading stats panel — part 5 of 6 of the panel IIFE (load order matters).
   * The section tabs (Typing, Choice) and the Choice tab, for the same deck and range as the
   * Typing tab (`choice_query`): a donut of the share picked right (the Typing tab's drawing),
   * the median time per question, the choice/quiz split, and one bar per note type. The bars
   * stop at `CHOICE_BARS`, with "+N more" to scroll through the rest inside the same box, so a
   * collection with many note types never grows the card.
   */

  /** How many note-type bars show before "+N more". */
  const CHOICE_BARS = 5;

  const choiceView = {
    expanded: false,
    rows: [],
  };

  /**
   * The tab on screen: "typing" or "choice".
   * @return {string}
   */
  function currentTab() {
    const tab = document.querySelector("#ta-card .ta-tab[aria-selected='true']");
    return tab ? String(tab.getAttribute("data-tab")) : "typing";
  }

  /**
   * Put one section's tab on screen and hide the other.
   * @param {string} name "typing" or "choice".
   */
  function showTab(name) {
    for (const tab of document.querySelectorAll("#ta-card .ta-tab")) {
      tab.setAttribute("aria-selected", String(tab.getAttribute("data-tab") === name));
    }
    for (const panel of document.querySelectorAll("#ta-card [data-panel]")) {
      panel.hidden = panel.getAttribute("data-panel") !== name;
    }
  }

  /** Wire the tab buttons once (idempotent via per-element guard flags). */
  function bindTabsOnce() {
    for (const tab of document.querySelectorAll("#ta-card .ta-tab")) {
      if (tab.__taBound) {
        continue;
      }
      tab.__taBound = true;
      tab.addEventListener("click", () => {
        showTab(String(tab.getAttribute("data-tab")));
        refresh(true);
      });
    }
  }

  /**
   * A time per question, in seconds, as the tab reads it.
   * @param {number} ms
   * @return {string}
   */
  function fmtSeconds(ms) {
    if (typeof ms !== "number" || !isFinite(ms) || ms <= 0) {
      return "—";
    }
    return t("{n} s", "{n} giây", {n: (ms / 1000).toFixed(1)});
  }

  /**
   * A `<span>` with a class and its text set safely.
   * @param {string} cls
   * @param {string} text
   * @return {!Element}
   */
  function span(cls, text) {
    const el = document.createElement("span");
    el.className = cls;
    el.textContent = text;
    return el;
  }

  /**
   * One note type's bar: its name, the share right as the bar's fill, the share and the answers.
   * @param {!Object} row `{note_type, answers, accuracy, median_ms}`.
   * @return {!Element}
   */
  function choiceBar(row) {
    const answers = Number(row.answers || 0);
    const accuracy = Math.max(0, Math.min(100, Number(row.accuracy || 0)));
    const el = document.createElement("div");
    el.className = "ta-bar-row";
    el.title = t(
        "{name}: {pct} right of {answers} answers, median {median} a question",
        "{name}: đúng {pct} trên {answers} câu trả lời, trung vị {median} mỗi câu", {
          name: String(row.note_type),
          pct: fmtPct(accuracy),
          answers: fmtInt(answers),
          median: fmtSeconds(row.median_ms),
        });
    el.appendChild(span("ta-bar-name", String(row.note_type)));
    const track = span("ta-bar-track", "");
    const fill = span("ta-bar-fill", "");
    fill.style.width = accuracy.toFixed(1) + "%";
    track.appendChild(fill);
    el.appendChild(track);
    el.appendChild(span("ta-bar-pct", fmtPct(accuracy)));
    el.appendChild(span("ta-bar-n", fmtInt(answers)));
    return el;
  }

  /** Draw the note-type bars: the first `CHOICE_BARS`, or all of them in a scrolling box. */
  function renderChoiceBars() {
    const box = document.getElementById("ta_ch_bars");
    const more = document.getElementById("ta_ch_more");
    if (!box) {
      return;
    }
    const rows = choiceView.rows;
    const hidden = Math.max(0, rows.length - CHOICE_BARS);
    const shown = choiceView.expanded ? rows : rows.slice(0, CHOICE_BARS);
    box.textContent = "";
    for (const row of shown) {
      box.appendChild(choiceBar(row));
    }
    box.classList.toggle("ta-bars-scroll", choiceView.expanded && hidden > 0);
    if (more) {
      more.hidden = hidden === 0;
      more.textContent = choiceView.expanded ?
        t("Show fewer", "Thu gọn") :
        t("+{n} more", "+{n} nữa", {n: fmtInt(hidden)});
    }
  }

  /** Wire "+N more" once (idempotent via a per-element guard flag). */
  function bindChoiceOnce() {
    const more = document.getElementById("ta_ch_more");
    if (!more || more.__taBound) {
      return;
    }
    more.__taBound = true;
    more.addEventListener("click", () => {
      choiceView.expanded = !choiceView.expanded;
      renderChoiceBars();
    });
  }

  /**
   * Draw the Choice tab from what `choice_query` answered.
   * @param {!Object} data `{answers, accuracy, median_ms, kinds, by_note_type}`.
   */
  function renderChoice(data) {
    bindChoiceOnce();
    const answers = Number(data.answers || 0);
    const accuracy = Math.max(0, Math.min(100, Number(data.accuracy || 0)));
    setText("ta_ch_answers", fmtInt(answers));
    setText("ta_ch_accuracy", answers ? fmtPct(accuracy) : "—");
    setText("ta_ch_right_pct", answers ? fmtPct(accuracy) : "—");
    setText("ta_ch_wrong_pct", answers ? fmtPct(100 - accuracy) : "—");
    setText("ta_ch_median", answers ? fmtSeconds(data.median_ms) : "—");
    const kinds = data.kinds || {};
    setText("ta_ch_clicks", fmtInt(Number(kinds.choice || 0)));
    setText("ta_ch_quizzes", fmtInt(Number(kinds.quiz || 0)));
    const donut = document.getElementById("ta_ch_donut");
    if (donut) {
      renderDonut(donut, answers ? [
        {value: accuracy, color: "#00c853"},
        {value: 100 - accuracy, color: "#ff1744"},
      ] : []);
    }
    choiceView.rows = data.by_note_type || [];
    renderChoiceBars();
    const body = document.getElementById("ta_ch_body");
    if (body) {
      body.hidden = answers === 0;
    }
    const empty = document.getElementById("ta_ch_empty");
    if (empty) {
      empty.hidden = answers > 0;
    }
  }

  /**
   * Query and draw the Choice tab for a deck and a window.
   * @param {!Object} scope `{did, includeSubdecks, startMs, endMs}`.
   * @return {!Promise<void>}
   */
  async function refreshChoice(scope) {
    const res = await pycmdAsync("choice_query", scope);
    if (!res || !res.ok) {
      setText("ta_err", t("Query failed: {error}", "Không truy vấn được: {error}", {
        error: res?.error ?? t("unknown", "không rõ"),
      }));
      return;
    }
    setText("ta_err", "");
    renderChoice(res.data || {});
  }
