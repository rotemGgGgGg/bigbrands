//@lang=wrun-ts
// NOTE: both versions were fitted on Oct 2023 - Dec 2026. The 10-point version loses money on 2011 - Oct 2023. Demo and study only.
// Range Streak: the 09:00-10:05 New York range of NQ, traded on the first touch of each edge until 13:00.
// Two ready versions and a custom one. The chart shows the range, entries, adds, average price, target and stop,
// and a card counts the current and the best winning streak over the bars loaded on the chart.
// Built for a 1-minute NQ1! or MNQ1! chart. It draws and counts; it does not send orders.

page("Rule");
param.choice("version", ["Streak 4 points", "Target 10 points", "Custom"], "Target 10 points", { label: "Version" });
param.number("c_target", 6, { min: 1, max: 200, step: 0.25, label: "Custom: target, points", when: "version=2" });
param.number("c_stop", 200, { min: 5, max: 1000, step: 1, label: "Custom: stop, points", when: "version=2" });
param.int("c_adds", 1, { min: 0, max: 3, label: "Custom: number of adds", when: "version=2" });
param.number("c_gap", 20, { min: 1, max: 500, step: 1, label: "Custom: points between adds", when: "version=2" });
param.choice("c_filter", ["None", "1H structure", "Day direction"], "1H structure", { label: "Custom: direction filter", when: "version=2" });
param.choice("c_skip", ["None", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday"], "Thursday", { label: "Custom: day to skip", when: "version=2" });
page("Costs");
param.number("slip", 1.25, { min: 0, max: 20, step: 0.25, label: "Entry slippage, points", description: "How much worse than the edge the entry fills" });
param.number("fee", 0.67, { min: 0, max: 20, step: 0.01, label: "Commission per contract, points", description: "Round trip; 0.67 points is $1.34 on MNQ" });
param.number("usd_point", 2, { min: 0.1, max: 1000, step: 0.1, label: "Dollars per point, first entry", description: "2 for one MNQ, 20 for one NQ; every add is the same size again" });

output("range_high", line, overlay, { color: "theme.up", width: 1, label: "Range high", format: "price", description: "High of 09:00-10:05 New York" });
output("range_low", line, overlay, { color: "theme.down", width: 1, label: "Range low", format: "price", description: "Low of 09:00-10:05 New York" });
output("average_price", line, overlay, { color: "theme.text", width: 2, label: "Average price", format: "price", description: "Average entry of the open trade" });
output("target_price", line, overlay, { color: "#16a34a", width: 2, line_style: "dashed", label: "Target", format: "price", description: "Where the whole trade is taken off" });
output("stop_price", line, overlay, { color: "#dc2626", width: 2, line_style: "dashed", label: "Stop", format: "price", description: "Where the whole trade is stopped" });
output("add_price", line, overlay, { color: "#f59e0b", width: 1, line_style: "dotted", label: "Next add", format: "price", description: "Where the next contract is added" });
output("is_long", none, overlay, { description: "1 on the bar a long opens" });
output("is_short", none, overlay, { description: "1 on the bar a short opens" });
output("is_add", none, overlay, { description: "1 on a bar that adds" });
output("is_win", none, overlay, { description: "1 on the bar a trade closes above zero after costs" });
output("is_loss", none, overlay, { description: "1 on the bar a trade closes at or below zero" });
output("long_mark", shape, overlay, { shape: "arrow_up", shape_where: "is_long", location: "below_bar", color: "#2563eb", label: "Long", description: "Long entry" });
output("short_mark", shape, overlay, { shape: "arrow_down", shape_where: "is_short", location: "above_bar", color: "#dc2626", label: "Short", description: "Short entry" });
output("add_mark", shape, overlay, { shape: "diamond", shape_where: "is_add", color: "#f59e0b", label: "Add", description: "A contract added" });
output("win_mark", shape, overlay, { shape: "circle", shape_where: "is_win", color: "#16a34a", label: "Win", description: "Closed with a profit" });
output("loss_mark", shape, overlay, { shape: "cross", shape_where: "is_loss", color: "#dc2626", label: "Loss", description: "Closed with a loss" });
output("streak", none, overlay, { description: "Wins in a row now" });
output("best_streak", none, overlay, { description: "Longest run of wins on the loaded bars" });
output("wins", none, overlay, { description: "Winning trades on the loaded bars" });
output("losses", none, overlay, { description: "Losing trades on the loaded bars" });
output("win_rate", none, overlay, { description: "Winning trades, percent" });
output("net_points", none, overlay, { description: "Points after costs, all contracts" });
output("net_usd", none, overlay, { description: "Dollars after costs, all contracts" });
output("open_usd", none, overlay, { description: "Open result of the running trade, dollars" });
string("status", { max_bytes: 48 });
render.hud("streak_card", { position: "bottom_center", title: "Range Streak", columns: 2, tiles: [
  tile.pill("Now", "status", { headline: true }),
  tile.value("Win streak", "streak", { format: "int" }),
  tile.value("Best streak", "best_streak", { format: "int" }),
  tile.value("Wins", "wins", { format: "int" }),
  tile.value("Losses", "losses", { format: "int" }),
  tile.value("Win rate, %", "win_rate", { format: "0.0" }),
  tile.value("Net points", "net_points", { format: "0.0" }),
  tile.value("Net $", "net_usd", { format: "int" }),
  tile.value("Open $", "open_usd", { format: "int" }),
] });

const RANGE_FROM = 540; // minutes of the New York day: 09:00, 10:05, 13:00, 15:59
const RANGE_TO = 605;
const LAST_ENTRY = 780;
const LAST_BAR = 959;
const TICK = 0.25;
const STOP_SLIP = 0.75;
const CLOSE_SLIP = 0.25;

let clock = new Clock("America/New_York");
let target = 10.0; let stopDist = 300.0; let maxAdds = 2; let gap = 20.0; let filterKind = 2; let skipDay = 3;
let slip = 1.25; let fee = 0.67; let usdPoint = 2.0;

let session = -1; let dayOpen: f64 = NaN; let hi: f64 = NaN; let lo: f64 = NaN; let usedLong = false; let usedShort = false;
let lastClose: f64 = NaN;

// 1H structure: the last hourly close beyond a confirmed hourly swing (two bars on each side).
const hh = new StaticArray<f64>(5); const hl = new StaticArray<f64>(5);
let hourKey = -1; let hourHigh: f64 = NaN; let hourLow: f64 = NaN; let hourClose: f64 = NaN; let hours = 0;
let swingHigh: f64 = NaN; let swingLow: f64 = NaN; let structure = 0;

let side = 0; let entry: f64 = 0.0; let adds = 0; let addedNow = false; // the open trade; side 1 long, -1 short, 0 flat
let winCount = 0; let lossCount = 0; let run = 0; let best = 0; let net = 0.0;
let markWin: f64 = NaN; let markLoss: f64 = NaN; let markAdd: f64 = NaN; let closedNow = false;

function onStart(): void {
  const v = i32(p_version());
  if (v == pc_version_target_10_points) { target = 10.0; stopDist = 300.0; maxAdds = 2; gap = 20.0; filterKind = 2; skipDay = 3; }
  else if (v == pc_version_custom) {
    target = p_c_target(); stopDist = p_c_stop(); maxAdds = i32(p_c_adds()); gap = p_c_gap();
    filterKind = i32(p_c_filter()); skipDay = i32(p_c_skip());
  } else { target = 4.0; stopDist = 200.0; maxAdds = 1; gap = 20.0; filterKind = 1; skipDay = 4; }
  slip = p_slip(); fee = p_fee(); usdPoint = p_usd_point();
}

function closeHour(): void {
  for (let i = 0; i < 4; i += 1) { hh[i] = hh[i + 1]; hl[i] = hl[i + 1]; }
  hh[4] = hourHigh; hl[4] = hourLow; hours += 1;
  if (hours >= 5) {
    if (hh[2] >= Math.max(Math.max(hh[0], hh[1]), Math.max(hh[3], hh[4]))) swingHigh = hh[2];
    if (hl[2] <= Math.min(Math.min(hl[0], hl[1]), Math.min(hl[3], hl[4]))) swingLow = hl[2];
  }
  if (hourClose > swingHigh) structure = 1;
  else if (hourClose < swingLow) structure = -1;
}

function finish(points: f64, price: f64): void {
  const total = f64(adds + 1) * (points - fee);
  net += total;
  if (total > 0.0) { winCount += 1; run += 1; if (run > best) best = run; markWin = price; }
  else { lossCount += 1; run = 0; markLoss = price; }
  side = 0; closedNow = true;
}

// One bar of the open trade: the target first only when neither the stop nor the next add was reached on the same bar.
function manage(open: f64, high: f64, low: f64, close: f64, first: bool): void {
  const s = f64(side);
  let up = side > 0 ? high - entry : entry - low;
  let down = side > 0 ? entry - low : high - entry;
  if (first) { // the part of the entry bar before the entry does not count
    const toHigh = high - open; const toLow = open - low;
    const edgeFirst = side > 0 ? toHigh < toLow : toLow < toHigh;
    if (!edgeFirst) down = (entry - close) * s;
  }
  const average = -gap * f64(adds) / 2.0;
  const nextAdd = adds < maxAdds ? f64(adds + 1) * gap + TICK : 1.0e9;
  if (up >= target + average + TICK && down < stopDist && (first || down < nextAdd)) {
    finish(target, entry + s * (target + average)); return;
  }
  const hitStop = down >= stopDist;
  while (adds < maxAdds && down >= f64(adds + 1) * gap + TICK) { adds += 1; addedNow = true; markAdd = entry - s * gap * f64(adds); }
  const now = -gap * f64(adds) / 2.0;
  if (hitStop) {
    const atOpen = first ? 0.0 : (entry - open) * s;
    const lost = Math.max(stopDist, atOpen) + STOP_SLIP;
    finish(-lost - now, entry - s * lost);
  }
}

function allowed(s: i32, level: f64): bool {
  if (skipDay > 0 && clock.weekday() == skipDay) return false;
  if (filterKind == 1) return structure == s;
  if (filterKind == 2) return (level - dayOpen) * f64(s) > 0.0;
  return true;
}

function onBar(): void {
  const t = bar.time(); const open = bar.open(); const high = bar.high(); const low = bar.low(); const close = bar.close();
  if (isNaN(open) || isNaN(high) || isNaN(low) || isNaN(close)) return;
  clock.update(t);
  const hour = clock.hour(); const minute = hour * 60 + clock.minute();
  const day = clock.dayKey() + (hour >= 18 ? 1 : 0);
  markWin = NaN; markLoss = NaN; markAdd = NaN; addedNow = false; closedNow = false;
  let openedLong = false; let openedShort = false;

  if (side != 0 && (day != session || minute > LAST_BAR)) { // the 16:00 close was missing on the chart: leave at the last price before it
    finish((lastClose - entry) * f64(side) + gap * f64(adds) / 2.0 - CLOSE_SLIP, lastClose);
  }
  const key = clock.dayKey() * 24 + hour;
  if (key != hourKey) { if (hourKey >= 0) closeHour(); hourKey = key; hourHigh = high; hourLow = low; }
  else { if (high > hourHigh) hourHigh = high; if (low < hourLow) hourLow = low; }
  hourClose = close;
  if (day != session) { session = day; dayOpen = open; hi = NaN; lo = NaN; usedLong = false; usedShort = false; }
  if (minute >= RANGE_FROM && minute < RANGE_TO) {
    if (isNaN(hi) || high > hi) hi = high;
    if (isNaN(lo) || low < lo) lo = low;
  }

  if (side != 0) manage(open, high, low, close, false);
  const live = minute >= RANGE_TO && minute < LAST_ENTRY && !isNaN(hi) && !isNaN(lo);
  if (live) {
    if (!usedLong && high >= hi) {
      usedLong = true;
      if (side == 0 && !closedNow && allowed(1, hi)) { side = 1; adds = 0; entry = Math.max(hi, open) + slip; openedLong = true; manage(open, high, low, close, true); }
    }
    if (!usedShort && low <= lo) {
      usedShort = true;
      if (side == 0 && !closedNow && allowed(-1, lo)) { side = -1; adds = 0; entry = Math.min(lo, open) - slip; openedShort = true; manage(open, high, low, close, true); }
    }
  }
  if (side != 0 && minute == LAST_BAR) finish((close - entry) * f64(side) + gap * f64(adds) / 2.0 - CLOSE_SLIP, close);
  lastClose = close;

  const showRange = minute >= RANGE_TO && minute < LAST_ENTRY;
  out_range_high(showRange ? hi : NaN);
  out_range_low(showRange ? lo : NaN);
  const s = f64(side); const avg = entry - s * gap * f64(adds) / 2.0;
  if (side != 0) {
    out_average_price(avg); out_target_price(avg + s * target); out_stop_price(entry - s * stopDist);
    if (adds < maxAdds) out_add_price(entry - s * gap * f64(adds + 1));
  }
  out_is_long(openedLong ? 1.0 : 0.0); out_is_short(openedShort ? 1.0 : 0.0); out_is_add(addedNow ? 1.0 : 0.0);
  out_is_win(isNaN(markWin) ? 0.0 : 1.0); out_is_loss(isNaN(markLoss) ? 0.0 : 1.0);
  out_long_mark(low); out_short_mark(high); out_add_mark(markAdd); out_win_mark(markWin); out_loss_mark(markLoss);
  out_streak(f64(run)); out_best_streak(f64(best)); out_wins(f64(winCount)); out_losses(f64(lossCount));
  const n = winCount + lossCount;
  out_win_rate(n > 0 ? 100.0 * f64(winCount) / f64(n) : NaN);
  out_net_points(net); out_net_usd(net * usdPoint);
  out_open_usd(side != 0 ? (close - avg) * s * f64(adds + 1) * usdPoint : 0.0);
  if (side > 0) str_status(adds > 0 ? "Long, added" : "Long");
  else if (side < 0) str_status(adds > 0 ? "Short, added" : "Short");
  else if (minute >= RANGE_FROM && minute < RANGE_TO) str_status("Building range");
  else if (live) str_status("Waiting for a touch");
  else str_status("Closed");
}
