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
      const open = !!document.querySelector("[data-filters-toggle][aria-expanded='true']");
      sessionStorage.setItem(KEEP_KEY, JSON.stringify({ key: pageKey(target.pathname, target.search), y: window.scrollY, forms, open }));
    } catch (e) { /* storage blocked: the switch still works */ }
    if (location.hash) link.href = target.pathname + target.search + location.hash;
  }

  function restoreAfterLanguageSwitch() {
    let saved = null;
    try { saved = JSON.parse(sessionStorage.getItem(KEEP_KEY) || "null"); sessionStorage.removeItem(KEEP_KEY); } catch (e) { return; }
    if (!saved || saved.key !== pageKey(location.pathname, location.search)) return;
    if (saved.open) document.querySelectorAll("[data-filters-toggle]").forEach((b) => b.setAttribute("aria-expanded", "true"));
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

  // ---------- Small screens: the find-food filters fold behind one button that says how many are set ----------
  function bindFilters() {
    document.querySelectorAll("[data-filters-toggle]").forEach((button) => {
      const form = button.closest("form");
      const count = () => {
        const set = [...form.querySelectorAll(".filters__more :is(input:checked, select, [data-geo-lat])")].filter((el) => el.value);
        button.querySelector("[data-filters-count]").textContent = set.length ? "(" + set.length + ")" : "";
      };
      button.addEventListener("click", () => button.setAttribute("aria-expanded", String(button.getAttribute("aria-expanded") !== "true")));
      form.addEventListener("change", count);
      count();
    });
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
      fetch(form.action, { method: "POST", body, headers: { "HX-Request": "true" }, credentials: "same-origin" })
        .catch(() => {}); // the theme already changed on screen; saving it is best effort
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
    const svg = map.querySelector("svg");
    if (findUrl && svg) {
      // The districts become links, so the map is no longer decoration: expose it as a labelled group.
      svg.removeAttribute("aria-hidden");
      svg.setAttribute("role", "group");
      svg.setAttribute("aria-label", map.dataset.labelMap || "");
    }
    map.querySelectorAll(".district").forEach((path) => {
      const n = counts[path.dataset.district] || 0;
      path.style.setProperty("--food", String(n ? Math.round(18 + (n / max) * 82) : 0));
      const title = path.querySelector("title");
      if (title) title.textContent = title.textContent.split(" · ")[0] + " · " + n + " " + label;
      if (map.dataset.here === path.dataset.district) path.classList.add("is-here");
      if (n) addPin(svg, path, n);
      if (findUrl) {
        path.setAttribute("tabindex", "0");
        path.setAttribute("role", "link");
        const go = () => { location.href = findUrl.getAttribute("href") + "?near=" + encodeURIComponent(path.dataset.district); };
        path.addEventListener("click", go);
        path.addEventListener("keydown", (e) => { if (e.key === "Enter") go(); });
      }
    });
  }

  // A pin with the number of things on offer, in the middle of the district.
  function addPin(svg, path, n) {
    const NS = "http://www.w3.org/2000/svg";
    const box = path.getBBox();
    const g = document.createElementNS(NS, "g");
    g.setAttribute("class", "pin");
    g.setAttribute("aria-hidden", "true");
    const r = String(Math.min(20, 10 + n));
    for (const cls of ["halo", ""]) {
      const c = document.createElementNS(NS, "circle");
      c.setAttribute("cx", String(box.x + box.width / 2));
      c.setAttribute("cy", String(box.y + box.height / 2));
      c.setAttribute("r", r);
      if (cls) c.setAttribute("class", cls);
      g.appendChild(c);
    }
    const t = document.createElementNS(NS, "text");
    t.setAttribute("x", String(box.x + box.width / 2));
    t.setAttribute("y", String(box.y + box.height / 2));
    t.textContent = String(n);
    g.appendChild(t);
    svg.appendChild(g);
  }

  // Sections slide in as they scroll into view; children of [data-stagger] follow one after another.
  function reveal(root) {
    root.querySelectorAll("[data-stagger]").forEach((group) => [...group.children].forEach((child, i) => {
      if (!child.hasAttribute("data-reveal")) child.setAttribute("data-reveal", "");
      child.style.setProperty("--d", `${Math.min(i, 8) * 70}ms`);
    }));
    const items = root.querySelectorAll("[data-reveal]:not(.is-in)");
    if (reduceMotion || !("IntersectionObserver" in window)) { items.forEach((el) => el.classList.add("is-in")); return; }
    const seen = new IntersectionObserver((entries) => entries.forEach((entry) => {
      if (!entry.isIntersecting) return;
      entry.target.classList.add("is-in");
      seen.unobserve(entry.target);
    }), { threshold: 0.12, rootMargin: "0px 0px -30px 0px" });
    items.forEach((el) => seen.observe(el));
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
      const failed = () => { button.disabled = false; if (status) status.textContent = button.dataset.labelFailed; };
      navigator.geolocation.getCurrentPosition(
        async (pos) => {
          if (button.dataset.consentUrl) {
            // Signed in: record that they chose this before the location is used.
            const saved = await fetch(button.dataset.consentUrl, {
              method: "POST", credentials: "same-origin", headers: { "X-CSRFToken": csrfToken() },
            }).catch(() => null);
            if (!saved || saved.status !== 204) { failed(); return; }
          }
          form.querySelector("[data-geo-lat]").value = pos.coords.latitude.toFixed(3);
          form.querySelector("[data-geo-lng]").value = pos.coords.longitude.toFixed(3);
          form.querySelector("select[name=near]").value = "";
          location.href = form.action + "?" + new URLSearchParams(new FormData(form)).toString();
        },
        failed,
        { enableHighAccuracy: false, timeout: 10000, maximumAge: 600000 }
      );
    });
  }

  // Leaflet (160 KB) is fetched only when a map is about to be drawn, not with every page.
  let leafletReady = null;
  function loadLeaflet(box) {
    if (window.L) return Promise.resolve();
    if (!leafletReady) {
      leafletReady = new Promise((resolve, reject) => {
        const css = document.createElement("link");
        css.rel = "stylesheet";
        css.href = box.dataset.leafletCss;
        document.head.append(css);
        const script = document.createElement("script");
        script.src = box.dataset.leafletJs;
        script.onload = resolve;
        script.onerror = () => { leafletReady = null; reject(new Error("map library did not load")); };
        document.head.append(script);
      });
    }
    return leafletReady;
  }

  // Low-data mode: maps and photos wait until the person asks for them.
  const lowData = () => document.documentElement.hasAttribute("data-low-data");
  function askBeforeMap(box, draw) {
    if (!lowData() || box.dataset.allowed) return false;
    if (box.querySelector("[data-load-map]")) return true;
    box.classList.add("map-defer");
    const button = document.createElement("button");
    button.type = "button";
    button.className = "btn btn--ghost btn--sm";
    button.dataset.loadMap = "1";
    button.textContent = box.dataset.labelLoadMap || "Load the map";
    button.addEventListener("click", () => {
      box.dataset.allowed = "1";
      box.classList.remove("map-defer");
      button.remove();
      draw();
    });
    box.append(button);
    return true;
  }
  function bindShowPhotos(root) {
    root.querySelectorAll("[data-show-photos]").forEach((button) => {
      if (button.dataset.bound) return;
      button.dataset.bound = "1";
      button.addEventListener("click", () => {
        button.closest(".gallery").querySelectorAll("img[data-src]").forEach((img) => {
          img.src = img.dataset.src;
          img.hidden = false;
        });
        button.remove();
      });
    });
  }

  // The service worker shows the offline page and delivers notifications.
  function registerServiceWorker() {
    if ("serviceWorker" in navigator) navigator.serviceWorker.register("/sw.js", { scope: "/" }).catch(() => {});
  }

  // Find food: the map view (Leaflet + OpenStreetMap tiles). Points are the ~1 km public points.
  function drawFoodMap(root) {
    const box = root.querySelector("[data-food-map]");
    const data = root.querySelector("#map-points");
    if (!box || !data || box.dataset.drawn) return;
    if (askBeforeMap(box, () => drawFoodMap(root))) return;
    if (!window.L) { loadLeaflet(box).then(() => drawFoodMap(root)).catch(() => {}); return; }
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


  // ---------- Phase 4: signed-in areas ----------

  // Photos are made smaller in the browser before upload (slow connections), and previewed.
  // The server re-encodes them anyway, so if anything here fails the original file is sent unchanged.
  async function shrink(file, maxSide) {
    if (!file.type.startsWith("image/") || file.size < 400 * 1024 || !window.createImageBitmap) return file;
    try {
      const bitmap = await createImageBitmap(file);
      const scale = Math.min(1, maxSide / Math.max(bitmap.width, bitmap.height));
      const canvas = document.createElement("canvas");
      canvas.width = Math.round(bitmap.width * scale);
      canvas.height = Math.round(bitmap.height * scale);
      canvas.getContext("2d").drawImage(bitmap, 0, 0, canvas.width, canvas.height);
      const blob = await new Promise((resolve) => canvas.toBlob(resolve, "image/jpeg", 0.85));
      if (!blob || blob.size >= file.size) return file;
      return new File([blob], file.name.replace(/\.\w+$/, "") + ".jpg", { type: "image/jpeg" });
    } catch (e) {
      return file;
    }
  }

  function bindPhotoInputs(root) {
    root.querySelectorAll("input[type=file][data-photo-input]").forEach((input) => {
      if (input.dataset.bound) return;
      input.dataset.bound = "1";
      const previews = input.closest("form").querySelector("[data-photo-previews]");
      input.addEventListener("change", async () => {
        const files = [...input.files].slice(0, input.multiple ? 3 : 1);
        const smaller = await Promise.all(files.map((f) => shrink(f, 1600)));
        if (window.DataTransfer) {
          const box = new DataTransfer();
          smaller.forEach((f) => box.items.add(f));
          input.files = box.files;
        }
        if (previews) {
          previews.replaceChildren(...smaller.map((f) => {
            const img = document.createElement("img");
            img.alt = "";
            img.src = URL.createObjectURL(f);
            return img;
          }));
        }
      });
    });
  }

  // Post food: tap the map to mark the pickup point; it starts at the chosen district.
  function bindPickupMap(root) {
    const box = root.querySelector("[data-pickup-map]");
    if (!box || box.dataset.drawn) return;
    if (askBeforeMap(box, () => bindPickupMap(root))) return;
    if (!window.L) { loadLeaflet(box).then(() => bindPickupMap(root)).catch(() => {}); return; }
    box.dataset.drawn = "1";
    const form = box.closest("form");
    const lat = form.querySelector("[name=pickup_lat]");
    const lng = form.querySelector("[name=pickup_lng]");
    const district = form.querySelector("[name=district]");
    let centres = {};
    try { centres = JSON.parse(box.dataset.centres); } catch (e) { /* the map still works */ }
    const map = window.L.map(box).setView([7.87, 80.7], 7);
    map.attributionControl.setPrefix('<a href="https://leafletjs.com">Leaflet</a>');
    window.L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
      maxZoom: 19, attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>',
    }).addTo(map);
    let marker = null;
    const place = (latlng) => {
      if (marker) marker.setLatLng(latlng);
      else marker = window.L.marker(latlng, { draggable: true }).addTo(map).on("dragend", (e) => place(e.target.getLatLng()));
      lat.value = latlng.lat.toFixed(5);
      lng.value = latlng.lng.toFixed(5);
    };
    if (lat.value && lng.value) { place({ lat: Number(lat.value), lng: Number(lng.value) }); map.setView([lat.value, lng.value], 15); }
    else if (district && centres[district.value]) map.setView(centres[district.value], 11);
    map.on("click", (e) => place(e.latlng));
    if (district) district.addEventListener("change", () => { if (!marker && centres[district.value]) map.setView(centres[district.value], 11); });
  }

  // First-run tour: a few steps that point at parts of the dashboard. Shown once per role on this device.
  function runTour(force) {
    const data = document.getElementById("tour-steps");
    if (!data) return;
    let tour;
    try { tour = JSON.parse(data.textContent); } catch (e) { return; }
    const storageKey = "se-tour-" + tour.key;
    let seen = false;
    try { seen = localStorage.getItem(storageKey) === "done"; } catch (e) { /* storage blocked: show once per page */ }
    if ((seen || !tour.auto) && !force) return;
    if (document.querySelector(".tour-box")) return; // one tour at a time
    const find = (s) => document.querySelector(s.selector || '[data-tour-target="' + s.target + '"]');
    const steps = tour.steps.filter((s) => { const el = find(s); return el && el.getClientRects().length; });
    if (!steps.length) return;
    const L = tour.labels;
    let index = 0, focused = null;
    const box = document.createElement("div");
    box.className = "tour-box";
    box.setAttribute("role", "dialog");
    box.setAttribute("aria-live", "polite");
    const finish = () => {
      if (focused) focused.classList.remove("tour-focus");
      box.remove();
      document.removeEventListener("keydown", onKey);
      try { localStorage.setItem(storageKey, "done"); } catch (e) { /* ignore */ }
    };
    const onKey = (e) => { if (e.key === "Escape") finish(); };
    const show = () => {
      if (focused) focused.classList.remove("tour-focus");
      const step = steps[index];
      focused = find(step);
      focused.classList.add("tour-focus");
      focused.scrollIntoView({ behavior: reduceMotion ? "auto" : "smooth", block: "center" });
      const title = document.createElement("b");
      title.textContent = step.title;
      const body = document.createElement("p");
      body.textContent = step.body;
      const count = document.createElement("span");
      count.className = "tour-box__count";
      count.textContent = L.count.replace("{n}", index + 1).replace("{total}", steps.length);
      const row = document.createElement("div");
      row.className = "row";
      const button = (label, cls, fn) => {
        const b = document.createElement("button");
        b.type = "button"; b.className = "btn btn--sm " + cls; b.textContent = label; b.addEventListener("click", fn);
        return b;
      };
      const last = index === steps.length - 1;
      row.append(button(last ? L.done : L.next, "btn--leaf", () => { if (last) finish(); else { index += 1; show(); } }));
      if (index > 0) row.append(button(L.back, "btn--ghost", () => { index -= 1; show(); }));
      if (!last) row.append(button(L.skip, "btn--ghost", finish));
      box.replaceChildren(count, title, body, row);
      row.firstChild.focus({ preventScroll: true });
    };
    document.body.append(box);
    document.addEventListener("keydown", onKey);
    show();
  }

  function bindTour() {
    document.querySelectorAll("[data-tour-start]").forEach((b) => b.addEventListener("click", () => {
      const menu = b.closest("details");
      if (menu) menu.open = false;
      runTour(true);
    }));
    runTour(new URLSearchParams(location.search).get("tour") === "1");
  }


  // ---------- Phase 5: browser notifications (Web Push) ----------
  function csrfToken() {
    try { return JSON.parse(document.body.getAttribute("hx-headers"))["X-CSRFToken"]; } catch (e) { return ""; }
  }
  function keyBytes(base64) {
    const padded = (base64 + "=".repeat((4 - (base64.length % 4)) % 4)).replace(/-/g, "+").replace(/_/g, "/");
    return Uint8Array.from(atob(padded), (c) => c.charCodeAt(0));
  }
  async function bindPush() {
    const box = document.querySelector("[data-push]");
    if (!box) return;
    const status = box.querySelector("[data-push-status]");
    const button = box.querySelector("[data-push-toggle]");
    const say = (text) => { status.textContent = text; };
    if (!("serviceWorker" in navigator) || !("PushManager" in window) || !("Notification" in window)) {
      say(box.dataset.labelUnsupported);
      return;
    }
    const registration = await navigator.serviceWorker.register("/sw.js", { scope: "/" });
    const post = (url, body) => fetch(url, {
      method: "POST", credentials: "same-origin", body: JSON.stringify(body),
      headers: { "Content-Type": "application/json", "X-CSRFToken": csrfToken() },
    });
    const show = async () => {
      const current = await registration.pushManager.getSubscription();
      button.hidden = false;
      button.textContent = current ? box.dataset.labelOn : box.dataset.labelOff;
      button.setAttribute("aria-pressed", String(Boolean(current)));
      if (Notification.permission === "denied") { say(box.dataset.labelDenied); button.hidden = true; }
      return current;
    };
    button.addEventListener("click", async () => {
      button.disabled = true;
      try {
        const current = await registration.pushManager.getSubscription();
        if (current) {
          await post(box.dataset.unsubscribeUrl, { endpoint: current.endpoint });
          await current.unsubscribe();
        } else {
          const permission = await Notification.requestPermission();
          if (permission === "granted") {
            const sub = await registration.pushManager.subscribe({
              userVisibleOnly: true, applicationServerKey: keyBytes(box.dataset.key),
            });
            const saved = await post(box.dataset.subscribeUrl, sub.toJSON());
            if (!saved.ok) {
              await sub.unsubscribe();
              say(box.dataset.labelRefused);
            }
          }
        }
      } catch (e) {
        say(box.dataset.labelDenied);
      }
      button.disabled = false;
      await show();
    });
    await show();
  }

  // The file picker shows its own words, so Sinhala and Tamil pages never fall back to the browser's English.
  function bindFilePicks(root) {
    root.querySelectorAll("[data-filepick]").forEach((box) => {
      if (box.dataset.bound) return;
      box.dataset.bound = "1";
      const input = box.querySelector("input[type=file]");
      const name = box.querySelector("[data-filepick-name]");
      if (!input || !name) return;
      const show = () => {
        const n = input.files ? input.files.length : 0;
        name.textContent = n === 0 ? box.dataset.none : n === 1 ? input.files[0].name : box.dataset.many.replace("{n}", n);
      };
      input.addEventListener("change", show);
    });
  }

  function enhance(root) {
    bindGeolocation(root);
    bindFilePicks(root);
    bindPhotoInputs(root);
    bindPickupMap(root);
    drawFoodMap(root);
    bindShowPhotos(root);
    tick();
  }

  // After the server sends a form back with a mistake, show and focus the first field that needs fixing, so nobody
  // is left at the top of a long form wondering why nothing happened.
  function focusFirstError() {
    const group = document.querySelector("main [data-invalid]");
    if (!group) return;
    const input = group.querySelector("input:not([type=hidden]), select, textarea");
    group.scrollIntoView({ block: "center" });
    if (input) input.focus({ preventScroll: true });
  }

  document.addEventListener("DOMContentLoaded", () => {
    document.querySelectorAll("[data-lang-link]").forEach((a) => a.addEventListener("click", () => rememberBeforeLanguageSwitch(a)));
    document.querySelectorAll("form[action$='/set-theme/']").forEach(bindThemeForm);
    bindMenus();
    bindSignupRole();
    bindFilters();
    // Before restoring the scroll position: this class folds and hides things, which changes the page's height.
    document.documentElement.classList.add("js");
    restoreAfterLanguageSwitch();
    focusFirstError();
    dismissToasts();
    tintHomeMap();
    countUp();
    reveal(document);
    enhance(document);
    setInterval(tick, 1000);
    document.body.addEventListener("htmx:afterSettle", (e) => { enhance(e.target); reveal(e.target); });
    document.body.addEventListener("htmx:pushedIntoHistory", syncLanguageLinks);
    document.body.addEventListener("htmx:configRequest", dropEmptyFilters);
    trimToFullRows();
    bindTour();
    registerServiceWorker();
    bindPush().catch(() => {}); // browser notifications are optional
    let resizeTimer = 0;
    window.addEventListener("resize", () => { clearTimeout(resizeTimer); resizeTimer = setTimeout(trimToFullRows, 150); });
    window.addEventListener("popstate", syncLanguageLinks);
  });
})();
