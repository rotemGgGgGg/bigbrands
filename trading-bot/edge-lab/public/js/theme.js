// Edge Lab theme: every system colour is a CSS variable; this file applies the saved palette (localStorage) and draws
// the Appearance editor used in Settings. Flow (flow/app.js) reads the same "edge.theme" key for its default accent.
// Three switches ride along in the same object: "motion" (the moving sky), "refract" (glass edges that bend light, js/glass.js)
// and "rims" (the coloured outline on the panels of a page; the sidebar keeps its own).
// The accent is also the colour of every glass rim and of the Flow button: one colour choice recolours the whole shell.
import { refractionState } from "./glass.js";
export const THEME_KEY = "edge.theme";
export const THEME_DEF = { accent: "#ef4b4b", accent2: "#b3323a", bg: "#060607", card: "#111113", border: "#232327", fg: "#f4f4f5", fg2: "#a1a1aa", gain: "#8fb89a", neg: "#e74747", glow: 100 };
export const PRESETS = {
  Red: {},
  Purple: { accent: "#9b6bff", accent2: "#6a3fd6", bg: "#07060b", card: "#111019", border: "#252233" },
  Blue: { accent: "#4b8bff", accent2: "#2f5fc4", bg: "#05070b", card: "#0f1219", border: "#202634" },
  Green: { accent: "#3ddc84", accent2: "#21995a", bg: "#050806", card: "#0f1411", border: "#1f2a23" },
  Gold: { accent: "#e0a458", accent2: "#a8742f", bg: "#080705", card: "#14120f", border: "#2a251e" },
  Mono: { accent: "#e5e5e5", accent2: "#8a8a8a", glow: 40 },
};
export const FIELDS = [
  ["accent", "Accent"], ["accent2", "Accent (deep)"], ["bg", "Background"], ["card", "Cards"], ["border", "Borders"],
  ["fg", "Text"], ["fg2", "Secondary text"], ["gain", "Gains"], ["neg", "Losses"],
];

const get = () => { try { return { ...THEME_DEF, ...(JSON.parse(localStorage.getItem(THEME_KEY)) || {}) }; } catch { return { ...THEME_DEF }; } };
const put = (t) => { try { localStorage.setItem(THEME_KEY, JSON.stringify(t)); } catch { /* private mode */ } };
const rgb = (h) => { const n = parseInt(h.slice(1, 7), 16); return `${n >> 16}, ${(n >> 8) & 255}, ${n & 255}`; };
const mix = (h, w, k) => { const a = rgb(h).split(", ").map(Number), b = rgb(w).split(", ").map(Number); return "#" + a.map((v, i) => Math.round(v + (b[i] - v) * k).toString(16).padStart(2, "0")).join(""); };

export function applyTheme(t = get()) {
  const r = document.documentElement.style, v = (k, x) => r.setProperty(k, x);
  v("--accent", t.accent); v("--accent-2", t.accent2); v("--accent-rgb", rgb(t.accent)); v("--accent2-rgb", rgb(t.accent2));
  v("--accent-glow", `rgba(${rgb(t.accent)}, .18)`); v("--accent-soft", `rgba(${rgb(t.accent)}, .09)`);
  v("--bg", t.bg); v("--bg-2", mix(t.bg, "#ffffff", 0.02)); v("--card", t.card); v("--card-2", mix(t.card, "#ffffff", 0.03));
  v("--border", t.border); v("--border-soft", mix(t.border, t.bg, 0.35)); v("--border-strong", mix(t.border, "#ffffff", 0.07));
  v("--fg", t.fg); v("--fg-2", t.fg2); v("--muted", mix(t.fg2, t.bg, 0.38));
  v("--pos-green", t.gain); v("--gain-rgb", rgb(t.gain)); v("--neg", t.neg); v("--neg-rgb", rgb(t.neg)); v("--flow", t.accent); v("--flow-rgb", rgb(t.accent)); v("--glow", t.glow / 100);   // Flow follows the accent (it used to have its own colour)
  document.querySelector('meta[name="theme-color"]')?.setAttribute("content", t.bg);
  const root = document.documentElement;
  root.toggleAttribute("data-logo-tint", String(t.accent).toLowerCase() !== THEME_DEF.accent);   // default red: the logo file as drawn; any other accent recolours its red part
  root.toggleAttribute("data-sky-boost", t.glow > 100);
  root.toggleAttribute("data-plain", t.rims === false);
  dispatchEvent(new Event("edge:theme"));
  return t;
}

// The Appearance card for Settings: presets, one colour input per variable, orb glow, reset. Changes apply live.
export function themeEditor(host) {
  let t = get();
  const paint = () => {
    const rs = refractionState();
    host.innerHTML = `<div class="card fade-in d1 th-ed"><div class="card-head"><span class="card-title">Appearance</span><span class="card-sub">every colour in Edge Lab</span>
        <div class="right"><button class="btn sm ghost" data-reset>Reset</button></div></div>
      <div class="card-body">
        <div class="th-presets">${Object.keys(PRESETS).map((k) => { const p = { ...THEME_DEF, ...PRESETS[k] }; return `<button class="th-preset${p.accent.toLowerCase() === String(t.accent).toLowerCase() && p.bg.toLowerCase() === String(t.bg).toLowerCase() ? " on" : ""}" aria-pressed="${p.accent.toLowerCase() === String(t.accent).toLowerCase() && p.bg.toLowerCase() === String(t.bg).toLowerCase()}" data-p="${k}" style="--c:${p.accent};--b:${p.bg}"><i></i>${k}</button>`; }).join("")}</div>
        <div class="th-fields">${FIELDS.map(([k, l]) => `<label class="th-field"><input type="color" data-k="${k}" value="${t[k]}"><span>${l}</span><code>${t[k]}</code></label>`).join("")}
          <label class="th-field th-range"><span>Sky brightness</span><input type="range" min="0" max="200" data-k="glow" value="${t.glow}"><code>${t.glow}%</code></label></div>
        <div class="th-switches">
          <label class="th-switch"><input type="checkbox" data-t="motion" ${t.motion !== false ? "checked" : ""}><span><b>Moving sky</b><small>The stars drift behind every page. Off: a still sky.</small></span></label>
          <label class="th-switch"><input type="checkbox" data-t="rims" ${t.rims !== false ? "checked" : ""}><span><b>Coloured outlines on panels</b><small>Off: the panels of a page are clean glass. The sidebar keeps its outline.</small></span></label>
          <label class="th-switch"><input type="checkbox" data-t="refract" ${rs === "on" ? "checked" : ""} ${rs === "unsupported" ? "disabled" : ""}><span><b>Glass edges bend light</b><small>${rs === "unsupported" ? "Needs Chrome or Edge. This browser shows plain glass." : rs === "slow" ? "Switched itself off: it was slowing this computer down. Tick to force it on." : "The rim of each panel refracts what is behind it."}</small></span></label>
        </div>
      </div></div>`;
  };
  paint();
  host.addEventListener("input", (e) => {
    const sw = e.target.dataset.t; if (sw) { t[sw] = e.target.checked; put(t); applyTheme(t); paint(); return; }
    const k = e.target.dataset.k; if (!k) return;
    t[k] = e.target.type === "range" ? +e.target.value : e.target.value; put(t); applyTheme(t);
    const c = e.target.closest(".th-field")?.querySelector("code"); if (c) c.textContent = k === "glow" ? `${t.glow}%` : t[k];
  });
  host.addEventListener("click", (e) => {
    const p = e.target.closest("[data-p]"); if (p) { t = { ...THEME_DEF, motion: t.motion, refract: t.refract, rims: t.rims, ...PRESETS[p.dataset.p] }; put(t); applyTheme(t); paint(); return; }
    if (e.target.closest("[data-reset]")) { t = { ...THEME_DEF }; put(t); applyTheme(t); paint(); }
  });
}
