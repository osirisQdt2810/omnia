/**
 * @fileoverview The deck picker: a deck setting chosen from the collection's own decks, never
 * typed as free text. A typed deck name that does not match fails silently (the feature writes
 * to a deck nobody looks at), so the picker offers the names the collection has, and a last
 * entry, **Add deck…**, that asks for a new name in a small form under the button and hands it
 * to the page to create (`onCreate`). A stored name the collection does not have is kept and
 * said under the control, rather than swapped for the first deck on the list.
 *
 * Two kinds: a full deck name (`Parent::Child`), or, with `leaf`, a sub-deck's own name (`1
 * Learn`: the name every section has a sub-deck of, as Study Path's stage decks are), which may
 * not hold `::`. A leaf name has no one parent to be made in, so **Add deck…** only keeps it:
 * the feature makes it where it needs it.
 *
 * Drawn with the choice menu (`choice-menu.js`, after `popup-layer.js`): Omnia's tokens in both
 * themes. ES5; worded with the page's `t()` (gui/shell/kit/web/i18n.js).
 */

/** The key of the Add deck… entry: never a deck name (a deck name holds no control char). */
var OMNIA_DECK_ADD = "\u0001add";  // i18n: keep (a key, never shown)

/**
 * Build a deck picker.
 * @param {!Object} options {value, decks (names, sorted), leaf, blankLabel (what no deck
 *     means, offered first; "" offers none), label (its accessible name), onChange(name), onCreate(name, done(error, created)) (absent: a new name is kept as
 *     typed)}.
 * @return {{element: !Element, value: function(): string, decks: function(): !Array<string>}}
 */
function omniaDeckPicker(options) {
  var decks = (options.decks || []).slice();
  var value = String(options.value || "");
  var leaf = !!options.leaf;
  var blank = String(options.blankLabel || "");
  var root = document.createElement("div");
  root.className = "omnia-dp";
  var menu = new OmniaChoiceMenu(options.label || t("Deck", "Deck"), function (entry) {
    if (entry.key === OMNIA_DECK_ADD) {
      openForm();
    } else {
      choose(entry.key);
    }
  });
  var note = document.createElement("div");
  note.className = "omnia-dp-note";
  var form = document.createElement("div");
  form.className = "omnia-dp-form";
  form.hidden = true;
  var input = document.createElement("input");
  input.type = "text";
  input.className = "omnia-dp-input";
  input.setAttribute("aria-label", t("New deck name", "Tên deck mới"));
  input.placeholder = leaf
    ? t("A sub-deck's name, such as 1 Learn", "Tên một deck con, ví dụ 1 Learn")
    : t("Parent::Child makes it inside Parent", "Parent::Child tạo nó bên trong Parent");
  var add = document.createElement("button");
  add.type = "button";
  add.className = "omnia-dp-btn omnia-dp-confirm";
  add.textContent = t("Add", "Thêm");
  var cancel = document.createElement("button");
  cancel.type = "button";
  cancel.className = "omnia-dp-btn";
  cancel.textContent = t("Cancel", "Hủy");
  var error = document.createElement("div");
  error.className = "omnia-dp-error";
  error.setAttribute("role", "alert");
  error.hidden = true;
  form.appendChild(input);
  form.appendChild(add);
  form.appendChild(cancel);
  form.appendChild(error);
  root.appendChild(menu.element);
  root.appendChild(form);
  root.appendChild(note);

  /** The menu's entries: a stored name it lacks first, the decks, then Add deck…. */
  function draw() {
    var entries = blank ? [{key: "", label: blank}] : [];
    if (value && decks.indexOf(value) < 0) {
      entries.push({key: value, label: value});
    }
    decks.forEach(function (name) { entries.push({key: name, label: name}); });
    entries.push({key: OMNIA_DECK_ADD, label: t("Add deck…", "Thêm deck…")});
    menu.set(entries, value);
    if (!value && !blank) {
      menu.shown.textContent = t("Pick a deck", "Chọn một deck");
    }
    var absent = value !== "" && decks.indexOf(value) < 0;
    note.textContent = !absent ? "" : leaf
      ? t("No deck has this name yet: it is made where it is needed.",
          "Chưa có deck nào tên này: nó được tạo ở nơi cần đến.")
      : t("Not in this collection: kept as it is.",
          "Không có trong bộ sưu tập: được giữ nguyên.");
    note.hidden = !absent;
    root.setAttribute("data-state", absent ? "missing" : "");
  }

  function choose(name) {
    value = name;
    draw();
    if (options.onChange) { options.onChange(value); }
  }

  function say(text) {
    error.textContent = text || "";
    error.hidden = !text;
  }

  function openForm() {
    form.hidden = false;
    say("");
    input.value = "";
    if (input.focus) { input.focus(); }
  }

  function closeForm() {
    form.hidden = true;
    add.disabled = false;
    say("");
  }

  /** The typed name, checked: "" with the reason said when it cannot be a deck's. */
  function typedName() {
    var name = input.value.replace(/\s*::\s*/g, "::").trim();
    if (!name) {
      say(t("Type the deck's name.", "Hãy gõ tên deck."));
      return "";
    }
    if (leaf && name.indexOf("::") >= 0) {
      say(t("A sub-deck's own name, without ::.", "Chỉ tên riêng của deck con, không có ::."));
      return "";
    }
    if (/^::|::$/.test(name) || name.indexOf("::::") >= 0) {
      say(t("Every part of the name needs words.", "Mỗi phần của tên đều cần có chữ."));
      return "";
    }
    return name;
  }

  function keep(name) {
    if (decks.indexOf(name) < 0) {
      decks.push(name);
      decks.sort(function (a, b) { return a.toLowerCase() < b.toLowerCase() ? -1 : 1; });
    }
    closeForm();
    choose(name);
  }

  function submit() {
    var name = typedName();
    if (!name) { return; }
    if (decks.indexOf(name) >= 0 || !options.onCreate) {
      keep(name);
      return;
    }
    add.disabled = true;
    options.onCreate(name, function (problem, created) {
      add.disabled = false;
      if (problem) {
        say(problem);
        return;
      }
      keep(created || name);
    });
  }

  add.addEventListener("click", submit);
  cancel.addEventListener("click", closeForm);
  input.addEventListener("keydown", function (event) {
    if (event.key === "Enter") {
      event.preventDefault();
      submit();
    } else if (event.key === "Escape") {
      event.preventDefault();
      closeForm();
    }
  });
  draw();
  return {
    element: root,
    value: function () { return value; },
    decks: function () { return decks.slice(); },
  };
}
