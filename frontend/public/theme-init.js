(function () {
  try {
    var stored = window.localStorage.getItem("acalmo-theme");
    var prefersDark =
      typeof window.matchMedia === "function" &&
      window.matchMedia("(prefers-color-scheme: dark)").matches;
    if (stored === "dark" || (!stored && prefersDark)) {
      document.documentElement.classList.add("dark");
    }
  } catch (_e) {
    // Ignore restricted storage environments (e.g., privacy mode or sandboxed frames).
  }
})();
