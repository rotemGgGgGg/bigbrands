"""The current version (08:45-10:05, to 12:00) split by the age of the level; the same exact rule on ES (distances scaled), all ends 09:50-10:20; and how independent the 31 ends are.   python agecheck.py -> agecheck.txt"""
import numpy as np, more as M, robust as R, oldlevel as L, oldyears as Y; from multiprocessing import Pool
O = Y.O
def age(z, T, b, a0=525): di = T[:, 0].astype(int); S = slice(a0 + O, b + O); H, Lo = np.nan_to_num(z["M"]["h"][di][:, S], nan=-1e9), np.nan_to_num(z["M"]["l"][di][:, S], nan=1e9); return b - a0 - 1 - np.where(T[:, 1] > 0, H.argmax(1), Lo.argmin(1))
def fixed(sym, b, lo=0):
    z = L.data(sym); g = Y.signals(z, 525, b, 720 - b); di = g[:, 0].astype(int); k = (z["days"][di] >= Y.CUT) & np.isfinite(z["op"][di]) & (z["dow"][di] != 2) & ((g[:, 3] - z["op"][di]) * g[:, 1] > 0); g = g[k]; g = g[age(z, g, b) >= lo]
    s = 1. if sym == "NQ" else L.dayrange(z) / L.dayrange(L.data("NQ")); p, ex, ad, w = Y.sim(z, g, np.ones(len(z["days"])) * s, 10, 250, 1, 20, comm=M.FEE if sym == "NQ" else .38, slip=1.25 if sym == "NQ" else .25 / s); return M.join(np.c_[g, p, ex, ad, w])
def job(a): sy, b, lo = a; return a, L.st(sy, fixed(sy, b, lo))
if __name__ == "__main__":
    z = L.data("NQ"); T = fixed("NQ", 605); a = age(z, T, 605); print("current version by age of the level (before | last year)")
    for x, y in ((0, 5), (5, 10), (10, 20), (20, 80), (0, 10), (10, 80)): print(f"  {x}-{y} min: {L.f(L.st('NQ', T[(a >= x) & (a < y)]))}")
    q = {b: {(int(t[0]), int(t[1])) for t in fixed("NQ", b, 20)} for b in (590, 600, 605, 610, 620)}; print("trades at age 20+ shared with the 10:05 end:", {R.h(b): f"{len(s & q[605])} of {len(s)}" for b, s in q.items()}); print("ES scale", round(L.dayrange(L.data("ES")) / L.dayrange(z), 3))
    with Pool(12) as p: Q = p.map(job, [(s, b, lo) for s in ("NQ", "ES") for lo in (0, 10, 20) for b in range(590, 621)], 4)
    for s in ("NQ", "ES"):
        for lo in (0, 10, 20): S = [r for x, r in Q if x[0] == s and x[2] == lo]; print(f"  {s} age {lo}+, 31 ends: " + " | ".join(f"n {np.mean([r[i][0] for r in S]):4.0f} losers {np.mean([r[i][1] for r in S]):4.1f} avg {np.mean([r[i][2] for r in S]):+6.2f} worst {min(r[i][2] for r in S):+6.2f}" for i in (0, 1)))
