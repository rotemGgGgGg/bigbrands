"""Account factory on version B with a 200-point stop: buy a 150K evaluation, pass, withdraw as often as allowed until it breaks, buy again. One account at a time.
Trades: final_trades.csv (24 Oct 2023 - 11 Dec 2026) with the stop at 200; old years: oldyears.py, price-scaled, scaled costs. Rules: payout/rules_mffu.json, pipe/rules_lucidflex150k.json.
Size = MNQ of the first entry; two adds of the same size, so up to 3x. An open loss that reaches the floor kills the account; a losing trade is taken to show its best open profit first (hurts an intraday floor).
    python factory.py -> factory.json"""
import json, os, sys, numpy as np, pandas as pd; from multiprocessing import Pool
H = os.path.dirname(os.path.abspath(__file__)); X_, NA, T_ = 20, 2, 10; FULL = 3 * (-200.75 + 20 - .67)
P = {k: {a: b["value"] for a, b in v.items() if isinstance(b, dict)} for k, v in json.load(open(os.path.join(H, "..", "payout", "rules_mffu.json"), encoding="utf-8"))["profiles"].items()}
base = dict(dll=None, share=1., green=0, gmin=0, scale=None, mindays=2)
FIRM = {"MFFU Rapid 150K": dict(base, price=463, target=9000, ml=4500, elock=0, cons=.5, ecap=100, intra=True, flock=100, fcap=80, buffer=4600, every=1, pmin=500, pcap=1e9, split=.9, maxp=10**6, live=10000, slots=3),
        "MFFU Pro 150K": dict(base, price=557, target=9000, ml=4500, elock=0, cons=.5, ecap=90, intra=False, flock=None, fcap=90, buffer=4600, every=14, pmin=1000, pcap=1e5, split=.8, maxp=3, live=1e9, slots=1),
        "LucidFlex 150K": dict(base, price=232.88, target=9000, ml=4500, elock=1e9, cons=.4, ecap=100, intra=False, flock=100, fcap=100, buffer=0, every=0, pmin=500, pcap=3000, split=.9, maxp=5, live=1e9, slots=5, dll=2700, share=.5, green=5, gmin=250, scale=((0, 50), (1000, 75), (2000, 100)), mindays=3)}
def dip(w): k = np.where(w >= 40.25, 2, np.where(w >= 20.25, 1, 0)); return (k + 1) * w - X_ * k * (k + 1) / 2, k   # open loss of the whole position when price is w points against the first entry
def new():
    d = pd.read_csv(os.path.join(H, "final_trades.csv")); d = d[d.version == "B"]; w = d.worst.clip(lower=0).values; hit = w >= 200; p = np.where(hit, FULL, d.pts.values); dd, k = dip(np.minimum(w, 200.75)); return pack(pd.to_datetime(d.date), p, dd + .67 * (k + 1), k)
def old():
    import oldyears as Y
    Z = Y.load("NQ"); X = Y.trades(Z, "price", None, cfg=(10, 200, 2, 20), comm=0); X["pts"] -= .67 * (X.adds + 1); X = X[(X.day >= "2011-01-03") & (X.day < Y.CUT)]; dd, k = dip(np.minimum(X.worst.values, 200.75)); return pack(X.day, X.pts.values, dd + .67 * (k + 1), k)
def pack(day, p, dd, k):                                                                   # -> list of days: (calendar day, [(points, worst open loss, best open profit), ...])
    out = []
    for d, a, b, c in zip(pd.DatetimeIndex(day), p, dd, k):
        q = d.toordinal(); t = (float(a), max(float(b), -float(a)), float(a) if a > 0 else 9.33 * (int(c) + 1))
        if out and out[-1][0] == q: out[-1][1].append(t)
        else: out.append((q, [t]))
    return out
def day(R, tr, n, bal, fl, hi, ml, lock, intra, nmax=None):                                 # one day -> balance, floor, high, dead, best open day profit
    s0 = bal; stop = False
    for a, dd, up, *path in tr:                                                             # path: (best open profit so far, open loss) pairs in time order, for a floor that follows open profit
        if stop: break
        u = 2 * n; room = bal - fl
        if intra and path:
            for pk, dn in path[0]:
                f2 = max(fl, min(lock, max(hi, bal + u * pk) - ml))
                if bal - u * dn <= f2: return f2, f2, hi, True
            hi = max(hi, bal + u * up); fl = max(fl, min(lock, hi - ml)); bal += u * a; hi = max(hi, bal); fl = max(fl, min(lock, hi - ml))
            if bal <= fl: return bal, fl, hi, True
            continue
        if intra and up > a: hi = max(hi, bal + u * up); fl = max(fl, min(lock, hi - ml)); room = bal - fl
        lim = R["dll"] - (s0 - bal) if R["dll"] else 1e18
        if u * dd >= min(room, lim):
            if room <= lim: return bal - room, fl, hi, True
            bal -= lim; stop = True; continue
        bal += u * a
        if intra: hi = max(hi, bal); fl = max(fl, min(lock, hi - ml))
        if bal <= fl: return bal, fl, hi, True
    return bal, fl, hi, False
def evals(R, D, n):                                                                        # from every start day: (last day used, 1 pass / 0 dead / -1 data over)
    out = []
    for s in range(len(D)):
        bal, hi, fl, best, r = 0., 0., -R["ml"], 0., (len(D) - 1, -1)
        for i in range(s, len(D)):
            b0 = bal; bal, fl, hi, dead = day(R, D[i][1], n, bal, fl, hi, R["ml"], R["elock"], False)
            if dead: r = (i, 0); break
            best = max(best, bal - b0); hi = max(hi, bal); fl = max(fl, min(R["elock"], hi - R["ml"]))
            if bal >= R["target"] and i - s + 1 >= R["mindays"] and best <= R["cons"] * bal: r = (i, 1); break
        out.append(r)
    return out
def funds(R, D, n, keep):
    out = []
    for s in range(len(D)):
        lock = R["flock"] if R["flock"] is not None else 1e18; bal, hi, fl, log, g, t0, r = 0., 0., -R["ml"], [], 0, D[s][0], (len(D) - 1, -1)
        for i in range(s, len(D)):
            m = n if not R["scale"] else min(n, [c for v, c in R["scale"] if bal >= v or v == 0][-1] // 3); b0 = bal; bal, fl, hi, dead = day(R, D[i][1], m, bal, fl, hi, R["ml"], lock, R["intra"])
            if dead: r = (i, 0); break
            hi = max(hi, bal); fl = max(fl, min(lock, hi - R["ml"])); g += bal - b0 >= max(R["gmin"], 1e-9); a = min(R["pcap"], (bal - R["buffer"] - keep) * R["share"])
            if a >= R["pmin"] and D[i][0] - t0 >= R["every"] and g >= R["green"] and bal - a > fl:
                bal -= a; log.append((i, a * R["split"])); g = 0; t0 = D[i][0]
                if lock > 1e17: lock = 100
                fl = max(fl, min(lock, hi - R["ml"])); fl = 100 if R["flock"] is None else fl
                if len(log) >= R["maxp"] or bal <= fl: r = (i, 1); break
            if bal - b0 >= R["live"]: r = (i, 1); break
        out.append((r[0], r[1], log))
    return out
def path(R, D, E, F, s):                                                                   # one real path from day s to the end
    c = dict(bought=0, passed=0, failed=0, funded_lost=0, funded_done=0, payouts=0, paid=0., big=0., first=None, low=0., nopay=0, accounts_paid=0); net, run, d, ev = 0., 0, s, []
    while d < len(D):
        c["bought"] += 1; net -= R["price"]; c["low"] = min(c["low"], net); ev.append((D[d][0], -R["price"])); i, r = E[d]; got = 0
        if r == 1 and i + 1 < len(D):
            c["passed"] += 1; i, q, log = F[i + 1]; c["funded_lost"] += q == 0; c["funded_done"] += q == 1; got = len(log)
            for j, a in log:
                net += a; c["paid"] += a; c["payouts"] += 1; c["big"] = max(c["big"], a); ev.append((D[j][0], a))
                if c["first"] is None: c["first"] = D[j][0] - D[s][0]
        elif r == 1: c["passed"] += 1
        elif r == 0: c["failed"] += 1
        c["accounts_paid"] += got > 0; run = 0 if got else run + 1; c["nopay"] = max(c["nopay"], run); d = i + 1
    c.update(net=net, cost=c["bought"] * R["price"], months=(D[-1][0] - D[s][0]) / 30.44); c["permonth"] = net / c["months"]; return c, ev
SETS = {}
def job(a):
    kind, firm = a[:2]
    if kind not in SETS: SETS[kind] = new() if kind != "old" else old()
    D = SETS[kind]
    if kind == "sel": D = [x for x in D if x[0] < pd.Timestamp("2025-12-16").toordinal()]
    if kind == "tick": D = [x for x in D if x[0] >= pd.Timestamp("2025-12-16").toordinal()]
    if kind == "worse": D = [(d, [(p - 3 * .5, l + 1.5, u) for p, l, u in t]) for d, t in D]
    R = FIRM[firm]; ns = range(1, R["ecap"] // 3 + 1); ms = range(1, R["fcap"] // 3 + 1); E = {n: evals(R, D, n) for n in ns}; F = {(m, k): funds(R, D, m, k) for m in ms for k in (0, 2250, 4500)}; st = range(0, max(1, len(D) // 3), 3); tab = {}
    for n in ns:
        for m in ms:
            for k in (0, 2250, 4500): tab[n, m, k] = float(np.mean([path(R, D, E[n], F[m, k], s)[0]["permonth"] for s in st]))
    o = max(tab, key=tab.get); keep = {}
    for nm, z in [("best", o), ("one stop fits (4)", (4, 4, 0))] + [(f"size {q}", (q, q, 0)) for q in (1, 2, 3, 6, 8, 10, 12, 15, 20, 26)]:
        c, ev = path(R, D, E[z[0]], F[z[1], z[2]], 0); S = [path(R, D, E[z[0]], F[z[1], z[2]], s)[0] for s in st]; keep[nm] = dict(eval=z[0], fund=z[1], cushion=z[2], first_day=c, events=ev if nm in ("best", "one stop fits (4)") else None, avg=dict(permonth=tab[z], worst=min(x["permonth"] for x in S), best=max(x["permonth"] for x in S), passrate=float(np.mean([E[z[0]][s][1] == 1 for s in range(len(D)) if E[z[0]][s][1] >= 0] or [0]))))
    return kind, firm, keep, {f"{a}|{b}|{c}": v for (a, b, c), v in tab.items()}
if __name__ == "__main__":
    D = new(); p = [t[0] for d in D for t in d[1]]; print("trades", len(p), "losers", sum(x <= 0 for x in p), "full stops", sum(x < -500 for x in p), "mean", round(np.mean(p), 2)); L = sorted((t[1] for d in D for t in d[1]), reverse=True); print("deepest open losses of the position, points:", [round(x) for x in L[:15]])
    import oldyears as Y; Y.load("NQ")
    with Pool(8) as pool: O = pool.map(job, [(k, f) for k in ("new", "old", "sel", "tick", "worse") for f in FIRM], 1)
    TAB = {(k, f): t for k, f, _, t in O}; json.dump([dict(kind=k, firm=f, res=r) for k, f, r, _ in O], open(os.path.join(H, "factory.json"), "w"), indent=1, default=float)
    for k, f, r, _ in O:
        print(f"\n== {k} | {f}")
        for nm, v in r.items():
            c, a = v["first_day"], v["avg"]; print(f"  {nm:18s} eval {v['eval']:2d} fund {v['fund']:2d} cushion {v['cushion']:4d} | bought {c['bought']:3d} passed {c['passed']:2d} failed {c['failed']:3d} funded lost {c['funded_lost']:2d} | payouts {c['payouts']:3d} = ${c['paid']:,.0f} biggest {c['big']:,.0f} fees ${c['cost']:,.0f} NET ${c['net']:,.0f} first payout {c['first']}d deepest {c['low']:,.0f} dry {c['nopay']} | all starts: ${a['permonth']:,.0f}/mo ({a['worst']:,.0f}..{a['best']:,.0f}) pass {a['passrate']:.0%}")
    print("\nbest size of one set, judged on another ($ a month)")
    for f in FIRM:
        for src, dst in (("sel", "tick"), ("new", "old"), ("new", "worse")): b = max(TAB[src, f], key=TAB[src, f].get); print(f"  {f}: chosen on {src} {b} {TAB[src, f][b]:,.0f} -> {dst} {TAB[dst, f][b]:,.0f} (best possible there {max(TAB[dst, f].values()):,.0f})")
