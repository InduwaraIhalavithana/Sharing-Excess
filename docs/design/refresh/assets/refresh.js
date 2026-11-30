// Mock-up behaviour: theme, scroll reveals, count-ups, chips and tabs. The real site gets the same in static/js/app.js.
(() => {
  const root = document.documentElement;
  const saved = new URLSearchParams(location.search).get("theme") || (() => { try { return localStorage.getItem("se-theme"); } catch (e) { return null; } })();
  root.dataset.theme = saved || (matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light");
  root.classList.add("js");

  document.addEventListener("DOMContentLoaded", () => {
    document.querySelectorAll("[data-set-theme]").forEach((b) => {
      b.setAttribute("aria-pressed", String(b.dataset.setTheme === root.dataset.theme));
      b.addEventListener("click", () => {
        root.dataset.theme = b.dataset.setTheme;
        try { localStorage.setItem("se-theme", b.dataset.setTheme); } catch (e) { /* private mode */ }
        document.querySelectorAll("[data-set-theme]").forEach((x) => x.setAttribute("aria-pressed", String(x === b || x.dataset.setTheme === b.dataset.setTheme)));
      });
    });

    // Reveal on scroll, staggered inside groups
    document.querySelectorAll("[data-stagger]").forEach((g) => [...g.children].forEach((c, i) => {
      c.setAttribute("data-reveal", c.getAttribute("data-reveal") || "");
      c.style.setProperty("--d", `${Math.min(i, 8) * 70}ms`);
    }));
    const io = new IntersectionObserver((entries) => entries.forEach((e) => {
      if (!e.isIntersecting) return;
      e.target.classList.add("in");
      e.target.querySelectorAll(".meter, .bars, .ring").forEach((m) => m.classList.add("in"));
      e.target.querySelectorAll("[data-count]").forEach(countUp);
      if (e.target.matches("[data-count]")) countUp(e.target);
      io.unobserve(e.target);
    }), { threshold: 0.15, rootMargin: "0px 0px -40px 0px" });
    document.querySelectorAll("[data-reveal], .meter, .bars, .ring, [data-count]").forEach((el) => io.observe(el));

    function countUp(el) {
      if (el.dataset.done) return;
      el.dataset.done = "1";
      const end = Number(el.dataset.count);
      const t0 = performance.now();
      const step = (t) => {
        const p = Math.min(1, (t - t0) / 1400);
        el.textContent = Math.round(end * (1 - Math.pow(1 - p, 3))).toLocaleString();
        if (p < 1) requestAnimationFrame(step);
      };
      requestAnimationFrame(step);
    }

    // Single-choice chips and tabs
    document.querySelectorAll("[data-choice]").forEach((group) => group.addEventListener("click", (ev) => {
      const b = ev.target.closest("button");
      if (!b) return;
      group.querySelectorAll("button").forEach((x) => x.setAttribute("aria-pressed", String(x === b)));
      const kind = b.dataset.kind;
      if (kind) document.querySelectorAll("[data-kind-of]").forEach((card) => {
        card.hidden = !(kind === "all" || card.dataset.kindOf === kind);
      });
    }));

    // Quantity stepper
    document.querySelectorAll("[data-qty]").forEach((q) => {
      const out = q.querySelector("output");
      const max = Number(q.dataset.qty);
      q.addEventListener("click", (ev) => {
        const b = ev.target.closest("button");
        if (!b) return;
        out.value = String(Math.max(1, Math.min(max, Number(out.value) + Number(b.dataset.step))));
      });
    });

    // Live countdowns
    const ticks = document.querySelectorAll("[data-left]");
    const render = () => ticks.forEach((el) => {
      const s = Number(el.dataset.left);
      el.dataset.left = String(Math.max(0, s - 1));
      const h = Math.floor(s / 3600), m = Math.floor((s % 3600) / 60), sec = s % 60;
      el.textContent = h ? `${h}h ${m}m` : `${m}m ${String(sec).padStart(2, "0")}s`;
    });
    render();
    setInterval(render, 1000);
  });
})();
