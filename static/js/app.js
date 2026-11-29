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


  // ---------- Phase 3: public pages ----------
  const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  let timeUnits = { dh: "{d}d {h}h", hm: "{h}h {m}m", ms: "{m}m {s}s", expired: "Expired" };
  try { timeUnits = JSON.parse(document.getElementById("time-units").textContent); } catch (e) { /* English fallback */ }

  // After HTMX changes the address (filters), the language links must carry the new query string too.
  function syncLanguageLinks() {
    const rest = location.pathname.replace(/^\/(en|si|ta)(?=\/|$)/, "");
    document.querySelectorAll("[data-lang-link]").forEach((a) => {
      a.href = "/" + a.hreflang + (rest || "/") + location.search;
    });
    document.querySelectorAll("form[action$='/set-theme/'] input[name=next]").forEach((input) => {
      input.value = location.pathname + location.search;
    });
  }

  // Freshness bands and countdowns. Food leaves the feed the moment it expires; no countdown sits at 00:00.
  function fill(template, values) {
    return template.replace(/\{(\w)\}/g, (_, k) => values[k]);
  }
  function remaining(ms) {
    if (ms <= 0) return timeUnits.expired;
    const s = Math.floor(ms / 1000), m = Math.floor(s / 60), h = Math.floor(m / 60), d = Math.floor(h / 24);
    if (d >= 1) return fill(timeUnits.dh, { d, h: h % 24 });
    if (h >= 1) return fill(timeUnits.hm, { h, m: String(m % 60).padStart(2, "0") });
    return fill(timeUnits.ms, { m, s: String(s % 60).padStart(2, "0") });
  }
  function tick() {
    const now = Date.now();
    document.querySelectorAll("[data-expires-at]").forEach((el) => {
      const end = Date.parse(el.dataset.expiresAt);
      if (Number.isNaN(end)) return;
      const left = end - now;
      const total = Number(el.dataset.window || 1440) * 60000;
      const state = left <= 0 ? "expired" : left < 3600000 ? "urgent" : left < 3 * 3600000 ? "soon" : "fresh";
      el.querySelectorAll(".fresh").forEach((band) => {
        band.style.setProperty("--life", Math.max(0, Math.min(1, left / total)).toFixed(4));
        band.dataset.state = state;
      });
      el.querySelectorAll(".countdown").forEach((cd) => {
        const text = remaining(left);
        if (cd.textContent !== text) cd.textContent = text;
        cd.dataset.state = state;
      });
      if (state === "expired" && !el.hasAttribute("data-expired")) {
        el.setAttribute("data-expired", "");
        if (el.hasAttribute("data-leaves-feed")) {
          el.setAttribute("data-gone", "");
          setTimeout(() => el.remove(), reduceMotion ? 0 : 650);
        } else {
          el.querySelectorAll("[data-request-form] button[type=submit]").forEach((b) => { b.disabled = true; });
        }
      }
    });
  }

  // Home map: tint each district by the food available there now; a district links to its food.
  function tintHomeMap() {
    const map = document.querySelector("[data-food-by-district]");
    if (!map) return;
    let counts = {};
    try { counts = JSON.parse(map.dataset.foodByDistrict); } catch (e) { return; }
    const max = Math.max(1, ...Object.values(counts));
    const label = map.dataset.labelListings || "";
    const findUrl = document.querySelector(".nav a[href*='/food/']");
    map.querySelectorAll(".district").forEach((path) => {
      const n = counts[path.dataset.district] || 0;
      path.style.setProperty("--food", String(n ? Math.round(18 + (n / max) * 82) : 0));
      const title = path.querySelector("title");
      if (title) title.textContent = title.textContent.split(" · ")[0] + " · " + n + " " + label;
      if (map.dataset.here === path.dataset.district) path.classList.add("is-here");
      if (findUrl) {
        path.setAttribute("tabindex", "0");
        path.setAttribute("role", "link");
        const go = () => { location.href = findUrl.getAttribute("href") + "?near=" + encodeURIComponent(path.dataset.district); };
        path.addEventListener("click", go);
        path.addEventListener("keydown", (e) => { if (e.key === "Enter") go(); });
      }
    });
  }

  // Numbers count up once when they come into view.
  function countUp() {
    if (reduceMotion || !("IntersectionObserver" in window)) return;
    const seen = new IntersectionObserver((entries) => {
      entries.forEach((entry) => {
        if (!entry.isIntersecting) return;
        seen.unobserve(entry.target);
        const el = entry.target, target = Number(el.dataset.countUp);
        if (!target) return;
        const start = performance.now(), length = 900;
        const step = (t) => {
          const p = Math.min(1, (t - start) / length);
          el.textContent = Math.round(target * (1 - Math.pow(1 - p, 3))).toLocaleString();
          if (p < 1) requestAnimationFrame(step);
        };
        requestAnimationFrame(step);
      });
    });
    document.querySelectorAll("[data-count-up]").forEach((el) => seen.observe(el));
  }

  // Find food: "Use my location" fills two hidden fields; the location is never stored.
  function bindGeolocation(root) {
    const button = root.querySelector("[data-geo-button]");
    if (!button || !("geolocation" in navigator)) return;
    button.hidden = false;
    if (button.dataset.bound) return;
    button.dataset.bound = "1";
    const form = button.closest("form");
    const status = form.querySelector("[data-geo-status]");
    button.addEventListener("click", () => {
      if (button.getAttribute("aria-pressed") === "true") {
        form.querySelector("[data-geo-lat]").value = "";
        form.querySelector("[data-geo-lng]").value = "";
        form.querySelector("select[name=radius]").value = "";
        form.requestSubmit();
        return;
      }
      button.disabled = true;
      if (status) status.textContent = button.dataset.labelBusy;
      navigator.geolocation.getCurrentPosition(
        (pos) => {
          form.querySelector("[data-geo-lat]").value = pos.coords.latitude.toFixed(3);
          form.querySelector("[data-geo-lng]").value = pos.coords.longitude.toFixed(3);
          form.querySelector("select[name=near]").value = "";
          location.href = form.action + "?" + new URLSearchParams(new FormData(form)).toString();
        },
        () => { button.disabled = false; if (status) status.textContent = button.dataset.labelFailed; },
        { enableHighAccuracy: false, timeout: 10000, maximumAge: 600000 }
      );
    });
  }

  // Find food: the map view (Leaflet + OpenStreetMap tiles). Points are the ~1 km public points.
  function drawFoodMap(root) {
    const box = root.querySelector("[data-food-map]");
    const data = root.querySelector("#map-points");
    if (!box || !data || box.dataset.drawn || !window.L) return;
    box.dataset.drawn = "1";
    const list = root.querySelector("[data-list]");
    if (list) list.hidden = true;
    const points = JSON.parse(data.textContent);
    const map = window.L.map(box, { scrollWheelZoom: false }).setView([7.87, 80.7], 7);
    map.attributionControl.setPrefix('<a href="https://leafletjs.com">Leaflet</a>');
    window.L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
      maxZoom: 18,
      attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>',
    }).addTo(map);
    const leaf = getComputedStyle(document.documentElement).getPropertyValue("--leaf").trim() || "#157A55";
    const chilli = getComputedStyle(document.documentElement).getPropertyValue("--chilli").trim() || "#C2362B";
    const bounds = [];
    points.forEach((p) => {
      const soon = Date.parse(p.expires) - Date.now() < 3600000;
      const marker = window.L.circleMarker([p.lat, p.lng], {
        radius: 9, weight: 2, color: "#fff", fillColor: soon ? chilli : leaf, fillOpacity: 0.9,
      }).addTo(map);
      const link = document.createElement("a");
      link.href = p.url;
      link.textContent = p.title;
      const wrap = document.createElement("div");
      wrap.append(link, document.createElement("br"), p.left + " " + (box.dataset.labelLeft || ""));
      marker.bindPopup(wrap);
      bounds.push([p.lat, p.lng]);
    });
    if (bounds.length) map.fitBounds(bounds, { padding: [30, 30], maxZoom: 13 });
  }

  // A filter form sends every field; leave out the empty ones so the address stays short and readable.
  function dropEmptyFilters(event) {
    const params = event.detail.parameters;
    if (event.detail.verb !== "get" || !params) return;
    const entries = params instanceof FormData ? [...params.keys()] : Object.keys(params);
    for (const key of new Set(entries)) {
      const values = params instanceof FormData ? params.getAll(key) : [].concat(params[key]);
      if (values.every((v) => v === "" || v === null)) {
        if (params instanceof FormData) params.delete(key); else delete params[key];
      }
    }
  }

  // Grids marked data-full-rows show only complete rows, so wide screens never end on a half-empty row.
  function trimToFullRows() {
    document.querySelectorAll("[data-full-rows]").forEach((grid) => {
      const items = [...grid.children];
      items.forEach((el) => { el.hidden = false; });
      const columns = getComputedStyle(grid).gridTemplateColumns.split(" ").filter(Boolean).length || 1;
      const keep = Math.max(columns, Math.floor(items.length / columns) * columns);
      items.forEach((el, i) => { el.hidden = i >= keep; });
    });
  }

  function enhance(root) {
    bindGeolocation(root);
    drawFoodMap(root);
    tick();
  }

  document.addEventListener("DOMContentLoaded", () => {
    document.querySelectorAll("[data-lang-link]").forEach((a) => a.addEventListener("click", () => rememberBeforeLanguageSwitch(a)));
    document.querySelectorAll("form[action$='/set-theme/']").forEach(bindThemeForm);
    bindMenus();
    bindSignupRole();
    restoreAfterLanguageSwitch();
    dismissToasts();
    document.documentElement.classList.add("js");
    tintHomeMap();
    countUp();
    enhance(document);
    setInterval(tick, 1000);
    document.body.addEventListener("htmx:afterSettle", (e) => enhance(e.target));
    document.body.addEventListener("htmx:pushedIntoHistory", syncLanguageLinks);
    document.body.addEventListener("htmx:configRequest", dropEmptyFilters);
    trimToFullRows();
    let resizeTimer = 0;
    window.addEventListener("resize", () => { clearTimeout(resizeTimer); resizeTimer = setTimeout(trimToFullRows, 150); });
    window.addEventListener("popstate", syncLanguageLinks);
  });
})();
