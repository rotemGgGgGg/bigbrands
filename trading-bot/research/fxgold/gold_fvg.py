"""G3 in fxgold/PLAN.md: gold FVG with a limit at the far edge of the gap; a pre-registered 360-variant search with the
near-edge and 0.5 entries as controls. Reads $EDGE_DATA/duka/XAUUSD.npz (multi/duka.py).
Usage: python trading-bot/research/fxgold/gold_fvg.py   -> prints and writes fxgold/gold_fvg_results.txt"""
import os, sys, itertools, datetime as dt
import numpy as np
from zoneinfo import ZoneInfo

DATA = os.path.join(os.path.expanduser(os.environ.get("EDGE_DATA", "~/edge-data")), "duka")
NY = ZoneInfo("America/New_York")
TICK, COST, HOLD, EXPIRE, SPLIT = 0.10, 0.40, 240, 20, 2020
TFS, KS, RS = (1, 3, 5, 15, 30, 60), (0.5, 1.0), (1.5, 2.0, 3.0)
WIN = {"Asia 19-00": (19 * 60, 24 * 60), "London 02-05": (2 * 60, 5 * 60), "NY AM 08-11": (8 * 60, 11 * 60), "NY PM 13-16": (13 * 60, 16 * 60), "all day": (0, 24 * 60)}
OUT = []
def say(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); OUT.append(s)

f = os.path.join(DATA, "XAUUSD.npz")
if not os.path.exists(f): sys.exit(f"missing {f}: run python trading-bot/research/multi/duka.py XAUUSD")
z = np.load(f); o = np.argsort(z["t"]); T = z["t"].astype(np.int64)[o]; H = z["h"].astype(float)[o]; L = z["l"].astype(float)[o]; C = z["c"].astype(float)[o]
k0 = T >= int(dt.datetime(2012, 1, 1, tzinfo=dt.timezone.utc).timestamp() // 60); T, H, L, C = T[k0], H[k0], L[k0], C[k0]   # the plan starts in 2012
N = len(T)
# New York minute of day and year for every 1-minute bar (zoneinfo per day, cached)
day = T // 1440; uday, inv = np.unique(day, return_inverse=True)
off = np.array([int(dt.datetime.fromtimestamp(int(d) * 86400 + 43200, NY).utcoffset().total_seconds() // 60) for d in uday])[inv]
nym = (T + off) % 1440; year = np.array([dt.datetime.fromtimestamp(int(d) * 86400, dt.timezone.utc).year for d in uday])[inv]
say(f"Gold FVG, far-edge limit (fxgold/PLAN.md G3). {N:,} minutes, {year.min()}-{year.max()}. Choice 2012-19, judged {SPLIT}-end. R after ${COST} costs.")

def bars(tf):
    """timeframe bars from 1-minute bars: index of each bar's last minute, high, low."""
    g = T // tf; cut = np.flatnonzero(np.diff(g)) + 1; st = np.r_[0, cut]; en = np.r_[cut, N] - 1
    return en, np.maximum.reduceat(H, st), np.minimum.reduceat(L, st), np.r_[C[0], C[en[:-1]]], C[en]

def atr(h, l, c_prev, n=14):
    tr = np.maximum(h - l, np.maximum(np.abs(h - c_prev), np.abs(l - c_prev)))
    k = np.convolve(tr, np.ones(n) / n, mode="full")[:len(tr)]; k[:n] = np.nan; return k

def fills(tf, big, where):
    """where: 'far', 'mid', 'near'. Returns arrays: fill minute index, side, entry price, gap size."""
    en, bh, bl, cp, bc = bars(tf); a = atr(bh, bl, cp)
    out = []
    for side in (1, -1):
        if side == 1: ok = bl[2:] > bh[:-2]; lo, hi = bh[:-2], bl[2:]
        else: ok = bh[2:] < bl[:-2]; lo, hi = bh[2:], bl[:-2]
        idx = np.flatnonzero(ok); gap = (hi - lo)[idx]
        if big: keep = gap >= 0.25 * np.nan_to_num(a[2:][idx], nan=np.inf); idx, gap = idx[keep], gap[keep]
        lo_, hi_ = lo[idx], hi[idx]
        far = lo_ if side == 1 else hi_; near = hi_ if side == 1 else lo_
        px = {"far": far, "near": near, "mid": (lo_ + hi_) / 2}[where]
        start = en[idx + 2] + 1                                              # the first minute after the gap's third bar
        stop_at = np.minimum(start + EXPIRE * tf, N)
        for s, e, p, gsz in zip(start, stop_at, px, gap):
            if s >= N or gsz <= 0: continue
            seg = L[s:e] <= p - TICK if side == 1 else H[s:e] >= p + TICK
            j = seg.argmax()
            if seg[j]: out.append((s + j, side, p, gsz))
    if not out: return np.zeros(0, int), np.zeros(0), np.zeros(0), np.zeros(0)
    a_ = np.array(out); return a_[:, 0].astype(int), a_[:, 1], a_[:, 2], a_[:, 3]

def outcomes(fi, side, px, gap):
    """R after costs for every (k, R) pair: dict (k, R) -> array."""
    res = {kr: np.full(len(fi), np.nan) for kr in itertools.product(KS, RS)}
    for n_, (i, s, p, g) in enumerate(zip(fi, side, px, gap)):
        e = min(i + HOLD, N); h, l = H[i:e], L[i:e]; last = C[e - 1]
        for k in KS:
            risk = k * g + TICK; stp = p - s * risk
            hs = (l <= stp) if s > 0 else (h >= stp); si = hs.argmax() if hs.any() else e - i
            for r in RS:
                tgt = p + s * r * risk; ht = (h >= tgt) if s > 0 else (l <= tgt); ti = ht.argmax() if ht.any() else e - i
                if si <= ti and si < e - i: pnl = -risk
                elif ti < e - i: pnl = r * risk
                else: pnl = s * (last - p)
                res[(k, r)][n_] = (pnl - COST) / risk
    return res

def st(x, yrs):
    x = x[~np.isnan(x)]
    if len(x) < 2: return dict(n=len(x), m=np.nan, t=np.nan, w=np.nan, yu=np.nan)
    yu = np.mean([x[yrs == y].sum() > 0 for y in np.unique(yrs)]) if len(yrs) else np.nan
    return dict(n=len(x), m=x.mean(), t=x.mean() / (x.std(ddof=1) / np.sqrt(len(x))) if x.std() > 0 else np.nan, w=(x > 0).mean(), yu=yu)

def fm(s): return f"n {s['n']:5d}  {s['m']:+.3f}R  t {s['t']:+5.2f}  win {s['w']*100:4.1f}%  years+ {s['yu']*100:3.0f}%"

table = {}
for where in ("far", "mid", "near"):
    for tf in TFS:
        for big in (False, True):
            fi, side, px, gap = fills(tf, big, where)
            res = outcomes(fi, side, px, gap); res2 = None
            for wn, (a, b) in WIN.items():
                m = (nym[fi] >= a) & (nym[fi] < b) if len(fi) else np.zeros(0, bool)
                for (k, r), x in res.items():
                    yrs = year[fi][m]; xx = x[m]; isq, oos = yrs < SPLIT, yrs >= SPLIT
                    table[(where, tf, wn, big, k, r)] = dict(IS=st(xx[isq], yrs[isq]), OOS=st(xx[oos], yrs[oos]),
                        oos_x=xx[oos], oos_yrs=yrs[oos], fi=fi[m][oos], side=side[m][oos], risk=(k * gap[m][oos] + TICK), k=k, r=r)
            say(f"  {where:4s} tf {tf:2d}m gap {'>=0.25 ATR' if big else 'any':10s}: {len(fi):7,d} fills")

def best(where):
    c = [(v["IS"]["t"], key) for key, v in table.items() if key[0] == where and v["IS"]["n"] >= 150 and v["IS"]["t"] == v["IS"]["t"]]
    c.sort(reverse=True); return c

def name(key): return f"{key[0]} edge, {key[1]}m, {key[2]}, gap {'>=0.25ATR' if key[3] else 'any'}, stop {key[4]}x gap, target {key[5]}R"

say("\nBest 2012-19 variant of each entry, and how it did on unseen years")
top = {}
for where in ("far", "mid", "near"):
    c = best(where); top[where] = c
    if not c: say(f"  {where}: no variant with >= 150 trades"); continue
    key = c[0][1]; v = table[key]
    say(f"  {name(key)}\n     2012-19  {fm(v['IS'])}\n     {SPLIT}-end {fm(v['OOS'])}")
    pos = sum(1 for _, k_ in c[:20] if table[k_]["OOS"]["m"] > 0)
    say(f"     of its 20 best 2012-19 variants, {pos} are positive on {SPLIT}-end")

if top.get("far"):
    key = top["far"][0][1]; v = table[key]; x = v["oos_x"]; real = np.nanmean(x)
    # 2x costs: R = (pnl - 2*cost)/risk = R1 - cost/risk
    x2 = x - COST / v["risk"]
    # random-time twins: same side and risk, a random minute of the same window on a random judged day
    a, b = WIN[key[2]]; pool = np.flatnonzero((year >= SPLIT) & (nym >= a) & (nym < b) & (np.arange(N) < N - HOLD))
    rng = np.random.default_rng(7); means = []
    for _ in range(200):
        pick = rng.choice(pool, len(x)); r_ = []
        for i, s, risk in zip(pick, v["side"], v["risk"]):
            e = i + HOLD; h, l = H[i:e], L[i:e]; p = C[i]; stp = p - s * risk; tgt = p + s * key[5] * risk
            hs = (l <= stp) if s > 0 else (h >= stp); ht = (h >= tgt) if s > 0 else (l <= tgt)
            si = hs.argmax() if hs.any() else HOLD; ti = ht.argmax() if ht.any() else HOLD
            pnl = -risk if (si <= ti and si < HOLD) else key[5] * risk if ti < HOLD else s * (C[e - 1] - p)
            r_.append((pnl - COST) / risk)
        means.append(np.mean(r_))
    p_twin = float(np.mean(np.array(means) >= real))
    ctl = max([table[c[0][1]]["OOS"]["m"] for w, c in top.items() if w != "far" and c] or [np.nan])
    s = v["OOS"]; yu = s["yu"]
    gates = [("t >= 2.5", s["t"] >= 2.5), ("> 0 at 2x costs", np.nanmean(x2) > 0), ("years+ >= 60%", yu >= 0.6), ("twin p < 0.05", p_twin < 0.05), ("beats near / 0.5", real > ctl)]
    say(f"\nJUDGED {name(key)}: {fm(s)} | 2x costs {np.nanmean(x2):+.3f}R | twin p {p_twin:.3f} | best control on {SPLIT}-end {ctl:+.3f}R")
    say("  " + ", ".join(f"{g} {'OK' if ok else 'FAIL'}" for g, ok in gates) + f"  ->  {'PASS' if all(ok for _, ok in gates) else 'DEAD'}")

open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "gold_fvg_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
