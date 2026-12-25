  /**
   * AI settings page — trying the Text-in-pictures row's model (after 05-installed-models,
   * which draws the row). Under the row, once a model of the kind is installed: the language
   * and "Try it on a picture…"; Python picks the file, and what the model read is shown there.
   */

  /**
   * The row's test area, made once; hidden until a model of the kind is installed.
   * @param {!HTMLElement} el The card element.
   * @param {!HTMLElement} select The row's select.
   * @param {boolean} shown Whether a model of the kind is installed in the row's mode.
   */
  function pictureTest(el, select, shown) {
    if (select.dataset.kind !== "ocr") {
      return;
    }
    if (!select._try) {
      select._try = pictureTestArea(el, select);
      select.parentNode.parentNode.appendChild(select._try);
    }
    select._try.hidden = !shown;
  }

  /**
   * @param {!HTMLElement} el The card element.
   * @param {!HTMLElement} select The row's select.
   * @return {!HTMLElement} The language, the button and the result.
   */
  function pictureTestArea(el, select) {
    const box = document.createElement("div");
    box.className = "sn-key-picture";
    const bar = document.createElement("div");
    bar.className = "sn-key-picture-bar";
    const language = document.createElement("select");
    language.className = "sn-select sn-key-picture-language";
    language.setAttribute("aria-label", t("Language of the text", "Ngôn ngữ của chữ"));
    [["en", t("English", "Tiếng Anh")], ["vi", t("Vietnamese (Mac only)", "Tiếng Việt (chỉ máy Mac)")]]
      .forEach(function (entry) {
        const option = document.createElement("option");
        option.value = entry[0];
        option.textContent = entry[1];
        language.appendChild(option);
      });
    const button = document.createElement("button");
    button.type = "button";
    button.className = "sn-btn sn-key-picture-try";
    button.textContent = t("Try it on a picture…", "Thử với một ảnh…");
    const result = document.createElement("div");
    result.className = "sn-key-picture-result";
    result.hidden = true;
    button.addEventListener("click", function () {
      const data = endpointAccess(el);
      data.provider = el.dataset.provider;
      data.model = select._current || "";
      data.mode = select._mode || "";
      data.language = language.value;
      send("picture_text", data, function (res) {
        if (res && res.ok) {
          button.disabled = true;
          pictureResult(result, t("Reading…", "Đang đọc…"), false);
        } else if (res && res.error) {
          pictureResult(result, res.error, true);
        }
      });
    });
    bar.appendChild(language);
    bar.appendChild(button);
    box.appendChild(bar);
    box.appendChild(result);
    return box;
  }

  /**
   * @param {!HTMLElement} result The result line.
   * @param {string} text Plain text.
   * @param {boolean} isErr Whether it is an error.
   */
  function pictureResult(result, text, isErr) {
    result.hidden = false;
    result.classList.toggle("sn-err", isErr);
    result.textContent = text;
  }

  /**
   * Receive what the model read on the picture.
   * @param {string} provider The card's provider id.
   * @param {!Object} res {name, text} | {error}.
   */
  window.__snPictureText = function (provider, res) {
    const el = endpointCard(provider);
    const box = el && el.querySelector(".sn-key-picture");
    if (!box) {
      return;  // the page left Keys, or the card is drawn anew
    }
    box.querySelector(".sn-key-picture-try").disabled = false;
    const text = String(res.text || "").trim();
    pictureResult(box.querySelector(".sn-key-picture-result"), res.error || (text
      ? t("{name}:\n{text}", "{name}:\n{text}", {name: res.name, text: text})
      : t("{name}: no text was found.", "{name}: không thấy chữ nào.", {name: res.name})), !!res.error);
  };

