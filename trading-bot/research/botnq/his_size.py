"""His size and points from MFFU's published fees (24 Aug 2026 page: MNQ $1.90, NQ $4.68 a round trip) and the cents of his MFFU account.   python his_size.py"""
import os, glob, itertools, numpy as np, pandas as pd
D = {"2026-11-23": (3647.78, 1), "2026-11-24": (525.56, 2), "2026-11-25": (290.56, 2), "2026-11-30": (336.30, 2), "2026-12-01": (217.78, 2), "2026-12-02": (267.78, 2), "2026-12-16": (-3515.18, 3)}
def sizes(net, k):                                                                       # same size n on each of k trades, n = 10 NQ-equivalents as minis + the rest as micros; gross must be payable in ticks
    o = []
    for n in range(1, 101):
        a, b = divmod(n, 10); fee = k * (468 * a + 190 * b); g = round(net * 100) + fee
        if g % (500 if b == 0 else 50) == 0: o.append((n, g / 100, round(g / 100 / 2 / n, 2)))
    return o
print("MNQ only at $1.90 possible?", {d: any((round(v * 100) + 190 * m) % 50 == 0 for m in range(1, 400)) for d, (v, _) in D.items()})
for d, (v, k) in D.items(): print(d, v, "trades", k, "| size, gross $, sum of points a contract:", sizes(v, k))
rem = {d: round(-v * 100) % 50 for d, (v, _) in D.items()}; print("fee remainder in cents", rem, "| 24 and 25 Nov = 2 x 23 Nov:", (2 * rem["2026-11-23"]) % 50 == rem["2026-11-24"] == rem["2026-11-25"])
# ticks: which entry / exit gives those points, with no free size
F = [np.load(f) for f in sorted(glob.glob(os.path.expanduser("~/edge-data/ticks/MNQ 12-26*.npz")))]; t, p, bid, ask = (F[0][c] for c in "tpba")
H = pd.read_csv("his_fills.csv"); Q = {}
for r in H.itertuples():
    if r.date not in D: continue
    s = 1 if r.side == "long" else -1; z = pd.Timestamp(r.touch_ny).tz_localize("America/New_York").tz_convert("UTC").value; i = int(np.searchsorted(t, z - 10**6)); i += int(((p[i:i + 5000] - r.edge) * s >= 0).argmax()); j = int(np.searchsorted(t, t[i] + 400 * 10**9)); Q.setdefault(r.date, []).append((r.edge, s, (t[i:j] - t[i]) / 1e9, (p[i:j] - r.edge) * s, ((bid if s > 0 else ask)[i:j] - r.edge) * s, ((ask if s > 0 else bid)[i:j] - r.edge) * s))
def pts(q, d1, mode, T, d2):
    e, s, tt, g, out, inn = q; a = max(np.searchsorted(tt, d1, "right") - 1, 0); en = inn[a] if d1 > 0 else 0.; tg = T + (en if mode != "edge" else 0); h = np.flatnonzero(g[a + 1:] >= tg + (0 if mode == "mkt" else .25))
    if not len(h): return np.nan
    k = a + 1 + h[0]
    if mode == "mkt": k = max(np.searchsorted(tt, tt[k] + d2, "right") - 1, 0); return out[k] - en
    return max(tg, out[min(a + 1, len(out) - 1)]) - en                                  # a limit already passed fills at the market price
days = [d for d in list(D)[:6]]; tgt = {}
for d in days: tgt[d] = [x[2] for x in sizes(*D[d]) if 20 <= x[0] <= 60]
print("sum of points a day at 20-60 MNQ:", tgt); R = []
for d1 in (0, .01, .02, .05, .1, .15, .25, .35, .5, .75, 1, 1.5, 2, 3, 5):
    for mode in ("fill", "edge", "mkt"):
        for T in np.arange(1, 12.1, .5):
            for d2 in ((0, .05, .1, .25, .5, 1) if mode == "mkt" else (0,)): R.append(((d1, mode, T, d2), [sum(pts(q, d1, mode, T, d2) for q in Q[d]) for d in days]))
M = np.array([r[1] for r in R]); V = [np.array(tgt[d]) for d in days]
def err(order, use): return np.nansum([np.min(np.abs(M[:, i][:, None] - V[order[i]][None]), 1) for i in use], 0) / len(use) + 99 * np.isnan(M[:, use]).any(1)
for nm, use in (("five normal days", [1, 2, 3, 4, 5]), ("with 23 Nov", list(range(6)))):
    e = err(range(6), use); b = e.argsort()[:5]; print("\n" + nm)
    for k in b: print("  error", round(e[k], 2), "points a day |", R[k][0], np.round(M[k], 2))
    pl = [err(o, use).min() for o in ((list(range(6)) if len(use) == 6 else None) or [0]) and [([0] + list(q)) if len(use) == 5 else list(q) for q in itertools.permutations([1, 2, 3, 4, 5] if len(use) == 5 else range(6))]]; print("  shuffled days fit as well or better:", round(float(np.mean(np.array(pl) <= e.min() + 1e-9)), 2))
# Placebo: the same dollars with random cents. Do random cents also give sizes and points that one exit rule explains this well?
rg = np.random.default_rng(3); use = [1, 2, 3, 4, 5]
def fit(vals, lo=20, hi=60):
    V2 = [np.array([x[2] for x in sizes(v, 2) if lo <= x[0] <= hi]) for v in vals]
    if any(len(v) == 0 for v in V2): return 9.
    return float((sum(np.min(np.abs(M[:, i][:, None] - V2[j][None]), 1) for j, i in enumerate(use)) / 5)[~np.isnan(M[:, use]).any(1)].min())
real = [D[d][0] for d in days[1:]]; f0 = fit(real); P = []; S1 = []
for _ in range(1500):
    v = [int(x) + rg.integers(0, 50) / 50 for x in real]; P.append(fit(v)); q = [int(3647) + rg.integers(0, 50) / 50] + v[:2]; z = [{x[0] for x in sizes(c, k) if 20 <= x[0] <= 60} for c, k in zip(q, (1, 2, 2))]; w = [{x[0] for x in sizes(c, 2) if 20 <= x[0] <= 60} for c in v[3:]]; S1.append((bool(z[0] & z[1] & z[2]), bool(w[0] & w[1])))
S1 = np.array(S1); print(f"\nrandom cents: one rule fits as well ({f0:.2f}) in {np.mean(np.array(P) <= f0 + 1e-9):.1%}; one size on 23+24+25 Nov {S1[:,0].mean():.1%}; one size on 1+2 Dec {S1[:,1].mean():.1%}; both {S1.all(1).mean():.2%}")
for a in ((0.01, "mkt", 3.0, .05), (0.01, "mkt", 4.0, .05), (0.01, "mkt", 6.0, .05), (0.01, "mkt", 10.0, .05)): k = [r[0] for r in R].index(a) if a in [r[0] for r in R] else None; print("  rule", a, "error", round(float(err(range(6), use)[k]), 2), np.round(M[k], 2))
