"""G11 (autumn effect) and G12 (real-yield momentum), pre-registered in fxgold/PLAN.md. Reads $EDGE_DATA/duka/XAUUSD.npz
and fxgold/DFII10.csv (FRED, 10-year TIPS yield). Usage: python trading-bot/research/fxgold/gold_daily.py"""
import os, sys, csv, datetime as dt
import numpy as np
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(os.path.expanduser(os.environ.get("EDGE_DATA", "~/edge-data")), "duka")
NY, UTC = ZoneInfo("America/New_York"), dt.timezone.utc
COST, SPLIT = 0.40, 2020
OUT = []
def say(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); OUT.append(s)

z = np.load(os.path.join(DATA, "XAUUSD.npz")); o = np.argsort(z["t"]); T = z["t"].astype(np.int64)[o]; C = z["c"].astype(float)[o]
def at(d):
    m = int(dt.datetime(d.year, d.month, d.day, 17, 0, tzinfo=NY).astimezone(UTC).timestamp() // 60); i = np.searchsorted(T, m, side="right") - 1
    return C[i] if i >= 0 and m - T[i] <= 30 else None
days = sorted({dt.date(1970, 1, 1) + dt.timedelta(int(x)) for x in np.unique(T // 1440)})
px = [(d, at(d)) for d in days if d.weekday() < 5 and d.year >= 2012]; px = [(d, p) for d, p in px if p is not None]
ry = {}
for r in csv.DictReader(open(os.path.join(HERE, "DFII10.csv"))):
    try: ry[dt.date.fromisoformat(r["observation_date"])] = float(r["DFII10"])
    except (ValueError, KeyError): pass
say(f"Gold daily (fxgold/PLAN.md G11-G12). {len(px)} closes {px[0][0]} .. {px[-1][0]}, real yield to {max(ry)}. Cost ${COST} a trade.")

def st(rows):
    x = np.array([r[1] for r in rows]); yrs = np.array([r[0].year for r in rows])
    if len(x) < 5: return dict(n=len(x), m=np.nan, t=np.nan, w=np.nan, yu=np.nan)
    return dict(n=len(x), m=x.mean(), t=x.mean() / (x.std(ddof=1) / np.sqrt(len(x))) if x.std() > 0 else np.nan, w=(x > 0).mean(),
                yu=np.mean([x[yrs == y].sum() > 0 for y in np.unique(yrs)]))
def fm(s, u=1e4, un="bp"): return f"n {s['n']:5d}  {s['m']*u:+8.2f} {un}  t {s['t']:+5.2f}  win {s['w']*100:4.1f}%  years+ {s['yu']*100:3.0f}%"

# ---------------------------------------------------------------- G11 autumn effect
say("\nG11 autumn effect: long September and November (fixed from Baur 2013; every year here is unseen)")
last = {}
for d, p in px: last[(d.year, d.month)] = (d, p)                     # the last close of each month
months = sorted(last)
mret = {}
for i in range(1, len(months)):
    (y, m) = months[i]; a = last[months[i - 1]][1]; b = last[months[i]][1]; mret[(y, m)] = (b - a) / a
rows = [(dt.date(y, m, 1), r - COST / last[(y, m)][1]) for (y, m), r in mret.items() if m in (9, 11)]
s = st(rows); say(f"  Sep + Nov, long      {fm(s)}")
oth = [r for (y, m), r in mret.items() if m not in (9, 11)]
say(f"  other 10 months      mean {np.mean(oth)*1e4:+.1f} bp a month (before costs), {len(oth)} months")
for m in range(1, 13):
    x = [r for (y, mm), r in mret.items() if mm == m]
    say(f"    {dt.date(2000, m, 1):%b}: {np.mean(x)*1e4:+7.1f} bp, up {np.mean(np.array(x) > 0)*100:3.0f}% of {len(x)} years")
gates = [("mean > 0", s["m"] > 0), ("t >= 2.0", s["t"] >= 2.0), ("years+ >= 60%", s["yu"] >= 0.6), ("beats the other months", s["m"] > np.mean(oth))]
say("  G11: " + ", ".join(f"{g} {'OK' if ok else 'FAIL'}" for g, ok in gates) + f"  ->  {'PASS' if all(ok for _, ok in gates) else 'DEAD'}")

# ---------------------------------------------------------------- G12 real-yield momentum
say("\nG12 real-yield momentum (10-year TIPS yield), daily, side chosen by the yield's last L days")
ryd = sorted(ry); ryv = np.array([ry[d] for d in ryd])
def ry_at(d):
    i = np.searchsorted(np.array([x.toordinal() for x in ryd]), d.toordinal(), side="right") - 1
    return i if i >= 0 else None
ordd = np.array([x.toordinal() for x in ryd])
def rows_for(L, own=False):
    out = []
    for i in range(61, len(px) - 1):
        d, p = px[i]; q = px[i + 1][1]
        if own: s_ = 1 if p > px[i - L][1] else -1
        else:
            j = np.searchsorted(ordd, d.toordinal() - 1, side="right") - 1          # yesterday's yield (published the next morning)
            if j - L < 0: continue
            ch = ryv[j] - ryv[j - L]
            if ch == 0: continue
            s_ = -1 if ch > 0 else 1
        out.append((px[i + 1][0], s_ * (q - p) / p - COST / p, s_ * (q - p) / p - 2 * COST / p))
    return out
IS = lambda r: [x for x in r if x[0].year < SPLIT]; OS = lambda r: [x for x in r if x[0].year >= SPLIT]
res = []
for L in (5, 20, 60):
    r = rows_for(L); s_ = st(IS(r)); say(f"  L {L:2d}  2012-19 {fm(s_)}   {SPLIT}-end {fm(st(OS(r)))}"); res.append((s_["t"], L, r))
t_, L, r = max(res, key=lambda x: -9 if x[0] != x[0] else x[0]); say(f"  chosen on 2012-19: L {L}")
o_ = OS(r); s = st(o_); s2 = st([(x[0], x[2]) for x in o_]); c = st(OS(rows_for(L, own=True)))
rng = np.random.default_rng(6); x1 = np.array([x[1] for x in o_]); cc = x1 - np.array([x[2] for x in o_]); raw = x1 + cc
ps = float(np.mean([(raw * rng.choice([-1, 1], len(raw)) - cc).mean() >= x1.mean() for _ in range(2000)]))
say(f"  JUDGED {SPLIT}-end {fm(s)} | 2x costs {s2['m']*1e4:+.2f} bp | side placebo p {ps:.3f} | control (gold's own momentum) {c['m']*1e4:+.2f} bp")
gates = [("t >= 2.0", s["t"] >= 2.0), ("> 0 at 2x costs", s2["m"] > 0), ("years+ >= 60%", s["yu"] >= 0.6), ("side placebo p < 0.05", ps < 0.05), ("beats its control", s["m"] > c["m"])]
say("  G12: " + ", ".join(f"{g} {'OK' if ok else 'FAIL'}" for g, ok in gates) + f"  ->  {'PASS' if all(ok for _, ok in gates) else 'DEAD'}")
open(os.path.join(HERE, "gold_daily_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
