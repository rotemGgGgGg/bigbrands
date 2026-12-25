"""How fast can version B pay with at most TWO accounts? Trade sets x exits x sizes (evaluation, funded) x account, on random years made of real weeks (weeks drawn with replacement, order inside a week kept).
Worlds: "same" = Oct 2023 - Nov 2026 as it was; "x2" = weeks with a loser come twice as often; "old" = 2018 - Oct 2023, price-scaled. MFFU Rapid rules from factory.py; $200 for a 150K, $125 for a 50K (promotion on MFFU's page).
Sizes are MNQ of the FIRST entry; two adds make it three times that.    python speed.py -> speed.pkl, speed.txt"""
import sys, time, pickle, numpy as np, pandas as pd, more as M, factory as FA; from multiprocessing import Pool
R = {"150K": dict(FA.FIRM["MFFU Rapid 150K"], price=200), "50K": dict(FA.FIRM["MFFU Rapid 150K"], price=125, target=3000, ml=2000, buffer=2100, ecap=40, fcap=30)}
def flex(price, target, ml, dll, cap, gmin, pcap): return dict(FA.FIRM["LucidFlex 150K"], price=price, target=target, ml=ml, dll=dll, ecap=cap, fcap=cap, gmin=gmin, pcap=pcap, scale=((-1e9, cap // 2), (1000, cap * 3 // 4), (2000, cap)))
R["Flex 150K"] = flex(200, 9000, 4500, 2700, 100, 250, 3000); R["Flex 50K"] = flex(90, 3000, 2000, 1200, 40, 150, 2000)   # pipe/rules_lucidflex*.json, pipe/LUCID_RULES.md: no buffer, half the profit after 5 days of gmin or more, 5 payouts, open loss counts for the daily limit; MANUAL execution only
EXITS = {"stop 300, 2 adds": (10, 300, 2, 20), "stop 200, 2 adds": (10, 200, 2, 20), "stop 150, 2 adds": (10, 150, 2, 20), "stop 200, 1 add": (10, 200, 1, 20), "stop 300, no adds": (10, 300, 0, 0), "stop 150, no adds": (10, 150, 0, 0)}; B2 = (10, 200, 2, 20)
SETS = {**{"B " + n: ((M.B,), c, {}) for n, c in EXITS.items()}, "B + Wednesday": ((M.B,), B2, dict(skip=())), "B until 15:30": (((540, 605, 325),), B2, {}), "B + 09:30-10:00": ((M.B, (570, 600, 180)), B2, {}), "B + 03:00-06:00": ((M.B, (180, 360, 210)), B2, {}), "B + 00:00-06:00": ((M.B, (0, 360, 240)), B2, {})}
full = lambda c: (c[2] + 1) * (c[1] + 1.7) - c[3] * c[2] * (c[2] + 1) / 2                 # points lost per MNQ of the first entry at a full stop
def weeks(how, name):
    ws, cfg, kw = SETS[name]; T = M.join(*[M.window(how, w, cfg=cfg, **kw) for w in ws]); d = M.Z()["days"][T[:, 0].astype(int)]; mon = d - pd.to_timedelta(d.weekday, "D"); k = T[:, 6]; w = np.minimum(np.maximum(T[:, 7], 0), cfg[1] + 1); dd = (k + 1) * w - cfg[3] * k * (k + 1) / 2 + M.FEE * (k + 1); p = T[:, 4]
    A = pd.date_range(mon.min(), mon.max(), freq="7D"); o = {x: [] for x in A}
    for i in range(len(T)):
        t = (float(p[i]), max(float(dd[i]), -float(p[i])), float(p[i]) if p[i] > 0 else 0.); W = o[mon[i]]; q = int(d[i].weekday())
        if W and W[-1][0] == q: W[-1][1].append(t)
        else: W.append((q, [t]))
    return list(o.values()), np.array([any(t[0] <= 0 for _, r in x for t in r) for x in o.values()])
def life(R, D, st, pe, pf, nmax=2, days=365, legs=3):                                     # D: list of (day number, trades) -> bought, burned, day the first evaluation passed, payouts [(day, $)]
    sz = lambda pol, room, cap: int(min(cap // legs, max(1, pol[1] if pol[0] == "fix" else pol[1] * room / (2 * st)))); pay = []; burned = bought = i = 0; passed = None; N = len(D)
    while bought < nmax and i < N:
        bought += 1; bal = hi = best = 0.; fl = -R["ml"]; stage = g = np_ = 0; k0 = i; t0 = D[i][0]; dead = done = False
        while i < N:
            b0 = bal; lock = R["flock"] if stage else R["elock"]; cap = R["ecap"] if not stage else R["fcap"] if not R["scale"] else [c for v, c in R["scale"] if bal >= v][-1]
            bal, fl, hi, dead = FA.day(R, D[i][1], sz(pf if stage else pe, bal - fl, cap), bal, fl, hi, R["ml"], lock, bool(stage and R["intra"])); t = D[i][0]; i += 1
            if dead: break
            hi = max(hi, bal); fl = max(fl, min(lock, hi - R["ml"]))
            if not stage:
                best = max(best, bal - b0)
                if bal >= R["target"] and i - k0 >= R["mindays"] and best <= R["cons"] * bal: stage = 1; bal = hi = 0.; fl = -R["ml"]; t0 = t; passed = t if passed is None else passed
            else:
                g += bal - b0 >= max(R["gmin"], 1e-9); a = min(R["pcap"], (bal - R["buffer"]) * R["share"])
                if a >= R["pmin"] and t - t0 >= R["every"] and g >= R["green"] and bal - a > max(fl, 100 if R["green"] else fl):
                    bal -= a; pay.append((t, a * R["split"])); t0 = t; g = 0; np_ += 1; fl = 100 if R["green"] else fl
                    if np_ >= R["maxp"]: done = True; break
        burned += dead
        if not (dead or done): break
    return bought, burned, passed, pay
def summ(o, price):
    f = np.array([p[0][0] if p else 999 for *_, p in o]); ps = np.array([x[2] if x[2] is not None else 999 for x in o]); net = lambda m: np.array([sum(a for t, a in x[3] if t <= m) - price * x[0] for x in o]); y = net(365)
    return dict(p90=(f <= 91).mean(), p120=(f <= 122).mean(), p180=(f <= 182).mean(), py=(f <= 365).mean(), first=np.median(f[f < 999]) if (f < 999).any() else np.nan, med=np.median(f), passed=np.median(ps), dead=np.mean([x[1] == 2 for x in o]), bought=np.mean([x[0] for x in o]), m6=net(182).mean(), y=y.mean(), medy=np.median(y), lo=np.percentile(y, 10), hi=np.percentile(y, 90), lose=(y < 0).mean(), npay=np.mean([len(x[3]) for x in o]))
PE = [("fix", n) for n in (2, 3, 4, 6, 8, 10, 13, 16, 20)] + [("room", x) for x in (.3, .5, .7, .95)]; PF = [("fix", n) for n in (2, 3, 4, 6, 8, 10)] + [("room", x) for x in (.3, .5, .9)]; WK = {}
def worlds(name):
    if name not in WK: a, la = weeks("raw", name); b, lb = weeks("price", name); WK[name] = {"same": (a, np.ones(len(a)) / len(a)), "x2": (a, (1 + la) / (1 + la).sum()), "old": (b, np.ones(len(b)) / len(b))}
    return WK[name]
def paths(name, w, n, seed, nw=52): V, p = worlds(name)[w]; r = np.random.default_rng(seed); return [[(7 * j + q, t) for j, i in enumerate(r.choice(len(V), nw, p=p)) for q, t in V[i]] for _ in range(n)]
def job(a): name, acc, n, plans, seed = a; st = full(SETS[name][1]); o = []; P = {w: paths(name, w, n, seed) for w in ("same", "x2", "old")}; return [((name, acc, pe, pf), {w: summ([life(R[acc], D, st, pe, pf, legs=SETS[name][1][2] + 1) for D in P[w]], R[acc]["price"]) for w in P}) for pe, pf in plans]
fm = lambda s: f"payout 3mo {s['p90']:4.0%} 4mo {s['p120']:4.0%} 6mo {s['p180']:4.0%} year {s['py']:4.0%} | both burned {s['dead']:4.0%} | year net median {s['medy']:7,.0f} mean {s['y']:7,.0f} (10% {s['lo']:,.0f}, 90% {s['hi']:,.0f})"
sh = lambda k, v: print("\n  " + f"{k[0]} | {k[1]} | evaluation {k[2][0]} {k[2][1]}, funded {k[3][0]} {k[3][1]}", *[f"\n     {w:4s} {fm(v[w])}" for w in v], sep="")
if __name__ == "__main__":
    t0 = time.time(); M.Z(); pl = [(e, f) for e in PE for f in PF]
    for n in SETS: a, la = weeks("raw", n); p = np.array([t[0] for W in a for _, r in W for t in r]); q = np.array([t[1] for W in a for _, r in W for t in r]); print(f"{n:22s} {len(p)} trades, losers {(p<=0).sum()}, mean {p.mean():+.2f}, full stop ${2*full(SETS[n][1]):,.0f} per MNQ, worst open loss ${2*q.max():,.0f}, open loss over $300 per MNQ: {(2*q>300).mean():.1%}")
    with Pool(14) as p: A = dict(x for r in p.imap_unordered(job, [(n, a, 200, pl[i::9], 7) for n in SETS for a in R for i in range(9)], 1) for x in r)
    print(f"{len(A)} plans x 3 worlds x 200 random years, {time.time()-t0:.0f}s"); pickle.dump(A, open("speed.pkl", "wb"))
    for acc in R:
        print(f"\n######## {acc}: best plans"); Q = [q for q in A if q[1] == acc]
        for t, k in (("payout within 3 months (same)", lambda v: v["same"]["p90"] + v["same"]["y"] / 1e6), ("payout within 6 months (same + x2)", lambda v: v["same"]["p180"] + v["x2"]["p180"]), ("mean year (same + x2)", lambda v: v["same"]["y"] + v["x2"]["y"]), ("both burned 25 % or less, payout within 6 months", lambda v: v["same"]["p180"] if v["same"]["dead"] <= .25 else -1)):
            print("\n== " + t, end=""); [sh(q, A[q]) for q in sorted(Q, key=lambda q: -k(A[q]))[:2]]
    sys.exit()
    for t, k in (("the safe track so far: B stop 200, 3 and 3", None), ("fastest: payout within 3 months, same world", lambda v: v["same"]["p90"]), ("payout within 6 months, average of same and x2", lambda v: v["same"]["p180"] + v["x2"]["p180"]), ("mean year, average of same and x2", lambda v: v["same"]["y"] + v["x2"]["y"]), ("median year in x2", lambda v: v["x2"]["medy"]), ("both burned 25 % or less, most payouts within 6 months", lambda v: v["same"]["p180"] if v["same"]["dead"] <= .25 else -1)):
        print("\n== " + t); K = [("B stop 200, 2 adds", "150K", ("fix", 3), ("fix", 3))] if k is None else sorted(A, key=lambda q: -k(A[q]))[:5]; [sh(q, A[q]) for q in K]
