/**
 * @fileoverview AI settings page — part 1 of 6 of the page IIFE.
 * This fragment OPENS the IIFE; load order matters (01-bridge, 02-account, 03-keys,
 * 04-runtimes, 05-features, 06-init are concatenated with "\n" by gui/ai_settings/html.py). It
 * declares the element handles, the baked catalog, and the bridge/select helpers used by the
 * later parts.
 *
 * The usage, keys and runtimes code was moved here from the Smart Notes page; the
 * `window.__sn*` hook names are kept because the Python controllers push through them.
 */

(function () {
  // The per-kind panes (Text / Image / Sound): default picker, usage table, playground.
  const acctKindEl = document.getElementById("sn-acct-kind");
  const acctDefaultEl = document.getElementById("sn-acct-default");
  // The global "Auto-detect voices" editor (sound subtab only): one row per language mapping
  // its detected language to a concrete provider·voice in [tts.auto_voices].
  const acctAutoVoicesEl = document.getElementById("sn-acct-autovoices");
  // The per-language voice map lives in its own modal (the section shows only a button).
  const autovoicesModal = document.getElementById("sn-autovoices-modal");
  const autovoicesListEl = document.getElementById("sn-autovoices-list");
  const autovoicesClose = document.getElementById("sn-autovoices-close");
  const autovoicesDone = document.getElementById("sn-autovoices-done");
  // The usage block and the playground, hidden on Speech recognition (it records no usage, and
  // a recording cannot be typed into a box).
  const acctUsageBoxEl = document.getElementById("sn-acct-usage-box");
  const acctTestEl = document.getElementById("sn-acct-test");
  const acctUsageEl = document.getElementById("sn-acct-usage");
  const acctCreditEl = document.getElementById("sn-acct-credit");
  const acctInput = document.getElementById("sn-acct-input");
  const acctRunBtn = document.getElementById("sn-acct-run");
  const acctMsgEl = document.getElementById("sn-acct-msg");
  const acctOutEl = document.getElementById("sn-acct-out");
  // Keys subtab: provider credential cards (masked key/secret fields, eye reveal, save,
  // file-browse, an honest quota story). Rendered by 03-keys from the account_keys op.
  const keysEl = document.getElementById("sn-keys");
  // Per feature subtab: each AI feature's own provider and model per kind (ADR-034), rendered
  // by 05-features.
  const featuresEl = document.getElementById("sn-features");
  const featureListEl = document.getElementById("sn-features-list");
  const featuresMsgEl = document.getElementById("sn-features-msg");
  // Native runtimes subtab: the installable local engines (ADR-005), rendered by 04-runtimes.
  const runtimesEl = document.getElementById("sn-runtimes");
  const nativeListEl = document.getElementById("sn-native-list");

  // Full-screen image lightbox: a generated image is never rendered inline (it can be huge and
  // overflow the window) — the result shows a line + a Preview button that opens this
  // borderless overlay over the whole UI.
  const lightbox = document.getElementById("sn-lightbox");
  const lightboxImg = document.getElementById("sn-lightbox-img");
  // Set here rather than in the template: the static-text pass has no `alt` twin.
  lightboxImg.alt = t("Generated image preview", "Xem trước ảnh đã tạo");

  // Provider / model / voice catalog baked into the page (see core/providers/views/catalog.py),
  // with the speech-to-text engines and local sizes under `stt` (gui/ai_settings/catalog_inputs.py).
  const CATALOG = window.__SN_CATALOG || {};

  /**
   * Post an Omnia envelope to Python via the WebDialog bridge.
   *
   * Waits for the bridge: Anki defines `pycmd` only once its QWebChannel connects, which is
   * AFTER this inline script first runs — and this window opens straight onto a tab that loads
   * its data. A send made before then is retried shortly instead of throwing, for a bounded
   * time (the bridge either connects within moments or this page is not inside Anki at all).
   * @param {string} op The op name.
   * @param {!Object} data The op payload.
   * @param {?function(*)} cb Callback resolved with the handler's return value.
   * @param {number=} tries How many times this send has already waited.
   */
  function send(op, data, cb, tries) {
    if (typeof pycmd !== "function") {
      if ((tries || 0) < 200) {
        setTimeout(function () {
          send(op, data, cb, (tries || 0) + 1);
        }, 50);
      } else {
        // Said rather than dropped silently: a control that does nothing with no trace is the
        // hardest report there is to diagnose.
        console.warn("ai_settings: the Anki bridge never connected; dropped op " + op);
      }
      return;
    }
    pycmd("omnia:" + JSON.stringify({plugin: "ai_settings", op: op, data: data}), cb);
  }

  // ponytail: opt / esc / fillCellSelect / the catalog readers / the lightbox below are COPIES
  // of the Smart Notes page's helpers (01-bridge, 02-catalog, 03-render, 04-modal, 05-handlers)
  // -- when a third page needs them, extract one shared JS fragment both builders concatenate.

  /**
   * Build an <option> element.
   * @param {string} value The option value.
   * @param {string} label The option label.
   * @param {boolean} selected Whether the option starts selected.
   * @return {!HTMLOptionElement}
   */
  function opt(value, label, selected) {
    const o = document.createElement("option");
    o.value = value;
    o.textContent = label;
    if (selected) {
      o.selected = true;
    }
    return o;
  }

  /**
   * HTML-escape a string for safe table insertion.
   * @param {*} value The value to escape.
   * @return {string}
   */
  function esc(value) {
    const div = document.createElement("div");
    div.textContent = value == null ? "" : String(value);
    return div.innerHTML;
  }

  /**
   * Fill a <select> into a cell from a list, preserving a saved value not in the list.
   * @param {!HTMLElement} td The cell to (re)fill.
   * @param {string} cls The select's class.
   * @param {!Array<!Object>} options Entries of {value, label}.
   * @param {string} saved The currently-saved value.
   * @param {function(string)} onChange Called with the new value on change.
   */
  function fillCellSelect(td, cls, options, saved, onChange) {
    const sel = document.createElement("select");
    sel.className = cls;
    let matched = false;
    options.forEach(function (o) {
      sel.appendChild(opt(o.value, o.label, o.value === saved));
      matched = matched || o.value === saved;
    });
    if (!matched && saved) {
      sel.appendChild(opt(saved, t("{value} (saved)", "{value} (đã lưu)", {value: saved}), true));
    }
    sel.addEventListener("change", function () {
      onChange(sel.value);
    });
    td.innerHTML = "";
    td.appendChild(sel);
  }

  /**
   * Whether a generation kind speaks audio (uses the TTS provider + Voice picker).
   * @param {string} kind text | image | tts
   * @return {boolean}
   */
  function isTts(kind) {
    return kind === "tts";
  }

  /**
   * Replace the LLM half of the catalog — the provider list and the model ids per provider.
   *
   * The catalog is baked once, when the dialog opens, and the user can add and remove their
   * own endpoints while it is open. Whatever changed them sends the rebuilt half back.
   * @param {?Object} half {llm_providers, text_models, image_models}
   */
  function applyLlmCatalog(half) {
    if (!half) {
      return;
    }
    const keys = ["llm_providers", "image_providers", "text_models", "image_models"];
    keys.forEach(function (key) {
      if (half[key]) {
        CATALOG[key] = half[key];
      }
    });
  }

  /**
   * The provider names offered for a kind: TTS providers for sound, LLM providers otherwise.
   * @param {string} kind text | image | tts
   * @return {!Array<string>}
   */
  function providerNames(kind) {
    // image uses its own list (only providers that actually generate images — no openrouter,
    // which has no /images/generations endpoint); tts uses tts_providers; text uses llm.
    const names =
      kind === "image"
        ? CATALOG.image_providers
        : isTts(kind)
          ? CATALOG.tts_providers
          : CATALOG.llm_providers;
    return (names || []).slice();
  }

  /**
   * The curated model ids for a (kind, provider): image models for image, text models else.
   * @param {string} kind text | image | tts
   * @param {string} provider The selected provider.
   * @return {!Array<string>}
   */
  function modelValues(kind, provider) {
    const map = kind === "image" ? CATALOG.image_models : CATALOG.text_models;
    return map && map[provider] ? map[provider].slice() : [];
  }

  /**
   * The curated voices for a TTS provider.
   * @param {string} provider The selected TTS provider.
   * @return {!Array<!Object>} Entries of {voice, label, language, gender, model}.
   */
  function voiceEntries(provider) {
    return CATALOG.voices && CATALOG.voices[provider] ? CATALOG.voices[provider] : [];
  }

  // --- image lightbox --------------------------------------------------------------
  // Generated images are shown as a line + a "Preview" button (never inlined — a full-res
  // picture overflows the dialog and breaks the layout). The button opens this borderless
  // overlay across the whole window; click anywhere or press Esc to close.
  /**
   * Open the full-screen image lightbox for a data URI.
   * @param {string} src The image data URI.
   */
  function openLightbox(src) {
    if (!src) {
      return;
    }
    lightboxImg.src = src;
    lightbox.hidden = false;
  }

  function closeLightbox() {
    lightbox.hidden = true;
    lightboxImg.src = "";
  }

  lightbox.addEventListener("click", closeLightbox);
  document.addEventListener("keydown", function (e) {
    if (e.key === "Escape" && !lightbox.hidden) {
      closeLightbox();
    }
  });

  /**
   * Build an image-result block: a "🖼️ <message>" line + a Preview button that opens the
   * lightbox. Used by the test playground (Smart Notes' Preview keeps the original), so a
   * generated image never overflows the window.
   * @param {!Object} payload {image: dataURI, message}.
   * @return {!HTMLElement}
   */
  function imageResultNode(payload) {
    const wrap = document.createElement("div");
    wrap.className = "sn-img-result";
    const line = document.createElement("div");
    line.textContent = "🖼️ " + (payload.message || t("Image generated.", "Đã tạo ảnh."));
    wrap.appendChild(line);
    if (payload.image) {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "sn-btn sn-img-preview";
      btn.textContent = t("🔍 Preview image", "🔍 Xem ảnh");
      btn.addEventListener("click", function () {
        openLightbox(payload.image);
      });
      wrap.appendChild(btn);
    }
    return wrap;
  }
