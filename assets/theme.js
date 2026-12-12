(() => {
  const root = document.documentElement;
  const button = document.getElementById("theme-switch");
  const key = "monsoon.appearance";
  const preference = window.matchMedia("(prefers-color-scheme: dark)");

  function apply(theme) {
    root.dataset.appearance = theme;
    const action = theme === "dark" ? "Switch to light mode" : "Switch to dark mode";
    button.setAttribute("aria-label", action);
    button.title = action;
  }

  let saved = root.dataset.appearance;
  try {
    saved = localStorage.getItem(key) || saved;
  } catch {
    // Storage can be blocked in embedded browsers.
  }
  apply(saved === "light" || saved === "dark" ? saved : preference.matches ? "dark" : "light");

  button.onclick = () => {
    const next = root.dataset.appearance === "dark" ? "light" : "dark";
    apply(next);
    try {
      localStorage.setItem(key, next);
    } catch {
      // Keep the choice for this page even when it cannot be saved.
    }
  };
})();
