// The Algo: a fund-style page. Every number comes from research/lab/book.json (the combined book) and algo.json (the NQ
// leg in dollars). The hero surface is the book's real month-by-month returns in 3D.
import { api } from "../api.js";
import { esc } from "../util.js";
import { state } from "../state.js";

const usd = (v, sign = false) => (v == null ? "—" : `${v < 0 ? "−" : sign && v > 0 ? "+" : ""}$${Math.abs(Math.round(v)).toLocaleString("en-US")}`);
const k = (v) => (v == null ? "" : `${v < 0 ? "−" : "+"}$${Math.abs(v) < 1000 ? Math.round(Math.abs(v)) : (Math.abs(v) / 1000).toFixed(Math.abs(v) >= 100000 ? 0 : 1) + "k"}`);
const num = (v, d = 2) => (v == null || Number.isNaN(v) ? "—" : Number(v).toFixed(d));
const sg = (v, d = 1) => (v == null ? "—" : `${v > 0 ? "+" : v < 0 ? "−" : ""}${Math.abs(v).toFixed(d)}`);
const pct = (v, d = 1) => (v == null ? "—" : `${Number(v).toFixed(d)}%`);
const nice = (a, b, n) => { const raw = (b - a) / n || 1, mag = Math.pow(10, Math.floor(Math.log10(raw))), st = [1, 2, 2.5, 5, 10].map((m) => m * mag).find((x) => x >= raw) || raw; const o = []; for (let v = Math.ceil(a / st) * st; v <= b + 1e-9; v += st) o.push(v); return o; };
const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const pill = (t) => `<span class="al-pill">${t}</span>`;
const q = (arr, p) => { const s = [...arr].sort((a, b) => a - b); return s[Math.min(s.length - 1, Math.max(0, Math.round(p * (s.length - 1))))]; };

// ------------------------------------------------------------------ logos (markets: images we ship; others: simple glyphs)
const LOGO = {
  nq: `<img src="img/markets/nasdaq.png" alt="">`, es: `<img src="img/markets/sp500.png" alt="">`, gold: `<img src="img/markets/gold.png" alt="">`, fx: `<img src="img/markets/fx.png" alt="">`,
  btc: `<svg viewBox="0 0 32 32"><circle cx="16" cy="16" r="16" fill="#f7931a"/><text x="16" y="22" text-anchor="middle" font-size="17" font-weight="700" fill="#fff" font-family="Arial">₿</text></svg>`,
  eth: `<svg viewBox="0 0 32 32"><circle cx="16" cy="16" r="16" fill="#627eea"/><path d="M16 5v8.2l6.9 3.1z" fill="#fff" opacity=".6"/><path d="M16 5L9.1 16.3l6.9-3.1z" fill="#fff"/><path d="M16 21.6V27l6.9-9.6z" fill="#fff" opacity=".6"/><path d="M16 27v-5.4l-6.9-4.2z" fill="#fff"/><path d="M16 20.3l6.9-4-6.9-3.1z" fill="#fff" opacity=".2"/><path d="M9.1 16.3l6.9 4v-7.1z" fill="#fff" opacity=".6"/></svg>`,
  claude: `<svg viewBox="0 0 32 32"><rect width="32" height="32" rx="8" fill="#d97757"/><g stroke="#fff" stroke-width="2.4" stroke-linecap="round">${[0, 30, 60, 90, 120, 150].map((a) => `<line x1="${16 - 9 * Math.cos(a * Math.PI / 180)}" y1="${16 - 9 * Math.sin(a * Math.PI / 180)}" x2="${16 + 9 * Math.cos(a * Math.PI / 180)}" y2="${16 + 9 * Math.sin(a * Math.PI / 180)}"/>`).join("")}</g></svg>`,
  python: `<svg viewBox="0 0 32 32"><rect width="32" height="32" rx="8" fill="#1e1e22"/><path d="M15.8 5c-5 0-4.7 2.2-4.7 2.2v2.3h4.8v.7H9.2S6 9.8 6 15s2.8 5 2.8 5h1.7v-2.4s-.1-2.8 2.8-2.8h4.7s2.7 0 2.7-2.6V8.3S21.1 5 15.8 5z" fill="#4b8bbe"/><path d="M16.2 27c5 0 4.7-2.2 4.7-2.2v-2.3h-4.8v-.7h6.7S26 22.2 26 17s-2.8-5-2.8-5h-1.7v2.4s.1 2.8-2.8 2.8h-4.7s-2.7 0-2.7 2.6v3.9S10.9 27 16.2 27z" fill="#ffd43b"/></svg>`,
  data: `<svg viewBox="0 0 32 32"><rect width="32" height="32" rx="8" fill="#1e1e22"/><ellipse cx="16" cy="10" rx="8" ry="3" fill="none" stroke="#8fb89a" stroke-width="2"/><path d="M8 10v12c0 1.7 3.6 3 8 3s8-1.3 8-3V10M8 16c0 1.7 3.6 3 8 3s8-1.3 8-3" fill="none" stroke="#8fb89a" stroke-width="2"/></svg>`,
  dice: `<svg viewBox="0 0 32 32"><rect width="32" height="32" rx="8" fill="#1e1e22"/><rect x="8" y="8" width="16" height="16" rx="3" fill="none" stroke="#e0a458" stroke-width="2"/><circle cx="12.5" cy="12.5" r="1.6" fill="#e0a458"/><circle cx="19.5" cy="19.5" r="1.6" fill="#e0a458"/><circle cx="16" cy="16" r="1.6" fill="#e0a458"/></svg>`,
  web: `<svg viewBox="0 0 32 32"><rect width="32" height="32" rx="8" fill="#1e1e22"/><path d="M16 25s-8-5-8-10.5A4.5 4.5 0 0 1 16 12a4.5 4.5 0 0 1 8 2.5C24 20 16 25 16 25z" fill="#ef4b4b"/></svg>`,
  tv: `<svg viewBox="0 0 32 32"><rect width="32" height="32" rx="8" fill="#1e1e22"/><path d="M7 11h9v3h-3v9h-3v-9H7zM18 11h3l2.2 7 2.2-7h3l-3.8 12h-2.8z" fill="#f4f4f5"/></svg>`,
};
const logo = (key, cls = "") => `<span class="al-logo ${cls}">${LOGO[key] || ""}</span>`;

// ------------------------------------------------------------------ hero: the book's months as a 3D heat surface
function surface(canvas, months) {
  const ys = Object.keys(months).sort(), R = ys.length, C = 12;
  const raw = ys.map((y) => months[y]); const flat = raw.flat(), mx = Math.max(...flat.map(Math.abs), 1);
  const up = 4, NR = (R - 1) * up + 1, NC = (C - 1) * up + 1;                         // bilinear upsampling = a smooth surface
  const Z = Array.from({ length: NR }, (_, i) => Array.from({ length: NC }, (_, j) => {
    const a = i / up, b = j / up, i0 = Math.floor(a), j0 = Math.floor(b), i1 = Math.min(R - 1, i0 + 1), j1 = Math.min(C - 1, j0 + 1), fa = a - i0, fb = b - j0;
    return ((raw[i0][j0] * (1 - fb) + raw[i0][j1] * fb) * (1 - fa) + (raw[i1][j0] * (1 - fb) + raw[i1][j1] * fb) * fa) / mx;
  }));
  const ctx = canvas.getContext("2d"); let raf = 0, t0 = performance.now(), alive = true;
  const color = (z) => { const v = Math.max(-1, Math.min(1, z));
    if (v >= 0) { const t = v; return `rgba(${Math.round(60 + 195 * t)},${Math.round(60 + 160 * t * t)},${Math.round(64 + 150 * t * t)},${0.55 + 0.4 * t})`; }
    const t = -v; return `rgba(${Math.round(60 + 170 * t)},${Math.round(60 - 20 * t)},${Math.round(64 - 20 * t)},${0.55 + 0.35 * t})`; };
  const draw = (now) => {
    if (!alive) return;
    const dpr = window.devicePixelRatio || 1, W = canvas.clientWidth, Hh = canvas.clientHeight;
    if (canvas.width !== Math.round(W * dpr)) { canvas.width = Math.round(W * dpr); canvas.height = Math.round(Hh * dpr); }
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0); ctx.clearRect(0, 0, W, Hh);
    const ang = -0.62 + Math.sin((now - t0) / 9000) * 0.18, ca = Math.cos(ang), sa = Math.sin(ang), tilt = 0.52;
    const sx = W / 30, h = Hh * 0.22, cx = W / 2, cy = Hh * 0.44;
    const P = (i, j) => { const x = (j / (NC - 1) - 0.5) * 22, y = (i / (NR - 1) - 0.5) * 22, xr = x * ca - y * sa, yr = x * sa + y * ca;
      return [cx + xr * sx, cy + yr * sx * tilt - Z[i][j] * h, yr]; };
    const quads = [];
    for (let i = 0; i < NR - 1; i++) for (let j = 0; j < NC - 1; j++) {
      const a = P(i, j), b = P(i, j + 1), c = P(i + 1, j + 1), d = P(i + 1, j); quads.push([a[2] + b[2] + c[2] + d[2], a, b, c, d, (Z[i][j] + Z[i + 1][j + 1]) / 2]);
    }
    quads.sort((p, r) => p[0] - r[0]);
    for (const [, a, b, c, d, z] of quads) {
      ctx.beginPath(); ctx.moveTo(a[0], a[1]); ctx.lineTo(b[0], b[1]); ctx.lineTo(c[0], c[1]); ctx.lineTo(d[0], d[1]); ctx.closePath();
      ctx.fillStyle = color(z); ctx.fill(); ctx.strokeStyle = "rgba(255,255,255,.07)"; ctx.lineWidth = 0.6; ctx.stroke();
    }
    raf = requestAnimationFrame(draw);
  };
  raf = requestAnimationFrame(draw);
  return () => { alive = false; cancelAnimationFrame(raf); };
}

// ------------------------------------------------------------------ charts
function lineChart(series, { W = 1000, H = 260, fmtY = (v) => v, labels = [], shadeFrom = null, zero = true, area = null } = {}) {
  const L = 56, R = labels.length ? 110 : 14, T = 14, B = 26, all = series.flatMap((s) => s.pts.map((p) => p[1]));
  const xs = series[0].pts.map((p) => p[0]), x0 = xs[0], x1 = xs[xs.length - 1];
  let mn = Math.min(...all, zero ? 0 : Infinity), mx = Math.max(...all, zero ? 0 : -Infinity); if (mn === mx) mx = mn + 1;
  const X = (t) => L + ((t - x0) / (x1 - x0 || 1)) * (W - L - R), Y = (v) => T + (1 - (v - mn) / (mx - mn)) * (H - T - B);
  const grid = nice(mn, mx, 4).map((v) => `<line x1="${L}" x2="${W - R}" y1="${Y(v)}" y2="${Y(v)}" class="al-grid"/><text x="${L - 8}" y="${Y(v) + 4}" text-anchor="end" class="al-tick">${fmtY(v)}</text>`).join("");
  const y0 = new Date(x0).getFullYear(), y1 = new Date(x1).getFullYear(), step = y1 - y0 > 8 ? 2 : 1;
  const yt = Array.from({ length: y1 - y0 + 1 }, (_, i) => y0 + i).filter((y) => (y - y0) % step === 0).map((y) => { const t = new Date(`${y}-01-01`).getTime(); return t < x0 ? "" : `<text x="${X(t)}" y="${H - 6}" class="al-tick" text-anchor="middle">${y}</text>`; }).join("");
  const shade = shadeFrom ? `<rect x="${X(shadeFrom)}" y="${T}" width="${W - R - X(shadeFrom)}" height="${H - T - B}" class="al-oos-shade"/>` : "";
  const ar = area ? `<path class="${area.cls}" d="M${X(x0)},${Y(0)}${area.pts.map((p) => `L${X(p[0]).toFixed(1)},${Y(p[1]).toFixed(1)}`).join("")}L${X(x1)},${Y(0)}Z"/>` : "";
  const ends = series.map((s, j) => ({ j, y: Y(s.pts[s.pts.length - 1][1]) + 4 })).sort((a, b) => a.y - b.y);
  for (let i = 1; i < ends.length; i++) if (ends[i].y - ends[i - 1].y < 15) ends[i].y = ends[i - 1].y + 15;
  const ly = Object.fromEntries(ends.map((e) => [e.j, e.y]));
  const paths = series.map((s, j) => `<path class="${s.cls}" d="${s.pts.map((p, i) => `${i ? "L" : "M"}${X(p[0]).toFixed(1)},${Y(p[1]).toFixed(1)}`).join("")}"/>${labels[j] ? `<text x="${W - R + 8}" y="${ly[j]}" class="al-lbl ${s.cls}-t">${labels[j]}</text>` : ""}`).join("");
  return `<svg viewBox="0 0 ${W} ${H}" class="al-svg">${shade}${grid}${ar}${paths}${yt}</svg>`;
}

function hist(values, marks, { H = 200, fmt = (v) => v, bins = 40 } = {}) {
  const W = 1000, L = 14, R = 14, T = 26, B = 26, mn = Math.min(...values), mx = Math.max(...values), w = (mx - mn) / bins || 1;
  const cnt = Array(bins).fill(0); values.forEach((v) => cnt[Math.min(bins - 1, Math.floor((v - mn) / w))]++);
  const cm = Math.max(...cnt), X = (v) => L + ((v - mn) / (mx - mn || 1)) * (W - L - R), bw = (W - L - R) / bins;
  const bars = cnt.map((c, i) => { const v = mn + (i + 0.5) * w, h = (c / cm) * (H - T - B); return `<rect x="${L + i * bw + 1}" y="${H - B - h}" width="${bw - 2}" height="${h}" rx="2" class="${v < 0 ? "al-h-neg" : "al-h-pos"}"/>`; }).join("");
  const mk = marks.map((m) => `<line x1="${X(m.v)}" x2="${X(m.v)}" y1="${T - 6}" y2="${H - B}" class="${m.cls}"/><text x="${X(m.v)}" y="${T - 10}" text-anchor="middle" class="al-tick">${m.label} ${fmt(m.v)}</text>`).join("");
  const ax = nice(mn, mx, 6).map((v) => `<text x="${X(v)}" y="${H - 6}" text-anchor="middle" class="al-tick">${fmt(v)}</text>`).join("");
  return `<svg viewBox="0 0 ${W} ${H}" class="al-svg"><line x1="${L}" x2="${W - R}" y1="${H - B}" y2="${H - B}" class="al-axis"/>${bars}${mk}${ax}</svg>`;
}

// Monte Carlo: 1-year paths bootstrapped from the book's real days (5-day blocks keep short streaks)
function monteCarlo(daily, nDays, runs = 2000, horizon = 252) {
  const r = daily.r, zeros = Math.max(0, nDays - r.length), pool = r.concat(Array(zeros).fill(0)), n = pool.length;
  let seed = 7; const rnd = () => { seed = (seed * 1664525 + 1013904223) % 4294967296; return seed / 4294967296; };
  const ends = [], dds = [], paths = Array.from({ length: horizon + 1 }, () => []);
  for (let s = 0; s < runs; s++) {
    let eq = 0, peak = 0, dd = 0, d = 0; paths[0].push(0);
    while (d < horizon) { const st = Math.floor(rnd() * (n - 5)); for (let b = 0; b < 5 && d < horizon; b++, d++) { eq += pool[st + b]; peak = Math.max(peak, eq); dd = Math.min(dd, eq - peak); paths[d + 1].push(eq); } }
    ends.push(eq); dds.push(dd);
  }
  const band = (p) => paths.map((a, i) => [i, q(a, p)]);
  return { ends, dds, bands: { p5: band(0.05), p25: band(0.25), p50: band(0.5), p75: band(0.75), p95: band(0.95) } };
}

function fan(mc, scale, unit) {
  const W = 1000, H = 300, L = 56, R = 150, T = 14, B = 26, b = mc.bands, all = [...b.p5, ...b.p95].map((p) => p[1] * scale);
  const mn = Math.min(0, ...all), mx = Math.max(...all), n = b.p50.length - 1;
  const X = (i) => L + (i / n) * (W - L - R), Y = (v) => T + (1 - (v * scale - mn) / (mx - mn || 1)) * (H - T - B);
  const ribbon = (lo, hi, cls) => `<path class="${cls}" d="M${lo.map((p) => `${X(p[0])},${Y(p[1])}`).join("L")}L${[...hi].reverse().map((p) => `${X(p[0])},${Y(p[1])}`).join("L")}Z"/>`;
  const grid = nice(mn, mx, 4).map((v) => `<line x1="${L}" x2="${W - R}" y1="${Y(v / scale)}" y2="${Y(v / scale)}" class="al-grid"/><text x="${L - 8}" y="${Y(v / scale) + 4}" text-anchor="end" class="al-tick">${sg(v, 0)}${unit}</text>`).join("");
  const med = `<path class="al-fan-med" d="M${b.p50.map((p) => `${X(p[0])},${Y(p[1])}`).join("L")}"/>`;
  const lab = (p, t) => `<text x="${W - R + 8}" y="${Y(p[p.length - 1][1]) + 4}" class="al-tick">${t} ${sg(p[p.length - 1][1] * scale, 1)}${unit}</text>`;
  const mt = [0, 63, 126, 189, 252].map((i, j) => `<text x="${X(i)}" y="${H - 6}" text-anchor="middle" class="al-tick">${["start", "3 mo", "6 mo", "9 mo", "1 yr"][j]}</text>`).join("");
  return `<svg viewBox="0 0 ${W} ${H}" class="al-svg">${grid}${ribbon(b.p5, b.p95, "al-fan-o")}${ribbon(b.p25, b.p75, "al-fan-i")}${med}${lab(b.p95, "best 5%")}${lab(b.p50, "typical")}${lab(b.p5, "worst 5%")}${mt}</svg>`;
}

function heat(months, fmt) {
  const ys = Object.keys(months).sort(), m = Math.max(...ys.flatMap((y) => months[y]).filter((v) => v != null).map(Math.abs), 1);
  const cell = (v) => (v == null ? `<td class="al-mc empty"></td>` : `<td class="al-mc ${v >= 0 ? "pos" : "neg"}" style="--a:${(Math.min(1, Math.abs(v) / m) * 0.6 + 0.07).toFixed(2)}">${fmt(v)}</td>`);
  return `<div class="al-scroll"><table class="al-mgrid"><thead><tr><th></th>${MONTHS.map((x) => `<th>${x}</th>`).join("")}<th>Year</th></tr></thead><tbody>
    ${ys.map((y) => { const t = months[y].reduce((a, v) => a + (v || 0), 0); return `<tr><th>${y}</th>${months[y].map(cell).join("")}<td class="al-ytot ${t >= 0 ? "pos" : "neg"}">${fmt(t)}</td></tr>`; }).join("")}</tbody></table></div>`;
}

const kpis = (items, cls = "") => `<div class="al-kpis ${cls}">${items.map(([v, l, c]) => `<div><b class="${c || ""}">${v}</b><span>${l}</span></div>`).join("")}</div>`;

// ------------------------------------------------------------------ page
export default async function algo(main) {
  let A = {}; try { A = await api.algo(); } catch { A = {}; }
  const B = A.book, ok = !!A.all, a = A.all || {}, o = A.oos || {}, i = A.is_ || {};
  const T = (d) => new Date(d).getTime();
  let mc = null; if (B?.daily) mc = monteCarlo(B.daily, B.daily.n_days);
  const bs = B?.book;

  main.innerHTML = `
  <div class="al">
    <section class="al-hero">
      <div class="al-glow" aria-hidden="true"></div>
      <div class="al-kicker">OUR ALGO · NASDAQ FUTURES + YEN · INTRADAY</div>
      <h1>The Algo.</h1>
      <p class="al-lede">Two proven edges that almost never move together. One book.</p>
      <div class="al-surface-wrap"><canvas class="al-surface" aria-label="The book's monthly returns, 2012–2026, as a 3D surface"></canvas>
        <span class="al-surface-cap mono">monthly returns 2012–2026 · height = profit</span></div>
      ${bs ? kpis([[num(bs.all.sharpe), "Sharpe, 15 years"], [`${bs.all.years_pos}/${bs.all.years}`, "profitable years"], [num(B.corr), "leg correlation"], [ok ? usd(a.net) : "—", "NQ leg, 1 NQ, net"]], "al-kpis4 al-hero-kpis") : ""}
      <div class="al-markets">
        <span class="al-mkt on">${logo("nq")}Nasdaq-100</span><span class="al-mkt on">${logo("fx")}USD/JPY · EUR/JPY · GBP/JPY</span>
        <span class="al-mkt">${logo("es")}S&amp;P 500</span><span class="al-mkt">${logo("gold")}Gold</span><span class="al-mkt">${logo("btc")}Bitcoin</span><span class="al-mkt">${logo("eth")}Ethereum</span>
        <small>bright = in the book · dim = researched</small>
      </div>
    </section>

    ${B ? `
    <section class="al-sec">
      ${pill("THE BOOK")}<h2>Everything that works.</h2>
      <div class="al-legs">
        ${B.legs.map((l) => { const s = B.leg_stats[l.id], c = B.curve; const pts = c.map((r) => [T(r[0]), r[B.curve_keys.indexOf(l.id) + 1]]);
          return `<div class="al-card al-leg"><div class="al-leg-h">${logo(l.id === "rdm" ? "nq" : "fx", "lg")}<div><b>${esc(l.name)}</b><small>${Math.round(l.weight * 100)}% of the risk</small></div></div>
            ${lineChart([{ pts, cls: l.id === "rdm" ? "al-l-rdm" : "al-l-gt" }], { W: 520, H: 200, fmtY: (v) => `${Math.round(v)}R` })}
            <div class="al-mini"><div><b>${num(s.all.sharpe)}</b><span>Sharpe</span></div><div><b>${num(s.oos.sharpe)}</b><span>2020–26</span></div><div><b>${s.all.years_pos}/${s.all.years}</b><span>years +</span></div><div><b>${num(s.all.maxdd, 0)}R</b><span>max DD</span></div></div></div>`; }).join("")}
        <div class="al-card al-leg al-corr"><div class="al-cap">CORRELATION</div><div class="al-corr-n">${num(B.corr)}</div><p>RDM vs Gotobi, daily. 0 = unrelated.</p>
          <div class="al-mini"><div><b>${num(bs.all.sharpe)}</b><span>book Sharpe</span></div><div><b>${num(bs.oos.sharpe)}</b><span>2020–26</span></div></div></div>
      </div>
      <div class="al-card"><div class="al-cap">CUMULATIVE, BOOK R</div>${lineChart([0, 1, 2].map((j) => ({ pts: B.curve.map((r) => [T(r[0]), r[j + 1]]), cls: ["al-l-book", "al-l-rdm", "al-l-gt"][j] })), { H: 300, fmtY: (v) => `${Math.round(v)}R`, labels: ["Book", "RDM", "Gotobi"] })}</div>
    </section>

    ${mc ? (() => {
      const e = mc.ends, med = q(e, 0.5), p5 = q(e, 0.05), p95 = q(e, 0.95), pos = (100 * e.filter((v) => v > 0).length) / e.length, dd95 = q(mc.dds, 0.05);
      return `<section class="al-sec">
      ${pill("SIMULATION")}<h2>The next 12 months, 2,000 times.</h2>
      ${kpis([[pct(pos, 0), "years that end up"], [sg(med, 0) + "R", "typical year"], [sg(p5, 0) + "R", "bad year (5%)"], [sg(dd95, 0) + "R", "deep drawdown (95%)"]], "al-kpis4")}
      <div class="al-card" style="margin-top:22px"><div class="al-cap">EVERY PATH, ONE YEAR AHEAD</div>${fan(mc, 1, "R")}</div>
      <div class="al-card"><div class="al-cap">WHERE A YEAR ENDS</div>${hist(e, [{ v: p5, label: "5%", cls: "al-mk-lo" }, { v: med, label: "typical", cls: "al-mk-mid" }, { v: p95, label: "95%", cls: "al-mk-hi" }], { fmt: (v) => `${sg(v, 0)}R` })}
        <p class="al-note">Bootstrap of the book's real days (5-day blocks), 2012–2026. 1R ≈ 1 average day's swing.</p></div>
    </section>`; })() : ""}

    <section class="al-sec">
      ${pill("RISK")}<h2>How deep it gets.</h2>
      ${(() => { const c = B.curve; let pk = -1e9; const dd = c.map((r) => { pk = Math.max(pk, r[1]); return [T(r[0]), r[1] - pk]; });
        const rs = [], d = B.daily, dates = d.dates.map(T), r = d.r; let j0 = 0, sum = 0, sq = 0;
        for (let j = 0; j < r.length; j++) { sum += r[j]; sq += r[j] * r[j]; while (dates[j] - dates[j0] > 365 * 864e5) { sum -= r[j0]; sq -= r[j0] * r[j0]; j0++; } const n = 252, m = sum / n, v = sq / n - m * m; if (j % 5 === 0 && dates[j] - dates[0] > 365 * 864e5) rs.push([dates[j], v > 0 ? (m / Math.sqrt(v)) * Math.sqrt(252) : 0]); }
        return `<div class="al-two">
          <div class="al-card"><div class="al-cap">DRAWDOWN FROM THE LAST HIGH</div>${lineChart([{ pts: dd, cls: "al-l-dd" }], { W: 620, H: 300, fmtY: (v) => `${Math.round(v)}R`, area: { pts: dd, cls: "al-dd" } })}</div>
          <div class="al-card"><div class="al-cap">ROLLING 1-YEAR SHARPE</div>${lineChart([{ pts: rs, cls: "al-l-book" }], { W: 620, H: 300, fmtY: (v) => num(v, 1) })}</div></div>`; })()}
    </section>

    <section class="al-sec">
      ${pill("EVERY MONTH")}<h2>Red ones included.</h2>
      <div class="al-card">${heat(B.months, (v) => `${sg(v, 0)}R`)}<p class="al-note">${Object.values(B.months).flat().filter((v) => v < 0).length} red months of ${Object.values(B.months).flat().filter((v) => v !== 0).length}. Book R.</p></div>
    </section>` : ""}

    ${ok ? `
    <section class="al-sec">
      ${pill("THE NQ LEG · IN DOLLARS")}<h2>1 NQ contract.</h2>
      ${kpis([[usd(a.net), "net, 2012–2026"], [num(a.pf), "profit factor"], [pct(a.win), "win rate"], [usd(a.maxdd), "deepest drawdown"]], "al-kpis4")}
      <div class="al-card" style="margin-top:22px"><div class="al-cap">EQUITY AND DRAWDOWN</div>${lineChart([{ pts: A.curve.map((c) => [T(c[0]), c[1]]), cls: "al-l-book" }], { H: 260, fmtY: (v) => k(v).replace("+", ""), shadeFrom: T("2020-01-01") })}
        ${lineChart([{ pts: A.curve.map((c) => [T(c[0]), c[2]]), cls: "al-l-dd" }], { H: 120, fmtY: (v) => k(v).replace("+", ""), area: { pts: A.curve.map((c) => [T(c[0]), c[2]]), cls: "al-dd" } })}</div>
      <div class="al-card"><div class="al-scroll"><table class="al-table"><thead><tr><th>YEAR</th><th>TRADES</th><th>NET</th><th>WON</th><th>PF</th><th>DEEPEST DD</th></tr></thead><tbody>
        ${A.years.map((y) => `<tr><td>${y.year}</td><td>${y.trades}</td><td class="${y.net < 0 ? "neg" : ""}">${usd(y.net)}</td><td>${pct(y.win)}</td><td>${num(y.pf)}</td><td>${usd(y.maxdd)}</td></tr>`).join("")}</tbody></table></div></div>
      <div class="al-card"><div class="al-scroll"><table class="al-table al-metrics"><thead><tr><th></th><th>2012–19</th><th>2020–26</th><th>ALL</th></tr></thead><tbody>
        ${[["Avg win / loss", (x) => `${usd(x.avg_win)} / ${usd(x.avg_loss)}`], ["Payoff", (x) => num(x.payoff)], ["Sharpe", (x) => num(x.sharpe)], ["t", (x) => num(x.t)], ["Stops hit", (x) => x.stops], ["Longest under water", (x) => `${x.underwater} days`]]
          .map(([n, f]) => `<tr><td>${n}</td><td class="muted">${f(i)}</td><td class="strong">${f(o)}</td><td class="muted">${f(a)}</td></tr>`).join("")}</tbody></table></div></div>
    </section>` : ""}

    <section class="al-sec">
      ${pill("HOW IT HAPPENS")}<h2>From raw ticks to one book.</h2>
      <div class="al-flow">
        ${[["data", "Data", "Databento CME · Dukascopy · Binance"], ["python", "Research", "Python engines, unit tests, 15 years"], ["claude", "Claude Code", "builds, tests and audits every idea"],
           ["dice", "Nulls", "shuffled twins, placebo zones, 1,000 permutations"], ["web", "Edge Lab", "every result, live and dead"], ["tv", "Execution", "TradingView / NinjaTrader · paper next"]]
          .map(([ic, t, s], j) => `<div class="al-step">${logo(ic, "lg")}<b>${t}</b><small>${s}</small>${j < 5 ? '<i class="al-arrow">→</i>' : ""}</div>`).join("")}
      </div>
      <div class="al-stats-row">
        ${kpis([["17.6M", "theories screened"], ["2", "edges in the book"], ["22", "strategies in the graveyard"], ["p 0.004", "RDM vs shuffled days"]], "al-kpis4")}
      </div>
      <p class="al-note">Not a blind test: the RDM family was found on data to 2021 and its stop was picked on all years. Paper trading is the next proof.</p>
    </section>
  </div>`;

  const cv = main.querySelector(".al-surface"); const stop = B?.months && cv ? surface(cv, B.months) : null;
  state.context = bs ? `The Algo: book RDM + Gotobi, Sharpe ${bs.all.sharpe}, ${bs.all.years_pos}/${bs.all.years} years, corr ${B.corr}.` : "The Algo page.";
  return () => stop?.();
}

// shared with the AVP Pierce page (views/avp.js)
export { surface, lineChart, hist, fan, heat, kpis, logo, pill };
