// Sharing Excess site script. Loaded with `defer`; no inline scripts anywhere (strict CSP).
// Everything here improves pages that already work without JavaScript.
(function () {
  "use strict";
  const KEEP_KEY = "se-keep";

  // Pages are the same address with another language prefix: /en/x, /si/x, /ta/x.
  function pageKey(pathname, search) {
    return pathname.replace(/^\/(en|si|ta)(?=\/|$)/, "") + "|" + search;
  }

  // ---------- Language switch keeps scroll, #section and half-typed form text ----------
  function rememberBeforeLanguageSwitch(link) {
    const target = new URL(link.href, location.href);
    const forms = [...document.querySelectorAll("form[data-keep-form]")].map((form) => {
      const values = {};
      for (const el of form.elements) {
        if (!el.name || el.type === "password" || el.type === "file" || el.type === "hidden" || el.name === "csrfmiddlewaretoken") continue;
        if ((el.type === "radio" || el.type === "checkbox") && !el.checked) continue;
        values[el.name] = el.value;
      }
      return values;
    });
    try {
      sessionStorage.setItem(KEEP_KEY, JSON.stringify({ key: pageKey(target.pathname, target.search), y: window.scrollY, forms }));
    } catch (e) { /* storage blocked: the switch still works */ }
    if (location.hash) link.href = target.pathname + target.search + location.hash;
  }

  function restoreAfterLanguageSwitch() {
    let saved = null;
    try { saved = JSON.parse(sessionStorage.getItem(KEEP_KEY) || "null"); sessionStorage.removeItem(KEEP_KEY); } catch (e) { return; }
    if (!saved || saved.key !== pageKey(location.pathname, location.search)) return;
    document.querySelectorAll("form[data-keep-form]").forEach((form, i) => {
      const values = saved.forms[i] || {};
      for (const [name, value] of Object.entries(values)) {
        const fields = form.elements.namedItem(name);
        if (!fields) continue;
        const list = fields instanceof RadioNodeList ? [...fields] : [fields];
        for (const el of list) {
          if (el.type === "radio" || el.type === "checkbox") el.checked = el.value === value;
          else if (!el.value) el.value = value;
        }
      }
      form.dispatchEvent(new Event("change", { bubbles: true }));
    });
    if (!location.hash) window.scrollTo({ top: saved.y, behavior: "instant" });
  }

  // ---------- Theme: switch at once, remember on the server (cookie) ----------
  function bindThemeForm(form) {
    form.addEventListener("submit", (event) => {
      const theme = event.submitter && event.submitter.value;
      if (!theme) return;
      event.preventDefault();
      const root = document.documentElement;
      if (theme === "system") delete root.dataset.theme; else root.dataset.theme = theme;
      form.querySelectorAll("button[name=theme]").forEach((b) => b.setAttribute("aria-pressed", String(b.value === theme)));
      const body = new FormData(form);
      body.set("theme", theme);
      fetch(form.action, { method: "POST", body, headers: { "HX-Request": "true" }, credentials: "same-origin" });
    });
  }

  // ---------- Menus close on outside click and Escape ----------
  function bindMenus() {
    document.addEventListener("click", (e) => {
      document.querySelectorAll("details[data-menu][open]").forEach((d) => { if (!d.contains(e.target)) d.open = false; });
    });
    document.addEventListener("keydown", (e) => {
      if (e.key !== "Escape") return;
      document.querySelectorAll("details[data-menu][open]").forEach((d) => { d.open = false; d.querySelector("summary").focus(); });
    });
  }

  // ---------- Sign-up: the organisation name only matters for NGOs ----------
  function bindSignupRole() {
    const org = document.getElementById("id_org_name_group");
    const radios = document.querySelectorAll("input[name=role]");
    if (!org || !radios.length) return;
    const update = () => {
      const role = [...radios].find((r) => r.checked);
      org.hidden = !(role && role.value === "ngo");
    };
    radios.forEach((r) => r.addEventListener("change", update));
    document.addEventListener("change", update);
    update();
  }

  // ---------- Messages fade out ----------
  function dismissToasts() {
    document.querySelectorAll(".messages .toast").forEach((t, i) => {
      setTimeout(() => t.remove(), 6000 + i * 800);
    });
  }

  document.addEventListener("DOMContentLoaded", () => {
    document.querySelectorAll("[data-lang-link]").forEach((a) => a.addEventListener("click", () => rememberBeforeLanguageSwitch(a)));
    document.querySelectorAll("form[action$='/set-theme/']").forEach(bindThemeForm);
    bindMenus();
    bindSignupRole();
    restoreAfterLanguageSwitch();
    dismissToasts();
  });
})();
