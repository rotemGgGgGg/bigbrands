// Home: the front door. Three slabs of glass over the sky:
//   the book   its equity curve; the big number reads the chart out loud (the whole run, the window in view, or the day under the pointer)
//   the world  a satellite map with today's real daylight, and the two places the book trades; a click opens Flow
//   the side   what those two markets are doing this minute, and the book's numbers in one plain list
// Every number comes from data/algo_book.json through js/book.js, on the account and risk level chosen on The Algo page.
import { icon } from "../icons.js";
import { esc } from "../util.js";
import { state } from "../state.js";
import { loadBook, sizing, bookFacts, usd, SPLIT } from "../book.js";
import { timechart } from "../timechart.js";
import { earth } from "../earth.js";
import { refract } from "../glass.js";
import { chicago, tokyo, clock, left, when, HERE } from "../sessions.js";
import { flag, instrument } from "../marks.js";

const PLACES = [
  { id: "chi", city: "Chicago", what: "Nasdaq-100 futures", tz: "America/Chicago", lon: -87.63, lat: 41.88 },
  { id: "tyo", city: "Tokyo", what: "The yen fix", tz: "Asia/Tokyo", lon: 139.69, lat: 35.69 },
];
const RANGES = [[1, "1Y"], [3, "3Y"], [5, "5Y"], [0, "All"]];
const YEAR = 365.25 * 864e5;
const monthYear = (t) => new Intl.DateTimeFormat("en-GB", { month: "long", year: "numeric", timeZone: "UTC" }).format(new Date(t));
const fullDate = (t) => new Intl.DateTimeFormat("en-GB", { day: "numeric", month: "long", year: "numeric", timeZone: "UTC" }).format(new Date(t));
const shortDate = (t) => new Intl.DateTimeFormat("en-GB", { day: "numeric", month: "short", year: "numeric", timeZone: "UTC" }).format(new Date(t));
// axis labels keep as many decimals as the gap between two gridlines needs ($187.5k, not a rounded $188k)
function axis(v, step = 1000) {
  const a = Math.abs(v), k = step / 1000; let d = 0;
  while (d < 2 && Math.abs(k * Math.pow(10, d) - Math.round(k * Math.pow(10, d))) > 1e-9) d++;
  return `${v < 0 ? "−" : ""}$${a >= 1000 ? `${(a / 1000).toFixed(d)}k` : Math.round(a)}`;
}

export default async function home(main) {
  const J = await loadBook();
  state.context = "Home: the book's equity curve, its numbers, and the two markets it trades.";
  if (!J?.curve?.length) { main.innerHTML = `<div class="gx hx"><div class="hx-err lg">The book's data file could not be loaded.</div></div>`; return; }

  const Z = sizing(J), F = bookFacts(J), f = Z.perR;
  const pts = J.curve.map(([d, r]) => ({ t: Date.parse(`${d}T00:00:00Z`), v: r * f }));
  let peak = -Infinity; for (const p of pts) { peak = Math.max(peak, p.v); p.dd = p.v - peak; }
  const first = pts[0], lastPt = pts[pts.length - 1];
  const status = String(J.status || "").replace(/(\d{4})-(\d{4})/, "$1–$2");
  const cell = (value, label, cls = "", drop = "") => `<div class="${drop}"><b class="num ${cls}">${value}</b><span>${label}</span></div>`;   // drop: which cells a short window lets go of first
  const years = (J.years || []).map((y) => ({ year: y.year, v: (y.R ?? 0) * f }));
  const top = Math.max(1, ...years.map((y) => y.v)), low = Math.min(0, ...years.map((y) => y.v)), span = top - low;
  const rest = F.best && F.worst ? `Worst year ${usd(F.worst.R * f, true)}, best ${usd(F.best.R * f, true)}` : "";

  main.innerHTML = `
  <div class="gx hx">
    <section class="hx-eq lg" aria-label="The book"><div class="hx-eq-in">
      <div class="hx-read">
        <p class="hx-num num" id="hx-num"></p>
        <p class="hx-cap" id="hx-cap"></p>
        <p class="hx-sub" id="hx-sub"></p>
      </div>
      <div class="hx-tools">
        <div class="seg" id="hx-seg" role="group" aria-label="Time range" style="--n:${RANGES.length};--i:${RANGES.length - 1}"><i class="lg-chip"></i>${RANGES.map(([y, l]) => `<button type="button" data-y="${y}" aria-pressed="${y === 0}">${l}</button>`).join("")}</div>
        <button class="gbtn lg-chip" id="hx-eq-full" type="button" aria-label="Fill the window with the chart" title="Fill the window">${icon("expand", 15)}</button>
      </div>
      <div class="hx-chart"><canvas id="hx-chart" tabindex="0" role="img" aria-label="Profit of the book from ${esc(monthYear(first.t))} to ${esc(monthYear(lastPt.t))}, ending at ${esc(usd(lastPt.v, true))}. Arrow keys move through time, plus and minus zoom, Home shows everything."></canvas></div>
    </div></section>

    <section class="hx-map" aria-label="Where the book trades">
      <canvas class="hx-earth" id="hx-earth" tabindex="0" role="img" aria-label="Satellite map of the Earth with daylight as it is right now. Arrow keys move the map, plus and minus zoom, zero resets it."></canvas>
      <div class="hx-mks" id="hx-mks">${PLACES.map((p) => `<a class="mk" data-m="${p.id}" href="flow/index.html" aria-label="${p.city}, ${p.what}. Open Flow."><span class="mk-dot"></span><span class="mk-tag lg"><i class="st"></i>${flag(p.id)}${p.city}<time></time><span class="go">${icon("arrowUpRight", 13, 2)}</span></span></a>`).join("")}</div>
      <div class="hx-mapcap lg">Sunlight right now</div>
      <div class="hx-mapctl">
        <div class="pair lg"><button class="gbtn" type="button" data-z="out" aria-label="Zoom out">${icon("minus", 15, 2)}</button><button class="gbtn" type="button" data-z="in" aria-label="Zoom in">${icon("plus", 15, 2)}</button></div>
        <div class="solo lg"><button class="gbtn" id="hx-map-full" type="button" aria-label="Fill the window with the map" title="Fill the window">${icon("expand", 15)}</button></div>
      </div>
    </section>

    <aside class="hx-side lg" aria-label="Markets and numbers">
      <div class="hx-sec">
        <h2>Markets</h2>
        ${PLACES.map((p) => `<div class="hx-mkt lg-chip" data-m="${p.id}" role="button" tabindex="0" aria-label="Show ${p.city} on the map">
          <div class="r1"><span class="who">${flag(p.id)}<b>${p.city}</b></span><span class="tm num"></span></div>
          <div class="now"><i></i><span></span><em>${instrument(p.id)}${p.what}</em><a class="hx-flow" href="flow/index.html" aria-label="Open Flow for ${p.city}">Flow ${icon("arrowUpRight", 13, 2)}</a></div>
          <div class="next"></div>
        </div>`).join("")}
      </div>
      <div class="hx-sec bk">
        <h2>The book<small title="${esc(status)} After costs, not compounded.">${esc(status.split(";")[0])}</small></h2>
        <div class="bk-avg"><b class="num">${usd(F.avgYear * f, true)}</b><span>a year, on average</span></div>
        <div class="bk-years" id="bk-years" role="img" aria-label="Profit in each year from ${years[0]?.year} to ${years[years.length - 1]?.year}. ${esc(rest)}.">
          ${years.map((y, i) => `<i class="${y.v < 0 ? "dn" : ""}${i === years.length - 1 && years.length > 1 ? " part" : ""}"><span style="height:${(Math.abs(y.v) / span * 100).toFixed(1)}%;${y.v < 0 ? "top" : "bottom"}:${((y.v < 0 ? top : -low) / span * 100).toFixed(1)}%"></span></i>`).join("")}
        </div>
        <div class="bk-axis"><span>${years[0]?.year ?? ""}</span><em id="bk-tip">${rest}</em><span>${years[years.length - 1]?.year ?? ""}</span></div>
        <div class="bk-grid">
          ${cell(`${F.yearsUp} of ${F.years}`, "winning years")}
          ${F.maxdd != null ? cell(`${usd(F.maxdd * f)}<small>${Math.abs((F.maxdd * f / Z.account) * 100).toFixed(1)}%</small>`, "deepest drawdown", "neg") : ""}
          ${F.sharpe != null ? cell(F.sharpe.toFixed(2), "Sharpe", "", "p2") : ""}
          ${F.unseen != null ? cell(F.unseen.toFixed(2), `Sharpe from ${SPLIT}`, "", "p2") : ""}
          ${F.months ? cell(`${F.monthsUp} of ${F.months}`, "winning months", "", "p1") : ""}
          ${F.trades ? cell(Math.round(F.trades).toLocaleString("en-US"), "trades a year", "", "p1") : ""}
        </div>
      </div>
      <div class="hx-sec push"><a class="hx-more" href="#algo"><span>Every test and every month</span>${icon("arrowRight", 15)}</a></div>
    </aside>
  </div>`;

  const $ = (s) => main.querySelector(s), root = $(".hx"), numEl = $("#hx-num"), capEl = $("#hx-cap"), subEl = $("#hx-sub"), seg = $("#hx-seg");
  const off = [];                                                    // everything to undo when the page is left
  const scrollFree = () => !!root.querySelector(".is-full") || main.scrollHeight <= main.clientHeight + 1;   // may the wheel zoom, or does the page need it to scroll?

  // ---- the book: the number above the chart always says what the chart shows
  let view = null, under = null;
  const text = (el, html) => { if (el.innerHTML !== html) el.innerHTML = html; };
  const big = (s) => { text(numEl, s); numEl.style.setProperty("--ch", String(Math.max(9, s.length))); };   // the length sizes the type when the number stands beside the chart
  function read() {
    if (!view) return;
    const base = view.before ? view.before.v : 0;
    if (under) {
      big(usd(under.v - base, true));
      text(capEl, fullDate(under.t));
      text(subEl, under.dd < -0.5 ? `<span class="neg">${usd(-under.dd)}</span> below its high` : "At a new high");
    } else if (view.all) {
      big(usd(lastPt.v, true));
      text(capEl, `Since ${esc(monthYear(first.t))} on a ${usd(Z.account)} account${Z.level === "Normal" ? "" : `, ${Z.level.toLowerCase()} risk`}`);
      text(subEl, "");
    } else {
      big(usd(view.to.v - base, true));
      text(capEl, `${shortDate(view.from.t)} to ${shortDate(view.to.t)}`);
      text(subEl, `Out of ${usd(lastPt.v, true)} since ${esc(monthYear(first.t))}`);
    }
  }
  const chart = timechart($("#hx-chart"), {
    points: pts, yLabel: axis, wheelFree: scrollFree,
    marks: [{ t: Date.UTC(SPLIT, 0, 1), label: `Built before ${SPLIT}, tested after` }],
    onHover: (p) => { under = p; read(); },
    onView: (v) => {
      view = v; read();
      const span = v.b - v.a, atEnd = v.b >= lastPt.t - 864e5, i = v.all ? RANGES.length - 1 : atEnd ? RANGES.findIndex(([y]) => y && Math.abs(span - Math.min(y * YEAR, lastPt.t - first.t)) < 3 * 864e5) : -1;
      seg.toggleAttribute("data-none", i < 0); if (i >= 0) seg.style.setProperty("--i", i);
      seg.querySelectorAll("button").forEach((b, j) => b.setAttribute("aria-pressed", String(j === i)));
    },
  });
  off.push(() => chart.destroy());
  seg.addEventListener("click", (e) => { const b = e.target.closest("button"); if (b) chart.setRange(+b.dataset.y || null); });

  // ---- the year bars: point at one and the line under them names it
  const bars = $("#bk-years"), tip = $("#bk-tip");
  if (bars && years.length) {
    const cols = [...bars.children];
    const show = (i) => { cols.forEach((c, j) => c.classList.toggle("on", j === i)); text(tip, i < 0 ? rest : `${years[i].year}${i === years.length - 1 && years.length > 1 ? " so far" : ""}: ${usd(years[i].v, true)}`); };
    bars.addEventListener("pointermove", (e) => { const r = bars.getBoundingClientRect(); show(Math.max(0, Math.min(cols.length - 1, Math.floor(((e.clientX - r.left) / r.width) * cols.length)))); });
    bars.addEventListener("pointerleave", () => show(-1));
  }

  // ---- the world
  const marks = PLACES.map((p) => ({ ...p, el: $(`.mk[data-m="${p.id}"]`), card: $(`.hx-mkt[data-m="${p.id}"]`) }));
  let E = null;
  const place = () => {
    if (!E) return;
    const { w, h } = E.size;
    for (const m of marks) {
      const p = E.project(m.lon, m.lat), seen = p.x > -8 && p.x < w + 8 && p.y > -8 && p.y < h + 8;
      m.el.style.display = seen ? "" : "none"; if (!seen) continue;
      m.el.classList.toggle("flip", p.x > w - 190);
      m.el.style.transform = `translate(${m.el.classList.contains("flip") ? p.x - m.el.offsetWidth : p.x}px, ${p.y}px)`;
    }
  };
  E = earth($("#hx-earth"), { onMove: place, wheelFree: scrollFree });
  place(); off.push(() => E.destroy());
  main.querySelectorAll("[data-z]").forEach((b) => b.addEventListener("click", () => E.zoomBy(b.dataset.z === "in" ? 1.7 : 1 / 1.7)));
  let focused = null;
  for (const m of marks) {
    const go = () => { if (focused === m.id) { focused = null; E.reset(); } else { focused = m.id; E.flyTo(m.lon, m.lat); } };
    m.card.addEventListener("click", (e) => { if (!e.target.closest("a")) go(); });
    m.card.addEventListener("keydown", (e) => { if ((e.key === "Enter" || e.key === " ") && e.target === m.card) { e.preventDefault(); go(); } });
    const pair = (a, b) => { a.addEventListener("pointerenter", () => b.classList.add("hl")); a.addEventListener("pointerleave", () => b.classList.remove("hl")); };
    pair(m.card, m.el); pair(m.el, m.card);
  }
  for (const el of main.querySelectorAll(".hx-mks .mk-tag, .hx-mapcap, .hx-mapctl .lg")) off.push(refract(el, { bezel: 10, depth: 8 }));
  off.push(refract($(".hx-eq"), { bezel: 20, depth: 12 }), refract($(".hx-side"), { bezel: 20, depth: 12 }));

  // ---- the clocks: one tick a second, the page is touched only when a word changes
  const far = HERE && HERE !== "America/New_York";
  function tick() {
    const now = Date.now(), c = chicago(now), t = tokyo(now);
    const paint = (m, open, word, line, small) => {
      const tm = clock(m.tz, now);
      text(m.card.querySelector(".tm"), tm); text(m.el.querySelector("time"), tm);
      m.card.querySelector(".now i").classList.toggle("open", open); m.el.querySelector(".st").classList.toggle("open", open);
      text(m.card.querySelector(".now span"), word); text(m.card.querySelector(".next"), `${line}<small>${small}</small>`);
    };
    paint(marks[0], c.open, c.holiday ? "US holiday" : c.open ? "Open" : "Closed",
      c.inSession ? `Day session, ${left(c.at - now)} left` : `Day session opens in ${left(c.at - now)}`,
      `${c.inSession ? "Ends" : "Opens"} ${when("America/New_York", c.at, now)} in New York${far ? `, ${when(HERE, c.at, now)} for you` : ""}`);
    const fx = t.fix;
    paint(marks[1], t.open, t.open ? "Open" : "Closed",
      !fx ? "No fix on the calendar" : fx.on ? `Fix trade is on, ${left(fx.end - now)} left` : `Next fix in ${left(fx.at - now)}`,
      !fx ? "" : `${fx.on ? "Began" : "Starts"} ${when("Asia/Tokyo", fx.at, now)} in Tokyo${HERE && HERE !== "Asia/Tokyo" ? `, ${when(HERE, fx.at, now)} for you` : ""}`);
  }
  tick(); const timer = setInterval(tick, 1000); off.push(() => clearInterval(timer));

  // ---- a slab can fill the window
  let shade = null;
  function full(el, btn, on) {
    el.classList.toggle("is-full", on); btn.innerHTML = icon(on ? "shrink" : "expand", 15); btn.setAttribute("aria-label", on ? "Back to the page" : btn.dataset.label);
    shade?.remove(); shade = null;
    if (on) { shade = document.createElement("div"); shade.className = "hx-shade"; shade.addEventListener("click", () => full(el, btn, false)); root.append(shade); btn.focus(); }
  }
  for (const [el, btn] of [[$(".hx-eq"), $("#hx-eq-full")], [$(".hx-map"), $("#hx-map-full")]]) { btn.dataset.label = btn.getAttribute("aria-label"); btn.addEventListener("click", () => full(el, btn, !el.classList.contains("is-full"))); }
  const esc_ = (e) => { if (e.key !== "Escape") return; const el = root.querySelector(".is-full"); if (el) { e.stopPropagation(); full(el, el.querySelector(".gbtn[id]"), false); } };
  addEventListener("keydown", esc_, true); off.push(() => removeEventListener("keydown", esc_, true));

  return () => off.forEach((fn) => { try { fn(); } catch { /* already gone */ } });
}
