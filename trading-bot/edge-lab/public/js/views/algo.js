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
function surface(canvas, months, mono = false) {
  const ys = Object.keys(months).sort(), R = ys.length, C = 12;
  const raw = ys.map((y) => months[y]); const flat = raw.flat(), mx = Math.max(...flat.map(Math.abs), 1);
  const up = mono ? 6 : 4, NR = (R - 1) * up + 1, NC = (C - 1) * up + 1;                         // bilinear upsampling = a smooth surface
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
    const S = 10, HZ = mono ? 1.05 : 1.7, D = 30, F = Math.min(W, Hh * 2.4) * 1.05;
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
      if (mono) { const k = 0.55 + 0.45 * v; r = 58 + 92 * k; g = 62 + 94 * k; bl = 70 + 98 * k; }   // a grey cloth, lit from above
      else { const C = v >= 0 ? GAIN : LOSS, k = Math.abs(v); r = 30 + (C[0] - 30) * k; g = 34 + (C[1] - 34) * k; bl = 40 + (C[2] - 40) * k; }
            const sp = mono ? spec * 0.3 : spec; r = Math.min(255, r * lit + sp * 255); g = Math.min(255, g * lit + sp * 255); bl = Math.min(255, bl * lit + sp * 255);
      ctx.beginPath(); ctx.moveTo(a[0], a[1]); ctx.lineTo(b[0], b[1]); ctx.lineTo(c[0], c[1]); ctx.lineTo(d[0], d[1]); ctx.closePath();
      ctx.fillStyle = `rgb(${r | 0},${g | 0},${bl | 0})`; ctx.fill();
      ctx.strokeStyle = `rgba(255,255,255,${(mono ? 0.13 : 0.04) + sweep * 0.25})`; ctx.lineWidth = 0.5; ctx.stroke();
    }
    ctx.globalCompositeOperation = "lighter";                                 // rising sparks off the peaks
    if (!mono) for (const s of sparks) {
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
const SPLIT = 2023;                                                           // the book was judged on 2023-26 (round 72)
const kfmt = (v) => { if (v == null || !Number.isFinite(v)) return NIL; const a = Math.abs(v), s = v < 0 ? "−" : "+"; return a >= 1000 ? `${s}$${(a / 1000).toFixed(a >= 100000 ? 0 : 1)}k` : `${s}$${Math.round(a)}`; };
const ddOf = (pts) => { let pk = -Infinity, m = 0; for (const v of pts) { pk = Math.max(pk, v); m = Math.min(m, v - pk); } return m; };

export default async function algo(main) {
  const get = (f) => fetch(f).then((r) => (r.ok ? r.json() : null)).catch(() => null);
  const J = (await get("data/algo_book.json")) || (await get("data/algo3.json"));
  if (!J) { main.innerHTML = `<div class="ax"><section class="ax-hero"><h1>The Algo.</h1><p class="ax-lede">The data file could not be loaded.</p></section></div>`; state.context = "The Algo page."; return; }
  const S = J.stats || {}, MC = J.mc || {}, CK = J.checks || {}, V = CK.verdict || {}, U = J.r_unit || {};
  const years = J.years || [], months = J.months || [], curve = J.curve || [], legs = J.legs || [], CMP = J.compare || {};
  const PCT = U.pct_of_account ?? 0.63, y0 = years[0]?.year, y1 = years[years.length - 1]?.year;
  let account = stored(ACC_KEY, 50000, 1000), lvl = "Normal";
  try { const l = localStorage.getItem(LVL_KEY); if (LEVELS.some(([n]) => n === l)) lvl = l; } catch { /* private mode */ }
  const mult = () => (LEVELS.find(([n]) => n === lvl) || LEVELS[1])[1];
  const $of = (r) => (r == null ? null : (r * PCT * mult() / 100) * account);           // R -> dollars on this account
  const IS = (y) => y < SPLIT;
  const yIS = years.filter((y) => IS(y.year)), yOS = years.filter((y) => !IS(y.year));
  const mIS = months.filter((m) => IS(m.y)), mOS = months.filter((m) => !IS(m.y));
  const cIS = curve.filter((c) => +c[0].slice(0, 4) < SPLIT).map((c) => c[1]), cOS = curve.filter((c) => +c[0].slice(0, 4) >= SPLIT).map((c) => c[1]);
  const sum = (a) => a.reduce((x, v) => x + (v ?? 0), 0);
  const per = (ys, ms, cs, sharpe) => ({ net: sum(ys.map((y) => y.R)), avg: ys.length ? sum(ys.map((y) => y.R)) / ys.length : null, sharpe, dd: cs.length ? ddOf(cs) : null,
    mpos: ms.length ? (ms.filter((m) => m.R > 0).length / ms.length) * 100 : null, best: ms.length ? Math.max(...ms.map((m) => m.R)) : null, worst: ms.length ? Math.min(...ms.map((m) => m.R)) : null,
    ypos: ys.filter((y) => y.R > 0).length, yn: ys.length, n: ms.length });
  const P_IS = per(yIS, mIS, cIS, J.periods?.["2012-22"] ?? null), P_OS = per(yOS, mOS, cOS, CMP.NEW?.s2023_26 ?? null);
  const P_ALL = per(years, months, curve.map((c) => c[1]), S.sharpe ?? null); P_ALL.dd = S.maxdd_R ?? P_ALL.dd;
  const worstOS = yOS.filter((y) => y.year !== y1).reduce((a, y) => (a == null || y.R < a.R ? y : a), null);          // the last year is partial
  const legLogo = (l) => logo(/JPY|GOTOBI|YEN/i.test(`${l.id} ${l.name}`) ? "fx" : "nq", "lg");
  const tag = (t) => `<span class="ax-tag">${t}</span>`;
  const $ = (s) => main.querySelector(s);

  main.innerHTML = `
  <div class="ax">
    <section class="ax-hero">
      <div class="ax-eyebrow">The Algo · ${legs.length} strategies · NQ futures + yen</div>
      <h1>The Algo.</h1>
      <p class="ax-lede">${legs.length} rules that barely move together, sized as one book. Here is how it did on ${y0 && y1 ? y1 - y0 + 1 : ""} years of data, and what that means on your account.</p>
      <div class="ax-strip" id="ax-strip"></div>
      <p class="ax-cap mono" id="ax-cap"></p>
      <div class="ax-ctl">
        <label class="ax-acc"><span class="mono">Account</span><input id="ax-acc" type="number" inputmode="numeric" min="1000" step="1000" value="${account}"></label>
        <div class="ax-seg" role="group" aria-label="Risk level">${LEVELS.map(([n, m]) => `<button type="button" data-lvl="${n}" class="${n === lvl ? "on" : ""}">${n}<small>${Math.round(m * 10)}%</small></button>`).join("")}</div>
      </div>
      <div class="ax-stage" aria-hidden="true"><div class="ax-floor"></div><canvas class="ax-surface"></canvas></div>
    </section>

    <section class="ax-sec">
      ${tag("THE BACKTEST")}<h2>${y0 && y1 ? `${y1 - y0 + 1} years, split in two.` : "The backtest."}</h2>
      <p class="ax-p">The book was put together on ${y0}–${SPLIT - 1}. ${SPLIT}–${y1} is where it was judged, against the old two-strategy book, on years the choice never used. ${worstOS ? `The weakest of those years was ${worstOS.year}.` : ""}</p>
      <div class="ax-card"><div id="ax-bars"></div>
        <div class="ax-legend"><span><i class="is"></i>${y0}–${SPLIT - 1}: book chosen here</span><span><i class="os"></i>${SPLIT}–${y1}: judged here</span><span>* ${y1} to date</span></div></div>
      <div class="ax-card"><div class="ax-ch">EQUITY AND DRAWDOWN · <span id="ax-eqsub"></span></div><div id="ax-eq"></div>
        <div class="ax-legend"><span><i class="is"></i>${y0}–${SPLIT - 1}</span><span><i class="os"></i>${SPLIT}–${y1}</span><span><i class="dd"></i>Drawdown: how far below its last high</span></div></div>
      <div class="ax-card"><div class="ax-ch">EVERY MONTH, RED ONES INCLUDED</div><div id="ax-heat"></div>
        <p class="ax-note" id="ax-heatnote"></p></div>
      <div class="ax-card ax-tight"><div class="ax-scroll"><table class="ax-table" id="ax-years"></table></div></div>
      <div class="ax-card ax-tight"><div class="ax-scroll"><table class="ax-table ax-sum" id="ax-sum"></table></div></div>
    </section>

    <section class="ax-sec">
      ${tag("WHAT'S INSIDE")}<h2>${legs.length} legs, one book.</h2>
      <p class="ax-p">Each leg gets the same share of the risk. They trade different hours, different days and, for Gotobi, a different market, so a bad month in one is rarely a bad month in all.</p>
      <div class="ax-card ax-tight"><div class="ax-scroll"><table class="ax-table ax-legs"><thead><tr><th>LEG</th><th>MARKET</th><th>TRADES / YR</th><th>WON</th><th>RISK : REWARD</th></tr></thead><tbody>
        ${legs.map((l) => `<tr><td><div class="ax-leg">${legLogo(l)}<div><b>${esc(l.name)}</b><small>${esc(l.rule || "")}</small></div></div></td><td>${esc(l.market || "")}</td><td>${l.trades_yr ?? NIL}</td><td>${l.win == null ? NIL : `${l.win}%`}</td><td>${l.rr == null ? NIL : `1 : ${l.rr}`}</td></tr>`).join("")}
      </tbody></table></div></div>
    </section>

    <section class="ax-sec">
      ${tag("HOW WE TESTED IT")}<h2>The strict version.</h2>
      <div class="ax-two">
        <div class="ax-card"><ul class="ax-list">
          <li>NQ futures on one-minute bars and the yen fix, ${y0} to ${y1}. Every leg pays 1 NQ point per round trip; Gotobi as recorded.</li>
          <li>The book was chosen on ${y0}–${SPLIT - 1} out of 128 possible combinations, then run once on ${SPLIT}–${y1}.</li>
          <li>The same book on ES, a market the choice never saw: better than the old book in both periods, with half the drawdown.</li>
          <li>On paper since 1 December 2026. Real money only if it beats the old book over the same days.</li></ul></div>
        <div class="ax-card"><div class="ax-ch">SHARPE UNDER STRESS</div><table class="ax-table ax-checks">
          ${[["Walk-forward, choice from the past only", CK.walk_forward, V.C1], ["Costs ×2", CK.costs_2x, V.C2], ["Every entry 1 minute late", CK.late_1min, V.C3], ["Bootstrap, worst 5%", CK.bootstrap_p5, V.C4], ["Without the best year", CK.without_best_year, V.C4]]
            .map(([n2, v, ok]) => `<tr><td>${n2}</td><td class="num">${v == null ? NIL : num(v)}</td><td class="ax-ok ${ok ? "y" : "n"}">${ok == null ? "" : ok ? "pass" : "fail"}</td></tr>`).join("")}
        </table></div>
      </div>
    </section>

    ${Object.keys(CMP).length ? `<section class="ax-sec">
      ${tag("OLD VS NEW")}<h2>Two strategies, or eight.</h2>
      <div class="ax-card ax-tight"><table class="ax-table"><thead><tr><th>BOOK</th><th>LEGS</th><th>SHARPE ${y0}–${y1}</th><th>SHARPE ${SPLIT}–${y1}</th></tr></thead><tbody>
        ${Object.entries(CMP).map(([n2, c]) => `<tr><td><b>${esc(n2)}</b></td><td>${(c?.legs || []).length}</td><td class="num">${c?.sharpe == null ? NIL : num(c.sharpe)}</td><td class="num">${c?.s2023_26 == null ? NIL : num(c.s2023_26)}</td></tr>`).join("")}
      </tbody></table>${J.compare_note ? `<p class="ax-note">${esc(J.compare_note)}</p>` : ""}</div>
    </section>` : ""}

    <section class="ax-sec">
      ${tag("NEXT YEAR")}<h2>The next year, many times.</h2>
      <div class="ax-card ax-tight"><table class="ax-table" id="ax-mc"></table><p class="ax-note">${esc(MC.basis || "")}. Long-run is the realistic expectation.</p></div>
    </section>

    <section class="ax-sec"><div class="ax-read"><div class="ax-ch">PLEASE READ</div>
      <p>Backtested results are hypothetical. They were made with the benefit of hindsight, no money was traded, and they can't account for everything that affects real trading: real fills, outages, the pressure of real losses, or a market that changes. Expect live results to be weaker than this page. Past results don't predict future ones.</p>
      <p>Trading futures is risky and you can lose more than you put in. This is research, not financial advice.</p></div></section>
    <p class="ax-foot mono">Generated ${esc(J.generated || NIL)}</p>
  </div>`;

  // ---- charts (dollars on the chosen account and level)
  const bars = () => {
    const W = 1000, H = 260, T = 30, B = 26, n = years.length, vals = years.map((y) => $of(y.R)), mx = Math.max(...vals, 1), mn = Math.min(0, ...vals);
    const bw = Math.min(64, (W / n) * 0.52), X = (i) => (W / n) * (i + 0.5), Y = (v) => T + (1 - (v - mn) / (mx - mn || 1)) * (H - T - B);
    return `<svg viewBox="0 0 ${W} ${H}" class="ax-svg">${years.map((y, i) => { const v = vals[i], top = Y(Math.max(0, v)), bot = Y(Math.min(0, v)), h = Math.max(2, bot - top);
      return `<g><title>${y.year}: ${kfmt(v)}</title><path class="ax-bar ${IS(y.year) ? "is" : "os"}${v < 0 ? " neg" : ""}" d="M${X(i) - bw / 2},${top + h}V${top + 6}q0,-6 6,-6h${bw - 12}q6,0 6,6V${top + h}Z"/>
        <text x="${X(i)}" y="${v >= 0 ? top - 8 : bot + 14}" text-anchor="middle" class="ax-bv">${kfmt(v)}</text><text x="${X(i)}" y="${H - 6}" text-anchor="middle" class="ax-tick">${y.year}${y.year === y1 ? "*" : ""}</text></g>`; }).join("")}</svg>`;
  };
  const eq = () => {
    const W = 1000, H = 380, L = 62, R = 14, T = 14, mid = 252, B = 24, f = (PCT * mult() / 100) * account;
    const pts = curve.map((c) => [new Date(c[0]).getTime(), c[1] * f]); let pk = -Infinity; const dd = pts.map((p) => { pk = Math.max(pk, p[1]); return p[1] - pk; });
    const x0 = pts[0][0], x1 = pts[pts.length - 1][0], vmx = Math.max(...pts.map((p) => p[1]), 1), vmn = Math.min(0, ...pts.map((p) => p[1])), dmn = Math.min(...dd, -1);
    const G = 30, X = (t) => L + ((t - x0) / (x1 - x0 || 1)) * (W - L - R), Y = (v) => T + (1 - (v - vmn) / (vmx - vmn)) * (mid - T), D = (v) => mid + G + (v / dmn) * (H - B - mid - G);
    const xs = X(new Date(`${SPLIT}-01-01`).getTime());
    const gl = nice(vmn, vmx, 5).map((v) => `<line x1="${L}" x2="${W - R}" y1="${Y(v)}" y2="${Y(v)}" class="ax-grid"/><text x="${L - 8}" y="${Y(v) + 4}" text-anchor="end" class="ax-tick">${kfmt(v).replace("+", "")}</text>`).join("");
    const dl = [dmn / 2, dmn].map((v) => `<text x="${L - 8}" y="${D(v) + 4}" text-anchor="end" class="ax-tick">${kfmt(v)}</text>`).join("");
    const yt = []; for (let y = y0; y <= y1; y += 2) yt.push(`<text x="${X(new Date(`${y}-01-01`).getTime())}" y="${H - 6}" text-anchor="middle" class="ax-tick">${y}</text>`);
    const line = pts.map((p, i) => `${i ? "L" : "M"}${X(p[0]).toFixed(1)},${Y(p[1]).toFixed(1)}`).join("");
    const dda = `M${X(pts[0][0])},${D(0)}` + pts.map((p, i) => `L${X(p[0]).toFixed(1)},${D(dd[i]).toFixed(1)}`).join("") + `L${X(x1)},${D(0)}Z`;
    const last = pts[pts.length - 1];
    return `<svg viewBox="0 0 ${W} ${H}" class="ax-svg"><rect x="${xs}" y="${T}" width="${W - R - xs}" height="${H - B - T}" class="ax-os"/>
      <text x="${L + 8}" y="${T + 14}" class="ax-zone">${y0}–${SPLIT - 1} · BOOK CHOSEN</text><text x="${xs + 8}" y="${T + 14}" class="ax-zone">${SPLIT}–${y1} · JUDGED</text>
      ${gl}<line x1="${L}" x2="${W - R}" y1="${D(0)}" y2="${D(0)}" class="ax-grid"/>${dl}<text x="${L + 8}" y="${mid + G - 8}" class="ax-zone">DRAWDOWN FROM THE LAST HIGH</text>
      <path d="${dda}" class="ax-dd"/><path d="${line}" class="ax-line"/><circle cx="${X(last[0])}" cy="${Y(last[1])}" r="3.5" class="ax-dot"/>${yt.join("")}</svg>`;
  };
  const heat = () => {
    const ys = [...new Set(months.map((m) => m.y))].sort(), by = Object.fromEntries(months.map((m) => [`${m.y}-${m.m}`, m.R])), tot = Object.fromEntries(years.map((y) => [y.year, y.R]));
    const top = Math.max(...months.map((m) => Math.abs(m.R ?? 0)), 1);
    const cell = (y, m) => { const v = by[`${y}-${m}`]; if (v == null) return `<td></td>`; const a = (Math.min(1, Math.abs(v) / top) * 0.55 + 0.12).toFixed(2);
      return `<td><span class="ax-mc ${v >= 0 ? "p" : "n"}" style="--a:${a}">${kfmt($of(v))}</span></td>`; };
    return `<div class="ax-scroll"><table class="ax-heat"><thead><tr><th></th>${MONTHS.map((x) => `<th>${x}</th>`).join("")}<th>Year</th></tr></thead><tbody>
      ${ys.map((y) => `<tr><th>${y}${y === y1 ? "*" : ""}</th>${MONTHS.map((_, j) => cell(y, j + 1)).join("")}<td class="ax-yt">${kfmt($of(tot[y]))}</td></tr>`).join("")}</tbody></table></div>`;
  };
  const yearsT = () => `<thead><tr><th>YEAR</th><th>DATA</th><th>NET</th><th>RETURN</th><th>SHARPE</th><th>DEEPEST DRAWDOWN</th></tr></thead><tbody>${years.map((y) => `<tr><td>${y.year}${y.year === y1 ? " (to date)" : ""}</td><td>${IS(y.year) ? "Book chosen" : "Judged"}</td>
    <td class="num ${tone(y.R)}">${usd($of(y.R), true)}</td><td class="num">${sg(y.R * PCT * mult(), 1)}%</td><td class="num">${y.sharpe == null ? NIL : num(y.sharpe)}</td><td class="num neg">${usd($of(y.maxdd))}</td></tr>`).join("")}</tbody>`;
  const sumT = () => { const c = (p, k, fmt) => (p[k] == null ? NIL : fmt(p[k]));
    const rows = [["Net profit", "net", (v) => usd($of(v))], ["Average year", "avg", (v) => usd($of(v), true)], ["Sharpe (daily, annualised)", "sharpe", (v) => num(v)],
      ["Deepest drawdown", "dd", (v) => usd($of(v))], ["Profitable months", "mpos", (v) => `${Math.round(v)}%`], ["Best / worst month", "best", null], ["Profitable years", "ypos", null]];
    return `<thead><tr><th>${esc(usd(account))} · ${lvl.toUpperCase()}</th><th>${y0}–${SPLIT - 1}</th><th>${SPLIT}–${y1}</th><th>ALL ${y0}–${y1}</th></tr></thead><tbody>
      ${rows.map(([lab, k, fmt]) => `<tr><td>${lab}</td>${[P_IS, P_OS, P_ALL].map((p, i) => `<td class="num${i === 1 ? " strong" : ""}">${k === "best" ? `${kfmt($of(p.best))} / ${kfmt($of(p.worst))}` : k === "ypos" ? `${p.ypos} of ${p.yn}` : c(p, k, fmt)}</td>`).join("")}</tr>`).join("")}</tbody>`; };
  const mcT = () => { const r = (lab, k, isPct) => `<tr><td>${lab}</td>${["recent", "longrun"].map((c) => { const v = MC[c]?.[k]; return `<td class="num">${v == null ? NIL : isPct ? `${num(v, 1)}%` : usd($of(v), k !== "dd_median" && k !== "dd_p5")}</td>`; }).join("")}</tr>`;
    return `<thead><tr><th>ONE YEAR, 5,000 TIMES</th><th>RECENT (${esc(MC.recent?.days || NIL)})</th><th>LONG-RUN (${esc(MC.longrun?.days || NIL)})</th></tr></thead><tbody>
      ${r("Typical year", "median")}${r("Bad year (worst 5%)", "p5")}${r("Good year (best 5%)", "p95")}${r("Chance of a losing year", "losing_pct", true)}${r("Typical drawdown", "dd_median")}${r("Bad drawdown (worst 5%)", "dd_p5")}</tbody>`; };

  const paint = () => {
    $("#ax-strip").innerHTML = [[usd($of(P_ALL.avg), true), `average year, ${y0}–${y1}`], [S.sharpe == null ? NIL : num(S.sharpe), "Sharpe, all years"], [usd($of(P_ALL.dd)), "deepest drawdown"]]
      .map(([v, l]) => `<div><b>${v}</b><span>${l}</span></div>`).join("");
    $("#ax-cap").textContent = `Backtest ${y0}–${y1}, after costs, ${usd(account)} account at the ${lvl.toLowerCase()} level (the book moves about ${Math.round(10 * mult())}% a year). Not compounded.`;
    $("#ax-eqsub").textContent = `${usd(account)} ACCOUNT, NOT COMPOUNDED`;
    $("#ax-bars").innerHTML = bars(); $("#ax-eq").innerHTML = curve.length ? eq() : ""; $("#ax-heat").innerHTML = heat();
    $("#ax-heatnote").textContent = `${months.length} months, ${months.filter((m) => m.R < 0).length} of them red. Net per month on this account, after costs. * ${y1} to date.`;
    $("#ax-years").innerHTML = yearsT(); $("#ax-sum").innerHTML = sumT(); $("#ax-mc").innerHTML = mcT();
  };
  $("#ax-acc").addEventListener("input", (e) => { const v = Number(e.target.value); if (!Number.isFinite(v) || v < 1000) return; account = v; try { localStorage.setItem(ACC_KEY, String(v)); } catch { /* private mode */ } paint(); });
  main.querySelectorAll("[data-lvl]").forEach((b) => b.addEventListener("click", () => { lvl = b.dataset.lvl; main.querySelectorAll("[data-lvl]").forEach((x) => x.classList.toggle("on", x === b)); try { localStorage.setItem(LVL_KEY, lvl); } catch { /* private mode */ } paint(); }));
  paint();

  const grid = {}; months.forEach((m) => { (grid[m.y] ||= Array(12).fill(0))[m.m - 1] = m.R ?? 0; });
  const cv = $(".ax-surface"), stop = cv && Object.keys(grid).length > 1 ? surface(cv, grid, true) : null;
  state.context = `${J.name || "The Algo"}: ${legs.map((l) => l.name).join(" + ")}, Sharpe ${S.sharpe}, ${S.years_up}/${S.years} years up, average year ${P_ALL.avg == null ? "-" : (P_ALL.avg * PCT).toFixed(1)}% at the normal level, deepest drawdown ${P_ALL.dd == null ? "-" : (P_ALL.dd * PCT).toFixed(1)}%.`;
  return () => stop?.();
}
