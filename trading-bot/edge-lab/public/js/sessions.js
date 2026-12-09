// What the two markets are doing right now, from the regular calendar alone (no data feed):
//   Chicago  CME Globex, where the Nasdaq-100 future trades. The book's day window is 09:30 to 15:55 New York.
//   Tokyo    the 09:55 yen fix. Gotobi days are the 5th, 10th, 15th, 20th, 25th and the last day of the month; a weekend or a
//            Japanese holiday rolls back to the business day before (the same rule as research/gotobi/gotobi.py).
// US and Japanese holidays are worked out by rule, so nothing here needs a yearly update.
const DAY = 864e5, NY = "America/New_York", TK = "Asia/Tokyo";
const fmts = new Map();
const parts = (tz, ms) => {
  let f = fmts.get(tz); if (!f) fmts.set(tz, (f = new Intl.DateTimeFormat("en-GB", { timeZone: tz, weekday: "short", year: "numeric", month: "2-digit", day: "2-digit", hour: "2-digit", minute: "2-digit", hourCycle: "h23" })));
  const p = Object.fromEntries(f.formatToParts(new Date(ms)).map((x) => [x.type, x.value]));
  return { y: +p.year, mo: +p.month, d: +p.day, wd: p.weekday, h: +p.hour, mi: +p.minute, min: +p.hour * 60 + +p.minute };
};
export const wall = (tz, ms = Date.now()) => parts(tz, ms);
// The moment a wall-clock time happens in a zone (two passes settle daylight-saving edges).
export function instant(tz, y, mo, d, h, mi) {
  const want = Date.UTC(y, mo - 1, d, h, mi); let t = want;
  for (let i = 0; i < 2; i++) { const w = parts(tz, t); t -= Date.UTC(w.y, w.mo - 1, w.d, w.h, w.mi) - want; }
  return t;
}
const utc = (y, mo, d) => Date.UTC(y, mo - 1, d), dow = (t) => new Date(t).getUTCDay();   // 0 Sunday .. 6 Saturday
const nth = (y, mo, weekday, n) => { const first = utc(y, mo, 1); return first + ((weekday - dow(first) + 7) % 7) * DAY + (n - 1) * 7 * DAY; };
const lastOf = (y, mo, weekday) => { const end = utc(y, mo + 1, 0); return end - ((dow(end) - weekday + 7) % 7) * DAY; };

// ---- United States: the days the stock market is shut (NYSE rules)
const easter = (y) => { const a = y % 19, b = Math.floor(y / 100), c = y % 100, d = Math.floor(b / 4), e = b % 4, f = Math.floor((b + 8) / 25), g = Math.floor((b - f + 1) / 3), h = (19 * a + b - d - g + 15) % 30, i = Math.floor(c / 4), k = c % 4, l = (32 + 2 * e + 2 * i - h - k) % 7, m = Math.floor((a + 11 * h + 22 * l) / 451), mo = Math.floor((h + l - 7 * m + 114) / 31), day = ((h + l - 7 * m + 114) % 31) + 1; return utc(y, mo, day); };
const usCache = new Map();
function usHolidays(y) {
  if (usCache.has(y)) return usCache.get(y);
  const fixed = (mo, d, satToo = true) => { const t = utc(y, mo, d), w = dow(t); return w === 0 ? t + DAY : w === 6 ? (satToo ? t - DAY : null) : t; };   // Sunday moves to Monday, Saturday to Friday
  const set = new Set([fixed(1, 1, false), nth(y, 1, 1, 3), nth(y, 2, 1, 3), easter(y) - 2 * DAY, lastOf(y, 5, 1), fixed(6, 19), fixed(7, 4), nth(y, 9, 1, 1), nth(y, 11, 4, 4), fixed(12, 25)].filter((t) => t != null));
  usCache.set(y, set); return set;
}
const usTradingDay = (t) => dow(t) !== 0 && dow(t) !== 6 && !usHolidays(new Date(t).getUTCFullYear()).has(t);

// ---- Japan: public and bank holidays, with substitute and sandwiched days (a port of jp_holidays in research/gotobi/gotobi.py)
const jpCache = new Map();
function jpHolidays(y) {
  if (jpCache.has(y)) return jpCache.get(y);
  const eq = (base) => Math.floor(base + 0.242194 * (y - 1980) - Math.floor((y - 1980) / 4));
  const h = new Set([utc(y, 1, 1), utc(y, 1, 2), utc(y, 1, 3), utc(y, 12, 31), nth(y, 1, 1, 2), utc(y, 2, 11), utc(y, 2, 23), utc(y, 3, eq(20.8431)), utc(y, 4, 29), utc(y, 5, 3), utc(y, 5, 4), utc(y, 5, 5),
    nth(y, 7, 1, 3), utc(y, 8, 11), nth(y, 9, 1, 3), utc(y, 9, eq(23.2488)), nth(y, 10, 1, 2), utc(y, 11, 3), utc(y, 11, 23)]);
  for (const d of [...h].sort((a, b) => a - b)) if (dow(d) === 0) { let s = d + DAY; while (h.has(s)) s += DAY; h.add(s); }
  for (const d of [...h].sort((a, b) => a - b)) { const m = d + DAY; if (!h.has(m) && h.has(m + DAY) && dow(m) !== 0 && dow(m) !== 6) h.add(m); }
  jpCache.set(y, h); return h;
}
const jpBusinessDay = (t) => dow(t) !== 0 && dow(t) !== 6 && !jpHolidays(new Date(t).getUTCFullYear()).has(t);

// The next 09:55 Tokyo fix on a gotobi day, and whether its trade (09:55 to 10:20) is on right now.
export function nextFix(now = Date.now()) {
  const tk = parts(TK, now), days = new Set();
  for (let k = 0; k < 3; k++) {
    const first = new Date(Date.UTC(tk.y, tk.mo - 1 + k, 1)), y = first.getUTCFullYear(), mo = first.getUTCMonth() + 1, last = new Date(Date.UTC(y, mo, 0)).getUTCDate();
    for (const d of [5, 10, 15, 20, 25, last]) { let t = utc(y, mo, d); while (!jpBusinessDay(t)) t -= DAY; days.add(t); }
  }
  for (const t of [...days].sort((a, b) => a - b)) {
    const d = new Date(t), at = instant(TK, d.getUTCFullYear(), d.getUTCMonth() + 1, d.getUTCDate(), 9, 55), end = at + 25 * 60000;
    if (end > now) return { at, end, on: now >= at };
  }
  return null;
}

// Chicago: is Globex trading, and where is the book's day window.
export function chicago(now = Date.now()) {
  const ny = parts(NY, now), today = utc(ny.y, ny.mo, ny.d), holiday = usHolidays(ny.y).has(today);
  const globex = ny.wd === "Sat" ? false : ny.wd === "Sun" ? ny.min >= 1080 : ny.wd === "Fri" ? ny.min < 1020 : !(ny.min >= 1020 && ny.min < 1080);
  if (usTradingDay(today) && ny.min >= 570 && ny.min < 955) return { open: true, holiday: false, inSession: true, at: instant(NY, ny.y, ny.mo, ny.d, 15, 55) };
  let t = today; if (!(usTradingDay(today) && ny.min < 570)) do t += DAY; while (!usTradingDay(t));
  const d = new Date(t);
  return { open: globex && !holiday, holiday, inSession: false, at: instant(NY, d.getUTCFullYear(), d.getUTCMonth() + 1, d.getUTCDate(), 9, 30) };
}

// Tokyo: the currency market runs from Sunday 17:00 to Friday 17:00 New York, and rests on Christmas Day and New Year's Day.
export function tokyo(now = Date.now()) {
  const ny = parts(NY, now), rest = (ny.mo === 12 && ny.d === 25) || (ny.mo === 1 && ny.d === 1);
  return { open: !rest && (ny.wd === "Sat" ? false : ny.wd === "Sun" ? ny.min >= 1020 : ny.wd === "Fri" ? ny.min < 1020 : true), fix: nextFix(now) };
}

// ---- words
export const clock = (tz, ms = Date.now()) => { const w = parts(tz, ms); return `${String(w.h).padStart(2, "0")}:${String(w.mi).padStart(2, "0")}`; };
export function left(ms) {
  const m = Math.max(0, Math.round(ms / 60000)); if (m < 1) return "under a minute";
  const d = Math.floor(m / 1440), h = Math.floor((m % 1440) / 60), mi = m % 60;
  return d ? `${d}d ${h}h` : h ? `${h}h ${String(mi).padStart(2, "0")}m` : `${mi} min`;
}
// "Tue 09:55" in a zone, or just "09:55" when that is today there.
export function when(tz, ms, now = Date.now()) {
  const a = parts(tz, ms), b = parts(tz, now), hm = `${String(a.h).padStart(2, "0")}:${String(a.mi).padStart(2, "0")}`;
  return a.y === b.y && a.mo === b.mo && a.d === b.d ? hm : `${a.wd} ${hm}`;
}
export const dayMonth = (tz, ms) => new Intl.DateTimeFormat("en-GB", { timeZone: tz, weekday: "short", day: "numeric", month: "short" }).format(new Date(ms));
export const HERE = Intl.DateTimeFormat().resolvedOptions().timeZone;
