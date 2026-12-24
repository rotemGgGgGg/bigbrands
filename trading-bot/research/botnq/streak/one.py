"""ONE account only: how fast to the first payout, and how often is the account lost before it? Size may grow with the room (balance - floor): e1 below $5,500 of room, e2 to $7,500, e3 above; funded f1, or f0 when the room is under $3,500.
Chosen on random two-year paths of real weeks from Oct 2023 - Dec 2025, checked on weeks of the last year and on every real start week.   python one.py -> one.txt"""
import time, itertools, numpy as np, pandas as pd, speed as S, more as M, factory as FA; from multiprocessing import Pool
N = "B stop 250, 1 add"; S.SETS[N] = ((M.B,), (10, 250, 1, 20), {}); W = {}
def wk():
    if not W: V, l = S.weeks("raw", N); mon = pd.date_range("2023-10-23", periods=len(V), freq="7D"); e = np.asarray(mon < M.MID); W.update(V=V, l=l, first=np.flatnonzero(e), last=np.flatnonzero(~e), all=np.arange(len(V)))
    return W
def life(R, D, pol):                                                                         # -> (0 lost / 1 paid / 2 still running, day)
    e1, e2, e3, f1, f0 = pol; bal = hi = best = 0.; fl = -R["ml"]; st = k = 0; u = R["ml"] / 4500
    for i, (t, tr) in enumerate(D):
        room = (bal - fl) / u; n = (e1 if room < 5500 else e2 if room < 7500 else e3) if not st else (f0 if room < 3500 else f1); b0 = bal
        bal, fl, hi, dead = FA.day(R, tr, n, bal, fl, hi, R["ml"], R["flock"] if st else R["elock"], bool(st)); k += 1
        if dead: return 0, t
        hi = max(hi, bal); fl = max(fl, min(R["flock"] if st else R["elock"], hi - R["ml"]))
        if not st:
            best = max(best, bal - b0)
            if bal >= R["target"] and k >= 2 and best <= .5 * bal: st = 1; bal = hi = 0.; fl = -R["ml"]
        elif bal - R["buffer"] >= R["pmin"]: return 1, t
    return 2, D[-1][0] if D else 0
def paths(which, n, seed, x2=False): w = wk(); ix = w[which]; p = (1 + w["l"][ix] * x2).astype(float); r = np.random.default_rng(seed); return [[(7 * j + q, t) for j, i in enumerate(r.choice(ix, 104, p=p / p.sum())) for q, t in w["V"][i]] for _ in range(n)]
def starts(): V = wk()["V"]; return [[(7 * j + q, t) for j, x in enumerate(V[s:s + 104]) for q, t in x] for s in range(len(V) - 52)]
def sm(R, P, pol): o = np.array([life(R, D, pol) for D in P]); ok = o[:, 0] == 1; d = np.where(ok, o[:, 1], 9999); return dict(lost=np.mean(o[:, 0] == 0), med=np.median(d) / 30.4, m6=np.mean(d <= 182), m9=np.mean(d <= 274), m12=np.mean(d <= 365), paid=ok.mean())
def job(a): acc, pol, big = a; R = S.R[acc]; return (acc, pol), {"first": sm(R, paths("first", 1000 if big else 200, 3), pol), **({"first x2": sm(R, paths("first", 1000, 4, True), pol), "last": sm(R, paths("last", 1000, 5), pol), "last x2": sm(R, paths("last", 1000, 6, True), pol), "starts": sm(R, starts(), pol)} if big else {})}
f = lambda v: f"lost before a payout {v['lost']:4.0%}, first payout median month {v['med'] if v['med'] < 100 else float('nan'):4.1f}, within 6 {v['m6']:4.0%}, 9 {v['m9']:4.0%}, 12 {v['m12']:4.0%}"
if __name__ == "__main__":
    t0 = time.time(); g150 = [(a, b, c, d, e) for a in (3, 4, 5, 6, 7, 8) for b in (4, 5, 6, 8, 10, 12) for c in (5, 6, 8, 10, 12, 16, 20) for d in (3, 4, 5, 6) for e in (2, 3, 4) if a <= b <= c and e <= d]; g50 = [(a, b, c, d, e) for a in (1, 2, 3) for b in (1, 2, 3, 4, 5) for c in (2, 3, 4, 5, 7) for d in (1, 2, 3) for e in (1, 2) if a <= b <= c and e <= d]
    with Pool(14) as p:
        A = dict(p.imap_unordered(job, [("150K", g, False) for g in g150] + [("50K", g, False) for g in g50], 4)); print(f"{len(A)} plans, {time.time()-t0:.0f}s"); K = [("150K", q) for q in ((3, 3, 3, 3, 3), (6, 6, 6, 4, 4), (8, 8, 8, 4, 4), (8, 8, 8, 5, 5))]
        for acc in ("150K", "50K"):
            for cap in (.05, .10, .20): K += sorted([q for q in A if q[0] == acc and A[q]["first"]["lost"] <= cap], key=lambda q: (-A[q]["first"]["m9"] - A[q]["first"]["m12"], A[q]["first"]["med"]))[:3]
        for q, v in p.imap(job, [(*q, True) for q in dict.fromkeys(K)], 1): print("\n" + f"{q[0]} evaluation {q[1][0]}/{q[1][1]}/{q[1][2]}, funded {q[1][3]} ({q[1][4]} when low)" + "".join(f"\n   {n:8s} {f(x)}" for n, x in v.items()))
    print(f"{time.time()-t0:.0f}s")
