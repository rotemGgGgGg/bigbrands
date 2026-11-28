// Market badges: turns a registry market string ("NQ · ES", "USDJPY · EURJPY · GBPJPY", "DAX · Gold · JPN · Oil …")
// into small asset icons. Known assets use the logos in img/markets/; anything else gets a quiet monogram tile.
import { esc } from "./util.js";

const ASSETS = {
  nasdaq: { img: "img/markets/nasdaq.png", label: "Nasdaq-100", match: /^(NQ|MNQ|NDX|US100|QQQ|NASDAQ)$/ },
  sp500: { img: "img/markets/sp500.png", label: "S&P 500", match: /^(ES|MES|SPX|SPY|US500|S&P)$/ },
  gold: { img: "img/markets/gold.png", label: "Gold", match: /^(XAU|XAUUSD|GC|MGC|GOLD)$/ },
  fx: { img: "img/markets/fx.png", label: "FX · Yen", match: /^([A-Z]{3}JPY|JPY|USDJPY|FX)$/ },
};
const MONO = { DAX: ["DAX", "DAX"], JPN: ["N225", "Nikkei"], OIL: ["OIL", "Crude oil"], YM: ["YM", "Dow"], RTY: ["RTY", "Russell 2000"] };

/** -> [{key, label, img?, mono?}] with each asset once, in order. */
export function parseMarket(market = "") {
  const out = [], seen = new Set();
  for (const raw of String(market).split(/[·,/]+/)) {
    const t = raw.replace(/…|\.\.\./g, "").trim().toUpperCase();
    if (!t) continue;
    const key = Object.keys(ASSETS).find((k) => ASSETS[k].match.test(t));
    const id = key || t;
    if (seen.has(id)) continue;
    seen.add(id);
    out.push(key ? { key, label: ASSETS[key].label, img: ASSETS[key].img } : { key: t, label: (MONO[t] || [t, t])[1], mono: (MONO[t] || [t.slice(0, 4)])[0] });
  }
  return out;
}

/** one asset from parseMarket() as an icon. */
export function assetIcon(x, size = 18) {
  return x.img ? `<img class="mk-ico" src="${x.img}" alt="${esc(x.label)}" width="${size}" height="${size}" loading="lazy" decoding="async">`
    : `<span class="mk-ico mk-mono" aria-label="${esc(x.label)}">${esc(x.mono)}</span>`;
}

/** icons only (stacked), with the full market as the tooltip. size in px. */
export function marketIcons(market, size = 18) {
  const a = parseMarket(market);
  if (!a.length) return "";
  const more = /…|\.\.\./.test(market || "") ? `<span class="mk-more" title="more markets">+</span>` : "";
  return `<span class="mk-stack" style="--mk:${size}px" title="${esc(a.map((x) => x.label).join(" · "))}">${a.map((x) => assetIcon(x, size)).join("")}${more}</span>`;
}

/** icons + the market text, for list rows and card footers. */
export function marketBadge(market, size = 16) {
  return `<span class="mk">${marketIcons(market, size)}<span class="mk-text">${esc(market || "")}</span></span>`;
}
