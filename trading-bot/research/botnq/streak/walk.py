"""Does the METHOD work? The same kind of search (target 6-10, wide stops, adds, filters, picked by expected streak on 26 months) repeated in every year since 2013, each time judged on the next 12 months.
Price-scaled points, all costs scaled.      python walk.py -> walk.json"""
import json, os, time, itertools, numpy as np, pandas as pd, oldyears as Y; from multiprocessing import Pool
WN = [(0, 360, 240), (540, 605, 175), (0, 570, 210), (180, 570, 210), (360, 570, 210), (-360, 570, 210), (570, 585, 195), (570, 600, 180), (570, 630, 150)]
EX = [(t, s, n, x) for t in (6, 8, 10) for s in (100, 200, 300, 400) for n, x in ((0, 0), (1, 20), (2, 10), (2, 20), (2, 30))]; K = 300; Z = None
def job(a):
    global Z
    if Z is None: Z = Y.load("NQ")
    w, part = a; g = Y.signals(Z, *WN[w]); f = Z["op"] / 22000.; g = g[np.isfinite(f[g[:, 0].astype(int)])]; R = []
    for j in part: p, _, ad, _ = Y.sim(Z, g, f, *EX[j], comm=0); R.append((p - .67 * (ad + 1)).astype(np.float32))
    return w, part, g, np.array(R)
def filt(Z, g):
    di, e = g[:, 0].astype(int), g[:, 1]; cl = pd.Series(pd.DataFrame(Z["M"]["c"][:, :Y.O + 960]).ffill(axis=1).values[:, -1]); op = pd.Series(Z["op"]); dow = Z["days"].weekday.values[di]; v = pd.Series(Z["adr"] / Z["op"]).rolling(250, min_periods=60).rank(pct=True).values[di]; A = [((g[:, 3] - Z["op"][di]) * e), np.sign(cl - op).shift(1).values[di] * e, np.sign(cl - cl.rolling(20).mean()).shift(1).values[di] * e, (op - cl.shift(1)).values[di] * e]
    F = [("none", 0, np.ones(len(g), bool))] + [("not " + n, 1, dow != i) for i, n in enumerate(("Monday", "Tuesday", "Wednesday", "Thursday", "Friday"))] + [("calm", 2, v <= 1 / 3), ("middle", 2, (v > 1 / 3) & (v <= 2 / 3)), ("wild", 2, v > 2 / 3)]
    for i, n in enumerate(("day direction", "yesterday", "20-day trend", "gap")): F += [(n + " with", 3 + i, A[i] > 0), (n + " against", 3 + i, A[i] < 0)]
    C = [(a, F[0]) for a in F] + [(a, b) for a, b in itertools.combinations(F[1:], 2) if a[1] != b[1]]; return [a[0] + (" + " + b[0] if b[1] else "") for a, b in C], np.array([a[2] & b[2] for a, b in C])
if __name__ == "__main__":
    t0 = time.time(); Z = Y.load("NQ"); parts = [list(q) for q in np.array_split(np.arange(len(EX)), 4)]; G, X = {}, {w: [None] * len(EX) for w in range(len(WN))}
    with Pool(8) as p:
        for w, part, g, r in p.imap_unordered(job, [(w, q) for w in range(len(WN)) for q in parts], 1):
            G[w] = g
            for j, x in zip(part, r): X[w][j] = x
    X = {w: np.array(v) for w, v in X.items()}; FL = {w: filt(Z, G[w]) for w in G}; day = {w: Z["days"][G[w][:, 0].astype(int)] for w in G}; print(f"{time.time()-t0:.0f}s, combinations", f"{len(WN)*len(EX)*len(FL[0][0]):,}"); out = []
    for y in list(range(2013, 2026)):
        s1 = pd.Timestamp(f"{y}-12-15"); s0 = s1 - pd.DateOffset(months=26); e1 = s1 + pd.DateOffset(months=12); C = []
        for w in G:
            a = (day[w] > s0) & (day[w] <= s1); b = (day[w] > s1) & (day[w] <= e1); M = FL[w][1]; L = (X[w] <= 0).astype(np.float32); r = [f(q) for q in (a, b) for f in (lambda q: M[:, q].sum(1)[:, None].astype(float) * np.ones((1, len(EX))), lambda q: M[:, q].astype(np.float32) @ L[:, q].T, lambda q: M[:, q].astype(np.float32) @ X[w][:, q].T)]
            n, l, s = r[:3]; sc = np.where((n >= 200) & (s > 0), (n + K) / (l + K * l[:1] / n[:1] + 1), 0); C += [(sc[i, j], w, i, j, *[float(z[i, j]) for z in r]) for i, j in zip(*np.unravel_index(np.argsort(-sc, axis=None)[:60], sc.shape)) if sc[i, j] > 0]
        C.sort(key=lambda c: -c[0]); T, seen = [], {}
        for c in C:
            if (c[1], c[2]) in seen or sum(1 for q in seen if q[0] == c[1]) >= 3: continue
            seen[c[1], c[2]] = 1; T.append(c)
            if len(T) == 10: break
        if not T: print(y, "nothing passes"); out.append(dict(year=y, picks=[])); continue
        q = np.array([c[4:] for c in T]); out.append(dict(year=y, picks=[dict(range=WN[c[1]], filter=FL[c[1]][0][c[2]], exit=EX[c[3]], sel=c[4:7], next=c[7:]) for c in T])); c = T[0]
        print(f"chosen on 26 months to Dec {y}: top 10 lost {q[:,1].sum():.0f}/{q[:,0].sum():.0f} = {q[:,1].sum()/q[:,0].sum():.2%}, mean {q[:,2].sum()/q[:,0].sum():+.1f} | next 12 months {q[:,4].sum():.0f}/{q[:,3].sum():.0f} = {q[:,4].sum()/q[:,3].sum():.2%}, mean {q[:,5].sum()/q[:,3].sum():+.1f}, profitable {(q[:,5]>0).sum()}/{len(q)} | first: {c[5]:.0f}/{c[4]:.0f} -> {c[8]:.0f}/{c[7]:.0f} mean {c[9]/max(c[7],1):+.1f}  {WN[c[1]]} {FL[c[1]][0][c[2]]} {EX[c[3]]}")
    json.dump(out, open("walk.json", "w"), indent=1, default=float); print(f"{time.time()-t0:.0f}s")
