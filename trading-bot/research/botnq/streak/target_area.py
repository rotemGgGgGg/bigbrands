"""Is target 20-30 / stop 60 / no adds an area or a lone point? Mechanical size (one full stop fits).   python target_area.py -> target_area.json"""
import json, numpy as np, target_search as T, target_accounts as A; from multiprocessing import Pool
C = [(t, s, 0, 0) for t in (15, 20, 25, 30, 35) for s in (40, 50, 60, 70, 80)]
def shift(a):                                                                             # the same rule on neighbouring ranges, and without B's filters
    nm, kw = a; o = {}
    for t in (20, 25, 30): X = T.Y.trades(T.Z_(), "raw", None, cfg=(t, 60, 0, 0), **kw); X = X[X.day >= T.Y.CUT]; o[t] = (T.desc(X[X.day < T.SPLIT].pts)["mean"], T.desc(X[X.day >= T.SPLIT].pts)["mean"], len(X))
    return nm, o
if __name__ == "__main__":
    T.Z_()
    with Pool(8) as p:
        Q = p.map(A.fixed, [(c, 1, m, 0) for c in C for m in ("all", "sel", "last", "worse", "old")], 2); S = dict(p.map(T.one, C, 2)); V = p.map(shift, [("B's entry", {}), ("range 09:00-10:00", dict(rg=(540, 600, 180))), ("range 09:00-10:15", dict(rg=(540, 615, 165))), ("range 09:30-10:05", dict(rg=(570, 605, 175))), ("range 08:30-10:05", dict(rg=(510, 605, 175))), ("no filters", dict(dow=-1, dirn=0)), ("against the day", dict(dirn=-1)), ("no Monday instead", dict(dow=0))], 1)
    for c in C:
        g = {q["mode"]: q for q in Q if q["cfg"] == c}; a = g["all"]; s = S[c]
        print(f"t{c[0]} s{c[1]} {a['k']}MNQ win {s['all']['win']:.0%} streak {s['all']['avg']:.1f}/{s['all']['longest']} mean sel {s['sel']['mean']:+.2f} last {s['last']['mean']:+.2f} old {s['old']['mean']:+.2f} | mo {a['mo']:,.0f} low {a['lo']:,.0f} bought {a['bought']} payouts {a['payouts']} paid {a['paid']:,.0f} net {a['net']:,.0f} deepest {a['low']:,.0f} dry {a['dry']} pass {a['passed']:.0%} | sel {g['sel']['mo']:,.0f} last {g['last']['mo']:,.0f} worse {g['worse']['mo']:,.0f} old {g['old']['mo']:,.0f}")
    for n, o in V: print(n, {t: (round(a, 2), round(b, 2), c) for t, (a, b, c) in o.items()})
    json.dump(dict(accounts=Q, stats={str(c): v for c, v in S.items()}, shift=V), open("target_area.json", "w"), indent=0)
