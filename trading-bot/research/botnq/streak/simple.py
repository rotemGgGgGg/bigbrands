"""Rules a person can follow, taken from smart.py's plan, with stress. Two $300 accounts at most, 24 months, version B 08:45-10:05, entries before 12:00, target 10, stop 250, one add.
Rule = (first account's evaluation size by room under 5,500 / to 7,500 / above, second account's, funded size until the floor locks at +$100, then one MNQ per $div of balance, most money kept inside).
Chosen on weeks to Dec 2025 with losers twice as often.   python simple.py -> simple.txt"""
import time, itertools, numpy as np, smart as Z; from multiprocessing import Pool
N = list(Z.STR)[1]; H, nF = 290, 18
def table(q):
    e1, e2, fu, div, cap = q; P = {}; B = np.repeat(np.arange(-4500., 9250, 250), nF); F = np.tile(np.arange(-4500., 0, 250), 55); L = np.arange(0, 30250., 250); room = B - F
    sz = lambda e: np.where(room < 5500, e[0], np.where(room < 7500, e[1], e[2])).astype(np.int8); w = np.minimum(L, cap).astype(np.float32); l = np.clip(L // div, 1, 40).astype(np.int8)
    for a, e in ((1, e1), (2, e2)): P[a] = dict(e=sz(e), u=np.full(len(B), fu, np.int8), l=l, w=w)
    return {(t, a, s): P[a][s] for t in range(H) for a in (1, 2) for s in "eulw"}, H, nF
def worse(D, k): return [(t, [(x[0] - k, x[1] + k, max(x[2] - k, 0), *x[3:]) for x in tr]) for t, tr in D]
def live(D, pl, r):                                                                         # from the first funded day a 10 % chance a month that the firm moves the trader live: the simulation stops there and money left inside is not counted
    o = Z.play(D, pl)
    if o[2] is None: return o
    end = o[2] + r.exponential(304); a, b, ps, pay = o; return a, b, ps, [(t, v) for t, v in pay if t <= end and t < D[-1][0]]
def job(a):
    q, big = a; pl = table(q)
    if not big: return q, Z.sm([Z.play(D, pl) for D in Z.paths(N, "train", 250, 3)])
    r = np.random.default_rng(1); S = Z.paths(N, "same", 1000, 9); L = Z.paths(N, "last", 1000, 9)
    return q, {"all weeks": Z.sm([Z.play(D, pl) for D in S]), "last-year weeks": Z.sm([Z.play(D, pl) for D in L]), "losers x2": Z.sm([Z.play(D, pl) for D in Z.paths(N, "x2", 1000, 9)]), "each trade 2 pt worse": Z.sm([Z.play(worse(D, 2), pl) for D in S]), "last year and 2 worse": Z.sm([Z.play(worse(D, 2), pl) for D in L]), "10%/month goes live": Z.sm([live(D, pl, r) for D in S]), "real start weeks": Z.sm([Z.play(D, pl) for D in Z.starts(N)])}
if __name__ == "__main__":
    t0 = time.time(); E1 = [(5, 7, 10), (8, 8, 8), (10, 10, 10), (12, 12, 12), (15, 15, 15), (20, 20, 20), (30, 30, 30)]; E2 = [(3, 3, 3), (4, 5, 7), (4, 7, 10), (5, 7, 10), (8, 8, 8)]; G = [(a, b, f, d, c) for a in E1 for b in E2 for f in (3, 4, 5) for d in (1000, 1300, 1700, 2500) for c in (4750, 7500, 10000, 15000)]
    with Pool(12) as p:
        T = p.map(job, [(q, 0) for q in G], 8); T = dict(T); K = {}
        for b in (.05, .10, .20):
            ok = [q for q in G if T[q]["burn2"] <= b]
            for lab, key in (("fastest", lambda v: v["p9"] + v["p12"]), ("most money", lambda v: v["n24"]), ("both: money, with a first payout within 12 months in 70 %+", lambda v: v["n24"] if v["p12"] >= .7 else -1e9)): 
                if ok: K.setdefault(max(ok, key=lambda q: key(T[q])), []).append(f"{lab}, both burned <= {b:.0%}")
        print(f"{len(G)} rules, {time.time()-t0:.0f}s")
        for q, r in p.imap(job, [(q, 1) for q in K], 1): print(f"\nfirst account {q[0]}, second {q[1]}, funded {q[2]}, then 1 MNQ per ${q[3]}, keep up to ${q[4]} | {'; '.join(K[q])}" + "".join(f"\n   {k:22s} {Z.f(x)}" for k, x in r.items()), flush=True)
    print(f"{time.time()-t0:.0f}s")
