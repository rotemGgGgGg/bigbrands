// The Earth as it is right now: NASA's Blue Marble by day, NASA's city lights by night, and between them the line where the
// sun is rising or setting at this minute. A flat map (plate carrée, the projection the photos are stored in) that you can drag
// and zoom. WebGL, drawn only when something changes; without WebGL it falls back to the day photo on a 2D canvas.
// Photos: img/earth/day.jpg and night.jpg (NASA Visible Earth, public domain).
const RAD = Math.PI / 180;
const quint = (x) => 1 - Math.pow(1 - x, 5);
const wrap = (lon) => ((lon + 540) % 360 + 360) % 360 - 180;

// Where the sun is straight overhead (low-precision solar position from the Astronomical Almanac, good to about 0.01°).
export function subsolar(ms = Date.now()) {
  const d = (ms - 946728000000) / 864e5;                                             // days since 2000-01-01 12:00 UTC
  const g = (357.529 + 0.98560028 * d) * RAD, L = (280.459 + 0.98564736 * d + 1.915 * Math.sin(g) + 0.02 * Math.sin(2 * g)) * RAD;
  const e = (23.439 - 0.00000036 * d) * RAD;
  const dec = Math.asin(Math.sin(e) * Math.sin(L)), ra = Math.atan2(Math.cos(e) * Math.sin(L), Math.cos(L));
  const gmst = 18.697374558 + 24.06570982441908 * d;                                 // Greenwich sidereal time, hours
  return { lon: wrap(ra / RAD - gmst * 15), lat: dec / RAD };
}

const VS = "attribute vec2 p; void main() { gl_Position = vec4(p, 0.0, 1.0); }";
const FS = `
#ifdef GL_FRAGMENT_PRECISION_HIGH
precision highp float;
#else
precision mediump float;
#endif
uniform sampler2D uDay, uNight;
uniform vec2 uRes, uCenter, uSun;
uniform float uScale;
void main() {
  vec2 q = gl_FragCoord.xy - 0.5 * uRes;
  float lon = uCenter.x + q.x / uScale, lat = uCenter.y + q.y / uScale;
  vec2 uv = vec2((lon + 180.0) / 360.0, (90.0 - lat) / 180.0);
  vec3 day = texture2D(uDay, uv).rgb, night = texture2D(uNight, uv).rgb;
  float la = radians(lat), de = radians(uSun.y), ha = radians(lon - uSun.x);
  float c = sin(la) * sin(de) + cos(la) * cos(de) * cos(ha);              // cosine of the sun's angle from straight overhead
  float lit = smoothstep(-0.13, 0.09, c);                                   // 1 in daylight, 0 at night, twilight between
  float lamps = smoothstep(0.09, 0.42, night.r);                            // the night photo is blue except where cities burn
  vec3 dark = night * 0.6 + vec3(1.0, 0.84, 0.58) * lamps * 1.15 + day * 0.03;
  vec3 sun = day * (0.9 + 0.14 * smoothstep(0.0, 0.9, c));
  vec3 col = mix(dark, sun, lit);
  col += vec3(0.24, 0.10, 0.03) * exp(-c * c / 0.008) * 0.2 * (1.0 - 0.7 * lit);   // dusk and dawn: a thin warm band along the line
  gl_FragColor = vec4(col, 1.0);
}`;

async function photo(src) {
  try { const r = await fetch(src); if (!r.ok) throw 0; return await createImageBitmap(await r.blob()); }
  catch { return await new Promise((ok, no) => { const im = new Image(); im.onload = () => ok(im); im.onerror = no; im.src = src; }); }
}

export function earth(canvas, { start = { lon: 26, lat: 9 }, maxZoom = 7, onMove = () => {}, onReady = () => {}, wheelFree = () => true } = {}) {
  const LAT = 86, BAND = 138;                                                         // never show the stretched poles; open on 78 N to 60 S, where people live
  const still = matchMedia("(prefers-reduced-motion: reduce)").matches;
  let W = 0, H = 0, kMin = 1, v = { lon: start.lon, lat: start.lat, k: 0 }, alive = true, raf = 0, anim = 0, ready = false, zoomed = false;
  let gl = null, U = null, ctx2 = null, dayImg = null;
  const pointers = new Map(); let drag = null, pinch = null, vel = { x: 0, y: 0, t: 0 };

  // ---- view
  const fit = () => { kMin = Math.max(W / 360, H / BAND); if (!zoomed || v.k < kMin) v.k = kMin; };
  const settle = () => { v.k = Math.min(kMin * maxZoom, Math.max(kMin, v.k)); const half = H / (2 * v.k); v.lat = Math.min(LAT - half, Math.max(-LAT + half, v.lat)); v.lon = wrap(v.lon); if (LAT - half < -LAT + half) v.lat = 0; };
  const changed = () => { settle(); draw(); onMove(); };
  const project = (lon, lat) => ({ x: W / 2 + wrap(lon - v.lon) * v.k, y: H / 2 - (lat - v.lat) * v.k });
  const at = (x, y) => ({ lon: v.lon + (x - W / 2) / v.k, lat: v.lat - (y - H / 2) / v.k });
  const zoomAt = (x, y, f) => { const before = at(x, y); v.k = Math.min(kMin * maxZoom, Math.max(kMin, v.k * f)); zoomed = v.k > kMin * 1.001; const after = at(x, y); v.lon += before.lon - after.lon; v.lat += before.lat - after.lat; changed(); };
  function tween(to, ms = 900) {
    cancelAnimationFrame(anim); const from = { ...v }, dl = wrap(to.lon - from.lon), t0 = performance.now(); zoomed = to.k > kMin * 1.001;
    if (still) { v = { lon: to.lon, lat: to.lat, k: to.k }; return changed(); }
    const step = (now) => { const e = quint(Math.min(1, (now - t0) / ms)); v.lon = from.lon + dl * e; v.lat = from.lat + (to.lat - from.lat) * e; v.k = from.k * Math.pow(to.k / from.k, e); changed(); if (e < 1 && alive) anim = requestAnimationFrame(step); };
    anim = requestAnimationFrame(step);
  }

  // ---- drawing
  function draw() { if (!alive || !ready) return; cancelAnimationFrame(raf); raf = requestAnimationFrame(paint); }
  function paint() {
    const dpr = Math.min(2, window.devicePixelRatio || 1);
    if (gl) {
      const s = subsolar();
      gl.viewport(0, 0, canvas.width, canvas.height);
      gl.uniform2f(U.res, canvas.width, canvas.height); gl.uniform2f(U.center, v.lon, v.lat); gl.uniform2f(U.sun, s.lon, s.lat); gl.uniform1f(U.scale, v.k * dpr);
      gl.drawArrays(gl.TRIANGLES, 0, 3);
    } else if (ctx2 && dayImg) {
      const px = dayImg.width / 360, sw = (W / v.k) * px, sh = (H / v.k) * px, sy = (90 - v.lat) * (dayImg.height / 180) - sh / 2;
      ctx2.setTransform(dpr, 0, 0, dpr, 0, 0); ctx2.clearRect(0, 0, W, H);
      for (const shift of [-360, 0, 360]) { const sx = (v.lon + shift + 180) * px - sw / 2; ctx2.drawImage(dayImg, sx, sy, sw, sh, 0, 0, W, H); }
    }
  }
  function size() {
    const r = canvas.getBoundingClientRect(), dpr = Math.min(2, window.devicePixelRatio || 1); W = r.width; H = r.height; if (!W || !H) return;
    canvas.width = Math.round(W * dpr); canvas.height = Math.round(H * dpr); fit(); settle(); cancelAnimationFrame(raf); if (ready) paint(); onMove();
  }

  // ---- WebGL
  function texture(unit, img) {
    const max = gl.getParameter(gl.MAX_TEXTURE_SIZE); let src = img;
    if (img.width > max) { const c = document.createElement("canvas"); c.width = max; c.height = max / 2; c.getContext("2d").drawImage(img, 0, 0, c.width, c.height); src = c; }
    const t = gl.createTexture(); gl.activeTexture(gl.TEXTURE0 + unit); gl.bindTexture(gl.TEXTURE_2D, t);
    gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, false); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGB, gl.RGB, gl.UNSIGNED_BYTE, src);
    const pot = (n) => (n & (n - 1)) === 0, mip = pot(src.width) && pot(src.height);
    if (mip) gl.generateMipmap(gl.TEXTURE_2D);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, mip ? gl.LINEAR_MIPMAP_LINEAR : gl.LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, mip ? gl.REPEAT : gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
    const an = gl.getExtension("EXT_texture_filter_anisotropic"); if (an) gl.texParameterf(gl.TEXTURE_2D, an.TEXTURE_MAX_ANISOTROPY_EXT, 4);
  }
  function program() {
    const sh = (type, src) => { const s = gl.createShader(type); gl.shaderSource(s, src); gl.compileShader(s); if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s)); return s; };
    const p = gl.createProgram(); gl.attachShader(p, sh(gl.VERTEX_SHADER, VS)); gl.attachShader(p, sh(gl.FRAGMENT_SHADER, FS)); gl.linkProgram(p);
    if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(p));
    gl.useProgram(p);
    const b = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
    const loc = gl.getAttribLocation(p, "p"); gl.enableVertexAttribArray(loc); gl.vertexAttribPointer(loc, 2, gl.FLOAT, false, 0, 0);
    U = { res: gl.getUniformLocation(p, "uRes"), center: gl.getUniformLocation(p, "uCenter"), sun: gl.getUniformLocation(p, "uSun"), scale: gl.getUniformLocation(p, "uScale") };
    gl.uniform1i(gl.getUniformLocation(p, "uDay"), 0); gl.uniform1i(gl.getUniformLocation(p, "uNight"), 1);
  }
  async function load() {
    try {
      const [day, night] = await Promise.all([photo("img/earth/day.jpg"), photo("img/earth/night.jpg")]); if (!alive) return;
      try { gl = canvas.getContext("webgl", { antialias: false, alpha: false, powerPreference: "low-power" }); if (!gl) throw new Error("no webgl"); program(); texture(0, day); texture(1, night); }
      catch { gl = null; ctx2 = canvas.getContext("2d"); dayImg = day; }
      ready = true; size(); canvas.classList.add("on"); onReady();
    } catch { /* the photos did not load: the frame stays dark */ }
  }
  const lost = (e) => { e.preventDefault(); ready = false; }, restored = () => { gl = null; load(); };
  canvas.addEventListener("webglcontextlost", lost); canvas.addEventListener("webglcontextrestored", restored);

  // ---- pointer, wheel, keys
  const local = (e) => { const r = canvas.getBoundingClientRect(); return { x: e.clientX - r.left, y: e.clientY - r.top }; };
  const down = (e) => {
    if (e.pointerType === "mouse" && e.button !== 0) return;
    canvas.setPointerCapture?.(e.pointerId); const p = local(e); pointers.set(e.pointerId, p); cancelAnimationFrame(anim);
    if (pointers.size === 2) { const [a, b] = [...pointers.values()]; pinch = { d: Math.hypot(a.x - b.x, a.y - b.y) || 1, k: v.k }; drag = null; }
    else { drag = { ...p, lon: v.lon, lat: v.lat }; vel = { x: 0, y: 0, t: performance.now() }; canvas.classList.add("drag"); }
  };
  const move = (e) => {
    if (!pointers.has(e.pointerId)) return; const p = local(e), prev = pointers.get(e.pointerId); pointers.set(e.pointerId, p);
    if (pinch && pointers.size === 2) { const [a, b] = [...pointers.values()], d = Math.hypot(a.x - b.x, a.y - b.y) || 1; return zoomAt((a.x + b.x) / 2, (a.y + b.y) / 2, (pinch.k * (d / pinch.d)) / v.k); }
    if (drag) {
      v.lon = drag.lon - (p.x - drag.x) / v.k; v.lat = drag.lat + (p.y - drag.y) / v.k;
      const now = performance.now(), dt = Math.max(1, now - vel.t); vel = { x: 0.7 * vel.x + 0.3 * ((p.x - prev.x) / dt), y: 0.7 * vel.y + 0.3 * ((p.y - prev.y) / dt), t: now };
      changed();
    }
  };
  const up = (e) => {
    pointers.delete(e.pointerId); if (pointers.size < 2) pinch = null; if (pointers.size) return;
    canvas.classList.remove("drag"); if (!drag) return; drag = null;
    if (still || performance.now() - vel.t > 80 || Math.hypot(vel.x, vel.y) < 0.12) return;      // a throw keeps the map gliding for a moment
    let last = performance.now(); const glide = (now) => { const dt = now - last; last = now; const f = Math.exp(-dt / 260); v.lon -= (vel.x * dt) / v.k; v.lat += (vel.y * dt) / v.k; vel.x *= f; vel.y *= f; changed(); if (alive && Math.hypot(vel.x, vel.y) > 0.02) anim = requestAnimationFrame(glide); };
    anim = requestAnimationFrame(glide);
  };
  const wheel = (e) => {
    if (!(e.ctrlKey || e.metaKey || wheelFree())) return;
    e.preventDefault(); cancelAnimationFrame(anim); const p = local(e), unit = e.deltaMode === 1 ? 16 : 1;
    zoomAt(p.x, p.y, Math.exp(-Math.max(-60, Math.min(60, e.deltaY * unit)) * (e.ctrlKey ? 0.012 : 0.0028)));
  };
  const dbl = (e) => { const p = local(e), to = at(p.x, p.y), k = Math.min(kMin * maxZoom, v.k * 1.9); tween({ lon: to.lon - (p.x - W / 2) / k, lat: to.lat + (p.y - H / 2) / k, k }, 520); };
  const key = (e) => {
    const step = 60 / v.k;
    if (e.key === "ArrowLeft") tween({ ...v, lon: v.lon - step }, 260); else if (e.key === "ArrowRight") tween({ ...v, lon: v.lon + step }, 260);
    else if (e.key === "ArrowUp") tween({ ...v, lat: v.lat + step }, 260); else if (e.key === "ArrowDown") tween({ ...v, lat: v.lat - step }, 260);
    else if (e.key === "+" || e.key === "=") api.zoomBy(1.6); else if (e.key === "-" || e.key === "_") api.zoomBy(1 / 1.6);
    else if (e.key === "0" || e.key === "Home") api.reset(); else return;
    e.preventDefault();
  };
  canvas.addEventListener("pointerdown", down); canvas.addEventListener("pointermove", move); canvas.addEventListener("pointerup", up); canvas.addEventListener("pointercancel", up);
  canvas.addEventListener("wheel", wheel, { passive: false }); canvas.addEventListener("dblclick", dbl); canvas.addEventListener("keydown", key);
  const ro = new ResizeObserver(size); ro.observe(canvas);
  const clock = setInterval(draw, 30000);                                              // the sun moves a quarter of a degree a minute

  const api = {
    project, get size() { return { w: W, h: H }; },
    zoomBy: (f) => tween({ lon: v.lon, lat: v.lat, k: Math.min(kMin * maxZoom, Math.max(kMin, v.k * f)) }, 420),
    flyTo: (lon, lat, zoom = 2.4) => tween({ lon, lat, k: kMin * zoom }),
    reset: () => tween({ lon: start.lon, lat: start.lat, k: kMin }, 700),
    destroy() {
      alive = false; clearInterval(clock); cancelAnimationFrame(raf); cancelAnimationFrame(anim); ro.disconnect();
      canvas.removeEventListener("webglcontextlost", lost); canvas.removeEventListener("webglcontextrestored", restored);
      gl?.getExtension("WEBGL_lose_context")?.loseContext();
    },
  };
  size(); load();
  return api;
}
