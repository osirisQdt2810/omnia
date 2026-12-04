(function () {
  "use strict";

  // ---------------------------------------------------------------------------------------
  // Bridge
  // ---------------------------------------------------------------------------------------
  function send(op, data, cb) {
    pycmd("omnia:" + JSON.stringify({plugin: "cultivation", op: op, data: data || {}}), cb);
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
  document.querySelectorAll(".cv-tab").forEach((tab) => {
    tab.addEventListener("click", () => {
      document.querySelectorAll(".cv-tab").forEach((other) => other.classList.toggle("cv-tab-on", other === tab));
      document.querySelectorAll(".cv-panel").forEach((p) =>
        p.classList.toggle("cv-hidden", p.dataset.panel !== tab.dataset.tab));
    });
  });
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

  function renderDsa(card) {
    const el = $("cv-dsa");
    el.className = "cv-card cv-dsa";
    if (card.missing) {
      el.innerHTML = '<div class="cv-card-top"><div class="cv-domain">🧗 DSA · dsa-journey</div>' + // i18n: keep (names)
        '<div class="cv-realm">' + esc(t("No feed yet", "Chưa có feed")) + "</div></div>" +
        '<div class="cv-card-body"><div class="cv-line">' +
        (card.error
          ? esc(t("The feed could not be read: {error}", "Không đọc được feed: {error}", {error: card.error})) + "<br>"
          : "") +
        t(
          'Run <b>/commit-progress</b> in dsa-journey (its last step writes the feed), or <span class="cv-mono">python3 scripts/cultivation_feed.py</span> there.<br>Expected at <span class="cv-mono">{path}</span>',
          'Chạy <b>/commit-progress</b> trong dsa-journey (bước cuối của nó ghi feed), hoặc <span class="cv-mono">python3 scripts/cultivation_feed.py</span> ở đó.<br>Vị trí cần có: <span class="cv-mono">{path}</span>',
          {path: esc(card.feed_path)}) +
        "</div></div>";
      $("cv-dsa-detail").innerHTML = el.innerHTML;
      return;
    }
    const openDebts = (card.debts || []).length;
    el.innerHTML = header(card, t("🧗 DSA · Elo rating", "🧗 DSA · điểm Elo"), t("rating", "điểm")) +
      '<div class="cv-card-body">' +
      '<div class="cv-stats">' +
      stat(t("Today", "Hôm nay"), signed(card.gain, 1), esc(card.last_attempt
        ? t("last attempt {day}", "lần làm gần nhất {day}", {day: card.last_attempt})
        : t("no attempt yet", "chưa làm bài nào"))) +
      stat(t("Peak", "Cao nhất"), num(card.rating_peak),
        esc(t("neglect never takes more than half", "lơ là bao lâu cũng không mất quá một nửa"))) +
      streakStat(card) +
      stat(t("Lifetime", "Tích lũy"), num(card.lifetime),
        esc(t("rating gained, never decreases", "số điểm đã đạt, không bao giờ giảm"))) +
      stat(t("Attempts", "Lượt làm"), num(card.attempts),
        esc(t("{count} without @status", "{count} không có @status", {count: num(card.unknown)}))) +
      stat(t("Debts", "Nợ"), num(openDebts), esc(openDebts
        ? t("copied, not yet re-solved", "đã chép, chưa giải lại")
        : t("none open", "không còn nợ"))) +
      "</div>" +
      chart(card.history, "var(--hue)", card.next_threshold) +
      '<div class="cv-line">' +
      esc(t("Feed from {when}.", "Feed lúc {when}.", {when: card.generated_at || "?"})) +
      "</div></div>";
    renderDsaDetail(card);
  }

  function days(count) {
    return esc(t("{count} d", "{count} ngày", {count: count}));
  }

  function th(text, cls) {
    return "<th" + (cls ? ' class="' + cls + '"' : "") + ">" + esc(text) + "</th>";
  }

  function textLine(text) {
    return '<div class="cv-line">' + esc(text) + "</div>";
  }

  function renderDsaDetail(card) {
    const debts = (card.debts || []).map((d) => '<tr><td class="omnia-fit">' + esc(d.lc_id) + "</td><td>" + esc(d.title || "") +
      '</td><td class="omnia-fit">' + esc(d.opened) + '</td><td class="omnia-num">' +
      (d.warn ? '<span class="cv-pill cv-pill-bad">' + days(d.days) + "</span>" : days(d.days)) +
      "</td></tr>").join("");
    const recent = (card.recent || []).map((a) => '<tr><td class="omnia-fit">' + esc(a.day) + "</td><td>" + esc(a.lc_id) + ". " +
      esc(a.title || "") + '</td><td class="omnia-fit">' + esc(a.status) + '</td><td class="omnia-num">' + (a.rating == null ? "—" : esc(a.rating)) +
      '</td><td class="omnia-num">' + signed(a.delta, 1) + '</td><td class="cv-muted">' + esc(a.note) + "</td></tr>").join("");
    $("cv-dsa-detail").innerHTML =
      '<div class="cv-box"><h2>' + esc(t("Debts (tâm ma)", "Nợ (tâm ma)")) + "</h2>" + (debts
        ? '<table class="omnia-table"><tr>' + th("LC", "omnia-fit") + // i18n: keep (LeetCode's problem number)
          th(t("Title", "Tên bài")) + th(t("Opened", "Mở từ"), "omnia-fit") +
          th(t("Open for", "Đã mở"), "omnia-num") + "</tr>" + debts + "</table>" +
          textLine(t(
            "A debt closes when you solve the problem again yourself (self or hint) at least a week later.",
            "Một khoản nợ được xóa khi bạn tự giải lại bài đó (self hoặc hint) sau ít nhất một tuần."))
        : textLine(t("No open debts.", "Không còn khoản nợ nào."))) + "</div>" +
      '<div class="cv-box"><h2>' + esc(t("Latest attempts", "Lượt làm gần đây")) + "</h2>" + (recent
        ? '<table class="omnia-table"><tr>' + th(t("Day", "Ngày"), "omnia-fit") + th(t("Problem", "Bài")) +
          th(t("Status", "Trạng thái"), "omnia-fit") + th(t("Problem rating", "Điểm của bài"), "omnia-num") +
          th(t("Your change", "Thay đổi của bạn"), "omnia-num") + th(t("Note", "Ghi chú")) + "</tr>" +
          recent + "</table>"
        : textLine(t("No attempts since the start day yet.", "Chưa có lượt làm nào từ ngày bắt đầu."))) + "</div>";
  }

  // ---------------------------------------------------------------------------------------
  // "How it counts" tab: the start day, Start over, and what moves each score. Nothing to set up.
  // ---------------------------------------------------------------------------------------
  function row(what, effect) {
    return "<tr><td>" + esc(what) + "</td><td>" + esc(effect) + "</td></tr>";
  }

  function effectTable(rows) {
    return '<table class="omnia-table"><tr>' + th(t("You do", "Bạn làm")) + th(t("Effect", "Kết quả")) + "</tr>" +
      rows.join("") + "</table>";
  }

  function renderAbout(card) {
    $("cv-setup").innerHTML =
      '<div class="cv-box"><h2>' + esc(t("Counting since {day}", "Tính từ {day}", {day: card.start})) + "</h2>" +
      textLine(t(
        "Only reviews and solutions from this day on count. Starting over forgets the recorded days and counts from today; your cards and solutions are not touched.",
        "Chỉ các lượt ôn và lời giải từ ngày này trở đi được tính. Bắt đầu lại sẽ quên các ngày đã ghi và tính từ hôm nay; thẻ và lời giải của bạn không bị động tới.")) +
      '<div class="cv-setup-foot"><button class="cv-btn cv-btn-quiet" id="cv-start-over">' +
      esc(startOverLabel()) + "</button></div></div>" +
      '<div class="cv-setup-grid"><div class="cv-box"><h2>' +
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
        "Deck nào cũng được tính. Thẻ bạn gõ từ được tính đủ (1.0), nhớ ra từ 0.9, nhớ ra nghĩa 0.8, chọn trong các phương án 0.6.")) +
      "</div>" +
      '<div class="cv-box"><h2>' + esc(t("🧗 DSA — what raises it", "🧗 DSA — điều gì làm nó tăng")) + "</h2>" +
      effectTable([
        row(t("Solve a hard problem alone, fast", "Tự giải nhanh một bài khó"), t("big rise", "tăng mạnh")),
        row(t("Solve an easy one alone", "Tự giải một bài dễ"), t("small rise", "tăng nhẹ")),
        row(t("Need a hint / the editorial", "Cần gợi ý / lời giải mẫu"),
          t("smaller, or a small drop on easy ones", "tăng ít hơn, hoặc giảm nhẹ với bài dễ")),
        row(t("Copy a solution", "Chép lời giải"),
          t("drop, and a debt until you redo it", "giảm, và thành nợ cho tới khi bạn làm lại")),
        row(t("No problem for over a week", "Không làm bài nào hơn một tuần"), t("slow drift down", "giảm dần")),
      ]) +
      textLine(t(
        "Like a LeetCode rating: you start at 1500 and each solution is a game against the problem's own rating.",
        "Giống điểm LeetCode: bạn bắt đầu ở 1500 và mỗi lời giải là một ván đấu với điểm của chính bài đó.")) +
      "</div></div>";
    $("cv-start-over").addEventListener("click", startOver);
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

  // ---------------------------------------------------------------------------------------
  // Entry points for Python
  // ---------------------------------------------------------------------------------------
  window.cultivation = {
    update: function (domain, card) {
      if (domain === "anki") { renderAnki(card); } else { renderDsa(card); }
      if (card.start) renderAbout(card);
    },
  };

  // Anki injects `pycmd` after the page's own scripts have run, so the first request waits for
  // the bridge instead of throwing a ReferenceError and leaving both cards on "Reading…".
  function whenBridgeReady(start) {
    if (typeof pycmd === "function") { start(); return; }
    setTimeout(() => whenBridgeReady(start), 50);
  }
  whenBridgeReady(() => {
    send("refresh");
    // dsa-journey rewrites the feed after every /commit-progress; Python only answers when it changed.
    setInterval(() => send("poll"), 4000);
  });
})();
