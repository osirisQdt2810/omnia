  /**
   * Answer Grading stats panel — part 5 of 6 of the panel IIFE (load order matters).
   * The section tabs (Typing, Choice) and the Choice tab: how often a choice or a quiz was
   * answered right, the median time per question, the choice/quiz split and a row per note
   * type, for the same deck and range as the Typing tab (`choice_query`).
   */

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
   * One cell of the table, its text set safely.
   * @param {string} text
   * @return {!Element}
   */
  function cell(text) {
    const td = document.createElement("td");
    td.textContent = text;
    return td;
  }

  /**
   * Draw the Choice tab from what `choice_query` answered.
   * @param {!Object} data `{answers, accuracy, median_ms, kinds, by_note_type}`.
   */
  function renderChoice(data) {
    const answers = Number(data.answers || 0);
    setText("ta_ch_answers", fmtInt(answers));
    setText("ta_ch_accuracy", answers ? fmtPct(data.accuracy) : "—");
    setText("ta_ch_median", answers ? fmtSeconds(data.median_ms) : "—");
    const kinds = data.kinds || {};
    setText("ta_ch_clicks", fmtInt(Number(kinds.choice || 0)));
    setText("ta_ch_quizzes", fmtInt(Number(kinds.quiz || 0)));
    const body = document.getElementById("ta_ch_rows");
    if (body) {
      body.textContent = "";
      for (const row of data.by_note_type || []) {
        const tr = document.createElement("tr");
        tr.appendChild(cell(String(row.note_type)));
        tr.appendChild(cell(fmtInt(Number(row.answers || 0))));
        tr.appendChild(cell(fmtPct(row.accuracy)));
        tr.appendChild(cell(fmtSeconds(row.median_ms)));
        body.appendChild(tr);
      }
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
