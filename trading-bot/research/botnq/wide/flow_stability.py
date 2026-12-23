"""Stability of the order-flow picks on the judgement half: neighbours of each pick, the same rule without the flow condition, and that parent on the 26 selection months (bars).
    python flow_stability.py -> flow_stability.json"""
import os, json, sys, numpy as np, base as B, flow as L, tick_engine as T
from multiprocessing import Pool
P = json.load(open(os.path.join(B.H, "flow_picks.json")))
def real(E, ok, d, w, ex):
    j = B.EX[ex][1]; r = [x for x, y in zip([x for x in E if x[2] == d], ok) if y]; return np.array([T.trade(x[0], x[3], x[4] if (x[1] > 0) == (w == 0) else x[5], x[1] if w == 0 else -x[1], float(x[6 + w][j]), ex) for x in r]), np.array([x[0] for x in r])
def one(q):
    p = P[q]; a, b, u, k = L.SETS[p["set"]]; g, j, tm, md = B.EX[p["ex"]]; w, c, di = p["w"], p["c"], p["d"]; f = L.COND[c][0]; iu = B.UNTIL.index(u); N = []; ev = {}
    def E(st):
        if st not in ev: ev[st] = (L.events(st, L.H1), L.events(st, L.H2))
        return ev[st]
    def cell(st, d, cc, ex): e1, e2 = E(st); D = L.DEL[d]; return real(e2, L.cond(e2, D, L.cut(e1, D))[cc], D, w, ex)
    st = L.SETS[p["set"]]; x, days = cell(st, di, c, p["ex"]); by = {}
    for v, z in zip(x, days): by[int(z)] = by.get(int(z), 0) + float(v)
    for g2 in range(max(g - 1, 0), min(g + 2, len(B.TG))):
        for j2 in L_ST[j]:
            if (g2, j2) != (g, j): N.append(cell(st, di, c, B.EX.index((g2, j2, tm, md)))[0].mean())
    for t2 in (tm - 1, tm + 1):
        if 0 <= t2 < 4: N.append(cell(st, di, c, B.EX.index((g, j, t2, md)))[0].mean())
    exitn = len(N)
    for i2 in (iu - 1, iu + 1):
        if 0 <= i2 < 3: N.append(cell((a, b, B.UNTIL[i2], k), di, c, p["ex"])[0].mean())
    for d2 in (di - 1, di + 1):
        if 0 <= d2 < 4 and not (L.FEAT[f][1] == 0 and L.DEL[d2] == 0): N.append(cell(st, d2, c, p["ex"])[0].mean())
    rn = [r for r in B.RANGES if (r[0] == a and r[1] != b and abs(r[1] - b) <= 210) or (r[1] == b and r[0] != a and abs(r[0] - a) <= 210)]; RG = [cell((*r, u, k), di, c, p["ex"])[0].mean() for r in rn]
    par, _ = cell(st, di, 0, p["ex"]); th = [cell(st, di, 1 + 3 * f + z, p["ex"])[0].mean() for z in range(3)]
    way = ("follow", "fade")[w]; r = B.rows(B.SEL0, B.SEL1); sg = B.signals(a, b, u, k, way, r); X = B.outcomes(sg, way, B.stops(sg, way))[:, p["ex"]]
    return dict(name=p["name"], n=len(x), mean=float(x.mean()), exits=[float(v) for v in N[:exitn]], entry=[float(v) for v in N[exitn:]], ranges=[float(v) for v in RG], parent=float(par.mean()), parent_n=len(par), thirds=[float(v) for v in th], parent26=float(X.mean()), parent26_n=len(X), days=by)
L_ST = [[k for k in (j - 1, j, j + 1) if 0 <= k <= 5] if j < 6 else [6, 7, 8, 9] for j in range(10)]
if __name__ == "__main__":
    with Pool(4) as p: O = p.map(one, range(len(P)), 1)
    json.dump(O, open(os.path.join(B.H, "flow_stability.json"), "w"), indent=1); f = lambda v: "/".join(f"{x:+.1f}" for x in v)
    for o in sorted(O, key=lambda o: -o["mean"])[:8]: print(f"{o['mean']:+.2f} | {o['name']}\n    exits {f(o['exits'])}\n    window, delay {f(o['entry'])} | other ranges {f(o['ranges'])}\n    without flow {o['parent']:+.2f} (n {o['parent_n']}), low/mid/high {f(o['thirds'])} | without flow, 26 months of bars {o['parent26']:+.2f} (n {o['parent26_n']})")
    al = [v for o in O for v in o["exits"] + o["entry"] + o["ranges"]]; print("all neighbours of all 20: positive", round(float(np.mean(np.array(al) > 0)), 2), "mean", round(float(np.mean(al)), 2)); D = sorted({d for o in O for d in o["days"]}); S = np.array([sum(o["days"].get(d, 0) / o["n"] for o in O) / len(O) for d in D]); rng = np.random.default_rng(3); bs = S[rng.integers(0, len(S), (5000, len(S)))].sum(1); print("pooled mean of the 20:", S.sum().round(2), "95% by day:", np.quantile(bs, [.025, .975]).round(2))
