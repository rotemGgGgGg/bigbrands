"""Aim: at most TWO 150K accounts ($200 each) and money fast. The size may differ between the evaluation and the funded account, and may follow the room left (balance - floor), set once a day.
A start buys an account, at a burn the second and last. Every 5th trading day is a start. MFFU Rapid 150K rules (factory.py), today's fee.   python fast.py"""
import time, json, numpy as np, pandas as pd, scenarios as S, ideas as I, new_bar as N, factory as FA; from multiprocessing import Pool; R = dict(S.R, price=200)
STOP = (100, 150, 200, 300); FE = [("fix", n) for n in (4, 6, 8, 10, 12, 15, 20)] + [("room", x) for x in (.35, .5, .7, .9)]; FF = [("fix", n) for n in (3, 4, 6, 8, 10)] + [("room", x) for x in (.2, .35, .5, .7)]
def data():
    S.load(); o = {}
    for st in STOP:
        for how in ("raw", "price"):
            v, ok, a, b = I.sim(how, (st, 0, 0, 0)); D = I.data(how); k = ok & (D[13].from_open.values > 0); F = D[4][k] if how == "price" else 1.; z = pd.DataFrame(dict(day=pd.DatetimeIndex(D[12])[k], v=v[k] + .95 / F - .95, a=np.clip(a[k], 0, None), b=np.clip(b[k], 0, None))); z = z[z.day >= "2018"]
            for nm, sh in ((("3y", 0), ("half", .5)) if how == "raw" else (("old", 0),)): w = z.v - z.v.mean() * sh; o[st, nm] = [(q.toordinal(), [(x, max(y, -x), max(x, u)) for x, y, u in zip(w[r.index], r.a, r.b)]) for q, r in z.groupby("day")]
    return o
size = lambda pol, room, st, cap: int(min(cap, max(1, pol[1] if pol[0] == "fix" else pol[1] * room / (2 * (st + 2)))))
def run(D, s, st, pe, pf, days=365):
    end = D[s][0] + days; pay, burned, i, bought, small = [], 0, s, 0, 0
    while bought < 2 and i < len(D) and D[i][0] < end:
        bought += 1; bal, hi, fl, best, stage, k0, t0 = 0., 0., -R["ml"], 0., 0, i, D[i][0]; dead = False
        while i < len(D) and D[i][0] < end:
            b0 = bal; n = size(pf if stage else pe, bal - fl, st, 80 if stage else 100); lock = R["flock"] if stage else R["elock"]; bal, fl, hi, dead = FA.day(R, D[i][1], n, bal, fl, hi, R["ml"], lock, bool(stage and R["intra"])); i += 1
            if dead: break
            hi = max(hi, bal); fl = max(fl, min(lock, hi - R["ml"]))
            if not stage:
                best = max(best, bal - b0)
                if bal >= R["target"] and i - k0 >= 2 and best <= .5 * bal: stage, bal, hi, fl = 1, 0., 0., -R["ml"]; t0 = D[i - 1][0]
            else:
                a = bal - R["buffer"]
                if a >= R["pmin"] and D[i - 1][0] - t0 >= 1 and bal - a > fl: bal -= a; pay.append((D[i - 1][0] - D[s][0], a * .9)); t0 = D[i - 1][0]
        burned += dead
        if not dead: break
    return bought, burned, pay
def job(a):
    st, pe, pf = a; o = []
    for nm in ("3y", "half", "old"):
        D = N.S.setdefault("DD", None) or N.S.__setitem__("DD", data()) or N.S["DD"]; D = D[st, nm]; q = [run(D, s, st, pe, pf) for s in range(0, len(D), 5 if nm != "old" else 12) if D[s][0] + 365 <= D[-1][0]]; net = lambda m: np.array([sum(p for t, p in y if t <= m) - 200 * b for b, _, y in q]); f = np.array([y[0][0] if y else 999 for _, _, y in q]); o.append(dict(n=len(q), m3=net(91).mean(), m6=net(182).mean(), med6=np.median(net(182)), y=net(365).mean(), medy=np.median(net(365)), lowy=np.percentile(net(365), 10), hiy=np.percentile(net(365), 90), p90=np.mean(f <= 91), p180=np.mean(f <= 182), py=np.mean(f <= 365), first=np.median(f[f < 999]) if (f < 999).any() else np.nan, dead=np.mean([b == 2 for _, b, _ in q]), bought=np.mean([b for b, _, _ in q]), h=[net(365)[:len(q) // 2].mean(), net(365)[len(q) // 2:].mean()]))
    return a, o
fm = lambda o: f"payout in 3 mo {o['p90']:.0%} 6 mo {o['p180']:.0%} year {o['py']:.0%} (day {o['first']:.0f}) | both burned {o['dead']:.0%} | year median {o['medy']:,.0f} mean {o['y']:,.0f} (10% {o['lowy']:,.0f}, 90% {o['hiy']:,.0f}; halves {o['h'][0]:,.0f} {o['h'][1]:,.0f})"
if __name__ == "__main__":
    t0 = time.time(); GR = [(s, e, f) for s in STOP for e in FE for f in FF]
    with Pool(7) as p: A = dict(p.imap_unordered(job, GR, 4))
    print(f"{len(GR)} plans, {time.time()-t0:.0f}s, starts {A[GR[0]][0]['n']}"); sh = lambda k: print("\n", k, *[f"\n     {n:5s} {fm(o)}" for n, o in zip(("3y", "half", "old"), A[k])], sep="")
    print("\nfixed 5 and 6 MNQ, stop 200 (the plans so far)"); [sh((200, ("fix", 6), ("fix", f))) for f in (4, 6)]
    for t, k in (("BEST by mean year with HALF the edge", lambda k: -A[k][1]["y"]), ("BEST by median year with HALF the edge", lambda k: -A[k][1]["medy"]), ("BEST chance of a payout within 3 months (half edge + 3y)", lambda k: -(A[k][1]["p90"] + A[k][0]["p90"])), ("FEWEST double burns with a payout in the year in 60%+ (3y)", lambda k: A[k][0]["dead"] if A[k][0]["py"] >= .6 else 9), ("BEST first half of the starts (3y); second half = check", lambda k: -A[k][0]["h"][0])): print("\n== " + t); [sh(k) for k in sorted(GR, key=k)[:3]]
    json.dump([dict(plan=k, res=v) for k, v in A.items()], open("fast.json", "w"), default=float); print(f"{time.time()-t0:.0f}s")
