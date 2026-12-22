(function () {
  "use strict";

  // ---------------------------------------------------------------------------------------
  // The Study path map. Python pushes each sweep's map (`window.studyPath.update`); the page
  // draws itself from it, so the view and the scroll survive. A topic's drawer, the Organise
  // dry run and the move are asked for as ops; their answers come back pushed or as the
  // op's reply. Every visible word is a t() pair; a status is a word and a colour.
  // ---------------------------------------------------------------------------------------

  /** Post an op to Python (gui/shell/kit/web/bridge.js waits for the bridge). */
  function send(op, data, cb) {
    omniaSend("study_path", op, data || {}, cb);
  }

  const $ = (id) => document.getElementById(id);

  function el(tag, cls, text) {
    const node = document.createElement(tag);
    if (cls) node.className = cls;
    if (text != null) node.textContent = String(text);
    return node;
  }

  // Icons: trusted constants (path data), stroked with currentColor.
  const ICONS = {
    sun: "M12 3v2M12 19v2M4.2 4.2l1.4 1.4M18.4 18.4l1.4 1.4M3 12h2M19 12h2M4.2 19.8l1.4-1.4M18.4 5.6l1.4-1.4M12 8a4 4 0 1 0 0 8 4 4 0 0 0 0-8z",  // i18n: keep (icon path)
    key: "M15 7a4 4 0 1 1-3.9 4.9L4 19v2h3v-2h2v-2h2l1.1-1.1A4 4 0 0 1 15 7z",  // i18n: keep (icon path)
    check: "M4 12.5l5 5L20 7",  // i18n: keep (icon path)
    lock: "M6 11h12v9H6zM8.5 11V8a3.5 3.5 0 0 1 7 0v3",  // i18n: keep (icon path)
    star: "M12 3l2.7 5.6 6.1.9-4.4 4.3 1 6.1L12 17l-5.4 2.9 1-6.1-4.4-4.3 6.1-.9z",  // i18n: keep (icon path)
    book: "M4 5.5A2.5 2.5 0 0 1 6.5 3H20v15H6.5A2.5 2.5 0 0 0 4 20.5zM4 20.5A2.5 2.5 0 0 0 6.5 23H20",  // i18n: keep (icon path)
    mic: "M12 3a3 3 0 0 0-3 3v6a3 3 0 0 0 6 0V6a3 3 0 0 0-3-3zM18.5 11a6.5 6.5 0 0 1-13 0M12 17.5V21",  // i18n: keep (icon path)
    flag: "M5 21V4M5 4h11l-2 4 2 4H5",  // i18n: keep (icon path)
    chevron: "M9 6l6 6-6 6",  // i18n: keep (icon path)
    caret: "M6 9l6 6 6-6",  // i18n: keep (icon path)
    folder: "M3 7h6l2 2h10v10H3z",  // i18n: keep (icon path)
    path: "M5 19a2 2 0 1 0 0-4 2 2 0 0 0 0 4zM19 9a2 2 0 1 0 0-4 2 2 0 0 0 0 4zM7 17h6a4 4 0 0 0 0-8h-2a4 4 0 0 1 0-8h6",  // i18n: keep (icon path)
  };

  function icon(name) {
    const span = el("span");
    span.setAttribute("aria-hidden", "true");
    span.innerHTML = '<svg viewBox="0 0 24 24"><path d="' + ICONS[name] + '"/></svg>';
    return span.firstChild;
  }

  function statusWord(status) {
    switch (status) {
      case "learning": return t("Learning", "Đang học");
      case "learned": return t("Learned", "Đã học xong");
      case "practiced": return t("Practiced", "Đã luyện xong");
      case "mock_ready": return t("Mock ready", "Sẵn sàng Mock");
      default: return t("Not started", "Chưa bắt đầu");
    }
  }

  function roleWord(role) {
    switch (role) {
      case "learn": return t("Learn", "Học");
      case "practice": return t("Practice", "Luyện tập");
      case "mock": return t("Mock", "Mock");
      default: return role;
    }
  }

  function stateWord(state) {
    switch (state) {
      case "secure": return t("secure", "vững");
      case "locked": return t("waiting", "đang chờ");
      case "studying": return t("studying", "đang học");
      default: return t("not started", "chưa học");
    }
  }

  const ROLE_ICON = {learn: "book", practice: "mic", mock: "star"};
  // A stage's colour: what its cards are on their way to.
  const ROLE_STATUS = {learn: "learned", practice: "practiced", mock: "mock_ready"};

  // The bundle whose own path this page draws ("" for the default one, Interview Prep's), and
  // how many stages the last map had: 3 (learn, practice, mock) or 2 (learn, mock: no card
  // practices, so a Mock card waits on the lessons themselves).
  const BUNDLE = window.studyPathBundle || "";
  let stages = 3;

  function pct(share) {
    return Math.round((share || 0) * 100) + "%";
  }

  function share(pair) {
    return pair && pair[1] ? pair[0] / pair[1] : 0;
  }

  /** A progress ring: `value` 0-1, drawn in its status colour, with its percent inside. */
  function ring(value, size, status, label) {
    const stroke = size >= 44 ? 5 : 4;
    const radius = (size - stroke) / 2;
    const length = 2 * Math.PI * radius;
    const box = el("span", "sp-ring" + (size >= 44 ? " sp-ring-lg" : ""));
    box.setAttribute("data-status", status || "learning");
    box.setAttribute("role", "img");
    box.setAttribute("aria-label", label || pct(value));
    const ns = "http://www.w3.org/2000/svg";
    const svg = document.createElementNS(ns, "svg");
    svg.setAttribute("width", size);
    svg.setAttribute("height", size);
    svg.setAttribute("viewBox", "0 0 " + size + " " + size);
    [["sp-ring-track", 0], ["sp-ring-value", Math.max(0, Math.min(1, value || 0))]].forEach(
      function (part) {
        const circle = document.createElementNS(ns, "circle");
        circle.setAttribute("class", part[0]);
        circle.setAttribute("cx", size / 2);
        circle.setAttribute("cy", size / 2);
        circle.setAttribute("r", radius);
        circle.setAttribute("stroke-width", stroke);
        if (part[0] === "sp-ring-value") {
          circle.setAttribute("stroke-dasharray", length.toFixed(2));
          circle.setAttribute("stroke-dashoffset", (length * (1 - part[1])).toFixed(2));
        }
        svg.appendChild(circle);
      });
    box.appendChild(svg);
    if (size >= 30) box.appendChild(el("span", "sp-ring-text", pct(value)));
    return box;
  }

  function bar(value, status) {
    const outer = el("div", "sp-bar");
    if (status) outer.setAttribute("data-status", status);
    const inner = el("span");
    inner.style.width = pct(value);
    outer.appendChild(inner);
    return outer;
  }

  function toast(text) {
    const box = $("sp-toast");
    box.textContent = text;
    box.hidden = false;
    clearTimeout(toast.timer);
    toast.timer = setTimeout(() => { box.hidden = true; }, 2600);
  }

  // ---------------------------------------------------------------------------------------
  // The today strip
  // ---------------------------------------------------------------------------------------
  function renderStrip(payload) {
    const today = payload.today || {};
    const stats = $("sp-stats");
    stats.textContent = "";
    const streak = today.streak || {days: 0, active: false};
    const flame = el("span", "sp-pill sp-pill-streak" + (streak.active ? "" : " sp-cold"));
    flame.appendChild(icon("sun"));
    flame.appendChild(el("span", "", t("{days}-day streak", "Chuỗi {days} ngày", {days: streak.days})));
    flame.title = streak.active
      ? t("You studied today", "Hôm nay bạn đã học")
      : t("Study today to keep it going", "Học hôm nay để giữ chuỗi");
    stats.appendChild(flame);
    stats.appendChild(pill(t("Reviews today", "Lượt ôn hôm nay"), today.reviews || 0));
    const unlocked = today.unlocked || {};
    [["practice", t("Practice opened", "Luyện tập đã mở")], ["mock", t("Mock opened", "Mock đã mở")]]
      .forEach(function (entry) {
        const pair = unlocked[entry[0]];
        if (!pair || (entry[0] === "practice" && stages === 2)) return;
        const cap = pair[1];
        const text = cap ? pair[0] + "/" + cap : String(pair[0]);
        const item = pill(entry[1], text);
        if (cap && pair[0] >= cap) item.classList.add("sp-pill-full");
        stats.appendChild(item);
      });
    const outside = payload.outside || 0;
    const badge = $("sp-outside");
    badge.textContent = String(outside);
    badge.hidden = !outside;
    $("sp-organise").title = outside
      ? t("{count} cards sit outside their stage deck", "{count} thẻ đang nằm ngoài deck giai đoạn của chúng", {count: outside})
      : t("Every card is in its stage deck", "Mọi thẻ đều ở đúng deck giai đoạn");
  }

  function pill(label, value) {
    const node = el("span", "sp-pill");
    node.appendChild(el("span", "", label));
    node.appendChild(el("b", "", value));
    return node;
  }

  // ---------------------------------------------------------------------------------------
  // States
  // ---------------------------------------------------------------------------------------
  function stateCard(iconName, title, text) {
    const card = el("div", "sp-card-state");
    const ico = el("span", "sp-card-state-ico");
    ico.appendChild(icon(iconName));
    card.appendChild(ico);
    const words = el("div");
    words.appendChild(el("h2", "", title));
    words.appendChild(el("p", "", text));
    card.appendChild(words);
    return card;
  }

  function renderState(payload) {
    const box = $("sp-state");
    box.textContent = "";
    const live = payload.state === "live";
    if (payload.state === "loading") {
      box.appendChild(el("div", "sp-loading", t("Reading your collection…", "Đang đọc bộ sưu tập của bạn…")));
    } else if (payload.state === "off") {
      box.appendChild(stateCard("path", t("Your study path starts here", "Lộ trình học của bạn bắt đầu ở đây"), BUNDLE
        ? t("Once this sample is installed (or updated) and Study Path is on for its note types below, this map shows each topic from lessons to its Mock cards, what opens next, and your streak.",
          "Khi mẫu này đã được cài (hoặc cập nhật) và Study Path được bật cho các note type của nó ở bên dưới, bản đồ này cho thấy từng chủ đề từ bài học tới các thẻ Mock của nó, phần nào mở tiếp theo, và chuỗi ngày học của bạn.")
        : t("Once Interview Prep is installed (or updated) and Study Path is on for its note types below, this map shows each topic from lessons to practice to the Mock card, what opens next, and your streak.",
          "Khi Interview Prep đã được cài (hoặc cập nhật) và Study Path được bật cho các note type của nó ở bên dưới, bản đồ này cho thấy từng chủ đề từ bài học tới luyện tập tới thẻ Mock, phần nào mở tiếp theo, và chuỗi ngày học của bạn.")));
    } else if (payload.state === "empty") {
      box.appendChild(stateCard("flag", t("Nothing on the path yet", "Chưa có gì trên lộ trình"), BUNDLE
        ? t("Turn Study Path on for this sample's note types below and tag your notes topic::…: a Mock card opens once the lessons with its topic are secure.",
          "Hãy bật Study Path cho các note type của mẫu này ở bên dưới và gắn tag topic::… cho note: một thẻ Mock mở khi các bài học cùng chủ đề đã vững.")
        : t("Give your note types a role under Study Path below (Learning Quiz learns, Interview Speaking practices, its Mock card is the mock interview) and tag your notes topic::… with the same topic on both.",
          "Hãy đặt vai trò cho các note type ở mục Study Path bên dưới (Learning Quiz để học, Interview Speaking để luyện tập, thẻ Mock của nó là buổi phỏng vấn thử) và gắn tag topic::… cùng một chủ đề cho cả hai.")));
    }
    if (live && payload.fsrs === false) {
      box.appendChild(el("div", "sp-notice", t(
        "FSRS is off: a card's interval stands in for its stability, and recall is not checked.",
        "FSRS đang tắt: interval của thẻ được dùng thay cho stability, và khả năng nhớ không được kiểm tra.")));
    }
    if (live && payload.unmatched && payload.unmatched.length) {
      box.appendChild(el("div", "sp-notice sp-notice-soft", t(
        "No lessons carry these topics, so they hold nothing back (check the tag spelling): {tags}",
        "Không bài học nào mang các chủ đề này, nên chúng không giữ gì lại (hãy kiểm tra cách viết tag): {tags}",
        {tags: payload.unmatched.join(", ")})));
    }
    $("sp-strip").hidden = !live;
    $("sp-views").hidden = !live;
    if (!live) {
      $("sp-hero").hidden = true;
      $("sp-decks").hidden = true;
      $("sp-topics").hidden = true;
    }
  }

  // ---------------------------------------------------------------------------------------
  // The next unlock
  // ---------------------------------------------------------------------------------------
  function renderHero(upcoming, opened) {
    const hero = $("sp-hero");
    hero.textContent = "";
    hero.hidden = false;
    if (!upcoming) {
      const done = el("div", "sp-hero-done");
      done.appendChild(icon("check"));
      done.appendChild(el("div", "sp-hero-title", opened
        ? t("Something opened today. Keep going!", "Hôm nay đã có phần mới mở. Cứ tiếp tục nhé!")
        : t("Nothing is waiting on a single topic right now. Keep reviewing!", "Hiện không có gì chờ riêng một chủ đề. Cứ tiếp tục ôn nhé!")));
      hero.appendChild(done);
      return;
    }
    const cap = el("div", "sp-hero-cap");
    cap.appendChild(icon("key"));
    cap.appendChild(el("span", "", t("Next unlock", "Sắp mở khóa")));
    hero.appendChild(cap);
    const what = upcoming.role === "mock" ? t("the Mock card", "thẻ Mock") : t("practice", "phần luyện tập");
    const title = el("div", "sp-hero-title");
    title.innerHTML = t(
      "{count} more cards to unlock <b>{topic}</b> {what}",
      "Còn {count} thẻ nữa để mở {what} <b>{topic}</b>",
      {count: upcoming.needed, topic: escape(upcoming.label), what: escape(what)});
    hero.appendChild(title);
    hero.appendChild(el("div", "sp-hero-sub", t(
      "It opens {count} notes waiting on this topic.",
      "Nó mở {count} note đang chờ chủ đề này.", {count: upcoming.opens})));
    const row = el("div", "sp-hero-row");
    const barBox = el("div", "sp-hero-bar");
    barBox.appendChild(bar(upcoming.target ? upcoming.secure / upcoming.target : 0));
    const label = el("div", "sp-bar-label");
    label.appendChild(el("span", "", t("{secure} of {target} secure", "{secure}/{target} đã vững",
      {secure: upcoming.secure, target: upcoming.target})));
    label.appendChild(el("span", "", t("{total} in the topic", "{total} trong chủ đề", {total: upcoming.total})));
    barBox.appendChild(label);
    row.appendChild(barBox);
    const study = el("button", "sp-btn", t("Study these", "Học các thẻ này"));
    study.type = "button";
    study.addEventListener("click", () => browse(upcoming.query));
    row.appendChild(study);
    hero.appendChild(row);
  }

  function escape(text) {
    return String(text == null ? "" : text)
      .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
  }

  function browse(query) {
    send("open_browser", {query: query}, (res) => { if (res && res.error) toast(res.error); });
  }

  // ---------------------------------------------------------------------------------------
  // The decks view: WHERE to study. A card per group of decks (track, section, deeper),
  // nested; each with its due, new and locked cards and a lane learn -> practice -> mock of the
  // stage decks right in it, each with the same three counts
  // ---------------------------------------------------------------------------------------
  // What the learner folded, kept across redraws: topics by key, deck groups by "deck:" + path.
  const shut = {};

  function renderDecks(tracks) {
    const box = $("sp-decks");
    box.textContent = "";
    box.appendChild(el("p", "sp-view-lead", t(
      "Where to study: each deck with the cards due today, the new ones open to you, and the ones Study Path still holds.",
      "Học ở đâu: mỗi deck kèm số thẻ đến hạn hôm nay, thẻ mới đã mở cho bạn, và thẻ Study Path còn giữ lại.")));
    const list = el("div", "sp-tracks");
    tracks.forEach(function (track) {
      if (!track.path) list.appendChild(el("h3", "sp-other-title", t("Other decks", "Các deck khác")));
      list.appendChild(groupCard(track, 0));
    });
    box.appendChild(list);
  }

  /** Due, new and locked, as three small counts (the ones at 0 muted). */
  function counts(item) {
    const row = el("div", "sp-counts");
    [["due", t("{count} due", "{count} đến hạn", {count: item.due || 0})],
     ["new", t("{count} new", "{count} mới", {count: item.new || 0})],
     ["locked", t("{count} locked", "{count} đang khóa", {count: item.locked || 0})]]
      .forEach(function (entry) {
        const pill = el("span", "sp-count", entry[1]);
        pill.setAttribute("data-count", entry[0]);
        if (!item[entry[0]]) pill.classList.add("sp-count-zero");
        row.appendChild(pill);
      });
    return row;
  }

  function groupCard(group, depth) {
    const top = depth === 0;
    const card = el(top ? "article" : "section", top ? "sp-track" : "sp-track sp-group");
    if (!top && shut["deck:" + group.path]) card.classList.add("sp-shut");
    const head = el("div", "sp-track-head");
    const kids = group.groups || [];
    if (!top && kids.length) {
      const caret = el("button", "sp-caret");
      caret.type = "button";
      caret.setAttribute("aria-label", t("Fold", "Thu gọn"));
      caret.appendChild(icon("caret"));
      caret.addEventListener("click", function () {
        const key = "deck:" + group.path;
        shut[key] = !shut[key];
        card.classList.toggle("sp-shut", !!shut[key]);
      });
      head.appendChild(caret);
    }
    const words = el("div", "sp-track-words");
    words.appendChild(el(top ? "h2" : "h3", "sp-track-name", group.name || t("Cards outside a track", "Thẻ ngoài các nhánh")));
    if (group.path) words.appendChild(el("div", "sp-track-sub", group.path));
    head.appendChild(words);
    head.appendChild(counts(group));
    card.appendChild(head);
    if (group.stages.length) {
      const lane = el("div", "sp-lane");
      group.stages.forEach(function (stage, index) {
        if (index) {
          const chevron = el("span", "sp-chevron");
          chevron.appendChild(icon("chevron"));
          lane.appendChild(chevron);
        }
        lane.appendChild(stageColumn(stage));
      });
      card.appendChild(lane);
    }
    if (kids.length) {
      const nested = el("div", "sp-groups");
      kids.forEach((kid) => nested.appendChild(groupCard(kid, depth + 1)));
      card.appendChild(nested);
    }
    return card;
  }

  function stageColumn(stage) {
    const column = el("div", "sp-stage");
    column.setAttribute("data-status", ROLE_STATUS[stage.role] || "learning");
    const title = el("div", "sp-stage-title");
    title.appendChild(icon(ROLE_ICON[stage.role] || "book"));
    title.appendChild(el("span", "", stage.label || roleWord(stage.role)));
    column.appendChild(title);
    column.appendChild(counts(stage));
    column.appendChild(el("div", "sp-stage-count", t("{notes} notes · {secure} of {total} cards secure",
      "{notes} note · {secure}/{total} thẻ đã vững", {notes: stage.notes, secure: stage.secure, total: stage.total})));
    return column;
  }

  // ---------------------------------------------------------------------------------------
  // The topics view: WHAT you know. The topic tree (track -> section -> technique), each with
  // its status, the decks its cards live in and what it opens next; the topic picked has its
  // dependency flow and the worked "learn this -> unlocks that" beside it
  // ---------------------------------------------------------------------------------------
  // The topic in focus, kept across redraws.
  let focusKey = "";
  let flowView = null;

  function renderTopics(topics, upcoming) {
    const box = $("sp-topics");
    box.textContent = "";
    box.appendChild(el("p", "sp-view-lead", t(
      "What you know: each topic's status, what it opens next and why. Pick one to see what its lessons unlock.",
      "Bạn đã biết gì: trạng thái từng chủ đề, phần nào mở tiếp theo và vì sao. Chọn một chủ đề để xem bài học của nó mở khóa gì.")));
    const grid = el("div", "sp-topics-grid");
    const tree = el("div", "sp-tree");
    const children = {};
    topics.forEach(function (node) {
      (children[node.parent] = children[node.parent] || []).push(node);
    });
    (children[""] || []).forEach((node) => tree.appendChild(treeNode(node, children)));
    grid.appendChild(tree);
    const focus = el("section", "sp-focus");
    focus.id = "sp-focus";
    grid.appendChild(focus);
    box.appendChild(grid);
    // The topic in focus stays while it is on the map; else the next unlock's, else the last.
    const known = topics.some((node) => node.key === focusKey);
    if (!known) {
      focusKey = upcoming && upcoming.key ? upcoming.key : (topics.length ? topics[topics.length - 1].key : "");
    }
  }

  function treeNode(node, children) {
    const kids = children[node.key] || [];
    const item = el("div", "sp-node" + (shut[node.key] ? " sp-shut" : ""));
    item.setAttribute("data-status", node.status);
    const row = el("button", "sp-node-row");
    row.type = "button";
    row.setAttribute("data-topic", node.key);
    row.setAttribute("aria-pressed", String(node.key === focusKey));
    const caret = el("span", "sp-caret" + (kids.length ? "" : " sp-caret-none"));
    caret.appendChild(icon("caret"));
    if (kids.length) {
      caret.addEventListener("click", function (event) {
        event.stopPropagation();
        shut[node.key] = !shut[node.key];
        item.classList.toggle("sp-shut", !!shut[node.key]);
      });
    }
    row.appendChild(caret);
    const main = node.practice[1] && node.status !== "new" && node.status !== "learning"
      ? share(node.practice) : share(node.learn);
    row.appendChild(ring(main, 30, node.status));
    const text = el("span", "sp-node-text");
    text.appendChild(el("div", "sp-node-label", node.label));
    const lines = [];
    if (node.learn[1]) lines.push(t("learn {a}/{b}", "học {a}/{b}", {a: node.learn[0], b: node.learn[1]}));
    if (node.practice[1]) lines.push(t("practice {a}/{b}", "luyện tập {a}/{b}", {a: node.practice[0], b: node.practice[1]}));
    if (node.mock[1]) lines.push(t("mock {a}/{b}", "Mock {a}/{b}", {a: node.mock[0], b: node.mock[1]}));
    text.appendChild(el("div", "sp-node-counts", lines.join(" · ")));
    const next = nextLine(node.next);
    if (next) text.appendChild(el("div", "sp-node-next", next));
    if ((node.decks || []).length) {
      const decks = el("div", "sp-node-decks");
      decks.appendChild(icon("folder"));
      decks.appendChild(el("span", "", node.decks.join(" · ")));
      text.appendChild(decks);
    }
    row.appendChild(text);
    row.appendChild(statusPill(node.status));
    row.addEventListener("click", () => selectTopic(node.key));
    item.appendChild(row);
    kids.forEach((kid) => item.appendChild(treeNode(kid, children)));
    return item;
  }

  /** What a topic opens next, and why it waits, in one line ("" when nothing waits on it). */
  function nextLine(next) {
    if (!next) return "";
    if (next.role === "mock") {
      if (!next.needed) return t("Next: its Mock card opens with the daily cap", "Tiếp theo: thẻ Mock mở theo hạn mức mỗi ngày");
      // What it waits on HERE: the lessons on a two-stage path, and on a bundle's own path at a
      // topic no practice card reaches (ADR-128).
      return next.waitsOn === "learn"
        ? t("Next: its Mock card, after {count} more lessons are secure", "Tiếp theo: thẻ Mock, sau khi thêm {count} bài học vững", {count: next.needed})
        : t("Next: its Mock card, after {count} more practice cards are secure", "Tiếp theo: thẻ Mock, sau khi thêm {count} thẻ luyện tập vững", {count: next.needed});
    }
    return next.needed
      ? t("Next: {waiting} practice notes, after {count} more lessons are secure", "Tiếp theo: {waiting} note luyện tập, sau khi thêm {count} bài học vững", {waiting: next.waiting, count: next.needed})
      : t("Next: its practice opens with the daily cap", "Tiếp theo: phần luyện tập mở theo hạn mức mỗi ngày");
  }

  function selectTopic(key) {
    focusKey = key;
    document.querySelectorAll(".sp-node-row").forEach(function (row) {
      row.setAttribute("aria-pressed", String(row.getAttribute("data-topic") === key));
    });
    send("steps", {topic: key}, function (res) {
      if (!res || res.error) {
        toast((res && res.error) || t("That topic could not be opened.", "Không mở được chủ đề này."));
        return;
      }
      renderFocus(res);
    });
  }

  /** The stages a topic goes through, the one it is at marked. */
  function stagesStrip(status) {
    const order = ["new", "learning", "learned", "practiced", "mock_ready"]
      .filter((stage) => stages === 3 || stage !== "practiced");
    const at = order.indexOf(status);
    const strip = el("ol", "sp-stages");
    order.forEach(function (stage, index) {
      const item = el("li", "sp-stages-step", statusWord(stage));
      item.setAttribute("data-status", stage);
      if (index < at) item.setAttribute("data-done", "true");
      if (index === at) item.setAttribute("aria-current", "step");
      strip.appendChild(item);
    });
    return strip;
  }

  /** A flow node's title and line, worded here (the kit draws it). */
  function describeNode(node) {
    if (node.kind === "more") {
      return {title: t("+{count} more notes", "+{count} note nữa", {count: node.count}), sub: ""};
    }
    if (node.kind === "learn") {
      return {title: node.label, sub: t("Learn · {a} of {b} secure", "Học · {a}/{b} vững", {a: node.secure, b: node.total})};
    }
    const chain = (node.cards || []).map((c) => c.name + (c.secure ? " ✓" : "")).join(" → ");  // i18n: keep (card names)
    const kind = node.kind === "track" ? t("Track Mock", "Mock của nhánh")
      : node.kind === "mock" ? t("Mock", "Mock") : "";
    return {title: node.label || t("(empty)", "(trống)"), sub: kind ? kind + (chain ? " · " + chain : "") : chain};
  }

  /** The worked "learn this -> unlocks that" of the topic in focus, step by step. */
  function explainSteps(ex) {
    const steps = [];
    const learn = ex.learn || {};
    const practice = ex.practice || {};
    const bar = {share: pct(learn.share), days: learn.days, recall: pct(learn.recall)};
    if (learn.total && learn.done) {
      steps.push(t("{topic}'s lessons are secure: {secure} of {total}.", "Bài học của {topic} đã vững: {secure}/{total}.",
        {topic: ex.label, secure: learn.secure, total: learn.total}));
    } else if (learn.total) {
      steps.push(t("Finish {count} more Learn cards of {topic} (≥ {share} secure, each lasting ≥ {days} d and recalled at ≥ {recall}).",
        "Học thêm {count} thẻ Learn của {topic} (≥ {share} vững, mỗi thẻ bền ≥ {days} ngày và nhớ được ≥ {recall}).",
        Object.assign({count: learn.needed, topic: ex.label}, bar)));
    }
    if (practice.notes) {
      steps.push(learn.done
        ? t("Its {notes} Interview notes are open ({waiting} still wait for the daily cap or another topic).",
          "{notes} note Interview của nó đã mở ({waiting} còn chờ hạn mức mỗi ngày hoặc chủ đề khác).",
          {notes: practice.notes, waiting: practice.waiting})
        : t("→ This unlocks its {notes} Interview notes, a few a day. Each starts with its Ask card; Order, Shadow and Run follow as the card before is secure.",
          "→ Việc này mở khóa {notes} note Interview của nó, vài note mỗi ngày. Mỗi note bắt đầu bằng thẻ Ask; Order, Shadow và Run theo sau khi thẻ trước đã vững.",
          {notes: practice.notes}));
      steps.push(practice.done
        ? t("Its practice is secure.", "Phần luyện tập của nó đã vững.")
        : t("→ When {target} of their {total} cards are secure (each lasting ≥ {days} d)…",
          "→ Khi {target}/{total} thẻ của chúng đã vững (mỗi thẻ bền ≥ {days} ngày)…",
          {target: practice.target, total: practice.total, days: practice.days}));
    }
    if (ex.mock) {
      steps.push(t("→ the {group} Mock opens.", "→ thẻ Mock của {group} mở.", {group: ex.mock.label}));
    }
    if (ex.trackMock) {
      steps.push(ex.trackMock.waitsOn === "learn"
        ? t("→ Then the {track} Mock, once every section of the track is learned.",
          "→ Rồi đến Mock của {track}, khi mọi phần của nhánh đã học xong.", {track: ex.trackMock.label})
        : t("→ Then the {track} Mock, once every section of the track is practiced.",
          "→ Rồi đến Mock của {track}, khi mọi phần của nhánh đã luyện xong.", {track: ex.trackMock.label}));
    }
    if (!steps.length) {
      steps.push(t("No cards on this topic yet.", "Chủ đề này chưa có thẻ nào."));
    }
    return steps;
  }

  function renderFocus(topic) {
    const box = $("sp-focus");
    if (!box) return;
    box.textContent = "";
    const head = el("div", "sp-focus-head");
    const words = el("div");
    const path = topic.path || [];
    if (path.length > 1) words.appendChild(el("div", "sp-crumbs", path.slice(0, -1).join(" › ")));
    words.appendChild(el("h3", "sp-focus-title", topic.label));
    head.appendChild(words);
    head.appendChild(statusPill(topic.status));
    box.appendChild(head);
    box.appendChild(stagesStrip(topic.status));
    const flow = topic.flow || {nodes: []};
    if ((flow.nodes || []).length) {
      const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
      svg.setAttribute("class", "omnia-flow sp-flow");
      svg.setAttribute("role", "group");
      svg.setAttribute("aria-label", t("What opens what", "Phần nào mở phần nào"));
      box.appendChild(svg);
      flowView = new OmniaFlowView(svg, {
        describe: describeNode,
        onNode: function (node) {
          if (node.kind === "learn" && node.topic && node.topic !== focusKey) {
            selectTopic(node.topic);
          } else {
            flowView.focus(node.id);
          }
        },
      });
      flowView.render(flow);
      box.appendChild(el("div", "sp-legend", t(
        "Green: secure. Blue: open now. Dashed: still waiting. Click a lesson box to focus its topic.",
        "Xanh lá: đã vững. Xanh dương: đang mở. Nét đứt: còn chờ. Bấm một ô bài học để tập trung vào chủ đề đó.")));
    }
    box.appendChild(el("h4", "sp-h3", t("Learn this → unlocks that", "Học phần này → mở khóa phần kia")));
    const list = el("ol", "sp-explain");
    explainSteps(topic.explain || {}).forEach((line) => list.appendChild(el("li", "", line)));
    box.appendChild(list);
    if ((topic.decks || []).length) {
      box.appendChild(el("h4", "sp-h3", t("Where its cards live", "Thẻ của nó nằm ở đâu")));
      const decks = el("ul", "sp-list sp-focus-decks");
      topic.decks.forEach(function (deck) {
        const item = el("li");
        item.appendChild(icon(ROLE_ICON[deck.role] || "book"));
        item.appendChild(el("span", "", deck.deck));
        item.appendChild(el("span", "sp-muted", t("{count} cards", "{count} thẻ", {count: deck.cards})));
        decks.appendChild(item);
      });
      box.appendChild(decks);
    }
    const more = el("button", "sp-btn sp-btn-quiet", t("Steps and waiting notes…", "Các bước và note đang chờ…"));
    more.type = "button";
    more.addEventListener("click", () => drawerBody((panel) => topicDrawer(panel, topic)));
    box.appendChild(more);
  }

  function statusPill(status) {
    const node = el("span", "sp-status");
    node.setAttribute("data-status", status);
    if (status === "new") node.appendChild(icon("lock"));
    if (status === "mock_ready") node.appendChild(icon("star"));
    if (status === "practiced") node.appendChild(icon("check"));
    node.appendChild(document.createTextNode(statusWord(status)));
    return node;
  }

  // ---------------------------------------------------------------------------------------
  // The drawer: a topic's steps and why its notes wait; Organise decks
  // ---------------------------------------------------------------------------------------
  let drawerWidth = 420;

  function drawer() {
    return omniaSideDrawer("sp-drawer", {
      width: drawerWidth,
      min: 300,
      max: 640,
      labels: {title: t("Study path details", "Chi tiết lộ trình"), resize: t("Resize", "Đổi kích thước")},
      onResize: (width) => { drawerWidth = width; },
      onClose: closeDrawer,
    });
  }

  function closeDrawer() {
    drawer().close();
  }

  function drawerBody(build) {
    const panel = drawer();
    panel.body.textContent = "";
    const box = el("div", "sp-drawer");
    build(box);
    panel.body.appendChild(box);
    panel.body.scrollTop = 0;
    panel.open();
  }

  function drawerHead(box, crumbs, title, status) {
    const head = el("div", "sp-drawer-head");
    const words = el("div", "sp-drawer-titles");
    if (crumbs) words.appendChild(el("div", "sp-crumbs", crumbs));
    words.appendChild(el("h2", "sp-drawer-title", title));
    if (status) words.appendChild(statusPill(status));
    head.appendChild(words);
    const close = el("button", "sp-close", "×");  // i18n: keep (a symbol)
    close.type = "button";
    close.setAttribute("aria-label", t("Close", "Đóng"));
    close.addEventListener("click", closeDrawer);
    head.appendChild(close);
    box.appendChild(head);
  }

  function topicDrawer(box, topic) {
    const path = topic.path || [];
    drawerHead(box, path.slice(0, -1).join(" › "), topic.label, topic.status);
    const rings = el("div", "sp-rings");
    [["learn", "learned"], ["practice", "practiced"], ["mock", "mock_ready"]]
      .filter((entry) => stages === 3 || entry[0] !== "practice")
      .forEach(function (entry) {
        const pair = (topic.rings || {})[entry[0]] || [0, 0];
        const cell = el("div", "sp-ring-box");
        cell.appendChild(ring(share(pair), 44, pair[1] ? entry[1] : "new"));
        cell.appendChild(el("div", "sp-ring-box-label", roleWord(entry[0])));
        cell.appendChild(el("div", "sp-ring-box-count", pair[1]
          ? t("{a} of {b} secure", "{a}/{b} đã vững", {a: pair[0], b: pair[1]})
          : t("no cards", "không có thẻ")));
        rings.appendChild(cell);
      });
    box.appendChild(rings);
    if (topic.locked && topic.locked.length) {
      box.appendChild(el("h3", "sp-h3", t("Why notes are waiting", "Vì sao các note đang chờ")));
      const why = el("ul", "sp-why");
      topic.locked.forEach(function (note) {
        const item = el("li");
        item.appendChild(el("div", "sp-why-note", note.note));
        const missing = note.missing.map((m) => t("{topic}: {count} more cards secure", "{topic}: thêm {count} thẻ vững", {topic: m.label, count: m.needed}));
        item.appendChild(el("div", "sp-why-missing", missing.length
          ? missing.join(" · ")
          : t("Opens with the next day's cap.", "Mở theo hạn mức của ngày hôm sau.")));
        why.appendChild(item);
      });
      box.appendChild(why);
    }
    box.appendChild(el("h3", "sp-h3", t("Steps", "Các bước")));
    const steps = el("ol", "sp-steps");
    (topic.steps || []).forEach(function (step) {
      const item = el("li", "sp-step" + (step.current ? " sp-step-current" : ""));
      item.setAttribute("data-state", step.state);
      item.setAttribute("data-status", step.state === "secure" ? ROLE_STATUS[step.role] : step.state === "locked" ? "new" : "learning");
      item.appendChild(el("span", "sp-step-dot"));
      const text = el("div", "sp-step-text");
      text.appendChild(el("div", "sp-step-note", step.note || t("(empty)", "(trống)")));
      text.appendChild(el("div", "sp-step-meta", roleWord(step.role) + " · " + stateWord(step.state)));
      item.appendChild(text);
      if (step.current) item.appendChild(el("span", "sp-here", t("You are here", "Bạn đang ở đây")));
      steps.appendChild(item);
    });
    if (!(topic.steps || []).length) steps.appendChild(el("li", "sp-muted", t("No notes on this topic yet.", "Chủ đề này chưa có note nào.")));
    box.appendChild(steps);
    const foot = el("div", "sp-drawer-foot");
    if (topic.locked && topic.locked.length) {
      const show = el("button", "sp-btn sp-btn-quiet", t("Show waiting cards in Browse", "Xem các thẻ đang chờ trong Browse"));
      show.type = "button";
      show.addEventListener("click", () => browse(topic.query));
      foot.appendChild(show);
    }
    box.appendChild(foot);
  }

  function openOrganise() {
    drawerBody(function (box) {
      drawerHead(box, "", t("Organise decks", "Sắp xếp deck"), "");
      box.appendChild(el("p", "sp-muted", t(
        "Moves each card into the stage deck of the section its topic names (a whole-track Mock card into its track's). Cards are moved, never re-created: their history and schedule stay.",
        "Chuyển từng thẻ vào deck giai đoạn của phần mà chủ đề của nó chỉ tới (thẻ Mock của cả nhánh thì vào deck của nhánh). Thẻ được chuyển, không bao giờ tạo lại: lịch sử và lịch ôn được giữ.")));
      box.appendChild(el("div", "sp-loading", t("Working out the moves…", "Đang tính các thay đổi…")));
    });
    send("organise_preview", {}, function (res) {
      if (res && res.error) showOrganise({error: res.error});
    });
  }

  function skippedWord(reason) {
    switch (reason) {
      case "filtered": return t("in a filtered deck: study that deck first", "trong deck lọc: hãy học deck đó trước");
      case "ambiguous": return t("its topic matches more than one track", "chủ đề của nó khớp nhiều hơn một nhánh");
      default: return t("no track found from its deck or topic", "không tìm được nhánh từ deck hay chủ đề của nó");
    }
  }

  function showOrganise(preview) {
    drawerBody(function (box) {
      drawerHead(box, "", t("Organise decks", "Sắp xếp deck"), "");
      if (preview.error) {
        box.appendChild(el("div", "sp-notice", preview.error));
        return;
      }
      if (!preview.count) {
        box.appendChild(el("p", "", t("Every card is already in its stage deck.", "Mọi thẻ đều đã ở đúng deck giai đoạn.")));
      } else {
        const table = el("table", "sp-moves");
        const head = el("tr");
        [t("From", "Từ"), t("To", "Đến"), t("Cards", "Thẻ")].forEach((h) => head.appendChild(el("th", "", h)));
        table.appendChild(head);
        preview.groups.forEach(function (group) {
          const row = el("tr");
          row.appendChild(el("td", "", group.from));
          const to = el("td", "", group.to);
          if (group.presetChanges) {
            to.appendChild(el("div", "sp-warn", t(
              "Another options preset: retention, FSRS parameters and limits change for these cards.",
              "Preset tùy chọn khác: retention, tham số FSRS và giới hạn sẽ đổi với các thẻ này.")));
          }
          row.appendChild(to);
          row.appendChild(el("td", "sp-num", group.count));
          table.appendChild(row);
        });
        box.appendChild(table);
      }
      if (preview.create && preview.create.length) {
        box.appendChild(el("h3", "sp-h3", t("Decks to create", "Deck sẽ tạo")));
        const list = el("ul", "sp-list");
        preview.create.forEach((name) => list.appendChild(el("li", "", name)));
        box.appendChild(list);
      }
      const skipped = Object.keys(preview.skipped || {});
      if (skipped.length) {
        box.appendChild(el("h3", "sp-h3", t("Left where they are", "Giữ nguyên chỗ")));
        const list = el("ul", "sp-list");
        skipped.forEach((reason) => list.appendChild(el("li", "", t("{count} cards: {why}", "{count} thẻ: {why}",
          {count: preview.skipped[reason], why: skippedWord(reason)}))));
        box.appendChild(list);
      }
      const foot = el("div", "sp-drawer-foot");
      const move = el("button", "sp-btn", t("Move {count} cards", "Chuyển {count} thẻ", {count: preview.count}));
      move.type = "button";
      move.disabled = !preview.count;
      move.addEventListener("click", function () {
        move.disabled = true;
        send("organise_apply", {fingerprint: preview.fingerprint}, function (res) {
          if (res && res.error) {
            move.disabled = false;
            toast(res.error);
          }
        });
      });
      foot.appendChild(move);
      const cancel = el("button", "sp-btn sp-btn-quiet", t("Cancel", "Hủy"));
      cancel.type = "button";
      cancel.addEventListener("click", closeDrawer);
      foot.appendChild(cancel);
      box.appendChild(foot);
    });
  }

  // ---------------------------------------------------------------------------------------
  // Views, and Python's entry points
  // ---------------------------------------------------------------------------------------
  let view = "decks";
  let statuses = {};

  function showView(name) {
    view = name === "topics" ? "topics" : "decks";
    document.querySelectorAll(".sp-view").forEach(function (button) {
      const on = button.getAttribute("data-view") === view;
      button.classList.toggle("sp-view-on", on);
      button.setAttribute("aria-selected", on ? "true" : "false");
    });
    $("sp-decks").hidden = view !== "decks";
    $("sp-topics").hidden = view !== "topics";
    // The focus is asked for only while the topics view is on screen.
    if (view === "topics" && focusKey && $("sp-focus")) selectTopic(focusKey);
  }

  document.querySelectorAll(".sp-view").forEach(function (button) {
    button.addEventListener("click", () => showView(button.getAttribute("data-view")));
  });
  $("sp-recheck").addEventListener("click", function () {
    $("sp-recheck").disabled = true;
    send("refresh", {recheck: true}, function (res) {
      setTimeout(() => { $("sp-recheck").disabled = false; }, 800);
      if (res && res.state && res.state !== "loading") update(res);
    });
  });
  $("sp-organise").addEventListener("click", openOrganise);

  /** Pulse every topic whose status changed since the last map (not on the first one). */
  function pulseChanged(topics) {
    const next = {};
    topics.forEach((node) => { next[node.key] = node.status; });
    const first = !Object.keys(statuses).length;
    const changed = first ? [] : Object.keys(next).filter((key) => statuses[key] && statuses[key] !== next[key]);
    statuses = next;
    changed.forEach(function (key) {
      document.querySelectorAll('[data-topic="' + key.replace(/"/g, "") + '"]').forEach(function (node) {
        node.classList.add("sp-pulse");
        setTimeout(() => node.classList.remove("sp-pulse"), 700);
      });
    });
  }

  function update(payload) {
    if (!payload || !payload.state) return;
    renderState(payload);
    if (payload.state !== "live") return;
    stages = payload.stages === 2 ? 2 : 3;
    renderStrip(payload);
    renderHero(payload.next, payload.opened);
    renderDecks(payload.tracks || []);
    renderTopics(payload.topics || [], payload.next);
    showView(view);
    pulseChanged(payload.topics || []);
  }

  /**
   * Show the topics view on `key` (another view's link: a Conversation View chip). Its groups
   * open, so its row is on screen; asked before the map arrives, it waits for it.
   * @param {string} key A topic key (`serving::rag::chunking`).
   */
  function focusTopic(key) {
    if (typeof key !== "string" || !key) return;
    focusKey = key;
    const parts = key.split("::");
    for (let cut = 1; cut < parts.length; cut++) delete shut[parts.slice(0, cut).join("::")];
    document.querySelectorAll(".sp-node").forEach(function (item) {
      const row = item.querySelector(".sp-node-row");
      const own = row ? row.getAttribute("data-topic") || "" : "";
      if (key.indexOf(own + "::") === 0) item.classList.remove("sp-shut");
    });
    showView("topics");
    const row = document.querySelector('.sp-node-row[data-topic="' + key.replace(/"/g, "") + '"]');
    if (row && row.scrollIntoView) row.scrollIntoView({block: "center"});
  }

  window.studyPath = {
    update: update,
    focusTopic: focusTopic,
    organised: showOrganise,
    moved: function (result) {
      if (result && result.error) {
        toast(result.error);
        openOrganise();
        return;
      }
      closeDrawer();
      toast(t(
        "Cards moved. Undo in Anki's Edit menu takes it back.",
        "Đã chuyển thẻ. Undo trong menu Edit của Anki sẽ hoàn tác."));
    },
  };
  // The settings window keeps the view across a language switch, which draws the page anew.
  window.omniaPlace = () => ({view: view});
  window.omniaRestorePlace = (place) => { if (place && place.view) showView(place.view); };

  send("refresh", {}, function (res) { if (res) update(res); });
})();
