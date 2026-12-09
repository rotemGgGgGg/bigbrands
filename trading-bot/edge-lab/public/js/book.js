// The book's numbers, for any page. Loads data/algo_book.json (research/prop/algo_book.py; the lab's fresh build wins, see
// server.mjs) and turns R into dollars on the account and risk level chosen on The Algo page. Nothing here is hard-coded:
// if the file changes, every page that reads it changes with it.
export const LEVELS = [["Careful", 0.5], ["Normal", 1], ["Bold", 1.5], ["Aggressive", 2]];
export const ACC_KEY = "edge.algo.account", LVL_KEY = "edge.algo.level";
export const SPLIT = 2023;                                   // the book was chosen on data before this year and judged on what came after

const read = (k) => { try { return localStorage.getItem(k); } catch { return null; } };

export async function loadBook() {
  const get = (f) => fetch(f).then((r) => (r.ok ? r.json() : null)).catch(() => null);
  return (await get("data/algo_book.json")) || (await get("data/algo3.json"));
}

// How one R becomes dollars for this viewer.
export function sizing(J) {
  const raw = read(ACC_KEY), n = Number(raw), account = raw != null && raw !== "" && Number.isFinite(n) && n >= 1000 ? n : 50000;
  const saved = read(LVL_KEY), level = LEVELS.some(([name]) => name === saved) ? saved : "Normal";
  const mult = LEVELS.find(([name]) => name === level)[1], pct = J?.r_unit?.pct_of_account ?? 0.63;
  return { account, level, mult, perR: (pct * mult / 100) * account };
}

export const usd = (v, sign = false) => (v == null || !Number.isFinite(v) ? "–" : `${v < 0 ? "−" : sign && v > 0 ? "+" : ""}$${Math.abs(Math.round(v)).toLocaleString("en-US")}`);

// Everything Home states about the book, in R (multiply by sizing().perR for dollars).
export function bookFacts(J) {
  const years = J.years || [], months = J.months || [], S = J.stats || {};
  const sum = years.reduce((a, y) => a + (y.R ?? 0), 0), last = years[years.length - 1];
  const full = years.length > 1 ? years.slice(0, -1) : years;                              // the last year is still running
  const worst = full.reduce((a, y) => (a == null || y.R < a.R ? y : a), null), best = years.reduce((a, y) => (a == null || y.R > a.R ? y : a), null);
  return {
    avgYear: years.length ? sum / years.length : null, best, worst, lastYear: last?.year ?? null,
    maxdd: S.maxdd_R ?? null, sharpe: S.sharpe ?? null, unseen: J.compare?.NEW?.s2023_26 ?? null,
    yearsUp: S.years_up ?? years.filter((y) => y.R > 0).length, years: S.years ?? years.length,
    monthsUp: months.filter((m) => m.R > 0).length, months: months.length,
    trades: (J.legs || []).reduce((a, l) => a + (l.trades_yr ?? 0), 0), legs: (J.legs || []).length,
  };
}
