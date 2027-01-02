"""Round S2 - S from real small orders (rules in RESULTS.md). On the PC, about 5-15 minutes the first time, seconds after that:
    cd C:\\Users\\User\\bigbrands
    git pull
    cd trading-bot\\research
    python crowd\\tick_s.py"""
import os, sys, glob, math, numpy as np, pandas as pd
from numba import njit
DATA = os.path.join(os.path.expanduser(os.environ.get("EDGE_DATA", "~/edge-data")), "ticks"); HERE = os.path.dirname(os.path.abspath(__file__)); OUT = []; NM = 480      # 08:00-16:00
NAMES = ("PANIC", "DIP", "TRAPPED", "PAIN", "GONE")
def say(x=""): print(x, flush=True); OUT.append(x)


@njit(cache=True)
def side(p, b, a):
    """+1 buyer, -1 seller; tick rule inside the spread or without a real quote. Also marks prints far from the market"""
    n = len(p); s = np.zeros(n, np.int8); wild = np.zeros(n, np.bool_); d = 0; mid = np.nan
    for i in range(n):
        if i and p[i] != p[i - 1]: d = 1 if p[i] > p[i - 1] else -1
        ok = b[i] > 0 and a[i] >= b[i] and a[i] - b[i] <= 5 and abs(p[i] - (a[i] + b[i]) / 2) <= 5
        if ok: mid = (a[i] + b[i]) / 2
        wild[i] = np.isfinite(mid) and abs(p[i] - mid) > 5
        s[i] = 1 if ok and p[i] >= a[i] else -1 if ok and p[i] <= b[i] else d
    return s, wild


@njit(cache=True)
def minutes(t, p, v, s, wild, t0, V, W, K, B):
    """one day -> V volume, W volume x price, K orders [minute, class, side]; B o h l c"""
    n = len(t); i = 0
    while i < n:
        j = i; q = 0.; w = 0.
        while j < n and t[j] == t[i] and s[j] == s[i]:
            if not wild[j]: q += v[j]; w += v[j] * p[j]
            j += 1
        if q > 0:
            m = (t[i] - t0) // 60_000_000_000; c = 0 if q <= 2 else 1 if q < 10 else 2; z = 0 if s[i] > 0 else 1; V[m, c, z] += q; W[m, c, z] += w; K[m, c, z] += 1
            for k in range(i, j):
                if wild[k]: continue
                if np.isnan(B[m, 0]): B[m, 0] = B[m, 1] = B[m, 2] = p[k]
                B[m, 1] = max(B[m, 1], p[k]); B[m, 2] = min(B[m, 2], p[k]); B[m, 3] = p[k]
        i = j


def build(dst):
    best = {}
    for f in sorted(glob.glob(os.path.join(DATA, "MNQ *.Last.npz"))):
        z = np.load(f)
        if "b" not in z.files: print(f"{os.path.basename(f)}: no bid / ask, skipped", flush=True); continue
        p, b, a = (z[k].astype(np.float32) for k in "pba"); s, wild = side(p, b, a); del a, b; t = z["t"]; v = z["v"]; nd = 0
        for d in pd.date_range(pd.Timestamp(t[0]).normalize(), pd.Timestamp(t[-1]).normalize()):
            if d.weekday() > 4: continue
            t0 = (d + pd.Timedelta(hours=8)).tz_localize("America/New_York").value; i, e = np.searchsorted(t, [t0, t0 + NM * 60_000_000_000])
            if e - i < 20000: continue
            V, W, K = (np.zeros((NM, 3, 2)) for _ in range(3)); B = np.full((NM, 4), np.nan); minutes(t[i:e], p[i:e].astype(float), v[i:e], s[i:e], wild[i:e], t0, V, W, K, B); tot = V.sum(); nd += 1
            if d not in best or tot > best[d][0]: best[d] = (tot, V, W, K, B)
        print(f"{os.path.basename(f)}: {len(t) / 1e6:.0f} million trades, {nd} days", flush=True); del z, p, s, wild, t, v
    days = [d for d in sorted(best) if np.isfinite(best[d][4][90:, 0]).sum() > 370]                 # full sessions only
    if not days: raise SystemExit(f"no MNQ tick file with bid / ask in {DATA}")
    np.savez_compressed(dst, day=np.array([d.value for d in days]), **{k: np.stack([best[d][i] for d in days]) for i, k in ((1, "V"), (2, "W"), (3, "K"), (4, "B"))})


def measures(V, W, c, lx, A, norm, d, m, z):
    """the five, for one set of order classes c; z = 0 new low (trapped = buyers), 1 new high"""
    v = V[:, :, c].sum(2); w = W[:, :, c].sum(2); cv = np.cumsum(np.pad(v, ((0, 0), (1, 0), (0, 0))), 1); cw = np.cumsum(np.pad(w, ((0, 0), (1, 0), (0, 0))), 1); tr, ot = z, 1 - z
    g = lambda s, a, b: cv[d, b + 1, s] - cv[d, a, s]; bought = g(tr, 90, m); paid = (cw[d, m + 1, tr] - cw[d, 90, tr]) / np.maximum(bought, 1); px = np.exp(lx[d, m] / 1e4)
    al = v.sum(2); ca = np.cumsum(np.pad(al, ((0, 0), (1, 0))), 1); r3 = np.stack([ca[d, m + 1 - k] - ca[d, m - 2 - k] for k in range(28)]); nb = np.stack([norm(v)[s][d, m] for s in (0, 1)])
    return np.c_[np.log((g(ot, m - 4, m) + 1) / (nb[ot, np.arange(len(d))] + 1)), (g(tr, m - 14, m) - g(ot, m - 14, m)) / (g(tr, m - 14, m) + g(ot, m - 14, m) + 1), (bought - g(ot, 90, m)) / (bought + g(ot, 90, m) + 1),
                 np.where(bought > 0, (1 - 2 * z) * 1e4 * np.log(np.maximum(paid, 1) / px) / A[d], 0), r3[0] / (r3.max(0) + 1)]


def norm5(v):
    """usual volume of the last five minutes at this minute: median of the previous 10 days"""
    c = np.cumsum(np.pad(v, ((0, 0), (5, 0), (0, 0))), 1); r = c[:, 5:] - c[:, :-5]
    return [pd.DataFrame(r[:, :, s]).rolling(10, min_periods=5).median().shift(1).values for s in (0, 1)]


def clean(x, Z):
    Z = np.c_[np.ones(len(Z)), Z]; return x - Z @ np.linalg.lstsq(Z, x, rcond=None)[0]


def zday(x, y, d):
    """day-clustered z of sum x*y"""
    s = pd.Series(x * y).groupby(d).sum().values; return s.sum() / np.sqrt((s ** 2).sum())


if __name__ == "__main__":
    dst = os.path.join(DATA, "MNQ_small_orders_1m.npz")
    if not os.path.exists(dst) or "rebuild" in sys.argv: build(dst)
    z_ = np.load(dst); V, W, K, B = (z_[k] for k in "VWKB"); day = pd.to_datetime(z_["day"]); n = len(day)
    c = pd.DataFrame(B[:, :, 3]).ffill(axis=1).bfill(axis=1).values; o, h, l = (np.where(np.isnan(B[:, :, i]), c, B[:, :, i]) for i in range(3)); O, H, L, C = (1e4 * np.log(x) for x in (o, h, l, c))
    rg = H[:, 90:].max(1) - L[:, 90:].min(1); A = pd.Series(rg).rolling(14, min_periods=10).mean().shift(1).values; R = V[:, 90:]; q = R.sum((0, 1, 3)); k = K[:, 90:].sum((0, 1, 3))
    say(f"{n} days {day[0].date()} .. {day[-1].date()} | share of volume: small {100 * q[0] / q.sum():.0f}%, mid {100 * q[1] / q.sum():.0f}%, big {100 * q[2] / q.sum():.0f}% | share of orders: {100 * k[0] / k.sum():.0f}% / {100 * k[1] / k.sum():.0f}% / {100 * k[2] / k.sum():.0f}%")
    say("\nIs the small trader stupid? points per contract after 5 min | 30 min | at 16:00 (t by day), before cost")
    for i, nm in enumerate(("small 1-2", "mid 3-9", "big 10+")):
        t = []
        for f in (5, 30, 999):
            m = np.arange(90, NM - 1); x = c[:, np.minimum(m + f, NM - 1)]; g = ((x[:, :, None] * V[:, m, i] - W[:, m, i]) * np.array([1, -1])).sum((1, 2)) / V[:, m, i].sum((1, 2)); t.append(f"{g.mean():+6.2f} ({g.mean() / g.std() * math.sqrt(n):+.1f})")
        say(f"  {nm:10} " + " | ".join(t))
    M = []
    for d in range(n):
        a = A[d]
        if not np.isfinite(a): continue
        for z in (0, 1):
            oo, hh, ll, cc = (O[d], H[d], L[d], C[d]) if z == 0 else (-O[d], -L[d], -H[d], -C[d]); ext = ll[90:105].min(); last = 90; bk = -1
            for m in range(105, 420):
                if ll[m] < ext:
                    gap = m - last; ext = ll[m]; last = m
                    if m // 5 == bk: continue
                    bk = m // 5; p = oo[m + 1]; s = .05 * a; r = (cc[475] - p) / s; lo = np.flatnonzero(ll[m + 1:476] <= p - s); hi = np.flatnonzero(hh[m + 1:476] >= p + 10 * s); i, j = (x[0] if len(x) else 9999 for x in (lo, hi))
                    if min(i, j) < 9999: r = -1. if i <= j else 10.
                    M.append((d, m, z, ll[m + 1:].min() >= ext - s, r - 1 / s, m, m * m / 1e3, m ** 3 / 1e6, (oo[90] - ext) / a, (hh[90:m + 1].max() - ext) / a, (cc[m] - ext) / a, (cc[m - 5] - cc[m]) / a, (cc[m - 15] - cc[m]) / a, (cc[m - 60] - cc[m]) / a, math.log(gap), z))
    M = np.array(M, float); d, m, z = (M[:, i].astype(int) for i in range(3)); y = M[:, 3]; TP = M[:, 5:]; h1 = d < (d.min() + n) // 2; X = {k: measures(V, W, cl, C, A, norm5, d, m, z) for k, cl in (("small", [0]), ("big", [2]), ("all", [0, 1, 2]))}
    ok = np.all([np.isfinite(x).all(1) for x in X.values()], 0); say(f"\n{ok.sum()} moments ({(ok & ~h1).sum()} judged), real turns {100 * y[ok].mean():.1f}%")
    def score(x, j, extra=None):
        Z = TP[j] if extra is None else np.c_[TP[j], extra[j]]; Z = (Z - Z.mean(0)) / (Z.std(0) + 1e-9); return zday(clean(x[j], Z), clean(y[j], Z), d[j])
    a, b = ok & h1, ok & ~h1; say("z of each measure after clock and price (plus = more of it, more real turns)\n             small: 1st half  2nd half | big: 1st half  2nd half"); S1 = [score(X["small"][:, i], a) for i in range(5)]
    for i, nm in enumerate(NAMES): say(f"  {nm:9} {S1[i]:+14.2f} {score(X['small'][:, i], b):+9.2f} | {score(X['big'][:, i], a):+13.2f} {score(X['big'][:, i], b):+9.2f}")
    i = int(np.argmax(np.abs(S1))); sg = np.sign(S1[i]); zj = sg * score(X["small"][:, i], b); zb = abs(score(X["big"][:, i], b)); zv = sg * score(X["small"][:, i], b, X["all"][:, i]); pv = lambda v: .5 * math.erfc(v / math.sqrt(2))
    say(f"\nCHOSEN on the 1st half: {NAMES[i]} ({'more' if sg > 0 else 'less'} = real turn)\nJUDGE, 2nd half: (a) z {zj:+.2f}, p {pv(zj):.3f} {'PASS' if pv(zj) < .05 else 'FAIL'} | (b) big orders |z| {zb:.2f} {'PASS' if zj > zb else 'FAIL'} | (c) after all volume z {zv:+.2f}, p {pv(zv):.3f} {'PASS' if pv(zv) < .05 else 'FAIL'}")
    x = sg * X["small"][:, i]; t = b & (x >= np.quantile(x[a], .9)); say("\nreported, 2nd half: moments | real turn | 1:10 win | mean R after 1 bp")
    for nm, j in (("all moments", b), ("top 10%", t)): say(f"  {nm:12} {j.sum():5d} | {100 * y[j].mean():5.1f}% | {100 * np.mean(M[j, 4] > 8.5):4.1f}% | {M[j, 4].mean():+.3f}" if j.any() else f"  {nm:12} none")
    open(os.path.join(HERE, "tick_s_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
