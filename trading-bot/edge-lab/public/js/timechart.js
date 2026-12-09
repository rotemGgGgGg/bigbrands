// One interactive time-series chart for the whole app. Canvas, no dependencies.
//   wheel or pinch: zoom around the pointer · drag: move through time · double-click: back to everything · keys: ← → + − Home
// The caller owns every word on screen. The chart only reports the window in view (onView) and the point under the pointer
// (onHover), so a headline next to it can read the chart out loud.
const DAY = 864e5, YEAR = 365.25 * DAY;
const MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const quint = (x) => 1 - Math.pow(1 - x, 5);
const nice = (lo, hi, n) => { const raw = (hi - lo) / n || 1, mag = Math.pow(10, Math.floor(Math.log10(raw))), st = [1, 2, 2.5, 5, 10].map((m) => m * mag).find((x) => x >= raw) || raw; const o = []; for (let v = Math.ceil(lo / st) * st; v <= hi + 1e-9; v += st) o.push(v); return o; };

export function timechart(canvas, { points, marks = [], yLabel = String, onView = () => {}, onHover = () => {}, wheelFree = () => true, minSpan = 30 * DAY }) {
  const ctx = canvas.getContext("2d"), A = points[0].t, B = points[points.length - 1].t;
  const still = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const PAD = { l: 2, r: 58, t: 20, b: 28 };
  let W = 0, H = 0, view = { a: A, b: B }, hover = -1, reveal = still ? 1 : 0, raf = 0, anim = 0, alive = true, C = {};
  const pointers = new Map(); let drag = null, pinch = null;

  const colours = () => { const s = getComputedStyle(document.documentElement), v = (n, d) => s.getPropertyValue(n).trim() || d; C = { fg: v("--fg", "#f4f4f5"), accent: v("--accent", "#ef4b4b"), font: getComputedStyle(canvas).fontFamily }; };
  const alpha = (hex, a) => { const n = parseInt(hex.slice(1, 7), 16); return `rgba(${n >> 16}, ${(n >> 8) & 255}, ${n & 255}, ${a})`; };
  const plot = () => ({ x: PAD.l, y: PAD.t, w: Math.max(10, W - PAD.l - PAD.r), h: Math.max(10, H - PAD.t - PAD.b) });
  const idx = (t) => { let lo = 0, hi = points.length - 1; while (lo < hi) { const m = (lo + hi) >> 1; if (points[m].t < t) lo = m + 1; else hi = m; } return lo; };   // first point at or after t
  const X = (t, p) => p.x + ((t - view.a) / (view.b - view.a)) * p.w;
  const T = (x, p) => view.a + ((x - p.x) / p.w) * (view.b - view.a);
  const clamp = (a, b) => { let s = Math.min(B - A, Math.max(minSpan, b - a)); if (a < A) a = A; if (a + s > B) a = B - s; return { a, b: a + s }; };

  function report() {
    const i0 = idx(view.a); let i1 = idx(view.b + 1); if (points[i1].t > view.b) i1--;                // the last point inside the window
    i1 = Math.max(i0, i1);
    onView({ a: view.a, b: view.b, from: points[i0], before: i0 > 0 ? points[i0 - 1] : null, to: points[i1], all: view.a <= A && view.b >= B });
  }
  const setView = (a, b, quiet) => { view = clamp(a, b); if (!quiet) report(); draw(); };
  function animateTo(a, b, ms = 560) {
    cancelAnimationFrame(anim); const from = { ...view }, to = clamp(a, b), t0 = performance.now();
    if (still) return setView(to.a, to.b);
    const step = (now) => { const k = quint(Math.min(1, (now - t0) / ms)); setView(from.a + (to.a - from.a) * k, from.b + (to.b - from.b) * k); if (k < 1 && alive) anim = requestAnimationFrame(step); };
    anim = requestAnimationFrame(step);
  }
  const zoomAt = (t, f) => { cancelAnimationFrame(anim); const s = Math.min(B - A, Math.max(minSpan, (view.b - view.a) * f)), k = (t - view.a) / (view.b - view.a); setView(t - k * s, t - k * s + s); };

  function xTicks(p) {
    const span = view.b - view.a, out = [], room = (n) => p.w / n >= 62;
    if (span > 2.6 * YEAR) {
      const y0 = new Date(view.a).getUTCFullYear(), y1 = new Date(view.b).getUTCFullYear(), st = [1, 2, 5, 10].find((s) => room((y1 - y0 + 1) / s)) || 10;
      for (let y = Math.ceil(y0 / st) * st; y <= y1; y += st) { const t = Date.UTC(y, 0, 1); if (t >= view.a && t <= view.b) out.push([t, String(y)]); }
    } else if (span > 100 * DAY) {
      const d0 = new Date(view.a), months = span / (30.44 * DAY), st = [1, 2, 3, 6].find((s) => room(months / s)) || 6;
      for (let y = d0.getUTCFullYear(), m = Math.ceil(d0.getUTCMonth() / st) * st; ; m += st) { const t = Date.UTC(y, m, 1); if (t > view.b) break; if (t >= view.a) { const d = new Date(t); out.push([t, d.getUTCMonth() === 0 ? String(d.getUTCFullYear()) : MON[d.getUTCMonth()]]); } }
    } else {
      const days = span / DAY, st = [2, 7, 14, 28].find((s) => room(days / s)) || 28;
      for (let t = Math.ceil(view.a / (st * DAY)) * st * DAY; t <= view.b; t += st * DAY) { const d = new Date(t); out.push([t, `${d.getUTCDate()} ${MON[d.getUTCMonth()]}`]); }
    }
    return out;
  }

  function draw() {
    if (!alive || !W) return;
    cancelAnimationFrame(raf); raf = requestAnimationFrame(paint);
  }
  function paint() {
    const dpr = window.devicePixelRatio || 1, p = plot();
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0); ctx.clearRect(0, 0, W, H);
    const i0 = Math.max(0, idx(view.a) - 1), i1 = Math.min(points.length - 1, idx(view.b) + 1);
    let lo = Infinity, hi = -Infinity; for (let i = i0; i <= i1; i++) { const v = points[i].v; if (v < lo) lo = v; if (v > hi) hi = v; }
    if (!(hi > lo)) { hi = lo + 1; lo -= 1; }
    const padV = (hi - lo) * 0.1; lo -= padV; hi += padV * 0.6;
    const Y = (v) => p.y + (1 - (v - lo) / (hi - lo)) * p.h;

    ctx.font = `500 11.5px ${C.font}`; ctx.textBaseline = "middle"; ctx.lineWidth = 1;
    const ticks = nice(lo, hi, Math.max(2, Math.round(p.h / 78))), step = ticks.length > 1 ? ticks[1] - ticks[0] : 0;
    for (const v of ticks) {
      const y = Math.round(Y(v)) + 0.5; if (y < p.y + 4 || y > p.y + p.h) continue;
      ctx.strokeStyle = alpha(C.fg, 0.07); ctx.beginPath(); ctx.moveTo(p.x, y); ctx.lineTo(p.x + p.w, y); ctx.stroke();
      ctx.fillStyle = alpha(C.fg, 0.4); ctx.textAlign = "left"; ctx.fillText(yLabel(v, step), p.x + p.w + 10, y);
    }
    ctx.textAlign = "center"; ctx.textBaseline = "alphabetic";
    for (const [t, label] of xTicks(p)) { const x = X(t, p); if (x < p.x + 14 || x > p.x + p.w - 8) continue; ctx.fillStyle = alpha(C.fg, 0.4); ctx.fillText(label, x, H - 8); }

    for (const m of marks) {
      const x = Math.round(X(m.t, p)) + 0.5; if (x < p.x + 2 || x > p.x + p.w - 2) continue;
      ctx.save(); ctx.setLineDash([2, 4]); ctx.strokeStyle = alpha(C.fg, 0.28); ctx.beginPath(); ctx.moveTo(x, p.y + 4); ctx.lineTo(x, p.y + p.h); ctx.stroke(); ctx.restore();
      if (m.label) { ctx.font = `500 12px ${C.font}`; ctx.fillStyle = alpha(C.fg, 0.5); const w = ctx.measureText(m.label).width, right = x + 8 + w < p.x + p.w; ctx.textAlign = right ? "left" : "right"; ctx.fillText(m.label, right ? x + 8 : x - 8, p.y + 14); ctx.font = `500 11.5px ${C.font}`; ctx.textAlign = "center"; }
    }

    ctx.save(); ctx.beginPath(); ctx.rect(p.x, 0, p.w * reveal, H); ctx.clip();
    ctx.beginPath(); for (let i = i0; i <= i1; i++) { const x = X(points[i].t, p), y = Y(points[i].v); if (i === i0) ctx.moveTo(x, y); else ctx.lineTo(x, y); }
    const line = new Path2D(); for (let i = i0; i <= i1; i++) { const x = X(points[i].t, p), y = Y(points[i].v); if (i === i0) line.moveTo(x, y); else line.lineTo(x, y); }
    ctx.lineTo(X(points[i1].t, p), p.y + p.h); ctx.lineTo(X(points[i0].t, p), p.y + p.h); ctx.closePath();
    const g = ctx.createLinearGradient(0, p.y, 0, p.y + p.h); g.addColorStop(0, alpha(C.fg, 0.16)); g.addColorStop(0.75, alpha(C.fg, 0.02)); g.addColorStop(1, alpha(C.fg, 0));
    ctx.fillStyle = g; ctx.fill();
    ctx.lineJoin = "round"; ctx.lineCap = "round"; ctx.lineWidth = 1.75; ctx.strokeStyle = C.fg; ctx.shadowColor = alpha(C.fg, 0.45); ctx.shadowBlur = 10; ctx.stroke(line);
    ctx.shadowBlur = 0;
    const end = points[points.length - 1]; if (end.t <= view.b && reveal >= 1) { const x = X(end.t, p), y = Y(end.v); ctx.fillStyle = alpha(C.fg, 0.18); ctx.beginPath(); ctx.arc(x, y, 7, 0, 6.2832); ctx.fill(); ctx.fillStyle = C.fg; ctx.beginPath(); ctx.arc(x, y, 3, 0, 6.2832); ctx.fill(); }
    ctx.restore();

    if (hover >= 0 && !drag) {
      const pt = points[hover], x = X(pt.t, p), y = Y(pt.v);
      if (x >= p.x && x <= p.x + p.w) {
        ctx.strokeStyle = alpha(C.fg, 0.32); ctx.lineWidth = 1; ctx.beginPath(); ctx.moveTo(Math.round(x) + 0.5, p.y); ctx.lineTo(Math.round(x) + 0.5, p.y + p.h); ctx.stroke();
        ctx.fillStyle = C.accent; ctx.strokeStyle = C.fg; ctx.lineWidth = 2; ctx.beginPath(); ctx.arc(x, y, 5, 0, 6.2832); ctx.fill(); ctx.stroke();
      }
    }
  }

  function size() {
    const r = canvas.getBoundingClientRect(), dpr = window.devicePixelRatio || 1; W = r.width; H = r.height; if (!W || !H) return;
    canvas.width = Math.round(W * dpr); canvas.height = Math.round(H * dpr); cancelAnimationFrame(raf); paint();
  }

  // ---- pointer, wheel, keys
  const local = (e) => { const r = canvas.getBoundingClientRect(); return e.clientX - r.left; };
  const setHover = (x) => { const p = plot(), t = T(Math.min(p.x + p.w, Math.max(p.x, x)), p); let i = idx(t); if (i > 0 && t - points[i - 1].t < points[i].t - t) i--; if (i !== hover) { hover = i; onHover(points[i]); draw(); } };
  const clearHover = () => { if (hover !== -1) { hover = -1; onHover(null); draw(); } };
  const down = (e) => {
    if (e.pointerType === "mouse" && e.button !== 0) return;
    canvas.setPointerCapture?.(e.pointerId); pointers.set(e.pointerId, local(e)); cancelAnimationFrame(anim);
    if (pointers.size === 2) { const [x1, x2] = [...pointers.values()]; pinch = { d: Math.abs(x1 - x2) || 1, mid: (x1 + x2) / 2, view: { ...view } }; drag = null; clearHover(); }
    else { drag = { x: local(e), view: { ...view }, moved: false }; if (e.pointerType !== "mouse") setHover(local(e)); }
  };
  const move = (e) => {
    const x = local(e);
    if (pointers.has(e.pointerId)) pointers.set(e.pointerId, x);
    if (pinch && pointers.size === 2) {
      const [x1, x2] = [...pointers.values()], p = plot(), f = pinch.d / (Math.abs(x1 - x2) || 1), s0 = pinch.view.b - pinch.view.a, t = pinch.view.a + ((pinch.mid - p.x) / p.w) * s0;
      const s = Math.min(B - A, Math.max(minSpan, s0 * f)), k = (pinch.mid - p.x) / p.w; return setView(t - k * s, t - k * s + s);
    }
    if (drag) {
      if (!drag.moved && Math.abs(x - drag.x) > 3) { drag.moved = true; canvas.classList.add("drag"); clearHover(); }
      if (drag.moved) { const p = plot(), dt = ((drag.x - x) / p.w) * (drag.view.b - drag.view.a); return setView(drag.view.a + dt, drag.view.b + dt); }
    }
    if (e.pointerType !== "touch" || !drag?.moved) setHover(x);
  };
  const up = (e) => { pointers.delete(e.pointerId); if (pointers.size < 2) pinch = null; if (!pointers.size) { drag = null; canvas.classList.remove("drag"); } };
  const leave = (e) => { if (e.pointerType === "mouse" && !drag) clearHover(); };
  const wheel = (e) => {
    const zoom = e.ctrlKey || e.metaKey || wheelFree(), side = Math.abs(e.deltaX) > Math.abs(e.deltaY);
    if (!zoom && !side) return;
    e.preventDefault(); const p = plot(), unit = e.deltaMode === 1 ? 16 : 1;
    if (side) { const dt = ((e.deltaX * unit) / p.w) * (view.b - view.a); cancelAnimationFrame(anim); setView(view.a + dt, view.b + dt); }
    else zoomAt(T(local(e), p), Math.exp(Math.max(-60, Math.min(60, e.deltaY * unit)) * (e.ctrlKey ? 0.012 : 0.0022)));
    setHover(local(e));
  };
  const key = (e) => {
    const s = view.b - view.a, mid = (view.a + view.b) / 2;
    if (e.key === "ArrowLeft") animateTo(view.a - s * 0.15, view.b - s * 0.15, 260);
    else if (e.key === "ArrowRight") animateTo(view.a + s * 0.15, view.b + s * 0.15, 260);
    else if (e.key === "+" || e.key === "=") animateTo(mid - s * 0.35, mid + s * 0.35, 260);
    else if (e.key === "-" || e.key === "_") animateTo(mid - s * 0.7, mid + s * 0.7, 260);
    else if (e.key === "Home" || e.key === "0") animateTo(A, B);
    else return;
    e.preventDefault();
  };
  const reset = () => animateTo(A, B);
  canvas.addEventListener("pointerdown", down); canvas.addEventListener("pointermove", move); canvas.addEventListener("pointerup", up); canvas.addEventListener("pointercancel", up);
  canvas.addEventListener("pointerleave", leave); canvas.addEventListener("wheel", wheel, { passive: false }); canvas.addEventListener("dblclick", reset); canvas.addEventListener("keydown", key);
  const ro = new ResizeObserver(size); ro.observe(canvas);
  const retheme = () => { colours(); draw(); }; addEventListener("edge:theme", retheme);
  document.fonts?.ready.then(() => { if (alive) { colours(); draw(); } });

  colours(); size(); report();
  if (!still) { const t0 = performance.now(), run = (now) => { reveal = 1 - Math.pow(1 - Math.min(1, (now - t0) / 1300), 4); paint(); if (reveal < 1 && alive) requestAnimationFrame(run); }; requestAnimationFrame(run); }

  return {
    setRange: (years) => animateTo(years ? Math.max(A, B - years * YEAR) : A, B),
    reset,
    destroy() { alive = false; cancelAnimationFrame(raf); cancelAnimationFrame(anim); ro.disconnect(); removeEventListener("edge:theme", retheme); },
  };
}
