// The Algo: the live book. Every number comes from data/algo_book.json (research/prop/algo_book.py; falls back to algo3.json);
// nothing is hard-coded. The hero surface is the book's real month-by-month returns in 3D.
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
  tv: `<img src="img/brands/tradingview.png" alt="TradingView">`,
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
  const cssRgb = (n, d) => { const v = getComputedStyle(document.documentElement).getPropertyValue(n).split(",").map(Number); return v.length === 3 && v.every(Number.isFinite) ? v : d; };
  const GAIN = cssRgb("--gain-rgb", [143, 184, 154]), LOSS = cssRgb("--neg-rgb", [231, 71, 71]);         // the theme's gain / loss colours
  const still = window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
  const cam = { yaw: -0.7, pitch: 0.62, ty: 0, tp: 0 }, mouse = { x: 0, y: 0, on: false };
  const onMove = (e) => { const r = canvas.getBoundingClientRect(); mouse.x = (e.clientX - r.left) / r.width - 0.5; mouse.y = (e.clientY - r.top) / r.height - 0.5; mouse.on = true; };
  const onLeave = () => { mouse.on = false; };
  canvas.addEventListener("pointermove", onMove); canvas.addEventListener("pointerleave", onLeave);
  const L = (() => { const v = [-0.45, -0.55, 0.7], n = Math.hypot(...v); return v.map((x) => x / n); })();
  const HV = (() => { const v = [L[0], L[1], L[2] + 1], n = Math.hypot(...v); return v.map((x) => x / n); })();
  const sparks = Array.from({ length: 40 }, () => ({ i: Math.random() * (NR - 1), j: Math.random() * (NC - 1), s: Math.random(), v: 0.15 + Math.random() * 0.35 }));
  const draw = (now) => {
    if (!alive) return;
    const t = still ? 0 : (now - t0) / 1000;
    const dpr = window.devicePixelRatio || 1, W = canvas.clientWidth, Hh = canvas.clientHeight;
    if (canvas.width !== Math.round(W * dpr)) { canvas.width = Math.round(W * dpr); canvas.height = Math.round(Hh * dpr); }
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0); ctx.clearRect(0, 0, W, Hh);
    cam.ty = -0.7 + t * 0.06 + (mouse.on ? mouse.x * 0.9 : 0); cam.tp = 0.62 + (mouse.on ? mouse.y * 0.35 : Math.sin(t * 0.4) * 0.05);
    cam.yaw += (cam.ty - cam.yaw) * 0.06; cam.pitch += (cam.tp - cam.pitch) * 0.06;
    const cy_ = Math.cos(cam.yaw), sy_ = Math.sin(cam.yaw), cp = Math.cos(cam.pitch), sp = Math.sin(cam.pitch);
    const S = 10, HZ = 1.7, D = 30, F = Math.min(W, Hh * 2.4) * 1.05;
    const scan = ((t * 0.12) % 1.3) - 0.15;                                  // a light that sweeps through the years
    const hgt = (i, j) => { const u = i / (NR - 1), w = j / (NC - 1); return Z[i][j] * HZ + Math.sin(u * 9 + w * 6 - t * 1.6) * 0.07 + Math.sin(w * 11 - t * 1.1) * 0.05; };
    const W3 = Array.from({ length: NR }, (_, i) => Array.from({ length: NC }, (_, j) => [(j / (NC - 1) - 0.5) * 2 * S, (i / (NR - 1) - 0.5) * 2 * S * 0.9, hgt(i, j)]));
    const proj = ([x, y, z]) => { const xr = x * cy_ - y * sy_, yr = x * sy_ + y * cy_;   // yaw
      const yv = yr * cp - z * sp, zv = yr * sp + z * cp;                                   // pitch (zv up, yv depth)
      const k = F / (D + yv); return [W / 2 + xr * k, Hh * 0.5 - zv * k + Hh * 0.05, yv]; };
    const P = W3.map((row) => row.map(proj));
    const quads = [];
    for (let i = 0; i < NR - 1; i++) for (let j = 0; j < NC - 1; j++) {
      const a = W3[i][j], b = W3[i][j + 1], d = W3[i + 1][j];
      const ux = b[0] - a[0], uy = b[1] - a[1], uz = b[2] - a[2], vx = d[0] - a[0], vy = d[1] - a[1], vz = d[2] - a[2];
      let nx = uy * vz - uz * vy, ny = uz * vx - ux * vz, nz = ux * vy - uy * vx; const nl = Math.hypot(nx, ny, nz) || 1; nx /= nl; ny /= nl; nz /= nl; if (nz < 0) { nx = -nx; ny = -ny; nz = -nz; }
      const diff = Math.max(0, nx * L[0] + ny * L[1] + nz * L[2]);
      const spec = Math.pow(Math.max(0, nx * HV[0] + ny * HV[1] + nz * HV[2]), 60) * 0.35 * Math.min(1, Math.abs(Z[i][j]) * 3);
      const pa = P[i][j], pb = P[i][j + 1], pc = P[i + 1][j + 1], pd = P[i + 1][j];
      quads.push([pa[2] + pb[2] + pc[2] + pd[2], pa, pb, pc, pd, (Z[i][j] + Z[i + 1][j + 1]) / 2, diff, spec, i / (NR - 1)]);
    }
    quads.sort((p, r) => r[0] - p[0]);
    for (const [, a, b, c, d, z, diff, spec, u] of quads) {
      const v = Math.max(-1, Math.min(1, z * 1.4)), sweep = Math.exp(-((u - scan) ** 2) / 0.004) * 0.55;
      const lit = 0.35 + diff * 0.6 + sweep;
      let r, g, bl;
      const C = v >= 0 ? GAIN : LOSS, k = Math.abs(v); r = 30 + (C[0] - 30) * k; g = 34 + (C[1] - 34) * k; bl = 40 + (C[2] - 40) * k;
            r = Math.min(255, r * lit + spec * 255); g = Math.min(255, g * lit + spec * 255); bl = Math.min(255, bl * lit + spec * 255);
      ctx.beginPath(); ctx.moveTo(a[0], a[1]); ctx.lineTo(b[0], b[1]); ctx.lineTo(c[0], c[1]); ctx.lineTo(d[0], d[1]); ctx.closePath();
      ctx.fillStyle = `rgb(${r | 0},${g | 0},${bl | 0})`; ctx.fill();
      ctx.strokeStyle = `rgba(255,255,255,${0.04 + sweep * 0.25})`; ctx.lineWidth = 0.5; ctx.stroke();
    }
    ctx.globalCompositeOperation = "lighter";                                 // rising sparks off the peaks
    for (const s of sparks) {
      if (!still) s.s += s.v * 0.016; if (s.s > 1) { s.s = 0; s.i = Math.random() * (NR - 1); s.j = Math.random() * (NC - 1); }
      const i = Math.round(s.i), j = Math.round(s.j), base = W3[i][j]; if (Z[i][j] < 0.15) continue;
      const p = proj([base[0], base[1], base[2] + s.s * 3]), al = Math.sin(s.s * Math.PI) * 0.8, rr = 1.2 + (1 - s.s) * 1.5;
      const gr = ctx.createRadialGradient(p[0], p[1], 0, p[0], p[1], rr * 4); gr.addColorStop(0, `rgba(${GAIN.join(",")},${al})`); gr.addColorStop(1, `rgba(${GAIN.join(",")},0)`);
      ctx.fillStyle = gr; ctx.beginPath(); ctx.arc(p[0], p[1], rr * 4, 0, 6.283); ctx.fill();
    }
    ctx.globalCompositeOperation = "source-over";
    raf = requestAnimationFrame(draw);
  };
  raf = requestAnimationFrame(draw);
  return () => { alive = false; cancelAnimationFrame(raf); canvas.removeEventListener("pointermove", onMove); canvas.removeEventListener("pointerleave", onLeave); };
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

// ------------------------------------------------------------------ v2 helpers
const NIL = "-";
const fR = (v) => (v == null ? NIL : `${sg(v, 1)}R`);
const tone = (v) => (v == null ? "" : v < 0 ? "neg" : v > 0 ? "pos" : "");
const $R = (v, sign = true) => (v == null ? `<span class="a2-usd">${NIL}</span>` : `<span class="a2-usd" data-r="${v}" data-sign="${sign ? 1 : 0}"></span>`);
const both = (v) => `<span class="a2-r ${tone(v)}">${fR(v)}</span>${$R(v)}`;
const badge = (ok) => (ok == null ? NIL : `<span class="a2-badge ${ok ? "ok" : "bad"}">${ok ? "PASS" : "FAIL"}</span>`);
const RISK_KEY = "edge.algo.risk", ACC_KEY = "edge.algo.account";
const stored = (key, def, min) => { try { const raw = localStorage.getItem(key), v = Number(raw); return raw != null && raw !== "" && Number.isFinite(v) && v >= min ? v : def; } catch { return def; } };

// equity curve with every drawdown shaded (the gap between the running high and the curve)
function equity(curve, mult, fmtY) {
  const W = 1000, H = 320, L = 64, R = 14, T = 14, B = 26;
  const pts = curve.map((c) => [new Date(c[0]).getTime(), c[1] * mult]);
  let pk = -Infinity; const peak = pts.map((p) => { pk = Math.max(pk, p[1]); return pk; });
  const vals = pts.map((p) => p[1]), mn = Math.min(0, ...vals), mx = Math.max(...vals, mn + 1), x0 = pts[0][0], x1 = pts[pts.length - 1][0];
  const X = (t) => L + ((t - x0) / (x1 - x0 || 1)) * (W - L - R), Y = (v) => T + (1 - (v - mn) / (mx - mn)) * (H - T - B);
  const grid = nice(mn, mx, 4).map((v) => `<line x1="${L}" x2="${W - R}" y1="${Y(v)}" y2="${Y(v)}" class="al-grid"/><text x="${L - 8}" y="${Y(v) + 4}" text-anchor="end" class="al-tick">${fmtY(v)}</text>`).join("");
  const y0 = new Date(x0).getFullYear(), y1 = new Date(x1).getFullYear();
  const yt = Array.from({ length: y1 - y0 + 1 }, (_, i) => y0 + i).filter((y) => (y - y0) % 2 === 1).map((y) => `<text x="${X(new Date(`${y}-01-01`).getTime())}" y="${H - 6}" class="al-tick" text-anchor="middle">${y}</text>`).join("");
  const line = pts.map((p, i) => `${i ? "L" : "M"}${X(p[0]).toFixed(1)},${Y(p[1]).toFixed(1)}`).join("");
  const top = pts.map((p, i) => `${i ? "L" : "M"}${X(p[0]).toFixed(1)},${Y(peak[i]).toFixed(1)}`).join("");
  const back = pts.map((p) => `L${X(p[0]).toFixed(1)},${Y(p[1]).toFixed(1)}`).reverse().join("");
  return `<svg viewBox="0 0 ${W} ${H}" class="al-svg">${grid}<path class="a2-ddfill" d="${top}${back}Z"/><path class="al-l-book" d="${line}"/>${yt}</svg>`;
}

function heat2(months, years) {
  const ys = [...new Set(months.map((m) => m.y))].sort(), by = Object.fromEntries(months.map((m) => [`${m.y}-${m.m}`, m.R]));
  const top = Math.max(...months.map((m) => Math.abs(m.R ?? 0)), 1), tot = Object.fromEntries((years || []).map((y) => [y.year, y.R]));
  const cell = (y, m) => { const v = by[`${y}-${m}`]; return v == null ? `<td class="al-mc empty">${NIL}</td>`
    : `<td class="al-mc ${v >= 0 ? "pos" : "neg"}" style="--a:${(Math.min(1, Math.abs(v) / top) * 0.6 + 0.07).toFixed(2)}" data-tip="${v}" data-label="${MONTHS[m - 1]} ${y}">${sg(v, 1)}</td>`; };
  return `<div class="al-scroll"><table class="al-mgrid"><thead><tr><th></th>${MONTHS.map((x) => `<th>${x}</th>`).join("")}<th>Year</th></tr></thead><tbody>
    ${ys.map((y) => `<tr><th>${y}</th>${MONTHS.map((_, j) => cell(y, j + 1)).join("")}<td class="al-ytot ${tone(tot[y])}">${fR(tot[y])}</td></tr>`).join("")}</tbody></table></div>`;
}

// ------------------------------------------------------------------ page
// risk levels: how much the book swings in a year (the book is built at 10 %; R scales with it)
const LEVELS = [["Careful", 0.5], ["Normal", 1], ["Bold", 1.5], ["Aggressive", 2]];
const LVL_KEY = "edge.algo.level";

export default async function algo(main) {
  const get = (f) => fetch(f).then((r) => (r.ok ? r.json() : null)).catch(() => null);
  const J = (await get("data/algo_book.json")) || (await get("data/algo3.json"));
  if (!J) { main.innerHTML = `<div class="al"><section class="al-hero"><h1>The Algo.</h1><p class="al-lede">The data file could not be loaded.</p></section></div>`; state.context = "The Algo page."; return; }
  const S = J.stats || {}, MC = J.mc || {}, CK = J.checks || {}, V = CK.verdict || {}, P = J.periods || {}, U = J.r_unit || {};
  const years = J.years || [], months = J.months || [], curve = J.curve || [], legs = J.legs || [];
  const title = J.name || "The Algo", CMP = J.compare || {}, legName = Object.fromEntries(legs.map((l) => [l.id, l.name]));
  const legLogo = (l) => logo(/JPY|GOTOBI|YEN/i.test(`${l.id} ${l.name}`) ? "fx" : "nq", "lg");
  const cmpKeys = [...new Set(Object.values(CMP).flatMap((c) => Object.keys(c || {})))].filter((x) => /^s\d{4}_\d{2}$/.test(x));
  const cmpLbl = (x) => x.slice(1).replace("_", "–");
  const PCT = U.pct_of_account ?? 0.63;                                       // 1R as % of the account at the normal level
  let account = stored(ACC_KEY, 50000, 1000), lvl = LEVELS.some(([n]) => n === (localStorage.getItem?.(LVL_KEY) || "")) ? localStorage.getItem(LVL_KEY) : "Normal", unitMode = "%";
  const mult = () => (LEVELS.find(([n]) => n === lvl) || LEVELS[1])[1];
  const pctOf = (r) => (r == null ? null : r * PCT * mult());                  // R -> % of the account
  const usdOf = (r) => (r == null ? null : (r * PCT * mult() / 100) * account);
  const span = years.length ? `${years[0].year}–${years[years.length - 1].year}` : "";
  const yR = years.map((y) => y.R).filter((v) => v != null), best = years.reduce((a, y) => (a == null || y.R > a.R ? y : a), null), worst = years.reduce((a, y) => (a == null || y.R < a.R ? y : a), null);
  const mR = months.map((m) => m.R).filter((v) => v != null), bestM = months.reduce((a, m) => (a == null || m.R > a.R ? m : a), null), worstM = months.reduce((a, m) => (a == null || m.R < a.R ? m : a), null);
  const avgYR = yR.length ? yR.reduce((a, b) => a + b, 0) / yR.length : null;
  // live numbers: <span data-r> -> dollars, <span data-p> -> percent of the account (both follow account + level)
  const U$ = (r, sign = true) => (r == null ? NIL : `<span class="a2-usd" data-r="${r}" data-sign="${sign ? 1 : 0}"></span>`);
  const UP = (r, sign = true) => (r == null ? NIL : `<span class="a2-pct" data-p="${r}" data-sign="${sign ? 1 : 0}"></span>`);
  const big = (label, r, sub = "") => `<div class="ak-big"><span>${label}</span><b class="${tone(r)}">${U$(r)}</b><em>${UP(r)}${sub ? ` · ${sub}` : ""}</em></div>`;
  const small = (label, html, cls = "") => `<div><b class="${cls}">${html}</b><span>${label}</span></div>`;
  const MONTHS_L = MONTHS;
  const checks = [["Walk-forward", CK.walk_forward, V.C1, "C1"], ["Costs ×2", CK.costs_2x, V.C2, "C2"], ["1 minute late", CK.late_1min, V.C3, "C3"], ["Bootstrap 5th pct", CK.bootstrap_p5, V.C4, "C4"], ["Without best year", CK.without_best_year, V.C4, "C4"]];
  const mcRow = (label, key, isPct = false) => `<tr><td>${label}</td>${["recent", "longrun"].map((c) => { const v = MC[c]?.[key]; return `<td>${isPct ? (v == null ? NIL : pct(v, 1)) : `${UP(v)}<span class="a2-sub">${U$(v)}</span>`}</td>`; }).join("")}</tr>`;

  main.innerHTML = `
  <div class="al a2">
    <section class="al-hero">
      <div class="al-glow" aria-hidden="true"></div>
      <h1>${esc(title)}.</h1>
      <p class="al-lede">${legs.length} strategies, one book. ${esc(J.status || "")}</p>
      <div class="al-surface-wrap"><canvas class="al-surface" aria-label="The book's monthly returns ${span} as a 3D surface"></canvas>
        <span class="al-surface-cap mono">monthly returns ${span} · height = profit</span></div>
    </section>

    <div class="a2-risk">
      <label><span>Account size ($)</span><input id="a2-acc" type="number" inputmode="numeric" min="1000" step="1000" value="${account}"></label>
      <div class="a2-lvl"><span>Risk level</span><div class="a2-toggle" role="group" aria-label="Risk level">${LEVELS.map(([n, m]) => `<button type="button" data-lvl="${n}" class="${n === lvl ? "on" : ""}">${n}<small>${Math.round(m * 10)}%/yr</small></button>`).join("")}</div></div>
      <div class="a2-risk-txt"><b id="a2-hint"></b><small>Backtest ${span}, after costs. Expect about half of this with real money.</small></div>
    </div>

    <div class="ak-wrap">
      <div class="ak-row3">${big("Average year", avgYR)}${big("Best year", best?.R, best ? String(best.year) : "")}${big("Worst year", worst?.R, worst ? String(worst.year) : "")}</div>
      <div class="al-kpis ak-row">
        ${small("max drawdown", U$(S.maxdd_R, false), "neg")}
        ${small("best month", bestM ? `${U$(bestM.R)}` : NIL)}
        ${small("worst month", worstM ? `${U$(worstM.R)}` : NIL, "neg")}
        ${small("Sharpe", S.sharpe == null ? NIL : num(S.sharpe))}
        ${small("years up", S.years_up == null ? NIL : `${S.years_up}/${S.years}`)}
        ${small("months up", mR.length ? pct((mR.filter((v) => v > 0).length / mR.length) * 100, 0) : NIL)}
      </div>
    </div>

    <section class="al-sec">
      ${pill("EQUITY")}<h2>${span ? `${years.length} years, one line.` : "The curve."}</h2>
      <div class="al-card"><div class="a2-cap-row"><div class="al-cap">CUMULATIVE · NOT COMPOUNDED · DRAWDOWNS SHADED</div>
        <div class="a2-toggle" role="group" aria-label="Chart units"><button type="button" data-unit="%" class="on">%</button><button type="button" data-unit="$">$</button></div></div>
        <div id="a2-eq"></div></div>
    </section>

    <section class="al-sec">
      ${pill("EVERY YEAR")}<h2>Year by year.</h2>
      <div class="al-card"><div class="al-scroll"><table class="al-table a2-years"><thead><tr><th>YEAR</th><th>RETURN</th><th>$</th><th>MAX DD</th><th>SHARPE</th></tr></thead><tbody>
        ${years.map((y) => `<tr><td>${y.year}</td><td class="a2-c ${tone(y.R)}">${UP(y.R)}</td><td class="a2-c ${tone(y.R)}">${U$(y.R)}</td><td class="a2-c ${tone(y.maxdd)}">${UP(y.maxdd, false)}</td><td>${y.sharpe == null ? NIL : num(y.sharpe)}</td></tr>`).join("")}
        </tbody></table></div></div>
    </section>

    <section class="al-sec">
      ${pill("EVERY MONTH")}<h2>Red ones included.</h2>
      <div class="al-card"><div id="a2-heat"></div><p class="al-note">${months.filter((m) => m.R < 0).length} red months of ${months.length}. Percent of the account · hover a cell for dollars.</p></div>
    </section>

    <section class="al-sec">
      ${pill("THE LEGS")}<h2>${legs.length} legs, one book.</h2>
      <div class="a2-legs">${legs.map((l) => `<div class="al-card a2-leg"><div class="al-leg-h">${legLogo(l)}<div><b>${esc(l.name)}</b><small>${esc(l.market || l.id)}${l.trades_yr == null ? "" : ` · ${l.trades_yr} trades/yr`}${l.win == null ? "" : ` · ${l.win}% win`}${l.rr == null ? "" : ` · 1:${l.rr}`}</small></div></div><p>${esc(l.rule || NIL)}</p></div>`).join("")}</div>
      ${J.weights ? `<p class="al-note">${esc(J.weights)}</p>` : ""}
    </section>

    <section class="al-sec">
      ${pill("MONTE CARLO")}<h2>The next year, many times.</h2>
      <div class="al-card"><div class="al-scroll"><table class="al-table a2-mc"><thead><tr><th></th><th>RECENT (${esc(MC.recent?.days || NIL)})</th><th>LONG-RUN (${esc(MC.longrun?.days || NIL)})</th></tr></thead><tbody>
        ${mcRow("Median year", "median")}${mcRow("Bad year (p5)", "p5")}${mcRow("Good year (p95)", "p95")}${mcRow("Losing years", "losing_pct", true)}${mcRow("Median drawdown", "dd_median")}${mcRow("Bad drawdown", "dd_p5")}
        </tbody></table></div>
        <p class="al-note">Long-run is the realistic expectation.${MC.basis ? ` ${esc(MC.basis)}.` : ""}</p></div>
    </section>

    <section class="al-sec">
      ${pill("PERIOD SHARPE")}<h2>Every era.</h2>
      <div class="a2-periods">${Object.entries(P).map(([k2, v]) => `<div class="a2-period"><b class="${tone(v) === "neg" ? "neg" : ""}">${v == null ? NIL : num(v)}</b><span>${esc(k2.replace("-", "–"))}</span></div>`).join("")}</div>
    </section>

    <section class="al-sec">
      ${pill("ROBUSTNESS")}<h2>${Object.values(V).length && Object.values(V).every(Boolean) ? "Every check passed." : "The checks."}</h2>
      <div class="al-card a2-checks">${checks.map(([n2, v, ok, c]) => `<div class="a2-check"><small class="mono">${c}</small><span>${n2}</span><b class="${tone(v) === "neg" ? "neg" : ""}">${v == null ? NIL : num(v)}</b>${badge(ok)}</div>`).join("")}
        <p class="al-note">Sharpe of the book under each stress.</p></div>
    </section>

    ${Object.keys(CMP).length ? `<section class="al-sec">
      ${pill(J.compare_pill || "OLD VS NEW")}<h2>${Object.keys(CMP).length} books, side by side.</h2>
      <div class="al-card a2-cmp"><div class="al-scroll"><table class="al-table"><thead><tr><th>BOOK</th><th>LEGS</th><th>SHARPE ${esc(span)}</th>${cmpKeys.map((x) => `<th>SHARPE ${cmpLbl(x)}</th>`).join("")}</tr></thead><tbody>
        ${Object.entries(CMP).map(([n2, c]) => `<tr><td><b>${esc(n2)}</b></td><td class="a2-cmp-legs">${(c?.legs || []).map((id) => `<span>${esc(legName[id] || id)}</span>`).join("") || NIL}</td><td>${c?.sharpe == null ? NIL : num(c.sharpe)}</td>${cmpKeys.map((x) => `<td>${c?.[x] == null ? NIL : num(c[x])}</td>`).join("")}</tr>`).join("")}
        </tbody></table></div>
        ${J.compare_note ? `<p class="al-note">${esc(J.compare_note)}</p>` : ""}</div>
    </section>` : ""}

    <p class="al-foot mono">Generated ${esc(J.generated || NIL)}</p>
  </div>`;

  const $ = (s) => main.querySelector(s);
  const heatPct = () => {
    const ys = [...new Set(months.map((m) => m.y))].sort(), by = Object.fromEntries(months.map((m) => [`${m.y}-${m.m}`, m.R]));
    const top = Math.max(...months.map((m) => Math.abs(m.R ?? 0)), 1), tot = Object.fromEntries(years.map((y) => [y.year, y.R]));
    const fp = (r) => `${sg(pctOf(r), 1)}%`;
    const cell = (y, m) => { const v = by[`${y}-${m}`]; return v == null ? `<td class="al-mc empty">${NIL}</td>`
      : `<td class="al-mc ${v >= 0 ? "pos" : "neg"}" style="--a:${(Math.min(1, Math.abs(v) / top) * 0.6 + 0.07).toFixed(2)}" title="${MONTHS_L[m - 1]} ${y}: ${fp(v)} · ${usd(usdOf(v), true)}">${fp(v)}</td>`; };
    return `<div class="al-scroll"><table class="al-mgrid"><thead><tr><th></th>${MONTHS_L.map((x) => `<th>${x}</th>`).join("")}<th>Year</th></tr></thead><tbody>
      ${ys.map((y) => `<tr><th>${y}</th>${MONTHS_L.map((_, j) => cell(y, j + 1)).join("")}<td class="al-ytot ${tone(tot[y])}">${tot[y] == null ? NIL : fp(tot[y])}</td></tr>`).join("")}</tbody></table></div>`;
  };
  const paint = () => {
    main.querySelectorAll(".a2-usd[data-r]").forEach((el) => { const v = usdOf(Number(el.dataset.r)); el.textContent = usd(v, el.dataset.sign === "1"); el.classList.toggle("neg", v < 0); });
    main.querySelectorAll(".a2-pct[data-p]").forEach((el) => { const v = pctOf(Number(el.dataset.p)); el.textContent = `${el.dataset.sign === "1" ? sg(v, 1) : (v < 0 ? "−" : "") + Math.abs(v).toFixed(1)}%`; el.classList.toggle("neg", v < 0); });
    $("#a2-hint").textContent = `${usd(account)} · ${lvl} · the book moves about ${Math.round(10 * mult())}% a year`;
    $("#a2-heat").innerHTML = heatPct();
    if (curve.length) $("#a2-eq").innerHTML = unitMode === "$" ? equity(curve, (PCT * mult() / 100) * account, (v) => usd(v)) : equity(curve, PCT * mult(), (v) => `${Math.round(v)}%`);
  };
  $("#a2-acc").addEventListener("input", (e) => { const v = Number(e.target.value); if (!Number.isFinite(v) || v < 1000) return; account = v; try { localStorage.setItem(ACC_KEY, String(v)); } catch { /* private mode */ } paint(); });
  main.querySelectorAll("[data-lvl]").forEach((b) => b.addEventListener("click", () => { lvl = b.dataset.lvl; main.querySelectorAll("[data-lvl]").forEach((x) => x.classList.toggle("on", x === b)); try { localStorage.setItem(LVL_KEY, lvl); } catch { /* private mode */ } paint(); }));
  main.querySelectorAll("[data-unit]").forEach((b) => b.addEventListener("click", () => { unitMode = b.dataset.unit; main.querySelectorAll("[data-unit]").forEach((x) => x.classList.toggle("on", x === b)); paint(); }));
  paint();

  const grid = {}; months.forEach((m) => { (grid[m.y] ||= Array(12).fill(0))[m.m - 1] = m.R ?? 0; });
  const cv = $(".al-surface"), stop = cv && Object.keys(grid).length > 1 ? surface(cv, grid) : null;
  state.context = `${title}: ${legs.map((l) => l.name).join(" + ")}, Sharpe ${S.sharpe}, ${S.years_up}/${S.years} years up, average year ${avgYR == null ? "-" : (avgYR * PCT).toFixed(1)}% at the normal level, max drawdown ${S.maxdd_R == null ? "-" : (S.maxdd_R * PCT).toFixed(1)}%.`;
  return () => stop?.();
}
