"""Bars against ticks on the same trades: only the DIFFERENCE is printed, never the profit (the judgement year must stay unseen).
    python fidelity.py"""
import numpy as np, sys, base as B, tick_engine as T
T.swap(); rng = np.random.default_rng(5); R = np.array([r for r in B.rows(B.JUD0, B.JUD1) if r in T.DAY]); EXS = [i for i, (a, j, tm, md) in enumerate(B.EX) if a in (0, 1, 3, 5) and j in (0, 2, 4, 6, 7) and tm in (0, 3) and md == 0]
for w in ("follow", "fade"):
    D, G, miss = [], [], 0
    for i in [k for k, s in enumerate(B.SETS) if s[4] == w][::7]:
        sg = B.signals(*B.SETS[i], R); sg = sg[rng.permutation(len(sg))[:40]]
        if not len(sg): continue
        SL = B.stops(sg, w); X = B.outcomes(sg, w, SL)
        for n, (di, e, m, lv, rg) in enumerate(sg):
            f = T.enter(int(di), int(e), int(m), lv, w)
            if f is None: miss += 1; continue
            s = int(e) if w == "follow" else -int(e)
            for x in rng.choice(EXS, 4, replace=False): D.append(X[n, x] - T.trade(int(di), f[0], f[1], s, SL[n, B.EX[x][1]], x)); G.append((B.EX[x][0], B.EX[x][1], n))
    D, G = np.array(D), np.array(G); print(w, len(D), "trades | bars minus ticks, points: mean", D.mean().round(2), "+-", (D.std() / len(D)**.5).round(2), "| same within 2 pts", (abs(D) < 2).mean().round(2), "| no fill found", miss)
    print("   by target", {B.TG[a]: round(float(D[G[:, 0] == a].mean()), 2) for a in set(G[:, 0])}, "| by stop", {B.SLN[a]: round(float(D[G[:, 1] == a].mean()), 2) for a in set(G[:, 1])})
