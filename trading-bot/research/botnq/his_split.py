"""Scale-out: part of the size leaves at T1, the rest runs to T2 (stop moved to the entry + be) or behind a trailing stop. Does that explain his day dollars with ONE size per account?
Real MNQ ticks, 50 ms market fills, first stop 60. Days: calendar account (18) and MFFU live (5), 23 Nov apart. Placebo: the same scan on shuffled dollars.   python his_split.py"""
import os, glob, itertools, numpy as np, pandas as pd
EV = {2: 167.5, 3: 184.5, 4: 113, 5: 469, 6: 63, 9: 1096.5, 10: 432.5, 11: 734.5, 12: 570.5, 13: 529, 16: 246, 17: 124.5, 18: 394, 19: 196, 20: 640, 24: 292.5, 25: 312.5, 30: 342.5}
CAL = {f"2026-11-{k:02d}": v for k, v in EV.items()}; LIVE = {"2026-11-24": 525.56, "2026-11-25": 290.56, "2026-11-30": 336.30, "2026-12-01": 217.78, "2026-12-02": 267.78}
F = np.load(glob.glob(os.path.expanduser("~/edge-data/ticks/MNQ 12-26*.npz"))[0]); t, p = F["t"], F["p"]; ns = lambda d, m: (pd.Timestamp(d) + pd.Timedelta(minutes=m)).tz_localize("America/New_York").value
H = pd.read_csv("trades_exact.csv"); DAYS = sorted(set(CAL) | set(LIVE)); Q = {}
for d in DAYS:
    ch = H[(H.date == d)]; ch = ch if d >= "2026-11-12" else ch[:0]; Q[d] = []
    for x, y, u in ((0, 360, 600), (540, 605, 780)):
        i, j, k = (int(np.searchsorted(t, ns(d, q))) for q in (x, y, u)); hi, lo = p[i:j].max(), p[i:j].min()
        for s, lv in ((1, hi), (-1, lo)):
            w = (p[j:k] - lv) * s >= 0
            if not w.any(): continue
            n = j + int(w.argmax()); m = (t[n] - ns(d, 0)) / 6e10
            if len(ch) and not any((r.side == "long") == (s > 0) and 0 <= m - (int(r.t0[:2]) * 60 + int(r.t0[3:]) - 420) < r.tf for r in ch.itertuples()): continue
            e = int(np.searchsorted(t, t[n] + 1800 * 10**9)); Q[d].append(((t[n:e] - t[n]) / 1e9, (p[n:e] - lv) * s))
print("trades used a day", {d[5:]: len(v) for d, v in Q.items()}); FR = (.25, .33, .5, .67, .75); T1 = (1, 2, 3, 4, 6, 8, 10); BE = (-60, -5, 0, 1, 2); T2 = (6, 8, 10, 15, 20, 30, 40, 60); TR = (3, 5, 8, 12, 20, 30); DL = (0, .05, .25, 1)
RUN = [("t", b, z) for b in BE for z in T2] + [("tr", b, z) for b in BE[1:] for z in TR]; names = [(dl, a, *r, f) for dl in DL for a in T1 for r in RUN for f in FR if not (r[0] == "t" and r[2] <= a)]; P = {}
def trade(q, dl):
    tt, g = q; n = max(np.searchsorted(tt, dl, "right") - 1, 0); g = g[n:] - g[n]; tt = tt[n:]; mk = lambda k: g[max(np.searchsorted(tt, tt[k] + .05, "right") - 1, k)]; up = np.maximum.accumulate(g); dn = -np.minimum.accumulate(g); st = int(np.searchsorted(dn, 60)); o = {}
    for a in T1:
        k = int(np.searchsorted(up, a + .25))
        if k >= len(g) or st < k: v = mk(min(st, len(g) - 1)); o.update({(a, *r): (v, v) for r in RUN}); continue
        h = g[k:]; U = np.maximum.accumulate(h); L = np.minimum.accumulate(h)
        for r in RUN:
            typ, b, z = r; s = int(np.argmax(L <= b)) if L[-1] <= b else len(h)
            if typ == "t": e = int(np.searchsorted(U, z + .25)); v = z if e < s and e < len(h) else mk(k + min(s, len(h) - 1))
            else: w = h <= np.maximum(U - z, b); s = int(w.argmax()) if w.any() else len(h) - 1; v = mk(k + s)
            o[(a, *r)] = (a, v)
    return o
A = {(d, i, dl): trade(q, dl) for d in DAYS for i, q in enumerate(Q[d]) for dl in DL}
R = np.array([[sum(f * A[d, i, dl][k][0] + (1 - f) * A[d, i, dl][k][1] - .95 for i in range(len(Q[d]))) for d in DAYS] for dl, *k_, f in names for k in [tuple(k_)]])
ix = lambda S: np.array([DAYS.index(d) for d in S])
def score(vc, vl, mode):
    e = np.zeros(len(R)); ok = np.ones(len(R), bool); c = 0
    for S, v in ([(CAL, vc)] if mode == "cal" else [(LIVE, vl)] if mode == "live" else [(CAL, vc), (LIVE, vl)]): X = R[:, ix(S)]; ok &= (X > 0).all(1); z = np.log(v)[None] - np.log(np.where(X > 0, X, 1)); z -= z.mean(1, keepdims=True); e += (z**2).sum(1); c += len(v) - 1
    return np.where(ok, np.sqrt(e / c), 9)
vc, vl = np.array(list(CAL.values())), np.array(list(LIVE.values())); rg = np.random.default_rng(2)
print(len(names), "scale-out rules")
for mode in ("cal", "live", "both"):
    s = score(vc, vl, mode); pl = np.array([score(rg.permutation(vc), rg.permutation(vl), mode).min() for _ in range(300)]); print(f"\n{mode}: rules with every day positive {(s < 9).mean():.0%}; best miss factor {np.exp(s.min()):.2f}; shuffled dollars as good {np.mean(pl <= s.min() + 1e-12):.1%}")
    for k in s.argsort()[:6]: n = names[k]; S = CAL if mode != "live" else LIVE; x = R[k, ix(S)]; m = np.exp(np.mean(np.log(np.array(list(S.values())) / (2 * np.where(x > 0, x, 1))))); print("   delay", n[0], "| first part", n[5], "at +" + str(n[1]), "| rest", "target" if n[2] == "t" else "trail", n[4], "stop at", n[3], f"| miss {np.exp(s[k]):.2f} | size {m:.0f} MNQ | points a day", np.round(x, 1))
