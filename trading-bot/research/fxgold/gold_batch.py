"""Gold batch G5-G10, pre-registered in fxgold/PLAN.md. Reads $EDGE_DATA/duka/XAUUSD.npz and USA500IDXUSD.npz.
Usage: python trading-bot/research/fxgold/gold_batch.py   -> prints and writes fxgold/gold_batch_results.txt"""
import os, sys, datetime as dt
import numpy as np
from zoneinfo import ZoneInfo

DATA = os.path.join(os.path.expanduser(os.environ.get("EDGE_DATA", "~/edge-data")), "duka")
LON, NY, UTC = ZoneInfo("Europe/London"), ZoneInfo("America/New_York"), dt.timezone.utc
COST, SPLIT, START = 0.40, 2020, 2012
OUT = []
def say(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); OUT.append(s)

def load(sym):
    f = os.path.join(DATA, sym + ".npz")
    if not os.path.exists(f): sys.exit(f"missing {f}")
    z = np.load(f); o = np.argsort(z["t"]); t = z["t"].astype(np.int64)[o]
    k = t >= int(dt.datetime(START, 1, 1, tzinfo=UTC).timestamp() // 60)
    return t[k], z["o"].astype(float)[o][k], z["h"].astype(float)[o][k], z["l"].astype(float)[o][k], z["c"].astype(float)[o][k]
T, O, H, L, C = load("XAUUSD")
N = len(T)

def at(when, tol=5, TT=T, CC=C):
    m = int(when.astimezone(UTC).timestamp() // 60); i = np.searchsorted(TT, m, side="right") - 1
    return CC[i] if i >= 0 and m - TT[i] <= tol else None
def idx(when):
    m = int(when.astimezone(UTC).timestamp() // 60); return np.searchsorted(T, m)
def local(d, hh, mm, tz): return dt.datetime(d.year, d.month, d.day, hh, mm, tzinfo=tz)
DAYS = sorted({dt.date(1970, 1, 1) + dt.timedelta(int(x)) for x in np.unique(T // 1440)})
DAYS = [d for d in DAYS if d.weekday() < 5]
def nxt(d): return d + dt.timedelta(days=3 if d.weekday() == 4 else 1)

def ret(a, b, side, k=1):
    """side x move, minus k x cost, as a fraction of the entry."""
    if a is None or b is None: return None
    return side * (b - a) / a - k * COST / a

def st(rows):
    x = np.array([r[1] for r in rows]); yrs = np.array([r[0].year for r in rows])
    if len(x) < 5: return dict(n=len(x), m=np.nan, t=np.nan, w=np.nan, yu=np.nan)
    return dict(n=len(x), m=x.mean(), t=x.mean() / (x.std(ddof=1) / np.sqrt(len(x))) if x.std() > 0 else np.nan, w=(x > 0).mean(),
                yu=np.mean([x[yrs == y].sum() > 0 for y in np.unique(yrs)]))
def fm(s): return f"n {s['n']:5d}  {s['m']*1e4:+7.2f} bp  t {s['t']:+5.2f}  win {s['w']*100:4.1f}%  years+ {s['yu']*100:3.0f}%"
IS = lambda rows: [r for r in rows if r[0].year < SPLIT]
OS = lambda rows: [r for r in rows if r[0].year >= SPLIT]

def side_placebo(rows, draws=2000, seed=5):
    """rows carry (date, ret 1x, ret 2x): random side on the raw move, cost still paid."""
    rng = np.random.default_rng(seed); x1 = np.array([r[1] for r in rows]); c = x1 - np.array([r[2] for r in rows]); raw = x1 + c
    return float(np.mean([(raw * rng.choice([-1, 1], len(raw)) - c).mean() >= x1.mean() for _ in range(draws)]))

def judge(name, rows, ctl_rows):
    o = OS(rows); s = st(o); s2 = st([(r[0], r[2]) for r in o]); c = st(OS(ctl_rows)) if ctl_rows else None
    ps = side_placebo(o) if len(o) > 5 else np.nan
    gates = [("t >= 2.0", s["t"] >= 2.0), ("> 0 at 2x costs", s2["m"] > 0), ("years+ >= 60%", s["yu"] >= 0.6), ("side placebo p < 0.05", ps < 0.05),
             ("beats its control", c is not None and c["n"] >= 5 and s["m"] > c["m"])]
    say(f"  JUDGED {SPLIT}-end {fm(s)} | 2x costs {s2['m']*1e4:+.2f} bp | side placebo p {ps:.3f}" + (f" | control {c['m']*1e4:+.2f} bp" if c else ""))
    say(f"  {name}: " + ", ".join(f"{g} {'OK' if ok else 'FAIL'}" for g, ok in gates) + f"  ->  {'PASS' if all(ok for _, ok in gates) else 'DEAD'}")

def window(days, mk, side):
    rows = []
    for d in days:
        w = mk(d)
        if w is None: continue
        a, b = at(w[0]), at(w[1]); s = side(d) if callable(side) else side
        r1, r2 = ret(a, b, s), ret(a, b, s, 2)
        if r1 is not None and s: rows.append((d, r1, r2))
    return rows

def choose(name, variants):
    """variants: list of (label, rows-function of side). Picks label and side on 2012-19 t."""
    best = None
    for lab, f in variants:
        for side in (1, -1):
            rows = f(side); s = st(IS(rows))
            say(f"  {lab:34s} {'long ' if side > 0 else 'short'} 2012-19 {fm(s)}   {SPLIT}-end {fm(st(OS(rows)))}")
            if s["t"] == s["t"] and (best is None or s["t"] > best[0]): best = (s["t"], lab, side, rows)
    say(f"  chosen on 2012-19: {best[1]}, {'long' if best[2] > 0 else 'short'}")
    return best

# ---------------------------------------------------------------- G5 Shanghai open
def g5():
    say("\nG5 Shanghai open (00:45 UTC ->)")
    b = choose("G5", [(f"00:45 -> 0{e}:00 UTC", lambda s, e=e: window(DAYS, lambda d: (local(d, 0, 45, UTC), local(d, e, 0, UTC)), s)) for e in (2, 3)])
    _, lab, side, rows = b; e = int(lab.split("0")[-1][0]) if False else (2 if "02" in lab else 3); length = (e * 60) - 45
    ctl = window(DAYS, lambda d: (local(d, 0, 45, UTC) - dt.timedelta(minutes=length), local(d, 0, 45, UTC)), side)
    judge("G5", rows, ctl)

# ---------------------------------------------------------------- G6 weekend gap
def g6():
    say("\nG6 weekend gap fade")
    gaps = []
    for d in DAYS:
        if d.weekday() != 4: continue
        fc = at(local(d, 17, 0, NY), tol=30)
        sun = d + dt.timedelta(days=2); i0 = idx(local(sun, 17, 0, NY)); i1 = idx(local(sun + dt.timedelta(days=1), 8, 0, LON))
        if fc is None or i0 >= N or T[i0] > int(local(sun, 23, 59, NY).astimezone(UTC).timestamp() // 60): continue
        op = O[i0]; ent_i = min(i0 + 5, N - 1); ex = at(local(sun + dt.timedelta(days=1), 8, 0, LON))
        if ex is None: continue
        gaps.append((sun + dt.timedelta(days=1), op / fc - 1, C[ent_i], ex))
    say(f"  {len(gaps)} weekends with data")
    res = []
    for x in (0.001, 0.003):
        rows = [(d, ret(e, xx, -np.sign(g)), ret(e, xx, -np.sign(g), 2)) for d, g, e, xx in gaps if abs(g) >= x]
        s = st(IS(rows)); say(f"  |gap| >= {x*100:.1f}%  2012-19 {fm(s)}   {SPLIT}-end {fm(st(OS(rows)))}"); res.append((s["t"], x, rows))
    t_, x, rows = max(res, key=lambda r: -9 if r[0] != r[0] else r[0]); say(f"  chosen on 2012-19: |gap| >= {x*100:.1f}%")
    ctl = [(d, ret(e, xx, 1), ret(e, xx, 1, 2)) for d, g, e, xx in gaps]
    judge("G6", rows, ctl)

# ---------------------------------------------------------------- G7 one-hour shock
def g7():
    say("\nG7 one-hour shock (New York full hours 09:00-15:00)")
    ev = []                                                          # (date, 60-min move fraction, sd, entry, exit)
    hist = []
    for d in DAYS:
        moves = []
        for hh in range(9, 16):
            a, b, c = at(local(d, hh - 1, 0, NY)), at(local(d, hh, 0, NY)), at(local(d, hh + 1, 0, NY))
            if a is None or b is None or c is None: continue
            mv = b / a - 1; moves.append(mv)
            sd = np.std(hist[-140:]) if len(hist) >= 60 else None
            if sd: ev.append((d, mv, sd, b, c))
        hist.extend(moves)
    res = []
    for k in (2, 3):
        for side_mode in (1, -1):                                    # 1 follow, -1 fade
            rows = [(d, ret(b, c, side_mode * np.sign(mv)), ret(b, c, side_mode * np.sign(mv), 2)) for d, mv, sd, b, c in ev if abs(mv) > k * sd]
            s = st(IS(rows)); say(f"  k {k} {'follow' if side_mode > 0 else 'fade  '}  2012-19 {fm(s)}   {SPLIT}-end {fm(st(OS(rows)))}"); res.append((s["t"], k, side_mode, rows))
    t_, k, sm, rows = max(res, key=lambda r: -9 if r[0] != r[0] else r[0]); say(f"  chosen on 2012-19: k {k}, {'follow' if sm > 0 else 'fade'}")
    ctl = [(d, ret(b, c, sm * np.sign(mv)), ret(b, c, sm * np.sign(mv), 2)) for d, mv, sd, b, c in ev if abs(mv) <= k * sd]
    judge("G7", rows, ctl)

# ---------------------------------------------------------------- G8 time-series momentum
def g8():
    say("\nG8 time-series momentum, daily at 17:00 New York")
    px = [(d, at(local(d, 17, 0, NY), tol=30)) for d in DAYS]; px = [(d, p) for d, p in px if p is not None]
    res = []
    for Lb in (20, 60, 120):
        rows = []
        for i in range(Lb, len(px) - 1):
            d, p = px[i]; s = 1 if p > px[i - Lb][1] else -1; q = px[i + 1][1]
            rows.append((px[i + 1][0], ret(p, q, s), ret(p, q, s, 2)))
        s_ = st(IS(rows)); say(f"  {Lb:3d} days  2012-19 {fm(s_)}   {SPLIT}-end {fm(st(OS(rows)))}"); res.append((s_["t"], Lb, rows))
    t_, Lb, rows = max(res, key=lambda r: -9 if r[0] != r[0] else r[0]); say(f"  chosen on 2012-19: {Lb} days")
    ctl = [(px[i + 1][0], ret(px[i][1], px[i + 1][1], 1), ret(px[i][1], px[i + 1][1], 1, 2)) for i in range(Lb, len(px) - 1)]
    say(f"  control always long 2012-19 {fm(st(IS(ctl)))}")
    judge("G8", rows, ctl)

# ---------------------------------------------------------------- G9 risk-off night
def g9():
    say("\nG9 risk-off night (S&P 500 down in US hours -> long gold 16:00 NY to 08:00 London)")
    t2, o2, h2, l2, c2 = load("USA500IDXUSD")
    spx = {}
    for d in DAYS:
        a, b = at(local(d, 9, 30, NY), TT=t2, CC=c2), at(local(d, 16, 0, NY), TT=t2, CC=c2)
        if a is not None and b is not None: spx[d] = b / a - 1
    night = lambda d: (local(d, 16, 0, NY), local(nxt(d), 8, 0, LON))
    allr = window(DAYS, night, 1)
    res = []
    for D in (0.01, 0.02):
        rows = [r for r in allr if (r[0] in spx and spx[r[0]] < -D)]
        s = st(IS(rows)); say(f"  S&P <= -{D*100:.0f}%  2012-19 {fm(s)}   {SPLIT}-end {fm(st(OS(rows)))}"); res.append((s["t"], D, rows))
    t_, D, rows = max(res, key=lambda r: -9 if r[0] != r[0] else r[0]); say(f"  chosen on 2012-19: S&P <= -{D*100:.0f}%")
    judge("G9", rows, allr)

# ---------------------------------------------------------------- G10 London range break
def g10():
    say("\nG10 London 07:00-08:00 range break, out 12:00 London")
    ev = []
    for d in DAYS:
        i0, i1, i2 = idx(local(d, 7, 0, LON)), idx(local(d, 8, 0, LON)), idx(local(d, 12, 0, LON))
        if i1 - i0 < 40 or i2 - i1 < 100: continue
        hi, lo = H[i0:i1].max(), L[i0:i1].min()
        if hi - lo <= 0: continue
        cl = C[i1:i2]; br = np.flatnonzero((cl > hi) | (cl < lo))
        if not len(br): continue
        j = i1 + br[0]; up = C[j] > hi; ev.append((d, j, i2, 1 if up else -1, hi, lo))
    def run(mode, R, side_fn=None):
        rows = []
        for d, j, i2, dirn, hi, lo in ev:
            s = side_fn() if side_fn else mode * dirn
            if j + 1 >= i2: continue
            e = O[j + 1] if j + 1 < N else C[j]
            stop = (lo if s > 0 else hi) if s == dirn else e - s * (hi - lo)     # follow: the other side of the range; fade: one range beyond the entry
            risk = s * (e - stop)
            if risk <= 0: continue
            tgt = e + s * R * risk; out = None
            for k in range(j + 1, i2):
                if (s > 0 and L[k] <= stop) or (s < 0 and H[k] >= stop): out = stop; break
                if (s > 0 and H[k] >= tgt) or (s < 0 and L[k] <= tgt): out = tgt; break
            if out is None: out = C[i2 - 1]
            rows.append((d, ret(e, out, s), ret(e, out, s, 2)))
        return rows
    res = []
    for mode in (1, -1):
        for R in (1, 2):
            rows = run(mode, R); s = st(IS(rows)); say(f"  {'follow' if mode > 0 else 'fade  '} {R}R  2012-19 {fm(s)}   {SPLIT}-end {fm(st(OS(rows)))}"); res.append((s["t"], mode, R, rows))
    t_, mode, R, rows = max(res, key=lambda r: -9 if r[0] != r[0] else r[0]); say(f"  chosen on 2012-19: {'follow' if mode > 0 else 'fade'} {R}R")
    rng = np.random.default_rng(9); ctl = run(mode, R, side_fn=lambda: rng.choice([1, -1]))
    judge("G10", rows, ctl)

if __name__ == "__main__":
    say(f"Gold batch G5-G10 (fxgold/PLAN.md). {N:,} minutes from {START}. Choice 2012-19, judged {SPLIT}-end, after ${COST} costs.")
    for fn in (g5, g6, g7, g8, g9, g10):
        try: fn()
        except SystemExit as e: say(f"  skipped: {e}")
        except Exception as e: say(f"  ERROR in {fn.__name__}: {e!r}")
    open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "gold_batch_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
