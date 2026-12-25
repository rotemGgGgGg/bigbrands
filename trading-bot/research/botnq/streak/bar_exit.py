"""Exits by the candle, on both entries, 1-minute bars with realistic fills (1.25 entry slip, $1.90 a micro): close of the entry candle or of candle +1, +2, +5; first candle that closes in profit; each with or without a target of 10-30.
Chosen on Oct 2023 - 15 Dec 2025, judged on the next year and 2018 - Oct 2023. Random entries: same days and hours, random minute and side.   python bar_exit.py"""
import time, itertools, numpy as np, pandas as pd, new_bar as N; from multiprocessing import Pool; O = N.O; T = N.T; END = 960
RULES = [(tf, k, b, tg, S) for tf in (1, 2, 3, 5, 15) for k, b in (("close", 0), ("close", 1), ("close", 2), ("close", 5), ("profit", 0), ("profit", 3), ("profit", 10), ("profit", 20)) for tg in (0, 10, 15, 20, 30) for S in (40, 60, 100, 200) if not (k == "profit" and tg and tg <= b)]
def path(Z, f, g, touch=True):
    M = Z["M"]; di, e, m, lv = g[:, 0].astype(int), g[:, 1], g[:, 2].astype(int), g[:, 3]; W = END - m.min(); ix = (m + O)[:, None] + np.arange(W); bad = ix >= END + O; ix = np.minimum(ix, END + O - 1); h, l, c, o = (np.where(bad, np.nan, M[k][di[:, None], ix]) for k in "hlco"); o0 = np.where(np.isfinite(o[:, 0]), o[:, 0], lv); f = f[di]; P = ((np.where(e > 0, np.maximum(lv, o0), np.minimum(lv, o0)) if touch else o0) + e * 1.25 * f)[:, None]; s, F = e[:, None], f[:, None]
    up, dn, cl = np.where(s > 0, h - P, P - l) / F, np.where(s > 0, P - l, h - P) / F, (c - P) * s / F; near = np.where(e > 0, h[:, 0] - o0 < o0 - l[:, 0], o0 - l[:, 0] < h[:, 0] - o0)
    if touch: dn[:, 0] = np.where(near, dn[:, 0], -cl[:, 0])
    cl = pd.DataFrame(cl).ffill(axis=1).fillna(0).values; return np.maximum.accumulate(np.nan_to_num(up, nan=-1e9), 1), np.maximum.accumulate(np.nan_to_num(dn, nan=-1e9), 1), cl, m, f
first = lambda A: np.where(A.any(1), A.argmax(1), 10**6)
def run(Q, r):
    up, dn, cl, m, f = Q; tf, k, b, tg, S = r; n = len(m); last = END - 1 - m; j = np.arange(n); edge = ((m[:, None] + np.arange(cl.shape[1]) + 1) % tf == 0) & (np.arange(cl.shape[1])[None] <= last[:, None])
    x = first(edge & (np.cumsum(edge, 1) == b + 1)) if k == "close" else first(edge & (cl >= b + .95 / f[:, None] + .25)); x = np.minimum(x, last); s = first(dn >= S); t = first(up >= tg + .25) if tg else np.full(n, 10**6); p = cl[j, x] - .25; h = t <= x; p = np.where(h, tg, p); st = s <= np.minimum(x, t); return np.where(st, -S - .75, p) - .95 / f, m + np.minimum(np.minimum(x, t), s)
def main_(r):
    out = []
    for how in ("raw", "price"):
        if (how, "path") not in N.S: Z, f, g, d, X = N.prep(how); N.S[how, "path"] = path(Z, f, g)
        out.append(run(N.S[how, "path"], r)[0])
    return r, out
def rnd(a):
    r, seed = a; Z, f, g, d, X = N.prep("raw"); q = np.random.default_rng(seed); G = g.copy(); b = g[:, 2] >= 605; G[:, 2] = np.where(b, q.integers(605, 780, len(g)), q.integers(360, 600, len(g))); G[:, 1] = q.choice((-1, 1), len(g)); return r, run(path(Z, f, G, False), r)[0].mean()
if __name__ == "__main__":
    t0 = time.time(); Z, f, g, d, X = N.prep("raw"); do = N.prep("price")[3]; N.prep("price"); tr = np.asarray(d < T.SPLIT); kp = ((X.run_60 >= .159) & (X.prev_dir >= -.694)).values
    with Pool(6) as p:
        A = dict(p.imap_unordered(main_, RULES, 20)); st = lambda v: f"win {np.mean(v>0):.0%} avg {v.mean():+.2f} (t {v.mean()/v.std()*len(v)**.5:+.1f}) winner {v[v>0].mean():.0f} loser {v[v<=0].mean():.0f}"; tv = lambda v: v.mean() / v.std() * len(v)**.5
        print(f"{len(RULES)} exits, trades {tr.sum()} / {(~tr).sum()} / {len(do)}, {time.time()-t0:.0f}s"); pos = [r for r in RULES if A[r][0][tr].mean() > 0]; print(f"positive in choosing {len(pos)}, of those also next year {sum(A[r][0][~tr].mean()>0 for r in pos)}, and also 2018-23 {sum(A[r][0][~tr].mean()>0 and A[r][1].mean()>0 for r in pos)}")
        print("best by t on the choosing period (candle minutes, exit, number, target, stop)"); best = sorted(RULES, key=lambda r: -tv(A[r][0][tr]))[:10]
        for r in best: v, o = A[r]; print("  ", r, "|", st(v[tr]), "| next year", st(v[~tr]), "| 2018-23", f"{o.mean():+.2f}")
        print("most points a trade with 90%+ wins"); w = sorted((r for r in RULES if np.mean(A[r][0][tr] > 0) >= .9), key=lambda r: -A[r][0][tr].mean())[:6]
        for r in w: v, o = A[r]; print("  ", r, "|", st(v[tr]), "| next year", st(v[~tr]), "| 2018-23", f"{o.mean():+.2f}")
        print("plain candle exits, stop 60, no target")
        for tf, (k, b) in itertools.product((1, 2, 5), (("close", 0), ("close", 1), ("profit", 0), ("profit", 10))): r = (tf, k, b, 0, 60); v, o = A[r]; print("  ", r, "|", st(v), "| filtered", st(v[kp]), "| 2018-23", f"{o.mean():+.2f}")
        q = list(dict.fromkeys(best[:4] + w[:3])); R = p.map(rnd, [(r, s) for r in q for s in range(40)], 5); print("against 40 random-entry versions (whole 38 months)")
        for r in q: z = np.array([y for x, y in R if x == r]); print("  ", r, f"ours {A[r][0].mean():+.2f} random {z.mean():+.2f} beats {np.mean(z < A[r][0].mean()):.0%}")
    print(f"{time.time()-t0:.0f}s")
