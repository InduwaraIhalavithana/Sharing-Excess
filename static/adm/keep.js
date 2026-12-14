// The admin panel reloads for a language or theme change (another address, or a form post). Keep what was typed but
// not saved yet. The site does the same in static/js/app.js, which the panel doesn't load.
(function () {
  "use strict";
  const KEY = "se-adm-keep";
  const SKIP = ["password", "file", "hidden", "submit", "button"];
  // The same page in any language: /en/admin/x and /si/admin/x.
  const page = location.pathname.replace(/^\/(en|si|ta)(?=\/)/, "") + location.search;

  function fields() {
    return [...document.querySelectorAll("#main form input, #main form select, #main form textarea")]
      .filter((el) => el.name && !SKIP.includes(el.type) && !el.closest(".adm-tools"));
  }

  // Only what the person changed, so text the server translates is never overwritten.
  function changed(el) {
    if (el.type === "checkbox" || el.type === "radio") return el.checked !== el.defaultChecked;
    if (el.options) return [...el.options].some((o) => o.selected !== o.defaultSelected);
    return el.value !== el.defaultValue;
  }

  function remember() {
    const values = fields().map((el, i) => (changed(el) ? {
      i, name: el.name, checked: el.checked,
      value: el.multiple ? [...el.selectedOptions].map((o) => o.value) : el.value,
    } : null)).filter(Boolean);
    try {
      sessionStorage.setItem(KEY, JSON.stringify({ page, y: window.scrollY, values }));
    } catch (e) { /* storage blocked: the switch still works */ }
  }

  function restore() {
    let saved = null;
    try { saved = JSON.parse(sessionStorage.getItem(KEY) || "null"); sessionStorage.removeItem(KEY); } catch (e) { return; }
    if (!saved || saved.page !== page) return;
    const all = fields();
    for (const { i, name, checked, value } of saved.values) {
      const el = all[i];
      if (!el || el.name !== name) continue;
      if (el.type === "checkbox" || el.type === "radio") el.checked = checked;
      else if (el.multiple) [...el.options].forEach((o) => { o.selected = value.includes(o.value); });
      else el.value = value;
      el.dispatchEvent(new Event("change", { bubbles: true }));
    }
    window.scrollTo({ top: saved.y, behavior: "instant" });
  }

  document.addEventListener("click", (e) => { if (e.target.closest(".adm-seg a")) remember(); });
  document.addEventListener("submit", (e) => { if (e.target.closest(".adm-theme")) remember(); });
  window.addEventListener("load", restore);
})();
