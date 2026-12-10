"""G13 in fxgold/PLAN.md: gold FVG, a wick through the far edge that closes back inside -> enter. Reads
$EDGE_DATA/duka/XAUUSD.npz. Usage: python trading-bot/research/fxgold/gold_fvg2.py -> writes fxgold/gold_fvg2_results.txt"""
import os, sys, datetime as dt
import numpy as np
from zoneinfo import ZoneInfo

DATA = os.path.join(os.path.expanduser(os.environ.get("EDGE_DATA", "~/edge-data")), "duka")
NY = ZoneInfo("America/New_York")
TICK, COST, HOLD, EXPIRE, SPLIT = 0.10, 0.40, 240, 20, 2020
TFS, RS = (5, 15, 60), (2.0, 3.0)
WIN = {"all day": (0, 24 * 60), "NY AM 08-11": (8 * 60, 11 * 60)}
OUT = []
def say(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); OUT.append(s)

z = np.load(os.path.join(DATA, "XAUUSD.npz")); o = np.argsort(z["t"])
T = z["t"].astype(np.int64)[o]; Op = z["o"].astype(float)[o]; H = z["h"].astype(float)[o]; L = z["l"].astype(float)[o]; C = z["c"].astype(float)[o]
k0 = T >= int(dt.datetime(2012, 1, 1, tzinfo=dt.timezone.utc).timestamp() // 60); T, Op, H, L, C = T[k0], Op[k0], H[k0], L[k0], C[k0]
N = len(T)
day = T // 1440; ud, inv = np.unique(day, return_inverse=True)
off = np.array([int(dt.datetime.fromtimestamp(int(d) * 86400 + 43200, NY).utcoffset().total_seconds() // 60) for d in ud])[inv]
nym = (T + off) % 1440; year = np.array([dt.datetime.fromtimestamp(int(d) * 86400, dt.timezone.utc).year for d in ud])[inv]
say(f"Gold FVG wick rejection (fxgold/PLAN.md G13). {N:,} minutes. Choice 2012-19, judged {SPLIT}-end. R after ${COST} costs.")

def bars(tf):
    g = T // tf; cut = np.flatnonzero(np.diff(g)) + 1; st = np.r_[0, cut]; en = np.r_[cut, N] - 1
    return st, en, Op[st], np.maximum.reduceat(H, st), np.minimum.reduceat(L, st), C[en]

def sim(i, s, e, stop, R):
    """from 1-minute index i, entry e, side s: R after costs."""
    risk = s * (e - stop)
    if risk <= 0: return None
    tgt = e + s * R * risk; end = min(i + HOLD, N); h, l = H[i:end], L[i:end]
    hs = (l <= stop) if s > 0 else (h >= stop); ht = (h >= tgt) if s > 0 else (l <= tgt)
    si = hs.argmax() if hs.any() else HOLD; ti = ht.argmax() if ht.any() else HOLD
    pnl = -risk if (si <= ti and si < end - i) else R * risk if ti < end - i else s * (C[end - 1] - e)
    return (pnl - COST) / risk, risk

def events(tf):
    """rejections and G3-style limit fills: lists of (1-min index of entry, side, entry, stop) per kind."""
    st, en, bo, bh, bl, bc = bars(tf); rej, lim = [], []
    for side in (1, -1):
        ok = (bl[2:] > bh[:-2]) if side > 0 else (bh[2:] < bl[:-2])
        for g in np.flatnonzero(ok):
            far = bh[g] if side > 0 else bl[g]; near = bl[g + 2] if side > 0 else bh[g + 2]
            gap = abs(near - far)
            if gap <= 0: continue
            done_rej = done_lim = False
            for b in range(g + 3, min(g + 3 + EXPIRE, len(st))):
                pierced = (bl[b] <= far - TICK) if side > 0 else (bh[b] >= far + TICK)
                if not pierced: continue
                if not done_lim:                                       # the limit at the far edge fills inside this bar
                    i = st[b] + int(np.argmax((L[st[b]:en[b] + 1] <= far - TICK) if side > 0 else (H[st[b]:en[b] + 1] >= far + TICK)))
                    lim.append((i, side, far, far - side * (gap + TICK))); done_lim = True
                back = (bc[b] > far) if side > 0 else (bc[b] < far)
                if back and b + 1 < len(st):
                    wick = bl[b] if side > 0 else bh[b]
                    rej.append((st[b + 1], side, bo[b + 1], wick - side * TICK)); done_rej = True
                break                                                  # first pierce decides: rejected, or ran through
            if done_rej: pass
    return rej, lim

def table(evs, R, wn):
    a, b = WIN[wn]; rows = []
    for i, s, e, stop in evs:
        if i >= N - 1 or not (a <= nym[i] < b): continue
        r = sim(i, s, e, stop, R)
        if r: rows.append((year[i], r[0], r[1], i, s))
    return rows

def stt(rows):
    x = np.array([r[1] for r in rows]); y = np.array([r[0] for r in rows])
    if len(x) < 5: return dict(n=len(x), m=np.nan, t=np.nan, w=np.nan, yu=np.nan)
    return dict(n=len(x), m=x.mean(), t=x.mean() / (x.std(ddof=1) / np.sqrt(len(x))) if x.std() > 0 else np.nan, w=(x > 0).mean(), yu=np.mean([x[y == q].sum() > 0 for q in np.unique(y)]))
fm = lambda s: f"n {s['n']:5d}  {s['m']:+.3f}R  t {s['t']:+5.2f}  win {s['w']*100:4.1f}%  years+ {s['yu']*100:3.0f}%"
IS = lambda r: [x for x in r if x[0] < SPLIT]; OS = lambda r: [x for x in r if x[0] >= SPLIT]

res = []
for tf in TFS:
    rej, lim = events(tf); say(f"  tf {tf:2d}m: {len(rej):6,d} rejections, {len(lim):6,d} limit fills")
    for wn in WIN:
        for R in RS:
            rr = table(rej, R, wn); ll = table(lim, R, wn); s = stt(IS(rr))
            say(f"    {wn:12s} {R:.0f}R  rejection 2012-19 {fm(s)}   {SPLIT}-end {fm(stt(OS(rr)))}   | limit {SPLIT}-end {fm(stt(OS(ll)))}")
            if s["t"] == s["t"] and s["n"] >= 100: res.append((s["t"], tf, wn, R, rr, ll))
if not res: say("no variant with >= 100 trades on 2012-19"); sys.exit()
t_, tf, wn, R, rr, ll = max(res, key=lambda x: x[0]); say(f"\nchosen on 2012-19: {tf}m, {wn}, {R:.0f}R")
o_ = OS(rr); s = stt(o_); x = np.array([r[1] for r in o_]); x2 = x - COST / np.array([r[2] for r in o_]); c = stt(OS(ll))
a, b = WIN[wn]; pool = np.flatnonzero((year >= SPLIT) & (nym >= a) & (nym < b) & (np.arange(N) < N - HOLD))
rng = np.random.default_rng(8); means = []
for _ in range(200):
    pick = rng.choice(pool, len(o_)); r_ = []
    for i, row in zip(pick, o_):
        q = sim(i, row[4], C[i], C[i] - row[4] * row[2], R)
        if q: r_.append(q[0])
    means.append(np.mean(r_))
pt = float(np.mean(np.array(means) >= x.mean()))
gates = [("t >= 2.0", s["t"] >= 2.0), ("> 0 at 2x costs", x2.mean() > 0), ("years+ >= 60%", s["yu"] >= 0.6), ("twin p < 0.05", pt < 0.05), ("beats the far-edge limit", s["m"] > c["m"])]
say(f"JUDGED {SPLIT}-end {fm(s)} | 2x costs {x2.mean():+.3f}R | twin p {pt:.3f} | far-edge limit {c['m']:+.3f}R")
say("G13: " + ", ".join(f"{g} {'OK' if ok else 'FAIL'}" for g, ok in gates) + f"  ->  {'PASS' if all(ok for _, ok in gates) else 'DEAD'}")
open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "gold_fvg2_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
