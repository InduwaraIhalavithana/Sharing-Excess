// Alpine components are registered here, not written inline, so the strict CSP (script-src 'self') holds.
document.addEventListener("alpine:init", () => {
  window.Alpine.data("theme", () => ({
    dark: document.documentElement.dataset.theme === "dark",
    get label() {
      return this.dark ? "Light theme" : "Dark theme";
    },
    toggle() {
      this.dark = !this.dark;
      document.documentElement.dataset.theme = this.dark ? "dark" : "light";
      try { localStorage.setItem("theme", this.dark ? "dark" : "light"); } catch (e) { /* storage blocked */ }
    },
  }));
});
