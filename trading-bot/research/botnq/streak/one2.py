"""One account, round two: hours x exits x a size that follows the room. Chosen on weeks to Dec 2025 (lost before a payout 5 % or less), shown on every start week and on last-year weeks. Then worse entry fills.   python one2.py"""
import time, numpy as np, pandas as pd, one as A, speed as S, more as M, oldyears as Y; from multiprocessing import Pool
HR = {"09:00-10:05 to 13:00": (540, 605, 175), "09:00-10:05 to 12:00": (540, 605, 115), "09:00-10:05 to 14:30": (540, 605, 265), "08:45-10:05 to 13:00": (525, 605, 175), "08:45-10:05 to 12:00": (525, 605, 115), "08:45-10:05 to 14:30": (525, 605, 265)}
EX = [(10, 250, 1, 20), (10, 300, 2, 20), (12, 200, 1, 20), (12, 250, 1, 20), (15, 200, 1, 20), (10, 300, 0, 0), (12, 200, 2, 10)]; NM = {f"{h} | target {c[0]} stop {c[1]} adds {c[2]}x{c[3]}": (w, c) for h, w in HR.items() for c in EX}
PL = [(a, b, c, f, g) for a in (3, 4, 5, 6, 7, 9) for b in (5, 6, 7, 8, 10, 12) for c in (6, 8, 10, 13) for f in (3, 4, 5, 6, 8) for g in (3, 4, 5, 6) if a <= b <= c and f - 1 <= g <= f]
def job(a):
    n, big = a; w, c = NM[n]; S.SETS[n] = ((w,), c, {}); A.N = n; A.W.clear(); R = S.R["150K"]
    if big is None:
        P = A.paths("first", 120, 3); q = [(A.sm(R, P, p), p) for p in PL]; q = [x for x in q if x[0]["lost"] <= .05] or [min(q, key=lambda x: x[0]["lost"])]; q.sort(key=lambda x: (x[0]["med"], -x[0]["m9"])); return n, [p for _, p in q[:4]], None
    v = {k: A.sm(R, A.paths(k, 1000, 8, x), big) for k, x in (("first", False), ("last", False))}; v["starts"] = A.sm(R, A.starts(), big); return n, big, v
def slip(s): f = np.ones(len(M.Z()["days"])); g = M.ok("raw", Y.signals(M.Z(), *M.B)); r = Y.sim(M.Z(), g, f, 10, 250, 1, 20, comm=M.FEE, slip=s); return s, M.st("raw", M.join(np.c_[g, r[0], r[1], r[2], r[3]]))
if __name__ == "__main__":
    t0 = time.time()
    with Pool(14) as p:
        for s, v in p.map(slip, (0, 1.25, 2.5, 4, 6)): print(f"entry {s} points worse than the level: {v['n']} trades, losers {v['los']}, longest {v['long']}, mean {v['mean']:+.2f}, last year {v['b'][0]}/{v['b'][1]} {v['b'][2]:+.1f}")
        C = [(n, q) for n, P, _ in p.imap(job, [(n, None) for n in NM], 1) for q in P]; Q = p.map(job, C, 1)
    print(f"{len(NM)} strategies x {len(PL)} size plans"); Q = [q for q in Q if q[2]["first"]["lost"] <= .06]; Q.sort(key=lambda q: q[2]["first"]["med"])
    for n, q, v in Q[:14] + [q for q in Q if q[0].startswith("09:00-10:05 to 13:00 | target 10 stop 250")]: print(f"\n{n} | evaluation {q[0]}/{q[1]}/{q[2]}, funded {q[3]}/{q[4]}" + "".join(f"\n   {k:7s}{A.f(x)}" for k, x in v.items()))
    print(f"{time.time()-t0:.0f}s")
