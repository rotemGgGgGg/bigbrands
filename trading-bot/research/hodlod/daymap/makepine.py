"""Writes daymap.pine (Pine v5) from pine_*.json + a picture of how it looks on a real day.   python makepine.py"""
import json; from core import *; from PIL import Image, ImageDraw, ImageFont; from pinefit import daily
J = {m: json.load(open(f"pine_{m}.json")) for m in ("NQ", "ES", "GOLD")}; f = lambda x: ", ".join(f"{v:.4f}" for v in x); W = "one slow mid fast fell Mon Tue Thu Fri NFP FOMC".split()
i = pd.date_range("2020-01-01", "2026-12-31"); e = events(i); D = sorted({int(d.strftime("%Y%m%d")) for d in e.index[e.FOMC]} | {20261028, 20261209, 20270127, 20270317, 20270428, 20270609, 20270728, 20270915, 20271027})
def pick(key): return f"mk == \"NQ\" ? array.from({f(key(J['NQ']))}) : mk == \"ES\" ? array.from({f(key(J['ES']))}) : array.from({f(key(J['GOLD']))})"
T = '''//@version=5
// Day Odds Map - where the day's high and low usually end up, with odds that were checked on 2020-2026.
// Lines are fixed at the session open and come only from finished daily bars, so they are the same on every intraday chart.
// Constants are written by research/hodlod/daymap/makepine.py. This is a map of odds, not a buy or sell signal.
indicator("Day Odds Map", overlay=true, max_lines_count=500, max_boxes_count=300, max_labels_count=300)
if not timeframe.isintraday or timeframe.in_seconds() > 3600
    runtime.error("Day Odds Map: use a chart of 1 hour or less")

gM = "Map"
mkIn   = input.string("Auto", "Market numbers", options=["Auto", "NQ", "ES", "GOLD"], group=gM)
daysIn = input.int(10, "Days to show", minval=1, maxval=40, group=gM)
showN  = input.bool(true, "Near zone (half to a third of days get here)", group=gM)
showF  = input.bool(true, "Far zone (one day in 5 to one in 8)", group=gM)
showT  = input.bool(true, "Panel", group=gM)
showA  = input.bool(true, "Asia range (20:00-00:00 New York)", group=gM)
colH   = input.color(color.new(#F2A33A, 0), "High side", group=gM)
colL   = input.color(color.new(#3E8EF7, 0), "Low side", group=gM)
showZ  = input.bool(false, "Colour stretched candles (looks only, tested: does not change the odds)", group="Extra")

root = syminfo.root
mkRoot = str.contains(root, "NQ") or str.contains(root, "NAS") or str.contains(root, "US100") ? "NQ" : str.contains(root, "ES") or str.contains(root, "SPX") or str.contains(root, "US500") ? "ES" : str.contains(root, "GC") or str.contains(syminfo.ticker, "XAU") ? "GOLD" : "NQ"
known = mkRoot != "NQ" or str.contains(root, "NQ") or str.contains(root, "NAS") or str.contains(root, "US100")
mk = mkIn == "Auto" ? mkRoot : mkIn

// weights: base, slow, mid, fast, fell, Mon, Tue, Thu, Fri, jobs report, Fed
var array<float> w  = @W@
var array<float> kU = @U@
var array<float> kD = @D@
var array<float> th = @TH@
var array<float> dn = @DONE@
var array<int> fed = array.from(@FED@)

f_ew(float x, float a) =>
    float e = na
    e := na(e[1]) ? x : a * x + (1 - a) * e[1]
    e
f_daily() =>
    float rg = (high - low) / open
    float s = f_ew(rg, 0.03)
    float m = f_ew(rg, 0.12)
    float q = f_ew(rg, 0.40)
    float r = math.log(close / open)
    [s[1], m[1], q[1], r[1]]
f_phi(float x) =>
    float t = 1 / (1 + 0.2316419 * math.abs(x))
    float p = 0.3989422804 * math.exp(-x * x / 2) * t * (0.319381530 + t * (-0.356563782 + t * (1.781477937 + t * (-1.821255978 + t * 1.330274429))))
    x >= 0 ? 1 - p : p
f_stay(float z, float wild, float shift) =>
    math.max(0.002, math.min(0.998, 2 * f_phi(array.get(th, 0) * z / math.pow(wild, array.get(th, 2)) + shift) - 1))
f_done(float mins) =>
    float x = mins / 30
    int j = int(math.floor(x))
    float lo = j <= 0 ? 0.0 : array.get(dn, math.min(j, 46) - 1)
    float hi = array.get(dn, math.min(j, 45))
    math.min(0.998, math.max(0.002, lo + (hi - lo) * (x - j)))
f_pct(float p) => str.tostring(math.round(p * 100)) + "%"

[dS, dM, dQ, dR] = request.security(syminfo.tickerid, "D", f_daily(), lookahead=barmerge.lookahead_on)

int td = time_tradingday
bool newDay = not na(td[1]) and td != td[1]
int wd = dayofweek(td, "UTC")
int dom = dayofmonth(td, "UTC")
int mon = month(td, "UTC")
int ymd = year(td, "UTC") * 10000 + mon * 100 + dom
bool isFed = array.includes(fed, ymd)
bool isJobs = wd == dayofweek.friday and (mon == 1 ? dom > 3 and dom <= 10 : dom <= 7)

var float op = na
var float sg = na
var float hi = na
var float lo = na
var int t0 = na
var int b0 = na
var int nDays = 0
var array<int> held = array.new_int(8, 0)
var array<float> lv = array.new_float(8, na)
var array<line> ln = array.new_line()
var array<label> lb = array.new_label()
var array<box> bx = array.new_box()
var array<line> oldL = array.new_line()
var array<box> oldB = array.new_box()

if newDay
    // yesterday's lines: did they hold?
    if not na(sg)
        nDays += 1
        for i = 0 to 7
            bool ok = i < 4 ? hi <= array.get(lv, i) : lo >= array.get(lv, i)
            if ok
                array.set(held, i, array.get(held, i) + 1)
    for l in ln
        line.set_x2(l, bar_index - 1)
        array.push(oldL, l)
    for b in bx
        box.set_right(b, bar_index - 1)
        array.push(oldB, b)
    for l in lb
        label.delete(l)
    array.clear(ln)
    array.clear(bx)
    array.clear(lb)
    while array.size(oldL) > 8 * (daysIn - 1)
        line.delete(array.shift(oldL))
    while array.size(oldB) > 4 * (daysIn - 1)
        box.delete(array.shift(oldB))
    op := open
    hi := high
    lo := low
    t0 := time
    b0 := bar_index
    float fell = math.max(0, math.min(3, -dR / dM))
    float x = array.get(w, 0) + array.get(w, 1) * math.log(dS) + array.get(w, 2) * math.log(dM) + array.get(w, 3) * math.log(dQ) + array.get(w, 4) * fell
    x += wd == dayofweek.monday ? array.get(w, 5) : wd == dayofweek.tuesday ? array.get(w, 6) : wd == dayofweek.thursday ? array.get(w, 7) : wd == dayofweek.friday ? array.get(w, 8) : 0.0
    x += (isJobs ? array.get(w, 9) : 0.0) + (isFed ? array.get(w, 10) : 0.0)
    sg := math.exp(x)
    if not na(sg)
        for i = 0 to 7
            float k = i < 4 ? array.get(kU, i) : -array.get(kD, i - 4)
            float y = math.round_to_mintick(op * (1 + k * sg))
            array.set(lv, i, y)
            bool far = i % 4 >= 2
            bool on = far ? showF : showN
            color c = i < 4 ? colH : colL
            array.push(ln, line.new(bar_index, y, bar_index + 1, y, color=on ? color.new(c, far ? 0 : 35) : color(na), width=i % 4 == 2 ? 2 : 1))
            array.push(lb, label.new(bar_index, y, "", style=label.style_label_left, color=color(na), textcolor=on ? c : color(na), size=size.small))
        for i = 0 to 3
            int a = i * 2
            bool on = i % 2 == 1 ? showF : showN
            color c = i < 2 ? colH : colL
            array.push(bx, box.new(bar_index, math.max(array.get(lv, a), array.get(lv, a + 1)), bar_index + 1, math.min(array.get(lv, a), array.get(lv, a + 1)), border_color=color(na), bgcolor=on ? color.new(c, i % 2 == 1 ? 78 : 88) : color(na)))
else if not na(op)
    hi := math.max(hi, high)
    lo := math.min(lo, low)

// live odds
bool ready = not na(sg) and not na(t0)
float mins = ready ? (time_close - t0) / 60000.0 : na
float done = ready ? f_done(mins) : na
float wild = ready ? math.max(0.2, (hi - lo) / (op * sg * math.sqrt(done))) : na
float unit = ready ? op * sg * math.sqrt(1 - done) : na
float pH = ready and mins >= 60 ? f_stay((hi - close) / unit, wild, array.get(th, 1)) : na
float pL = ready and mins >= 60 ? f_stay((close - lo) / unit, wild, array.get(th, 1)) : na

bool hitU = false
bool hitD = false
if ready and array.size(ln) == 8
    hitU := high >= array.get(lv, 2) and hi[1] < array.get(lv, 2) and not newDay
    hitD := low <= array.get(lv, 6) and lo[1] > array.get(lv, 6) and not newDay
    for i = 0 to 7
        line.set_x2(array.get(ln, i), bar_index + 3)
    for i = 0 to 3
        box.set_right(array.get(bx, i), bar_index + 3)
    if barstate.islast
        for i = 0 to 7
            float y = array.get(lv, i)
            bool up = i < 4
            bool was = up ? hi >= y : lo <= y
            string base = i % 4 == 0 ? "50" : i % 4 == 1 ? "64" : i % 4 == 2 ? "80" : "88"
            string now = was ? "passed" : mins >= 60 ? "now " + f_pct(1 - f_stay((up ? y - close : close - y) / unit, wild, 0)) : "opens"
            label.set_xy(array.get(lb, i), bar_index + 4, y)
            label.set_text(array.get(lb, i), (up ? "High " : "Low ") + base + "  " + str.tostring(y, format.mintick) + "  " + now)

// Asia range
bool asia = not na(time(timeframe.period, "2000-0000", "America/New_York"))
var box ab = na
if showA and asia and not asia[1]
    ab := box.new(bar_index, high, bar_index + 1, low, border_color=color.new(color.gray, 60), border_style=line.style_dotted, bgcolor=color.new(color.gray, 92))
else if showA and asia and not na(ab)
    box.set_top(ab, math.max(box.get_top(ab), high))
    box.set_bottom(ab, math.min(box.get_bottom(ab), low))
    box.set_right(ab, bar_index)

plot(ready ? op : na, "Session open", color=color.new(color.gray, 40), style=plot.style_circles)
float z = (close - ta.sma(close, 50)) / ta.stdev(close, 50)
barcolor(showZ and math.abs(z) > 2 ? (z > 0 ? colH : colL) : na)

// panel
var table tb = table.new(position.top_right, 2, 7, bgcolor=color.new(#10151C, 12), border_width=0)
f_row(int r, string a, string b, color c) =>
    table.cell(tb, 0, r, a, text_color=color.new(color.white, 30), text_size=size.small, text_halign=text.align_left)
    table.cell(tb, 1, r, b, text_color=c, text_size=size.small, text_halign=text.align_right)
if showT and barstate.islast and ready
    f_row(0, "Day Odds Map", mk + (known or mkIn != "Auto" ? "" : " numbers, not tested here"), color.white)
    f_row(1, "High is already in", na(pH) ? "after 1 hour" : f_pct(pH), colH)
    f_row(2, "Low is already in", na(pL) ? "after 1 hour" : f_pct(pL), colL)
    f_row(3, "Range vs normal by now", "x" + str.tostring(wild, "#.#"), color.white)
    f_row(4, "Day type", isFed ? "Fed" : isJobs ? "Jobs report" : "Regular", color.white)
    f_row(5, "80 line held, high", nDays > 0 ? f_pct(array.get(held, 2) / float(nDays)) + " of " + str.tostring(nDays) + " days" : "-", colH)
    f_row(6, "80 line held, low", nDays > 0 ? f_pct(array.get(held, 6) / float(nDays)) + " of " + str.tostring(nDays) + " days" : "-", colL)

alertcondition(hitU, "High 80 line reached", "Price reached the line that holds on 80% of days (high side)")
alertcondition(hitD, "Low 80 line reached", "Price reached the line that holds on 80% of days (low side)")
alertcondition(ta.crossover(pH, 0.8), "High probably in", "80% that the day's high is already in")
alertcondition(ta.crossover(pL, 0.8), "Low probably in", "80% that the day's low is already in")
'''
for a, b in (("@W@", pick(lambda j: [j["w"][k] for k in W])), ("@U@", pick(lambda j: j["q"]["up"])), ("@D@", pick(lambda j: j["q"]["dn"])), ("@TH@", pick(lambda j: j["th"])), ("@DONE@", pick(lambda j: j["done"])), ("@FED@", ", ".join(map(str, D)))): T = T.replace(a, b)
open("daymap.pine", "w", encoding="utf-8", newline="\n").write(T); assert T.count("(") == T.count(")") and T.count("[") == T.count("]") and "@W" not in T
# same formulas, step by step as in the Pine file, against pinefit.daily
S, A, r = frame("NQ"); j = J["NQ"]; sg, _ = daily(S); rg = ((S.h - S.l) / S.o).values
def ew(x, a):
    e = x[0]
    for v in x[1:]: e = a * v + (1 - a) * e
    return e
p = rg[:-1]; w = j["w"]; m = ew(p, .12); d = S.index[-1]; x = w["one"] + w["slow"] * np.log(ew(p, .03)) + w["mid"] * np.log(m) + w["fast"] * np.log(ew(p, .4)) + w["fell"] * np.clip(-np.log(S.c.iloc[-2] / S.o.iloc[-2]) / m, 0, 3) + w.get(d.strftime("%a"), 0) + w["NFP"] * S.NFP.iloc[-1] + w["FOMC"] * S.FOMC.iloc[-1]; print("sigma step by step", np.exp(x), "| research", sg.iloc[-1])
n = int(np.flatnonzero(S.index == pd.Timestamp("2026-12-16"))[0]); o, s = S.o.iloc[n], sg.iloc[n]; U = [o * (1 + k * s) for k in j["q"]["up"]]; L = [o * (1 - k * s) for k in j["q"]["dn"]]; print(S.index[n].date(), "open", o, "| high lines", np.round(U, 2), "| low lines", np.round(L, 2), "| real high/low", S.h.iloc[n], S.l.iloc[n])
q = 3; O, Hh, Ll, C = A["o"][n, ::q], A["h"][n].reshape(-1, q).max(1), A["l"][n].reshape(-1, q).min(1), A["c"][n, q - 1::q]; Wd, Ht = 1500, 860; im = Image.new("RGB", (Wd, Ht), "#10151C"); dr = ImageDraw.Draw(im, "RGBA"); F = ImageFont.truetype("arial.ttf", 19); y0, y1 = min(L + [S.l.iloc[n]]) - 40, max(U + [S.h.iloc[n]]) + 40; Y = lambda p_: 70 + (y1 - p_) / (y1 - y0) * (Ht - 130); X_ = lambda t: 25 + t * 12.8
for V, c, nm in ((U, (242, 163, 58), "High"), (L, (62, 142, 247), "Low")):
    for a, al in ((0, 34), (2, 62)): ys = sorted((Y(V[a]), Y(V[a + 1]))); dr.rectangle([X_(0), ys[0], X_(93), ys[1]], fill=c + (al,))
    for y, b in zip(V, (50, 64, 80, 88)): dr.line([X_(0), Y(y), X_(93), Y(y)], fill=c + (255,), width=3 if b == 80 else 1); dr.text((X_(94), Y(y) - 11), f"{nm} {b}   {y:,.2f}", fill=c, font=F)
for t in range(len(O)): x = X_(t) + 5; dr.line([x, Y(Hh[t]), x, Y(Ll[t])], fill="#8794a3", width=1); a, b = sorted((Y(O[t]), Y(C[t]))); dr.rectangle([x - 4, a, x + 4, max(b, a + 1)], fill="#d7dee6" if C[t] >= O[t] else "#56616d")
for hr, lb in ((0, "18:00"), (6, "00:00"), (9, "03:00"), (14, "08:00"), (18, "12:00"), (22, "16:00")): dr.text((X_(hr * 4), Ht - 40), lb, fill="#8794a3", font=F)
dr.text((25, 20), f"Day Odds Map   NQ   {S.index[n].date()}   (New York time)", fill="white", font=F); im.save("preview.png")
