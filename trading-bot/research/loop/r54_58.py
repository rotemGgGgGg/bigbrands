"""Rounds 54-58 - the queue after round 53 (NQ, sister ES). Pre-registration: loop/RESULTS.md "Rounds 54-58".
  54 long the week after monthly opex | 55 weekend premium (all / high VXN) | 56 high-VXN Asia leg
  57 short 09:30-10:30 after a high-VXN night that rose | 58 month-end overnight
    cd C:\\Users\\User\\bigbrands\\trading-bot\\research
    git pull
    python loop\\r54_58.py        -> loop\\r54_58_results.txt
"""
import os, sys, datetime as dt, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
import battery as B
import r21_s1_poc_ifvg as S1
import r19_qclose as Q
import r34_voltarget as VT
import rolls as RL
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)
R0, C1559, X1555, A03, R1030 = 930, 1319, 1314, 540, 990
V = VT.V; VI = V.index.values; VV = V.values
ROLLWK = {tuple((Q.third_friday(y, m) - dt.timedelta(d)).isocalendar()[:2]) for y in range(2011, 2028) for m in (3, 6, 9, 12) for d in (0, 7)}
OPEXWK = {tuple(Q.third_friday(y, m).isocalendar()[:2]) for y in range(2011, 2028) for m in range(1, 13)}
AFTER = {tuple((dt.date.fromisocalendar(*w, 1) + dt.timedelta(7)).isocalendar()[:2]) for w in OPEXWK}
wk = lambda s: tuple(s["d"].isocalendar()[:2])


def pct(d):
    p = np.searchsorted(VI, np.datetime64(d.normalize())) - 1
    if p < 252: return None
    return float((VV[p - 252:p] < VV[p]).mean())


def vx(q, f):   # f: None = no filter, "hi", "lo"
    if f is None: return True
    if q is None: return False
    return q > 0.67 if f == "hi" else q < 0.33


def r54(sym, cost_mult=1.0, late=0, control=False, **k):
    S = S1.load(sym); cost = S1.COSTS[sym] * cost_mult; Wd = {}; out = []
    for s in S: Wd.setdefault(wk(s), []).append(s)
    for w in sorted(Wd):
        ss = Wd[w]
        if ss[-1]["d"].year < 2012 or len(ss) < 3 or ((w in AFTER) == control): continue
        g = 1.0
        for j, s in enumerate(ss):
            a = float(s["o"][R0 + late]) if j == 0 else float(s["o"][0])
            b = float(s["c"][X1555 + late]) if j == len(ss) - 1 else float(s["c"][-1])
            g *= b / a
        out.append((ss[-1]["d"], g - 1, cost / float(ss[0]["o"][R0 + late])))
    return out


def nights(sym, pick, filt, cost_mult=1.0, late=0):
    """15:59 close of session i -> 09:30 open of session i+1, gap included; roll weeks and > 4-day gaps skipped"""
    S = S1.load(sym); cost = S1.COSTS[sym] * cost_mult; out = []
    for i in range(len(S) - 1):
        a, b = S[i], S[i + 1]
        if b["d"].year < 2012 or (b["d"] - a["d"]).days > 4 or wk(a) in ROLLWK or wk(b) in ROLLWK: continue
        if not pick(a, b) or not vx(pct(a["d"]), filt): continue
        e = float(a["c"][C1559 + late]); x = float(b["o"][R0 + late])
        out.append((b["d"], x / e - 1, cost / e))
    return out


FRI = lambda a, b: a["d"].weekday() == 4 and b["d"].weekday() == 0
WKD = lambda a, b: a["d"].weekday() <= 3 and (b["d"] - a["d"]).days == 1
MEND = lambda a, b: a["d"].month != b["d"].month
NOTMEND = lambda a, b: a["d"].month == b["d"].month


def r55(sym, filt, cost_mult=1.0, late=0, control=False):
    return nights(sym, WKD if control else FRI, filt, cost_mult, late)


def r58(sym, cost_mult=1.0, late=0, control=False, **k):
    return nights(sym, NOTMEND if control else MEND, None, cost_mult, late)


def r56(sym, cost_mult=1.0, late=0, control=False, **k):
    S = S1.load(sym); cost = S1.COSTS[sym] * cost_mult; out = []; G = RL.gaps(sym, S)
    for s in S:
        if s["d"].year < 2012 or not vx(pct(s["d"]), "lo" if control else "hi"): continue
        e = float(s["o"][late]); x = float(s["o"][A03 + late]) - G.get(s["d"], 0.0)     # roll fix (loop/rolls.py)
        out.append((s["d"], x / e - 1, cost / e))
    return out


def r57(sym, cost_mult=1.0, late=0, control=False, **k):
    S = S1.load(sym); cost = S1.COSTS[sym] * cost_mult; out = []
    for s in S:
        if s["d"].year < 2012 or not vx(pct(s["d"]), "lo" if control else "hi"): continue
        if not float(s["o"][R0]) > float(s["o"][0]): continue
        e = float(s["o"][R0 + late]); x = float(s["o"][R1030 + late]); out.append((s["d"], -(x / e - 1), cost / e))
    return out


def go(rnd, name, fn):
    say(f"\n=== ROUND {rnd} - {name} ===")
    net = np.array([g - c for d, g, c in fn("NQ") if d.year <= 2019])
    say(f"2012-19 (one variant): n {len(net)} | avg {1e4 * net.mean():+.1f} bp | t {B._t(net):+.2f} | win {100 * np.mean(net > 0):.0f}%")
    def make(data="main", cost_mult=1.0, late=0, control=False):
        return fn("NQ" if data == "main" else "ES", cost_mult=cost_mult, late=late, control=control)
    v = B.run(f"r{rnd} {name} NQ (sister ES)", make, sister=True, say=say); say(f"VERDICT round {rnd}: {v}"); return v


if __name__ == "__main__":
    S = S1.load("NQ"); E = S1.load("ES")
    say(f"NQ {S[0]['d'].date()} .. {S[-1]['d'].date()} | ES {E[0]['d'].date()} .. {E[-1]['d'].date()} | VXN {V.index[0].date()} .. {V.index[-1].date()}")
    say("Pre-registration: loop/RESULTS.md 'Rounds 54-58'. Costs NQ 1.0 / ES 0.5 pt. Gates: loop/battery.py.")
    R = {}
    R[54] = go(54, "long the week after monthly opex", r54)
    say("\n=== ROUND 55 - weekend premium, Friday 15:59 -> Monday 09:30 ===\nChoice on 2012-19 (highest t, n >= 100):")
    grid = []
    for f in (None, "hi"):
        a = S1.stat(r55("NQ", f), 2012, 2019); grid.append((f, a))
        say(f"  {'every weekend' if f is None else 'VXN top third':14}: n {a[0]:4d} | avg {a[1]:+6.1f} bp | t {a[2]:+5.2f} | win {a[3]:.0f}%")
    ok = [g for g in grid if g[1][0] >= 100] or grid; f55, a = max(ok, key=lambda g: g[1][2])
    say(f"CHOSEN: {'every weekend' if f55 is None else 'VXN top third'} (2012-19 t {a[2]:+.2f}, n {a[0]})")
    def m55(data="main", cost_mult=1.0, late=0, control=False):
        return r55("NQ" if data == "main" else "ES", f55, cost_mult, late, control)
    R[55] = B.run(f"r55 weekend premium ({'all' if f55 is None else 'VXN hi'}) NQ (sister ES)", m55, sister=True, say=say); say(f"VERDICT round 55: {R[55]}")
    R[56] = go(56, "high-VXN Asia leg 18:00 -> 03:00 long", r56)
    R[57] = go(57, "short 09:30 -> 10:30 after a high-VXN night that rose", r57)
    R[58] = go(58, "month-end overnight 15:59 -> 09:30 long", r58)
    say("\nVERDICTS: " + " | ".join(f"{k} {v}" for k, v in R.items()))
    open(os.path.join(H, "r54_58_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
