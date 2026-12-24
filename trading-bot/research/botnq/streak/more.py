"""More trades of the same quality as version B (range 09:00-10:05, with the day, target 10, two adds every 20, no Wednesday). Each FAMILY of extra entries alone and joined to B, one position at a time.
Bars; real points since 23 Oct 2023 ("new"), price-scaled 2018 - Oct 2023 ("old"); MFFU's fee, 0.95 point a contract.      python more.py -> more.txt"""
import numpy as np, pandas as pd, time, oldyears as Y; from multiprocessing import Pool
FEE = .95; CFG = (10, 300, 2, 20); B = (540, 605, 175); S = {}; CUT, MID, OLD = Y.CUT, pd.Timestamp("2025-12-16"), pd.Timestamp("2018-01-01"); O = Y.O
def Z():
    if "Z" not in S: z = Y.load("NQ"); z["dow"] = z["days"].weekday.values; z["cf"] = pd.DataFrame(z["M"]["c"]).ffill(axis=1).values; S["Z"] = z
    return S["Z"]
def scl(how): return np.ones(len(Z()["days"])) if how == "raw" else Z()["op"] / 22000.
def use(how): d = Z()["days"]; return (d >= CUT) if how == "raw" else ((d >= OLD) & (d < CUT))
def run(how, g, touch=True, cfg=CFG): p, ex, ad, w = Y.sim(Z(), g, scl(how), *cfg, touch=touch, comm=FEE); return np.c_[g, p, ex, ad, w]           # day, side, minute, level, points, exit, adds, worst
def ok(how, g, dirn=1, skip=(2,), dist=0.): z = Z(); di = g[:, 0].astype(int); f = scl(how)[di]; k = use(how)[di] & np.isfinite(f) & ~np.isin(z["dow"][di], skip); return g[k & ((g[:, 3] - z["op"][di]) * g[:, 1] > dist * f if dirn else True)]
def window(how, w, cfg=CFG, **k): return run(how, ok(how, Y.signals(Z(), *w), **k), cfg=cfg)
def again(how, T, kind, x, until, cfg=CFG, rounds=6):                                     # after each exit in profit: "touch" = price went x points back through the level and touches it again; "pull" = price comes back to the level after moving on, enter at the next minute's open
    M = Z()["M"]; f = scl(how); out = []; T = T[T[:, 4] > 0]
    for _ in range(rounds):
        g = []
        for di, e, m, lv, p, ex, ad, w in T:
            d = int(di); a = int(ex) + 1 + O; b = until + O
            if a >= b: continue
            H, L = (M["h"][d, a:b], M["l"][d, a:b]) if e > 0 else (-M["l"][d, a:b], -M["h"][d, a:b]); v = lv * e
            if kind == "touch":
                back = np.flatnonzero(L <= v - x * f[d])
                if len(back):
                    hit = np.flatnonzero(H[back[0] + 1:] >= v)
                    if len(hit): g.append((di, e, ex + 1 + back[0] + 1 + hit[0], lv))
            else:
                hit = np.flatnonzero(L <= v + x * f[d])
                if len(hit) and ex + 2 + hit[0] < until: g.append((di, e, ex + 2 + hit[0], lv))
        if not g: break
        T = run(how, np.array(g, float), kind == "touch", cfg); out.append(T); T = T[T[:, 4] > 0]
    return np.concatenate(out) if out else np.empty((0, 8))
def clock(how, mins, dist, cfg=CFG, skip=(2,)):                                           # at fixed minutes, at the market, on the side of the day if price is at least dist points from the 18:00 open
    z = Z(); q = np.flatnonzero(use(how)); g = []
    for m in mins: px = z["cf"][q, m + O - 1]; a = px - z["op"][q]; k = np.isfinite(a) & (np.abs(a) >= dist * scl(how)[q]) & ~np.isin(z["dow"][q], skip) & ~z["short"][q]; g.append(np.stack([q[k], np.sign(a[k]), np.full(k.sum(), m), px[k]], 1))
    g = np.concatenate(g).astype(float); return run(how, g[g[:, 1] != 0], False, cfg)
def join(*A):                                                                             # one position at a time, first come first served, earlier list wins a tie
    X = np.concatenate([np.c_[a, np.full(len(a), i)] for i, a in enumerate(A)]); X = X[np.lexsort((X[:, 8], X[:, 2], X[:, 0]))]; keep = np.ones(len(X), bool); day = busy = -1
    for i in range(len(X)):
        if X[i, 0] == day and X[i, 2] <= busy: keep[i] = False
        else: day, busy = X[i, 0], X[i, 5]
    return X[keep]
def st(how, T):
    p = T[:, 4]; d = Z()["days"][T[:, 0].astype(int)]; mo = ((CUT - OLD) if how == "old" else (pd.Timestamp("2026-11-28") - CUT)).days / 30.44; w = p > 0; run_ = np.diff(np.flatnonzero(np.r_[True, ~w, True])) - 1; c = np.r_[0, p.cumsum()]
    return dict(n=len(p), pm=len(p) / mo, los=int((~w).sum()), win=w.mean() if len(p) else 0, mean=p.mean() if len(p) else 0, long=int(run_.max()), avg=run_.mean(), dd=(np.maximum.accumulate(c) - c).max(), a=(int((~w)[d < MID].sum()), int((d < MID).sum()), p[d < MID].mean() if (d < MID).any() else 0), b=(int((~w)[d >= MID].sum()), int((d >= MID).sum()), p[d >= MID].mean() if (d >= MID).any() else 0))
FAM = {"B": ("window", dict(w=B)), "B stop 200": ("window", dict(w=B, cfg=(10, 200, 2, 20))), "Wednesdays of B": ("window", dict(w=B, skip=(0, 1, 3, 4)))}
for w in ((0, 360, 240), (0, 570, 210), (180, 570, 210), (360, 570, 210), (-360, 570, 210), (570, 585, 195), (570, 600, 180), (570, 630, 150), (600, 660, 180), (660, 720, 180), (720, 780, 150), (-360, 0, 360), (-360, 0, 570), (120, 300, 270), (180, 360, 210), (420, 510, 270), (480, 540, 240)): FAM[f"range {Y.pd.Timestamp(0)+pd.Timedelta(minutes=w[0]%1440):%H:%M}-{pd.Timestamp(0)+pd.Timedelta(minutes=w[1]):%H:%M}"] = ("window", dict(w=w))
FAM["B until 15:30"] = ("window", dict(w=(540, 605, 325)))
for x in (0, 5, 10, 20, 40): FAM[f"touch again after {x} back"] = ("again", ("touch", x))
for x in (0, 5, -10, -20): FAM[f"pullback to level{x:+d}"] = ("again", ("pull", x))
for d in (0, 50, 100, 200):
    for m in (570, 600, 630, 660, 690, 720, 780, 840): FAM[f"clock {m//60}:{m%60:02d} {d}+ from open"] = ("clock", ([m], d))
def fam(how, n, base=None): k, a = FAM[n]; return window(how, **a) if k == "window" else again(how, base if base is not None else window(how, B), a[0], a[1], 780) if k == "again" else clock(how, *a)
def job(n):
    r = {}
    for how in ("raw", "price"): b = window(how, B); t = fam(how, n, b); r[how] = st(how, t), st(how, join(b, t))
    return n, r
s1 = lambda s: f"{s['n']:5d} ({s['pm']:4.1f}/mo) los {s['los']:3d} win {s['win']:.1%} mean {s['mean']:+6.2f}"
if __name__ == "__main__":
    t0 = time.time(); Z()
    with Pool(10) as p: R = p.map(job, list(FAM), 1)
    for n, r in R: a, j = r["raw"]; o, _ = r["price"]; print(f"{n:30s} NEW {s1(a)} | to Dec25 {a['a'][0]}/{a['a'][1]} {a['a'][2]:+.1f}, last yr {a['b'][0]}/{a['b'][1]} {a['b'][2]:+.1f} | OLD {o['n']:5d} win {o['win']:.1%} {o['mean']:+.1f} || WITH B {j['n']} ({j['pm']:.1f}/mo) los {j['los']} win {j['win']:.1%} {j['mean']:+.2f} long {j['long']} dd {j['dd']:.0f}")
    print(f"{time.time()-t0:.0f}s")
