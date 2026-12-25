"""Version B with ONE add on a $200 150K account: every real start week, a 24-month window (or to the end of the data), accounts bought as needed.   python starts.py -> starts.txt"""
import numpy as np, speed as S, more as M; from multiprocessing import Pool
S.SETS.update({"B 1 add until 15:30": (((540, 605, 325),), (10, 250, 1, 20), {}), "B 1 add stop 300": ((M.B,), (10, 300, 1, 20), {}), "B 1 add stop 250": ((M.B,), (10, 250, 1, 20), {}), "B 1x30": ((M.B,), (10, 250, 1, 30), {}), "B 1x15": ((M.B,), (10, 250, 1, 15), {}), "B 1x25": ((M.B,), (10, 250, 1, 25), {})})
def job(a):
    n, e, f = a; cfg = S.SETS[n][1]; o = []
    W, _ = S.weeks("raw", n)
    for s in range(0, len(W) - 52, 1):
        D = [(7 * j + q, t) for j, w in enumerate(W[s:s + 104]) for q, t in w]; b, d, ps, pay = S.life(S.R["150K"], D, S.full(cfg), ("fix", e), ("fix", f), nmax=99, legs=cfg[2] + 1); y = [x for t, x in pay if t <= 365]; o.append((pay[0][0] if pay else 9999, b, d, sum(x for _, x in pay) - 200 * b))
    o = np.array(o, float); D = [(7 * j + q, t) for j, w in enumerate(W) for q, t in w]; b, d, ps, pay = S.life(S.R["150K"], D, S.full(cfg), ("fix", e), ("fix", f), nmax=99, legs=cfg[2] + 1); return a, o, (b, d, pay[0][0] / 30.4 if pay else 0, len(pay), sum(x for _, x in pay) - 200 * b, M.st("raw", M.join(*[M.window("raw", w, cfg=cfg) for w in S.SETS[n][0]])))
if __name__ == "__main__":
    N1 = "B 1 add stop 250"; J = [("B stop 200, 2 adds", 3, 3), ("B stop 300, 2 adds", 3, 3), ("B stop 300, 2 adds", 8, 4)] + [(N1, e, f) for e, f in ((4, 4), (6, 4), (8, 3), (8, 4), (8, 5), (10, 3), (10, 4), (10, 5), (10, 6), (13, 4), (16, 4))] + [(n, 8, 4) for n in ("B stop 200, 1 add", "B 1x30", "B 1x15", "B 1x25", "B 1 add until 15:30")]
    with Pool(12) as p:
        for (n, e, f), o, r in p.imap(job, J, 1): v = r[5]; print(f"{n:20s} {e:2d} then {f} | {v['n']} trades, {v['los']} losers, longest {v['long']} | whole period: {r[0]} accounts, {r[1]} burned, first payout month {r[2]:.1f}, {r[3]} payouts, net ${r[4]:,.0f} | {len(o)} start weeks, up to 24 months: first payout median month {np.median(o[:,0])/30.4:.1f}, within 6 {np.mean(o[:,0]<=182):.0%}, 9 {np.mean(o[:,0]<=274):.0%}, 12 {np.mean(o[:,0]<=365):.0%} | accounts average {o[:,1].mean():.1f}, two or fewer {np.mean(o[:,1]<=2):.0%}, never burned {np.mean(o[:,2]==0):.0%} | net median ${np.median(o[:,3]):,.0f}, losing {np.mean(o[:,3]<0):.0%} | early half ${o[:len(o)//2,3].mean():,.0f}, late half ${o[len(o)//2:,3].mean():,.0f}")
