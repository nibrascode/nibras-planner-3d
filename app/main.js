import { LANGS, plannerMarkup } from "./copy.js";
import { mountPlanner } from "./planner-core.js";

const LANG_KEY = "nibras-planner-lang";

function initialLang() {
  const params = new URLSearchParams(window.location.search);
  const q = params.get("lang");
  if (q && LANGS.includes(q)) return q;
  try {
    const saved = localStorage.getItem(LANG_KEY);
    if (saved && LANGS.includes(saved)) return saved;
  } catch {}
  return "az";
}

let unmount = null;
const root = document.getElementById("plannerRoot");

function boot(lang) {
  if (unmount) {
    unmount();
    unmount = null;
  }
  try {
    localStorage.setItem(LANG_KEY, lang);
  } catch {}
  document.documentElement.lang = lang;
  document.documentElement.dir = lang === "ar" ? "rtl" : "ltr";
  root.innerHTML = plannerMarkup(lang);
  unmount = mountPlanner(root, lang, boot);
}

boot(initialLang());
