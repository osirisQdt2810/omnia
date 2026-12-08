(function () {
  "use strict";

  // ---------------------------------------------------------------------------------------
  // Bridge
  // ---------------------------------------------------------------------------------------
  // `omniaSend` (gui/shell/kit/web/bridge.js) waits for Anki's bridge, which connects after this runs.
  function send(op, data, cb) {
    omniaSend("cultivation", op, data || {}, cb);
  }

  const $ = (id) => document.getElementById(id);

  function esc(text) {
    return String(text == null ? "" : text)
      .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
  }
  function num(value, digits) {
    if (value == null || isNaN(value)) return "—";
    return Number(value).toLocaleString("en-US", {maximumFractionDigits: digits || 0});
  }
  function signed(value, digits) {
    if (value == null || isNaN(value)) return '<span class="cv-muted">—</span>';
    const cls = value > 0 ? "cv-pos" : value < 0 ? "cv-neg" : "";
    return '<span class="' + cls + '">' + (value > 0 ? "+" : "") + num(value, digits) + "</span>";
  }
  function toast(text) {
    const el = $("cv-toast");
    el.textContent = text;
    el.classList.remove("cv-hidden");
    clearTimeout(toast.timer);
    toast.timer = setTimeout(() => el.classList.add("cv-hidden"), 2200);
  }

  // ---------------------------------------------------------------------------------------
  // Tabs
  // ---------------------------------------------------------------------------------------
  function showTab(name) {
    document.querySelectorAll(".cv-tab").forEach((other) =>
      other.classList.toggle("cv-tab-on", other.dataset.tab === name));
    document.querySelectorAll(".cv-panel").forEach((p) =>
      p.classList.toggle("cv-hidden", p.dataset.panel !== name));
  }
  document.querySelectorAll(".cv-tab").forEach((tab) => {
    tab.addEventListener("click", () => showTab(tab.dataset.tab));
  });
  // The settings window keeps the tab on screen across a language switch, which draws this page
  // anew (gui/shell/settings 06-embed). Each setting is saved as it changes, so no switch of
  // tab or language loses one.
  window.omniaPlace = () => {
    const on = document.querySelector(".cv-tab.cv-tab-on");
    return {tab: on ? on.dataset.tab : ""};
  };
  window.omniaRestorePlace = (place) => {
    const known = Array.prototype.some.call(document.querySelectorAll(".cv-tab"),
      (tab) => tab.dataset.tab === place.tab);
    if (known) showTab(place.tab);
  };
  $("cv-refresh").addEventListener("click", () => {
    $("cv-refresh").disabled = true;
    send("refresh", {}, () => setTimeout(() => { $("cv-refresh").disabled = false; }, 800));
  });

  // ---------------------------------------------------------------------------------------
  // The history chart (inline SVG — no external assets under the webview's CSP)
  // ---------------------------------------------------------------------------------------
  function chart(points, color, threshold) {
    if (!points || points.length < 2) {
      return '<div class="cv-line">' +
        esc(t("The chart fills in as days are recorded.", "Biểu đồ sẽ đầy dần khi các ngày được ghi lại.")) +
        "</div>";
    }
    const W = 320, H = 70, pad = 4;
    const values = points.map((p) => p.value);
    let lo = Math.min.apply(null, values), hi = Math.max.apply(null, values);
    if (threshold != null) { hi = Math.max(hi, threshold); lo = Math.min(lo, threshold); }
    if (hi - lo < 1e-9) { hi += 1; lo -= 1; }
    const x = (i) => pad + (i * (W - 2 * pad)) / (points.length - 1);
    const y = (v) => H - pad - ((v - lo) * (H - 2 * pad)) / (hi - lo);
    let line = "";
    points.forEach((p, i) => { line += (i ? "L" : "M") + x(i).toFixed(1) + " " + y(p.value).toFixed(1); });
    const area = line + "L" + x(points.length - 1).toFixed(1) + " " + (H - pad) + "L" + pad + " " + (H - pad) + "Z";
    const guide = threshold != null
      ? '<line x1="0" x2="' + W + '" y1="' + y(threshold).toFixed(1) + '" y2="' + y(threshold).toFixed(1) + '"></line>'
      : "";
    return '<svg class="cv-chart" viewBox="0 0 ' + W + " " + H + '" preserveAspectRatio="none">' + guide +
      '<path class="cv-area" fill="' + color + '" d="' + area + '"></path>' +
      '<path class="cv-stroke" stroke="' + color + '" d="' + line + '"></path></svg>' +
      '<div class="cv-bar-label cv-muted"><span>' + esc(points[0].day) + "</span><span>" +
      esc(points[points.length - 1].day) + "</span></div>";
  }

  // ---------------------------------------------------------------------------------------
  // Status cards: the score is the headline, the level follows it both ways
  // ---------------------------------------------------------------------------------------
  function header(card, label, unit) {
    const pct = Math.round((card.progress || 0) * 100);
    const toward = card.next_realm
      ? t("→ {label} · {realm} at <b>{score}</b>", "→ {label} · {realm} ở mức <b>{score}</b>", {
        label: esc(card.next_label), realm: esc(card.next_realm), score: num(card.next_threshold),
      })
      : esc(t("the highest level", "cấp cao nhất"));
    return '<div class="cv-card-top">' +
      '<div class="cv-domain">' +
      t("{label} · since {start}", "{label} · từ {start}", {label: esc(label), start: esc(card.start)}) +
      "</div>" +
      '<div class="cv-realm">' + esc(card.label) + " · " + esc(card.realm) + "<small>L" + card.level + "</small></div>" +
      '<div class="cv-power"><b>' + num(card.score) + "</b> " + esc(unit) + " " + toward + "</div>" +
      '<div class="cv-bar"><span style="width:' + pct + '%"></span></div>' +
      '<div class="cv-bar-label"><span>' + esc(t("{pct}% of the way", "đã đi được {pct}%", {pct: pct})) +
      "</span><span>" +
      (card.to_next != null ? esc(t("{n} to go", "còn {n}", {n: num(card.to_next)})) : "") +
      "</span></div></div>";
  }

  function stat(label, value, note) {
    return '<div class="cv-stat"><div class="cv-stat-label">' + esc(label) + '</div><div class="cv-stat-value">' +
      value + "</div>" + (note ? '<div class="cv-stat-note">' + note + "</div>" : "") + "</div>";
  }

  function streakStat(card) {
    const s = card.streak || {};
    return stat(t("Streak", "Chuỗi ngày"), num(s.days) + (s.active_today ? " ✓" : ""),
      esc(s.freeze_ready
        ? t("1 missed day forgiven per week", "mỗi tuần được bỏ qua 1 ngày lỡ")
        : t("this week's free miss is used", "tuần này đã dùng lượt lỡ miễn phí")));
  }

  function pill(cls, text) {
    return '<span class="cv-pill ' + cls + '">' + esc(text) + "</span>";
  }

  function renderAnki(card) {
    const el = $("cv-anki");
    el.className = "cv-card cv-anki";
    if (card.off) {
      el.innerHTML = '<div class="cv-loading">' +
        esc(t(
          "Your level shows here once Cultivation is on. You can set how it counts now, under How it counts.",
          "Cấp độ của bạn hiện ở đây khi Cultivation được bật. Bạn có thể đặt cách tính điểm ngay bây giờ, ở mục Cách tính điểm.")) +
        "</div>";
      return;
    }
    if (card.missing) {
      el.innerHTML = '<div class="cv-loading">' +
        esc(t("Could not read the collection: {error}", "Không đọc được bộ sưu tập: {error}", {error: card.error})) +
        "</div>";
      return;
    }
    const h = card.health || {};
    const band = card.retention_band;
    const retention = h.retention == null ? "—" : num(h.retention * 100, 1) + "%";
    const bandNote = band === "ok" ? pill("cv-pill-ok", t("healthy", "ổn"))
      : band === "low" ? pill("cv-pill-bad", t("too low", "quá thấp"))
      : band === "high" ? pill("cv-pill-warn", t("could go faster", "có thể học nhanh hơn"))
      : esc(t("no reviews yet", "chưa có lượt ôn"));
    const warnings = [];
    if (band === "low") {
      warnings.push(t(
        "Retention under 80%: too many new cards, or reviews are too late.",
        "Tỉ lệ nhớ dưới 80%: quá nhiều thẻ mới, hoặc ôn quá muộn."));
    }
    if (band === "high") {
      warnings.push(t(
        "Retention over 95%: you could learn faster (FSRS aims for 90%).",
        "Tỉ lệ nhớ trên 95%: bạn có thể học nhanh hơn (FSRS nhắm tới 90%)."));
    }
    if (card.without_fsrs) {
      warnings.push(t(
        "{count} reviewed cards have no FSRS memory state, so their interval stands in for stability. Deck options → FSRS → enable, then Optimize.",
        "{count} thẻ đã ôn chưa có trạng thái trí nhớ FSRS, nên interval của chúng được dùng thay cho stability. Deck options → FSRS → bật lên, rồi bấm Optimize.",
        {count: num(card.without_fsrs)}));
    }
    el.innerHTML = header(card, t("📘 Vocabulary · CEFR", "📘 Từ vựng · CEFR"), t("words", "từ")) +
      '<div class="cv-card-body">' +
      '<div class="cv-stats">' +
      stat(t("Today", "Hôm nay"), signed(card.gain, 1), esc(t(
        "{new} new · {reviews} reviews · {minutes} min",
        "{new} mới · {reviews} lượt ôn · {minutes} phút",
        {new: num(h.new_today), reviews: num(h.reviews_today), minutes: num(h.minutes_today)}))) +
      stat(t("Retention 30d", "Tỉ lệ nhớ 30 ngày"), retention, bandNote) +
      streakStat(card) +
      stat(t("Lifetime", "Tích lũy"), num(card.lifetime),
        esc(t("words gained, never decreases", "số từ đã đạt, không bao giờ giảm"))) +
      stat(t("Words", "Từ"), num(card.counted_words),
        esc(t("reviewed since the start", "đã ôn từ ngày bắt đầu"))) +
      stat(t("Overdue", "Quá hạn"), num(h.overdue), esc(t("review cards", "thẻ ôn tập"))) +
      "</div>" +
      chart(card.history, "var(--hue)", card.next_threshold) +
      '<div class="cv-line">' +
      esc(t(
        "CEFR from vocabulary size only — grammar and skills are not measured.",
        "CEFR chỉ tính theo vốn từ vựng — ngữ pháp và kỹ năng không được đo.")) +
      "</div>" +
      warnings.map((w) => '<div class="cv-warn-box">' + esc(w) + "</div>").join("") +
      "</div>";
  }

  function th(text) {
    return "<th>" + esc(text) + "</th>";
  }

  function textLine(text) {
    return '<div class="cv-line">' + esc(text) + "</div>";
  }

  // ---------------------------------------------------------------------------------------
  // "How it counts" tab: what Cultivation declares in its settings (the start day, the suspended
  // cards), each a control saved as it changes; Start over; and what moves the score. Drawn
  // once, from what Python baked in (`window.__CV`, CultivationPage.settings_payload), so a card
  // arriving never redraws a control being used.
  // ---------------------------------------------------------------------------------------
  const settings = window.__CV || {today: "", fields: []};
  // How long a day typed into the date box rests before it is saved: typing a year digit by
  // digit passes through days (0002, 0020, 0202) nobody means to count from.
  const SETTLE_MS = 700;
  // Each setting's control, by key: its element, and (the start day) how a card updates it.
  const controls = {};

  function el(tag, cls, text) {
    const node = document.createElement(tag);
    if (cls) node.className = cls;
    if (text != null) node.textContent = String(text);
    return node;
  }

  function row(what, effect) {
    return "<tr><td>" + esc(what) + "</td><td>" + esc(effect) + "</td></tr>";
  }

  function effectTable(rows) {
    return '<table class="omnia-table"><tr>' + th(t("You do", "Bạn làm")) + th(t("Effect", "Kết quả")) + "</tr>" +
      rows.join("") + "</table>";
  }

  /**
   * Save one setting (the op named as its key); the toast says how it went.
   * @param {string} key
   * @param {*} value
   * @param {function(*)} kept Called with the value now stored: the asked one, or the old one.
   * @param {*} old
   */
  function saveSetting(key, value, kept, old) {
    send(key, {value: value}, (res) => {
      if (res && res.saved) {
        kept(res.value);
        toast(t("Saved", "Đã lưu"));
        return;
      }
      kept(old);
      if (res && res.error) toast(res.error);
    });
  }

  /** The start day: a date box, no later than today, saved once a day rests in it. */
  function dateControl(field) {
    const box = el("input", "cv-date");
    box.type = "date";
    box.id = "cv-set-" + field.key;
    box.max = settings.today;
    box.value = field.value;
    box.setAttribute("aria-label", field.label);
    let stored = field.value;
    let timer = 0;
    const save = () => {
      clearTimeout(timer);
      timer = 0;
      if (!box.value || box.value === stored) {
        box.value = stored;
        return;
      }
      saveSetting(field.key, box.value, (value) => { stored = value; box.value = value; }, stored);
    };
    box.addEventListener("change", () => {
      clearTimeout(timer);
      timer = setTimeout(save, SETTLE_MS);
    });
    box.addEventListener("blur", () => { if (timer) save(); });
    return {
      node: box,
      // A card pushed after Start over (or a save) carries the start day it counted from.
      showStored: (value) => {
        stored = value;
        if (document.activeElement !== box && !timer) box.value = value;
      },
    };
  }

  /** A setting that is on or off: a switch, saved as it is flipped. */
  function switchControl(field) {
    const wrap = el("label", "cv-switch");
    const box = el("input");
    box.type = "checkbox";
    box.id = "cv-set-" + field.key;
    box.checked = !!field.value;
    box.setAttribute("aria-label", field.label);
    box.addEventListener("change", () => {
      saveSetting(field.key, box.checked, (value) => { box.checked = !!value; }, !box.checked);
    });
    wrap.appendChild(box);
    wrap.appendChild(el("span", "cv-slider"));
    return {node: wrap};
  }

  /** One setting's row: its label and help on the left, its control on the right. */
  function settingRow(field) {
    const line = el("div", "cv-field");
    line.setAttribute("data-key", field.key);
    const words = el("div", "cv-field-words");
    const label = el("label", "cv-field-label", field.label);
    label.setAttribute("for", "cv-set-" + field.key);
    // The name, and after it (outside the <label>, which names the control) an ⓘ saying what
    // the setting means when its help says more than the line under it.
    const name = el("div", "cv-field-name");
    name.appendChild(label);
    if (field.info) name.appendChild(omniaInfoMarker(field.label, field.info));
    words.appendChild(name);
    if (field.help) words.appendChild(el("div", "cv-field-help", field.help));
    line.appendChild(words);
    const control = field.control === "date" ? dateControl(field) : switchControl(field);
    controls[field.key] = control;
    line.appendChild(control.node);
    return line;
  }

  function drawSetup() {
    const setup = $("cv-setup");
    setup.textContent = "";
    const box = el("div", "cv-box");
    box.appendChild(el("h2", null, t("What counts", "Những gì được tính")));
    settings.fields.forEach((field) => box.appendChild(settingRow(field)));
    // Off, nothing has been counted: there is no history to start over.
    if (settings.running !== false) {
      box.appendChild(el("div", "cv-line", t(
        "Starting over forgets the recorded days and counts from today; your cards are not touched.",
        "Bắt đầu lại sẽ quên các ngày đã ghi và tính từ hôm nay; thẻ của bạn không bị động tới.")));
      const foot = el("div", "cv-setup-foot");
      const again = el("button", "cv-btn cv-btn-quiet", startOverLabel());
      again.id = "cv-start-over";
      again.addEventListener("click", startOver);
      foot.appendChild(again);
      box.appendChild(foot);
    }
    setup.appendChild(box);
    const rules = el("div", "cv-box");
    rules.innerHTML = "<h2>" +
      esc(t("📘 Vocabulary — what raises it", "📘 Từ vựng — điều gì làm nó tăng")) + "</h2>" +
      effectTable([
        row(t("Learn a new card", "Học một thẻ mới"), t("+ up to 1 word, right away", "+ tối đa 1 từ, ngay lập tức")),
        row(t("Review a card", "Ôn một thẻ"),
          t("its word counts again and fades slower", "từ của nó được tính lại và phai chậm hơn")),
        row(t("Press Again", "Bấm Again"), t("that word drops back a little", "từ đó tụt lại một chút")),
        row(t("Skip a few days", "Nghỉ vài ngày"), t("words slowly fade", "các từ phai dần")),
      ]) +
      textLine(t(
        "Every deck counts. A card where you type the word counts fully (1.0), recalling the word 0.9, recalling the meaning 0.8, picking among options 0.6.",
        "Deck nào cũng được tính. Thẻ bạn gõ từ được tính đủ (1.0), nhớ ra từ 0.9, nhớ ra nghĩa 0.8, chọn trong các phương án 0.6."));
    setup.appendChild(rules);
  }

  /** A card arrived: the start day it counted from is the stored one; Start over is ready again. */
  function showStart(day) {
    if (controls.start_date) controls.start_date.showStored(day);
    const btn = $("cv-start-over");
    if (btn && btn.disabled) {
      btn.disabled = false;
      btn.dataset.armed = "";
      btn.textContent = startOverLabel();
    }
  }

  function startOverLabel() {
    return t("Start over from today", "Bắt đầu lại từ hôm nay");
  }

  function startOver() {
    const btn = $("cv-start-over");
    // Two clicks rather than a native confirm(): the webview has no dialog chrome of its own.
    if (btn.dataset.armed !== "1") {
      btn.dataset.armed = "1";
      btn.textContent = t(
        "Click again to forget the history and count from today",
        "Bấm lần nữa để quên lịch sử và tính từ hôm nay");
      setTimeout(() => { if (btn.isConnected) { btn.dataset.armed = ""; btn.textContent = startOverLabel(); } }, 4000);
      return;
    }
    btn.disabled = true;
    send("start_over", {}, () => toast(t("Counting from today", "Tính từ hôm nay")));
  }

  drawSetup();
  // Off, there is nothing to recompute.
  $("cv-refresh").hidden = settings.running === false;

  // ---------------------------------------------------------------------------------------
  // Entry points for Python
  // ---------------------------------------------------------------------------------------
  window.cultivation = {
    update: function (domain, card) {
      if (domain === "anki") renderAnki(card);
      if (card.start) showStart(card.start);
    },
  };

  // The first request waits for the bridge in `omniaSend`, instead of throwing a ReferenceError
  // and leaving the card on "Reading…".
  send("refresh");
})();
