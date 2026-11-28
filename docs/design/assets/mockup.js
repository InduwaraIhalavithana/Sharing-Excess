// Mock-up behaviour only: theme and language switches, live countdowns, freshness bands and simulated live updates.
// In v3 the server renders these states and HTMX/Channels pushes the changes.
(function () {
  const root = document.documentElement;

  // ---------- Theme (remembered) ----------
  const params = new URLSearchParams(location.search); // ?theme=dark&lang=si for screenshots and reviews
  const savedTheme = params.get("theme") || (() => { try { return localStorage.getItem("se-mock-theme"); } catch (e) { return null; } })();
  root.dataset.theme = savedTheme || (matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light");

  // ---------- Language (remembered); only key copy is translated in the mock-ups ----------
  const T = {
    nav_find: { en: "Find food", si: "ආහාර සොයන්න", ta: "உணவைத் தேடவும்" },
    nav_events: { en: "Events", si: "වැඩසටහන්", ta: "நிகழ்வுகள்" },
    nav_ngos: { en: "NGOs", si: "සංවිධාන", ta: "நிறுவனங்கள்" },
    nav_impact: { en: "Impact", si: "බලපෑම", ta: "தாக்கம்" },
    nav_post: { en: "Post food", si: "ආහාර බෙදාගන්න", ta: "உணவைப் பகிரவும்" },
    hero_title: { en: "Good food, nearest first.", si: "හොඳ ආහාර, ළඟම මුලින්.", ta: "நல்ல உணவு, அருகிலுள்ளவை முதலில்." },
    hero_lead: {
      en: "Restaurants, homes and temples share what they can't use. You see it on the map before it spoils, and it is held for you the moment you ask.",
      si: "ආපනශාලා, නිවෙස් සහ විහාරස්ථාන භාවිත කළ නොහැකි ආහාර බෙදාගනී. නරක් වීමට පෙර ඔබට එය සිතියමේ පෙනේ; ඔබ ඉල්ලූ සැණින් එය ඔබ වෙනුවෙන් වෙන් කර තැබේ.",
      ta: "உணவகங்கள், வீடுகள், கோயில்கள் பயன்படுத்த முடியாத உணவைப் பகிர்கின்றன. அது கெடும் முன் வரைபடத்தில் காண்பீர்கள்; நீங்கள் கோரியவுடன் உங்களுக்காக ஒதுக்கப்படும்.",
    },
    request: { en: "Request food", si: "ආහාර ඉල්ලන්න", ta: "உணவைக் கோரவும்" },
    share: { en: "Share surplus food", si: "අතිරික්ත ආහාර බෙදාගන්න", ta: "மிகை உணவைப் பகிரவும்" },
    left: { en: "left", si: "ඉතිරියි", ta: "மீதம்" },
    pickup: { en: "Pickup", si: "ගැනීම", ta: "எடுத்தல்" },
    expires_in: { en: "Expires in", si: "කල් ඉකුත් වීමට", ta: "காலாவதியாக" },
    nearby: { en: "Food near you now", si: "දැන් ඔබ අසල ඇති ආහාර", ta: "இப்போது உங்கள் அருகில் உள்ள உணவு" },
    happening: { en: "Happening now", si: "දැන් පැවැත්වෙමින්", ta: "இப்போது நடைபெறுகிறது" },
    accept: { en: "Accept", si: "පිළිගන්න", ta: "ஏற்கவும்" },
    decline: { en: "Decline", si: "ප්‍රතික්ෂේප කරන්න", ta: "நிராகரிக்கவும்" },
    held: { en: "Held for you", si: "ඔබ වෙනුවෙන් වෙන් කර ඇත", ta: "உங்களுக்காக ஒதுக்கப்பட்டுள்ளது" },
  };
  function applyLang(lang) {
    root.lang = lang;
    document.querySelectorAll("[data-i18n]").forEach((el) => {
      const t = T[el.dataset.i18n];
      if (t && t[lang]) el.textContent = t[lang];
    });
    document.querySelectorAll("[data-lang-btn]").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.langBtn === lang)));
    try { localStorage.setItem("se-mock-lang", lang); } catch (e) { /* storage blocked */ }
  }

  document.addEventListener("DOMContentLoaded", () => {
    // Theme buttons
    document.querySelectorAll("[data-theme-btn]").forEach((b) => {
      b.setAttribute("aria-pressed", String(b.dataset.themeBtn === root.dataset.theme));
      b.addEventListener("click", () => {
        root.dataset.theme = b.dataset.themeBtn;
        document.querySelectorAll("[data-theme-btn]").forEach((x) => x.setAttribute("aria-pressed", String(x === b)));
        try { localStorage.setItem("se-mock-theme", b.dataset.themeBtn); } catch (e) { /* storage blocked */ }
      });
    });
    // Language buttons
    let lang = "en";
    try { lang = params.get("lang") || localStorage.getItem("se-mock-lang") || "en"; } catch (e) { /* storage blocked */ }
    document.querySelectorAll("[data-lang-btn]").forEach((b) => b.addEventListener("click", () => applyLang(b.dataset.langBtn)));
    applyLang(lang);

    // ---------- Freshness bands and countdowns ----------
    const start = Date.now();
    function fmt(ms) {
      if (ms <= 0) return "Expired";
      const m = Math.floor(ms / 60000), h = Math.floor(m / 60), d = Math.floor(h / 24);
      if (d >= 1) return `${d}d ${h % 24}h`;
      if (h >= 1) return `${h}h ${String(m % 60).padStart(2, "0")}m`;
      const s = Math.floor(ms / 1000) % 60;
      return `${m}m ${String(s).padStart(2, "0")}s`;
    }
    function tick() {
      document.querySelectorAll("[data-expires-in]").forEach((card) => {
        const total = Number(card.dataset.window || 1440) * 60000; // shelf life shown by the band
        const left = Number(card.dataset.expiresIn) * 60000 - (Date.now() - start);
        const state = left <= 0 ? "expired" : left < 3600000 ? "urgent" : left < 3 * 3600000 ? "soon" : "fresh";
        const band = card.querySelector(".fresh");
        if (band) { band.style.setProperty("--life", Math.max(0, Math.min(1, left / total)).toFixed(4)); band.dataset.state = state; }
        const cd = card.querySelector(".countdown");
        if (cd) { cd.textContent = fmt(left); cd.dataset.state = state; }
        if (state === "expired") card.setAttribute("data-expired", "");
      });
    }
    tick();
    setInterval(tick, 1000);

    // ---------- Map tint: food available per district ----------
    const map = document.querySelector("[data-food-by-district]");
    if (map) {
      const counts = JSON.parse(map.dataset.foodByDistrict);
      const max = Math.max(...Object.values(counts));
      map.querySelectorAll(".district").forEach((p) => {
        const n = counts[p.dataset.district] || 0;
        p.style.setProperty("--food", Math.round(12 + (n / max) * 88) * (n ? 1 : 0));
        p.querySelector("title").textContent += ` · ${n} listings`;
      });
      const here = map.querySelector('[data-district="kandy"]');
      if (here) here.classList.add("is-here");
    }

    // ---------- Simulated live updates ----------
    document.querySelectorAll("[data-live-stock]").forEach((el) => {
      let n = Number(el.textContent);
      const timer = setInterval(() => {
        if (n <= 3) return clearInterval(timer);
        n -= 1; el.textContent = n;
        el.animate([{ color: "var(--turmeric)", transform: "scale(1.25)" }, { transform: "scale(1)" }], { duration: 600 });
      }, 6000);
    });
    const incoming = document.querySelector("[data-live-incoming]");
    if (incoming) {
      setTimeout(() => {
        const tpl = document.getElementById("tpl-incoming");
        if (tpl) { const node = tpl.content.firstElementChild.cloneNode(true); node.classList.add("is-new"); incoming.prepend(node); }
        const count = document.querySelector("[data-pending-count]");
        if (count) count.textContent = Number(count.textContent) + 1;
      }, 4000);
    }
    document.querySelectorAll("[data-count-up]").forEach((el) => {
      const end = Number(el.dataset.countUp);
      if (matchMedia("(prefers-reduced-motion: reduce)").matches) { el.textContent = end.toLocaleString("en"); return; }
      const t0 = performance.now();
      (function step(t) {
        const k = Math.min(1, (t - t0) / 1200);
        el.textContent = Math.round(end * (1 - Math.pow(1 - k, 3))).toLocaleString("en");
        if (k < 1) requestAnimationFrame(step);
      })(t0);
    });
  });
})();
