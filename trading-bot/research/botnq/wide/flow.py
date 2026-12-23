"""ORDER FLOW track, tick year only. Choose on the first half of the tick year, judge once on the second half.
Event: touch of a range edge. Decision at the touch (flow of the seconds before it) or 5 / 15 / 30 s after it (flow since the touch too). Always a market order 50 ms after the decision.
Features, signed by the edge: delta share, net share of 10+ lot trades, volume against the last 10 minutes, trade size against the last 10 minutes. Thirds cut on the first half only.
    python flow.py pick -> flow_picks.json ;  python flow.py judge -> flow_judge.json"""
import os, sys, json, time, numpy as np, base as B, tick_engine as T
from multiprocessing import Pool
T.swap(); R = np.array([r for r in B.rows(B.JUD0, B.JUD1) if r in T.DAY]); H1, H2 = R[:len(R) // 2], R[len(R) // 2:]; DEL = (0, 5, 15, 30); BEF = (10, 30, 120); KIND = ("delta", "big-lot net", "volume", "trade size"); SETS = [(a, b, u, k) for a, b in B.RANGES for u in B.UNTIL for k in (1, 2)]
FEAT = [(f"{n}, {w} s before", w, i) for w in BEF for i, n in enumerate(KIND)] + [(f"{n} since the touch", 0, i) for i, n in enumerate(KIND)]; COND = [(-1, 0)] + [(f, q) for f in range(len(FEAT)) for q in range(3)]; Q = ("low", "middle", "high")
def shares(x, base):
    v = x[:, 4].sum() + x[:, 5].sum(); return [(x[:, 4].sum() - x[:, 5].sum()) / max(v, 1), x[:, 7].sum() / max(v, 1), v / len(x) / max(base[0], 1e-9), v / max(x[:, 6].sum(), 1) / max(base[1], 1e-9)]
def events(st, days):
    """one row per touch and delay: entry data and features"""
    a, b, u, k = st; sg = B.signals(a, b, u, k, "follow", days); SL = B.stops(sg, "follow"); SF = B.stops(sg, "fade"); out = []
    for n, (di, e, m, lv, rg) in enumerate(sg):
        di, e = int(di), int(e); f = T.enter(di, e, int(m), lv, "follow")
        if f is None: continue
        t, q, t0, _ = T.day(di); c = int((f[2] - t0) // 10**9) + B.O * 60; s1 = np.asarray(T.SB[T.DAY[di][0], c - 600:c + 30]); bv = s1[:600, 4:6].sum() / 600; base = (bv, 600 * bv / max(s1[:600, 6].sum(), 1)); pre = []
        for w in BEF: z = shares(s1[600 - w:600], base); pre += [z[0] * e, z[1] * e, z[2], z[3]]
        for d in DEL:
            ns = f[0] if d == 0 else t0 + (c - B.O * 60 + d) * 10**9 + T.LAT; i = np.searchsorted(t, ns, "right") - 1; z = shares(s1[600:600 + d], base) if d else [0, 0, 0, 0]; out.append((di, e, d, ns, float(q[i, 2]), float(q[i, 1]), SL[n], SF[n], pre + [z[0] * e, z[1] * e, z[2], z[3]]))
    return out
def outcomes(di, ns, px, s, SL):
    """560 exits from second bars; same second with target and stop counts as a stop"""
    t, q, t0, (hi, lo) = T.day(di); k = int((ns - t0) // 10**9) + 1; K = B.END * 60 - 1; U, D = (hi[k:K] - px, px - lo[k:K]) if s > 0 else (px - lo[k:K], hi[k:K] - px); i, j = np.searchsorted(t, [ns, t0 + k * 10**9], "right"); f = (q[i:j, 0] - px) * s
    U, D = np.maximum.accumulate(np.r_[f.max() if len(f) else -1e9, U]), np.maximum.accumulate(np.r_[-f.min() if len(f) else -1e9, D]); n = len(U); ia = {g: int(np.searchsorted(U, g + .25)) for g in TGS}; ib = [int(np.searchsorted(D, x)) for x in SL]; lim = [min(n - 1, tm * 60) if tm else n - 1 for tm in B.TM]; cl = [(T.market(di, ns + l * 10**9, s) - px) * s for l in lim]
    r = {(g, j, m): (g if ia[g] < ib[j] and ia[g] <= lim[m] else -SL[j] - B.STOPSLIP if ib[j] <= lim[m] else cl[m]) for g in TGS for j in range(len(SL)) for m in range(len(B.TM))}
    return np.array([(r[(B.TG[g], j, m)] if not md else (r[(B.TG[g], j, m)] + r[(3 * B.TG[g], j, m)]) / 2) - B.COMM for g, j, m, md in B.EX], np.float32)
TGS = sorted({g * f for g in B.TG for f in (1, 3)})
def cut(E, d): F = np.array([x[8] for x in E if x[2] == d]); return np.quantile(F, [1 / 3, 2 / 3], axis=0)
def cond(E, d, C): F = np.array([x[8] for x in E if x[2] == d]); return np.stack([np.ones(len(F), bool)] + [(F[:, f] <= C[0, f]) if q == 0 else (F[:, f] > C[1, f]) if q == 2 else (F[:, f] > C[0, f]) & (F[:, f] <= C[1, f]) for f, q in COND[1:]])
def scan(i):
    E = events(SETS[i], H1); out = np.zeros((len(DEL), 2, len(COND), len(B.EX), 5), np.float32)
    if len(E) < 160: return i, out
    for a, d in enumerate(DEL):
        e = [x for x in E if x[2] == d]; C = cond(E, d, cut(E, d)).astype(float); n = C.sum(1)[:, None]; h = np.array([x[0] <= np.median(H1) for x in e])
        for w in (0, 1):
            X = np.stack([outcomes(x[0], x[3], x[4] if (x[1] > 0) == (w == 0) else x[5], x[1] if w == 0 else -x[1], x[6] if w == 0 else x[7]) for x in e]).astype(float)
            with np.errstate(all="ignore"): m = C @ X / n; sd = np.sqrt(np.maximum(C @ (X * X) / n - m * m, 1e-9)); out[a, w] = np.nan_to_num(np.stack([np.broadcast_to(n, m.shape), m, m / sd * np.sqrt(n), (C * h) @ X / (C * h).sum(1)[:, None], (C * ~h) @ X / (C * ~h).sum(1)[:, None]], -1))
    return i, out
def name(p):
    a, b, u, k = SETS[p["set"]]; q = dict(set=B.SETS.index((a, b, u, k, ("follow", "fade")[p["w"]])), ex=p["ex"], f=0); f, z = COND[p["c"]]; return B.label(q) + f" | {'at the touch' if not DEL[p['d']] else f'{DEL[p['d']]} s after the touch'}" + (f", {Q[z]} {FEAT[f][0]}" if f >= 0 else "")
def pick():
    t = time.time(); M = np.zeros((len(SETS), len(DEL), 2, len(COND), len(B.EX), 5), np.float32)
    with Pool(4) as p:
        for i, o in p.imap_unordered(scan, range(len(SETS)), 2): M[i] = o
    print(f"scan {time.time()-t:.0f}s; {np.prod(M.shape[:-1]):,} combinations; no flow condition: median mean {np.median(M[:, :, :, 0, :, 1][M[:, :, :, 0, :, 0] > 0]):+.2f}"); best = []; stn = [[k for k in (j - 1, j, j + 1) if 0 <= k <= 5] if j < 6 else [6, 7, 8, 9] for j in range(10)]; TT = M[..., 2].reshape(*M.shape[:4], len(B.TG), 10, 4, 2)
    for i, (a, b, u, k) in enumerate(SETS):
        nb = [i] + [SETS.index((a, b, v, k)) for v in B.UNTIL if abs(B.UNTIL.index(v) - B.UNTIL.index(u)) == 1]
        for d in range(len(DEL)):
            nd = [x for x in (d - 1, d, d + 1) if 0 <= x < len(DEL)]
            for w in (0, 1):
                n, m, tt, h1, h2 = (M[i, d, w, 1:, :, q] for q in range(5)); cand = np.argwhere((n >= 40) & (tt > 1.5) & (h1 > 0) & (h2 > 0)); cand = cand[np.argsort(-tt[tuple(cand.T)])[:1000]]; top = (-9, None)
                for c, x in cand:
                    if d == 0 and FEAT[COND[c + 1][0]][1] == 0: continue                          # nothing has happened since the touch yet
                    g, j, tm, md = B.EX[x]; dd = [y for y in nd if not (FEAT[COND[c + 1][0]][1] == 0 and DEL[y] == 0)]; z = TT[np.ix_(nb, dd, [w], [c + 1], range(max(g - 1, 0), min(g + 2, len(B.TG))), stn[j], [tm], [md])].ravel()
                    if (z > 0).mean() >= .8 and np.median(z) > top[0]: top = (float(np.median(z)), dict(set=i, d=d, w=w, c=int(c) + 1, ex=int(x), n=int(n[c, x]), mean=float(m[c, x]), t=float(tt[c, x])))
                if top[1]: best.append(dict(top[1], score=top[0], key=(a, b, k, w)))
    seen, out = set(), []
    for p in sorted(best, key=lambda p: -p["score"]):
        if p["key"] in seen: continue
        seen.add(p.pop("key")); p["name"] = name(p); out.append(p)
    out = out[:20]; json.dump(out, open(os.path.join(B.H, "flow_picks.json"), "w"), indent=1)
    for p in out: print(f"{p['score']:.2f} t {p['t']:.2f} n {p['n']} mean {p['mean']:+.2f} | {p['name']}")
def one(q):
    p = json.load(open(os.path.join(B.H, "flow_picks.json")))[q]; st = SETS[p["set"]]; d = DEL[p["d"]]; C = cut(events(st, H1), d); E = events(st, H2); ok = cond(E, d, C)[p["c"]]; e = [x for x, y in zip([x for x in E if x[2] == d], ok) if y]; j = B.EX[p["ex"]][1]; a, b, u, k = st; lo, hi = b * 60, min(b + u, 930) * 60; rng = np.random.default_rng(300 + q); x, S, V = [], [], [[], []]
    for r in e:
        s = r[1] if p["w"] == 0 else -r[1]; sl = float(r[6 + p["w"]][j]); x.append(T.trade(r[0], r[3], r[4] if s > 0 else r[5], s, sl, p["ex"]))
        for v, dd in ((V[0], np.full(500, r[0])), (V[1], rng.choice(H2, 500))):
            z = []
            for di, c in zip(dd, rng.integers(lo, hi, 500)): t, qq, t0, _ = T.day(int(di)); ns = t0 + int(c) * 10**9; i = max(np.searchsorted(t, ns, "right") - 1, 0); z.append(T.trade(int(di), ns, float(qq[i, 2] if s > 0 else qq[i, 1]), s, sl, p["ex"]))
            v.append(z)
    x = np.array(x); v1, v2 = np.array(V[0]).mean(0), np.array(V[1]).mean(0); o = dict(name=p["name"], sel=dict(n=p["n"], mean=p["mean"], t=p["t"]), n=len(x), win=float((x > 0).mean()), mean=float(x.mean()), usd=float(2 * x.mean()), t=float(x.mean() / x.std(ddof=1) * len(x)**.5), avg_win=float(x[x > 0].mean()) if (x > 0).any() else 0, avg_loss=float(-x[x <= 0].mean()) if (x <= 0).any() else 0, random_mean=float(v1.mean()), beats=float((x.mean() > v1).mean()), random2=float(v2.mean()), beats2=float((x.mean() > v2).mean())); return o
if __name__ == "__main__":
    if sys.argv[1] == "pick": pick()
    else:
        P = json.load(open(os.path.join(B.H, "flow_picks.json")))
        with Pool(4) as p: O = p.map(one, range(len(P)), 1)
        json.dump(O, open(os.path.join(B.H, "flow_judge.json"), "w"), indent=1)
        for r in sorted(O, key=lambda r: -r["mean"]): print(f"n {r['n']} win {r['win']:.0%} mean {r['mean']:+.2f} (chosen {r['sel']['mean']:+.2f}) t {r['t']:+.2f} w/l {r['avg_win']:.1f}/{r['avg_loss']:.1f} | same days {r['random_mean']:+.2f} beats {r['beats']:.1%} | random days {r['random2']:+.2f} beats {r['beats2']:.1%} | {r['name']}")
