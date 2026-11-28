// Charts for the Theory Board summary: a real OTE trade (from research/dfr/ote_example.py), yearly R bars, hour bars.

const txt = (x, y, c, l, o = {}) => `<text x="${x}" y="${y}" fill="${c}" font-size="${o.fs || 11}" font-weight="${o.w || 400}" direction="rtl" text-anchor="${o.anchor || "end"}"${o.mono ? ' font-family="var(--mono)" direction="ltr"' : ""}>${l}</text>`;
const fmt = (v) => Number(v).toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 });

// minutes since 18:00 NY -> "HH:MM"
const hm = (m) => { const t = (18 * 60 + m) % 1440; return `${String(Math.floor(t / 60)).padStart(2, "0")}:${String(t % 60).padStart(2, "0")}`; };

export function tradeChart(ex) {
  const W = 820, H = 360, L = 10, R = 118, T = 18, B = 30, n = ex.bars.length;
  const step = (W - L - R) / (n + 2), bw = Math.max(1.5, step * 0.62);
  const ys = [...ex.bars.flatMap((b) => [b[2], b[3]]), ex.A, ex.B, ex.stop, ex.target];
  const pad = (Math.max(...ys) - Math.min(...ys)) * 0.06, lo = Math.min(...ys) - pad, hi = Math.max(...ys) + pad;
  const Y = (v) => T + (hi - v) / (hi - lo) * (H - T - B), X = (i) => L + (i + 0.5) * step;
  const up = ex.dir === 1, x0 = X(ex.iIn) - bw / 2, x1 = X(Math.min(ex.iOut, n - 1)) + bw / 2;
  let s = "";
  // OTE band from the leg extreme onward
  s += `<rect x="${X(ex.iB) - bw / 2}" y="${Y(Math.max(ex.f62, ex.f79))}" width="${W - R - X(ex.iB) + bw / 2}" height="${Math.abs(Y(ex.f62) - Y(ex.f79))}" fill="rgba(224,164,88,.13)" stroke="rgba(224,164,88,.45)" stroke-dasharray="3 3"/>`;
  // position boxes
  s += `<rect x="${x0}" y="${Y(Math.max(ex.entry, ex.target))}" width="${x1 - x0}" height="${Math.abs(Y(ex.entry) - Y(ex.target))}" fill="rgba(143,184,154,.14)"/>`;
  s += `<rect x="${x0}" y="${Y(Math.max(ex.entry, ex.stop))}" width="${x1 - x0}" height="${Math.abs(Y(ex.entry) - Y(ex.stop))}" fill="rgba(239,75,75,.15)"/>`;
  // leg line A -> B
  s += `<line x1="${X(ex.iA)}" y1="${Y(ex.A)}" x2="${X(ex.iB)}" y2="${Y(ex.B)}" stroke="#5a8cff" stroke-width="1.6" stroke-dasharray="6 4"/>`;
  // horizontal levels + right labels (de-overlapped)
  const labs = [];
  const lvl = (v, c, label, dash, from = L) => { s += `<line x1="${from}" x2="${W - R}" y1="${Y(v)}" y2="${Y(v)}" stroke="${c}" stroke-width="1" ${dash ? 'stroke-dasharray="4 4"' : ""}/>`; labs.push({ y: Y(v), c, l: `${label} ${fmt(v)}` }); };
  lvl(ex.A, "var(--fg-2)", "A", true); lvl(ex.B, "var(--fg-2)", "B", true);
  lvl(ex.target, "#8fb89a", "יעד", false, x0); lvl(ex.entry, "var(--fg)", "כניסה", false, x0); lvl(ex.stop, "#e74747", "סטופ", false, x0);
  labs.push({ y: (Y(ex.f62) + Y(ex.f79)) / 2, c: "#e0a458", l: "OTE 0.62–0.79" });
  labs.sort((a, b) => a.y - b.y);
  for (let k = 1; k < labs.length; k++) labs[k].y = Math.max(labs[k].y, labs[k - 1].y + 14);
  for (let k = labs.length - 1, lim = H - B; k >= 0; k--) { labs[k].y = Math.min(labs[k].y, lim); lim = labs[k].y - 14; }
  // candles
  ex.bars.forEach((b, i) => {
    const [, o, h, l, c] = b, oo = Math.min(Math.max(o, l), h), col = c >= oo ? "#d9d9d9" : "#e74747", x = X(i);
    s += `<line x1="${x}" x2="${x}" y1="${Y(h)}" y2="${Y(l)}" stroke="${col}" stroke-width="1"/>`;
    s += `<rect x="${x - bw / 2}" y="${Y(Math.max(oo, c))}" width="${bw}" height="${Math.max(1, Math.abs(Y(oo) - Y(c)))}" fill="${c >= oo ? "transparent" : col}" stroke="${col}" stroke-width="1"/>`;
  });
  // markers
  const dot = (i, v, c) => `<circle cx="${X(i)}" cy="${Y(v)}" r="4.5" fill="${c}" stroke="var(--bg)" stroke-width="1.5"/>`;
  s += dot(ex.iA, ex.A, "#5a8cff") + dot(ex.iB, ex.B, "#5a8cff") + dot(ex.iIn, ex.entry, "var(--fg)") + dot(Math.min(ex.iOut, n - 1), ex.exit, ex.r > 0 ? "#8fb89a" : "#e74747");
  s += txt(X(ex.iA), Y(ex.A) + (up ? 18 : -10), "#5a8cff", "A", { anchor: "middle", w: 600 });
  s += txt(X(ex.iB), Y(ex.B) + (up ? -10 : 18), "#5a8cff", "B", { anchor: "middle", w: 600 });
  s += txt(Math.min(X(Math.min(ex.iOut, n - 1)), W - R - 30), Y(ex.exit) + (ex.r > 0 === up ? -12 : 20), ex.r > 0 ? "#8fb89a" : "#e74747", `${ex.r > 0 ? "+" : ""}${ex.r.toFixed(2)}R`, { anchor: "middle", w: 600, fs: 12 });
  // time axis
  const every = Math.max(1, Math.round(30 / ex.tf / 5) * 5) || 6;
  for (let i = 0; i < n; i += Math.max(6, every)) s += `<text x="${X(i)}" y="${H - 10}" fill="var(--muted)" font-size="10" text-anchor="middle" font-family="var(--mono)">${hm(ex.start + i * ex.tf)}</text>`;
  s += labs.map((a) => txt(W - R + 6, a.y + 4, a.c, a.l, { fs: 11 })).join("");
  return `<svg viewBox="0 0 ${W} ${H}" width="100%" role="img" aria-label="עסקת OTE אמיתית" style="display:block;direction:ltr">${s}</svg>`;
}

export function tradeStory(ex) {
  const side = ex.dir === 1 ? "לונג" : "שורט", move = ex.dir === 1 ? "עולה" : "יורדת";
  return [
    [ex.tA, `תחילת התנועה ב-${fmt(ex.A)} (נקודה A).`],
    [ex.tB, `התנועה ${move} עד ${fmt(ex.B)} (נקודה B) — ${fmt(ex.leg)} נק', מעל סף 0.25%.`],
    [ex.tIn, `המחיר מתקן לתוך ה-OTE ועובר את 0.705 (${fmt(ex.entry)}) ב-2 טיקים → ${side}.`],
    ["", `סטופ ${fmt(ex.stop)} — סיכון ${fmt(ex.risk)} נק' = 1R. יעד ${fmt(ex.target)} (B + 27%).`],
    [ex.tOut, `יציאה ב-${fmt(ex.exit)} אחרי ${ex.minutes} דקות → ${ex.r > 0 ? "+" : ""}${ex.r.toFixed(2)}R אחרי עמלה.`],
  ];
}

export function yearBars(years) {
  const W = 520, H = 190, L = 8, R = 8, T = 18, B = 26, n = years.length, step = (W - L - R) / n;
  const mx = Math.max(...years.map(([, v]) => Math.abs(v))), Y0 = T + (H - T - B) * (mx / (2 * mx)), sc = (H - T - B) / (2 * mx);
  let s = `<line x1="${L}" x2="${W - R}" y1="${Y0}" y2="${Y0}" stroke="var(--border-strong)"/>`;
  years.forEach(([y, v], i) => {
    const x = L + i * step + step * 0.22, w = step * 0.56, h = Math.abs(v) * sc, c = v >= 0 ? "#8fb89a" : "#e74747";
    s += `<rect x="${x}" y="${v >= 0 ? Y0 - h : Y0}" width="${w}" height="${Math.max(1, h)}" rx="3" fill="${c}" opacity=".85"/>`;
    s += `<text x="${x + w / 2}" y="${v >= 0 ? Y0 - h - 5 : Y0 + h + 13}" fill="${c}" font-size="11" text-anchor="middle" font-family="var(--mono)">${v > 0 ? "+" : ""}${v}R</text>`;
    s += `<text x="${x + w / 2}" y="${H - 6}" fill="var(--muted)" font-size="10.5" text-anchor="middle" font-family="var(--mono)">${y}</text>`;
  });
  return `<svg viewBox="0 0 ${W} ${H}" width="100%" role="img" aria-label="R לפי שנה" style="display:block;direction:ltr">${s}</svg>`;
}

export function hourBars(hours) {
  const W = 520, H = 210, L = 128, R = 96, T = 14, rowH = (H - T - 16) / hours.length;
  const mx = Math.max(...hours.flatMap((h) => [Math.abs(h.a[0]), Math.abs(h.b[0])])), X0 = L + (W - L - R) * 0.18, sc = (W - R - X0) / mx;
  let s = `<line x1="${X0}" x2="${X0}" y1="${T}" y2="${H - 16}" stroke="var(--border-strong)"/>`;
  hours.forEach((h, i) => {
    const y = T + i * rowH;
    s += `<text x="${L - 10}" y="${y + rowH / 2 + 4}" fill="var(--fg-2)" font-size="11" text-anchor="end" font-family="var(--mono)">${h.win}</text>`;
    [[h.a, 0, "rgba(255,255,255,.55)"], [h.b, 1, "#8fb89a"]].forEach(([v, k, c]) => {
      const w = Math.abs(v[0]) * sc, yy = y + 6 + k * (rowH / 2 - 4), bh = rowH / 2 - 8;
      s += `<rect x="${v[0] >= 0 ? X0 : X0 - w}" y="${yy}" width="${Math.max(1, w)}" height="${bh}" rx="2" fill="${v[0] >= 0 ? c : "#e74747"}" opacity=".85"/>`;
      s += `<text x="${(v[0] >= 0 ? X0 + w : X0) + 5}" y="${yy + bh - 1}" fill="var(--fg-2)" font-size="10" font-family="var(--mono)">${v[0] > 0 ? "+" : ""}${v[0].toFixed(2)} · t ${v[1].toFixed(1)}</text>`;
    });
  });
  return `<svg viewBox="0 0 ${W} ${H}" width="100%" role="img" aria-label="R ליום לפי שעה" style="display:block;direction:ltr">${s}</svg>`;
}
