// The night sky and the liquid glass.
//
// sky()        runs the background video. It stops when the tab is hidden, when the viewer asks for less motion, and when
//              Settings turns it off (theme key "motion").
// refract(el)  bends the backdrop at the element's rim the way a thick glass edge does: an SVG displacement map sized to the
//              element, used as its backdrop-filter. Only Chromium accepts an SVG filter there, so every other browser keeps
//              the plain blur from css/glass.css. If frames get slow it switches itself off for the session.
const THEME_KEY = "edge.theme";
const prefs = () => { try { return JSON.parse(localStorage.getItem(THEME_KEY)) || {}; } catch { return {}; } };
const session = { get: (k) => { try { return sessionStorage.getItem(k); } catch { return null; } }, set: (k, v) => { try { sessionStorage.setItem(k, v); } catch { /* private mode */ } } };

export function sky() {
  const v = document.getElementById("sky"); if (!v) return;
  const calm = matchMedia("(prefers-reduced-motion: reduce)");
  const sync = () => { if (prefs().motion !== false && !calm.matches && !document.hidden) v.play().catch(() => { /* autoplay refused: the poster stays */ }); else v.pause(); };
  document.addEventListener("visibilitychange", sync);
  calm.addEventListener?.("change", sync);
  addEventListener("edge:theme", sync);
  sync();
}

// ---------------------------------------------------------------- refraction
const CHROMIUM = navigator.userAgentData ? navigator.userAgentData.brands.some((b) => b.brand === "Chromium") : /Chrome\/\d+/.test(navigator.userAgent) && !/CriOS|FxiOS/.test(navigator.userAgent);
const SLOW = "edge.lg.slow";
const asked = new Map();                                  // element -> options, for every slab that wants the effect
const live = new Map();                                   // element -> { filter, ro, timer }, for those that have it now
let seq = 0, watching = false;

export const refractionState = () => (!CHROMIUM ? "unsupported" : prefs().refract === false ? "off" : prefs().refract !== true && session.get(SLOW) === "1" ? "slow" : "on");
const wanted = () => refractionState() === "on";

// R and G hold how far (and which way) each pixel looks sideways; 128 is "straight through". Only a band at the rim is bent:
// it looks toward the inside of the slab, most at the very edge, easing to nothing where the bevel ends.
function bevelMap(w, h, r, bezel) {
  const c = document.createElement("canvas"); c.width = w; c.height = h;
  const g = c.getContext("2d"), im = g.createImageData(w, h), d = im.data, hx = w / 2, hy = h / 2;
  for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) {
    const px = i + 0.5 - hx, py = j + 0.5 - hy, qx = Math.abs(px) - (hx - r), qy = Math.abs(py) - (hy - r);
    const ox = Math.max(qx, 0), oy = Math.max(qy, 0), out = Math.hypot(ox, oy), inside = r - out - Math.min(Math.max(qx, qy), 0);   // distance in from the edge
    let nx = 0, ny = 0, m = 0;
    if (inside >= 0 && inside < bezel) {
      if (qx > 0 && qy > 0) { nx = ox / (out || 1); ny = oy / (out || 1); } else if (qx > qy) nx = 1; else ny = 1;
      const t = 1 - inside / bezel; m = t * t * (3 - 2 * t);
    }
    const k = (j * w + i) * 4;
    d[k] = 128 - 127 * m * nx * (px < 0 ? -1 : 1); d[k + 1] = 128 - 127 * m * ny * (py < 0 ? -1 : 1); d[k + 2] = 128; d[k + 3] = 255;
  }
  g.putImageData(im, 0, 0);
  return c.toDataURL("image/png");
}

export function refract(el, opts = {}) {
  if (!el) return () => {};
  asked.set(el, opts);
  if (wanted()) apply(el, opts);
  return () => { asked.delete(el); unrefract(el); };
}

function apply(el, { bezel = 18, depth = 11 } = {}) {
  if (live.has(el)) return;
  const defs = document.getElementById("lg-defs"); if (!defs) return;
  const NS = "http://www.w3.org/2000/svg", id = `lg-${++seq}`;
  const filter = document.createElementNS(NS, "filter"), image = document.createElementNS(NS, "feImage"), bend = document.createElementNS(NS, "feDisplacementMap");
  filter.setAttribute("id", id); filter.setAttribute("x", "0"); filter.setAttribute("y", "0"); filter.setAttribute("width", "100%"); filter.setAttribute("height", "100%");
  filter.setAttribute("color-interpolation-filters", "sRGB");
  image.setAttribute("preserveAspectRatio", "none"); image.setAttribute("result", "map");          // no x/y/size: it fills the filter region, so it stretches with the element
  bend.setAttribute("in", "SourceGraphic"); bend.setAttribute("in2", "map"); bend.setAttribute("xChannelSelector", "R"); bend.setAttribute("yChannelSelector", "G"); bend.setAttribute("scale", String(depth * 2));
  filter.append(image, bend); defs.append(filter);
  const it = { filter, w: 0, h: 0, timer: 0 };
  const build = () => {
    const w = Math.round(el.offsetWidth), h = Math.round(el.offsetHeight); if (!w || !h || (w === it.w && h === it.h)) return;
    it.w = w; it.h = h;
    const k = w * h > 250000 ? 0.5 : 1;                                                            // big slabs: a half-size map, the gradients are smooth
    const r = Math.min(parseFloat(getComputedStyle(el).borderTopLeftRadius) || 0, w / 2, h / 2);
    image.setAttribute("href", bevelMap(Math.max(2, Math.round(w * k)), Math.max(2, Math.round(h * k)), r * k, bezel * k));
    el.style.setProperty("--lg-refract", `url(#${id})`);
  };
  it.ro = new ResizeObserver(() => { clearTimeout(it.timer); it.timer = setTimeout(build, 120); }); it.ro.observe(el);
  live.set(el, it); build(); watch();
}

function unrefract(el) {
  const it = live.get(el); if (!it) return;
  it.ro.disconnect(); clearTimeout(it.timer); it.filter.remove(); el.style.removeProperty("--lg-refract"); live.delete(el);
}

// Give the effect two seconds; if most frames in that time were slow, drop it and remember for this session.
// Skipped when the viewer switched the effect on by hand in Settings.
function watch() {
  if (watching || prefs().refract === true) return; watching = true;
  let n = 0, slow = 0, last = performance.now();
  const tick = (t) => {
    const dt = t - last; last = t;
    if (n++ > 12 && dt > 42) slow++;
    if (n < 132) return requestAnimationFrame(tick);
    if (slow > 60) { session.set(SLOW, "1"); [...live.keys()].forEach(unrefract); }
  };
  requestAnimationFrame(tick);
}

addEventListener("edge:theme", () => {
  for (const el of [...asked.keys()]) if (!el.isConnected) { asked.delete(el); unrefract(el); }
  if (wanted()) asked.forEach((o, el) => apply(el, o)); else [...live.keys()].forEach(unrefract);
});
