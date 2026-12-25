"""The targets of target_search.py on MFFU Rapid 150K accounts.   python target_accounts.py -> target_accounts.json"""
import json, time, target_search as T; from multiprocessing import Pool
C = [(t, s, n, x) for t in (10, 15, 20, 30, 40) for s, n, x in ((200, 2, 20), (200, 1, 20), (200, 0, 0), (100, 0, 0), (300, 0, 0))]
def row(q): return f"${q['mo']:,.0f}/mo ({q['lo']:,.0f}..{q['hi']:,.0f}) bought {q['bought']} burned {q['burned']} payouts {q['payouts']} net {q['net']:,.0f} pass {q['passed'] if q['passed'] is None else round(q['passed'], 2)}"
def fixed(a):                                                                             # mechanical size, nothing fitted: the largest at which `stops` full stops fit into a fresh account
    cfg, stops, mode, seed = a; Z = T.Z_(); t, s, n, x = cfg; full = (n + 1) * (s + .75 + .67) - x * n * (n + 1) / 2; k = max(1, int(4500 / stops / (2 * full))); X = T.get(cfg, "price" if mode == "old" else "raw"); how = "price" if mode == "old" else "raw"
    if mode == "random":
        r = T.np.random.default_rng(seed); di = X.di.values; m = r.integers(605, 780, len(di)); c = T.ZZ.setdefault("cf", T.pd.DataFrame(Z["M"]["c"]).ffill(axis=1).values); px = c[di, m + T.Y.O - 1]; e = T.np.where(px >= Z["op"][di], 1, -1); p, ex, ad, w = T.Y.sim(Z, T.np.stack([di, e, m, px], 1).astype(float), T.np.ones(len(Z["days"])), *cfg, touch=False); X = T.pd.DataFrame(dict(di=di, day=X.day.values, side=e, minute=m, pts=p, ex=ex, adds=ad, worst=w))
    D = T.days(X, cfg, how, .5 if mode == "worse" else 0.); cut = T.SPLIT.toordinal(); D = [d for d in D if (d[0] >= cut if mode == "last" else d[0] < cut if mode == "sel" else True)]; R = T.R; E = T.F.evals(R, D, k); G = T.F.funds(R, D, k, 0); c = T.F.path(R, D, E, G, 0)[0]; z = [T.F.path(R, D, E, G, i)[0]["permonth"] for i in range(0, len(D) // 3, 3)]; ok = [q[1] for q in E if q[1] >= 0]
    return dict(cfg=cfg, stops=stops, mode=mode, k=k, mo=float(T.np.mean(z)), lo=min(z), bought=c["bought"], burned=c["failed"] + c["funded_lost"], payouts=c["payouts"], net=c["net"], big=c["big"], low=c["low"], dry=c["nopay"], paid=c["paid"], cost=c["cost"], first=c["first"], passed=float(T.np.mean(ok)) if ok else 0)
F_ = [(t, s, n, x) for t in (10, 15, 20, 25, 30, 40) for s, n, x in ((200, 2, 20), (200, 0, 0), (100, 0, 0), (60, 0, 0))]
if __name__ == "__main__":
    t0 = time.time(); T.Z_(); O = {}
    with Pool(8) as p:
        for c, r in p.imap(T.acct, C, 1): O[str(c)] = r
        Q = p.map(fixed, [(c, st, m, 0) for c in F_ for st in (1, 2) for m in ("all", "sel", "last", "worse", "old")] + [(c, 1, "random", i) for c in F_ for i in range(24)], 8)
    json.dump(dict(search=O, fixed=Q), open("target_accounts.json", "w"), indent=0); print(f"{time.time()-t0:.0f}s")
    for c, r in O.items():
        a = max(r["all"], key=lambda k: r["all"][k]["mo"]); s = max(r["sel"], key=lambda k: r["sel"][k]["mo"]); safe = [k for k in r["all"] if r["all"][k]["burned"] == 0 and r["all"][k]["bought"] == 1 and r["all"][k]["payouts"]]; b = max(safe, key=lambda k: r["all"][k]["mo"]) if safe else None
        print(c, "\n   best in hindsight", a, row(r["all"][a]), "\n   never burned     ", b, row(r["all"][b]) if b else "none", "\n   chosen to Dec 2025", s, row(r["sel"][s]), "-> next year", row(r["last"][s]) if s in r["last"] else "-")
    print("MECHANICAL SIZE")
    for c in F_:
        for st in (1, 2):
            g = {q["mode"]: q for q in Q if q["cfg"] == c and q["stops"] == st and q["mode"] != "random"}; a = g["all"]; r = [q["mo"] for q in Q if q["cfg"] == c and q["mode"] == "random"]
            print(f"{c} fits {st} stop: {a['k']} MNQ | mo {a['mo']:,.0f} (low {a['lo']:,.0f}) bought {a['bought']} burned {a['burned']} payouts {a['payouts']} net {a['net']:,.0f} big {a['big']:,.0f} 1st {a['first']}d pass {a['passed']:.0%} | sel {g['sel']['mo']:,.0f} last {g['last']['mo']:,.0f} ({g['last']['payouts']}p) worse {g['worse']['mo']:,.0f} old {g['old']['mo']:,.0f}" + (f" | random {T.np.mean(r):,.0f} beats {T.np.mean([a['mo'] > v for v in r]):.0%}" if st == 1 else ""))
    print("B, exact floor:", {k: round(O["(10, 200, 2, 20)"]["all"][k]["net"]) for k in ("3|3|0", "4|4|0", "30|6|4500")})
